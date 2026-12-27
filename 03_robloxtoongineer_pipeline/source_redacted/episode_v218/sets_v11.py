# sets_v11.py — V211 Stolen Sky: the cloud ceiling over the town, the mayor's tower with the crane hook, the basketball court
# with a net roof, the garbage catapult, the wall launcher, balloons, kite, shoe, furniture, the sky town (fridge houses, door streets).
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


def done(m):
    m["look_done"] = True; return m


def cloud_mat():
    m = K.glow("cloud_soft", (255, 255, 255), 2.2, base=(255, 255, 255), rough=0.95); return done(m)


# ------------------------------------------------------------------ the cloud ceiling
def cloud_ceiling(z=70.0, half=240.0, seed=3, holes=(), top=True):
    """A white ceiling of clouds over the whole town: a thick slab + puffy blobs hanging under it (seen from the street) and
    piled on top (seen from above). Casts no shadow: the town stays sunny. holes = [(x, y, r)] kept free (the tower)."""
    rr = random.Random(seed); cm = cloud_mat(); objs = []
    objs.append(rbox("CL_Slab", (2 * half - 10, 2 * half - 10, 6), V((0, 0, z + 3)), cm, r=0))   # only over the town: blue sky at the horizon
    def free(x, y): return all((x - hx) ** 2 + (y - hy) ** 2 > (hr + 4) ** 2 for hx, hy, hr in holes)
    st = 24.0; n = int(2 * half / st)
    for i in range(n + 1):
        for j in range(n + 1):
            x = -half + i * st + rr.uniform(-7, 7); y = -half + j * st + rr.uniform(-7, 7)
            if not free(x, y): continue
            objs.append(SL._sphere("CL_Under", V((x, y, z + rr.uniform(-1.5, 1.5))), rr.uniform(13, 19), cm, sc=(1.0, 1.0, 0.32), seg=16))
    if top:
        st = 30.0; n = int(2 * half / st)
        for i in range(n + 1):
            for j in range(n + 1):
                x = -half + i * st + rr.uniform(-9, 9); y = -half + j * st + rr.uniform(-9, 9)
                if not free(x, y): continue
                objs.append(SL._sphere("CL_Top", V((x, y, z + 6 + rr.uniform(-1, 2))), rr.uniform(15, 24), cm, sc=(1.0, 1.0, 0.36), seg=16))
    no_shadow(objs)
    return objs


def puff(at, f, s=1.0, seed=1):
    """Something pokes into the clouds: a white puff."""
    vfx.puff(V(at), f, n=12, size=3.0 * s, color=(252, 252, 255), spread=5 * s, rise=2 * s, life=20, seed=seed)


# ------------------------------------------------------------------ the mayor's tower + crane hook
def tower(at, h=112.0, arm=30.0, arm_dir=(1, 0)):
    """A tall purple-grey tower that pierces the clouds; a cabin and a crane arm on top. Returns marks: tip (crane arm end),
    top (cabin roof)."""
    A_ = V(at); P = lambda x, y, z=0.0: A_ + V((x, y, z))
    st = M("tower_stone", (132, 118, 168), 0.6); dk = M("tower_dark", (70, 60, 96), 0.5); gl = done(K.glow("tower_win", (255, 220, 140), 1.4))
    gold = M("tower_gold", (240, 196, 70), 0.35)
    objs = [rbox("TW_Body", (12, 12, h), P(0, 0, h / 2), st, r=0.2)]
    for z in range(8, int(h) - 6, 9):
        for sx in (-1, 1):
            objs.append(rbox("TW_Win", (2.0, 0.3, 3.4), P(sx * 3.0, -6.05, z), gl, r=0.05))
            objs.append(rbox("TW_WinE", (0.3, 2.0, 3.4), P(6.05, sx * 3.0, z), gl, r=0.05))
        objs.append(rbox("TW_Band", (12.6, 12.6, 0.6), P(0, 0, z + 4.4), dk, r=0.05))
    objs.append(rbox("TW_Cabin", (16, 16, 8), P(0, 0, h + 4), dk, r=0.3))
    objs.append(rbox("TW_CabinWin", (16.2, 12, 3), P(0, 0, h + 4.5), gl, r=0.1))
    objs.append(rbox("TW_Roof", (18, 18, 1.2), P(0, 0, h + 8.6), gold, r=0.2))
    dx, dy = arm_dir; ang = math.atan2(dy, dx)
    c = P(dx * arm / 2, dy * arm / 2, h + 9.6)
    objs.append(rbox("TW_Arm", (arm + 8, 2.4, 2.4), c, M("crane_yellow", (250, 196, 40), 0.4), r=0.15, rot=(0, 0, ang)))
    objs.append(rbox("TW_ArmTip", (3, 3, 3), P(dx * arm, dy * arm, h + 9.6), dk, r=0.2))
    objs.append(rbox("TW_Mast", (2, 2, 8), P(0, 0, h + 13), dk, r=0.1))
    return dict(objs=objs, tip=P(dx * arm, dy * arm, h + 8.0), top=P(0, 0, h + 9))


