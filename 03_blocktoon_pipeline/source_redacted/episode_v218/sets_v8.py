# sets_v8.py — V008 Photo Town props: the old camera (with / without the glass ring), easels with pictures, the town fountain,
# binoculars, a notepad, a sign on a pole, the vanish / return effect (paper squares + flash).
import math, random, os
import bpy
from mathutils import Vector as V, Matrix
import cast, burbs as B, setkit as K, vfx
from rig import rbox, empty, keep_parent
import sets_local as SL

M = cast.matte
IMG = SL.IMG
_cyl, _sphere = SL._cyl, SL._sphere


def camera(name, s=1.0, ring=False, glass=False, at=(0, 0, 0)):
    """An old box camera. Built at `at` with the lens pointing -Y; the root is the grip point (bottom middle).
    ring = the empty brass slot around the lens; glass = the blue glass attachment sitting in it."""
    L = V(at); root = empty(name, L); root.rotation_mode = "XYZ"
    body = M("cam_body", (46, 44, 52), 0.35); trim = M("cam_trim", (190, 150, 80), 0.3); lensm = M("cam_lens", (20, 20, 26), 0.15)
    rbox(name + "_Body", (1.1 * s, 0.6 * s, 0.75 * s), L + V((0, 0, 0.38 * s)), body, r=0.08 * s, parent=root)
    rbox(name + "_Top", (0.5 * s, 0.4 * s, 0.22 * s), L + V((-0.22 * s, 0, 0.84 * s)), body, r=0.05 * s, parent=root)
    rbox(name + "_Flash", (0.3 * s, 0.12 * s, 0.2 * s), L + V((0.32 * s, -0.26 * s, 0.86 * s)), K.glow("cam_flash", (255, 255, 240), 0.4), r=0.03 * s, parent=root)
    keep_parent(_cyl(name + "_Lens", L + V((0.08 * s, -0.42 * s, 0.38 * s)), 0.26 * s, 0.32 * s, lensm, rot=(math.radians(90), 0, 0), v=24), root)
    keep_parent(_cyl(name + "_Glassy", L + V((0.08 * s, -0.59 * s, 0.38 * s)), 0.2 * s, 0.03 * s, K.glow("cam_lens_glint", (120, 150, 200), 0.3), rot=(math.radians(90), 0, 0), v=24), root)
    R = dict(root=root, s=s)
    if ring:
        keep_parent(_cyl(name + "_Ring", L + V((0.08 * s, -0.5 * s, 0.38 * s)), 0.36 * s, 0.1 * s, trim, rot=(math.radians(90), 0, 0), v=32), root)
    if glass:
        g = K.glass("cam_glass_att", (150, 220, 255), 0.55, emit=0.6); g["look_done"] = True
        o = _cyl(name + "_GlassAtt", L + V((0.08 * s, -0.66 * s, 0.38 * s)), 0.34 * s, 0.12 * s, g, rot=(math.radians(90), 0, 0), v=32); keep_parent(o, root)
        R["glass"] = o
    rbox(name + "_Strap", (0.08 * s, 0.08 * s, 0.6 * s), L + V((-0.56 * s, 0, 0.9 * s)), M("cam_strap", (120, 70, 40), 0.6), r=0.03 * s, parent=root)
    return R


def to_hand(R, J, side="R", fwd=0.0, down=0.0, rz=0.0):
    """Put a prop in J's hand at the rest pose (frame 0) and parent it to the forearm. The prop keeps its own -Y = the hand's forward."""
    sc = bpy.context.scene; sc.frame_set(0); bpy.context.view_layer.update()
    el = J["elbow" + side]; mw = el.matrix_world; s = J["B"]["s"]
    hand = mw @ V((0, 0, -0.98)); rot = mw.to_3x3().normalized() @ Matrix.Rotation(math.radians(rz), 3, "Z")
    fw = rot @ V((0, -1, 0)); dn = rot @ V((0, 0, -1))
    root = R["root"] if isinstance(R, dict) else R; root.rotation_mode = "QUATERNION"
    root.matrix_world = Matrix.Translation(hand + fw * fwd * s + dn * down * s) @ rot.to_4x4()
    bpy.context.view_layer.update(); keep_parent(root, el)


def easel(name, at, yaw_deg, img, w=2.2, h=2.8, z=3.0):
    """A wooden A-frame easel; the picture faces the painter, who stands on the picture's side (-Y of the easel before yaw)."""
    A = V(at); root = empty(name, A); root.rotation_mode = "XYZ"; wood = M("easel_wood", (176, 124, 74), 0.6)
    for sx in (-1, 1):
        rbox(name + "_Leg", (0.14, 0.14, z + h * 0.5 + 0.6), A + V((sx * w * 0.42, 0.25, (z + h * 0.5 + 0.6) / 2)), wood, r=0.03, parent=root, rot=(math.radians(-6), math.radians(sx * 4), 0))
    rbox(name + "_Back", (0.14, 0.14, z + h * 0.5), A + V((0, 1.2, (z + h * 0.5) / 2 - 0.2)), wood, r=0.03, parent=root, rot=(math.radians(18), 0, 0))
    rbox(name + "_Tray", (w * 1.02, 0.36, 0.12), A + V((0, -0.08, z - h / 2 - 0.08)), wood, r=0.03, parent=root)
    rbox(name + "_Board", (w + 0.14, 0.08, h + 0.14), A + V((0, 0.06, z)), M("easel_board", (240, 236, 226), 0.6), r=0.02, parent=root)
    pl, _ = K.img_plane(name + "_Pic", img, w, h, A + V((0, -0.0, z)), rot=(math.radians(90), 0, 0), emit=0.15)
    keep_parent(pl, root); root.rotation_euler = (0, 0, math.radians(yaw_deg))
    return dict(root=root, pic=pl)


def fountain(name, at, r=4.2):
    A = V(at); st = M("fountain_stone", (214, 210, 224), 0.55); wat = K.glass("fountain_water", (120, 200, 250), 0.7, emit=0.15); wat["look_done"] = True
    _cyl(name + "_Rim", A + V((0, 0, 0.7)), r, 1.4, st, v=48)
    _cyl(name + "_Water", A + V((0, 0, 1.36)), r - 0.4, 0.1, wat, v=48)
    _cyl(name + "_Col", A + V((0, 0, 2.6)), 0.5, 3.0, st, v=24)
    _cyl(name + "_Bowl", A + V((0, 0, 4.1)), 1.7, 0.5, st, v=32)
    _cyl(name + "_Top", A + V((0, 0, 4.9)), 0.3, 1.2, st, v=16)
    _sphere(name + "_Spout", A + V((0, 0, 5.6)), 0.4, wat)


