# hair2.py: new hair and clothes details for the hero generator. Hair is built from big clumps over a cap that stops at the temples,
# so it never frames the face like a window. Old styles in factory.py stay as they are for old episodes.
import math, random
import bpy
from mathutils import Vector as V
import cast
from cast import matte, lock, head_center, _meta_cloud
from rig import rbox, keep_parent

STYLES = ("swoop", "spikes", "messy", "curtain", "afro", "curls", "bob2", "long2", "pony", "buns", "blade", "quiff")


def _cap(J, m, hairline, back_z, pad=0.05, side_y=0.02):
    """Skin stays bare in front of side_y and below the hairline: the sides of the face are open."""
    H, N = J["H"], J["neck"]; hc = head_center(J); hx, hy, hz = H.x / 2, H.y / 2, H.z / 2; top = hz + pad + 0.05
    o = rbox("HairCap", (H.x + 2 * pad, H.y + 2 * pad, top - back_z), hc + V((0, 0.01, (top + back_z) / 2)), m, r=0.3)
    lo = back_z - 0.6; bpy.ops.mesh.primitive_cube_add(size=1, location=hc + V((0, side_y - 1.0, (lo + hairline) / 2))); cut = bpy.context.object; cut.scale = (H.x + 1.0, 2.0, hairline - lo)
    bo = o.modifiers.new("cut", "BOOLEAN"); bo.operation = "DIFFERENCE"; bo.object = cut
    bpy.context.view_layer.objects.active = o
    for name in ("bevel", "cut"):
        bpy.ops.object.modifier_apply(modifier=name)
    bpy.data.objects.remove(cut); o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    keep_parent(o, N); return o


def _clump(J, m, root, tip, r=0.2, bend=(0, 0, 0), mid=0.92):
    """A tapered lock of hair from root to tip, bulging along bend."""
    a, c = V(root), V(tip); b = a.lerp(c, 0.5) + V(bend); return lock(J, m, [a, b, c], [r, r * mid, 0.0], "Clump")