def hook(name, s=1.0):
    """The crane hook: a yellow block, a steel shank, a flat J at the bottom (a bar you can stand on + the tip).
    Root = the top of the block (where the cable ends). A rider stands at RIDE (local), a sofa sits there too."""
    root = empty(name, V((0, 0, 0))); steel = M("hook_steel", (150, 156, 168), 0.25); yel = M("hook_yellow", (250, 190, 30), 0.4)
    objs = [rbox(name + "_Block", (2.6 * s, 1.6 * s, 3.0 * s), V((0, 0, -1.5 * s)), yel, r=0.3 * s),
            rbox(name + "_Shank", (0.7 * s, 0.7 * s, 4.8 * s), V((0, 0, -5.4 * s)), steel, r=0.2 * s),
            rbox(name + "_Bar", (3.8 * s, 1.0 * s, 0.7 * s), V((1.55 * s, 0, -7.85 * s)), steel, r=0.25 * s),
            rbox(name + "_Tip", (0.7 * s, 0.9 * s, 2.0 * s), V((3.1 * s, 0, -6.9 * s)), steel, r=0.25 * s)]
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


RIDE = lambda s=1.6: V((1.7 * s, 0, -7.5 * s))


def cable(name, top, r=0.18):
    """A cable hanging from `top` straight down, length 1 (scale z = the length)."""
    o = _cyl(name, V((0, 0, -0.5)), r, 1.0, M("cable_dark", (40, 40, 46), 0.4), v=10)
    piv = empty(name + "_Piv", V(top)); keep_parent(o, piv); piv.rotation_mode = "XYZ"
    return piv