def binoculars(name, s=1.0, col=(40, 44, 52)):
    root = empty(name, V((0, 0, 0))); m = M(f"bino{col}", col, 0.35)
    for sx in (-1, 1):
        keep_parent(_cyl(name + "_Tube", V((sx * 0.2 * s, -0.1 * s, 0)), 0.17 * s, 0.6 * s, m, rot=(math.radians(90), 0, 0), v=16), root)
        keep_parent(_cyl(name + "_Eye", V((sx * 0.2 * s, -0.46 * s, 0)), 0.2 * s, 0.14 * s, K.glow("bino_glass", (120, 170, 230), 0.4), rot=(math.radians(90), 0, 0), v=16), root)
    rbox(name + "_Bridge", (0.3 * s, 0.24 * s, 0.12 * s), V((0, -0.1 * s, 0)), m, r=0.04 * s, parent=root)
    root.rotation_mode = "XYZ"
    return dict(root=root)


def notepad(name, img, s=1.0):
    """A notepad standing on its bottom edge, the page facing -Y; root at the bottom middle."""
    root = empty(name, V((0, 0, 0)))
    rbox(name + "_Back", (0.9 * s, 0.05 * s, 1.2 * s), V((0, 0.03 * s, 0.6 * s)), M("pad_back", (110, 80, 60), 0.6), r=0.02 * s, parent=root)
    pl, _ = K.img_plane(name + "_Page", img, 0.84 * s, 1.12 * s, V((0, -0.01 * s, 0.6 * s)), rot=(math.radians(90), 0, 0), emit=0.2)
    keep_parent(pl, root)
    rbox(name + "_Spiral", (0.9 * s, 0.1 * s, 0.08 * s), V((0, 0, 1.22 * s)), M("pad_spiral", (170, 170, 180), 0.3), r=0.03 * s, parent=root)
    root.rotation_mode = "XYZ"
    return dict(root=root)


def pencil(name, s=1.0):
    root = empty(name, V((0, 0, 0)))
    rbox(name + "_Wood", (0.1 * s, 0.1 * s, 0.8 * s), V((0, 0, 0.4 * s)), M("pencil_yellow", (250, 200, 50), 0.5), r=0.02 * s, parent=root)
    rbox(name + "_Tip", (0.06 * s, 0.06 * s, 0.12 * s), V((0, 0, -0.04 * s)), M("pencil_lead", (40, 40, 44), 0.5), r=0.01 * s, parent=root)
    root.rotation_mode = "XYZ"
    return dict(root=root)


def brush(name, s=1.0, tip=(220, 60, 80)):
    root = empty(name, V((0, 0, 0)))
    rbox(name + "_Stick", (0.08 * s, 0.08 * s, 1.0 * s), V((0, 0, 0.4 * s)), M("brush_wood", (150, 100, 60), 0.5), r=0.02 * s, parent=root)
    rbox(name + "_Tip", (0.12 * s, 0.12 * s, 0.22 * s), V((0, 0, -0.16 * s)), M(f"paint{tip}", tip, 0.4), r=0.04 * s, parent=root)
    root.rotation_mode = "XYZ"
    return dict(root=root)


def pole_sign(name, at, img, yaw_deg=0, h=7.0, w=2.4):
    A = V(at); root = empty(name, A); root.rotation_mode = "XYZ"; m = M("pole_grey", (150, 154, 160), 0.4)
    keep_parent(_cyl(name + "_Pole", A + V((0, 0.12, h / 2)), 0.12, h, m, v=12), root)
    pl, _ = K.img_plane(name + "_Img", img, w, w, A + V((0, 0, h + w / 2 - 0.4)), rot=(math.radians(90), 0, 0), emit=0.25)
    keep_parent(pl, root); rbox(name + "_Back", (w + 0.1, 0.06, w + 0.1), A + V((0, 0.06, h + w / 2 - 0.4)), m, r=0.02, parent=root)
    root.rotation_euler = (0, 0, math.radians(yaw_deg))
    return root


def stool(name, at, h=2.4, col=(200, 90, 70)):
    A = V(at); m = M(f"stool{col}", col, 0.5)
    _cyl(name + "_Seat", A + V((0, 0, h - 0.15)), 0.9, 0.3, m, v=24)
    for k in range(3):
        a = k * 2 * math.pi / 3; rbox(name + "_Leg", (0.14, 0.14, h - 0.3), A + V((0.55 * math.cos(a), 0.55 * math.sin(a), (h - 0.3) / 2)), m, r=0.03)
    return A + V((0, 0, h))


NL = [0]


def flash(at, f, energy=60000, radius=3.0, col=(255, 252, 240)):
    """The camera flash: a short blinding white pulse."""
    NL[0] += 1; lt = K.point_light(f"Flash{NL[0]}", V(at), col, 0, radius)
    for fr, e in ((f - 1, 0), (f, energy), (f + 2, energy * 0.35), (f + 5, 0)): lt.data.energy = e; lt.data.keyframe_insert("energy", frame=fr)
    return lt


