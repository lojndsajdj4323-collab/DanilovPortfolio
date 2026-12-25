# sets_v7.py — V007 Life Remote: remotes (hand + giant + broken), the remote clinic (screen wall), the nursery (hook),
# the prison cell, a basketball hoop, a cafe table with a laptop, cribs, bedroom mess.
import math, random, os
import bpy
from mathutils import Vector as V, Matrix
import cast, burbs as B, setkit as K
from rig import rbox, empty, keep_parent
import sets_local as SL

M = cast.matte
IMG = SL.IMG
_cyl, _sphere = SL._cyl, SL._sphere

# ------------------------------------------------------------------ remote screens: one shared material per state
SCR = {}


def scr_mat(state, emit=1.1):
    if state not in SCR:
        SCR[state] = K.img_mat("scrm_" + state, IMG("scr_" + state), emit=emit)[0]
    return SCR[state]


def flash_mat(state, frames_vals):
    """Key the emission of a shared screen material: [(frame, strength), ...]."""
    m = scr_mat(state); b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for f, v in frames_vals:
        b.inputs["Emission Strength"].default_value = v; b.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)


def remote(name, s=1.0, body=(44, 46, 58), states=("on",), at=(0, 0, 0), big=False):
    """A TV-style remote. Built standing: long axis along Z (tip down), screen + buttons on the -Y face.
    The root sits where the hand grips (top part). Returns dict(root, planes, s, states)."""
    L = V(at); root = empty(name, L); root.rotation_mode = "XYZ"
    bm = M(f"remote_body_{body[0]}_{body[1]}_{body[2]}", body, 0.3)
    rbox(name + "_body", (0.38 * s, 0.2 * s, 1.1 * s), L + V((0, 0, -0.34 * s)), bm, r=0.08 * s, parent=root)
    planes = {}
    for k, st in enumerate(states):
        bpy.ops.mesh.primitive_plane_add(size=1, location=L + V((0, -0.103 * s, -0.66 * s)), rotation=(math.radians(90), 0, 0))
        o = bpy.context.object; o.name = f"{name}_scr_{st}"; o.scale = (0.3 * s, 0.22 * s, 1)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        o.data.materials.append(scr_mat(st)); keep_parent(o, root)
        o["front"] = list(o.location); planes[st] = o
        if k: o.location = V(o["front"]) + V((0, 0.06 * s, 0))
    cols = [(230, 60, 60), (60, 200, 110), (70, 130, 240), (250, 200, 60)]
    for i, (dx, dz) in enumerate(((-0.09, -0.06), (0.09, -0.06), (-0.09, -0.24), (0.09, -0.24))):
        _cyl(f"{name}_btn{i}", L + V((dx * s, -0.1 * s, dz * s)), 0.055 * s, 0.05 * s, K.glow(f"remote_btn{i}", cols[i], 0.6), rot=(math.radians(90), 0, 0), v=16)
        keep_parent(bpy.context.object, root)
    if big:                                         # the giant one: a glowing rim + an antenna light
        rbox(name + "_rim", (0.44 * s, 0.12 * s, 1.16 * s), L + V((0, 0.0, -0.34 * s)), K.glow("neon_giant", (90, 200, 255), 4.0), r=0.04 * s, parent=root)
        _sphere(name + "_tip", L + V((0, 0, -0.95 * s)), 0.08 * s, K.glow("neon_giant_tip", (255, 80, 80), 6.0)); keep_parent(bpy.context.object, root)
    return dict(root=root, planes=planes, s=s, states=list(states))


def screen(R, f, st):
    """Switch a remote's screen on frame f (all its planes keyed CONSTANT: the chosen one in front, the rest inside the body)."""
    import act as A
    for k, o in R["planes"].items():
        fr = V(o["front"]); bk = fr + V((0, 0.06 * R["s"], 0))
        if not (o.animation_data and o.animation_data.action):
            o.location = fr if k == R["states"][0] else bk; o.keyframe_insert("location", frame=0); A._interp(o, "location", 0, "CONSTANT")
        o.location = fr if k == st else bk; o.keyframe_insert("location", frame=f); A._interp(o, "location", f, "CONSTANT")