def hook_path(hk, cb, f_z, tip):
    """Key the hook height over frames: f_z = [(frame, z), ...]; the cable stretches from the arm tip to the hook."""
    tip = V(tip)
    for (fa, za), (fb, zb) in zip(f_z, f_z[1:]):
        n = max(1, (fb - fa) // 2)
        for i in range(n + 1):
            u = i / n; e = u * u * (3 - 2 * u); z = za + (zb - za) * e; f = round(fa + (fb - fa) * u)
            A.loc(hk, f, V((tip.x, tip.y, z)), "LINEAR"); A.scale(cb, f, (1, 1, max(0.01, tip.z - z)), "LINEAR")
    if len(f_z) == 1:
        f, z = f_z[0]; A.loc(hk, f, V((tip.x, tip.y, z)), "CONSTANT"); A.scale(cb, f, (1, 1, max(0.01, tip.z - z)), "CONSTANT")


# ------------------------------------------------------------------ props
def balloons(name, n=7, s=1.0, seed=2, string=4.0):
    """A bunch of balloons on strings; root = the knot (in the hand), balloons above it."""
    rr = random.Random(seed); root = empty(name, V((0, 0, 0))); objs = []
    cols = [(240, 60, 70), (60, 160, 240), (250, 200, 50), (120, 210, 90), (240, 120, 200), (250, 140, 40), (150, 100, 230)]
    sm = M("balloon_string", (245, 245, 245), 0.6)
    for k in range(n):
        a = k / n * 6.283 + rr.uniform(-0.3, 0.3); d = (0.0 if k == 0 else rr.uniform(0.9, 1.5)) * s
        top = V((d * math.cos(a), d * math.sin(a), (string + rr.uniform(-0.4, 0.9)) * s))
        m = cast.matte(f"balloon{k % 7}", cols[k % 7], 0.18); b = SL._sphere(name + "_B", top + V((0, 0, 0.95 * s)), 0.85 * s, m, sc=(0.9, 0.9, 1.1), seg=20)
        L = top.length; st = _cyl(name + "_S", top / 2, 0.035 * s, L, sm, v=6)
        st.rotation_mode = "QUATERNION"; st.rotation_quaternion = top.to_track_quat("Z", "Y")
        objs += [b, st]
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def kite(name, s=1.0, col=(230, 60, 60), col2=(250, 210, 60)):
    """A diamond kite (faces -Y) with a cross and a tail of bows; root at its centre."""
    root = empty(name, V((0, 0, 0)))
    v = [(0, 0, 1.6 * s), (1.1 * s, 0, 0.2 * s), (0, 0, -1.6 * s), (-1.1 * s, 0, 0.2 * s)]
    objs = []
    for k, c in enumerate((col, col2, col, col2)):
        a, b = V(v[k]), V(v[(k + 1) % 4])
        o = B.mesh_obj(f"{name}_P{k}", [(0, 0.02, 0.2 * s), tuple(a), tuple(b)], [(0, 1, 2)], cast.matte(f"kite{c}", c, 0.5))
        objs.append(o)
    wd = M("kite_stick", (120, 80, 50), 0.6)
    objs.append(rbox(name + "_V", (0.08 * s, 0.08 * s, 3.2 * s), V((0, 0.05, 0)), wd, r=0))
    objs.append(rbox(name + "_H", (2.2 * s, 0.08 * s, 0.08 * s), V((0, 0.05, 0.2 * s)), wd, r=0))
    for k in range(4):
        objs.append(rbox(name + "_Bow", (0.45 * s, 0.06 * s, 0.22 * s), V((0.15 * s * (-1) ** k, 0.05, -1.9 * s - k * 0.6 * s)), cast.matte("kite_bow", (60, 160, 240), 0.5), r=0.05 * s))
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def shoe(name, s=1.0, col=(240, 110, 170)):
    """A little girl's sneaker; root at its sole centre."""
    root = empty(name, V((0, 0, 0)))
    objs = [rbox(name + "_Sole", (0.62 * s, 1.25 * s, 0.16 * s), V((0, 0, 0.08 * s)), M("shoe_sole", (250, 250, 250), 0.5), r=0.06 * s),
            rbox(name + "_Up", (0.56 * s, 1.05 * s, 0.42 * s), V((0, 0.08 * s, 0.36 * s)), cast.matte(f"shoe{col}", col, 0.45), r=0.18 * s),
            rbox(name + "_Toe", (0.5 * s, 0.4 * s, 0.32 * s), V((0, -0.42 * s, 0.26 * s)), M("shoe_sole", (250, 250, 250), 0.5), r=0.14 * s)]
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def ball(name, r=0.62):
    root = empty(name, V((0, 0, 0)))
    o = SL._sphere(name + "_S", V((0, 0, 0)), r, M("basketball", (236, 110, 40), 0.5), seg=20)
    ln = M("ball_line", (40, 30, 30), 0.6)
    a = _cyl(name + "_L1", V((0, 0, 0)), r * 1.01, 0.06, ln, v=24); b = _cyl(name + "_L2", V((0, 0, 0)), r * 1.01, 0.06, ln, rot=(math.radians(90), 0, 0), v=24)
    _par([o, a, b], root); root.rotation_mode = "XYZ"
    return root


# ------------------------------------------------------------------ town sets
def court(at, w=30.0, d=18.0, net_z=12.0):
    """A basketball court with a fence and a NET ROOF (thin rope grid) on posts; two hoops at the ends (along X).
    Returns marks: hoopL/hoopR (rim points), net_z."""
    import sets_v7 as S7
    A_ = V(at); P = lambda x, y, z=0.0: A_ + V((x, y, z))
    objs = [rbox("CT_Floor", (w + 4, d + 4, 0.2), P(0, 0, 0.1), M("court_blue", (60, 130, 220), 0.55), r=0),
            rbox("CT_Key", (w, d, 0.02), P(0, 0, 0.21), M("court_orange", (250, 140, 50), 0.55), r=0)]
    objs[1].scale = (1.0, 1.0, 1.0)
    ln = M("court_line", (250, 250, 250), 0.5)
    for x in (-w / 2, 0, w / 2): objs.append(rbox("CT_Line", (0.25, d, 0.03), P(x, 0, 0.23), ln, r=0))
    for y in (-d / 2, d / 2): objs.append(rbox("CT_Line", (w, 0.25, 0.03), P(0, y, 0.23), ln, r=0))
    pole = M("net_pole", (50, 56, 70), 0.4); rope = M("net_rope", (250, 250, 250), 0.5)
    for x in (-w / 2 - 2, 0, w / 2 + 2):
        for y in (-d / 2 - 2, d / 2 + 2): objs.append(rbox("CT_Post", (0.45, 0.45, net_z), P(x, y, net_z / 2), pole, r=0.06))
    k = 0
    for x in range(int(-w / 2 - 2), int(w / 2 + 3), 2): objs.append(rbox("CT_NetX", (0.08, d + 4, 0.08), P(x, 0, net_z), rope, r=0)); k += 1
    for y in range(int(-d / 2 - 2), int(d / 2 + 3), 2): objs.append(rbox("CT_NetY", (w + 4, 0.08, 0.08), P(0, y, net_z + 0.01), rope, r=0))
    for x in (-w / 2 - 2, w / 2 + 2): objs.append(rbox("CT_Bar", (0.3, d + 4, 0.3), P(x, 0, net_z), pole, r=0.05))
    for y in (-d / 2 - 2, d / 2 + 2): objs.append(rbox("CT_Bar", (w + 4, 0.3, 0.3), P(0, y, net_z), pole, r=0.05))
    hl = S7.hoop("CT_HoopL", P(-w / 2 + 1.0, 0, 0.2), rz=math.radians(90)); hr = S7.hoop("CT_HoopR", P(w / 2 - 1.0, 0, 0.2), rz=math.radians(-90))
    no_shadow([o for o in objs if o.name.startswith("CT_Net")])
    return dict(objs=objs, rimL=P(-w / 2 + 2.5, 0, 9.5), rimR=P(w / 2 - 2.5, 0, 9.5), net_z=net_z, poleR=P(w / 2 + 0.2, 0, 5.0))


def catapult(name, at, rz=0.0):
    """A giant garbage catapult: a red base, a long yellow arm on an axle, a big bucket at its end, a lever.
    Root 'arm' pivots at the axle (rotation_euler.x: 0 = loaded/down, -100 = fired)."""
    L = V(at); root = empty(name, L); root.rotation_mode = "XYZ"
    red = M("cat_red", (220, 60, 60), 0.45); yel = M("cat_yellow", (250, 200, 40), 0.4); dk = M("cat_dark", (50, 54, 66), 0.45)
    objs = [rbox(name + "_Base", (8, 12, 2.0), L + V((0, 0, 1.0)), red, r=0.2),
            rbox(name + "_SideL", (0.8, 3.0, 6.0), L + V((-3.0, 2.0, 4.6)), red, r=0.15), rbox(name + "_SideR", (0.8, 3.0, 6.0), L + V((3.0, 2.0, 4.6)), red, r=0.15),
            _cyl(name + "_Axle", L + V((0, 2.0, 6.8)), 0.6, 7.2, dk, rot=(0, math.radians(90), 0), v=16),
            rbox(name + "_Lever", (0.4, 0.4, 3.0), L + V((3.6, -3.6, 3.4)), dk, r=0.08, rot=(math.radians(20), 0, 0)),
            SL._sphere(name + "_Knob", L + V((3.6, -4.1, 4.8)), 0.4, M("cat_knob", (240, 40, 40), 0.3))]
    for sx in (-3.8, 3.8):
        for sy in (-4.5, 4.5): objs.append(_cyl(name + "_Wheel", L + V((sx, sy, 0.9)), 0.9, 0.6, dk, rot=(0, math.radians(90), 0), v=16))
    arm = empty(name + "_Arm", L + V((0, 2.0, 6.8))); arm.rotation_mode = "XYZ"
    a_objs = [rbox(name + "_Beam", (1.2, 12.0, 1.2), L + V((0, -3.0, 6.8)), yel, r=0.15),
              rbox(name + "_Bucket", (4.4, 4.4, 0.5), L + V((0, -9.0, 7.0)), dk, r=0.1)]
    for sx, sy, w_, d_ in ((-2.2, 0, 0.3, 4.4), (2.2, 0, 0.3, 4.4), (0, -2.2, 4.4, 0.3), (0, 2.2, 4.4, 0.3)):
        a_objs.append(rbox(name + "_BW", (w_, d_, 2.0), L + V((sx, -9.0 + sy, 8.0)), dk, r=0.08))
    _par(a_objs, arm); _par(objs + [arm], root)
    root.rotation_euler = (0, 0, math.radians(rz))
    return dict(root=root, arm=arm, bucket_local=V((0, -9.0, 7.3)), lever=L + V((3.6, -4.1, 4.8)))


def trash(name, at, n=14, seed=3, s=1.0):
    """A heap of colourful garbage bags and boxes (root at the heap bottom)."""
    rr = random.Random(seed); root = empty(name, V(at)); objs = []
    cols = [(40, 44, 52), (60, 140, 80), (40, 90, 170), (200, 160, 90), (230, 80, 60), (250, 210, 70)]
    for k in range(n):
        p = V(at) + V((rr.uniform(-1.6, 1.6), rr.uniform(-1.6, 1.6), rr.uniform(0.5, 2.2))) * s
        c = cols[k % len(cols)]
        if k % 3: objs.append(SL._sphere(name + "_Bag", p, rr.uniform(0.6, 0.9) * s, M(f"bag{c}", c, 0.35), sc=(1, 1, 0.8), seg=12))
        else: objs.append(rbox(name + "_Box", (1.1 * s, 0.9 * s, 0.8 * s), p, M(f"box{c}", c, 0.6), r=0.08, rot=(0, 0, rr.uniform(0, 3))))
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def wall_panel(name, w=12.0, h=9.0, col=(240, 200, 150)):
    """An old house wall with a window: root at its bottom centre, faces -Y."""
    root = empty(name, V((0, 0, 0))); m = M(f"oldwall{col}", col, 0.7); tr = M("oldtrim", (250, 250, 248), 0.5)
    objs = [rbox(name + "_L", (w * 0.3, 0.6, h), V((-w * 0.35, 0, h / 2)), m, r=0.05), rbox(name + "_R", (w * 0.3, 0.6, h), V((w * 0.35, 0, h / 2)), m, r=0.05),
            rbox(name + "_B", (w * 0.4, 0.6, h * 0.35), V((0, 0, h * 0.175)), m, r=0.05), rbox(name + "_T", (w * 0.4, 0.6, h * 0.25), V((0, 0, h * 0.875)), m, r=0.05),
            rbox(name + "_WinF", (w * 0.42, 0.7, 0.3), V((0, 0, h * 0.36)), tr, r=0.04), rbox(name + "_WinT", (w * 0.42, 0.7, 0.3), V((0, 0, h * 0.74)), tr, r=0.04),
            rbox(name + "_Roof", (w + 1, 1.2, 0.5), V((0, 0, h + 0.25)), M("oldroof", (170, 70, 60), 0.6), r=0.05)]
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def launcher(name, at):
    """The builders' wall launcher: a steel platform on a giant spring."""
    L = V(at); st = M("launch_steel", (120, 130, 150), 0.3); yl = M("launch_yellow", (250, 200, 40), 0.4)
    objs = [rbox(name + "_Base", (14, 6, 1.0), L + V((0, 0, 0.5)), st, r=0.1)]
    for k in range(5): objs.append(_cyl(name + "_Coil", L + V((0, 0, 1.4 + k * 0.7)), 2.0, 0.3, yl, v=20))
    top = rbox(name + "_Top", (14, 6, 0.6), L + V((0, 0, 4.9)), st, r=0.1); objs.append(top)
    for k in range(6): objs.append(rbox(name + "_Stripe", (1.2, 6.05, 0.62), L + V((-6 + k * 2.4, 0, 4.9)), yl, r=0))
    return dict(top_z=L.z + 5.2, objs=objs)


def sign_board(name, at, img, w, h, yaw_deg=0.0, post=True, emit=0.3):
    """A sign/board standing on legs, picture facing -Y before yaw."""
    root = empty(name, V(at)); root.rotation_mode = "XYZ"
    o, _ = K.img_plane(name + "_Img", img, w, h, V(at) + V((0, -0.17, h / 2 + (2.0 if post else 0))), emit=emit)
    bk = rbox(name + "_Back", (w + 0.5, 0.3, h + 0.5), V(at) + V((0, 0, h / 2 + (2.0 if post else 0))), M("board_frame", (110, 74, 48), 0.6), r=0.06)
    objs = [o, bk]
    if post:
        for sx in (-w / 2 + 0.6, w / 2 - 0.6): objs.append(rbox(name + "_Leg", (0.4, 0.4, 2.2), V(at) + V((sx, 0.1, 1.1)), M("board_frame", (110, 74, 48), 0.6), r=0.05))
    _par(objs, root); root.rotation_euler = (0, 0, math.radians(yaw_deg))
    return root


# ------------------------------------------------------------------ furniture
def sofa(name, s=1.0, col=(200, 80, 90)):
    root = empty(name, V((0, 0, 0))); m = M(f"sofa{col}", col, 0.7); lg = M("sofa_leg", (80, 56, 40), 0.6)
    objs = [rbox(name + "_Seat", (6.0 * s, 2.6 * s, 1.2 * s), V((0, 0, 1.2 * s)), m, r=0.3 * s), rbox(name + "_Back", (6.0 * s, 0.9 * s, 2.6 * s), V((0, 1.0 * s, 2.4 * s)), m, r=0.35 * s),
            rbox(name + "_ArmL", (0.9 * s, 2.6 * s, 1.9 * s), V((-3.0 * s, 0, 1.6 * s)), m, r=0.3 * s), rbox(name + "_ArmR", (0.9 * s, 2.6 * s, 1.9 * s), V((3.0 * s, 0, 1.6 * s)), m, r=0.3 * s)]
    for sx in (-2.6, 2.6):
        for sy in (-1.0, 1.0): objs.append(rbox(name + "_Leg", (0.3 * s, 0.3 * s, 0.6 * s), V((sx * s, sy * s, 0.3 * s)), lg, r=0.05))
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def table(name, s=1.0, col=(176, 120, 76)):
    root = empty(name, V((0, 0, 0))); m = M(f"table{col}", col, 0.5)
    objs = [rbox(name + "_Top", (4.0 * s, 2.6 * s, 0.3 * s), V((0, 0, 2.6 * s)), m, r=0.08)]
    for sx in (-1.7, 1.7):
        for sy in (-1.05, 1.05): objs.append(rbox(name + "_Leg", (0.3 * s, 0.3 * s, 2.5 * s), V((sx * s, sy * s, 1.25 * s)), m, r=0.05))
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def chair(name, s=1.0, col=(90, 150, 210)):
    root = empty(name, V((0, 0, 0))); m = M(f"chair{col}", col, 0.5)
    objs = [rbox(name + "_Seat", (1.8 * s, 1.8 * s, 0.25 * s), V((0, 0, 1.6 * s)), m, r=0.06), rbox(name + "_Back", (1.8 * s, 0.25 * s, 1.9 * s), V((0, 0.8 * s, 2.6 * s)), m, r=0.06)]
    for sx in (-0.75, 0.75):
        for sy in (-0.75, 0.75): objs.append(rbox(name + "_Leg", (0.22 * s, 0.22 * s, 1.5 * s), V((sx * s, sy * s, 0.75 * s)), m, r=0.04))
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def rocking_chair(name, s=1.0, col=(150, 96, 56), leg_img=None):
    """Grandma's rocking chair (wood, red cushion), faces -Y; leg_img = the 'NOAH' scratch on the front-right leg."""
    root = empty(name, V((0, 0, 0))); m = M(f"rock{col}", col, 0.55); cu = M("rock_cushion", (220, 70, 80), 0.7)
    objs = [rbox(name + "_Seat", (2.6 * s, 2.4 * s, 0.25 * s), V((0, 0, 2.0 * s)), m, r=0.06), rbox(name + "_Cush", (2.3 * s, 2.1 * s, 0.3 * s), V((0, 0, 2.25 * s)), cu, r=0.12),
            rbox(name + "_Back", (2.6 * s, 0.25 * s, 3.4 * s), V((0, 1.1 * s, 3.8 * s)), m, r=0.08)]
    for k in range(4): objs.append(rbox(name + "_Spindle", (0.18 * s, 0.3 * s, 2.6 * s), V(((-0.9 + k * 0.6) * s, 1.0 * s, 3.6 * s)), m, r=0.04))
    for sx in (-1.15, 1.15):
        objs.append(rbox(name + "_ArmR", (0.25 * s, 2.4 * s, 0.25 * s), V((sx * s, 0, 3.0 * s)), m, r=0.05))
        for sy in (-1.0, 1.0): objs.append(rbox(name + "_Leg", (0.3 * s, 0.3 * s, 1.9 * s), V((sx * s, sy * s, 1.05 * s)), m, r=0.05))
        rk = rbox(name + "_Rocker", (0.28 * s, 3.4 * s, 0.24 * s), V((sx * s, 0, 0.14 * s)), m, r=0.1 * s); objs.append(rk)
    if leg_img:
        o, _ = K.img_plane(name + "_Scratch", leg_img, 0.34 * s, 1.0 * s, V((1.15 * s, -1.17 * s, 1.1 * s)), emit=0.2); objs.append(o)
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def shop(at, img_sign):
    """The mayor's furniture shop: walls, a big open display window on its +X facade, a door, a sign, a roof hatch for the hook.
    Floor at at.z. Returns marks: inside centre, window front, door, hatch."""
    A_ = V(at); P = lambda x, y, z=0.0: A_ + V((x, y, z))
    wall = M("shop_wall", (250, 214, 120), 0.7); trim = M("shop_trim", (250, 250, 246), 0.5); rf = M("shop_roof", (70, 60, 110), 0.6)
    W, D, Hh = 16.0, 24.0, 12.0                      # x depth, y width, height; facade at x = +W/2
    objs = [rbox("SH_Floor", (W, D, 0.3), P(0, 0, 0.15), M("plank_shopfloor", (190, 140, 96), 0.5), r=0),
            rbox("SH_Back", (0.6, D, Hh), P(-W / 2, 0, Hh / 2), wall, r=0.05),
            rbox("SH_SideN", (W, 0.6, Hh), P(0, D / 2, Hh / 2), wall, r=0.05), rbox("SH_SideS", (W, 0.6, Hh), P(0, -D / 2, Hh / 2), wall, r=0.05),
            rbox("SH_FrontLow", (0.6, D, 1.6), P(W / 2, 0, 0.8), wall, r=0.05), rbox("SH_FrontTop", (0.6, D, 3.0), P(W / 2, 0, Hh - 1.5), wall, r=0.05),
            rbox("SH_PillarN", (0.62, 1.2, Hh), P(W / 2, D / 2 - 0.6, Hh / 2), wall, r=0.05), rbox("SH_PillarS", (0.62, 4.6, Hh), P(W / 2, -D / 2 + 2.3, Hh / 2), wall, r=0.05),
            rbox("SH_DoorFrame", (0.7, 0.4, 7.6), P(W / 2 + 0.02, -D / 2 + 4.8, 3.8), trim, r=0.04),
            rbox("SH_Mullion", (0.5, 0.3, Hh - 4.6), P(W / 2 + 0.05, 2.0, 1.6 + (Hh - 4.6) / 2), trim, r=0.04),
            rbox("SH_Sill", (0.9, D - 6, 0.3), P(W / 2 + 0.1, 0.8, 1.65), trim, r=0.04),
            rbox("SH_RoofA", (W + 1, (D - 9) / 2 + 0.5, 0.6), P(0, D / 2 - (D - 9) / 4, Hh + 0.3), rf, r=0.05),
            rbox("SH_RoofB", (W + 1, (D - 9) / 2 + 0.5, 0.6), P(0, -D / 2 + (D - 9) / 4, Hh + 0.3), rf, r=0.05),
            rbox("SH_RoofC", (W / 2 - 3, 9.5, 0.6), P(-W / 4 - 1.5, 0, Hh + 0.3), rf, r=0.05),
            rbox("SH_Awning", (3.0, D - 5, 0.3), P(W / 2 + 1.5, 0.8, Hh - 3.3), M("shop_awning", (220, 60, 70), 0.6), r=0.05, rot=(0, math.radians(-14), 0))]
    sg, _ = K.img_plane("SH_Sign", img_sign, 14, 2.4, P(W / 2 + 0.35, 0.8, Hh - 1.5), rot=(math.radians(90), 0, math.radians(90)), emit=0.4)
    objs.append(sg)
    K.point_light("SH_Lamp", P(0, 0, Hh - 1.5), (255, 236, 210), 2200, 4.0)
    return dict(objs=objs, inside=P(-1, 0), front=P(W / 2, 0), door=P(W / 2 + 1.5, -D / 2 + 4.8), hatch=P(W / 4 - 0.5, 0, Hh), z=A_.z)


def scissors(name, s=1.0):
    """Giant scissors (open), root at the pivot, blades along +Y."""
    root = empty(name, V((0, 0, 0))); st = M("scis_steel", (210, 214, 224), 0.2); rd = M("scis_red", (230, 50, 50), 0.4)
    for k, a in enumerate((-14, 14)):
        b = empty(f"{name}_H{k}", V((0, 0, 0))); b.rotation_mode = "XYZ"
        rbox(f"{name}_Bl{k}", (0.3 * s, 3.4 * s, 0.12 * s), V((0, 1.7 * s, 0.06 * (k * 2 - 1) * s)), st, r=0.05 * s, parent=b)
        t = K.lathe(f"{name}_Ring{k}", [(0.45 * s, -0.12 * s), (0.75 * s, -0.12 * s), (0.75 * s, 0.12 * s), (0.45 * s, 0.12 * s), (0.45 * s, -0.12 * s)], rd, segs=20)
        sx = (k * 2 - 1) * 0.62 * s                                   # the two finger rings side by side, not inside each other
        rbox(f"{name}_Sh{k}", (0.26 * s, 1.0 * s, 0.12 * s), V((sx * 0.5, -0.55 * s, 0.06 * (k * 2 - 1) * s)), st, r=0.04 * s, parent=b,
             rot=(0, 0, math.atan2(sx, 1.0 * s)))
        t.location = V((sx, -1.25 * s, 0.06 * (k * 2 - 1) * s)); keep_parent(t, b)
        b.rotation_euler = (0, 0, math.radians(a)); keep_parent(b, root)
    root.rotation_mode = "XYZ"
    return root


def key(name, s=1.0):
    root = empty(name, V((0, 0, 0))); g = M("key_gold", (250, 200, 50), 0.25)
    t = K.lathe(name + "_Bow", [(0.35 * s, -0.1 * s), (0.7 * s, -0.1 * s), (0.7 * s, 0.1 * s), (0.35 * s, 0.1 * s), (0.35 * s, -0.1 * s)], g, segs=24)
    t.rotation_euler = (math.radians(90), 0, 0); t.location = V((0, 0, 0.8 * s))
    objs = [t, rbox(name + "_Shaft", (0.22 * s, 0.2 * s, 1.8 * s), V((0, 0, -0.8 * s)), g, r=0.04),
            rbox(name + "_Bit", (0.5 * s, 0.2 * s, 0.25 * s), V((0.3 * s, 0, -1.4 * s)), g, r=0.03), rbox(name + "_Bit2", (0.4 * s, 0.2 * s, 0.25 * s), V((0.25 * s, 0, -1.0 * s)), g, r=0.03)]
    _par(objs, root); root.rotation_mode = "XYZ"
    return root


def string_line(name, a, b, r=0.05, col=(250, 250, 250)):
    """A straight string from a to b (static)."""
    a, b = V(a), V(b); d = b - a
    o = _cyl(name, (a + b) / 2, r, d.length, M(f"string{col}", col, 0.5), v=6)
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y")
    return o


def string_follow(name, fa, fb, f0, f1, r=0.05, col=(250, 250, 250), step=1):
    """A string between two moving points: fa(f), fb(f) -> world points; keyed every `step` frames in [f0, f1]."""
    o = _cyl(name, V((0, 0, 0)), r, 1.0, M(f"string{col}", col, 0.5), v=6); o.rotation_mode = "QUATERNION"
    for f in range(f0, f1 + 1, step):
        a, b = V(fa(f)), V(fb(f)); d = b - a
        o.location = (a + b) / 2; o.rotation_quaternion = d.to_track_quat("Z", "Y"); o.scale = (1, 1, max(0.01, d.length))
        o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_quaternion", frame=f); o.keyframe_insert("scale", frame=f)
    return o


# ------------------------------------------------------------------ the sky town (on top of the clouds, floor z=0)
def cloud_floor(half=170.0, clear=95.0, seed=5):
    """The top of the clouds as a floor (z=0) + puffy hills around the edge (beyond `clear`)."""
    rr = random.Random(seed); cm = cloud_mat(); objs = [rbox("CF_Slab", (2 * half + 400, 2 * half + 400, 4), V((0, 0, -2)), cm, r=0)]
    for k in range(160):
        a = rr.uniform(0, 6.283); d = rr.uniform(clear, half + 150)
        objs.append(SL._sphere("CF_Hill", V((d * math.cos(a), d * math.sin(a), rr.uniform(-4, 1))), rr.uniform(12, 26), cm, sc=(1, 1, 0.45), seg=16))
    no_shadow(objs)
    return objs


def fridge_house(name, at, rz=0.0, col=(250, 250, 250), h=16.0, w=8.0, d=7.0, seed=1):
    """A house made of an old fridge: tall rounded box, two doors with handles, a little glowing window, magnets."""
    rr = random.Random(seed); L = V(at); root = empty(name, L); root.rotation_mode = "XYZ"
    m = M(f"fridge{col}", col, 0.3); hd = M("fridge_handle", (180, 186, 196), 0.2); gl = done(K.glow("fridge_win", (255, 220, 140), 1.6))
    objs = [rbox(name + "_Body", (w, d, h), L + V((0, 0, h / 2)), m, r=0.6),
            rbox(name + "_Seam", (w - 0.4, 0.1, 0.18), L + V((0, -d / 2 - 0.02, h * 0.62)), M("fridge_seam", (190, 196, 206), 0.4), r=0),
            rbox(name + "_H1", (0.35, 0.4, 3.0), L + V((w / 2 - 1.0, -d / 2 - 0.2, h * 0.78)), hd, r=0.12),
            rbox(name + "_H2", (0.35, 0.4, 4.0), L + V((w / 2 - 1.0, -d / 2 - 0.2, h * 0.42)), hd, r=0.12),
            rbox(name + "_Win", (2.2, 0.12, 2.2), L + V((-1.2, -d / 2 - 0.03, h * 0.8)), gl, r=0.1),
            rbox(name + "_Door", (2.6, 0.14, 5.0), L + V((-1.0, -d / 2 - 0.04, 2.5)), M("fridge_door", (120, 86, 60), 0.5), r=0.08)]
    mc = [(240, 70, 70), (60, 160, 240), (250, 200, 40), (120, 210, 90)]
    for k in range(4):
        objs.append(rbox(name + "_Mag", (0.6, 0.12, 0.6), L + V((rr.uniform(-2.5, 2.5), -d / 2 - 0.08, h * rr.uniform(0.3, 0.55))), M(f"mag{k}", mc[k], 0.3), r=0.1))
    _par(objs, root); root.rotation_euler = (0, 0, math.radians(rz))
    return root


def door_street(name, a, b, w=8.0, seed=2, holes=()):
    """A street paved with old doors laid flat from point a to point b (z=0). holes = [(point, r)]: a door over a hole stands OPEN
    (swung up on its outer hinge), so the hole below is a real doorway."""
    rr = random.Random(seed); a, b = V(a), V(b); d = b - a; n = int(d.length / 3.3); ang = math.atan2(d.y, d.x)
    cols = [(120, 80, 50), (200, 70, 60), (70, 130, 190), (230, 230, 220), (90, 160, 110), (240, 190, 70)]
    objs = []
    for i in range(n):
        p = a + d * ((i + 0.5) / n)
        for sgn in (-1, 1):
            q = p + V((-math.sin(ang), math.cos(ang), 0)) * sgn * w / 4
            c = cols[rr.randrange(len(cols))]
            if any((q - V(h)).xy.length < r_ + 0.6 for h, r_ in holes):
                nr = V((-math.sin(ang), math.cos(ang), 0)) * sgn; hw = (w / 2 - 0.3) / 2
                o = rbox(name + "_DoorOpen", (3.0, w / 2 - 0.3, 0.18), q + nr * (hw + 0.2) + V((0, 0, hw + 0.05)), M(f"flatdoor{c}", c, 0.55), r=0.05,
                         rot=(math.radians(-96 * sgn), 0, ang))
                k = SL._sphere(name + "_Knob", q + nr * (hw + 0.38) + V((0, 0, hw)) + V((math.cos(ang), math.sin(ang), 0)) * 1.0, 0.16, M("knob_brass", (230, 190, 80), 0.3))
                objs += [o, k]; continue
            o = rbox(name + "_Door", (3.0, w / 2 - 0.3, 0.18), q + V((0, 0, 0.09)), M(f"flatdoor{c}", c, 0.55), r=0.05, rot=(0, 0, ang))
            k = SL._sphere(name + "_Knob", q + V((0, 0, 0.22)) + V((math.cos(ang), math.sin(ang), 0)) * 1.0, 0.16, M("knob_brass", (230, 190, 80), 0.3))
            objs += [o, k]
    return objs


def workbench(name, at, rz=0.0, s=1.0):
    return table(name, s=s, col=(150, 110, 80))


def bed(name, at, rz=0.0, col=(120, 170, 240), w=5.0, d=9.0):
    """A kid's bed: frame, mattress, blanket, pillow; head end at +Y (before rz). Returns the root and the pillow point."""
    L = V(at); root = empty(name, L); root.rotation_mode = "XYZ"; wd = M("bed_wood", (176, 120, 76), 0.5)
    objs = [rbox(name + "_Frame", (w, d, 1.4), L + V((0, 0, 0.7)), wd, r=0.1), rbox(name + "_Head", (w, 0.5, 4.0), L + V((0, d / 2, 2.0)), wd, r=0.12),
            rbox(name + "_Mat", (w - 0.3, d - 0.6, 0.9), L + V((0, -0.1, 1.85)), M("mattress", (250, 250, 250), 0.6), r=0.2),
            rbox(name + "_Blanket", (w + 0.1, d * 0.6, 0.35), L + V((0, -d * 0.2, 2.4)), M(f"blanket{col}", col, 0.7), r=0.15),
            rbox(name + "_Pillow", (w * 0.6, 1.4, 0.6), L + V((0, d / 2 - 1.2, 2.55)), M("pillow", (250, 250, 252), 0.7), r=0.25)]
    _par(objs, root); root.rotation_euler = (0, 0, math.radians(rz))
    return root
