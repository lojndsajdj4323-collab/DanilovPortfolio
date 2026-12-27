# Segment workflow (user 2026-11-27): the video is made in parts of 9-12 s. Claude builds part 1, the user approves it,
# then part 2 is written, and so on. No whole drafts: every part is its own video. The final is rendered whole on the PC.
#   my/.venv/bin/python my/qa/seg.py plan   <EP> [min_s=9] [max_s=12]   -> <ep>/segments.json (edit by hand if needed)
#   my/.venv/bin/python my/qa/seg.py check  <EP> <N>                    -> 3 stills per shot + geometry QA, BEFORE rendering
#   my/.venv/bin/python my/qa/seg.py render <EP> <N> [k,k,...]          -> render the part (or only these shots), build, cut
# Outputs in <ep>/qa/: segN_stills_XX.jpg (start/mid/end of every shot + geometry flags under each row), geo_segN_<loc>.txt,
# and <ep>/segments/<EP>_partN.mp4 (+ segN_view.jpg: 4 frames per second with captions, as a viewer sees it).
# Run from ~/Downloads/RobloxToongineer. One Blender at a time.
import json, os, subprocess, sys, glob
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))    # ~/Downloads/RobloxToongineer
MY = os.path.join(ROOT, "my"); ENG = os.path.join(ROOT, "engine"); QA = os.path.join(MY, "qa")
FPS = 30
FF = os.path.join(MY, "mac", "bin", "ffmpeg")


def env():
    e = dict(os.environ); e["STUDIO_ROOT"] = ENG
    e["PATH"] = os.path.join(MY, "mac", "bin") + ":/opt/homebrew/bin:" + e.get("PATH", "")
    for ln in open(os.path.join(MY, ".env")):
        ln = ln.strip()
        if not ln or ln.startswith("#") or "=" not in ln: continue
        k, v = ln.split("=", 1)
        if k.startswith("ELEVENLABS") or "KEY" in k.upper() or "TOKEN" in k.upper(): continue
        e.setdefault(k, v.strip().strip('"').strip("'"))
    return e


ENV = env(); BL = ENV.get("BLENDER_EXE", "/path/to/Blender")


def ep_dir(ep):
    d = glob.glob(os.path.join(MY, "episodes", ep + "*"))
    if not d: sys.exit(f"no episode {ep}")
    return d[0]


def words(E):
    W = json.load(open(os.path.join(E, "voice", "words.json"))); return W["words"] if isinstance(W, dict) else W


def hook_len(E):
    h = os.path.join(E, "hook_frames")
    return len([f for f in os.listdir(h) if f.endswith(".png")]) / FPS if os.path.isdir(h) else 0.0


def hook_locs(E):
    for ln in open(os.path.join(E, "animate.py")):
        if ln.startswith("HOOK_LOCS"): return [x.strip(" \"'") for x in ln.split("[", 1)[1].split("]")[0].split(",") if x.strip(" \"'")]
    return []


def plan(E, lo=9.0, hi=12.0):
    W = words(E); S = json.load(open(os.path.join(E, "shots.json")))
    starts = sorted({a for a, b, l, loc in S}); last = S[-1][1]
    ends = [i for i, w in enumerate(W) if w["w"].rstrip('"\'').endswith((".", "!", "?"))]
    segs = []; f0 = 1; t0 = 0.0
    while f0 <= last:
        best = None
        for i in ends:
            nxt = round(W[i + 1]["t0"] * FPS) + 1 if i + 1 < len(W) else last + 1
            fb = min(starts, key=lambda s: abs(s - nxt)) if nxt <= last else last + 1   # cut on a shot start
            dur = (fb - f0) / FPS
            if fb <= f0: continue
            score = 0 if lo <= dur <= hi else min(abs(dur - lo), abs(dur - hi))
            if best is None or score < best[0] or (score == best[0] and dur > best[2]): best = (score, fb, dur)
            if dur > hi + 4: break
        fb = best[1] if best else last + 1
        if (last + 1 - fb) / FPS < lo * 0.6: fb = last + 1        # a short tail joins the last part
        ks = [k for k, (a, b, l, loc) in enumerate(S) if a >= f0 and b < fb]
        segs.append({"n": len(segs) + 1, "f0": f0, "f1": fb - 1, "sec": round((fb - f0) / FPS, 2), "shots": ks,
                     "text": " ".join(w["w"] for w in W if f0 <= round(w["t0"] * FPS) + 1 < fb)})
        f0 = fb
    json.dump(segs, open(os.path.join(E, "segments.json"), "w"), indent=1, ensure_ascii=False)
    for s in segs: print(f"part {s['n']}: frames {s['f0']}-{s['f1']} ({s['sec']} s, shots {s['shots'][0]}-{s['shots'][-1]}): {s['text'][:90]}")