def grip(R, J, side="R", fwd=0.0, down=0.0):
    """Put the remote in J's hand (call before any pose keys, at frame 0 rest pose) and parent it to the forearm."""
    sc = bpy.context.scene; sc.frame_set(0); bpy.context.view_layer.update()
    el = J["elbow" + side]; mw = el.matrix_world; s = J["B"]["s"]
    hand = mw @ V((0, 0, -0.98)); rot = mw.to_3x3().normalized()
    root = R["root"]; root.rotation_mode = "QUATERNION"
    fw = rot @ V((0, -1, 0)); dn = rot @ V((0, 0, -1))
    root.matrix_world = Matrix.Translation(hand + fw * fwd * s + dn * down * s) @ rot.to_4x4()
    bpy.context.view_layer.update(); keep_parent(root, el)


def giant_broken(name, at, s=3.2, rz=0.0):
    """The smashed giant remote on the floor: two halves, a dead screen, loose buttons."""
    root = empty(name, V(at)); root.rotation_mode = "XYZ"; L = V(at)
    bm = M("remote_body_giant", (44, 46, 58), 0.3)
    a = rbox(name + "_a", (0.38 * s, 0.2 * s, 0.55 * s), L + V((-0.12 * s, 0, 0.1 * s)), bm, r=0.06 * s, parent=root, rot=(math.radians(90), 0, math.radians(18)))
    b = rbox(name + "_b", (0.38 * s, 0.2 * s, 0.5 * s), L + V((0.25 * s, 0.4 * s, 0.1 * s)), bm, r=0.06 * s, parent=root, rot=(math.radians(84), 0, math.radians(-30)))
    p, _ = K.img_plane(name + "_scr", IMG("scr_dead"), 0.3 * s, 0.22 * s, L + V((-0.12 * s, 0.0, 0.205 * s)), rot=(0, 0, math.radians(18)), emit=0.3, parent=root)
    for i in range(3): _sphere(f"{name}_crumb{i}", L + V(((i - 1) * 0.5, -0.9 - i * 0.2, 0.08)), 0.1, K.glow(f"remote_btn{i}", (230, 60, 60), 0.6)); keep_parent(bpy.context.object, root)
    for i in range(4): rbox(f"{name}_crack{i}", (0.04, 0.4 * s, 0.03), L + V((-0.12 * s + (i - 1.5) * 0.12, 0.05 * s, 0.215 * s)), M("crack_dark", (20, 20, 24), 0.5), r=0, parent=root, rot=(0, 0, math.radians(18 + i * 22)))
    root.rotation_euler = (0, 0, rz)
    return root


# ------------------------------------------------------------------ the remote clinic (office + screen wall + outside)
OX, OY0, OY1, OH = 14.0, -10.0, 12.0, 12.0