def paper_burst(at, f, seed=1, n=16, ground=0.06):
    """Paper squares (the photo effect): white + cream bits fly out (vanish) — the same burst marks a return."""
    p = V(at)
    vfx.debris(p, f, n=n, color=(252, 250, 244), size=0.3, speed=7, up=5, ground=ground, life=30, seed=seed)
    vfx.debris(p + V((0, 0, 0.6)), f + 1, n=n // 2, color=(250, 232, 190), size=0.22, speed=5, up=6, ground=ground, life=30, seed=seed + 50)
    vfx.puff(p, f, n=8, size=0.7, color=(255, 255, 250), spread=1.6, rise=1.6, life=12, seed=seed + 9)


def kiosk(name, at, img, rz_deg=0, col=(220, 60, 70), goods=None):
    """A striped street kiosk (V005 kiosk with its own sign + optional goods on the back wall); front (counter) to -Y before rz.
    Returns marks: buyer (in front), seller (behind the counter), counter top."""
    A = V(at); root = empty(name, A); root.rotation_mode = "XYZ"; P = lambda x, y, z=0.0: A + V((x, y, z))
    w = M(f"kiosk{col}", col, 0.5); wt = M("kiosk_white", (246, 244, 238), 0.5); parts = []
    parts.append(rbox(name + "_Base", (7.0, 4.0, 3.0), P(0, 0.2, 1.5), w, r=0.1))
    parts.append(rbox(name + "_Counter", (7.4, 1.0, 0.3), P(0, -2.2, 3.15), wt, r=0.05))
    for x in (-3.3, 3.3): parts.append(rbox(name + "_Post", (0.4, 0.4, 4.6), P(x, -1.6, 5.6), wt, r=0.05))
    parts.append(rbox(name + "_Back", (7.0, 0.4, 4.6), P(0, 2.0, 5.6), w, r=0.05))
    parts.append(rbox(name + "_Roof", (8.0, 5.0, 0.5), P(0, 0, 8.1), wt, r=0.1))
    for k in range(7): parts.append(rbox(name + "_Stripe", (8.04, 0.7, 0.52), P(0, -2.1 + k * 0.7, 8.1), w if k % 2 else wt, r=0.08))
    pl, _ = K.img_plane(name + "_Sign", img, 7.0, 2.1, P(0, -2.62, 9.6), emit=0.5); parts.append(pl)
    parts.append(rbox(name + "_SignBack", (7.2, 0.2, 2.3), P(0, -2.45, 9.6), wt, r=0.04))
    for o in parts: keep_parent(o, root)
    lt = K.point_light(name + "_Lt", P(0, -1.0, 7.4), (255, 236, 200), 500, 1.5); keep_parent(lt, root)
    root.rotation_euler = (0, 0, math.radians(rz_deg)); bpy.context.view_layer.update()
    mw = root.matrix_world
    return dict(root=root, buyer=mw @ V((0, -4.6, 0)), seller=mw @ V((0, 0.4, 0)), counter=mw @ V((0, -2.2, 3.3)))


# ---------------- part 2: album, broom, notice board, school yard, studio facade, the boss's shop
def album(name, img, w=2.4, h=1.6):
    """An open album lying flat, pages up (+Z), the spine along the local X... the spread is w wide (X) and h deep (Y);
    root at the centre of the spread. Its -Y edge faces the reader."""
    root = empty(name, V((0, 0, 0))); cov = M("album_cover", (150, 50, 60), 0.5)
    rbox(name + "_Cover", (w + 0.16, h + 0.16, 0.08), V((0, 0, -0.06)), cov, r=0.02, parent=root)
    pl, _ = K.img_plane(name + "_Pages", img, w, h, V((0, 0, 0.0)), rot=(0, 0, 0), emit=0.25)
    keep_parent(pl, root); root.rotation_mode = "XYZ"
    return dict(root=root)


def broom(name, s=1.0):
    root = empty(name, V((0, 0, 0)))
    rbox(name + "_Stick", (0.12 * s, 0.12 * s, 4.6 * s), V((0, 0, -1.6 * s)), M("broom_stick", (170, 120, 70), 0.5), r=0.04 * s, parent=root)
    rbox(name + "_Head", (1.3 * s, 0.4 * s, 0.7 * s), V((0, 0, -4.1 * s)), M("broom_head", (230, 190, 90), 0.8), r=0.08 * s, parent=root)
    root.rotation_mode = "XYZ"
    return dict(root=root)


def notice_board(name, at, imgs, rz_deg=0):
    A = V(at); root = empty(name, A); root.rotation_mode = "XYZ"; wood = M("board_wood", (150, 100, 60), 0.6)
    for sx in (-1, 1): rbox(name + "_Post", (0.3, 0.3, 7.6), A + V((sx * 3.4, 0.1, 3.8)), wood, r=0.05, parent=root)
    rbox(name + "_Back", (7.0, 0.2, 4.0), A + V((0, 0.1, 5.0)), M("board_cork", (200, 160, 110), 0.8), r=0.05, parent=root)
    rbox(name + "_Roof", (7.6, 0.9, 0.3), A + V((0, -0.1, 7.2)), wood, r=0.05, parent=root)
    for k, img in enumerate(imgs):
        x = -2.3 + k * 2.3; pl, _ = K.img_plane(f"{name}_P{k}", img, 1.9, 2.5, A + V((x, -0.02, 5.0 + (0.15 if k % 2 else -0.1))), emit=0.2)
        pl.rotation_euler = (math.radians(90), math.radians((-4, 3, -2)[k % 3]), 0); keep_parent(pl, root)
    root.rotation_euler = (0, 0, math.radians(rz_deg))
    return root


def school_yard(at=(400, 0, 0)):
    """A school front: a brick facade with the SCHOOL sign, wide steps (3 rows for a class photo), a paved yard. Front faces -Y."""
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z))
    rbox("SY_Yard", (60, 50, 0.12), P(0, -10, 0.0), M("yard_paving", (196, 190, 184), 0.85), r=0)
    rbox("SY_Wall", (44, 2.0, 22), P(0, 12, 11), M("school_brick", (200, 96, 80), 0.75), r=0.1)
    rbox("SY_Roof", (46, 3.2, 1.2), P(0, 12, 22.4), M("school_roof", (70, 80, 100), 0.6), r=0.1)
    K.img_plane("SY_Sign", IMG("sign_school"), 10, 2.6, P(0, 10.9, 17.5), emit=0.3)
    for x in (-15, -7.5, 7.5, 15):
        for z in (6.5, 14.0):
            rbox("SY_Win", (4.2, 0.2, 3.6), P(x, 10.95, z), M("school_win", (150, 200, 240), 0.2), r=0.05)
            rbox("SY_WinSill", (4.8, 0.5, 0.3), P(x, 10.85, z - 2.0), M("school_trim", (246, 244, 236), 0.5), r=0.04)
    rbox("SY_Door", (5.0, 0.2, 7.6), P(0, 10.95, 3.8 + 2.4), M("school_door", (60, 110, 180), 0.5), r=0.05)
    steps = []
    for k in range(3):                                         # bleacher steps: row k stands at y_k on a top at z_k
        z = 0.8 * (k + 1); y = 2.0 + k * 2.6; y0 = y - 1.3
        rbox(f"SY_Step{k}", (22, 11.0 - y0, z), P(0, (y0 + 11.0) / 2, z / 2), M("school_step", (226, 222, 214), 0.7), r=0.04)
        steps.append(P(0, y, z))
    return dict(steps=steps, painter=P(0, -10.5, 0), easel=P(0, -8.8, 0))