def build(J, style, rgb, seed=1):
    H = J["H"]; hx, hy, hz = H.x / 2, H.y / 2, H.z / 2; m = matte(f"hair{rgb}", rgb, 0.5); r = random.Random(seed * 13 + len(style)); fr = -hy - 0.05
    if style == "swoop":                                  # side-swept fringe from a part on one side
        s = r.choice((-1, 1)); _cap(J, m, hz - 0.17, -hz * 0.45)
        for i in range(9):
            u = i / 8; y0 = -hy + 0.12 + u * (2 * hy - 0.25)
            _clump(J, m, (s * -hx * 0.55, y0, hz + 0.1), (s * (hx + 0.1), y0 - 0.1, hz - 0.3 - 0.1 * (1 - u)), 0.25, (0, 0, 0.26))
        for x, l in ((-0.42, 0.34), (-0.1, 0.42), (0.22, 0.38)):
            _clump(J, m, (s * x, -hy * 0.5, hz + 0.1), (s * (x + 0.36), fr - 0.04, hz - l), 0.2, (0, -0.1, 0.1))
    elif style == "spikes":                               # chunky spikes, the front ones lean over the forehead
        _cap(J, m, hz - 0.14, -hz * 0.3)
        for i in range(16):
            a = i * 2.399963; q = math.sqrt((i + 0.5) / 16); x, y = math.cos(a) * q * hx * 0.92, math.sin(a) * q * hy * 0.92
            lean = V((x * 0.42, y * 0.34 + (-0.1 if y < 0 else 0.1), 0.72 + r.uniform(-0.1, 0.16) - q * 0.22))
            _clump(J, m, (x, y, hz + 0.02), V((x, y, hz + 0.02)) + lean, 0.27, (0, 0, 0.03))
    elif style == "messy":                                # short random tufts everywhere
        _cap(J, m, hz - 0.16, -hz * 0.42)
        for i in range(22):
            a = i * 2.399963; q = math.sqrt((i + 0.5) / 22); x, y = math.cos(a) * q * hx, math.sin(a) * q * hy
            d = V((x, y, 0)).normalized() if q > 0.05 else V((0, 0, 0)); ln = r.uniform(0.28, 0.48)
            _clump(J, m, (x * 0.8, y * 0.8, hz + 0.06), V((x, y, hz + 0.04)) + d * ln + V((r.uniform(-0.1, 0.1), r.uniform(-0.1, 0.1), r.uniform(-0.12, 0.2))), 0.22, (0, 0, 0.1))
        for x in (-0.48, -0.17, 0.14, 0.44):
            _clump(J, m, (x, -hy * 0.6, hz + 0.08), (x + r.uniform(-0.1, 0.1), fr, hz - r.uniform(0.2, 0.34)), 0.19, (0, -0.06, 0.08))
    elif style == "curtain":                              # middle part, two heavy curtains to the cheeks
        _cap(J, m, hz - 0.1, -hz * 0.9)
        for s in (-1, 1):
            for i in range(5):
                u = i / 4; y = -hy - 0.02 + u * 0.8
                _clump(J, m, (s * 0.06, y * 0.6, hz + 0.11), (s * (hx + 0.1), y, -0.14 - 0.12 * u), 0.24, (s * 0.26, 0, 0.2))
        for i in range(7):
            x = -0.55 + i * 0.183; _clump(J, m, (x, 0.3, hz + 0.05), (x * 1.1, hy + 0.15, -hz * 0.95), 0.25, (0, 0.2, 0.05))
    elif style == "afro":
        _cap(J, m, hz - 0.08, -hz * 0.5, pad=0.03); bl = []
        for i in range(44):
            a = i * 2.399963; z = 1 - 2 * (i + 0.5) / 44; q = math.sqrt(max(0, 1 - z * z)); d = V((math.cos(a) * q, math.sin(a) * q, z))
            if d.y < -0.42 and d.z < 0.25:
                continue
            bl.append(((d.x * 0.82, d.y * 0.8 + 0.1, 0.42 + d.z * 0.68), (0.33, 0.33, 0.33)))
        _meta_cloud(J, "Afro", bl, m)
    elif style == "curls":                                # soft curls on top, a few falling on the forehead
        _cap(J, m, hz - 0.16, -hz * 0.4); bl = []
        for i in range(30):
            a = i * 2.399963; q = math.sqrt((i + 0.5) / 30); bl.append(((math.cos(a) * q * hx * 1.02, math.sin(a) * q * hy * 1.02, hz + 0.18 + r.uniform(-0.03, 0.1) - q * 0.1), (0.25, 0.25, 0.22)))
        for x in (-0.5, -0.24, 0.02, 0.28, 0.52):
            bl.append(((x, -hy - 0.02, hz - 0.05 - r.uniform(0, 0.12)), (0.19, 0.17, 0.19)))
        _meta_cloud(J, "Curls2", bl, m)
    elif style == "bob2":                                 # chin-length bob with a jagged fringe
        _cap(J, m, hz - 0.2, -hz - 0.05, pad=0.07, side_y=-0.08)
        for s in (-1, 1):
            for y in (-0.42, -0.1, 0.22, 0.5):
                _clump(J, m, (s * (hx - 0.05), y, hz + 0.02), (s * (hx + 0.14), y, -hz - 0.14), 0.25, (s * 0.2, 0, 0.0), 1.1)
        for x in (-0.48, -0.24, 0.0, 0.24, 0.48):
            _clump(J, m, (x, -hy * 0.45, hz + 0.1), (x * 1.04, fr, hz - 0.36 - r.uniform(0, 0.07)), 0.19, (0, -0.1, 0.12))
    elif style == "long2":                                # long hair down the back, two front strands
        _cap(J, m, hz - 0.14, -hz - 0.1, pad=0.07, side_y=0.0)
        for i in range(8):
            x = -0.66 + i * 0.188; _clump(J, m, (x, 0.38, hz), (x * 1.18, hy + 0.32, -hz - 1.3 - r.uniform(0, 0.3)), 0.27, (0, 0.2, 0), 1.05)
        for s in (-1, 1):
            _clump(J, m, (s * 0.24, -hy * 0.5, hz + 0.11), (s * (hx + 0.1), -hy + 0.1, -hz - 0.8), 0.23, (s * 0.26, -0.04, 0.2), 1.0); _clump(J, m, (s * (hx - 0.1), 0.0, hz), (s * (hx + 0.16), 0.0, -hz - 0.7), 0.25, (s * 0.15, 0, 0), 1.0)
    elif style == "pony":                                 # high ponytail, side fringe
        s = r.choice((-1, 1)); _cap(J, m, hz - 0.14, -hz * 0.8, side_y=0.02)
        for x in (-0.45, -0.15, 0.15, 0.45):
            _clump(J, m, (x * 0.3 - s * 0.2, -hy * 0.2, hz + 0.1), (x + s * 0.2, fr, hz - 0.27 - r.uniform(0, 0.08)), 0.2, (0, -0.08, 0.1))
        _meta_cloud(J, "PonyTie", [((0, hy + 0.08, hz - 0.05), (0.2, 0.2, 0.2))], m)
        for i in range(5):
            x = -0.2 + i * 0.1; _clump(J, m, (x * 0.6, hy + 0.1, hz - 0.03), (x * 1.6, hy + 0.55, -hz - 0.75 - r.uniform(0, 0.2)), 0.25, (0, 0.34, 0.25), 1.15)
    elif style == "buns":                                 # two buns on top, fringe
        _cap(J, m, hz - 0.16, -hz * 0.6)
        _meta_cloud(J, "Buns", [((-0.52, 0.06, hz + 0.3), (0.36, 0.36, 0.36)), ((0.52, 0.06, hz + 0.3), (0.36, 0.36, 0.36))], m)
        for x in (-0.48, -0.24, 0.0, 0.24, 0.48):
            _clump(J, m, (x * 0.6, -hy * 0.4, hz + 0.1), (x, fr, hz - 0.3 - r.uniform(0, 0.08)), 0.19, (0, -0.08, 0.12))
    elif style == "blade":                                # a tall crest of blades, short sides in a darker tone
        dk = matte(f"hairdk{rgb}", tuple(int(v * 0.55) for v in rgb), 0.5); _cap(J, dk, hz - 0.14, -hz * 0.3, pad=0.025)
        for i in range(9):
            y = -hy + 0.02 + i * (2 * hy - 0.04) / 8; h = 0.62 + 0.34 * math.sin(math.pi * (i + 1) / 10); x = 0.12 * (1 if i % 2 else -1)
            _clump(J, m, (x, y, hz + 0.03), (x * 1.5, y + 0.26, hz + 0.03 + h), 0.3, (0, -0.08, 0.05))
    elif style == "quiff":                                # high front wave, brushed up and back
        _cap(J, m, hz - 0.11, -hz * 0.4)
        for i in range(6):
            x = -hx * 0.78 + i * (2 * hx * 0.78) / 5; c = 1 - abs(x) / hx
            _clump(J, m, (x, -hy + 0.02, hz - 0.06), (x * 0.8 + 0.06, hy * 0.8, hz + 0.12 + 0.34 * c), 0.33, (0, -0.42, 0.38 + 0.32 * c), 1.12)
        for i in range(5):
            x = -0.48 + i * 0.24; _clump(J, m, (x, 0.0, hz + 0.1), (x, hy + 0.12, hz - 0.22), 0.25, (0, 0.05, 0.2))