def rclinic(at=(0, 0, 0)):
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z)); R = {}
    wall = M("rclinic_wall", (150, 214, 204), 0.8); ceil = M("clinic_ceil", (244, 244, 246), 0.8)
    rbox("CN_Floor", (2 * OX + 1, OY1 - OY0 + 1, 0.4), P(0, (OY0 + OY1) / 2, -0.2), M("plank_floor_clinic", (196, 150, 104), 0.7), r=0)
    rbox("CN_Ceil", (2 * OX + 1, OY1 - OY0 + 1, 0.4), P(0, (OY0 + OY1) / 2, OH + 0.2), ceil, r=0)
    B.wall("CN_WallS", "x", OY0 - 0.2, 0.4, -OX - 0.4, OX + 0.4, 0, OH, wall, [(-1.8, 1.8, 0, 8.0), (-11, -5, 3.0, 8.5), (5, 11, 3.0, 8.5)], at=A)
    rbox("CN_WallN", (2 * OX + 0.8, 0.4, OH), P(0, OY1 + 0.2, OH / 2), M("rclinic_wallN", (60, 74, 110), 0.7), r=0)
    for s in (-1, 1): rbox("CN_WallSide", (0.4, OY1 - OY0, OH), P(s * (OX + 0.2), (OY0 + OY1) / 2, OH / 2), wall, r=0)
    for x in (-7, 7):
        rbox("CN_Lamp", (6.0, 1.2, 0.2), P(x, -1, OH - 0.15), K.glow("cls_lampglow", (255, 240, 210), 3.0), r=0.04)
        K.point_light("CN_Fill", P(x, -2, OH - 2), (255, 240, 220), 3400, 3.0)
    K.point_light("CN_FaceFill", P(0, -6, 7), (255, 236, 215), 1800, 3.0)
    K.point_light("CN_DocFill", P(0, 1.0, 8), (255, 236, 215), 1500, 3.0)
    # the wall of connected remotes (north wall): 4 rows x 7 screens
    R["wall"] = []
    rbox("CN_WallFrame", (2 * OX - 1.0, 0.3, 9.4), P(0, OY1 - 0.15, 6.4), M("screen_frame", (30, 34, 44), 0.4), r=0.05)
    for row in range(4):
        for col in range(7):
            x = -11.4 + col * 3.8; z = 2.6 + row * 2.3; k = (row * 7 + col * 5) % 12
            o, _ = K.img_plane(f"CN_Wall{row}{col}", IMG(f"wall_{k}_on"), 3.6, 2.03, P(x, OY1 - 0.32, z), emit=1.2)
            R["wall"].append((o, k))
    for x in range(-12, 13, 4): rbox("CN_Cable", (0.12, 0.12, 2.4), P(x + 0.5, OY1 - 0.4, 1.2), K.glow("neon_cable", (90, 200, 255), 3.0), r=0.03)
    rbox("CN_CableRun", (24.6, 0.14, 0.14), P(0, OY1 - 0.4, 0.15), K.glow("neon_cable", (90, 200, 255), 3.0), r=0.03)
    # the desk (front faces -Y, the patient side), the doctor's chair
    wd = M("wood_desk_cn", (120, 76, 48), 0.55)
    rbox("CN_Desk", (8.0, 3.0, 0.3), P(0, 3.0, 3.2), wd, r=0.06)
    rbox("CN_DeskFront", (8.0, 0.3, 3.1), P(0, 1.6, 1.55), wd, r=0.04)
    for x in (-3.8, 3.8): rbox("CN_DeskSide", (0.3, 3.0, 3.1), P(x, 3.0, 1.55), wd, r=0.04)
    rbox("CN_DeskLogo", (2.2, 0.1, 2.2), P(0, 1.42, 1.7), M("desk_logo_bg", (40, 120, 230), 0.4), r=0.5)
    K.img_plane("CN_DeskLogoImg", IMG("scr_logo"), 2.0, 1.47, P(0, 1.36, 1.7), emit=0.4)
    R["chair"] = P(0, 8.6, 0)
    rbox("CN_DocChair", (2.2, 2.0, 0.4), P(0, 8.6, 2.0), M("chair_doc", (40, 90, 160), 0.4), r=0.15)
    rbox("CN_DocChairB", (2.2, 0.4, 3.0), P(0, 9.7, 3.6), M("chair_doc", (40, 90, 160), 0.4), r=0.2)
    rbox("CN_DocChairP", (0.3, 0.3, 1.8), P(0, 8.6, 0.9), M("pole_cn", (60, 64, 72), 0.4), r=0.05)
    R["desk_top"] = P(0, 3.0, 3.35)
    # west wall: a big logo poster + shelves with boxed remotes; east wall: a plant, a water cooler, the eye-level logo
    K.img_plane("CN_Poster", IMG("clinic_sign"), 9.0, 2.2, P(-OX + 0.25, 0.0, 8.6), rot=(math.radians(90), 0, math.radians(90)), emit=0.4)
    sh = M("wood_shelf_cn", (236, 236, 238), 0.5); r = random.Random(3)
    for z in (3.0, 5.0, 7.0):
        rbox("CN_Shelf", (1.0, 8.0, 0.2), P(-OX + 0.7, 0.0, z), sh, r=0.03)
        for k in range(6):
            c = [(230, 70, 70), (60, 120, 220), (250, 200, 60), (70, 170, 100)][(k + int(z)) % 4]
            rbox("CN_Box", (0.8, 0.9, 1.3), P(-OX + 0.75, -3.2 + k * 1.3, z + 0.75), M(f"remote_box{c}", c, 0.5), r=0.05)
    for z in (3.0, 5.0, 7.0): rbox("CN_ShelfE", (1.0, 8.0, 0.2), P(OX - 0.7, 0.0, z), sh, r=0.03)
    for z in (3.0, 5.0, 7.0):
        for k in range(5):
            rr = remote(f"CN_Disp{z}{k}", s=0.9, body=[(44, 46, 58), (230, 70, 70), (60, 120, 220)][k % 3], states=("logo",), at=P(OX - 0.7, -2.6 + k * 1.3, z + 0.95))
            rr["root"].rotation_euler = (0, 0, math.radians(90))
    rbox("CN_PlantPot", (1.4, 1.4, 1.4), P(OX - 1.4, -8.4, 0.7), M("pot", (220, 110, 70), 0.7), r=0.25)
    _sphere("CN_Plant", P(OX - 1.4, -8.4, 2.6), 1.4, M("leaf_cn", (90, 175, 80), 0.85))
    # outside: facade, entrance, the sign, lawn, path, trees, sky
    fac = M("hwall_clinic", (236, 240, 246), 0.75)
    B.wall("CN_Facade", "x", OY0 - 0.6, 0.4, -30, 30, -0.5, 16, fac, [(-1.8, 1.8, 0, 8.0), (-11, -5, 3.0, 8.5), (5, 11, 3.0, 8.5)], at=A)
    rbox("CN_Roof", (62, 26, 1.0), P(0, 2, 16.4), M("hroof_clinic", (60, 90, 140), 0.7), r=0.1)
    for s in (-1, 1): rbox("CN_FacSide", (0.4, 26, 16.5), P(s * 30, 2, 7.75), fac, r=0)
    K.img_plane("CN_Sign", IMG("clinic_sign"), 12.0, 2.9, P(0, OY0 - 0.85, 11.4), emit=0.6)
    tr = M("trim_cn", (60, 110, 180), 0.5)
    rbox("CN_EntHead", (4.6, 0.6, 0.5), P(0, OY0 - 0.7, 8.25), tr, r=0.05)
    for x in (-2.05, 2.05): rbox("CN_EntJamb", (0.5, 0.6, 8.2), P(x, OY0 - 0.7, 4.1), tr, r=0.05)
    for x0 in (-11, 5): rbox("CN_WinG", (6, 0.06, 5.5), P(x0 + 3, OY0 - 0.6, 5.75), K.glass("glass_cn", (180, 220, 240), 0.25), r=0)
    rbox("CN_Lawn", (400, 400, 1), P(0, -150, -0.55), M("lawn", (96, 178, 74), 0.9), r=0)
    rbox("CN_Path", (6, 40, 0.1), P(0, OY0 - 21, 0.0), M("conc_path", (214, 204, 182), 0.85), r=0)
    trees = [B.tree_proto("round"), B.tree_proto("pine")]; bush = B.bush_proto()
    for t in trees + [bush]: t.hide_render = True; t.hide_viewport = True
    for k, (x, y) in enumerate(((-16, -20), (17, -24), (-26, -34), (28, -40), (-8, -60), (12, -70), (-40, -16), (42, -14))):
        B.place(trees[k % 2], P(x, y), rz=r.uniform(0, 6), s=r.uniform(1.0, 1.3))
    for x in (-8, -5, 5, 8): B.place(bush, P(x, OY0 - 2.6), rz=r.uniform(0, 6), s=0.7)
    R["marks"] = dict(entrance=P(0, OY0 - 2.0), inside=P(0, OY0 + 2.0), outside=P(0, OY0 - 24), desk_front=P(0, -0.4), behind_desk=P(0, 5.4))
    return R


