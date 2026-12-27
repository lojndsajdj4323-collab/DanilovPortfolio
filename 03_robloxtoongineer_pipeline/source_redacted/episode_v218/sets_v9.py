# sets_v9.py — V009 Whistle Town: metal street roofs, town hall + square, giant falling things (duck, dog food box, trumpet,
# hammer, ball, nails box, cement bag, sandwich), road crack, trucks, toy drum, kettles, bells, red flag, swings, band room,
# library, paint, cloud deck with a gap, giant hands, giant houses, music notes, falling shadow.
import math, random, os
import bpy
from mathutils import Vector as V, Matrix
import cast, burbs as B, setkit as K, vfx
from rig import rbox, empty, keep_parent
import sets_local as SL
import act as A

M = cast.matte
IMG = SL.IMG
_cyl, _sphere = SL._cyl, SL._sphere


def _par(objs, root):
    for o in objs: keep_parent(o, root)


def no_shadow(objs):
    for o in objs:
        try: o.visible_shadow = False
        except Exception: pass


# ------------------------------------------------------------------ keyframe helpers for props
def fall(root, f0, f1, p_land, h=260.0, rot0=(0, 0, 0), rot1=(0, 0, 0)):
    """A thing drops out of the sky: at p_land + h at f0, accelerating, lands at f1. Hidden (far) before f0."""
    root.rotation_mode = "XYZ"; p = V(p_land)
    A.loc(root, 0, V((0, 3000, -900)), "CONSTANT"); A.loc(root, f0 - 1, V((0, 3000, -900)), "CONSTANT")
    n = max(2, f1 - f0)
    for i in range(n + 1):
        u = i / n; z = h * (1 - u * u)
        A.loc(root, f0 + i, p + V((0, 0, z)), "LINEAR")
        root.rotation_euler = tuple(math.radians(a + (b - a) * u) for a, b in zip(rot0, rot1)); root.keyframe_insert("rotation_euler", frame=f0 + i)
    A.loc(root, f1 + 1, p, "CONSTANT")


def lower(root, f0, f1, p_land, h=120.0):
    """Slowly lowered on ropes (ease out)."""
    root.rotation_mode = "XYZ"; p = V(p_land)
    A.loc(root, 0, V((0, 3000, -900)), "CONSTANT"); A.loc(root, f0 - 1, V((0, 3000, -900)), "CONSTANT")
    n = max(2, (f1 - f0) // 3)
    for i in range(n + 1):
        u = i / n; e = 1 - (1 - u) ** 2
        A.loc(root, f0 + round((f1 - f0) * u), p + V((0, 0, h * (1 - e))), "LINEAR")
    A.loc(root, f1 + 1, p, "CONSTANT")


def place_at(root, f, p, rz=None):
    root.rotation_mode = "XYZ"
    if rz is not None: root.rotation_euler = (0, 0, math.radians(rz)); root.keyframe_insert("rotation_euler", frame=f)
    A.loc(root, f, V(p), "CONSTANT")


def impact(at, f, size=1.0, seed=1, col=(210, 196, 170)):
    """Landing: a dust ring + chunks."""
    p = V(at); before = set(bpy.data.objects)
    vfx.puff(p + V((0, 0, 1.0 * size)), f, n=14, size=3.0 * size, color=col, spread=9 * size, rise=3 * size, life=26, seed=seed)
    vfx.debris(p + V((0, 0, 1.0)), f, n=16, color=(150, 140, 130), size=0.7 * size, speed=14 * size, up=10 * size, ground=0.1, life=30, seed=seed + 7)
    bpy.context.scene.frame_set(f + 44)
    for o in bpy.data.objects:                      # chunks lying around later read as junk: gone 1.5 s after the hit
        if o not in before and o.parent is None:
            A.scale(o, f + 44, tuple(o.scale), "CONSTANT"); A.scale(o, f + 45, (0, 0, 0), "CONSTANT")


def shadow(name, at, r, f0, f1, alpha_max=0.55):
    """A dark spot on the ground that grows while a thing falls onto it."""
    m = bpy.data.materials.new(name + "_m"); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes.get("Principled BSDF"); b.inputs["Base Color"].default_value = (0.02, 0.02, 0.03, 1); b.inputs["Roughness"].default_value = 1
    b.inputs["Alpha"].default_value = alpha_max
    try: m.surface_render_method = "BLENDED"
    except Exception: m.blend_method = "BLEND"
    m["look_done"] = True
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=r, fill_type="NGON", location=V(at) + V((0, 0, 0.16)))
    o = bpy.context.object; o.name = name; o.data.materials.append(m); o.visible_shadow = False
    A.scale(o, 0, (0, 0, 0), "CONSTANT"); A.scale(o, f0 - 1, (0, 0, 0), "CONSTANT"); A.scale(o, f0, (0.15, 0.15, 1)); A.scale(o, f1, (1, 1, 1))
    A.scale(o, f1 + 1, (1, 1, 1), "CONSTANT"); A.scale(o, f1 + 2, (0, 0, 0), "CONSTANT")
    return o


NL = [0]


def note_shape(name, col=(60, 190, 255), s=1.0):
    """A chunky 3D music note (eighth note), glowing; root at its head."""
    root = empty(name, V((0, 0, 0))); mt = K.glow("note_glow", col, 1.6, base=col, rough=0.3); mt["look_done"] = True
    o = _sphere(name + "_H", V((0, 0, 0)), 0.32 * s, mt, sc=(1.25, 0.6, 0.95)); keep_parent(o, root)
    rbox(name + "_S", (0.1 * s, 0.1 * s, 1.1 * s), V((0.34 * s, 0, 0.55 * s)), mt, r=0.03 * s, parent=root)
    rbox(name + "_F", (0.42 * s, 0.1 * s, 0.14 * s), V((0.52 * s, 0, 1.05 * s)), mt, r=0.04 * s, parent=root, rot=(0, math.radians(-30), 0))
    root.rotation_mode = "XYZ"
    return root