def wear(J, spec):
    """Details the generator's outfits add on top of factory.outfit: hems, cuffs, pockets, soles, layers."""
    d = spec.get("wear")
    if not d:
        return
    B = J["B"]; tw, td, th = B["torso"]; lh = B["leg"][1]; O = J["O"]; T = J["torso"]; front = -td / 2; top = spec.get("top", (60, 120, 220)); part = lambda n, s, l, m, p=T, r=0.05: rbox(n, s, V(l), m, r=r, parent=p)
    dk = matte(f"dk{top}", tuple(int(c * 0.72) for c in top), 0.8); dk["fabric"] = "knit"
    for sx, s in ((-1, "R"), (1, "L")):                   # sneakers: a white sole under the shoe
        t_, w, L, x = J[f"leg{s}_geom"]; part("Sole", (w + 0.1, td * 0.9 + 0.28, 0.12), (t_.x, O.y - 0.08, O.z + 0.06), matte("sole", (250, 248, 240), 0.45), J.get(f"knee{s}", J[f"hip{s}"]), 0.05)
    if "hem" in d:
        part("Hem", (tw + 0.05, td + 0.05, 0.2), O + V((0, 0, lh + 0.1)), dk, T, 0.07)
    if "hood" in d:                                       # a real hood collar around the neck, cord ends hang on the chest
        part("HoodRing", (tw * 0.72, td + 0.12, 0.3), O + V((0, 0.04, lh + th - 0.02)), dk, T, 0.13)
    if "zip" in d:
        part("Zip", (0.07, 0.05, th * 0.92), O + V((0, front - 0.03, lh + th / 2)), matte("silver", (205, 208, 216), 0.25), T, 0.015)
    if "pocket" in d:
        part("Pocket", (tw * 0.66, 0.07, th * 0.3), O + V((0, front - 0.03, lh + th * 0.24)), dk, T, 0.06)
    if "vest" in d:                                       # puffy vest: quilted bands over the top
        c = spec.get("vest_color", (250, 120, 60)); vm = matte(f"fabric_vest{c}", c, 0.55)
        for i in range(4):
            part("Vest", (tw + 0.13, td + 0.13, th * 0.25), O + V((0, 0, lh + th * (0.13 + i * 0.245))), vm, T, 0.1)
        part("VestGap", (0.1, 0.05, th * 0.98), O + V((0, front - 0.09, lh + th / 2)), matte(f"top{top}", top), T, 0.02)
    if "straps" in d:                                     # overalls: bib and straps
        c = spec.get("pants", (50, 56, 70)); pm = matte(f"pants{c}", c, 0.7)
        part("Bib", (tw * 0.6, 0.08, th * 0.52), O + V((0, front - 0.03, lh + th * 0.3)), pm, T, 0.05)
        for s_ in (-1, 1):
            part("Strap", (0.2, td + 0.07, 0.12), O + V((s_ * tw * 0.24, 0, lh + th - 0.03)), pm, T, 0.03); part("StrapF", (0.2, 0.07, th * 0.4), O + V((s_ * tw * 0.24, front - 0.03, lh + th * 0.76)), pm, T, 0.03)
            part("Button", (0.12, 0.05, 0.12), O + V((s_ * tw * 0.24, front - 0.08, lh + th * 0.56)), matte("gold", (240, 196, 60), 0.3), T, 0.05)
    if "scarf" in d:
        c = spec.get("scarf_color", (220, 60, 60)); sm = matte(f"fabric_scarf{c}", c, 0.8); sm["fabric"] = "knit"
        part("Scarf", (tw * 0.78, td + 0.24, 0.32), O + V((0, 0, lh + th + 0.02)), sm, T, 0.14); part("ScarfEnd", (0.42, 0.1, th * 0.56), O + V((tw * 0.15, front - 0.09, lh + th * 0.62)), sm, T, 0.05)
    if "bag" in d:                                        # small backpack with straps
        c = spec.get("bag_color", (60, 70, 110)); bm = matte(f"fabric_bag{c}", c, 0.6)
        part("Bag", (tw * 0.68, 0.5, th * 0.74), O + V((0, td / 2 + 0.25, lh + th * 0.55)), bm, T, 0.12)
        for s_ in (-1, 1):
            part("BagStrap", (0.18, 0.06, th * 0.8), O + V((s_ * tw * 0.3, front - 0.03, lh + th * 0.6)), bm, T, 0.02)
    if "stripes" in d:                                    # two bold stripes across the chest and back
        c = spec.get("stripe_color", (250, 248, 240)); st = matte(f"top{c}", c, 0.65)
        part("Stripe", (tw + 0.04, td + 0.04, th * 0.15), O + V((0, 0, lh + th * 0.6)), st, T, 0.03); part("Stripe", (tw + 0.04, td + 0.04, th * 0.15), O + V((0, 0, lh + th * 0.34)), st, T, 0.03)
    if "star" in d:                                       # a plain shape on the chest
        c = spec.get("print", (255, 214, 70)); pm = matte(f"top{c}", c, 0.6); pts = [((0.42 if i % 2 == 0 else 0.18) * math.sin(i * math.pi / 5), (0.42 if i % 2 == 0 else 0.18) * math.cos(i * math.pi / 5)) for i in range(10)]
        n = len(pts); vs = [(x, -0.03, z) for x, z in pts] + [(x, 0.03, z) for x, z in pts]; fs = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
        me = bpy.data.meshes.new("Star"); me.from_pydata(vs, [], fs); me.update(); me.materials.append(pm); ob = bpy.data.objects.new("Star", me); bpy.context.collection.objects.link(ob); ob.location = O + V((0, front - 0.02, lh + th * 0.58)); keep_parent(ob, T)