# ------------------------------------------------------------------ the nursery (the hook): cribs in a row
def crib(name, at, col=(250, 250, 252)):
    L = V(at); m = M(f"crib_{col}", col, 0.5); bar = M("pole_crib", (236, 236, 240), 0.4)
    rbox(name + "_base", (3.4, 2.4, 0.4), L + V((0, 0, 1.6)), m, r=0.08)
    rbox(name + "_mat", (3.2, 2.2, 0.35), L + V((0, 0, 1.95)), M("fabric_crib", (170, 210, 250), 0.85), r=0.12)
    for dx in (-1.65, 1.65):
        for dy in (-1.15, 1.15): rbox(name + "_post", (0.2, 0.2, 4.4), L + V((dx, dy, 2.2)), m, r=0.05)
    for dy in (-1.15, 1.15):
        rbox(name + "_rail", (3.4, 0.16, 0.16), L + V((0, dy, 3.6)), m, r=0.05)
        for k in range(9): rbox(name + "_bar", (0.08, 0.08, 1.6), L + V((-1.4 + k * 0.35, dy, 2.8)), bar, r=0.02)
    for dx in (-1.65, 1.65):
        rbox(name + "_railS", (0.16, 2.4, 0.16), L + V((dx, 0, 3.6)), m, r=0.05)
    return L + V((0, 0.2, 2.1))          # where a baby stands (feet on the mattress)


