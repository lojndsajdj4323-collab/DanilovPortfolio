#   python -X utf8 qc.py <ep_dir> <frames_dir> [prev_frames_dir]
# 1) «пустые» планы: низкая детальность (σ яркости + края) в начале/середине/конце плана — камера в стене/одежде/руке;
# 2) лист <frames_dir>_qc.jpg: середина каждого плана с номером (глазами пройти за минуту);
# 3) с prev_frames_dir — какие планы изменились (после правок/перерендера), чтобы проверить только их.
# JAM по геометрии ловится раньше, в `animate.py … dry` (epkit.jam_check). Этот скрипт — по готовым картинкам.
import json, os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageStat
import numpy as np
EP, FR = os.path.abspath(sys.argv[1]), sys.argv[2]
FR = FR if os.path.isabs(FR) else os.path.join(EP, FR)
PREV = sys.argv[3] if len(sys.argv) > 3 else None
S = json.load(open(os.path.join(EP, "shots.json")))
def P(d, f): return os.path.join(d, f"f{f:04d}.png")
bad = []
for k, (a, b, n, loc) in enumerate(S):
    worst = 1e9
    for f in (a + 1, (a + b) // 2, b - 1):
        if not os.path.exists(P(FR, f)): continue
        im = Image.open(P(FR, f)).convert("L").resize((135, 180)); sd = ImageStat.Stat(im).stddev[0]
        ed = ImageStat.Stat(im.filter(ImageFilter.FIND_EDGES)).mean[0]; worst = min(worst, sd + 2 * ed)
    if worst < 34: bad.append((k, a, b, n, loc, round(worst)))
print("EMPTY-LOOKING shots:", len(bad))
for x in bad: print("  ", *x)
if PREV:
    PREV = PREV if os.path.isabs(PREV) else os.path.join(EP, PREV); ch = []
    for k, (a, b, n, loc) in enumerate(S):
        f = (a + b) // 2
        if os.path.exists(P(FR, f)) and os.path.exists(P(PREV, f)):
            d = np.abs(np.asarray(Image.open(P(FR, f)).convert("L").resize((60, 80)), np.float32) -
                       np.asarray(Image.open(P(PREV, f)).convert("L").resize((60, 80)), np.float32)).mean()
            if d > 18: ch.append(k)
    print("CHANGED vs prev:", len(ch), ",".join(map(str, ch)))
TW, TH, COLS = 180, 240, 12; rows = (len(S) + COLS - 1) // COLS
sheet = Image.new("RGB", (TW * COLS, TH * rows), (20, 20, 20)); dr = ImageDraw.Draw(sheet); badk = {x[0] for x in bad}
for k, (a, b, n, loc) in enumerate(S):
    f = (a + b) // 2; x, y = (k % COLS) * TW, (k // COLS) * TH
    if os.path.exists(P(FR, f)): sheet.paste(Image.open(P(FR, f)).convert("RGB").resize((TW, TH)), (x, y))
    dr.rectangle((x, y, x + TW - 1, y + 16), fill=(200, 30, 30) if k in badk else (0, 0, 0))
    dr.text((x + 3, y + 2), f"{k} {n}"[:28], fill=(255, 255, 255))
out = FR.rstrip("/\\") + "_qc.jpg"; sheet.save(out, quality=82); print("sheet", out)
