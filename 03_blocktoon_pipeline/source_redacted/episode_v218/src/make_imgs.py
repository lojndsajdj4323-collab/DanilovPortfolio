# V218: 2D graphics (signs, scoreboard, clock tower face, truck banner, price sign, money bag $, house numbers).
#   my/.venv/bin/python src/make_imgs.py -> img/*.png   (window_view, clock, clock_2am, bill copied from V212/V216)
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); O = os.path.join(H, "img"); os.makedirs(O, exist_ok=True)
SUP = "/System/Library/Fonts/Supplemental/"
AB = SUP + "Arial Black.ttf"; HAND = SUP + "MarkerFelt.ttc"
F = lambda s, p=AB: ImageFont.truetype(p, s)


def ctext(d, cx, y, t, f, fill, stroke=0, sf=None):
    w = d.textlength(t, font=f); d.text((cx - w / 2, y), t, font=f, fill=fill, stroke_width=stroke, stroke_fill=sf)


def save(im, n): im.save(os.path.join(O, n + ".png"))


def sign(name, text, bg, fg, w=1200, h=300, size=170, border=(250, 250, 250)):
    im = Image.new("RGB", (w, h), border); d = ImageDraw.Draw(im)
    d.rounded_rectangle([12, 12, w - 12, h - 12], 36, fill=bg)
    ctext(d, w / 2, (h - size * 1.15) / 2, text, F(size), fg)
    save(im, name)


sign("sign_police", "POLICE", (40, 80, 170), (255, 255, 255))
sign("sign_town_hall", "TOWN HALL", (140, 70, 50), (255, 236, 200), size=140)
sign("sign_bakery", "BAKERY", (250, 190, 200), (150, 50, 70))
sign("sign_toys", "TOYS", (90, 190, 240), (255, 255, 255))
sign("sign_books", "BOOKS", (110, 180, 110), (255, 255, 255))
sign("sign_cafe", "CAFE", (250, 170, 60), (90, 40, 20))
sign("sign_school", "SCHOOL", (60, 110, 190), (255, 255, 255))

