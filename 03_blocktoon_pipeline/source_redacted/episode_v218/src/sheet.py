# Graded contact sheet: src/sheet.py <dir> <f,f,f,...> <out.jpg> [per_row=3]
import subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(H)
g = subprocess.run([sys.executable, 'src/grade.py'], capture_output=True, text=True).stdout.strip()
d, fr, out = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], sys.argv[3]; n = int(sys.argv[4]) if len(sys.argv) > 4 else 3
os.makedirs(d + '_g', exist_ok=True); ims = []
for f in fr:
    o = f'{d}_g/g{f:04d}.png'
    subprocess.run(['../../mac/bin/ffmpeg', '-v', 'error', '-y', '-i', f'{d}/f{f:04d}.png', '-vf', g, '-frames:v', '1', o], check=True)
    ims.append(Image.open(o).convert('RGB'))
w, h = ims[0].size; W, Hh = 300, int(300 * h / w)
sh = Image.new('RGB', (W * n, Hh * ((len(ims) + n - 1) // n))); dr = ImageDraw.Draw(sh); ft = ImageFont.load_default(size=18)
for k, (f, im) in enumerate(zip(fr, ims)):
    x, y = (k % n) * W, (k // n) * Hh; sh.paste(im.resize((W, Hh)), (x, y)); dr.text((x + 6, y + 6), str(f), fill=(255, 255, 0), font=ft)
sh.save(out, quality=85); print(out, sh.size)
