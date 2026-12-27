# Face frames from the user's Playtime face pack (thin-line Roblox faces) instead of the engine's emoji faces.
# Same input as the engine (faces_w.json + voice): writes faces_pack/<who>/face_NNNN.png; talking = two faces of one mood alternate.
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "face_lib")            # the used faces travel with the episode
if not os.path.isdir(LIB): LIB = os.path.expanduser("~/Downloads/RyexRBLX_Shorts/ASSET_LIBRARY/ROBLOX_FACE_PACKS")
IDS = {e["key"]: e["id"] for e in json.load(open(os.path.join(LIB, "faces.json")))}
MAP = {"neutral": "072", "smile": "051", "happy": "060", "laugh": "009", "excited": "061", "surprised": "027", "shock": "006",
       "scream": "058", "sad": "025", "cry": "032", "scared": "037", "nervous": "036", "think": "038", "annoyed": "070",
       "angry": "020", "sly": "062", "bored": "070", "disgust": "050", "sleep": "125", "evil": "104", "blank": "023", "none": "none",
       "whistle": "051w", "whistle2": "062w"}
GPT = ["embarrassed", "sleepy", "skeptical", "smug", "determined", "confused", "disgusted", "nervous_sweat", "cringe", "side_eye", "pout",
       "in_love", "cry_laugh", "evil_grin", "dizzy", "jaw_drop", "starstruck", "rage", "whistle_innocent", "kissy", "nauseous",
       "dead_inside", "panic", "sob_loud", "smile2", "happy2", "shock2", "scared2", "angry2", "sad2", "surprised2", "laugh2", "wink",
       "think2", "nervous2", "excited2"]
MAP.update({n: "g:" + n for n in GPT})                                         # 2026-12-04: +36 emotions (faces_gpt)
TALK = {"cry": "050", "sad": "093", "smile": "060", "happy": "009", "neutral": "060", "think": "023", "scared": "058", "nervous": "050",
        "angry": "044", "shock": "027", "surprised": "039", "scream": "039", "excited": "009", "laugh": "057", "sly": "104"}
BLINK = os.environ.get("BLINK", "1") != "0"
NOBLINK = {"sleep", "none", "laugh", "blank", "embarrassed", "sleepy", "disgusted", "cringe", "in_love", "cry_laugh", "dizzy",
           "starstruck", "kissy", "nauseous", "dead_inside", "sob_loud", "happy2", "laugh2", "wink", "excited2"}
TEARS = set()          # the pack's cry face already has its own tears; drawn ones doubled them
FPS = 30; SIZE = 768; CACHE = {}


def _base(code):
    if code == "none": return Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))      # V214: the man with no face
    if code.startswith("g:"):                                                    # ChatGPT faces (my/faces_gpt/lib, travel in face_lib/gpt)
        gp = os.path.join(LIB, "gpt", code[2:] + ".png")
        if not os.path.exists(gp): gp = os.path.join(H, "..", "..", "faces_gpt", "lib", code[2:] + ".png")
        im = Image.open(gp).convert("RGBA")
    else:
        im = Image.open(os.path.join(LIB, "previews", IDS["playtime_" + code] + ".png")).convert("RGBA")
    big = im.resize((int(SIZE * 0.86),) * 2, Image.LANCZOS)
    a = np.asarray(big.getchannel("A"), dtype=np.float32) / 255.0      # crisp the up-scaled line art
    a = np.clip((a - 0.5) * 2.6 + 0.5, 0, 1); big.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    c = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0)); c.alpha_composite(big, ((SIZE - big.size[0]) // 2, int(SIZE * 0.02)))
    return c


def _mouth_box(c):
    """The mouth = the lowest band of ink: from the bottom-most ink row up to the first empty gap of 8+ rows."""
    a = np.asarray(c.getchannel("A")) > 128; rows = a.sum(1)
    ink = [y for y in range(SIZE) if rows[y] >= 3]
    if not ink: return None
    bot = ink[-1]; y = bot; gap = 0
    while y > SIZE * 0.3:
        gap = gap + 1 if rows[y] < 3 else 0
        if gap >= 8: break
        y -= 1
    top = y + gap
    ys, xs = np.nonzero(a[top:bot + 1])
    return xs.min(), top + ys.min(), xs.max(), top + ys.max()


def talk_face(c, level):
    """Same eyes and brows, only the mouth changes: the emotion's own mouth is erased and an open mouth drawn in its place."""
    box = _mouth_box(c)
    if box is None or level == 0: return c
    x0, y0, x1, y1 = box; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    out = c.copy(); px = out.load()
    for y in range(max(0, y0 - 6), min(SIZE, y1 + 7)):
        for x in range(max(0, x0 - 6), min(SIZE, x1 + 7)): px[x, y] = (0, 0, 0, 0)
    w = min(max((x1 - x0) * 0.8, SIZE * 0.24), SIZE * 0.32); h = w * (0.72 if level == 2 else 0.42); lw = int(SIZE * 0.022)
    cy = min(cy, SIZE * 0.80 - h / 2)
    d = ImageDraw.Draw(out)
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=h * 0.48, fill=(70, 14, 24, 255), outline=(0, 0, 0, 255), width=lw)
    tw, th = w * 0.5, h * 0.36
    d.ellipse([cx - tw / 2, cy + h / 2 - lw - th, cx + tw / 2, cy + h / 2 - lw + th * 0.4], fill=(226, 110, 120, 255))
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=h * 0.48, outline=(0, 0, 0, 255), width=lw)
    return out


