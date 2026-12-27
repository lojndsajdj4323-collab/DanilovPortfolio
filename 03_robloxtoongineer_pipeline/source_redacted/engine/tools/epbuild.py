# epbuild.py — общая сборка эпизода.
# Хук + история (кадры всех локаций по номерам) + вставки-стоп-кадры + защита от мелькания + голос (−15 LUFS) +
# звуки по словам (SFX_DIR) + музыка блоками (MUSIC_DIR) + фоны окружения по локации + субтитры (последними). Без звуков и музыки тоже собирается.
# Эпизодный build.py задаёт только звук/вставки и зовёт run():
#   import epbuild as B; FW = B.words(HERE)
#   B.run(HERE, music=MUSIC_PLAN, ev=EV, beds=BEDS, hook_sfx=HOOK_SFX, inserts=INSERTS)
#   python -X utf8 build.py <story_frames_dir> <out.mp4> [hook_frames_dir] [--nocaps]
import json, os, re, subprocess, sys, wave
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings
ST = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
FPS = 30; SR = 48000
def EL(s): return os.path.join(settings.SFX_DIR or "", s + ".mp3")      # звук из папки SFX_DIR по имени без расширения
# фоны окружения по локации (sfx/el/amb_*.mp3, LUFS); эпизод может дополнить своим словарём beds=
BEDS = {"house": ("amb_room", -40), "suburb": ("amb_street", -36), "plaza": ("amb_plaza", -35), "yard": ("amb_yard", -36),
        "stadium": ("amb_stadium", -32), "pizzeria": ("amb_kitchen", -36)}
_W = None


def words(here):
    """voice/words.json → FW(i): кадр начала слова i (1-based)."""
    global _W
    _W = json.load(open(os.path.join(here, "voice", "words.json"), encoding="utf8"))
    return lambda i: round(_W[i]["t0"] * FPS) + 1


