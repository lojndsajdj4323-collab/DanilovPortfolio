#   python -X utf8 qc_auto.py <ep_dir> <frames_dir> [step=4]
# Пишет <frames_dir>_auto_qc.txt и листы <frames_dir>_qc_full/sheet_NN.jpg (каждый step-й кадр: кадр | план ракурс | слово).
# Проверки (по картинкам, без Blender):
#   JUMP   — внутри плана резкая смена почти всего кадра (≥7 из 9 клеток): телепорт за кадр до склейки, автокамера прыгнула;
#   BLINK  — одиночный кадр не похож на соседей, а соседи похожи (вспышка/дыра);
#   EMPTY  — план «пустой» (мало деталей) — как в qc.py.
# Лица на репликах и смысл кадров глазами: листы qc_full (параллельно субагентами по 5 листов).
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
EP = os.path.abspath(sys.argv[1]); FR = sys.argv[2]; FR = FR if os.path.isabs(FR) else os.path.join(EP, FR)
STEP = int(sys.argv[3]) if len(sys.argv) > 3 else 4
S = json.load(open(os.path.join(EP, "shots.json")))
W = json.load(open(os.path.join(EP, "voice", "words.json"))); W = W["words"] if isinstance(W, dict) else W
FPS = 30
def P(f): return os.path.join(FR, f"f{f:04d}.png")
frames = sorted(int(n[1:5]) for n in os.listdir(FR) if n.startswith("f") and n.endswith(".png"))
starts = {a for a, b, l, loc in S}
lab = {}
for k, (a, b, l, loc) in enumerate(S):
    for f in range(a, b + 1): lab[f] = (k, l)
def load(f): return np.asarray(Image.open(P(f)).convert("L").resize((90, 120)), np.float32)
def cells(d):                                         # 3×3 средние разницы
    return [d[i * 40:(i + 1) * 40, j * 30:(j + 1) * 30].mean() for i in range(3) for j in range(3)]
rep = []; prev = None; prev2 = None; cur = None
for f in frames:
    im = load(f)
    if (im > 235).mean() > 0.5: rep.append(("WHITE", f, lab.get(f), f"{100 * (im > 235).mean():.0f}% white"))
    if im.std() < 9: rep.append(("FLAT", f, lab.get(f), f"σ={im.std():.1f}"))
    if prev is not None and f - 1 in lab:
        d = np.abs(im - prev[1]); c = cells(d)
        near_cut = f in starts or (f - 1) in starts
        if not near_cut and sum(x > 22 for x in c) >= 7 and d.mean() > 25:
            rep.append(("JUMP", f, lab.get(f), f"Δ={d.mean():.0f}"))
        if f in starts and d.mean() < 7:
            rep.append(("SAME", f, lab.get(f), f"Δ={d.mean():.1f} c {lab.get(f - 1)}"))
        if prev2 is not None:
            a_ = np.abs(prev[1] - prev2[1]).mean(); b_ = d.mean(); c_ = np.abs(im - prev2[1]).mean()
            if min(a_, b_) > 18 and c_ < 0.45 * min(a_, b_) and prev[0] not in starts and f not in starts:
                rep.append(("BLINK", prev[0], lab.get(prev[0]), f"{a_:.0f}/{b_:.0f}/{c_:.0f}"))
    prev2, prev = prev, (f, im)
# пустые планы (как qc.py)
from PIL import ImageFilter, ImageStat
for k, (a, b, n, loc) in enumerate(S):
    worst = 1e9
    for f in (a + 1, (a + b) // 2, b - 1):
        if not os.path.exists(P(f)): continue
        g = Image.open(P(f)).convert("L").resize((135, 180)); worst = min(worst, ImageStat.Stat(g).stddev[0] + 2 * ImageStat.Stat(g.filter(ImageFilter.FIND_EDGES)).mean[0])
    if worst < 34: rep.append(("EMPTY", a, (k, n), f"detail={worst:.0f}"))
# сжать подряд идущие JUMP одного плана в диапазон
out = []; rep.sort(key=lambda r: (r[0], r[1]))
for r in rep:                                                   # подряд идущие кадры одного вида и плана — одним диапазоном
    if out and out[-1][0] == r[0] and r[0] in ("JUMP", "FLAT", "WHITE") and out[-1][2] == r[2] and r[1] - out[-1][4] <= 2: out[-1][4] = r[1]; continue
    out.append([r[0], r[1], r[2], r[3], r[1]])
txt = [f"AUTO-QC {os.path.basename(EP)} {os.path.basename(FR)}: {len(frames)} кадров, {len(S)} планов"]
for kind in ("FLAT", "BLINK", "WHITE", "JUMP", "SAME", "EMPTY"):
    rows = [r for r in out if r[0] == kind]; txt.append(f"{kind}: {len(rows)}")
    for r in rows: txt.append(f"   f{r[1]}{'-' + str(r[4]) if r[4] != r[1] else ''}  план {r[2]}  {r[3]}")
open(FR.rstrip("/\\") + "_auto_qc.txt", "w", encoding="utf-8").write("\n".join(txt)); print("\n".join(txt))
# листы с подписями: кадр | план ракурс | слово
def word(f):
    cur = ""
    for w in W:
        if round(w["t0"] * FPS) + 1 <= f: cur = w.get("w", w.get("word", ""))
        else: break
    return cur
try: ft = ImageFont.truetype("arial.ttf", 13)
except Exception: ft = None
SD = FR.rstrip("/\\") + "_qc_full"; os.makedirs(SD, exist_ok=True)
for old in os.listdir(SD): os.remove(os.path.join(SD, old))
sel = frames[::STEP]; per, cols, T = 60, 10, (162, 216); flag = {r[1] for r in out}
for s in range(0, len(sel), per):
    ch = sel[s:s + per]; rows = (len(ch) + cols - 1) // cols
    im = Image.new("RGB", (cols * T[0], rows * (T[1] + 30))); d = ImageDraw.Draw(im)
    for i, f in enumerate(ch):
        x, y = i % cols * T[0], i // cols * (T[1] + 30)
        im.paste(Image.open(P(f)).convert("RGB").resize(T), (x, y + 30))
        k = lab.get(f, ("?", "?"))
        if any(abs(f - g) < STEP for g in flag): d.rectangle((x, y, x + T[0] - 1, y + 29), fill=(150, 20, 20))
        d.text((x + 2, y + 1), f"{f} | {k[0]} {k[1]}", fill=(255, 255, 0), font=ft); d.text((x + 2, y + 15), word(f)[:22], fill=(120, 255, 255), font=ft)
    im.save(os.path.join(SD, f"sheet_{s // per:02d}_f{ch[0]:04d}-{ch[-1]:04d}.jpg"), quality=85)
print("sheets", SD)
