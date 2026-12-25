# Graded contact sheet of test stills qa/t/fNNNN.png -> qa/<name>.jpg   usage: tsheet.py name f,f,f [cols] [scale]
import subprocess, os, sys
from PIL import Image
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(H)
G = subprocess.run([sys.executable, "src/grade.py"], capture_output=True, text=True).stdout.strip()
fr = [int(x) for x in sys.argv[2].split(",")]; cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6; scl = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
os.makedirs("qa/tg", exist_ok=True); ims = []
for f in fr:
    p = f"qa/t/f{f:04d}.png"
    if not os.path.exists(p): continue
    subprocess.run(["../../mac/bin/ffmpeg", "-v", "error", "-y", "-i", p, "-vf", G, "-frames:v", "1", f"qa/tg/g{f:04d}.png"], check=True)
    ims.append(Image.open(f"qa/tg/g{f:04d}.png").convert("RGB"))
w, h = ims[0].size; W, Hh = int(w * scl), int(h * scl)
sh = Image.new("RGB", (W * cols, Hh * ((len(ims) + cols - 1) // cols)))
for i, im in enumerate(ims): sh.paste(im.resize((W, Hh)), ((i % cols) * W, (i // cols) * Hh))
sh.save(f"qa/{sys.argv[1]}.jpg", quality=85); print(f"qa/{sys.argv[1]}.jpg", len(ims))