def seg(E, n):
    return next(s for s in json.load(open(os.path.join(E, "segments.json"))) if s["n"] == n)


def blender(E, args, log):
    with open(log, "w") as fh:
        subprocess.run([BL, "-b", "-P", os.path.join(E, "animate.py"), "--"] + args, env=ENV, stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=E)
    t = open(log, errors="replace").read()
    for ln in t.splitlines():
        if ln.startswith(("JAM ", "Traceback")) or "Error" in ln[:40]: print("  ", ln[:160])
    return t


def geo(E, ep, loc, f0, f1, tag):
    blend = os.path.join(E, f"{os.path.basename(E).split('-')[0]}_{loc}.blend")
    e = dict(ENV); e["QA_TAG"] = tag
    subprocess.run([BL, "-b", blend, "-P", os.path.join(QA, "qa_geo.py"), "--", E, loc, "3", f"{f0}-{f1}"], env=e,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    p = os.path.join(E, "qa", f"geo_{tag}{loc}.txt")
    return open(p).read().splitlines() if os.path.exists(p) else []


def check(E, ep, n):
    s = seg(E, n); S = json.load(open(os.path.join(E, "shots.json"))); W = words(E)
    out = os.path.join(E, "qa", f"seg{n}_stills"); os.makedirs(out, exist_ok=True)
    locs = {}
    for k in s["shots"]:
        a, b, lab, loc = S[k]; locs.setdefault(loc, []).extend([min(b, a + 2), (a + b) // 2, max(a, b - 2)])
    flags = {}
    for loc, fr in locs.items():
        print(f"== {loc}: {len(fr)} stills")
        blender(E, [out, loc, ENV.get("DRAFT_RES", "35"), "8", "frames:" + ",".join(map(str, sorted(set(fr))))], os.path.join(E, "qa", f"log_seg{n}_{loc}.txt"))
        lines = geo(E, ep, loc, s["f0"], s["f1"], f"seg{n}_")
        if lines: print("  " + lines[0])
        for ln in lines[1:]:
            p = ln.split()
            if len(p) > 2 and p[1] == "shot" and p[0] not in ("MINOR", "CONTACT"): flags.setdefault(int(p[2]), []).append(" ".join([p[0]] + p[4:6]))
    sheets(E, n, s, S, W, out, flags)


def sheets(E, n, s, S, W, out, flags):
    font = ImageFont.load_default(size=15) if hasattr(ImageFont, "load_default") else None
    tw, th = 210, 280; rows_per = 5; rows = []
    for k in s["shots"]:
        a, b, lab, loc = S[k]
        ims = []
        for f in (min(b, a + 2), (a + b) // 2, max(a, b - 2)):
            p = os.path.join(out, f"f{f:04d}.png")
            ims.append(Image.open(p).convert("RGB").resize((tw, th)) if os.path.exists(p) else Image.new("RGB", (tw, th), (60, 0, 60)))
        said = " ".join(w["w"] for w in W if a <= round(w["t0"] * FPS) + 1 <= b)
        rows.append((k, lab, loc, a, b, ims, said, flags.get(k, [])))
    for i in range(0, len(rows), rows_per):
        part = rows[i:i + rows_per]; side = 420
        sh = Image.new("RGB", (3 * tw + side, th * len(part)), (24, 24, 28)); d = ImageDraw.Draw(sh)
        for r, (k, lab, loc, a, b, ims, said, fl) in enumerate(part):
            for j, im in enumerate(ims): sh.paste(im, (j * tw, r * th))
            y = r * th + 6; x = 3 * tw + 10
            d.text((x, y), f"shot {k}  {lab}  {loc}  f{a}-{b}", fill=(255, 230, 120), font=font); y += 22
            for ln in wrap(said, 46)[:4]: d.text((x, y), ln, fill=(230, 230, 230), font=font); y += 19
            y += 6
            for ln in (fl or ["geometry: clean"])[:7]: d.text((x, y), ln[:52], fill=(255, 110, 110) if fl else (120, 220, 120), font=font); y += 19
        p = os.path.join(E, "qa", f"seg{n}_stills_{i // rows_per + 1:02d}.jpg"); sh.save(p, quality=88); print("SHEET", p)


def wrap(t, w):
    out = [""]
    for x in t.split():
        if len(out[-1]) + len(x) + 1 > w: out.append("")
        out[-1] = (out[-1] + " " + x).strip()
    return out


def render(E, ep, n, only=None):
    s = seg(E, n); S = json.load(open(os.path.join(E, "shots.json")))
    res, spp = ENV.get("DRAFT_RES", "35"), ENV.get("DRAFT_SPP", "12")
    want = [k for k in s["shots"] if not only or k in only]
    if n == 1 and not only:
        for loc in hook_locs(E):
            print(f"== hook {loc}"); blender(E, [os.path.join(E, "hook_frames"), loc, res, spp, "hook"], os.path.join(E, f"log_hook_{loc}.txt"))
    byloc = {}
    for k in want: byloc.setdefault(S[k][3], []).append(k)
    for loc, ks in byloc.items():
        print(f"== {loc}: shots {ks}")
        blender(E, [os.path.join(E, "draft"), loc, res, spp, "shots:" + ",".join(map(str, ks))], os.path.join(E, f"logS_{loc}.txt"))
    full = os.path.join(E, "_segfull.mp4"); hk = ["hook_frames"] if hook_locs(E) and os.path.isdir(os.path.join(E, "hook_frames")) else []
    subprocess.run([ENV.get("PYTHON_EXE", "python3"), "-X", "utf8", "build.py", "draft", "_segfull.mp4"] + hk, cwd=E, env=ENV, stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    H = hook_len(E) if hk else 0.0
    t0 = 0.0 if n == 1 else H + (s["f0"] - 1) / FPS
    last = json.load(open(os.path.join(E, "segments.json")))[-1]["n"] == n
    t1 = None if last else H + s["f1"] / FPS
    os.makedirs(os.path.join(E, "segments"), exist_ok=True); o = os.path.join(E, "segments", f"{os.path.basename(E).split('-')[0]}_part{n}.mp4")
    cmd = [FF, "-nostdin", "-v", "error", "-y", "-ss", f"{t0:.3f}", "-i", full] + (["-t", f"{t1 - t0:.3f}"] if t1 else []) + \
          ["-c:v", "libx264", "-crf", "20", "-preset", "fast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", o]
    subprocess.run(cmd, check=True)
    v = os.path.join(E, "qa", f"seg{n}_view.jpg"); os.makedirs(os.path.dirname(v), exist_ok=True)
    subprocess.run([FF, "-nostdin", "-v", "error", "-y", "-i", o, "-vf", "fps=4,scale=180:240,tile=10x6", "-frames:v", "1", "-q:v", "4", v])
    print("PART", o); print("VIEW", v)


if __name__ == "__main__":
    cmd, ep = sys.argv[1], sys.argv[2]; E = ep_dir(ep)
    if cmd == "plan": plan(E, *(float(x) for x in sys.argv[3:5]))
    elif cmd == "check": check(E, ep, int(sys.argv[3]))
    elif cmd == "render": render(E, ep, int(sys.argv[3]), {int(x) for x in sys.argv[4].split(",")} if len(sys.argv) > 4 else None)
    else: sys.exit(__doc__)
