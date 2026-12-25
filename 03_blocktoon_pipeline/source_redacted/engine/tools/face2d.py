# face2d.py — простое 2D-лицо: сплошные тёмные глаза без обводки, короткие брови, плоский рот. Прозрачный фон.
# Временная заглушка: финальное лицо и мимика героя делаются на этапе 3. Интерфейс params / blend / draw_face менять нельзя,
# на него опираются tools/faces_story.py и tools/make_assets.py.
#   python -X utf8 tools/face2d.py sheet <out.png> [эмоции через запятую]   — лист эмоций
import math, os, sys
from PIL import Image, ImageChops, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings
RICH = settings.LOOK == "rich"

INK, SHINE, MOUTH, TEETH, TONGUE, BLUSH, DROP = (38, 34, 48), (255, 255, 255), (122, 44, 60), (250, 246, 238), (236, 120, 130), (240, 120, 120), (96, 176, 240)

BASE = dict(er=0.055, eo=1.0, gx=0.0, gy=0.0, arc=0.0, ba=0.0, bh=0.0, mw=0.16, mo=0.0, mc=0.03, teeth_t=0.0, tongue=0.0, blush=0.0, sweat=0.0, tears=0.0,
            pu=1.0, lid=0.0, wob=0.0, sk=0.0, gloom=0.0, teeth_b=0.0, bw=1.0)
P = {   # ba: + брови домиком, − хмурые; mc: + улыбка, − уголки вниз; arc: глаза-дуги; mo: открытие рта
    "neutral":   dict(mc=0.0),
    "smile":     dict(mc=0.05, mw=0.2),
    "happy":     dict(arc=1.0, mc=0.05, mo=0.08, mw=0.24, teeth_t=1.0, blush=0.6),
    "laugh":     dict(arc=1.0, mc=0.07, mo=0.16, mw=0.3, teeth_t=1.0, tongue=0.7, blush=0.8),
    "excited":   dict(er=0.07, bh=0.04, mc=0.06, mo=0.14, mw=0.26, teeth_t=1.0, tongue=0.5),
    "surprised": dict(er=0.075, bh=0.05, mo=0.1, mw=0.1, mc=0.0),
    "shock":     dict(er=0.085, bh=0.06, ba=10, mo=0.16, mw=0.14, mc=-0.01, sweat=1.0),
    "scream":    dict(er=0.085, bh=0.05, ba=18, mo=0.26, mw=0.24, mc=-0.02, teeth_t=1.0, tongue=0.8),
    "sad":       dict(ba=20, bh=0.01, mc=-0.05, mw=0.16, tears=0.5),
    "cry":       dict(arc=1.0, ba=22, mc=-0.04, mo=0.08, mw=0.2, tears=1.0),
    "angry":     dict(ba=-24, bh=-0.02, eo=0.8, mc=-0.05, mo=0.05, mw=0.22, teeth_t=1.0),
    "annoyed":   dict(ba=-12, eo=0.55, gx=0.015, mc=-0.025, mw=0.16),
    "bored":     dict(eo=0.4, bh=-0.015, mc=0.0, mw=0.14),
    "sly":       dict(eo=0.55, gx=0.018, ba=-14, mc=0.05, mw=0.24),
    "think":     dict(gx=0.018, gy=-0.018, ba=-5, bh=0.015, mc=-0.01, mw=0.1),
    "nervous":   dict(ba=14, bh=0.02, mc=0.015, mw=0.22, sweat=1.0),
    "scared":    dict(er=0.075, ba=20, bh=0.03, mc=-0.04, mo=0.05, mw=0.2, sweat=1.0),
    "disgust":   dict(eo=0.5, ba=-16, mc=-0.05, mo=0.04, mw=0.2, tongue=1.0),
}


def params(name):
    p = dict(BASE); p.update((P2 if RICH else P)[name]); return p


def blend(pa, pb, u):
    return {k: pa.get(k, BASE.get(k, 0.0)) + (pb.get(k, BASE.get(k, 0.0)) - pa.get(k, BASE.get(k, 0.0))) * u for k in BASE}


