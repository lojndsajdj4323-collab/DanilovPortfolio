# V216 build: picture from the engine (captions + look grade), sound = the user's own mix audio_in/HussNightmareMus.MP3
# (voice + music, same timing as HussNightMareNoMus.MP3). No hook, no final card, no music of ours.
#   python -X utf8 build.py <frames_dir> <out.mp4>
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.environ["STUDIO_ROOT"], "tools"))
import epbuild as B
import look_grade, looks as LK; look_grade.GRADE = LK.GRADES[LK.choice()]
MIX = os.path.join(HERE, "audio_in", "mix.wav")
# ---- 9:16 (file ASPECT = "9x16"): the engine build scales to 1080x1440 and writes 1440-high captions. Rewrite those two calls
# of epbuild (its own subprocess name only) to 1080x1920; captions sit at y = 0.70 H (= where 0.77 of the 3:4 picture was, and
# above the Shorts/TikTok buttons).
def _pills(t):
    """REF1 UI pills (LAP n / counters): dark capsules top-centre (pills.json from src/pills.py)."""
    p = os.path.join(HERE, "pills.json")
    if not os.path.exists(p): return t
    import json as _j
    P = _j.load(open(p)); fn = t.split("Style: W,")[1].split(",")[0]
    def ts(x): x = max(0.0, x); return f"{int(x // 3600)}:{int(x // 60) % 60:02d}:{x % 60:05.2f}"
    st = f"Style: P,{fn},62,&H00FFFFFF,&H000000FF,&H00301E10,&H00301E10,1,0,0,0,100,100,1,0,3,16,0,8,40,40,150,1\n"
    t = t.replace("\n[Events]", "\n" + st.rstrip("\n") + "\n\n[Events]", 1) if "\n[Events]" in t else t
    ev = "".join(f"Dialogue: 2,{ts(a)},{ts(b)},P,,0,0,0,,{x}\n" for a, b, x in P)
    return t.rstrip("\n") + "\n" + ev


_ASP = os.path.join(HERE, "ASPECT")
if os.path.exists(_ASP) and open(_ASP).read().strip() == "9x16":
    class _SP916:
        def __getattr__(self, n): return getattr(subprocess, n)
        def run(self, args, *a, **k):
            if isinstance(args, list):
                cap = any(str(x).endswith("captions.py") for x in args)
                args = [x.replace("scale=1080:1440:", "scale=1080:1920:") if isinstance(x, str) else x for x in args]
                if cap: args = [("1920" if x == "1440" else x) for x in args]
                r = subprocess.run(args, *a, **k)
                if cap:
                    ass = args[args.index("1920") - 2]; t = open(ass, encoding="utf8").read()
                    t = t.replace("\\pos(540,%d)" % round(1920 * 0.77), "\\pos(540,%d)" % round(1920 * 0.70))
                    t = t.replace("&H0033E1FF", "&H00FFFFFF")          # REF1: white word, black outline (was yellow)
                    t = _pills(t)
                    open(ass, "w", encoding="utf8").write(t)
                    print("ASPECT 9x16: captions 1080x1920 at y", round(1920 * 0.70))
                return r
            return subprocess.run(args, *a, **k)
    B.subprocess = _SP916()
# ---- V217: the picture runs ~2.2 s past the last word (music-up ending in mix.wav); epbuild trims at the last word + 4 frames,
# so its own words list gets the last word stretched to the end of the rendered frames (captions are made from the file, unchanged).
import json as _json
class _JS:
    def __getattr__(self, n): return getattr(_json, n)
    def load(self, fh, *a, **k):
        d = _json.load(fh, *a, **k)
        if isinstance(d, list) and d and isinstance(d[-1], dict) and "t1" in d[-1] and str(getattr(fh, "name", "")).endswith(os.path.join("voice", "words.json")):
            d[-1] = dict(d[-1], t1=max(d[-1]["t1"], 131.3))
        return d
B.json = _JS()
argv = list(sys.argv)
argv[1] = argv[1] if os.path.isabs(argv[1]) else os.path.join(HERE, argv[1])
B.run(HERE, music=[], ev=[], hook_sfx=[], beds={}, inserts=[], argv=argv)
outv = os.path.join(HERE, argv[2]); tmp = outv + ".mix.mp4"
ff = B.settings.ffmpeg()
subprocess.run([ff, "-nostdin", "-v", "error", "-y", "-i", outv, "-i", MIX, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-shortest", tmp], check=True)
os.replace(tmp, outv); print("audio = mix.wav")

