# captions.py — субтитры: по одному слову, жёлтые с толстой чёрной обводкой, по центру кадра (чуть ниже
# середины), слово «выпрыгивает» (масштаб 70 → 108 → 100 %); слова КАПСОМ в тексте — акцент: крупнее и белые с красной обводкой.
#   python -X utf8 captions.py <out.ass> <W> <H> <words.json>[@сдвиг_с[@с_какого_слова]] [<words2.json>@сдвиг_с ...]
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings

def clean(w):
    w = re.sub(r"[\"“”.,!?:;…]", "", w).replace("...", "")
    return w.strip()

def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def build(out, W, H, sources):
    words = []
    for src in sources:
        path, off, start = (src.split("@") + ["0", "0"])[:3]; off = float(off or 0)
        for w in json.load(open(path, encoding="utf8"))[int(start or 0):]: words.append((w["t0"] + off, w["t1"] + off, w["w"]))
    words.sort()
    fs = round(W * 0.12); emph = round(W * 0.155); y = round(H * 0.77)   # ниже рта на крупных планах (липсинк виден)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: W,{settings.CAPTION_FONT},{fs},&H0033E1FF,&H000000FF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,{round(fs * 0.13)},{round(fs * 0.05)},5,40,40,40,1
Style: E,{settings.CAPTION_FONT},{emph},&H00FFFFFF,&H000000FF,&H001A1AE0,&H64000000,0,0,0,0,100,100,0,0,1,{round(emph * 0.13)},{round(emph * 0.05)},5,40,40,40,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []; prev = 0.0
    for i, (t0, t1, w) in enumerate(words):
        txt = clean(w)
        if not txt: continue
        t0 = max(t0, prev)
        nxt = words[i + 1][0] if i + 1 < len(words) else t1 + 0.35
        end = max(t0 + 0.14, min(nxt, t1 + 0.45)); prev = end
        caps = sum(c.isupper() for c in txt) >= 2 and txt.upper() == txt and txt.lower() != txt
        st = "E" if caps else "W"
        pop = r"{\pos(%d,%d)\fscx70\fscy70\t(0,70,\fscx108\fscy108)\t(70,130,\fscx100\fscy100)}" % (W // 2, y)
        ev.append(f"Dialogue: 0,{ts(t0)},{ts(end)},{st},,0,0,0,,{pop}{txt if caps else txt.lower()}")
    open(out, "w", encoding="utf8").write(head + "\n".join(ev) + "\n")
    print("captions", len(ev), "->", out)

if __name__ == "__main__":
    build(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:])