def whistle_face(c):
    """V009: puckered lips — the emotion's own mouth is erased, a small round 'o' drawn a bit to the side."""
    box = _mouth_box(c)
    if box is None: return c
    x0, y0, x1, y1 = box; cx, cy = (x0 + x1) / 2 + SIZE * 0.03, (y0 + y1) / 2
    out = c.copy(); px = out.load()
    for y in range(max(0, y0 - 6), min(SIZE, y1 + 7)):
        for x in range(max(0, x0 - 6), min(SIZE, x1 + 7)): px[x, y] = (0, 0, 0, 0)
    r = SIZE * 0.05; lw = int(SIZE * 0.022); d = ImageDraw.Draw(out)
    d.ellipse([cx - r, cy - r * 1.1, cx + r, cy + r * 1.1], fill=(70, 14, 24, 255), outline=(0, 0, 0, 255), width=lw)
    return out


def _eyes(c):
    """The two eye blobs: the biggest ink component in the left / right half above the mouth. None when not found."""
    a = np.asarray(c.getchannel("A")) > 128
    mb = _mouth_box(c); top = (mb[1] - 6) if mb else int(SIZE * 0.6)
    k = 4; sm = a[:top - top % k].reshape(-1, k, SIZE // k, k).any(axis=(1, 3))      # 1/4 scale grid for labelling
    lab = np.zeros(sm.shape, np.int32); n = 0; comps = []
    for y0, x0 in zip(*np.nonzero(sm)):
        if lab[y0, x0]: continue
        n += 1; st = [(y0, x0)]; lab[y0, x0] = n; pts = []
        while st:
            y, x = st.pop(); pts.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, x + dx
                if 0 <= yy < sm.shape[0] and 0 <= xx < sm.shape[1] and sm[yy, xx] and not lab[yy, xx]: lab[yy, xx] = n; st.append((yy, xx))
        ys = [p[0] for p in pts]; xs = [p[1] for p in pts]
        comps.append((len(pts), min(xs) * k, min(ys) * k, (max(xs) + 1) * k, (max(ys) + 1) * k, n))
    out = []
    for side in (0, 1):
        cand = [cc for cc in comps if ((cc[1] + cc[3]) / 2 < SIZE / 2) == (side == 0)]
        if not cand: return None
        big = max(cc[0] for cc in cand)
        cand = [cc for cc in cand if cc[0] >= 0.3 * big and (cc[4] - cc[2]) >= 0.45 * (cc[3] - cc[1])]   # blobs, not brow strokes
        if not cand: return None
        best = max(cand, key=lambda cc: (cc[2] + cc[4]) / 2)                       # the eye sits under the brow
        out.append((best, lab == best[5]))
    return out, k


def blink_face(c, phase):
    """phase 1 = half closed, 2 = closed. Eyes already narrow (laugh arcs, sleepy) stay as they are."""
    e = _eyes(c)
    if not e: return c
    (L, mL), (R, mR) = e[0]; k = e[1]
    if any((cc[4] - cc[2]) < 0.45 * (cc[3] - cc[1]) for cc in (L, R)): return c          # already closed / slits
    out = c.copy(); lw = int(SIZE * 0.022); d = ImageDraw.Draw(out)
    for cc, m in ((L, mL), (R, mR)):
        x0, y0, x1, y1 = cc[1:5]
        full = np.kron(m, np.ones((k, k), bool)); pad = np.zeros((SIZE, SIZE), bool); pad[:full.shape[0], :full.shape[1]] = full
        crop = c.crop((x0, y0, x1, y1))
        A_ = np.asarray(out).copy(); A_[pad] = 0; out = Image.fromarray(A_); d = ImageDraw.Draw(out)
        cy = (y0 + y1) / 2 + (y1 - y0) * 0.12
        if phase == 1:
            h = max(4, int((y1 - y0) * 0.42)); sq = crop.resize((x1 - x0, h), Image.LANCZOS)
            out.alpha_composite(sq, (x0, int(cy - h / 2)))
        else:
            w = (x1 - x0); d.arc([x0 + w * 0.05, cy - w * 0.28, x1 - w * 0.05, cy + w * 0.22], 20, 160, fill=(0, 0, 0, 255), width=lw)
    return out


def face(code, tears=False, level=0, blink=0):
    k = (code, tears, level, blink)
    if k in CACHE: return CACHE[k]
    if code.endswith("w"): c = whistle_face(_base(code[:-1])); level = 0
    else: c = _base(code)
    if blink and code != "none": c = blink_face(c, blink)
    if level: c = talk_face(c, level)
    if tears:
        d = ImageDraw.Draw(c)
        for x in (0.33, 0.67):
            cx = SIZE * x; y0 = SIZE * 0.37
            d.rounded_rectangle([cx - SIZE * 0.025, y0, cx + SIZE * 0.025, y0 + SIZE * 0.22], radius=SIZE * 0.025, fill=(90, 170, 245, 235))
    CACHE[k] = c; return c


def loudness():
    """Per-frame voice level 0..1 from narration.wav (drives how wide the mouth opens)."""
    import wave
    wf = wave.open(os.path.join(H, "voice", "narration.wav")); sr = wf.getframerate(); n = wf.getnframes(); ch = wf.getnchannels()
    x = np.frombuffer(wf.readframes(n), dtype=np.int16).astype(np.float32)
    if ch > 1: x = x.reshape(-1, ch).mean(1)
    hop = sr // FPS; m = len(x) // hop; r = np.sqrt((x[:m * hop].reshape(m, hop) ** 2).mean(1))
    return r / (np.percentile(r, 95) + 1e-6)


LOUD = loudness()


W = json.load(open(os.path.join(H, "voice", "words.json")))
spec = json.load(open(os.path.join(H, "faces_w.json"))); talk = spec.get("_talk", {})
N = max(round(W[-1]["t1"] * FPS) + 1 + 90, max([f for v in spec.get("_frames", {}).values() for f, _ in v] + [0]) + 220)
only = sys.argv[1].split(",") if len(sys.argv) > 1 else None
for who, keys in spec.items():
    if who.startswith("_") or (only and who not in only): continue
    out = os.path.join(H, "faces", who); os.makedirs(out, exist_ok=True)      # Mac: "faces" links to faces_pack; PC: a real folder
    ks = sorted([(max(1, round(W[w]["t0"] * FPS) + 1), e) for w, e, _ in keys] + [(f, e) for f, e in spec.get("_frames", {}).get(who, [])])   # V009: exact-frame keys
    rng = [(round(W[a]["t0"] * FPS) - 1, round(W[b]["t1"] * FPS) + 2) for a, b in talk.get(who, [])]
    rng += [tuple(x) for x in spec.get("_talkf", {}).get(who, [])]           # V215: non-word sounds (the "Ahh"s) by frame
    saved = {}
    import random as _r                                                       # blinks: every 2.6-4.2 s, own rhythm per character
    rr = _r.Random(sum(map(ord, who))); BL = {}; f_ = rr.randint(20, 90)
    while f_ < N:
        for i, ph in enumerate((1, 2, 2, 1)): BL[f_ + i] = ph
        f_ += rr.randint(78, 126)
    for (fa, ea), (fb, eb) in zip(ks, ks[1:]):          # a face must hold: no meaningless flicker between emotions
        if fb - fa < 20 and ea != eb: print("WARN", who, "emotion changes again after", fb - fa, "frames:", ea, "->", eb)
    for f in range(1, N + 1):
        emo = [e for f0, e in ks if f0 <= f]; emo = emo[-1] if emo else ks[0][1]
        lv = 0
        if any(a <= f <= b for a, b in rng):
            v = LOUD[min(len(LOUD) - 1, max(0, (f - 1) // 3 * 3))]          # hold each mouth shape 3 frames: no flicker
            lv = 2 if v > 0.55 else 1 if v > 0.18 else 0
        key = (MAP.get(emo, "072"), emo in TEARS, lv, BL.get(f, 0) if BLINK and emo not in NOBLINK else 0)
        p = os.path.join(out, f"face_{f:04d}.png")
        if os.path.exists(p): os.remove(p)
        if key in saved: os.link(saved[key], p)
        else: face(*key).save(p); saved[key] = p
    print("faces_pack", who, len(saved), "unique")