def draw_face(p, size=512, seed=0):
    """seed принимается для совместимости: у этого лица нет дрожания линий."""
    if RICH: return bold_face(p, size)
    S = size * 4; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    XY = lambda x, y: (x * S, y * S)
    def bar(a, b, w, col):
        d.line([XY(*a), XY(*b)], fill=col, width=int(w * S))
        for q in (a, b):
            x, y = XY(*q); r = w * S / 2; d.ellipse((x - r, y - r, x + r, y + r), fill=col)
    get = lambda k: p.get(k, BASE[k])
    er, eo = get("er"), get("eo")
    for side in (-1, 1):
        cx, cy = 0.5 + side * 0.17, 0.44
        if get("arc") > 0.5:
            pts = [XY(cx + er * 1.2 * t / 8, cy - 0.04 * (1 - (t / 8) ** 2)) for t in range(-8, 9)]
            d.line(pts, fill=INK, width=int(0.024 * S), joint="curve")
        else:
            rx, ry = er, er * 1.25 * max(0.12, eo); x, y = cx + get("gx") * 0.5, cy + get("gy") * 0.5
            d.ellipse((*XY(x - rx, y - ry), *XY(x + rx, y + ry)), fill=INK)
            if eo > 0.45:
                sx, sy = x + get("gx") + rx * 0.3, y + get("gy") - ry * 0.35; r = er * 0.28
                d.ellipse((*XY(sx - r, sy - r), *XY(sx + r, sy + r)), fill=SHINE)
        by = 0.31 - get("bh"); tilt = get("ba") / 100.0 * 0.2         # + внутренний край выше, − внутренний край ниже
        bar((cx - side * 0.055, by - tilt), (cx + side * 0.055, by + tilt), 0.02, INK)
        if get("blush") > 0.05:
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); x, y = 0.5 + side * 0.28, 0.58
            ImageDraw.Draw(lay).ellipse((*XY(x - 0.055, y - 0.03), *XY(x + 0.055, y + 0.03)), fill=BLUSH + (int(120 * get("blush")),))
            im.alpha_composite(lay)
        if get("tears") > 0.05:
            d.rounded_rectangle((*XY(cx - 0.012, cy + 0.07), *XY(cx + 0.012, cy + 0.08 + 0.2 * get("tears"))), radius=int(0.012 * S), fill=DROP)
    if get("sweat") > 0.5:
        d.polygon([XY(0.82, 0.2), XY(0.85, 0.27), XY(0.79, 0.27)], fill=DROP); d.ellipse((*XY(0.79, 0.25), *XY(0.85, 0.31)), fill=DROP)
    mw, mo, mc = get("mw") / 2, get("mo"), get("mc"); my = min(0.72 + mo * 0.25, 0.8)
    if mo < 0.025:
        pts = [XY(0.5 + mw * t / 10, my - mc * ((t / 10) ** 2 - 0.5)) for t in range(-10, 11)]
        d.line(pts, fill=INK, width=int(0.02 * S), joint="curve")
    else:
        top = [XY(0.5 + mw * t / 12, my - mo * 0.35 - mc * (t / 12) ** 2) for t in range(-12, 13)]
        bot = [XY(0.5 + mw * t / 12, my - mo * 0.35 - mc * (t / 12) ** 2 + mo * (1 - (t / 12) ** 2) ** 0.7) for t in range(12, -13, -1)]
        shape = top + bot; d.polygon(shape, fill=MOUTH)
        inner = Image.new("RGBA", im.size, (0, 0, 0, 0)); di = ImageDraw.Draw(inner)
        if get("tongue") > 0.05:
            di.ellipse((*XY(0.5 - mw * 0.6, my + mo * 0.3), *XY(0.5 + mw * 0.6, my + mo * (0.4 + 0.5 * get("tongue")))), fill=TONGUE)
        if get("teeth_t") > 0.5:
            h = min(0.04, mo * 0.32) * S; di.polygon(top + [(x, y + h) for x, y in reversed(top)], fill=TEETH)
        mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).polygon(shape, fill=255)
        im.paste(inner, (0, 0), Image.composite(inner.getchannel("A"), Image.new("L", im.size, 0), mask))
    return im.resize((size, size), Image.LANCZOS)