def studio_front(at=(-400, 0, 0)):
    """The abandoned photo studio from the street: a grey shopfront, boarded windows, a crooked faded sign. Front faces -Y."""
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z))
    rbox("SF_Walk", (40, 30, 0.2), P(0, -8, 0.0), M("sf_walk", (190, 186, 180), 0.85), r=0)
    rbox("SF_Wall", (24, 2.0, 16), P(0, 8, 8), M("sf_wall", (176, 168, 190), 0.8), r=0.1)
    rbox("SF_Cornice", (25, 2.6, 1.0), P(0, 8, 16.2), M("sf_trim", (130, 120, 140), 0.6), r=0.1)
    pl, _ = K.img_plane("SF_Sign", IMG("sign_studio"), 11, 2.86, P(0.4, 6.85, 12.6), emit=0.2); pl.rotation_euler = (math.radians(90), math.radians(-6), 0)
    rbox("SF_Door", (4.2, 0.3, 7.6), P(0, 6.9, 3.8), M("sf_door", (100, 80, 70), 0.6), r=0.05)
    for x in (-7.5, 7.5):
        rbox("SF_Win", (5.2, 0.2, 5.0), P(x, 6.95, 5.6), M("sf_glass", (70, 80, 100), 0.2), r=0.05)
        for k, rz in enumerate((14, -10, 6)):
            rbox("SF_Board", (6.2, 0.2, 0.7), P(x, 6.75, 4.0 + k * 1.6), M("sf_plank", (180, 140, 90), 0.8), r=0.04, rot=(0, math.radians(rz), 0))
    for k in range(5): rbox("SF_Leaf", (0.6, 0.6, 0.08), P(-6 + k * 2.9, 2.0 - (k % 2) * 3, 0.15), M("sf_leaf", (200, 140, 60), 0.8), r=0.1, rot=(0, 0, k))
    return dict(door=P(0, 4.6, 0))


def shop(at=(0, 0, 0)):
    """The boss's portrait shop: three walls (open to -Y), framed portraits, easels, a counter, an awards wall (east)."""
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z))
    rbox("SH_Floor", (34, 28, 0.2), P(0, 0, -0.1), M("plank_shop", (170, 120, 80), 0.45), r=0)
    rbox("SH_WallN", (34, 0.6, 14), P(0, 14, 7), M("shop_wall_n", (110, 170, 200), 0.7), r=0.05)
    rbox("SH_WallW", (0.6, 28, 14), P(-17, 0, 7), M("shop_wall_w", (190, 150, 210), 0.7), r=0.05)
    rbox("SH_WallE", (0.6, 28, 14), P(17, 0, 7), M("shop_wall_e", (190, 150, 210), 0.7), r=0.05)
    rbox("SH_Ceil", (34, 28, 0.4), P(0, 0, 14.2), M("shop_ceil", (246, 244, 236), 0.7), r=0)
    K.img_plane("SH_Sign", IMG("sign_portraits"), 9, 2.34, P(0, 13.6, 11.2), emit=0.3)
    gold = M("frame_gold", (220, 170, 70), 0.3)
    for k, x in enumerate((-11.5, -5.5, 5.5, 11.5)):
        rbox("SH_Frame", (3.6, 0.3, 4.4), P(x, 13.55, 6.4), gold, r=0.08)
        K.img_plane("SH_Portrait", IMG(f"portrait{k}"), 3.0, 3.75, P(x, 13.38, 6.4), emit=0.2)
    rbox("SH_Counter", (8.0, 3.0, 3.4), P(-9.5, 6.5, 1.7), M("shop_counter", (120, 80, 60), 0.5), r=0.08)
    rbox("SH_CounterTop", (8.4, 3.4, 0.25), P(-9.5, 6.5, 3.5), M("shop_counter_top", (240, 236, 226), 0.5), r=0.05)
    for k, (x, y) in enumerate(((8.0, 6.0), (11.5, 3.0))): easel(f"SH_Easel{k}", P(x, y), -20 - 10 * k, IMG(f"portrait{(k + 2) % 4}"), w=2.4, h=3.0, z=3.6)
    for k in range(3):                                         # the door (south-west corner) — the boss points at it
        pass
    for x, y in ((-6, 6), (6, 6), (0, 9)): K.point_light("SH_Lamp", P(x, y, 13.0), (255, 240, 220), 1400, 2.0)
    return dict(hero=P(2.0, 1.0, 0), boss=P(-4.4, 3.2, 0), counter=P(-9.5, 4.0, 3.6))


# ---------------- part 3: the studio interior, the dresser with a drawer, the wheelchair
def dresser(name, at, rz_deg=0):
    """A chest of drawers against a wall (front faces -Y before rz). The top drawer is its own root: slide it along local -Y.
    Returns root, drawer (root of the top drawer) and slot (a point inside the drawer, local to the drawer)."""
    A = V(at); root = empty(name, A); root.rotation_mode = "XYZ"
    wood = M("dresser_wood", (170, 196, 214), 0.7); dk = M("dresser_dk", (70, 60, 56), 0.9); knob = M("brass", (230, 190, 80), 0.3)
    P = lambda x, y, z: A + V((x, y, z))
    rbox(name + "_Body", (6.0, 2.4, 4.6), P(0, 0, 2.3), wood, r=0.08, parent=root)
    rbox(name + "_Top", (6.4, 2.7, 0.3), P(0, -0.05, 4.75), M("dresser_top", (236, 228, 214), 0.6), r=0.06, parent=root)
    rbox(name + "_Hole", (5.4, 0.2, 1.1), P(0, -1.15, 3.7), dk, r=0.0, parent=root)          # the dark slot behind the top drawer
    for z in (1.0, 2.35):
        rbox(name + "_Front", (5.6, 0.2, 1.15), P(0, -1.25, z), wood, r=0.05, parent=root)
        rbox(name + "_Knob", (0.6, 0.25, 0.25), P(0, -1.45, z), knob, r=0.1, parent=root)
    dr = empty(name + "_Drawer", P(0, 0, 0)); keep_parent(dr, root); dr.rotation_mode = "XYZ"
    rbox(name + "_DrFront", (5.6, 0.22, 1.15), P(0, -1.3, 3.7), wood, r=0.05, parent=dr)
    rbox(name + "_DrKnob", (0.6, 0.25, 0.25), P(0, -1.5, 3.7), knob, r=0.1, parent=dr)
    rbox(name + "_DrBottom", (5.2, 2.0, 0.1), P(0, -0.2, 3.25), M("drawer_in", (226, 200, 160), 0.8), r=0.0, parent=dr)
    for x in (-2.55, 2.55): rbox(name + "_DrSide", (0.1, 2.0, 0.9), P(x, -0.2, 3.65), M("drawer_in", (226, 200, 160), 0.8), r=0.0, parent=dr)
    rbox(name + "_DrBack", (5.2, 0.1, 0.9), P(0, 0.78, 3.65), M("drawer_in", (226, 200, 160), 0.8), r=0.0, parent=dr)
    root.rotation_euler = (0, 0, math.radians(rz_deg))
    return dict(root=root, drawer=dr, slot=P(0, -0.3, 3.3))


