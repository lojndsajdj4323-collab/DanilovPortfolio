# voice_story.py — голос эпизода целиком.
# Голос: ELEVENLABS_VOICE_ID из my/.env, модель ELEVENLABS_MODEL (по умолчанию eleven_v3), stability 0.0 (Creative), теги эмоций в тексте.
#   python -X utf8 voice_story.py gen <ep_dir>             — hook_tagged.txt + narration_tagged.txt (строка = абзац = кусок)
#                                                           → voice/chunks/{hook,p01..}.mp3 + _align.json (готовые куски не трогает)
#   python -X utf8 voice_story.py redo <ep_dir> p05 [hook] — удалить куски (перегенерация следующим gen; текст — из файлов)
#   python -X utf8 voice_story.py build <ep_dir> [syl=6.0] [tape=1.4] [x=1.7137] [para=0.6]  (+ voice/pauses.json — биты {слово: с})
#                                                           → voice/narration.wav + words.json, voice/hook.wav + hook_words.json
# Ключ: зашифрован, keystore.py (не выводить). Перед gen печатает остаток кредитов и цену.
# Сборка: куски → loudnorm −18 → стык с паузой 0.25 с → voice_tight (паузы по смыслу) → ускорение до syl слогов/с,
import json, os, re, subprocess, sys, time, base64, urllib.request, urllib.error
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings, keystore
keystore.install_scrub()
ST = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TV = os.path.join(ST, "tools", "voice_tight2.py"); SR = 44100; GAP = 0.25


def _key(): return keystore.require()


def _voice(): return settings.require("ELEVENLABS_VOICE_ID")


def chunks(ep):
    out = [("hook", open(os.path.join(ep, "hook_tagged.txt"), encoding="utf8").read().strip())]
    lines = [l.strip() for l in open(os.path.join(ep, "narration_tagged.txt"), encoding="utf8").read().strip().split("\n") if l.strip()]
    return out + [(f"p{i:02d}", l) for i, l in enumerate(lines, 1)]


def credits():
    r = urllib.request.Request(settings.EL_API + "/v1/user/subscription", headers={"xi-api-key": _key()})
    d = json.load(urllib.request.urlopen(r, timeout=30)); return d["character_limit"] - d["character_count"], d["tier"]


def gen(ep):
    cd = os.path.join(ep, "voice", "chunks"); os.makedirs(cd, exist_ok=True)
    todo = [(n, t) for n, t in chunks(ep) if not os.path.exists(os.path.join(cd, n + ".mp3"))]
    need = sum(len(t) for _, t in todo); left, tier = credits()
    print(f"chunks to generate: {len(todo)}, characters: {need}; left on the account: {left} ({tier})")
    if need > left: sys.exit("NOT ENOUGH CREDITS: nothing was generated")
    VID = _voice(); K_ = _key()
    for name, text in todo:
        body = {"text": text, "model_id": settings.VOICE_MODEL, "voice_settings": {"stability": 0.0}}; d = None
        for attempt in range(3):
            try:
                r = urllib.request.Request(f"{settings.EL_API}/v1/text-to-speech/{VID}/with-timestamps?output_format=mp3_44100_128",
                                           data=json.dumps(body).encode(), headers={"xi-api-key": K_, "Content-Type": "application/json"})
                d = json.load(urllib.request.urlopen(r, timeout=240)); break
            except urllib.error.HTTPError as e:
                print("fail", name, e.code, keystore.scrub(e.read()[:300].decode("utf8", "replace")))
                if e.code != 429:
                    break
                time.sleep(15 * (attempt + 1))
            except Exception as e: print("retry", name, keystore.scrub(str(e)[:100])); time.sleep(5)
        if not d:
            sys.exit(f"STOPPED at {name}: ElevenLabs did not return this piece. Pieces already done are kept.")
        open(os.path.join(cd, name + ".mp3"), "wb").write(base64.b64decode(d["audio_base64"]))
        json.dump(d["alignment"], open(os.path.join(cd, name + "_align.json"), "w"))
        json.dump({"text": text}, open(os.path.join(cd, name + "_text.json"), "w"), ensure_ascii=False)
        print("ok", name, len(text), "chars")