# Bold faces of the "rich" look: big eyes with whites, heavy brows, a mouth with an outline. Same emotion names as above.
# pu: pupil size, lid: + angry slanted lid, - sad; wob: wavy mouth; sk: crooked mouth; gloom: dark lines on the forehead; teeth_b: lower teeth; bw: brow weight.
P2 = {
    "neutral":   dict(er=0.09, mc=0.0, mw=0.22),
    "smile":     dict(er=0.09, mc=0.07, mw=0.32),
    "happy":     dict(er=0.09, arc=1.0, mc=0.09, mo=0.13, mw=0.38, teeth_t=1.0, tongue=0.5, blush=0.8),
    "laugh":     dict(er=0.09, arc=1.0, mc=0.1, mo=0.25, mw=0.48, teeth_t=1.0, tongue=0.9, blush=1.0, ba=8, bh=0.03),
    "excited":   dict(er=0.115, pu=1.1, bh=0.05, mc=0.1, mo=0.2, mw=0.42, teeth_t=1.0, tongue=0.6, blush=0.5),
    "surprised": dict(er=0.115, pu=0.62, bh=0.055, ba=6, mo=0.16, mw=0.16, mc=0.0),
    "shock":     dict(er=0.12, pu=0.34, bh=0.06, ba=12, mo=0.3, mw=0.32, mc=-0.02, sweat=1.0, gloom=1.0, teeth_t=1.0),
    "scream":    dict(er=0.12, pu=0.3, bh=0.055, ba=24, mo=0.34, mw=0.56, mc=-0.05, teeth_t=1.0, teeth_b=1.0, tongue=0.7, sweat=1.0, gloom=1.0),
    "sad":       dict(er=0.1, pu=1.15, ba=26, lid=-0.55, bh=0.02, mc=-0.08, mw=0.28, tears=0.45),
    "cry":       dict(er=0.09, arc=1.0, ba=30, bh=0.02, mc=-0.1, mo=0.17, mw=0.36, tears=1.0, wob=0.5, teeth_t=1.0),
    "angry":     dict(er=0.1, pu=0.62, lid=0.8, ba=-34, bh=-0.025, mc=-0.09, mo=0.14, mw=0.4, teeth_t=1.0, teeth_b=1.0, bw=1.3, gloom=0.5),
    "annoyed":   dict(er=0.095, eo=0.62, gx=0.022, lid=0.25, ba=-14, mc=-0.05, mw=0.26, sk=0.03),
    "bored":     dict(er=0.095, eo=0.45, bh=-0.02, mc=0.0, mw=0.2, gx=0.01),
    "sly":       dict(er=0.095, eo=0.62, gx=0.026, lid=0.42, ba=-18, mc=0.1, mw=0.36, sk=0.045),
    "think":     dict(er=0.095, pu=0.85, gx=0.024, gy=-0.026, ba=-6, bh=0.02, mc=-0.015, mw=0.14, sk=0.03),
    "nervous":   dict(er=0.11, pu=0.5, ba=20, bh=0.025, mc=0.03, mw=0.34, wob=1.0, sweat=1.0),
    "scared":    dict(er=0.115, pu=0.34, ba=28, bh=0.04, lid=-0.2, mc=-0.06, mo=0.12, mw=0.34, wob=0.7, sweat=1.0, gloom=1.0, teeth_t=1.0),
    "disgust":   dict(er=0.09, eo=0.55, lid=0.4, ba=-20, mc=-0.1, mo=0.05, mw=0.3, sk=0.05),
}