def wheelchair(name, at, rz_deg=0):
    """A wheelchair, front (footrest) toward -Y before rz. Seat top at z=2.0 (use it as the sit_at seat point)."""
    A = V(at); root = empty(name, A); root.rotation_mode = "XYZ"; P = lambda x, y, z: A + V((x, y, z))
    fr = M("wc_frame", (190, 196, 206), 0.25); tire = M("wc_tire", (40, 40, 46), 0.8); seat = M("wc_seat", (60, 110, 170), 0.7)
    rbox(name + "_Seat", (2.4, 2.2, 0.3), P(0, 0, 1.85), seat, r=0.1, parent=root)
    rbox(name + "_Back", (2.4, 0.25, 2.6), P(0, 1.15, 3.3), seat, r=0.1, parent=root, rot=(math.radians(-8), 0, 0))
    for sx in (-1, 1):
        keep_parent(_cyl(name + "_Wheel", P(sx * 1.42, 0.35, 1.55), 1.55, 0.18, tire, rot=(0, math.radians(90), 0), v=32), root)
        keep_parent(_cyl(name + "_Rim", P(sx * 1.52, 0.35, 1.55), 1.2, 0.06, fr, rot=(0, math.radians(90), 0), v=32), root)
        keep_parent(_cyl(name + "_Hub", P(sx * 1.56, 0.35, 1.55), 0.25, 0.1, M("wc_hub", (120, 124, 134), 0.3), rot=(0, math.radians(90), 0), v=16), root)
        keep_parent(_cyl(name + "_Caster", P(sx * 1.0, -1.05, 0.35), 0.35, 0.16, tire, rot=(0, math.radians(90), 0), v=16), root)
        rbox(name + "_Fork", (0.1, 0.1, 1.3), P(sx * 1.0, -1.05, 1.1), fr, r=0.03, parent=root)
        rbox(name + "_Arm", (0.18, 2.0, 0.18), P(sx * 1.22, 0.0, 2.9), fr, r=0.06, parent=root)
        rbox(name + "_ArmPost", (0.12, 0.12, 1.0), P(sx * 1.22, -0.85, 2.4), fr, r=0.03, parent=root)
        rbox(name + "_Post", (0.14, 0.14, 3.0), P(sx * 1.2, 1.25, 3.0), fr, r=0.04, parent=root)
        rbox(name + "_Handle", (0.2, 0.7, 0.2), P(sx * 1.2, 1.55, 4.45), M("wc_grip", (40, 40, 46), 0.8), r=0.08, parent=root)
    rbox(name + "_Foot", (2.0, 0.8, 0.12), P(0, -1.75, 0.45), fr, r=0.04, parent=root)
    root.rotation_euler = (0, 0, math.radians(rz_deg))
    return dict(root=root, seat=P(0, -0.1, 2.0))


def tripod_camera(name, at, rz_deg=0, h=4.6):
    """A big old bellows studio camera on a wooden tripod, lens toward -Y before rz."""
    A = V(at); root = empty(name, A); root.rotation_mode = "XYZ"; P = lambda x, y, z: A + V((x, y, z))
    wood = M("tri_wood", (150, 104, 66), 0.6); blk = M("tri_black", (40, 36, 40), 0.6)
    for k in range(3):
        a = math.radians(90 + k * 120); dx, dy = math.cos(a), math.sin(a)
        rbox(name + "_Leg", (0.16, 0.16, h + 0.3), P(dx * 0.9, dy * 0.9, h / 2), wood, r=0.04, parent=root,
             rot=(math.radians(-11) * dy, math.radians(11) * dx, 0))
    rbox(name + "_Head", (1.4, 1.4, 0.3), P(0, 0, h), wood, r=0.05, parent=root)
    rbox(name + "_Box", (1.7, 1.2, 1.7), P(0, 0.4, h + 1.0), wood, r=0.08, parent=root)
    for k in range(4): rbox(name + "_Bellow", (1.5 - k * 0.14, 0.32, 1.5 - k * 0.14), P(0, -0.35 - k * 0.3, h + 1.0), blk, r=0.04, parent=root)
    rbox(name + "_Board", (1.0, 0.18, 1.0), P(0, -1.6, h + 1.0), wood, r=0.04, parent=root)
    keep_parent(_cyl(name + "_Lens", P(0, -1.85, h + 1.0), 0.35, 0.4, M("cam_lens", (20, 20, 26), 0.15), rot=(math.radians(90), 0, 0), v=24), root)
    rbox(name + "_Cloth", (1.9, 0.9, 1.9), P(0, 1.25, h + 1.1), M("tri_cloth", (40, 40, 48), 0.95), r=0.3, parent=root)
    root.rotation_euler = (0, 0, math.radians(rz_deg))
    return dict(root=root)


