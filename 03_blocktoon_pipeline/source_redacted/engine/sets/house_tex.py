# house_tex.py — процедурные текстуры дома: постер, экран ТВ, коврик, картины, полы.
# В Blender нет PIL, поэтому их генерирует системный Python (tools/make_assets.py). Сет без файлов работает: ровный цвет вместо картинки.
import os, sys, math, random
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import settings

OUT = settings.TEX_DIR; os.makedirs(OUT, exist_ok=True)
F = lambda n, s: ImageFont.truetype(os.path.join(settings.FONTS_DIR, settings.FONT_FILE), s)

def center_text(d, w, y, t, f, fill, stroke=0, sfill=(0, 0, 0)):
    bb = d.textbbox((0, 0), t, font=f, stroke_width=stroke)
    d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], y - bb[1]), t, font=f, fill=fill, stroke_width=stroke, stroke_fill=sfill)
    return bb[3] - bb[1]

def poster():
    """Постер в спальне: ракета летит к Луне (без чужих брендов)."""
    w, h = 900, 1200; im = Image.new("RGB", (w, h), (34, 30, 80)); d = ImageDraw.Draw(im); rnd = random.Random(2)
    for i in range(140):
        x, y, r = rnd.randint(0, w), rnd.randint(0, h), rnd.choice((2, 3, 4))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 230))
    d.ellipse((520, 120, 820, 420), fill=(240, 236, 210)); d.ellipse((600, 200, 660, 260), fill=(210, 204, 180)); d.ellipse((700, 300, 760, 360), fill=(210, 204, 180))
    cx, cy = 330, 720                                  # ракета
    d.polygon([(cx, cy - 330), (cx - 90, cy - 150), (cx + 90, cy - 150)], fill=(230, 60, 60))
    d.rectangle((cx - 90, cy - 150, cx + 90, cy + 170), fill=(245, 245, 245))
    d.ellipse((cx - 50, cy - 90, cx + 50, cy + 10), fill=(110, 190, 240), outline=(60, 60, 70), width=10)
    d.polygon([(cx - 90, cy + 40), (cx - 190, cy + 210), (cx - 90, cy + 170)], fill=(230, 60, 60))
    d.polygon([(cx + 90, cy + 40), (cx + 190, cy + 210), (cx + 90, cy + 170)], fill=(230, 60, 60))
    d.polygon([(cx - 70, cy + 170), (cx, cy + 400), (cx + 70, cy + 170)], fill=(255, 170, 40))
    d.polygon([(cx - 35, cy + 170), (cx, cy + 320), (cx + 35, cy + 170)], fill=(255, 240, 120))
    center_text(d, w, 1040, "TO THE MOON", F("ariblk.ttf", 110), (255, 220, 70), 8, (20, 16, 50))
    d.rectangle((8, 8, w - 9, h - 9), outline=(255, 220, 70), width=16)
    im.save(os.path.join(OUT, "poster_rocket.png"))

def tv_idle():
    """Заставка ТВ (эпизод подменяет картинку экрана своей)."""
    w, h = 1280, 720; im = Image.new("RGB", (w, h), (40, 110, 200)); d = ImageDraw.Draw(im)
    for i in range(0, h, 8): d.line((0, i, w, i), fill=(46, 120, 210))
    center_text(d, w, 250, "CARTOON TIME", F("ariblk.ttf", 140), (255, 240, 90), 10, (20, 40, 90))
    im.save(os.path.join(OUT, "tv_idle.png"))

def doormat():
    w, h = 800, 450; im = Image.new("RGB", (w, h), (150, 100, 60)); d = ImageDraw.Draw(im)
    d.rectangle((20, 20, w - 21, h - 21), outline=(90, 56, 30), width=18)
    center_text(d, w, 150, "WELCOME", F("ariblk.ttf", 130), (90, 56, 30))
    im.save(os.path.join(OUT, "doormat.png"))

def picture(name, sky, hill, sun):
    """Простая картина-пейзаж в рамке (в гостиную/прихожую)."""
    w, h = 800, 600; im = Image.new("RGB", (w, h), sky); d = ImageDraw.Draw(im)
    d.ellipse((560, 70, 700, 210), fill=sun)
    d.ellipse((-200, 330, 520, 900), fill=hill); d.ellipse((300, 380, 1100, 1000), fill=tuple(int(c * 0.85) for c in hill))
    d.rectangle((0, 0, w - 1, h - 1), outline=(120, 80, 40), width=34)
    im.save(os.path.join(OUT, name))

def rug(name, a, b, c):
    """Ковёр с каймой и кругами."""
    w, h = 1000, 700; im = Image.new("RGB", (w, h), a); d = ImageDraw.Draw(im)
    d.rectangle((30, 30, w - 31, h - 31), outline=b, width=40); d.rectangle((110, 110, w - 111, h - 111), outline=c, width=14)
    d.ellipse((w / 2 - 170, h / 2 - 170, w / 2 + 170, h / 2 + 170), outline=b, width=30)
    im.save(os.path.join(OUT, name))

def checker(name, nx, ny, a, b, px=64):
    """Плитка nx×ny клеток с тонкой затиркой (одна картинка на весь пол комнаты)."""
    im = Image.new("RGB", (nx * px, ny * px), a); d = ImageDraw.Draw(im)
    for i in range(nx):
        for j in range(ny):
            if (i + j) % 2: d.rectangle((i * px, j * px, (i + 1) * px - 1, (j + 1) * px - 1), fill=b)
    for i in range(nx + 1): d.line((i * px, 0, i * px, ny * px), fill=(170, 170, 165), width=3)
    for j in range(ny + 1): d.line((0, j * px, nx * px, j * px), fill=(170, 170, 165), width=3)
    im.save(os.path.join(OUT, name))

def planks(name, n=24, w=1024, h=1024):
    """Пол из досок (полосы вдоль одной оси, лёгкий разброс тона)."""
    rnd = random.Random(5); im = Image.new("RGB", (w, h), (196, 146, 96)); d = ImageDraw.Draw(im); bw = w / n
    for i in range(n):
        k = rnd.uniform(0.9, 1.06); c = tuple(int(min(255, v * k)) for v in (196, 146, 96))
        d.rectangle((i * bw, 0, (i + 1) * bw, h), fill=c); d.line((i * bw, 0, i * bw, h), fill=(150, 104, 64), width=3)
        y = rnd.uniform(0, h); d.line((i * bw, y, (i + 1) * bw, y), fill=(150, 104, 64), width=3)
    im.save(os.path.join(OUT, name))

if __name__ == "__main__":
    checker("tile_kitchen.png", 12, 14, (250, 250, 246), (230, 120, 110))
    checker("tile_bath.png", 14, 10, (250, 250, 250), (150, 215, 205))
    planks("floor_planks.png")
    poster(); tv_idle(); doormat()
    picture("pic_hills.png", (150, 205, 250), (110, 190, 90), (255, 220, 80))
    picture("pic_sunset.png", (250, 170, 120), (120, 90, 150), (255, 240, 150))
    rug("rug_living.png", (200, 80, 70), (250, 210, 120), (120, 40, 40))
    rug("rug_bed.png", (90, 140, 210), (250, 250, 250), (50, 80, 150))
    print("tex ok:", sorted(os.listdir(OUT)))