def notes(at, f0, f1, n=6, seed=1, up=(0, 0, 1), spread=1.6, rise=5.0, s=0.8, cols=((60, 190, 255), (120, 230, 140), (255, 210, 60))):
    """Whistling: notes float up from the mouth and fade (scale to 0), one every few frames over [f0, f1]."""
    r = random.Random(seed); p = V(at); out = []
    step = max(3, (f1 - f0) // max(1, n))
    for k in range(n):
        NL[0] += 1; o = note_shape(f"Note{NL[0]}", cols[k % len(cols)], s * r.uniform(0.8, 1.2)); fa = f0 + k * step; life = 26
        d = V((r.uniform(-spread, spread), r.uniform(-spread, spread), 0)) + V(up) * rise
        A.scale(o, 0, (0, 0, 0), "CONSTANT"); A.scale(o, fa - 1, (0, 0, 0), "CONSTANT"); A.scale(o, fa, (0.2, 0.2, 0.2)); A.scale(o, fa + 5, (1, 1, 1))
        A.scale(o, fa + life - 6, (1, 1, 1)); A.scale(o, fa + life, (0, 0, 0)); A.scale(o, fa + life + 1, (0, 0, 0), "CONSTANT")
        A.loc(o, fa, p, "LINEAR"); A.loc(o, fa + life, p + d, "LINEAR")
        o.rotation_euler = (0, math.radians(r.uniform(-20, 20)), math.radians(r.uniform(0, 360))); o.keyframe_insert("rotation_euler", frame=fa)
        o.rotation_euler = (0, math.radians(r.uniform(-20, 20)), o.rotation_euler.z + math.radians(r.uniform(-60, 60))); o.keyframe_insert("rotation_euler", frame=fa + life)
        out.append(o)
    return out


# ------------------------------------------------------------------ the town: metal street roof, town hall, square, crack
def metal_roof(y0, y1, z=17.0, w=34.0):
    """A corrugated metal roof over the whole street (road + walks) on steel posts; casts no shadow (the street stays bright)."""
    met = M("metal_roof", (176, 186, 196), 0.32); dk = M("metal_rib", (130, 140, 152), 0.35); post = M("pole_roof", (90, 98, 110), 0.4)
    objs = [rbox("MR_Sheet", (w, y1 - y0, 0.3), V((0, (y0 + y1) / 2, z)), met, r=0)]
    for x in range(int(-w / 2) + 1, int(w / 2), 2): objs.append(rbox("MR_Rib", (0.5, y1 - y0, 0.3), V((x, (y0 + y1) / 2, z + 0.25)), dk, r=0.1))
    for y in range(int(y0) + 4, int(y1), 18):
        for x in (-11.4, 11.4):
            objs.append(rbox("MR_Post", (0.5, 0.5, z), V((x, y, z / 2)), post, r=0.05))
            objs.append(rbox("MR_Beam", (0.4, 0.4, 3.0), V((x - math.copysign(1.1, x), y, z - 1.3)), post, r=0.05, rot=(0, math.radians(math.copysign(45, -x)), 0)))
        objs.append(rbox("MR_Cross", (w, 0.5, 0.6), V((0, y, z - 0.4)), post, r=0.05))
    no_shadow(objs)
    return objs


def town_hall(at):
    """Town hall facing -Y: white body, columns, steps, a red roof with a clock; roof is its own object (sags later)."""
    A_ = V(at); P = lambda x, y, z=0.0: A_ + V((x, y, z))
    wall = M("hall_wall", (246, 236, 214), 0.6); trim = M("hall_trim", (250, 250, 246), 0.5); red = M("hall_roof", (200, 70, 60), 0.5)
    rbox("TH_Body", (36, 18, 16), P(0, 9, 8), wall, r=0.1)
    for k in range(3): rbox("TH_Step", (24, 1.4, 0.4 * (3 - k)), P(0, -1.6 - k * 1.4, 0.2 * (3 - k)), trim, r=0.03)
    for x in (-9, -4.5, 0, 4.5, 9): _cyl("TH_Col", P(x, -0.8, 8.0), 0.8, 14.8, trim, v=20)
    rbox("TH_Porch", (22, 3.6, 1.4), P(0, -0.6, 15.8), trim, r=0.05)
    win = M("hall_win", (120, 170, 220), 0.2)
    for x in (-14, -11, 11, 14):
        for z in (5, 11): rbox("TH_Win", (2.0, 0.3, 3.2), P(x, -0.1, z), win, r=0.04)
    rbox("TH_Door", (5, 0.3, 7.5), P(0, -0.1, 3.75), M("hall_door", (110, 70, 40), 0.5), r=0.05)
    K.img_plane("TH_Sign", IMG("sign_townhall"), 12, 3.6, P(0, -2.62, 18.6), emit=0.4)
    rbox("TH_SignBack", (12.4, 0.3, 4.0), P(0, -2.3, 18.6), trim, r=0.05)
    roof = empty("TH_RoofPiv", P(0, 9, 16)); roof.rotation_mode = "XYZ"
    ro = B.prism_roof("TH_Roof", 38, 20, 7, 16, red, loc=P(0, 9, 0), over=1.0) if hasattr(B, "prism_roof") else None
    parts = [ro] if ro else []
    tower = rbox("TH_Tower", (5, 5, 6), P(0, 9, 26), wall, r=0.05); parts.append(tower)
    clk = _cyl("TH_Clock", P(0, 6.4, 26.5), 1.8, 0.3, M("clock_face", (250, 246, 230), 0.5), rot=(math.radians(90), 0, 0)); parts.append(clk)
    parts.append(rbox("TH_TowerCap", (6, 6, 1), P(0, 9, 29.5), red, r=0.1))
    for o in parts: keep_parent(o, roof)
    return dict(roof=roof, roof_top=P(0, 9, 23), front=P(0, -6), door=P(0, -1.5))


def square(at, size=(70, 54)):
    A_ = V(at); objs = [rbox("SQ_Pave", (size[0], size[1], 0.5), A_ + V((0, 0, 0.25)), M("square_paving", (214, 200, 180), 0.8), r=0)]
    seam = M("square_seam", (186, 172, 150), 0.8)
    for i in range(-int(size[0] / 2) + 3, int(size[0] / 2), 6): objs.append(rbox("SQ_Seam", (0.12, size[1], 0.02), A_ + V((i, 0, 0.505)), seam, r=0))
    for j in range(-int(size[1] / 2) + 3, int(size[1] / 2), 6): objs.append(rbox("SQ_Seam", (size[0], 0.12, 0.02), A_ + V((0, j, 0.505)), seam, r=0))
    return objs


def crack(name, at, w=24.0):
    """The road broken in half: a dark jagged gap across the road + tilted slabs."""
    A_ = V(at); dark = M("crack_dark", (30, 26, 24), 0.9); asph = M("road_asphalt", (72, 74, 84), 0.85)
    root = empty(name, A_); r = random.Random(3); objs = []
    for k in range(10):
        x = -w / 2 + (k + 0.5) * w / 10
        objs.append(rbox(name + "_Gap", (w / 10 + 0.2, r.uniform(1.6, 2.6), 0.2), A_ + V((x, r.uniform(-0.4, 0.4), 0.07)), dark, r=0))
    for sgn in (-1, 1):
        for k in range(5):
            x = -w / 2 + (k + 0.5) * w / 5
            objs.append(rbox(name + "_Slab", (w / 5 - 0.3, 3.0, 0.5), A_ + V((x, sgn * 2.4, 0.3)), asph, r=0.05,
                             rot=(math.radians(sgn * r.uniform(8, 16)), math.radians(r.uniform(-5, 5)), 0)))
    _par(objs, root)
    return root


def truck(name, at, rz=0.0, col=(250, 150, 30)):
    """A repair truck: cab + flat bed with a striped barrier; front to -Y before rz."""
    L = V(at); root = empty(name, L); c = M(f"truck{col}", col, 0.45); dk = M("tire", (30, 30, 34), 0.8); gl = M("truck_glass", (120, 170, 210), 0.15)
    objs = [rbox(name + "_Cab", (5.0, 4.2, 4.4), L + V((0, -4.6, 3.0)), c, r=0.3), rbox(name + "_Win", (4.4, 0.2, 1.8), L + V((0, -6.75, 3.9)), gl, r=0.05),
            rbox(name + "_Bed", (5.2, 8.0, 1.0), L + V((0, 1.6, 1.9)), M("truck_bed", (90, 96, 110), 0.5), r=0.1),
            rbox(name + "_Load", (4.6, 5.0, 2.0), L + V((0, 2.0, 3.4)), M("truck_load", (230, 230, 226), 0.6), r=0.1),
            rbox(name + "_Light", (1.2, 0.8, 0.5), L + V((0, -4.6, 5.4)), K.glow("truck_beacon", (255, 160, 30), 4.0), r=0.15)]
    for sy in (-4.4, 3.6):
        for sx in (-2.5, 2.5): objs.append(_cyl(name + "_Tire", L + V((sx, sy, 1.0)), 1.0, 0.8, dk, rot=(0, math.radians(90), 0), v=20))
    _par(objs, root); root.rotation_mode = "XYZ"; root.rotation_euler = (0, 0, math.radians(rz))
    return root


# ------------------------------------------------------------------ giant falling things
def duck(name, s=1.0):
    root = empty(name, V((0, 0, 0))); y = M("duck_yellow", (255, 214, 40), 0.3); o = M("duck_beak", (255, 130, 30), 0.35); b = M("duck_eye", (20, 20, 24), 0.2)
    objs = [_sphere(name + "_Body", V((0, 0, 3.0 * s)), 3.4 * s, y, sc=(1.0, 1.35, 0.8)), _sphere(name + "_Head", V((0, -2.8 * s, 6.4 * s)), 2.1 * s, y),
            _sphere(name + "_Beak", V((0, -4.8 * s, 6.0 * s)), 1.0 * s, o, sc=(1.1, 1.0, 0.45)), _sphere(name + "_Tail", V((0, 3.9 * s, 4.4 * s)), 1.2 * s, y, sc=(0.8, 1.0, 0.8))]
    for sx in (-1, 1): objs.append(_sphere(name + "_Eye", V((sx * 1.0 * s, -4.3 * s, 7.0 * s)), 0.32 * s, b))
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def big_box(name, img, w, d, h, side_img=None, col=(240, 120, 40)):
    """A cardboard box; root at the bottom centre; the picture on its -Y face."""
    root = empty(name, V((0, 0, 0))); objs = [rbox(name + "_Box", (w, d, h), V((0, 0, h / 2)), M(f"box{col}", col, 0.7), r=0.15 * min(w, d) / 6)]
    pl, _ = K.img_plane(name + "_Front", img, w * 0.98, h * 0.98, V((0, -d / 2 - 0.05, h / 2)), emit=0.12); objs.append(pl)
    if side_img:
        for sx in (-1, 1):
            p2, _ = K.img_plane(name + "_Side", side_img, d * 0.98, h * 0.98, V((sx * (w / 2 + 0.05), 0, h / 2)), rot=(math.radians(90), 0, math.radians(90 * sx)), emit=0.1); objs.append(p2)
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def kibble_pile(name, at, r=8.0, n=70, seed=2):
    A_ = V(at); root = empty(name, A_); rr = random.Random(seed); m = M("kibble", (150, 90, 50), 0.6); objs = []
    for k in range(n):
        a = rr.uniform(0, 6.28); d = r * math.sqrt(rr.random()); h = (1 - d / r) * 2.2
        objs.append(rbox(name + "_K", (0.9, 0.7, 0.5), A_ + V((d * math.cos(a), d * math.sin(a), h + 0.25)), m, r=0.2, rot=(rr.uniform(0, 3), rr.uniform(0, 3), rr.uniform(0, 3))))
    _par(objs, root)
    return root


def trumpet(name, s=1.0):
    """A brass trumpet along X (bell at +X); root at the middle of the pipe."""
    root = empty(name, V((0, 0, 0))); br = M("brass_trumpet", (240, 190, 60), 0.22); br["look_done"] = False
    objs = [_cyl(name + "_Pipe", V((0, 0, 0)), 0.32 * s, 9.0 * s, br, rot=(0, math.radians(90), 0), v=24),
            _cyl(name + "_Pipe2", V((-0.5 * s, 0, -1.2 * s)), 0.3 * s, 6.0 * s, br, rot=(0, math.radians(90), 0), v=24),
            _cyl(name + "_Mouth", V((-4.7 * s, 0, 0)), 0.5 * s, 0.6 * s, br, rot=(0, math.radians(90), 0), v=24)]
    bell = K.lathe(name + "_Bell", [(0.34 * s, 0), (0.6 * s, 1.0 * s), (1.2 * s, 2.0 * s), (2.4 * s, 2.8 * s)], br, segs=40, close_top=False, close_bot=False)
    bell.location = V((4.3 * s, 0, 0)); bell.rotation_euler = (0, math.radians(90), 0); objs.append(bell)
    for k in range(3):
        objs.append(_cyl(name + "_Valve", V((-0.8 * s + k * 0.9 * s, 0, 0.9 * s)), 0.3 * s, 1.6 * s, br, v=20))
        objs.append(_cyl(name + "_Cap", V((-0.8 * s + k * 0.9 * s, 0, 1.8 * s)), 0.38 * s, 0.25 * s, M("trumpet_cap", (250, 240, 220), 0.3), v=20))
    rbox(name + "_Bend", (0.6 * s, 0.6 * s, 1.8 * s), V((-3.4 * s, 0, -0.6 * s)), br, r=0.28 * s, parent=root)
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def hammer(name, s=1.0):
    """A giant hammer lying along Y: handle + steel head; root at the head's bottom."""
    root = empty(name, V((0, 0, 0)))
    objs = [rbox(name + "_Head", (3.0 * s, 7.0 * s, 3.0 * s), V((0, 0, 1.5 * s)), M("hammer_steel", (110, 116, 128), 0.25), r=0.25 * s),
            rbox(name + "_Handle", (1.3 * s, 1.3 * s, 15 * s), V((0, 0, 9.0 * s)), M("hammer_wood", (180, 120, 66), 0.5), r=0.4 * s),
            rbox(name + "_Grip", (1.5 * s, 1.5 * s, 4.0 * s), V((0, 0, 14.5 * s)), M("hammer_grip", (220, 60, 50), 0.6), r=0.5 * s)]
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def ball(name, r=7.0, col=(250, 90, 140)):
    root = empty(name, V((0, 0, 0))); m = M("rubber_ball", col, 0.3)
    o = _sphere(name + "_B", V((0, 0, r)), r, m, seg=40); keep_parent(o, root)
    bd = M("ball_band", (255, 230, 90), 0.3)
    b = _cyl(name + "_Band", V((0, 0, r)), r * 1.005, r * 0.18, bd, v=48); keep_parent(b, root)
    root.rotation_mode = "XYZ"
    return root


def nails_box(name, s=1.0):
    return big_box(name, IMG("box_nails"), 8 * s, 4 * s, 6 * s, col=(90, 110, 130))


def cement_bag(name, s=1.0):
    root = empty(name, V((0, 0, 0))); m = M("cement_paper", (220, 210, 190), 0.8)
    o = rbox(name + "_Bag", (7 * s, 4 * s, 9 * s), V((0, 0, 4.5 * s)), m, r=1.2 * s); keep_parent(o, root)
    pl, _ = K.img_plane(name + "_Lbl", IMG("bag_cement"), 6.0 * s, 7.4 * s, V((0, -2.06 * s, 4.5 * s)), emit=0.1); keep_parent(pl, root)
    root.rotation_mode = "XYZ"
    return root


def rope(name, top_z, at_z, x=0.0, y=0.0, parent=None, r=0.12, col=(214, 180, 120)):
    """A rope going straight up from (x, y, at_z) to top_z (in the parent's space)."""
    h = top_z - at_z; o = rbox(name, (r * 2, r * 2, h), V((x, y, at_z + h / 2)), M("rope", col, 0.8), r=r * 0.9)
    if parent: keep_parent(o, parent)
    return o


def sandwich(name, s=1.0):
    root = empty(name, V((0, 0, 0))); P = lambda z: V((0, 0, z * s)); objs = []
    bread = M("bread", (238, 196, 130), 0.7); crust = M("crust", (190, 130, 70), 0.7)
    objs.append(rbox(name + "_Bot", (20 * s, 20 * s, 2.2 * s), P(1.1), bread, r=0.8 * s))
    objs.append(rbox(name + "_Let", (21.5 * s, 21.5 * s, 0.5 * s), P(2.5), M("lettuce", (110, 200, 70), 0.6), r=0.25 * s, rot=(0, 0, math.radians(8))))
    objs.append(rbox(name + "_Ham", (20.5 * s, 20.5 * s, 0.7 * s), P(3.1), M("ham", (240, 140, 150), 0.5), r=0.3 * s, rot=(0, 0, math.radians(-5))))
    objs.append(rbox(name + "_Che", (21 * s, 21 * s, 0.4 * s), P(3.7), M("cheese", (255, 210, 70), 0.4), r=0.1 * s, rot=(0, 0, math.radians(45))))
    objs.append(rbox(name + "_Top", (20 * s, 20 * s, 2.2 * s), P(5.0), bread, r=0.8 * s))
    objs.append(rbox(name + "_Crust", (20.4 * s, 20.4 * s, 0.5 * s), P(6.0), crust, r=0.4 * s))
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def package(name, s=1.0, col=(200, 150, 90)):
    root = empty(name, V((0, 0, 0)))
    o = rbox(name + "_P", (2.4 * s, 2.0 * s, 1.8 * s), V((0, 0, 0.9 * s)), M(f"pkg{col}", col, 0.7), r=0.12 * s); keep_parent(o, root)
    t = rbox(name + "_T", (0.4 * s, 2.06 * s, 1.86 * s), V((0, 0, 0.9 * s)), M("pkg_tape", (240, 230, 200), 0.6), r=0.05 * s); keep_parent(t, root)
    root.rotation_mode = "XYZ"
    return root


# ------------------------------------------------------------------ hand props
def toy_drum(name, s=1.0):
    root = empty(name, V((0, 0, 0)))
    objs = [_cyl(name + "_Shell", V((0, 0, 0)), 0.75 * s, 0.7 * s, M("drum_red", (230, 50, 60), 0.4), v=24),
            _cyl(name + "_Skin", V((0, 0, 0.37 * s)), 0.74 * s, 0.04 * s, M("drum_skin", (250, 246, 236), 0.6), v=24),
            _cyl(name + "_RimT", V((0, 0, 0.33 * s)), 0.8 * s, 0.1 * s, M("drum_rim", (250, 210, 60), 0.3), v=24),
            _cyl(name + "_RimB", V((0, 0, -0.33 * s)), 0.8 * s, 0.1 * s, M("drum_rim", (250, 210, 60), 0.3), v=24)]
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def stick(name, s=1.0):
    root = empty(name, V((0, 0, 0)))
    rbox(name + "_S", (0.1 * s, 0.1 * s, 1.1 * s), V((0, 0, -0.45 * s)), M("stick_wood", (220, 170, 110), 0.5), r=0.03 * s, parent=root)
    o = _sphere(name + "_T", V((0, 0, -1.0 * s)), 0.14 * s, M("stick_tip", (250, 246, 236), 0.5)); keep_parent(o, root)
    root.rotation_mode = "XYZ"
    return root


def kettle(name, s=1.0, col=(80, 170, 220)):
    """A kettle with NO whistle; root at its bottom; spout to -Y."""
    root = empty(name, V((0, 0, 0))); m = M(f"kettle{col}", col, 0.25)
    body = K.lathe(name + "_Body", [(0.01, 0), (0.75 * s, 0), (0.85 * s, 0.6 * s), (0.7 * s, 1.1 * s), (0.25 * s, 1.3 * s), (0.01, 1.32 * s)], m, segs=32)
    objs = [body, _cyl(name + "_Spout", V((0, -0.95 * s, 0.75 * s)), 0.13 * s, 0.9 * s, m, rot=(math.radians(-55), 0, 0), v=12),
            rbox(name + "_Handle", (0.14 * s, 1.0 * s, 0.14 * s), V((0, 0, 1.75 * s)), M("kettle_handle", (40, 40, 44), 0.5), r=0.06 * s),
            rbox(name + "_HL", (0.14 * s, 0.14 * s, 0.5 * s), V((0, -0.45 * s, 1.5 * s)), M("kettle_handle", (40, 40, 44), 0.5), r=0.06 * s),
            rbox(name + "_HR", (0.14 * s, 0.14 * s, 0.5 * s), V((0, 0.45 * s, 1.5 * s)), M("kettle_handle", (40, 40, 44), 0.5), r=0.06 * s)]
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def bell(name, s=1.0):
    root = empty(name, V((0, 0, 0))); g = M("bell_gold", (250, 200, 60), 0.2)
    b = K.lathe(name + "_B", [(0.01, 0.0), (0.34 * s, 0.0), (0.3 * s, 0.1 * s), (0.2 * s, 0.4 * s), (0.08 * s, 0.5 * s), (0.01, 0.52 * s)], g, segs=24)
    b.location = V((0, 0, -0.6 * s)); keep_parent(b, root)
    rbox(name + "_H", (0.08 * s, 0.08 * s, 0.4 * s), V((0, 0, -0.1 * s)), M("bell_handle", (130, 80, 40), 0.5), r=0.03 * s, parent=root)
    root.rotation_mode = "XYZ"
    return root


def red_flag(name, s=1.0):
    """A giant referee flag: pole along the hand's -Z, a huge red cloth."""
    root = empty(name, V((0, 0, 0)))
    rbox(name + "_Pole", (0.12 * s, 0.12 * s, 4.4 * s), V((0, 0, -1.6 * s)), M("flag_pole", (240, 240, 236), 0.4), r=0.04 * s, parent=root)
    rbox(name + "_Cloth", (0.06 * s, 3.2 * s, 2.2 * s), V((0, 1.6 * s, -2.7 * s)), M("flag_red", (235, 40, 50), 0.6), r=0.03 * s, parent=root)
    root.rotation_mode = "XYZ"
    return root


def small_trumpet(name, s=1.0):
    return trumpet(name, s * 0.16)


def whistle(name, s=1.0):
    root = empty(name, V((0, 0, 0))); m = M("whistle_metal", (210, 214, 224), 0.2)
    o = _cyl(name + "_B", V((0, 0, 0)), 0.16 * s, 0.24 * s, m, rot=(0, math.radians(90), 0), v=16); keep_parent(o, root)
    rbox(name + "_M", (0.1 * s, 0.32 * s, 0.1 * s), V((0, -0.24 * s, 0.08 * s)), m, r=0.03 * s, parent=root)
    root.rotation_mode = "XYZ"
    return root


def roller(name, s=1.0):
    """A paint roller on a long pole; root at the grip, roller at -Z."""
    root = empty(name, V((0, 0, 0)))
    rbox(name + "_Pole", (0.12 * s, 0.12 * s, 4.4 * s), V((0, 0, -1.6 * s)), M("roller_pole", (230, 200, 70), 0.4), r=0.04 * s, parent=root)
    o = _cyl(name + "_R", V((0, 0, -3.9 * s)), 0.3 * s, 1.6 * s, M("roller_paint", (255, 70, 70), 0.6), rot=(0, math.radians(90), 0), v=16); keep_parent(o, root)
    root.rotation_mode = "XYZ"
    return root


def paint_can(name, at, col=(255, 70, 70)):
    L = V(at); root = empty(name, L)
    o = _cyl(name + "_C", L + V((0, 0, 0.55)), 0.55, 1.1, M("can_metal", (200, 204, 210), 0.3), v=20); keep_parent(o, root)
    o2 = _cyl(name + "_P", L + V((0, 0, 1.11)), 0.5, 0.03, M(f"paint{col}", col, 0.3), v=20); keep_parent(o2, root)
    o3 = rbox(name + "_L", (1.12, 0.05, 0.6), L + V((0, -0.55, 0.6)), M(f"paint{col}", col, 0.5), r=0.02); keep_parent(o3, root)
    root.rotation_mode = "XYZ"
    return root


def lunchbox(name, s=1.0, open_=True):
    root = empty(name, V((0, 0, 0)))
    rbox(name + "_B", (1.4 * s, 0.9 * s, 0.6 * s), V((0, 0, 0.3 * s)), M("lunch_blue", (60, 150, 230), 0.4), r=0.08 * s, parent=root)
    rbox(name + "_In", (1.2 * s, 0.7 * s, 0.05 * s), V((0, 0, 0.58 * s)), M("lunch_in", (240, 240, 236), 0.6), r=0.02 * s, parent=root)
    if open_: rbox(name + "_Lid", (1.4 * s, 0.08 * s, 0.9 * s), V((0, 0.5 * s, 1.05 * s)), M("lunch_blue", (60, 150, 230), 0.4), r=0.04 * s, parent=root)
    root.rotation_mode = "XYZ"
    return root


def town_model(name, s=1.0):
    """The school's model of the town on a green board: tiny houses, a tiny town hall, a grey road. Root at the board centre."""
    root = empty(name, V((0, 0, 0))); objs = [rbox(name + "_Board", (3.0 * s, 2.0 * s, 0.12 * s), V((0, 0, 0)), M("model_board", (110, 190, 90), 0.7), r=0.02 * s),
                                             rbox(name + "_Road", (0.4 * s, 2.0 * s, 0.02 * s), V((0.6 * s, 0, 0.07 * s)), M("road_asphalt", (72, 74, 84), 0.85), r=0)]
    cols = ((240, 120, 100), (120, 180, 240), (250, 220, 120), (200, 140, 220))
    for k, (x, y) in enumerate(((-1.1, -0.6), (-1.1, 0.4), (1.2, -0.6), (1.2, 0.5))):
        objs.append(rbox(name + "_H", (0.45 * s, 0.45 * s, 0.4 * s), V((x * s, y * s, 0.26 * s)), M(f"mh{cols[k]}", cols[k], 0.6), r=0.02 * s))
        objs.append(rbox(name + "_HR", (0.5 * s, 0.5 * s, 0.12 * s), V((x * s, y * s, 0.52 * s)), M("mroof", (180, 70, 60), 0.6), r=0.02 * s))
    objs.append(rbox(name + "_Hall", (0.9 * s, 0.5 * s, 0.5 * s), V((-0.2 * s, 0.6 * s, 0.31 * s)), M("hall_wall", (246, 236, 214), 0.6), r=0.02 * s))
    objs.append(rbox(name + "_HallR", (1.0 * s, 0.55 * s, 0.14 * s), V((-0.2 * s, 0.6 * s, 0.62 * s)), M("hall_roof", (200, 70, 60), 0.5), r=0.02 * s))
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def big_book(name, img, w=3.2, h=2.2):
    """An open book lying flat, pages up; root at its centre."""
    root = empty(name, V((0, 0, 0)))
    rbox(name + "_Cov", (w + 0.2, h + 0.2, 0.2), V((0, 0, -0.1)), M("book_cover", (60, 90, 170), 0.5), r=0.04, parent=root)
    rbox(name + "_Pg", (w, h, 0.22), V((0, 0, 0.02)), M("book_pages", (250, 246, 232), 0.7), r=0.04, parent=root)
    pl, _ = K.img_plane(name + "_Img", img, w * 0.98, h * 0.98, V((0, 0, 0.14)), rot=(0, 0, 0), emit=0.25); keep_parent(pl, root)
    root.rotation_mode = "XYZ"
    return dict(root=root, img=pl)


# ------------------------------------------------------------------ playground, field, swings
def swings(name, at, rz=0.0, broken=False):
    A_ = V(at); root = empty(name, A_); fr = M("swing_frame", (240, 80, 70), 0.4); objs = []
    for sx in (-5, 5):
        for sy in (-1.6, 1.6): objs.append(rbox(name + "_Leg", (0.35, 0.35, 8.4), A_ + V((sx, sy * 0.5, 4.0)), fr, r=0.08, rot=(math.radians(-sy * 11), 0, 0)))
    objs.append(rbox(name + "_Top", (10.6, 0.4, 0.4), A_ + V((0, 0, 8.1)), fr, r=0.1))
    for x in (-2.4, 2.4):
        for dy in (-0.5, 0.5): objs.append(rbox(name + "_Chain", (0.08, 0.08, 5.4), A_ + V((x, dy, 5.4)), M("chain", (200, 200, 206), 0.3), r=0.02))
        objs.append(rbox(name + "_Seat", (1.6, 1.3, 0.18), A_ + V((x, 0, 2.6)), M("swing_seat", (60, 120, 220), 0.5), r=0.05))
    _par(objs, root); root.rotation_mode = "XYZ"; root.rotation_euler = (0, 0, math.radians(rz))
    return root


def slide(name, at, rz=0.0):
    A_ = V(at); root = empty(name, A_); objs = []
    objs.append(rbox(name + "_Tower", (3, 3, 0.3), A_ + V((0, 0, 4.5)), M("slide_deck", (250, 200, 60), 0.5), r=0.05))
    for sx in (-1.3, 1.3):
        for sy in (-1.3, 1.3): objs.append(rbox(name + "_P", (0.3, 0.3, 6), A_ + V((sx, sy, 3)), M("slide_post", (60, 150, 220), 0.4), r=0.05))
    objs.append(rbox(name + "_Chute", (2.0, 7.0, 0.25), A_ + V((0, -4.6, 2.3)), M("slide_chute", (120, 210, 120), 0.3), r=0.05, rot=(math.radians(-36), 0, 0)))
    _par(objs, root); root.rotation_mode = "XYZ"; root.rotation_euler = (0, 0, math.radians(rz))
    return root


def pitch(at, w=40, d=26):
    A_ = V(at); line = M("pitch_line", (250, 250, 246), 0.6); objs = []
    objs.append(rbox("PT_Grass", (w + 4, d + 4, 0.06), A_ + V((0, 0, 0.03)), M("pitch_grass", (90, 176, 70), 0.85), r=0))
    for k in range(-4, 5, 2): objs.append(rbox("PT_Stripe", (w / 9, d, 0.02), A_ + V((k * w / 9, 0, 0.07)), M("pitch_grass2", (104, 190, 82), 0.85), r=0))
    for y in (-d / 2, d / 2): objs.append(rbox("PT_Line", (w, 0.25, 0.03), A_ + V((0, y, 0.09)), line, r=0))
    for x in (-w / 2, 0, w / 2): objs.append(rbox("PT_Line", (0.25, d, 0.03), A_ + V((x, 0, 0.09)), line, r=0))
    for sx in (-1, 1):
        gx = sx * (w / 2 + 0.2)
        for gy in (-3.5, 3.5): objs.append(rbox("PT_GoalPost", (0.3, 0.3, 4.4), A_ + V((gx, gy, 2.2)), line, r=0.06))
        objs.append(rbox("PT_GoalBar", (0.3, 7.3, 0.3), A_ + V((gx, 0, 4.4)), line, r=0.06))
        objs.append(rbox("PT_Net", (2.0, 7.0, 4.2), A_ + V((gx + sx * 1.1, 0, 2.1)), K.glass("goal_net", (250, 250, 250), 0.25), r=0))
    return objs


# ------------------------------------------------------------------ rooms
def room(prefix, at, w, d, h, wall_rgb, floor_rgb, ceil_rgb=(240, 240, 244), lights=2800):
    """A simple bright room centred at `at` (floor z=0): floor, ceiling, 4 walls, ceiling lamps. South wall (y-) open for the camera."""
    A_ = V(at); P = lambda x, y, z=0.0: A_ + V((x, y, z))
    wall = M(prefix + "_wall", wall_rgb, 0.8)
    objs = [rbox(prefix + "_Floor", (w, d, 0.4), P(0, 0, -0.2), M("plank_floor_" + prefix, floor_rgb, 0.6), r=0),
            rbox(prefix + "_Ceil", (w, d, 0.4), P(0, 0, h + 0.2), M(prefix + "_ceil", ceil_rgb, 0.8), r=0),
            rbox(prefix + "_WallN", (w, 0.4, h), P(0, d / 2 + 0.2, h / 2), wall, r=0),
            rbox(prefix + "_WallW", (0.4, d, h), P(-w / 2 - 0.2, 0, h / 2), wall, r=0),
            rbox(prefix + "_WallE", (0.4, d, h), P(w / 2 + 0.2, 0, h / 2), wall, r=0),
            rbox(prefix + "_WallS", (w, 0.4, h), P(0, -d / 2 - 0.2, h / 2), wall, r=0)]
    for x in (-w / 4, w / 4):
        for y in (-d / 4, d / 4):
            rbox(prefix + "_Lamp", (4.0, 1.0, 0.2), P(x, y, h - 0.15), K.glow(prefix + "_lampglow", (255, 240, 210), 3.0), r=0.04)
            K.point_light(prefix + "_Fill", P(x, y, h - 2), (255, 238, 214), lights, 3.0)
    K.point_light(prefix + "_FaceFill", P(0, -d / 4, 7), (255, 236, 215), 1500, 3.0)
    return objs


def band_room(at=(0, 0, 0)):
    A_ = V(at); P = lambda x, y, z=0.0: A_ + V((x, y, z))
    room("BR", A_, 40, 30, 14, (250, 170, 80), (186, 130, 84))
    for k, (y, z) in enumerate(((2, 0.5), (6, 1.0), (10, 1.5))):
        rbox("BR_Riser", (30, 4.0, z), P(0, y + 0.4, z / 2), M("riser", (150, 100, 66), 0.6), r=0.04)
    stand_m = M("music_stand", (40, 40, 46), 0.4)
    stands = []
    for k, x in enumerate((-9, -3, 3, 9)):
        y = 0.4
        rbox("BR_StandPole", (0.12, 0.12, 3.6), P(x, y, 1.8), stand_m, r=0.03)
        rbox("BR_StandDesk", (1.8, 0.1, 1.3), P(x, y - 0.1, 4.1), stand_m, r=0.03, rot=(math.radians(-20), 0, 0))
        stands.append(P(x, y + 2.0))
    K.img_plane("BR_Sign", IMG("sign_band"), 10, 3, P(0, 14.75, 10.6), rot=(math.radians(90), 0, 0), emit=0.35)
    # instruments on the wall
    for k, x in enumerate((-15, 15)):
        t = trumpet(f"BR_WallTr{k}", 0.25); t.location = P(x, 14.6, 8.0)
    drum = _cyl("BR_BassDrum", P(12, 11, 3.0), 1.6, 1.4, M("drum_red", (230, 50, 60), 0.4), rot=(math.radians(90), 0, 0), v=32)
    return dict(stands=stands)


def library(at=(300, 0, 0)):
    A_ = V(at); P = lambda x, y, z=0.0: A_ + V((x, y, z))
    room("LB", A_, 40, 30, 14, (150, 200, 120), (176, 120, 76))
    wood = M("shelf_wood", (150, 96, 60), 0.6); cols = [(220, 70, 60), (60, 130, 210), (250, 190, 60), (100, 180, 100), (170, 90, 190), (240, 140, 60)]
    r = random.Random(9)
    for sx in (-12, 0, 12):
        rbox("LB_Shelf", (10, 1.6, 11), P(sx, 14.0, 5.5), wood, r=0.05)
        for z in (1.8, 4.6, 7.4, 10.2):
            x = sx - 4.5
            while x < sx + 4.3:
                bw = r.uniform(0.35, 0.7); bh = r.uniform(1.6, 2.3)
                rbox("LB_Book", (bw, 1.2, bh), P(x + bw / 2, 13.3, z + bh / 2 - 0.9), M(f"bk{r.randrange(6)}", cols[r.randrange(6)], 0.6), r=0.03)
                x += bw + 0.04
    for sx in (-19.5, 19.5):
        rbox("LB_ShelfS", (1.6, 20, 11), P(sx, 2, 5.5), wood, r=0.05)
    rbox("LB_Table", (10, 5, 0.4), P(0, 2, 3.2), M("lib_table", (186, 126, 80), 0.5), r=0.08)
    for dx in (-4.4, 4.4):
        for dy in (-2, 2): rbox("LB_TLeg", (0.4, 0.4, 3.0), P(dx, 2 + dy, 1.5), wood, r=0.05)
    K.img_plane("LB_Sign", IMG("sign_library"), 10, 3, P(0, 12.9, 12.4), rot=(math.radians(90), 0, 0), emit=0.35)
    return dict(table=P(0, 2, 3.4))


# ------------------------------------------------------------------ sky: cloud deck with a gap, giant hands, giant houses
def cloud_blob(name, at, r, mat, sq=0.45):
    o = _sphere(name, V(at), r, mat, sc=(1.0, 1.0, sq), seg=20); o.visible_shadow = False
    return o


def cloud_deck(centre, z, r0=26.0, r1=180.0, seed=4):
    """A layer of clouds over the square with a closed gap made of two halves (left / right roots) that can slide apart."""
    C = V(centre); rr = random.Random(seed)
    cm = M("cloud_white", (250, 250, 252), 0.9); cm["look_done"] = False
    ring = []
    for k in range(70):
        a = rr.uniform(0, 6.283); d = rr.uniform(r0 + 8, r1)
        ring.append(cloud_blob("CloudRing", C + V((d * math.cos(a), d * math.sin(a), z + rr.uniform(-3, 4))), rr.uniform(18, 30), cm))
    halves = []
    for sgn in (-1, 1):
        root = empty(f"CloudHalf{'L' if sgn < 0 else 'R'}", C + V((0, 0, z))); root.rotation_mode = "XYZ"
        for k in range(10):
            p = C + V((sgn * rr.uniform(4, r0 + 4), rr.uniform(-r0, r0), z + rr.uniform(-3, 3)))
            keep_parent(cloud_blob("CloudGap", p, rr.uniform(14, 20), cm), root)
        halves.append(root)
    return dict(ring=ring, left=halves[0], right=halves[1])


def giant_hand(name, s=1.0, skin=(238, 186, 146), sleeve=(80, 120, 200)):
    """A big blocky open hand, palm toward -Y, fingers up (+Z); root at the wrist."""
    root = empty(name, V((0, 0, 0))); sk = M(f"gh{skin}", skin, 0.45); sl = M(f"gs{sleeve}", sleeve, 0.6)
    objs = [rbox(name + "_Palm", (6 * s, 2.0 * s, 6 * s), V((0, 0, 3 * s)), sk, r=0.8 * s),
            rbox(name + "_Thumb", (1.6 * s, 1.6 * s, 4 * s), V((-3.6 * s, 0, 3.0 * s)), sk, r=0.7 * s, rot=(0, math.radians(35), 0)),
            rbox(name + "_Arm", (5.4 * s, 4.0 * s, 30 * s), V((0, 0.5 * s, -15 * s)), sl, r=1.0 * s)]
    for k in range(4): objs.append(rbox(name + "_F", (1.3 * s, 1.6 * s, 4.4 * s), V((-2.1 * s + k * 1.45 * s, 0, 8.1 * s)), sk, r=0.6 * s))
    no_shadow(objs); _par(objs, root); root.rotation_mode = "XYZ"
    return root


def giant_houses(centre, z, seed=8):
    """A ring of giant houses standing on the cloud deck (seen through the gap and from the cloud level)."""
    C = V(centre); rr = random.Random(seed); out = []
    protos = [B.house_proto(k, at=(0, 0, -700 - k * 40)) for k in range(5)]
    for p, _ in protos: p.hide_render = True; p.hide_viewport = True
    for k in range(9):
        a = math.radians(40 + k * 12); d = rr.uniform(90, 130)
        o = B.place(protos[k % 5][0], C + V((d * math.cos(a), d * math.sin(a), z)), rz=a + math.pi / 2, s=7.0); out.append(o)
    no_shadow(out)
    return out