def studio(at=(0, 0, 0)):
    """The abandoned photo studio inside: bright dusty pastels, sun through an east window, a painted backdrop + stool,
    the old tripod camera, a dresser (north-west), a wall of framed portraits (west), dust sheets. Open to -Y."""
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z))
    rbox("ST_Floor", (34, 30, 0.2), P(0, 9, -0.1), M("st_floor", (206, 176, 136), 0.55), r=0)
    rbox("ST_WallN", (34, 0.6, 14), P(0, 24, 7), M("st_wall_n", (250, 214, 196), 0.85), r=0.05)
    rbox("ST_WallW", (0.6, 30, 14), P(-17, 9, 7), M("st_wall_w", (196, 226, 214), 0.85), r=0.05)
    rbox("ST_WallE", (0.6, 30, 14), P(17, 9, 7), M("st_wall_e", (226, 212, 240), 0.85), r=0.05)
    rbox("ST_Ceil", (34, 30, 0.4), P(0, 9, 14.2), M("st_ceil", (250, 246, 238), 0.8), r=0)
    for x in (-16.6, 16.6): rbox("ST_Base", (0.2, 30, 0.6), P(x, 9, 0.3), M("st_trim", (250, 250, 246), 0.5), r=0)
    rbox("ST_BaseN", (34, 0.2, 0.6), P(0, 23.6, 0.3), M("st_trim", (250, 250, 246), 0.5), r=0)
    # the east window: a bright pane + frame, sunlight streams in
    rbox("ST_WinPane", (0.1, 6.0, 5.0), P(16.65, 12.0, 7.0), K.glow("st_window", (255, 246, 214), 2.2), r=0)
    for dy, dz, sx, sz in ((0, 2.6, 6.6, 0.3), (0, -2.6, 6.6, 0.3), (0, 0, 0.25, 5.0), (3.15, 0, 0.3, 5.4), (-3.15, 0, 0.3, 5.4)):
        rbox("ST_WinFrame", (0.3, sx, sz), P(16.5, 12.0 + dy, 7.0 + dz), M("st_trim", (250, 250, 246), 0.5), r=0.03)
    K.img_plane("ST_WinView", IMG("photo_room1"), 5.6, 4.4, P(16.5, 12.0, 7.0), rot=(math.radians(90), 0, math.radians(-90)), emit=0.9)
    K.point_light("ST_WinLight", P(14.0, 12.0, 7.5), (255, 236, 200), 2600, 3.0)
    for x, y in ((-7, 8), (6, 8), (0, 17)): K.point_light("ST_Lamp", P(x, y, 12.6), (255, 244, 228), 1500, 2.5)
    # the painted backdrop on its stand + a stool for the sitter (north wall, centre)
    rbox("ST_Backdrop", (11.0, 0.15, 10.5), P(2.0, 22.6, 5.6), M("st_backdrop", (164, 186, 214), 0.9), r=0.02)
    keep = _cyl("ST_BackRoll", P(2.0, 22.5, 11.0), 0.35, 12.0, M("st_roll", (120, 100, 80), 0.6), rot=(0, math.radians(90), 0), v=16)
    for x in (-3.9, 7.9): rbox("ST_BackPole", (0.2, 0.2, 11.4), P(x, 22.5, 5.7), M("st_pole", (80, 70, 66), 0.4), r=0.05)
    stool("ST_Stool", P(2.0, 19.6, 0), h=2.4, col=(170, 120, 90))
    tripod_camera("ST_Tripod", P(4.0, 9.0, 0), rz_deg=180)
    # dust sheets over old furniture (soft white lumps)
    for x, y, sx, sy, sz in ((11.5, 19.5, 4.2, 3.0, 3.2), (12.4, 3.0, 3.0, 3.0, 4.4)):
        rbox("ST_Sheet", (sx, sy, sz), P(x, y, sz / 2), M("st_sheet", (244, 242, 236), 0.95), r=0.6)
    D = dresser("ST_Dresser", P(-9.0, 22.5, 0), 0)
    # the wall of portraits (west): framed pictures of the studio's customers
    imgs = [IMG(f"wall{k}") for k in range(8)] + [IMG("missing0"), IMG("missing2")]
    gold = M("frame_gold", (220, 170, 70), 0.3); k = 0
    for row, z in enumerate((9.6, 5.8)):
        for col, y in enumerate((2.0, 6.0, 10.0, 14.0, 18.0)):
            w, h_ = (2.4, 3.0)
            rbox("ST_Frame", (0.2, w + 0.4, h_ + 0.4), P(-16.6, y + (row % 2) * 0.6, z), gold, r=0.05)
            pl, _ = K.img_plane("ST_Pic", imgs[k % len(imgs)], w, h_, P(-16.45, y + (row % 2) * 0.6, z), rot=(math.radians(90), 0, math.radians(90)), emit=0.15)
            k += 1
    # dust specks on the floor
    rr = random.Random(9)
    for i in range(12): rbox("ST_Dust", (0.5, 0.5, 0.02), P(rr.uniform(-12, 12), rr.uniform(0, 20), 0.02), M("st_dust", (226, 210, 186), 0.95), r=0.1, rot=(0, 0, rr.uniform(0, 3)))
    return dict(dresser=D, tripod=P(4.0, 9.0, 0), stool=P(2.0, 19.6, 0))


# ---------------- parts 4-5: the room inside the picture, the darkroom, photos, cards, a mailbag
def photo_card(name, img, w=2.0, h=1.54, border=0.12, emit=0.25):
    """A printed photo: a thin white card with the picture on its -Y face. Root at the card centre (it lies in the XZ plane)."""
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    rbox(name + "_Card", (w + 2 * border, 0.03, h + 2 * border), V((0, 0, 0)), M("photo_card", (250, 250, 246), 0.5), r=0.0, parent=root)
    pl, _ = K.img_plane(name + "_Pic", img, w, h, V((0, -0.02, 0)), emit=emit); keep_parent(pl, root)
    return dict(root=root, pic=pl)


def framed(name, img, w=1.6, h=2.0, back=None):
    """A small wooden picture frame (portrait), the picture on -Y. Root at the centre."""
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    rbox(name + "_Frame", (w + 0.36, 0.14, h + 0.36), V((0, 0.04, 0)), M("oldframe", (120, 80, 50), 0.5), r=0.04, parent=root)
    pl, _ = K.img_plane(name + "_Pic", img, w, h, V((0, -0.04, 0)), emit=0.2); keep_parent(pl, root)
    if back:                                                   # a note glued on the back (+Y side)
        pb, _ = K.img_plane(name + "_Back", back, w, h * 1.0, V((0, 0.12, 0)), rot=(math.radians(90), 0, math.radians(180)), emit=0.2); keep_parent(pb, root)
    return dict(root=root)