def _load(cd, n, tempo=1.0):
    af = "loudnorm=I=-18:TP=-1.5:LRA=11" + (f",atempo={tempo:.4f}" if abs(tempo - 1) > 1e-3 else "")
    pcm = subprocess.run([settings.ffmpeg(), "-nostdin", "-v", "error", "-i", os.path.join(cd, n + ".mp3"), "-af", af,
                          "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(pcm, dtype=np.float32)


def _rate(cd, n):
    """слогов/с куска по выравниванию (от первого до последнего символа)"""
    a = json.load(open(os.path.join(cd, n + "_align.json"))); t = "".join(a["characters"])
    t = re.sub(r"\[[^\]]*\]", " ", t); span = a["character_end_times_seconds"][-1] - a["character_start_times_seconds"][0]
    return sum(_syl(w) for w in t.split()) / max(0.1, span)


def _tempos(cd, names, cap=1.03):
    """Кусок заметно быстрее медианы → замедлить до медиана×cap"""
    r = {n: _rate(cd, n) for n in names}; med = float(np.median(list(r.values())))
    out = {n: min(1.0, med * cap / v) for n, v in r.items()}
    for n in names:
        if out[n] < 0.999: print(f"tempo {n}: {r[n]:.2f} syl/s vs median {med:.2f} → ×{out[n]:.3f}")
    return out


def _join(cd, names, raw, align, tempos=None):
    xs = []; A = {"characters": [], "character_start_times_seconds": [], "character_end_times_seconds": []}; off = 0.0
    for i, n in enumerate(names):
        k = (tempos or {}).get(n, 1.0); x = _load(cd, n, k).copy(); a = json.load(open(os.path.join(cd, n + "_align.json")))
        fd = int(0.015 * SR); x[:fd] *= np.linspace(0, 1, fd); x[-fd:] *= np.linspace(1, 0, fd)
        for key in ("character_start_times_seconds", "character_end_times_seconds"): a[key] = [t / k for t in a[key]]
        if i:
            for ch in "¶ ": A["characters"].append(ch); A["character_start_times_seconds"].append(off); A["character_end_times_seconds"].append(off)
        A["characters"] += a["characters"]; A["character_start_times_seconds"] += [t + off for t in a["character_start_times_seconds"]]
        A["character_end_times_seconds"] += [t + off for t in a["character_end_times_seconds"]]
        xs += [x, np.zeros(int(GAP * SR), np.float32)]; off += len(x) / SR + GAP
    np.concatenate(xs).tofile(raw + ".f32")
    subprocess.run([settings.ffmpeg(), "-nostdin", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", raw + ".f32", raw], check=True)
    os.remove(raw + ".f32"); json.dump(A, open(align, "w"))


def _syl(w): return max(1, len(re.findall(r"[aeiouy]+", w.lower().strip('.,!?"'))))


def build(ep, syl=6.0, tape=1.4, x=None, para=0.55):
    v = os.path.join(ep, "voice"); cd = os.path.join(v, "chunks")
    names = [n for n, _ in chunks(ep)]
    _join(cd, ["hook"], os.path.join(v, "hook_src.wav"), os.path.join(v, "hook_align.json"))
    body = [n for n in names if n != "hook"]
    _join(cd, body, os.path.join(v, "raw_src.wav"), os.path.join(v, "raw_align.json"), _tempos(cd, body))
    probe = os.path.join(v, "_probe")                       # темп после ужатия пауз, без ускорения → множитель до syl слогов/с
    subprocess.run([sys.executable, "-X", "utf8", TV, os.path.join(v, "raw_src.wav"), os.path.join(v, "raw_align.json"), probe, "x1.0", "narration"],
                   check=True, capture_output=True)
    W = json.load(open(os.path.join(probe, "words.json"), encoding="utf8"))
    F = x or syl / (sum(_syl(w["w"]) for w in W) / (W[-1]["t1"] - W[0]["t0"]))
    for f in os.listdir(probe): os.remove(os.path.join(probe, f))
    os.rmdir(probe)
    for src, al, name in (("raw_src.wav", "raw_align.json", "narration"), ("hook_src.wav", "hook_align.json", "hook")):
        extra = [f"para={para}", "beats=" + os.path.join(v, "pauses.json")] if name == "narration" else []
        r = subprocess.run([sys.executable, "-X", "utf8", TV, os.path.join(v, src), os.path.join(v, al), v, f"x{F:.4f}", name, f"tape={tape}"] + extra,
                           check=True, capture_output=True, text=True)
        print(name, r.stdout.strip())
    W = json.load(open(os.path.join(v, "words.json"), encoding="utf8"))
    with open(os.path.join(v, "words_index.txt"), "w", encoding="utf8") as fh:     # номер слова → слово (для BEATS/EV/faces)
        for i, w in enumerate(W): fh.write(f"{i}\t{w['t0']:.2f}\t{w['w']}\n")
    print(f"F x{F:.4f}; narration {W[-1]['t1']:.1f}s, {len(W)} words → voice/words_index.txt")


if __name__ == "__main__":
    cmd, ep = sys.argv[1], os.path.abspath(sys.argv[2])
    if cmd == "gen": gen(ep)
    elif cmd == "redo":
        for n in sys.argv[3:]:
            for suf in (".mp3", "_align.json", "_text.json"):
                p = os.path.join(ep, "voice", "chunks", n + suf)
                if os.path.exists(p): os.remove(p)
            print("removed", n)
    elif cmd == "build":
        kw = dict(x.split("=") for x in sys.argv[3:] if "=" in x)
        build(ep, float(kw.get("syl", 6.0)), float(kw.get("tape", 1.4)), float(kw["x"]) if "x" in kw else None, float(kw.get("para", 0.55)))