# ---- the gold truck: banner on its side + price card
im = Image.new("RGB", (1600, 420), (40, 30, 20)); d = ImageDraw.Draw(im)
d.rounded_rectangle([14, 14, 1586, 406], 40, fill=(252, 210, 70), outline=(200, 140, 20), width=16)
ctext(d, 800, 40, "GOLDEN KEYS", F(190), (120, 60, 10))
ctext(d, 800, 260, "ONE WIND = ONE MONTH!", F(96), (160, 40, 30))
save(im, "truck_banner")
im = Image.new("RGBA", (700, 500), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rounded_rectangle([10, 10, 690, 490], 50, fill=(255, 250, 235, 255), outline=(220, 160, 30, 255), width=18)
ctext(d, 350, 60, "$50", F(230), (200, 40, 40))
ctext(d, 350, 330, "+ YOUR OLD KEY", F(64), (60, 50, 40))
save(im, "price_card")

# ---- scoreboard: HOME 0 : 0 AWAY, HALF TIME
im = Image.new("RGB", (1400, 760), (24, 26, 34)); d = ImageDraw.Draw(im)
d.rounded_rectangle([20, 20, 1380, 740], 40, fill=(34, 38, 52), outline=(250, 200, 60), width=14)
ctext(d, 340, 70, "HOME", F(110), (255, 255, 255)); ctext(d, 1060, 70, "AWAY", F(110), (255, 255, 255))
for cx in (340, 1060):
    d.rounded_rectangle([cx - 150, 220, cx + 150, 480], 24, fill=(10, 10, 14)); ctext(d, cx, 230, "0", F(220), (255, 70, 60))
ctext(d, 700, 300, ":", F(160), (255, 200, 60))
d.rounded_rectangle([300, 540, 1100, 700], 26, fill=(255, 200, 40)); ctext(d, 700, 552, "HALF TIME", F(118), (30, 30, 40))
save(im, "scoreboard")

# ---- clock tower face (the hands are separate objects)
S = 900; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.ellipse([10, 10, S - 10, S - 10], fill=(252, 248, 232, 255), outline=(60, 50, 40, 255), width=26)
for i in range(12):
    a = math.radians(i * 30); r0, r1 = S * 0.36, S * 0.43
    d.line([(S / 2 + math.sin(a) * r0, S / 2 - math.cos(a) * r0), (S / 2 + math.sin(a) * r1, S / 2 - math.cos(a) * r1)], fill=(60, 50, 40, 255), width=22 if i % 3 == 0 else 12)
d.ellipse([S / 2 - 26, S / 2 - 26, S / 2 + 26, S / 2 + 26], fill=(60, 50, 40, 255))
save(im, "tower_clock")

# ---- money bag print ($) and the house numbers
im = Image.new("RGBA", (400, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
ctext(d, 200, 20, "$", F(330), (40, 120, 50, 255)); save(im, "bag_dollar")
for n in (12, 14, 16, 18, 21, 23, 25, 27):
    im = Image.new("RGB", (300, 200), (250, 246, 236)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 6, 294, 194], 24, outline=(60, 60, 70), width=10); ctext(d, 150, 20, str(n), F(130), (50, 50, 60))
    save(im, f"house_{n}")

# ---- the interrogation hourglass card + the notepad page
im = Image.new("RGB", (600, 800), (252, 250, 236)); d = ImageDraw.Draw(im)
for y in range(120, 800, 70): d.line([(0, y), (600, y)], fill=(150, 190, 235), width=4)
d.text((60, 40), "QUESTIONS", font=F(70, HAND), fill=(40, 50, 120)); d.text((60, 160), "1. Why?", font=F(64, HAND), fill=(40, 50, 120))
d.text((60, 230), "2. Where are", font=F(64, HAND), fill=(40, 50, 120)); d.text((60, 300), "    the TVs?", font=F(64, HAND), fill=(40, 50, 120))
save(im, "notepad_questions")
print("imgs ok")

# ---- REF1 comic stickers (2026-12-07): fat yellow letters, thick black outline, a little tilt; and the sleepy Z z
LG = os.path.expanduser("~/Downloads/SkyloxStory_Shorts/tools/engine/fonts/LuckiestGuy-Regular.ttf")
def comic(name, text, size=230, fill=(255, 214, 40), stroke=(20, 16, 14), tilt=-8, w=None):
    f = ImageFont.truetype(LG, size); tw = int(ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(text, font=f))
    W_ = w or tw + 120; im = Image.new("RGBA", (W_, int(size * 1.5)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text(((W_ - tw) / 2 + 8, 30 + 10), text, font=f, fill=(0, 0, 0, 120), stroke_width=int(size * 0.09), stroke_fill=(0, 0, 0, 120))
    d.text(((W_ - tw) / 2, 30), text, font=f, fill=fill + (255,), stroke_width=int(size * 0.09), stroke_fill=stroke + (255,))
    im = im.rotate(tilt, resample=Image.BICUBIC, expand=True); save(im, name)
comic("st_ding", "DING!"); comic("st_crank", "CRANK!", tilt=6); comic("st_creak", "CREAK...", size=170, fill=(250, 250, 250), tilt=4)
comic("st_z", "Z", size=260, fill=(255, 255, 255), stroke=(40, 70, 150), tilt=-10)
comic("st_zz", "Z z", size=220, fill=(255, 255, 255), stroke=(40, 70, 150), tilt=-10)
comic("st_hey", "HEY!", size=260)
print("stickers ok")

# ---- gag pass (2026-12-07): chalkboard with the half-written HOMEWO..., HONK!, TWEET!, SPLAT!, ?
im = Image.new("RGB", (1700, 560), (36, 84, 60)); d = ImageDraw.Draw(im)
for i in range(900):
    x, y = random.randint(0, 1699), random.randint(0, 559); d.point((x, y), fill=(60, 110, 84))
d.text((90, 60), "Tuesday", font=F(70, HAND), fill=(230, 236, 230))
d.text((90, 190), "HOMEWO", font=F(210, HAND), fill=(246, 246, 240))
d.text((1080, 80), "2 + 2 = 4", font=F(80, HAND), fill=(250, 230, 120)); d.text((1080, 200), "5 x 3 = 15", font=F(80, HAND), fill=(250, 230, 120))
im = im.filter(ImageFilter.GaussianBlur(0.6)); save(im, "chalkboard")
comic("st_honk", "HONK!", size=230, tilt=-6); comic("st_tweet", "TWEET!", size=220, fill=(255, 255, 255), stroke=(30, 90, 200), tilt=8)
comic("st_splat", "SPLAT!", size=230, fill=(255, 120, 40), tilt=-10); comic("st_q", "?", size=300, tilt=6); comic("st_zoom", "ZOOM!", size=230, tilt=-8)
print("gag imgs ok")

comic("st_tag", "TAG!", size=230, fill=(120, 230, 90), tilt=-8); print("tag ok")

comic("st_wow", "WOW!", size=240, tilt=-8); comic("st_splash", "SPLASH!", size=220, fill=(120, 200, 255), stroke=(20, 50, 120), tilt=6)
comic("st_chomp", "CHOMP!", size=220, tilt=-6); print("act3 stickers ok")