def peak(path):
    r = subprocess.run([settings.ffmpeg(), "-nostdin", "-hide_banner", "-i", path, "-t", "4", "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"max_volume: (-?[\d.]+) dB", r.stderr); return float(m.group(1)) if m else 0.0


def _dec(path, ss, ln, lufs):
    raw = subprocess.run([settings.ffmpeg(), "-nostdin", "-v", "error", "-stream_loop", "-1", "-ss", f"{ss:.3f}", "-i", path, "-t", f"{ln:.3f}",
                          "-af", f"loudnorm=I={lufs}:TP=-9:LRA=11", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)[:round(ln * SR)].copy()


def _place(buf, seg, t0, fi, fo):
    n = len(seg); i0 = int(t0 * SR)
    if fi > 0: k = min(n, int(fi * SR)); seg[:k] *= np.linspace(0, 1, k)[:, None]
    if fo > 0: k = min(n, int(fo * SR)); seg[n - k:] *= np.linspace(1, 0, k)[:, None]
    j = min(len(buf), i0 + n); buf[i0:j] += seg[:j - i0]


def _track(buf, out):
    buf.astype(np.float32).tofile(out + ".f32")
    subprocess.run([settings.ffmpeg(), "-nostdin", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", out + ".f32", out], check=True)
    os.remove(out + ".f32"); return out


def _sfx_path(name): return name if os.path.isabs(name) else os.path.join(settings.SFX_DIR or "", name)


def run(here, music=(), ev=(), beds=None, hook_sfx=(), inserts=(), amb_label=None, argv=None, body_from=0, cuts=(), hook_voice="hook", holds=None, voice_fx=()):
    """music: [(слово | None, "папка/трек" | None = тишина, сдвиг_с, LUFS)] — путь от MUSIC_DIR; одна тема на блок, смена на поворотах;
    ev: [(кадр истории, звук, dB пика[, сек])]; hook_sfx: [(слово хука | (слово, сдвиг с), звук, dB)];
    inserts: [(слово0, слово1, "inserts/x.png")] — стоп-кадр + 2D-наезд вместо кадров истории;
    amb_label(f, loc) → метка фона (по умолчанию loc), beds: {метка: (имя в SFX_DIR | абс. путь, LUFS)}.
    cuts: [(кадр0, кадр1, с голоса)] — вырезать кадры истории и столько же голоса с указанной секунды (в тишине), без рендера и новой озвучки;
    hook_voice: имя голоса хука в voice/ (<имя>.wav + <имя>_words.json); по умолчанию hook.wav + hook_words.json.
    holds: {кадр: кадр-замена} — заменить кадр истории другим (устаревшее лицо на склейке); voice_fx: [(слово0, слово1, цепочка ffmpeg)] — обработка куска голоса истории.
    body_from: слово, с которого начинается история после хука (старое вступление вырезается, его смысл — в новом хуке);
    кадры/голос/звуки/музыка/фоны/субтитры до него отбрасываются, всё остальное сдвигается на S0."""
    argv = argv or sys.argv
    FR, OUTV = argv[1], argv[2]; HOOK = argv[3] if len(argv) > 3 and not argv[3].startswith("--") else None
    CAPS = "--nocaps" not in argv
    W = json.load(open(os.path.join(here, "voice", "words.json"), encoding="utf8"))
    FW = lambda i: round(W[i]["t0"] * FPS) + 1
    FS = FW(body_from) if body_from else 1; S0 = (FS - 1) / FPS              # первый кадр истории и сдвиг (с)
    CUT = {f for a_, b_, _ in cuts for f in range(a_, b_ + 1)}
    NF = (lambda f: f - sum(1 for c_ in CUT if c_ < f)) if CUT else (lambda f: f)   # кадр сцены → кадр после вырезов
    HWJ = os.path.join(here, "voice", hook_voice + "_words.json")
    B_ = dict(BEDS); B_.update(beds or {})
    seq = os.path.join(here, "_seq"); os.makedirs(seq, exist_ok=True)
    for f in os.listdir(seq): os.remove(os.path.join(seq, f))
    n = 0
    if HOOK:
        for f in sorted(x for x in os.listdir(HOOK) if x.endswith(".png")):
            n += 1; os.link(os.path.join(HOOK, f), os.path.join(seq, f"s{n:05d}.png"))
    H = n / FPS; NH = n
    have = {int(x[1:5]) for x in os.listdir(FR) if x.endswith(".png") and x.startswith("f")}
    last = min(max(have), round(W[-1]["t1"] * FPS) + 1 + 4)
    missing = [f for f in range(1, last + 1) if f not in have]
    if missing: print("MISSING frames:", len(missing), missing[:20])
    prev = None
    for fr in range(FS, last + 1):
        if fr in CUT: continue
        src = os.path.join(FR, f"f{(holds or {}).get(fr, fr):04d}.png") if fr in have else prev
        n += 1; os.link(src, os.path.join(seq, f"s{n:05d}.png")); prev = src
    dur = n / FPS
    # вставки-стоп-кадры (один рендер + 2D-наезд с разгоном/торможением) поверх кадров истории
    for w0, w1, png in inserts:
        a_, b_ = FW(w0) - FS + 1, FW(w1) - FS; src = Image.open(os.path.join(here, png)).convert("RGB")
        size = Image.open(os.path.join(seq, f"s{NH + a_:05d}.png")).size; src = src.resize(size, Image.LANCZOS)
        for fr in range(a_, b_ + 1):
            u = (fr - a_) / max(1, b_ - a_); e = u * u * (3 - 2 * u); z = 1.0 + 0.14 * e
            cw, ch = size[0] / z, size[1] / z; cx, cy = size[0] * 0.5, size[1] * 0.47
            im = src.crop((cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)).resize(size, Image.LANCZOS)
            dst = os.path.join(seq, f"s{NH + fr:05d}.png"); os.remove(dst); im.save(dst)
        print("insert", png, a_, b_)
    # страховка от мелькания: 1–2 кадра, резко отличных от ОБОИХ похожих соседей (коробка сквозь объектив, ствол) → предыдущий кадр
    def _th(i): return np.asarray(Image.open(os.path.join(seq, f"s{i:05d}.png")).convert("L").resize((90, 120)), dtype=np.float32)
    th = [None] + [_th(i) for i in range(1, n + 1)]; fixed = 0
    for i in range(2, n):
        for span in (1, 2):
            if i + span > n: continue
            a = np.abs(th[i] - th[i - 1]).mean(); b = np.abs(th[i + span] - th[i + span - 1]).mean(); nb = np.abs(th[i + span] - th[i - 1]).mean()
            if a > 18 and b > 18 and nb < 0.5 * min(a, b):
                for j in range(i, i + span):
                    os.remove(os.path.join(seq, f"s{j:05d}.png")); os.link(os.path.join(seq, f"s{i - 1:05d}.png"), os.path.join(seq, f"s{j:05d}.png")); th[j] = th[i - 1]
                fixed += span; break
    print("flash frames replaced:", fixed)

    args = [settings.ffmpeg(), "-nostdin", "-y", "-v", "error", "-framerate", str(FPS), "-i", os.path.join(seq, "s%05d.png")]
    flt = []; mix = []; idx = [1]
    def add(path, t, chain):
        args.extend(["-i", path]); ms = max(0, int(t * 1000)); lab = f"a{idx[0]}"
        flt.append(f"[{idx[0]}:a]{chain},aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[{lab}]"); mix.append(f"[{lab}]"); idx[0] += 1
    if HOOK:
        add(os.path.join(here, "voice", hook_voice + ".wav"), 0, "loudnorm=I=-15:TP=-1.5:LRA=7")
        HW = json.load(open(HWJ, encoding="utf8"))
        for e in hook_sfx:                                            # (слово, звук, dB[, секунд]) — длинный звук не залезает в историю
            w, name, db = e[:3]; ln = e[3] if len(e) > 3 else 4.0; p = _sfx_path(name)
            if not os.path.exists(p): print("missing", name); continue
            t_ = HW[w[0]]["t0"] + w[1] if isinstance(w, tuple) else HW[w]["t0"]     # (слово, сдвиг с) — точное время внутри хука
            add(p, t_, f"atrim=0:{ln},afade=t=out:st={max(0.0, ln - 0.3):.2f}:d=0.3,volume={db - peak(p):.1f}dB")
    NARR = os.path.join(here, "voice", "narration.wav")
    if cuts or voice_fx:                                              # голос без вырезанной тишины и с обработкой кусков
        with wave.open(NARR) as w_: P_ = w_.getparams(); x_ = np.frombuffer(w_.readframes(P_.nframes), np.int16).copy()
        for w0_, w1_, chain_ in voice_fx:                             # кусок через ffmpeg, края 8 мс — без щелчка
            i0_ = int((W[w0_]["t0"] - 0.03) * P_.framerate); i1_ = int((W[w1_]["t1"] + 0.06) * P_.framerate); fmt_ = ["-f", "s16le", "-ar", str(P_.framerate), "-ac", "1"]
            r_ = subprocess.run([settings.ffmpeg(), "-nostdin", "-v", "error"] + fmt_ + ["-i", "-", "-af", chain_] + fmt_ + ["-"], input=x_[i0_:i1_].tobytes(), capture_output=True, check=True)
            y_ = np.frombuffer(r_.stdout, np.int16).astype(np.float32); m_ = min(len(y_), i1_ - i0_); k_ = int(0.008 * P_.framerate)
            g_ = np.ones(m_); g_[:k_] = np.linspace(0, 1, k_); g_[-k_:] = np.linspace(1, 0, k_)
            x_[i0_:i0_ + m_] = (y_[:m_] * g_ + x_[i0_:i0_ + m_] * (1 - g_)).astype(np.int16)
        keep = []; pos = 0
        for a_, b_, t_ in sorted(cuts, key=lambda c: c[2]):
            i_ = int(t_ * P_.framerate); keep.append(x_[pos:i_]); pos = i_ + round((b_ - a_ + 1) / FPS * P_.framerate)
        keep.append(x_[pos:]); NARR = os.path.join(here, "voice", "_narration_cut.wav")
        with wave.open(NARR, "wb") as o_: o_.setparams(P_); o_.writeframes(np.concatenate(keep).tobytes())
    add(NARR, H, (f"atrim=start={S0:.4f},asetpts=PTS-STARTPTS," if S0 else "") + "loudnorm=I=-15:TP=-1.5:LRA=7")
    for e in ev:
        f, name, db = e[:3]; ln = e[3] if len(e) > 3 else 4.0           # 4-й элемент — сколько секунд звука оставить
        p = _sfx_path(name)
        if f < FS: continue                                           # звук вырезанного вступления
        if not os.path.exists(p): print("missing", name); continue
        fd = 0.15 if ln < 1.5 else 0.4                                # длинный звук — мягкий хвост
        add(p, H + (NF(f) - 1) / FPS - S0, f"atrim=0:{ln},afade=t=out:st={max(0.0, ln - fd):.2f}:d={fd},volume={db - peak(p):.1f}dB")
    # музыка и фоны — в numpy, две дорожки (десятки кусков — не десятки входов ffmpeg)
    HWm = json.load(open(HWJ, encoding="utf8")) if HOOK else []
    def tw(w):                                                        # None — с начала; ("h", i) — слово хука i; иначе слово истории
        if w is None: return 0.0
        if isinstance(w, tuple): return HWm[w[1]]["t0"]
        return max(H, H + (NF(FW(w)) - 1) / FPS - S0)
    mus = np.zeros((int((dur + 1) * SR), 2), np.float32); used = []
    for k, (w, name, off, lufs) in enumerate(music):
        if not name: continue
        track = os.path.join(settings.MUSIC_DIR or "", name + ".mp3")
        if not os.path.exists(track): print("missing music", name); continue
        a = tw(w); b = tw(music[k + 1][0]) if k + 1 < len(music) else dur
        if b <= a: continue                                           # блок целиком во вырезанном вступлении
        nxt_silent = k + 1 < len(music) and music[k + 1][1] is None
        a0 = max(0.0, a - 0.12); b0 = b + (0.04 if nxt_silent else 0.12)
        _place(mus, _dec(track, off, b0 - a0, lufs), a0, 0.25 if w is not None else 0.3, 0.08 if nxt_silent else 0.25)
        used.append(name)
    if used: add(_track(mus, os.path.join(here, "_music.wav")), 0, "anull")
    S = json.load(open(os.path.join(here, "shots.json"))); lab = {}
    for a_, b_, _, loc in S:
        for f in range(a_, b_ + 1): lab[f] = amb_label(f, loc) if amb_label else loc
    amb = np.zeros_like(mus); runs = []
    for f in range(FS, last + 1):
        if f in CUT: continue
        l_ = lab.get(f)
        if runs and runs[-1][0] == l_: runs[-1][2] = f
        else: runs.append([l_, f, f])
    for l_, a_, b_ in runs:
        if l_ is None or l_ not in B_: continue
        nm, lufs = B_[l_]; path = nm if os.path.isabs(nm) else EL(nm)
        if not os.path.exists(path): continue
        t0 = H + (NF(a_) - 1) / FPS - S0; ln = (NF(b_) - NF(a_) + 1) / FPS
        _place(amb, _dec(path, (t0 * 7.3) % 8.0, ln, lufs), t0, 0.06, 0.06)
    add(_track(amb, os.path.join(here, "_amb.wav")), 0, "anull")
    flt.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=longest,alimiter=limit=0.89:level=disabled,atrim=0:{dur:.3f}[a]")
    vf = "scale=1080:1440:flags=lanczos"
    if settings.LOOK == "rich":                            # colour pass of the rich picture, before the captions
        import look_grade; vf += "," + look_grade.GRADE
    if CAPS:
        ass = os.path.join(here, "caps.ass")
        wj = os.path.join(here, "voice", "words.json")
        if S0:                                                        # субтитры истории без вырезанного вступления
            wj = os.path.join(here, "voice", "_words_body.json")
            json.dump([dict(w, t0=w["t0"] - S0, t1=w["t1"] - S0) for w in W[body_from:]], open(wj, "w", encoding="utf8"))
        if cuts:                                                      # субтитры: слова после реза раньше на длину реза
            wj = os.path.join(here, "voice", "_words_cut.json"); W2 = []
            for w_ in W:
                d_ = sum((b_ - a_ + 1) / FPS for a_, b_, t_ in cuts if w_["t0"] >= t_)
                W2.append(dict(w_, t0=round(w_["t0"] - d_, 3), t1=round(w_["t1"] - d_, 3)))
            json.dump(W2, open(wj, "w", encoding="utf8"))
        srcs = ([HWJ + "@0"] if HOOK else []) + [wj + f"@{H:.4f}"]
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(ST, "tools", "captions.py"), ass, "1080", "1440"] + srcs, check=True)
        vf += ",ass=caps.ass"
    args += ["-filter_complex", ";".join(flt), "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
             "-vf", vf, "-c:a", "aac", "-b:a", "192k", "-t", f"{dur:.3f}", OUTV]
    subprocess.run(args, check=True, cwd=here)
    print("built", OUTV, f"{dur:.2f}s (hook {H:.2f}s)", len(mix), "audio layers")
    print("MUSIC:", "; ".join(os.path.basename(t) for t in dict.fromkeys(used)))
