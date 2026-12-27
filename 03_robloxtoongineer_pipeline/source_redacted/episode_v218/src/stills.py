# Stills check: start / middle / end of the chosen shots of one location -> qa/stills_<tag>.jpg (3 per row, shot + words under each).
#   my/.venv/bin/python my/episodes/V218-wind-up-key/src/stills.py <loc> <k,k,...> <tag> [res] [spp]     (run from ~/Downloads/RobloxToongineer)
import sys, os, json, subprocess, glob, shutil
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
loc, ks, tag = sys.argv[1], [int(x) for x in sys.argv[2].split(",")], sys.argv[3]
res = sys.argv[4] if len(sys.argv) > 4 else "30"; spp = sys.argv[5] if len(sys.argv) > 5 else "8"
SH = json.load(open(os.path.join(H, "shots.json"))); W = json.load(open(os.path.join(H, "voice", "words.json")))
PLAN = json.load(open(os.path.join(H, "plan.json")))
fr = []; rows = []
for k in ks:
    a, b = SH[k][0], SH[k][1] - 1
    trio = [a + 1, (a + b) // 2, b - 1]; fr += trio; rows.append((k, trio))
out = os.path.join(H, "qa", "st_" + tag); shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
subprocess.run([os.path.join(H, "..", "..", ".venv", "bin", "python"), os.path.join(H, "src", "run.py"), out, loc, res, spp,
                "frames:" + ",".join(map(str, fr)), os.path.join(H, f"log_st_{tag}.txt")], check=True)
TW = 300; ims = []
fnt = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 15)
for k, trio in rows:
    w0 = PLAN[k]["w"]; w1 = PLAN[k + 1]["w"] if k + 1 < len(PLAN) else len(W)
    txt = f"{k}: " + " ".join(x["w"] for x in W[w0:w1])
    row = []
    for f in trio:
        p = os.path.join(out, f"f{f:04d}.png")
        im = Image.open(p).convert("RGB") if os.path.exists(p) else Image.new("RGB", (540, 960), (255, 0, 0))
        im.thumbnail((TW, 10 ** 4)); row.append(im)
    h = row[0].size[1]; R = Image.new("RGB", (TW * 3 + 8, h + 26), (20, 20, 24))
    for i, im in enumerate(row): R.paste(im, (i * (TW + 4), 0))
    ImageDraw.Draw(R).text((6, h + 4), txt[:110], font=fnt, fill=(255, 255, 255)); ims.append(R)
PER = 3
for pi in range(0, len(ims), PER):
    grp = ims[pi:pi + PER]; Wd = max(i.size[0] for i in grp) * len(grp) + 6 * (len(grp) - 1); Hh = max(i.size[1] for i in grp)
    S = Image.new("RGB", (Wd, Hh), (0, 0, 0)); x = 0
    for im in grp: S.paste(im, (x, 0)); x += im.size[0] + 6
    S.save(os.path.join(H, "qa", f"stills_{tag}_{pi // PER + 1}.jpg"), quality=86)
print("STILLS", tag, len(ims), "shots")