def card_fan(name, s=1.0, n=5, back=(200, 50, 60)):
    """A fan of playing cards held in a hand; root at the bottom pivot, the faces toward -Y."""
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    for i in range(n):
        a = math.radians(-30 + 60 * i / max(1, n - 1))
        o = rbox(name + "_C", (0.42 * s, 0.015, 0.6 * s), V((math.sin(a) * 0.3 * s, -0.01 * i, math.cos(a) * 0.3 * s)), M("card_face", (252, 252, 248), 0.4), r=0.02, parent=root, rot=(0, a, 0))
        rbox(name + "_Pip", (0.12 * s, 0.01, 0.12 * s), V((math.sin(a) * 0.36 * s, -0.01 * i - 0.012, math.cos(a) * 0.4 * s)), M("card_pip", (220, 40, 50) if i % 2 else (30, 30, 36), 0.4), r=0.02, parent=root, rot=(0, a, 0))
    return dict(root=root)


def mailbag(name, s=1.0):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    rbox(name + "_Bag", (1.2 * s, 0.5 * s, 1.0 * s), V((0, 0, 0)), M("mailbag", (150, 100, 50), 0.7), r=0.12 * s, parent=root)
    rbox(name + "_Flap", (1.24 * s, 0.54 * s, 0.4 * s), V((0, 0, 0.32 * s)), M("mailbag_dk", (120, 76, 36), 0.7), r=0.1 * s, parent=root)
    for k in range(3): rbox(name + "_Letter", (0.7 * s, 0.05, 0.45 * s), V((-0.2 + 0.2 * k, 0.1 * (k - 1), 0.6 * s)), M("letter", (252, 248, 236), 0.6), r=0.0, parent=root, rot=(0, math.radians(10 * (k - 1)), 0))
    return dict(root=root)


def picture_room(at=(300, 0, 0)):
    """The room inside the picture: striped wallpaper, a round table with two chairs and cards, a lamp, a clock, a curtained window. Open to -Y."""
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z))
    rbox("PR_Floor", (30, 24, 0.2), P(0, 6, -0.1), M("pr_floor", (150, 100, 70), 0.5), r=0)
    rbox("PR_Rug", (12, 9, 0.05), P(0, 8, 0.02), M("pr_rug", (170, 60, 70), 0.9), r=0.1)
    wall = M("pr_wall", (236, 214, 170), 0.85); stripe = M("pr_stripe", (210, 180, 130), 0.85)
    rbox("PR_WallN", (30, 0.6, 13), P(0, 18, 6.5), wall, r=0); rbox("PR_WallW", (0.6, 24, 13), P(-15, 6, 6.5), wall, r=0); rbox("PR_WallE", (0.6, 24, 13), P(15, 6, 6.5), wall, r=0)
    rbox("PR_Ceil", (30, 24, 0.4), P(0, 6, 13.2), M("pr_ceil", (250, 240, 220), 0.8), r=0)
    for k in range(15): rbox("PR_Stripe", (0.6, 0.05, 13), P(-14 + 2 * k, 17.68, 6.5), stripe, r=0)
    for y in range(-4, 17, 2):
        for x in (-14.68, 14.68): rbox("PR_Stripe", (0.05, 0.6, 13), P(x, y, 6.5), stripe, r=0)
    rbox("PR_Dado", (30, 0.3, 0.4), P(0, 17.6, 3.6), M("pr_trim", (120, 80, 50), 0.5), r=0)
    # the round table, two chairs, cards on it
    wood = M("pr_wood", (130, 86, 54), 0.5)
    keep = _cyl("PR_TableTop", P(0, 8, 3.2), 2.6, 0.25, M("pr_cloth", (60, 130, 90), 0.8), v=40)
    _cyl("PR_TableLeg", P(0, 8, 1.6), 0.3, 3.1, wood, v=16); _cyl("PR_TableFoot", P(0, 8, 0.1), 1.2, 0.2, wood, v=24)
    seats = []
    for sx in (-1, 1):
        cx = sx * 4.2
        rbox("PR_ChairSeat", (2.0, 2.0, 0.3), P(cx, 8, 2.0), wood, r=0.1)
        rbox("PR_ChairBack", (0.3, 2.0, 2.8), P(cx + sx * 1.0, 8, 3.4), wood, r=0.1)
        for dx in (-0.8, 0.8):
            for dy in (-0.8, 0.8): rbox("PR_ChairLeg", (0.2, 0.2, 1.9), P(cx + dx, 8 + dy, 0.95), wood, r=0.04)
        seats.append(P(cx, 8, 2.15))
    for k in range(4): rbox("PR_Card", (0.42, 0.6, 0.02), P(-0.6 + 0.5 * k, 7.6 + 0.2 * (k % 2), 3.34), M("card_face", (252, 252, 248), 0.4), r=0.02, rot=(0, 0, math.radians(20 * k - 30)))
    rbox("PR_Deck", (0.45, 0.62, 0.25), P(1.2, 8.8, 3.45), M("card_back", (200, 50, 60), 0.5), r=0.03)
    # lamp, clock, window with curtains, a painting
    _cyl("PR_LampPole", P(-10, 15, 3.2), 0.15, 6.4, M("pr_brass", (210, 170, 80), 0.3), v=12)
    rbox("PR_LampShade", (1.8, 1.8, 1.4), P(-10, 15, 6.8), K.glow("pr_shade", (255, 220, 160), 0.8), r=0.4)
    K.point_light("PR_LampL", P(-10, 15, 6.0), (255, 214, 160), 900, 1.0)
    rbox("PR_Clock", (2.0, 1.2, 7.5), P(10.5, 16.8, 3.75), wood, r=0.1)
    _cyl("PR_ClockFace", P(10.5, 16.15, 5.8), 0.75, 0.05, M("pr_face", (250, 246, 230), 0.4), rot=(math.radians(90), 0, 0), v=32)
    rbox("PR_Win", (5.0, 0.2, 4.4), P(-3.0, 17.6, 7.4), K.glow("pr_win", (190, 220, 255), 1.4), r=0)
    for dx in (-2.9, 2.9): rbox("PR_Curtain", (1.4, 0.4, 6.0), P(-3.0 + dx, 17.4, 7.6), M("pr_curtain", (200, 70, 90), 0.9), r=0.2)
    rbox("PR_Paint", (3.6, 0.2, 2.6), P(5.0, 17.6, 7.6), M("pr_paint", (100, 150, 200), 0.6), r=0.05)
    for x, y in ((-5, 4), (5, 4), (0, 12)): K.point_light("PR_Fill", P(x, y, 12.0), (255, 236, 210), 1300, 2.5)
    return dict(seats=seats, stand=P(-1.0, 7.0, 0), behind=P(3.2, 13.0, 0), table=P(0, 8, 3.3))