def bold_face(p, size):
    SS = 3; S = size * SS; g = lambda k: p.get(k, BASE[k]); INKA = INK + (255,)
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); XY = lambda x, y: (x * S, y * S); W = lambda w: max(1, int(w * S))
    def round_line(pts, w, col, draw=None):
        dr = draw or d; pts = [XY(*q) for q in pts]; dr.line(pts, fill=col, width=W(w), joint="curve")
        for x, y in (pts[0], pts[-1]):
            r = w * S / 2; dr.ellipse((x - r, y - r, x + r, y + r), fill=col)
    er, eo = g("er"), g("eo"); pu, lid = g("pu"), g("lid"); gx, gy = g("gx"), g("gy"); o = 0.017
    if g("gloom") > 0.05:                                  # dark lines on the forehead: comic dread
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        for x in (0.3, 0.38, 0.46, 0.54, 0.62, 0.7):
            ld.line([XY(x, 0.0), XY(x, 0.05 + 0.1 * g("gloom") * (1 - abs(x - 0.5) * 1.6))], fill=(70, 70, 120, int(170 * min(1, g("gloom")))), width=W(0.012))
        im.alpha_composite(lay)
    for side in (-1, 1):
        cx, cy = 0.5 + side * 0.205, 0.46
        if g("blush") > 0.05:
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); x, y = 0.5 + side * 0.33, 0.62
            ImageDraw.Draw(lay).ellipse((*XY(x - 0.075, y - 0.04), *XY(x + 0.075, y + 0.04)), fill=BLUSH + (int(150 * min(1, g("blush"))),)); im.alpha_composite(lay)
        if g("tears") > 0.05:                              # a stream, wider toward the bottom
            t = g("tears"); y1 = cy + 0.08 + 0.42 * t
            d.polygon([XY(cx - 0.02, cy + 0.07), XY(cx + 0.02, cy + 0.07), XY(cx + 0.038, y1), XY(cx - 0.038, y1)], fill=DROP + (255,))
            d.line([XY(cx + 0.012, cy + 0.09), XY(cx + 0.02, y1 - 0.02)], fill=(190, 228, 255, 255), width=W(0.007))
        if g("arc") > 0.5:                                 # eyes shut in a thick arc
            down = 1 if g("ba") > 15 else -1
            round_line([(cx + er * 1.15 * t / 10, cy + down * 0.055 * ((t / 10) ** 2 - 0.5)) for t in range(-10, 11)], 0.026, INKA)
        else:
            rx, ry = er, er * 1.22 * max(0.12, eo); eye = Image.new("RGBA", im.size, (0, 0, 0, 0)); ed = ImageDraw.Draw(eye)
            ed.ellipse((*XY(cx - rx - o, cy - ry - o), *XY(cx + rx + o, cy + ry + o)), fill=INKA)
            ed.ellipse((*XY(cx - rx, cy - ry), *XY(cx + rx, cy + ry)), fill=(255, 255, 255, 255))
            ir = rx * 0.66 * pu; ix, iy = cx + gx * 1.5, cy + gy * 1.5 + ry * 0.04
            ed.ellipse((*XY(ix - ir, iy - ir * 1.06), *XY(ix + ir, iy + ir * 1.06)), fill=INKA)
            h1 = max(ir * 0.36, 0.012); ed.ellipse((*XY(ix + ir * 0.26 - h1, iy - ir * 0.38 - h1), *XY(ix + ir * 0.26 + h1, iy - ir * 0.38 + h1)), fill=(255, 255, 255, 255))
            h2 = h1 * 0.45; ed.ellipse((*XY(ix - ir * 0.38 - h2, iy + ir * 0.4 - h2), *XY(ix - ir * 0.38 + h2, iy + ir * 0.4 + h2)), fill=(255, 255, 255, 235))
            if abs(lid) > 0.03:                            # slanted upper lid: cuts the eye with a straight heavy line
                inner, outer = (cx - side * rx * 1.6, cy - ry * (1.0 - 1.45 * lid)), (cx + side * rx * 1.6, cy - ry * (1.0 + 0.5 * lid))
                mask = Image.new("L", im.size, 255); ImageDraw.Draw(mask).polygon([XY(*inner), XY(*outer), XY(outer[0], 0), XY(inner[0], 0)], fill=0)
                eye.putalpha(ImageChops.multiply(eye.getchannel("A"), mask)); round_line([inner, outer], o * 1.5, INKA, ImageDraw.Draw(eye))
                ok = Image.new("L", im.size, 0); ImageDraw.Draw(ok).ellipse((*XY(cx - rx - o * 1.4, cy - ry - o * 1.4), *XY(cx + rx + o * 1.4, cy + ry + o * 1.4)), fill=255)
                eye.putalpha(ImageChops.multiply(eye.getchannel("A"), ok))
            im.alpha_composite(eye)
        by = max(0.2, cy - er * 1.22 * max(0.4, eo) - 0.058 - g("bh")); tilt = g("ba") / 100.0 * 0.24; L_ = max(0.09, er * 1.08); th = 0.03 * g("bw"); up = []; low = []
        for i in range(13):                                # brow: thick at the inner end, thin at the outer, slightly arched
            t = i / 12; x = cx + side * (-L_ + 2 * L_ * t); y = by - tilt * (1 - 2 * t) - 0.018 * math.sin(math.pi * t); w_ = th * (1.0 - 0.55 * t)
            up.append(XY(x, y - w_)); low.append(XY(x, y + w_))
        d.polygon(up + low[::-1], fill=INKA); x_, y_ = (up[0][0] + low[0][0]) / 2, (up[0][1] + low[0][1]) / 2; r_ = th * S
        d.ellipse((x_ - r_, y_ - r_, x_ + r_, y_ + r_), fill=INKA)
    if g("sweat") > 0.5:
        d.polygon([XY(0.87, 0.14), XY(0.915, 0.26), XY(0.825, 0.26)], fill=DROP + (255,)); d.ellipse((*XY(0.82, 0.22), *XY(0.92, 0.32)), fill=DROP + (255,))
        d.ellipse((*XY(0.845, 0.25), *XY(0.865, 0.275)), fill=(235, 248, 255, 255))
    mw, mo, mc, wob, sk = g("mw") / 2, g("mo"), g("mc"), g("wob"), g("sk"); my = 0.745 + mo * 0.05
    top_y = lambda t: my - mo * 0.42 + mc * (0.45 - t * t * 1.45) + sk * t + wob * 0.016 * math.sin(t * 9)
    if mo < 0.03:
        round_line([(0.5 + mw * t / 14, top_y(t / 14)) for t in range(-14, 15)], 0.026, INKA)
        if mc > 0.05:                                       # dimples at the ends of a smile
            for s_ in (-1, 1):
                x, y = 0.5 + s_ * mw, top_y(s_); round_line([(x - s_ * 0.012, y - 0.02), (x + s_ * 0.012, y + 0.02)], 0.016, INKA)
    else:
        N_ = 16; top = [XY(0.5 + mw * t / N_, top_y(t / N_)) for t in range(-N_, N_ + 1)]
        bot = [XY(0.5 + mw * t / N_, top_y(t / N_) + mo * (1 - (t / N_) ** 2) ** 0.62) for t in range(N_, -N_ - 1, -1)]; shape = top + bot
        d.polygon(shape, fill=(70, 18, 34, 255)); inner = Image.new("RGBA", im.size, (0, 0, 0, 0)); di = ImageDraw.Draw(inner)
        if g("tongue") > 0.05:
            ty = my - mo * 0.42 + mo * (1.02 - 0.46 * g("tongue")); di.ellipse((*XY(0.5 - mw * 0.66, ty), *XY(0.5 + mw * 0.66, ty + mo * 0.9)), fill=TONGUE + (255,))
        if g("teeth_t") > 0.5:
            h = min(0.058, mo * 0.36) * S; di.polygon(top + [(x, y + h) for x, y in reversed(top)], fill=TEETH + (255,))
        if g("teeth_b") > 0.5:
            h = min(0.048, mo * 0.28) * S; di.polygon(bot + [(x, y - h) for x, y in reversed(bot)], fill=TEETH + (255,))
        mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).polygon(shape, fill=255); im.paste(inner, (0, 0), ImageChops.multiply(inner.getchannel("A"), mask))
        d.line(shape + shape[:1], fill=INKA, width=W(0.017), joint="curve")
    return im.resize((size, size), Image.LANCZOS)


def sheet(out, names):
    names = [n for n in names if n in (P2 if RICH else P)]
    cols = 6; rows = (len(names) + cols - 1) // cols; T = 300
    sh = Image.new("RGB", (cols * T, rows * T), (238, 208, 172) if RICH else (214, 170, 124))
    for i, n in enumerate(names):
        f = draw_face(params(n), T); sh.paste(f, ((i % cols) * T, (i // cols) * T), f)
        ImageDraw.Draw(sh).text(((i % cols) * T + 8, (i // cols) * T + 6), n, fill=(0, 0, 0))
    sh.save(out); print("sheet", out)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "sheet":
        sheet(a[1], a[2].split(",") if len(a) > 2 else list(P2 if RICH else P))
    else:
        print("usage: face2d.py sheet <out.png> [эмоции через запятую]")