def nursery(at=(300, 0, 0)):
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z)); R = {}
    wall = M("nursery_wall", (170, 214, 250), 0.8)
    rbox("NU_Floor", (30, 22, 0.4), P(0, 3, -0.2), M("plank_floor_nu", (214, 170, 120), 0.7), r=0)
    rbox("NU_Ceil", (30, 22, 0.4), P(0, 3, 11.2), M("nu_ceil", (250, 250, 252), 0.8), r=0)
    rbox("NU_WallN", (30, 0.4, 11), P(0, 14.2, 5.5), wall, r=0)
    for s in (-1, 1): rbox("NU_WallSide", (0.4, 22, 11), P(s * 15.2, 3, 5.5), wall, r=0)
    rbox("NU_Stripe", (30, 0.1, 1.2), P(0, 13.95, 3.4), M("nu_stripe", (250, 200, 210), 0.7), r=0)
    for k, c in enumerate(((250, 120, 140), (250, 210, 80), (120, 200, 140), (120, 160, 250), (200, 140, 230))):
        _sphere(f"NU_Balloon{k}", P(-10 + k * 5, 13.4, 8.6 + (k % 2) * 0.8), 0.8, M(f"balloon{k}", c, 0.25), sc=(1, 1, 1.2))
        rbox(f"NU_String{k}", (0.03, 0.03, 2.4), P(-10 + k * 5, 13.4, 6.8 + (k % 2) * 0.8), M("string", (240, 240, 240), 0.5), r=0)
    R["spots"] = [crib(f"NU_Crib{k}", P(-10 + k * 5, 6.0), col=((250, 250, 252), (250, 220, 230), (220, 240, 250), (250, 250, 252), (230, 250, 230))[k]) for k in range(5)]
    for x in (-8, 0, 8): K.point_light("NU_Fill", P(x, 0, 9.5), (255, 240, 220), 2600, 3.0)
    K.point_light("NU_Face", P(0, -4, 6), (255, 236, 215), 1600, 3.0)
    return R


