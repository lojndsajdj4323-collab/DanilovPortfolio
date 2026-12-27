# V218: clothing textures for the "lib" cast entries (library outfit, magenta skin -> the character's skin, optional recolour)
# -> tex/<who>_<part>.png (Blender has no PIL). "look" entries use my/castlooks/tex as they are.
#   gold: the white suit -> gold (shading kept); also tex/gold_shirt_* = the man without his jacket (dark shirt, gold trousers).
import os, sys, numpy as np
from PIL import Image
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, H)
from cast_v218 import CAST, SKIN, GOLD
LIB = os.path.join(H, "..", "..", "outfits_gpt", "lib"); TX = os.path.join(H, "tex"); os.makedirs(TX, exist_ok=True)


def skin_mask(a): return (a[..., 0] > 200) & (a[..., 2] > 200) & (a[..., 1] < 60)


def gold(a, skin):
    f = a.astype(np.float32); lum = f.mean(axis=2); sat = f.max(axis=2) - f.min(axis=2)
    m = (lum > 120) & (sat < 40) & ~skin
    g = np.array(GOLD, np.float32) / 255.0; k = np.clip((lum / 255.0) ** 1.6 * 1.25, 0, 1.15)[..., None]
    out = f.copy(); out[m] = np.clip(g * 255 * k, 0, 255)[m]
    return out.astype(np.uint8)


n = 0
for who, c in CAST.items():
    if c["kind"] != "lib": continue
    parts = c.get("parts") or {}
    for part in ("torso", "arms", "legs"):
        a = np.asarray(Image.open(f"{LIB}/{parts.get(part, c['outfit'])}_{part}.png").convert("RGB")).copy()
        sk = skin_mask(a)
        if c.get("recolor") == "gold": a = gold(a, sk)
        if str(c.get("recolor") or "").startswith("hue:"):                 # pyjama colour variants: rotate the hue of the cloth
            hs = np.asarray(Image.fromarray(a).convert("HSV")).copy(); d = int(int(c["recolor"][4:]) * 255 / 360)
            hs[..., 0] = ((hs[..., 0].astype(int) + d) % 256).astype(np.uint8)
            a = np.asarray(Image.fromarray(hs, "HSV").convert("RGB")).copy()
        a[sk] = SKIN[c["skin"]]
        Image.fromarray(a).save(os.path.join(TX, f"{who}_{part}.png")); n += 1
        if who == "gold" and part in ("torso", "arms"):          # jacket off (lap 12): a dark shirt everywhere above the belt
            b = a.astype(np.float32); lum = b.mean(axis=2, keepdims=True) / 255.0
            shirt = np.array((44, 44, 54), np.float32) * (0.75 + 0.45 * lum)
            m = ~sk
            b[m] = shirt[m]
            Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).save(os.path.join(TX, f"gold_shirt_{part}.png"))
import shutil
for part in ("torso", "arms"): shutil.copy(os.path.join(TX, f"gold_shirt_{part}.png"), os.path.join(TX, f"goldsh_{part}.png"))
shutil.copy(os.path.join(TX, "gold_legs.png"), os.path.join(TX, "goldsh_legs.png"))
print("dress", n, "textures")