def darkroom(at=(200, 0, 0)):
    """A small home darkroom: walls, a bench with three developing trays, a red safelight, a line of drying photos. Open to -Y."""
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z))
    rbox("DR_Floor", (20, 16, 0.2), P(0, 4, -0.1), M("dr_floor", (90, 80, 90), 0.7), r=0)
    for nm, sz, c in (("DR_WallN", (20, 0.5, 11), (0, 12, 5.5)), ("DR_WallW", (0.5, 16, 11), (-10, 4, 5.5)), ("DR_WallE", (0.5, 16, 11), (10, 4, 5.5))):
        rbox(nm, sz, P(*c), K.glow("dr_wall_glow", (150, 34, 44), 0.12), r=0)
    rbox("DR_Ceil", (20, 16, 0.4), P(0, 4, 11.2), M("dr_ceil", (110, 40, 50), 0.85), r=0)
    rbox("DR_Bench", (9.0, 3.0, 0.3), P(0, 9.2, 3.2), M("dr_bench", (80, 70, 76), 0.5), r=0.05)
    rbox("DR_BenchBody", (9.0, 3.0, 3.0), P(0, 9.2, 1.5), M("dr_cab", (110, 100, 110), 0.6), r=0.05)
    trays = []
    for k, (x, c) in enumerate(((-3.0, (250, 250, 250)), (0.0, (250, 250, 250)), (3.0, (250, 250, 250)))):
        rbox("DR_Tray", (2.5, 2.0, 0.3), P(x, 9.0, 3.5), M("dr_tray", (150, 140, 140), 0.3), r=0.05)
        rbox("DR_Liquid", (2.2, 1.7, 0.05), P(x, 9.0, 3.6), M("dr_liq", (210, 200, 160), 0.1), r=0.0); trays.append(P(x, 9.0, 3.62))
    rbox("DR_Bulb", (0.7, 0.7, 0.9), P(0, 11.2, 8.8), K.glow("dr_bulb", (255, 40, 30), 2.0), r=0.3)
    K.point_light("DR_Red", P(0, 9.0, 8.2), (255, 40, 30), 1400, 1.0)
    rbox("DR_Line", (16, 0.05, 0.05), P(0, 11.5, 7.6), M("dr_line", (60, 60, 60), 0.5), r=0)
    return dict(trays=trays, hero=P(0.0, 6.6, 0), line=P(0, 11.4, 7.3))


# ---------------- parts 6-7: the magnifier, a shelf of old cameras, the awards wall
def magnifier(name, s=1.0):
    """A magnifying glass: brass ring + blue-ish glass disc (the same glass as the camera attachment) + a wooden handle.
    Root at the handle end; the lens points up (+Z) along the handle, its face toward -Y."""
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    rbox(name + "_Handle", (0.22 * s, 0.22 * s, 1.1 * s), V((0, 0, -0.55 * s)), M("mag_handle", (120, 70, 40), 0.5), r=0.08 * s, parent=root)
    keep_parent(_cyl(name + "_Ring", V((0, 0, -1.55 * s)), 0.5 * s, 0.12 * s, M("brass", (230, 190, 80), 0.3), rot=(math.radians(90), 0, 0), v=32), root)
    g = K.glass("cam_glass_att", (150, 220, 255), 0.55, emit=0.6); g["look_done"] = True
    keep_parent(_cyl(name + "_Glass", V((0, 0, -1.55 * s)), 0.42 * s, 0.14 * s, g, rot=(math.radians(90), 0, 0), v=32), root)
    return dict(root=root)


def camera_shelf(name, at, n=3, rows=2):
    """Wall shelves with old cameras, every lens ring empty. Front faces -Y."""
    A = V(at); cams = []
    for r in range(rows):
        z = 5.4 + r * 2.6
        rbox(name + "_Board", (n * 2.2 + 0.6, 1.4, 0.2), A + V((0, 0, z)), M("shelf_wood", (150, 104, 66), 0.6), r=0.03)
        for k in range(n):
            c = camera(f"{name}_Cam{r}{k}", s=0.9 + 0.1 * ((r + k) % 2), ring=True, at=A + V((-(n - 1) * 1.1 + k * 2.2, -0.1, z + 0.1)))
            c["root"].rotation_euler = (0, 0, math.radians(8 * (k - 1))); cams.append(c)
    return cams


def awards_wall(at, rz_deg=-90):
    """The boss's awards (on a wall facing -X when rz=-90): a grid of golden plaques, the big 'ONLY PORTRAIT ARTIST' one, a trophy shelf."""
    A = V(at); root = empty("AW", A); root.rotation_mode = "XYZ"; P = lambda x, y, z=0.0: A + V((x, y, z))
    gold = M("trophy_gold", (236, 190, 70), 0.25)
    k = 0
    for row, z in enumerate((6.6, 9.0, 11.4)):
        for col, x in enumerate((-9.0, -6.0, -3.0, 3.0, 6.0, 9.0)):
            if row == 2 and abs(x) < 4: continue
            pl, _ = K.img_plane("AW_Plaque", IMG(f"award{k % 6}"), 2.2, 1.76, P(x + (row % 2) * 0.4, -0.05, z), emit=0.15); keep_parent(pl, root); k += 1
    big, _ = K.img_plane("AW_Only", IMG("award_only"), 5.0, 2.5, P(0, -0.08, 11.0), emit=0.25); keep_parent(big, root)
    rbox("AW_Shelf", (20, 1.2, 0.25), P(0, -0.6, 4.4), M("shelf_wood", (150, 104, 66), 0.6), r=0.03, parent=root)
    for i in range(9):
        x = -9 + i * 2.25; h = 0.9 + 0.5 * (i % 3)
        keep_parent(_cyl("AW_TrophyBase", P(x, -0.6, 4.7), 0.35, 0.4, M("trophy_base", (60, 40, 30), 0.5), v=16), root)
        keep_parent(_cyl("AW_TrophyStem", P(x, -0.6, 4.9 + h / 2), 0.1, h, gold, v=12), root)
        keep_parent(_cyl("AW_TrophyCup", P(x, -0.6, 5.0 + h + 0.3), 0.42, 0.7, gold, v=20), root)
    root.rotation_euler = (0, 0, math.radians(rz_deg))
    return dict(root=root, only=None)