# ------------------------------------------------------------------ the prison cell (the news): bars face -Y
def cell(at=(300, 0, 0)):
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z)); R = {}
    w = M("concrete_cell", (176, 180, 196), 0.85)
    rbox("CE_Floor", (40, 30, 0.4), P(0, 0, -0.2), M("concrete_cellfloor", (150, 150, 160), 0.8), r=0)
    rbox("CE_WallN", (14, 0.4, 10), P(0, 8.2, 5), w, r=0)
    for s in (-1, 1): rbox("CE_WallSide", (0.4, 8.4, 10), P(s * 7.2, 4.0, 5), w, r=0)
    rbox("CE_Ceil", (14.8, 8.8, 0.4), P(0, 4.0, 10.2), M("cell_ceil", (200, 204, 214), 0.8), r=0)
    bar = M("pole_bars", (90, 96, 110), 0.3)
    for k in range(15): rbox("CE_Bar", (0.22, 0.22, 10), P(-7 + k * 1.0, -0.1, 5), bar, r=0.06)
    for z in (0.2, 9.8): rbox("CE_BarH", (14.4, 0.3, 0.3), P(0, -0.1, z), bar, r=0.06)
    rbox("CE_Bunk", (6.0, 2.6, 0.5), P(-3.6, 6.4, 2.0), M("cell_bunk", (110, 120, 140), 0.5), r=0.08)
    rbox("CE_Mattress", (5.8, 2.4, 0.4), P(-3.6, 6.4, 2.45), M("fabric_cell", (210, 200, 170), 0.85), r=0.12)
    for x in (-6.3, -0.9): rbox("CE_BunkLeg", (0.3, 0.3, 2.0), P(x, 6.4, 1.0), bar, r=0.04)
    rbox("CE_Window", (2.4, 0.2, 1.4), P(2.4, 8.0, 7.6), K.glow("cell_win", (200, 230, 255), 1.5), r=0.04)
    for k in range(3): rbox("CE_WinBar", (0.1, 0.25, 1.4), P(1.8 + k * 0.6, 7.95, 7.6), bar, r=0.02)
    rbox("CE_Corridor", (40, 0.4, 10), P(0, -12.0, 5), M("concrete_corr", (190, 196, 210), 0.85), r=0)
    K.point_light("CE_Fill", P(0, 3, 9), (255, 240, 220), 2400, 3.0)
    K.point_light("CE_Face", P(0, -5, 6), (255, 236, 215), 2000, 3.0)
    R["seat"] = P(-3.0, 5.3, 2.65); R["guard"] = P(5.4, -2.6, 0)
    return R


# ------------------------------------------------------------------ props
def hoop(name, at, rz=0.0):
    root = empty(name, V(at)); root.rotation_mode = "XYZ"; L = V(at)
    rbox(name + "_pole", (0.5, 0.5, 11), L + V((0, 1.2, 5.5)), M("pole_hoop", (60, 64, 76), 0.35), r=0.08, parent=root)
    rbox(name + "_arm", (0.4, 1.6, 0.4), L + V((0, 0.4, 10.4)), M("pole_hoop", (60, 64, 76), 0.35), r=0.06, parent=root)
    rbox(name + "_board", (5.4, 0.25, 3.4), L + V((0, -0.4, 10.6)), M("hoop_board", (250, 250, 252), 0.4), r=0.08, parent=root)
    rbox(name + "_sq", (2.0, 0.1, 1.4), L + V((0, -0.55, 10.0)), M("hoop_red", (230, 60, 50), 0.4), r=0.02, parent=root)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.85, minor_radius=0.07, location=L + V((0, -1.5, 9.3)))
    t = bpy.context.object; t.name = name + "_rim"; t.data.materials.append(M("hoop_orange", (250, 110, 30), 0.35)); keep_parent(t, root)
    root.rotation_euler = (0, 0, rz)
    return root


def ball(name, loc, r=0.62):
    return _sphere(name, loc, r, M("ball_orange", (240, 120, 40), 0.55))


def cafe_table(name, at):
    L = V(at); wd = M("wood_cafe", (150, 100, 64), 0.55)
    _cyl(name + "_top", L + V((0, 0, 3.1)), 1.8, 0.2, wd)
    _cyl(name + "_post", L + V((0, 0, 1.5)), 0.18, 3.0, M("pole_cafe", (60, 64, 72), 0.4))
    _cyl(name + "_foot", L + V((0, 0, 0.06)), 0.9, 0.12, M("pole_cafe", (60, 64, 72), 0.4))
    lap = empty(name + "_lap", L + V((0, 0, 3.2))); lap.rotation_mode = "XYZ"
    rbox(name + "_lapbase", (2.0, 1.4, 0.1), L + V((0, 0, 3.27)), M("laptop", (190, 196, 206), 0.3), r=0.04, parent=lap)
    rbox(name + "_lapscr", (2.0, 0.08, 1.3), L + V((0, 0.72, 3.95)), M("laptop", (190, 196, 206), 0.3), r=0.04, parent=lap, rot=(math.radians(-12), 0, 0))
    p, _ = K.img_plane(name + "_lapimg", IMG("paper_full"), 1.0, 1.15, L + V((0, 0.66, 3.95)), rot=(math.radians(78), 0, 0), emit=0.6, parent=lap)
    return dict(lap=lap, top=L + V((0, 0, 3.2)))


def paper_stack(name, at, n=1):
    o = rbox(name, (1.0, 1.3, 0.06 * n), V(at) + V((0, 0, 0.03 * n)), M("paper_stack", (248, 248, 244), 0.6), r=0.01)
    return o


def paper(name, at, img, rz=0.0, s=1.0):
    o, _ = K.img_plane(name, IMG(img), 0.9 * s, 1.2 * s, V(at), rot=(0, 0, rz), emit=0.25)
    return o


def mess(at, seed=5):
    """Clothes and toys all over a bedroom floor."""
    r = random.Random(seed); L = V(at)
    for k in range(10):
        c = [(230, 70, 70), (60, 120, 220), (250, 200, 60), (70, 170, 100), (240, 240, 240), (150, 90, 200)][k % 6]
        rbox(f"MS_Cloth{k}", (r.uniform(0.8, 1.6), r.uniform(0.6, 1.2), 0.18), L + V((r.uniform(-4, 4), r.uniform(-2.6, 2.6), 0.09)),
             M(f"fabric_mess{k % 6}", c, 0.85), r=0.08, rot=(0, 0, r.uniform(0, 3.1)))
    for k in range(4):
        rbox(f"MS_Toy{k}", (0.6, 0.6, 0.6), L + V((r.uniform(-4, 4), r.uniform(-2.6, 2.6), 0.3)), M(f"toy{k}", [(250, 90, 90), (90, 200, 250), (250, 220, 80), (140, 220, 120)][k], 0.4), r=0.12,
             rot=(0, 0, r.uniform(0, 3.1)))


def chest_hold(R, J, fwd=1.25, down=1.9, side=0.0):
    """A big prop held upright in front of the belly, screen facing out (call at frame 0 rest pose); rides with the torso."""
    sc = bpy.context.scene; sc.frame_set(0); bpy.context.view_layer.update()
    s = J["B"]["s"]; rq = J["root"].matrix_world.to_quaternion(); fw = rq @ V((0, -1, 0)); rt = rq @ V((-1, 0, 0))
    h = J["head"].matrix_world.translation
    root = R["root"]; root.rotation_mode = "QUATERNION"
    root.matrix_world = Matrix.Translation(h + fw * fwd * s + V((0, 0, -down * s)) + rt * side * s) @ rq.to_matrix().to_4x4()
    bpy.context.view_layer.update(); keep_parent(root, J["torso"])
