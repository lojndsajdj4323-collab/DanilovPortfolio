# sets_local.py — V005 No Future Glasses (copied from V004: lab, classroom, nook, cage, props) + clinic, secret room, kiosk, props.
import math, random, os
import bpy
from mathutils import Vector as V
import cast, burbs as B, setkit as K
from rig import rbox, empty, keep_parent
import places as PL

M = cast.matte
HERE = os.path.dirname(os.path.abspath(__file__))
IMG = lambda n: os.path.join(HERE, "img", n + ".png")


def _cyl(name, loc, r, d, mat, rot=(0, 0, 0), v=32, cap=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot, end_fill_type="NGON" if cap else "NOTHING")
    o = bpy.context.object; o.name = name; o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    return o


def _sphere(name, loc, r, mat, sc=(1, 1, 1), seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc)
    o = bpy.context.object; o.name = name; o.scale = sc; o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    return o


# ================================================================== CLONE SHOP
# room x -22..22, y -14..18, height 14; pods along the back wall at y=12; the action stands near y=6, shot from -Y
LX, LY0, LY1, LH = 22.0, -14.0, 18.0, 14.0
POD_Y = 12.0; POD_R = 2.0; POD_BASE = 0.8; POD_H = 7.4
POD_X = (-13.0, -6.5, 0.0, 6.5, 13.0)


def pod(name, x, y=POD_Y):
    metal = M("pole_pod", (70, 76, 86), 0.3); dark = M("pod_dark", (28, 32, 38), 0.5)
    teal = K.glow("neon_pod", (60, 230, 255), 9.0)
    _cyl(name + "_base", (x, y, POD_BASE / 2), POD_R + 0.35, POD_BASE, metal)
    _cyl(name + "_ringB", (x, y, POD_BASE + 0.05), POD_R + 0.05, 0.12, teal)
    _cyl(name + "_cap", (x, y, POD_BASE + POD_H + 0.5), POD_R + 0.35, 1.0, metal)
    _cyl(name + "_ringT", (x, y, POD_BASE + POD_H - 0.02), POD_R + 0.05, 0.12, teal)
    _cyl(name + "_pipe", (x, y + POD_R + 0.2, POD_BASE + POD_H / 2), 0.25, POD_H, dark)
    gl = _cyl(name + "_glass", (x, y, POD_BASE + POD_H / 2), POD_R, POD_H, K.glass("glass_pod", (120, 225, 255), 0.16, 0.08), cap=False)
    K.point_light(name + "_lt", (x, y - 0.6, POD_BASE + POD_H - 0.8), (90, 220, 255), 260, 1.2)
    return dict(glass=gl, stand=V((x, y, POD_BASE)))


def lab(at=(0, 0, 0)):
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z)); R = {}
    floor = M("concrete_lab", (124, 134, 150), 0.35); wall = M("lab_wall", (74, 126, 176), 0.75); ceil = M("lab_ceil", (70, 80, 100), 0.8)
    rbox("LAB_Floor", (2 * LX, LY1 - LY0, 0.4), P(0, (LY0 + LY1) / 2, -0.2), floor, r=0)
    rbox("LAB_Ceil", (2 * LX, LY1 - LY0, 0.4), P(0, (LY0 + LY1) / 2, LH + 0.2), ceil, r=0)
    rbox("LAB_WallN", (2 * LX, 0.4, LH), P(0, LY1 + 0.2, LH / 2), wall, r=0)
    for s in (-1, 1): rbox("LAB_WallSide", (0.4, LY1 - LY0, LH), P(s * (LX + 0.2), (LY0 + LY1) / 2, LH / 2), wall, r=0)
    rbox("LAB_WallS", (2 * LX, 0.4, LH), P(0, LY0 - 0.2, LH / 2), wall, r=0)
    # wall panels with vertical neon seams, a warm strip under the sign
    pan = M("lab_panel", (96, 156, 206), 0.6); teal = K.glow("neon_teal", (40, 220, 255), 10.0); warm = K.glow("neon_warm", (255, 170, 80), 8.0)
    for i in range(-3, 4):
        rbox("LAB_Panel", (6.0, 0.2, 9.0), P(i * 6.4, LY1 - 0.05, 5.2), pan, r=0.08)
        rbox("LAB_Seam", (0.12, 0.12, 9.0), P(i * 6.4 + 3.2, LY1 - 0.2, 5.2), teal, r=0.03)
    for s in (-1, 1):
        for j in range(4): rbox("LAB_SideSeam", (0.12, 0.12, 9.0), P(s * (LX - 0.05), LY1 - 4 - j * 7, 5.2), teal, r=0.03)
    rbox("LAB_FloorStrip", (2 * LX - 2, 0.15, 0.08), P(0, POD_Y - 3.2, 0.04), teal, r=0.02)
    rbox("LAB_Warm", (26, 0.14, 0.14), P(0, LY1 - 0.25, 10.3), warm, r=0.03)
    K.img_plane("LAB_Sign", IMG("clone_sign"), 15.0, 3.0, P(0, LY1 - 0.3, 12.0), emit=1.6)
    # pods; a price stand beside each
    R["pods"] = [pod(f"Pod{i}", A.x + x, A.y + POD_Y) for i, x in enumerate(POD_X)]
    for i, x in enumerate(POD_X):
        px = x + 2.9
        rbox("LAB_Stand", (0.3, 0.3, 3.0), P(px, POD_Y - 1.8, 1.5), M("pole_stand", (70, 76, 86), 0.3), r=0.05)
        K.img_plane(f"LAB_Price{i}", IMG("pod_price"), 1.7, 1.02, P(px, POD_Y - 1.85, 3.6), emit=1.4)
    # soft cool ceiling panels and a dark counter at the left with a screen
    for x in (-12, 0, 12):
        rbox("LAB_CeilPanel", (6, 2.0, 0.2), P(x, 4, LH - 0.1), K.glow("lab_panel_glow", (210, 235, 255), 2.5), r=0.05)
    rbox("LAB_Counter", (8, 2.4, 3.2), P(-15, -4, 1.6), M("lab_counter", (30, 34, 40), 0.4), r=0.1)
    rbox("LAB_CounterTop", (8.3, 2.7, 0.2), P(-15, -4, 3.3), M("counter_top", (20, 22, 26), 0.2), r=0.05)
    rbox("LAB_CounterNeon", (8.0, 0.12, 0.12), P(-15, -5.3, 3.0), teal, r=0.03)
    for x in (-18, 18):
        for y in (-8, 2): K.point_light("LAB_Fill", P(x * 0.6, y, LH - 2), (220, 235, 255), 2800, 3.0)
    K.point_light("LAB_FaceFill", P(-2, 2, 7), (255, 236, 215), 1800, 3.0)
    R["marks"] = dict(center=P(0, 6), front=P(-4.4, 7.4), door=P(-16, 2))
    return R


# ================================================================== SCHOOL YARD
# building front at y=40 (faces -Y), plaza y -10..40; A's spot at (-10, 14); stage at (12, 16); shoot from -Y
def school(at=(0, 0, 0), seed=6):
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z)); R = {}; r = random.Random(seed)
    rbox("SC_Lawn", (2600, 2600, 1), P(0, 0, -0.55), M("lawn", (92, 160, 72), 0.9), r=0)
    rbox("SC_Plaza", (80, 50, 0.12), P(0, 15, -0.02), M("concrete_plaza", (168, 164, 156), 0.85), r=0)
    for i in range(-6, 7): rbox("SC_PlazaLine", (0.12, 50, 0.02), P(i * 6.4, 15, 0.05), M("concrete_seam", (130, 126, 120), 0.85), r=0)
    brick = M("brick_school", (150, 74, 58), 0.85); trim = M("school_trim", (214, 206, 190), 0.6)
    BX, BY, BH = 36.0, 40.0, 19.0
    rbox("SC_Body", (2 * BX, 22, BH), P(0, BY + 11, BH / 2), brick, r=0)
    rbox("SC_Cornice", (2 * BX + 1, 23, 1.0), P(0, BY + 11, BH + 0.5), trim, r=0.05)
    rbox("SC_Base", (2 * BX + 0.6, 22.6, 1.4), P(0, BY + 11, 0.7), trim, r=0.05)
    win = K.glow("sc_window", (150, 180, 210), 0.6, base=(60, 80, 100), rough=0.1)
    for z in (5.5, 12.5):
        for i in range(-5, 6):
            x = i * 6.2
            if abs(x) < 6 and z < 8: continue
            rbox("SC_Win", (3.6, 0.3, 4.2), P(x, BY - 0.1, z), win, r=0.03)
            rbox("SC_WinSill", (4.2, 0.6, 0.35), P(x, BY - 0.25, z - 2.3), trim, r=0.04)
    rbox("SC_Porch", (14, 3, 7.6), P(0, BY - 1.0, 4.4), trim, r=0.05)
    rbox("SC_Doors", (8, 0.3, 7.0), P(0, BY - 2.6, 3.5 + 0.8), M("sc_door", (40, 60, 90), 0.4), r=0.04)
    for k in range(3): rbox("SC_Step", (14, 1.2, 0.3 * (3 - k)), P(0, BY - 3.4 - k * 1.2, 0.15 * (3 - k)), trim, r=0.03)
    K.img_plane("SC_Sign", IMG("school_sign"), 15.0, 2.5, P(0, BY - 2.7, 9.6), emit=0.5)
    rbox("SC_Flagpole", (0.3, 0.3, 22), P(-26, 30, 11), M("pole_flag", (200, 204, 210), 0.3), r=0.05)
    rbox("SC_Flag", (4.5, 0.08, 2.8), P(-23.7, 30, 20.4), M("fabric_flag", (190, 40, 50), 0.8), r=0.02)
    # benches, lamps, trees around the plaza
    trees = [B.tree_proto("round"), B.tree_proto("pine")]; lamp = B.lamp_proto(); bush = B.bush_proto()
    for t in trees + [lamp, bush]: t.hide_render = True; t.hide_viewport = True
    for x, y in ((-36, 6), (-40, 26), (38, 4), (42, 24), (-30, -16), (32, -18), (-50, 12), (52, 14)):
        B.place(trees[r.random() < 0.3], P(x, y), rz=r.uniform(0, 6), s=r.uniform(1.0, 1.3))
    for x in (-22, 22, -38, 38): B.place(lamp, P(x, 4), rz=0)
    for x in range(-34, 36, 7): B.place(bush, P(x, BY - 1.2), rz=r.uniform(0, 6), s=0.9)
    for x, y in ((-22, 10), (-22, 22)):
        rbox("SC_Bench", (1.6, 5.0, 0.3), P(x, y, 1.5), M("plank_bench", (120, 80, 52), 0.6), r=0.06)
        rbox("SC_BenchBack", (0.25, 5.0, 1.3), P(x - 0.7, y, 2.4), M("plank_bench", (120, 80, 52), 0.6), r=0.06)
        for dy in (-2, 2): rbox("SC_BenchLeg", (1.4, 0.3, 1.4), P(x, y + dy, 0.7), M("pole_bench", (54, 58, 64), 0.4), r=0.04)
    protos = [B.house_proto(k, at=(0, 0, -300 - k * 40)) for k in range(5)]
    for p, _ in protos: p.hide_render = True; p.hide_viewport = True
    for k in range(-5, 6): B.place(protos[r.randrange(5)][0], P(k * 44 + 8, -70), rz=math.pi)
    B.surroundings(P(0, 0), r0=110, r1=900, n_trees=170, seed=seed, protos=trees, skip=lambda x, y: abs(x - A.x) < 70 and -90 < y - A.y < 80)
    PL.clouds(P(0, 900))
    # championship stage + banner
    SX, SY = 12.0, 17.0
    rbox("SC_Stage", (11, 6.5, 1.4), P(SX, SY, 0.7), M("wood_stage", (110, 72, 48), 0.6), r=0.06)
    rbox("SC_StageSkirt", (11.1, 0.1, 1.2), P(SX, SY - 3.3, 0.65), M("fabric_skirt", (150, 30, 44), 0.8), r=0)
    for dx in (-5.8, 5.8): rbox("SC_BannerPole", (0.3, 0.3, 10), P(SX + dx, SY + 3.0, 5.0), M("pole_banner", (200, 204, 210), 0.3), r=0.05)
    K.img_plane("SC_Banner", IMG("champ_banner"), 11.0, 2.5, P(SX, SY + 3.0, 8.4), emit=0.35)
    R["marks"] = dict(aspot=P(-10, 14), gf_from=P(-1, 9), gf_to=P(-5.4, 14), stage=P(SX, SY - 0.6, 1.4), stage_gf=P(SX + 4.6, SY - 5.8), crowd=P(SX, 4))
    R["stage"] = P(SX, SY)
    return R


# ================================================================== PROPS
def phone(name, loc, s=1.0):
    root = empty(name, V(loc)); root.rotation_mode = "XYZ"
    rbox(name + "_body", (0.7 * s, 0.1 * s, 1.3 * s), V(loc), M("phone_case", (30, 30, 36), 0.35), r=0.06 * s, parent=root)
    scr, _ = K.img_plane(name + "_scr", IMG("phone_app"), 0.6 * s, 1.15 * s, V(loc) + V((0, -0.06 * s, 0)), emit=1.0)
    keep_parent(scr, root)
    return root, scr


def paper(name, loc, s=1.0):
    root = empty(name, V(loc)); root.rotation_mode = "XYZ"
    o, _ = K.img_plane(name + "_p", IMG("test_a"), 1.0 * s, 1.28 * s, V(loc), emit=0.35); keep_parent(o, root)
    return root


def trophy(name, loc, s=1.0):
    root = empty(name, V(loc)); root.rotation_mode = "XYZ"; L = V(loc); gold = M("gold_trophy", (240, 186, 60), 0.22)
    rbox(name + "_base", (0.9 * s, 0.9 * s, 0.4 * s), L + V((0, 0, 0.2 * s)), M("wood_trophy", (60, 40, 30), 0.5), r=0.05, parent=root)
    prof = [(0.12, 0.4), (0.12, 0.9), (0.2, 1.0), (0.5, 1.2), (0.62, 1.6), (0.66, 2.0), (0.6, 2.02)]
    cup = K.lathe(name + "_cup", [(r * s, z * s) for r, z in prof], gold, loc=L, close_top=False); keep_parent(cup, root)
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.28 * s, minor_radius=0.06 * s, location=L + V((sx * 0.68 * s, 0, 1.65 * s)), rotation=(math.radians(90), 0, 0))
        h = bpy.context.object; h.name = name + "_handle"; h.data.materials.append(gold); keep_parent(h, root)
    return root


def gamepad(name, loc, s=1.0):
    root = empty(name, V(loc)); root.rotation_mode = "XYZ"; L = V(loc); dk = M("pad_dark", (34, 36, 44), 0.35)
    rbox(name + "_body", (1.2 * s, 0.45 * s, 0.6 * s), L, dk, r=0.2 * s, parent=root)
    for sx in (-1, 1): rbox(name + "_grip", (0.4 * s, 0.4 * s, 0.6 * s), L + V((sx * 0.5 * s, 0, -0.25 * s)), dk, r=0.18 * s, parent=root)
    for sx, c in ((-1, (40, 220, 255)), (1, (255, 80, 120))): rbox(name + "_btn", (0.18 * s, 0.1 * s, 0.18 * s), L + V((sx * 0.3 * s, -0.2 * s, 0.1 * s)), K.glow(f"pad_led{sx}", c, 4.0), r=0.06 * s, parent=root)
    return root


def heart(name, loc, s=1.0):
    root = empty(name, V(loc)); root.rotation_mode = "XYZ"; L = V(loc); m = K.glow("heart_red", (255, 50, 90), 3.0, base=(230, 40, 70))
    for sx in (-1, 1): keep_parent(_sphere(name + "_l", L + V((sx * 0.32 * s, 0, 0.2 * s)), 0.42 * s, m), root)
    c = rbox(name + "_tip", (0.62 * s, 0.4 * s, 0.62 * s), L + V((0, 0, -0.18 * s)), m, r=0.12 * s, parent=root); c.rotation_euler = (0, math.radians(45), 0)
    return root


def snacks(at):
    A = V(at)
    rbox("SN_Pizza", (2.2, 2.2, 0.25), A + V((0, -0.6, 0.12)), M("pizza_box", (196, 150, 100), 0.8), r=0.03)
    for i, (dx, dy) in enumerate(((0.6, 1.4), (-0.5, 1.6), (0.1, 2.3))): _cyl("SN_Can", A + V((dx, dy, 0.45)), 0.25, 0.9, M(f"can{i}", ((210, 40, 50), (40, 120, 210), (90, 190, 80))[i], 0.3))
    rbox("SN_Chips", (0.9, 0.4, 1.3), A + V((-0.7, 0.4, 0.65)), M("chips_bag", (250, 190, 40), 0.4), r=0.15)


def dinner(cx, cy, top):
    """Plates, a roast, salad, glasses on the kitchen table (centre cx, cy; table top z)."""
    plate = M("plate_white", (236, 234, 228), 0.3)
    for dx, dy in ((-1.3, 0), (1.3, 0), (0, 1.3)): _cyl("DN_Plate", (cx + dx, cy + dy, top + 0.05), 0.55, 0.08, plate)
    _cyl("DN_Tray", (cx, cy - 0.2, top + 0.06), 0.8, 0.1, M("silver_tray", (190, 194, 200), 0.3))
    _sphere("DN_Roast", (cx, cy - 0.2, top + 0.45), 0.55, M("roast", (170, 96, 40), 0.5), sc=(1.25, 0.95, 0.7))
    for sx in (-1, 1): _sphere("DN_Leg", (cx + sx * 0.55, cy - 0.55, top + 0.35), 0.2, M("roast", (170, 96, 40), 0.5), sc=(1, 1.6, 1))
    _cyl("DN_Bowl", (cx + 1.2, cy - 1.2, top + 0.2), 0.45, 0.4, M("bowl", (60, 90, 110), 0.4))
    _sphere("DN_Salad", (cx + 1.2, cy - 1.2, top + 0.45), 0.38, M("leaf_salad", (100, 170, 70), 0.8), sc=(1, 1, 0.5))
    for dx, dy in ((-1.6, 0.8), (1.6, 0.8)): _cyl("DN_Glass", (cx + dx, cy + dy, top + 0.4), 0.18, 0.8, K.glass("glass_cup", (220, 240, 255), 0.35))
    _cyl("DN_Candle", (cx - 0.9, cy - 1.2, top + 0.5), 0.12, 1.0, M("candle", (240, 230, 210), 0.6))
    _sphere("DN_Flame", (cx - 0.9, cy - 1.2, top + 1.1), 0.1, K.glow("flame", (255, 190, 90), 12.0), sc=(1, 1, 1.6))
    K.point_light("DN_CandleLt", (cx - 0.9, cy - 1.2, top + 1.6), (255, 180, 100), 60, 0.4)


# ================================================================== V004: CLASSROOM
# room x -16..16, y -8..18, h 12. Board on the front wall y=-8 (students face -Y, toward the board).
# Window wall x=-16 (Leo jumps out at y 6..12), door on the east wall x=16 near the front. Outside the window: lawn, trees.
CX0, CX1, CY0, CY1, CH = -16.0, 16.0, -8.0, 18.0, 12.0
WIN = (5.0, 12.0, 3.0, 9.5)          # on the west wall: y from..to, z from..to (the jump window)
CDOOR = (-5.5, -1.5, 0.0, 8.0)       # on the east wall: y from..to


def desk(name, x, y, mat_top, mat_leg):
    rbox(name, (3.6, 2.4, 0.25), V((x, y, 3.0)), mat_top, r=0.06)
    for dx in (-1.6, 1.6): rbox(name + "_leg", (0.2, 2.0, 2.9), V((x + dx, y, 1.45)), mat_leg, r=0.04)
    rbox(name + "_chair", (2.0, 1.8, 0.3), V((x, y + 2.3, 2.0)), M("wood_chair", (176, 112, 70), 0.6), r=0.08)
    rbox(name + "_back", (2.0, 0.25, 2.2), V((x, y + 3.1, 3.2)), M("wood_chair", (176, 112, 70), 0.6), r=0.08)
    for dx in (-0.8, 0.8): rbox(name + "_cleg", (0.18, 0.18, 1.9), V((x + dx, y + 2.3, 0.95)), M("pole_chair", (60, 64, 72), 0.4), r=0.04)
    return V((x, y + 2.3, 2.15))      # seat point (root of a sitting kid, facing -Y)


def classroom(at=(0, 0, 0)):
    R = {}
    wall = M("cls_wall", (96, 170, 214), 0.8); wall_lo = M("wood_wainscot", (156, 104, 62), 0.6)
    rbox("CL_Floor", (CX1 - CX0 + 1, CY1 - CY0 + 1, 0.4), V((0, (CY0 + CY1) / 2, -0.2)), M("plank_floor_cls", (180, 126, 80), 0.7), r=0)
    rbox("CL_Ceil", (CX1 - CX0 + 1, CY1 - CY0 + 1, 0.4), V((0, (CY0 + CY1) / 2, CH + 0.2)), M("cls_ceil", (232, 234, 238), 0.8), r=0)
    B.wall("CL_WallS", "x", CY0 - 0.2, 0.4, CX0 - 0.4, CX1 + 0.4, 0, CH, wall, [])
    B.wall("CL_WallN", "x", CY1 + 0.2, 0.4, CX0 - 0.4, CX1 + 0.4, 0, CH, wall, [])
    B.wall("CL_WallW", "y", CX0 - 0.2, 0.4, CY0, CY1, 0, CH, wall, [WIN, (-4.0, 1.0, 3.0, 9.5)])
    B.wall("CL_WallE", "y", CX1 + 0.2, 0.4, CY0, CY1, 0, CH, wall, [CDOOR])
    for nm, ax, fx, a0, a1 in (("S", "x", CY0 + 0.05, CX0, CX1), ("N", "x", CY1 - 0.05, CX0, CX1)):
        rbox("CL_Wains" + nm, (a1 - a0, 0.12, 3.0), V(((a0 + a1) / 2, fx, 1.5)), wall_lo, r=0)
    rbox("CL_WainsE", (0.12, CY1 - CY0, 3.0), V((CX1 - 0.05, (CY0 + CY1) / 2, 1.5)), wall_lo, r=0)
    # window frames (west wall): trim + breakable glass for the jump window
    tr = M("trim_cls", (214, 206, 190), 0.5)
    for (y0, y1, z0, z1) in (WIN, (-4.0, 1.0, 3.0, 9.5)):
        rbox("CL_WinSill", (1.0, y1 - y0 + 0.8, 0.3), V((CX0 + 0.3, (y0 + y1) / 2, z0 - 0.15)), tr, r=0.04)
        rbox("CL_WinHead", (0.6, y1 - y0 + 0.8, 0.35), V((CX0, (y0 + y1) / 2, z1 + 0.17)), tr, r=0.04)
        for y in (y0 - 0.2, y1 + 0.2): rbox("CL_WinJamb", (0.6, 0.4, z1 - z0), V((CX0, y, (z0 + z1) / 2)), tr, r=0.04)
    R["glass"] = rbox("CL_WinGlass", (0.06, WIN[1] - WIN[0], WIN[3] - WIN[2]), V((CX0 - 0.1, (WIN[0] + WIN[1]) / 2, (WIN[2] + WIN[3]) / 2)), K.glass("glass_cls", (170, 210, 235), 0.22), r=0)
    rbox("CL_WinGlass2", (0.06, 5.0, 6.5), V((CX0 - 0.1, -1.5, 6.25)), K.glass("glass_cls", (170, 210, 235), 0.22), r=0)
    # board, teacher desk, clock, posters, door
    rbox("CL_BoardFrame", (17.0, 0.3, 7.4), V((0, CY0 + 0.15, 6.6)), M("wood_board", (90, 62, 42), 0.6), r=0.06)
    R["board"], _ = K.img_plane("CL_Board", IMG("board_test"), 16.0, 7.0, V((0, CY0 + 0.35, 6.6)), rot=(math.radians(90), 0, math.radians(180)), emit=0.5)   # faces +Y: readable from the class
    rbox("CL_TDesk", (6.0, 2.6, 3.2), V((-6.0, -4.6, 1.6)), M("wood_tdesk", (84, 56, 40), 0.6), r=0.08)
    _cyl("CL_Clock", (9.6, CY0 + 0.25, 10.4), 0.8, 0.15, M("clock_face", (236, 232, 220), 0.5), rot=(math.radians(90), 0, 0))
    piv = empty("CL_DoorPivot", V((CX1 + 0.05, CDOOR[0] + 0.1, 0))); piv.rotation_mode = "XYZ"; R["door_pivot"] = piv
    rbox("CL_Door", (0.25, CDOOR[1] - CDOOR[0] - 0.24, 7.7), V((CX1 + 0.05, (CDOOR[0] + CDOOR[1]) / 2, 3.94)), M("cls_door", (60, 74, 96), 0.5), r=0.05, parent=piv)
    rbox("CL_DoorWin", (0.3, 1.4, 2.0), V((CX1 + 0.05, (CDOOR[0] + CDOOR[1]) / 2, 5.6)), M("cls_doorwin", (30, 36, 44), 0.2), r=0.03, parent=piv)
    rbox("CL_DoorKnob", (0.5, 0.3, 0.3), V((CX1 - 0.15, CDOOR[1] - 0.6, 3.6)), M("brass", (230, 190, 80), 0.3), r=0.1, parent=piv)
    # desks: 3 rows x 3 cols, students face -Y
    top = M("wood_desk_cls", (196, 138, 84), 0.6); leg = M("pole_desk", (60, 64, 72), 0.4)
    R["seats"] = {}
    for j, y in enumerate((0.5, 6.5, 12.5)):
        for i, x in enumerate((-9.5, -1.0, 7.5)):
            R["seats"][(i, j)] = desk(f"CL_Desk{i}{j}", x, y, top, leg)
    for x in (-8, 8):
        rbox("CL_Lamp", (8.0, 1.2, 0.2), V((x, 5, CH - 0.15)), K.glow("cls_lampglow", (255, 236, 200), 3.0), r=0.04)
        K.point_light("CL_Fill", V((x, 4, CH - 2)), (255, 236, 210), 2800, 3.0)
    K.point_light("CL_FaceFill", V((0, -2, 7)), (255, 236, 215), 1500, 3.0)
    K.point_light("CL_Fill2", V((0, 14, CH - 2)), (255, 236, 210), 2200, 3.0)
    rbox("CL_Neon", (0.12, CY1 - CY0 - 2, 0.12), V((CX1 - 0.2, (CY0 + CY1) / 2, 9.8)), K.glow("neon_warm", (255, 170, 80), 8.0), r=0.03)
    # outside the windows: lawn, trees, a hedge, sky
    rbox("CL_Lawn", (400, 400, 1), V((-200, 5, -0.6)), M("lawn", (92, 160, 72), 0.9), r=0)
    rbox("CL_OutWall", (0.6, 60, CH + 6), V((CX0 - 0.7, 5, (CH + 6) / 2 - 3)), M("brick_school", (150, 74, 58), 0.85), r=0)   # brick face outside
    trees = [B.tree_proto("round"), B.tree_proto("pine")]; bush = B.bush_proto()
    for t in trees + [bush]: t.hide_render = True; t.hide_viewport = True
    r = random.Random(4)
    for k in range(10): B.place(trees[k % 2], V((-40 - r.uniform(0, 40), -30 + k * 8 + r.uniform(-2, 2), 0)), rz=r.uniform(0, 6), s=r.uniform(1.0, 1.4))
    for k in range(6): B.place(bush, V((-22, -4 + k * 4, 0)), rz=r.uniform(0, 6), s=0.9)
    R["marks"] = dict(teacher=V((2.0, -5.2, 0)), out_land=V((-24, 9, 0)), door_in=V((13.4, -3.5, 0)))
    return R


def bricks_fix():
    """The classroom's outer brick face must not show inside: it sits behind the west wall, punched by both windows."""
    o = bpy.data.objects.get("CL_OutWall")
    if not o: return
    for (y0, y1, z0, z1) in (WIN, (-4.0, 1.0, 3.0, 9.5)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(CX0 - 0.7, (y0 + y1) / 2, (z0 + z1) / 2)); c = bpy.context.object
        c.scale = (2, y1 - y0, z1 - z0); md = o.modifiers.new("hole", "BOOLEAN"); md.object = c; md.operation = "DIFFERENCE"
        c.hide_render = True; c.hide_viewport = True


# ================================================================== V004: TYLER'S GAMING NOOK (a mini set far from the class)
def nook(at):
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z)); R = {}
    rbox("NK_Floor", (24, 20, 0.4), P(0, 4, -0.2), M("plank_floor_nk", (156, 108, 72), 0.7), r=0)
    rbox("NK_WallN", (24, 0.4, 12), P(0, 10, 6), M("nk_wall", (116, 84, 196), 0.8), r=0)
    rbox("NK_WallW", (0.4, 20, 12), P(-10, 4, 6), M("nk_wall", (116, 84, 196), 0.8), r=0)
    rbox("NK_Desk", (9, 3.2, 0.3), P(0, 7.6, 3.2), M("wood_nkdesk", (40, 30, 28), 0.5), r=0.06)
    for dx in (-4, 4): rbox("NK_DeskLeg", (0.3, 2.8, 3.1), P(dx, 7.6, 1.55), M("pole_nk", (30, 30, 34), 0.4), r=0.04)
    rbox("NK_Mon", (6.6, 0.3, 3.8), P(0, 8.6, 5.9), M("tv_nk", (20, 20, 24), 0.3), r=0.1)
    scr, _ = K.img_plane("NK_Screen", IMG("game_tv"), 6.2, 3.45, P(0, 8.43, 5.9), emit=1.4); R["screen"] = scr
    rbox("NK_RGB", (9, 0.12, 0.12), P(0, 9.2, 3.4), K.glow("neon_pink", (255, 60, 200), 12.0), r=0.03)
    rbox("NK_RGB2", (0.12, 0.12, 8), P(-9.7, 9.6, 6), K.glow("neon_teal", (40, 220, 255), 10.0), r=0.03)
    chair = M("chair_gamer", (200, 40, 50), 0.4)
    rbox("NK_ChairSeat", (2.6, 2.4, 0.5), P(0, 3.4, 2.0), chair, r=0.2)
    rbox("NK_ChairBack", (2.6, 0.5, 4.6), P(0, 2.2, 4.4), chair, r=0.3)
    rbox("NK_ChairPost", (0.35, 0.35, 1.8), P(0, 3.4, 0.9), M("pole_nk", (30, 30, 34), 0.4), r=0.05)
    for x in (-6, 6): K.point_light("NK_Lt", P(x, 2, 9), (230, 210, 255), 1600, 2.0)
    K.point_light("NK_Scr", P(0, 6.5, 6), (120, 180, 255), 500, 2.0)
    R["seat"] = P(0, 3.6, 2.25)
    return R


# ================================================================== V004: BASEMENT (mini set) — the real dad, tied up
def basement(at):
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z))
    con = M("concrete_base", (70, 72, 76), 0.85)
    rbox("BS_Floor", (22, 22, 0.4), P(0, 4, -0.2), con, r=0)
    for nm, s, l in (("N", (22, 0.4, 12), (0, 15, 6)), ("W", (0.4, 22, 12), (-11, 4, 6)), ("E", (0.4, 22, 12), (11, 4, 6))):
        rbox("BS_Wall" + nm, s, P(*l), M("stone_base", (66, 64, 62), 0.9), r=0)
    rbox("BS_Ceil", (22, 22, 0.4), P(0, 4, 12.2), M("wood_beams", (60, 44, 34), 0.7), r=0)
    for x in (-6, 0, 6): rbox("BS_Beam", (0.8, 22, 0.8), P(x, 4, 11.6), M("wood_beams", (60, 44, 34), 0.7), r=0.05)
    for k, (x, y) in enumerate(((-8, 12), (-6, 12.2), (7.5, 11.5))):
        rbox("BS_Box", (2.4, 2.4, 2.2 + k * 0.4), P(x, y, 1.1 + k * 0.2), M("cardboard", (150, 112, 70), 0.85), r=0.08)
    rbox("BS_Pipe", (22, 0.4, 0.4), P(0, 14.4, 9.5), M("pole_pipe", (110, 100, 90), 0.4), r=0.15)
    # the bare bulb that swings
    piv = empty("BS_BulbPivot", P(0, 6, 12)); piv.rotation_mode = "XYZ"
    rbox("BS_Cord", (0.06, 0.06, 2.6), P(0, 6, 10.7), M("pole_cord", (30, 30, 30), 0.5), r=0.01, parent=piv)
    b = _sphere("BS_Bulb", P(0, 6, 9.2), 0.35, K.glow("bulb_glow", (255, 210, 140), 30.0)); keep_parent(b, piv)
    lt = K.point_light("BS_BulbLt", P(0, 6, 8.8), (255, 210, 150), 2600, 0.3); keep_parent(lt, piv)
    rbox("BS_Rope", (0.5, 0.5, 6), P(0, 11.5, 3), M("rope", (190, 160, 110), 0.9), r=0.2)   # the post he's tied to
    return dict(piv=piv, dad=P(0, 11.0, 0))


# ================================================================== V004: MACHINE HALL (lab mini set): the giant clone-control machine
def machine_hall(at):
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z)); R = {}
    floor = M("concrete_hall", (116, 122, 138), 0.35); wall = M("hall_wall", (64, 96, 150), 0.75)
    rbox("MH_Floor", (110, 90, 0.4), P(0, 15, -0.2), floor, r=0)
    rbox("MH_WallN", (110, 0.4, 40), P(0, 60, 20), wall, r=0)
    for s in (-1, 1): rbox("MH_WallSide", (0.4, 90, 40), P(s * 55, 15, 20), wall, r=0)
    rbox("MH_WallS", (110, 0.4, 40), P(0, -30, 20), wall, r=0)
    rbox("MH_Ceil", (110, 90, 0.4), P(0, 15, 40), M("hall_ceil", (44, 56, 80), 0.8), r=0)
    red = K.glow("neon_red", (255, 40, 50), 14.0); R["red"] = red
    metal = M("pole_machine", (80, 86, 96), 0.3); dark = M("machine_dark", (26, 28, 34), 0.45)
    # the core: a tall cylinder with red rings, a dome, cables to the walls
    MX, MY = 0.0, 34.0
    _cyl("MH_Base", P(MX, MY, 1.5), 12, 3, metal)
    _cyl("MH_Core", P(MX, MY, 17), 8, 28, dark)
    for k in range(6): _cyl("MH_Ring", P(MX, MY, 5 + k * 4.6), 8.15, 0.6, red)
    _sphere("MH_Dome", P(MX, MY, 31), 8.2, metal, sc=(1, 1, 0.5))
    _sphere("MH_Eye", P(MX, MY - 7.2, 22), 2.2, red, sc=(1, 0.5, 1))
    for k, (x, z) in enumerate(((-30, 30), (30, 28), (-40, 12), (40, 14), (-20, 36), (20, 36))):
        p0 = P(MX + (6 if x > 0 else -6), MY, z); p1 = P(x, MY + 6, z + 2); mid = (p0 + p1) / 2; d = (p1 - p0)
        c = _cyl("MH_Cable", mid, 0.6, d.length, M("cable", (24, 24, 28), 0.5))
        c.rotation_mode = "QUATERNION"; c.rotation_quaternion = d.to_track_quat("Z", "Y")
    # a big screen with the world under control
    scr, _ = K.img_plane("MH_Screen", IMG("machine_scr"), 24, 13.5, P(-30, 59.6, 18), emit=1.4); R["screen"] = scr
    scr2, _ = K.img_plane("MH_Screen2", IMG("machine_scr"), 24, 13.5, P(30, 59.6, 18), emit=1.4); R["screen2"] = scr2
    # console with the BUTTON (left front of the machine) and the red SWITCH lever on a pedestal (right front)
    rbox("MH_Console", (7, 3.2, 3.4), P(-9, MY - 12, 1.7), dark, r=0.15)
    rbox("MH_ConsoleTop", (7.4, 3.6, 0.3), P(-9, MY - 12.2, 3.5), metal, r=0.08)
    R["button"] = _cyl("MH_Button", P(-9, MY - 12.6, 3.8), 0.7, 0.5, K.glow("btn_red", (255, 40, 50), 6.0))
    R["button_at"] = P(-9, MY - 12.6, 4.0)
    rbox("MH_Pedestal", (3.0, 3.0, 4.0), P(9, MY - 11, 2.0), dark, r=0.15)
    rbox("MH_PedTop", (3.4, 3.4, 0.3), P(9, MY - 11, 4.1), metal, r=0.08)
    rbox("MH_SwitchStripe", (3.1, 3.1, 0.4), P(9, MY - 11, 3.2), K.glow("neon_yellow", (255, 210, 40), 6.0), r=0.05)
    piv = empty("MH_LeverPivot", P(9, MY - 11, 4.3)); piv.rotation_mode = "XYZ"; R["lever"] = piv
    rbox("MH_LeverArm", (0.35, 0.35, 3.4), P(9, MY - 11, 6.0), metal, r=0.1, parent=piv)
    keep_parent(_sphere("MH_LeverKnob", P(9, MY - 11, 7.8), 0.7, K.glow("btn_red2", (255, 40, 50), 5.0)), piv)
    R["switch_at"] = P(9, MY - 11, 7.8)
    for x in (-24, 24):
        for y in (0, 30): K.point_light("MH_Fill", P(x, y, 30), (220, 230, 255), 14000, 4.0)
    K.point_light("MH_Red", P(0, MY - 14, 12), (255, 60, 60), 4000, 4.0)
    K.point_light("MH_Face", P(0, 8, 10), (255, 236, 215), 7000, 4.0)
    K.point_light("MH_Face2", P(0, 18, 9), (255, 236, 215), 5000, 4.0)
    for x in range(-48, 49, 12): rbox("MH_Strip", (0.15, 0.15, 30), P(x, 59.7, 15), K.glow("neon_teal", (40, 220, 255), 10.0), r=0.03)
    R["marks"] = dict(machine=P(MX, MY), doc=P(-4, MY - 13.5, 0), heroes=P(2, 12, 0), center=P(0, 14, 0), switch_stand=P(9, MY - 13.6, 0),
                      button_stand=P(-9, MY - 14.6, 0), door=P(0, -24, 0))
    return R


# ================================================================== V004: CAGE (street)
def cage(name, at, w=8.0, d=6.0, h=7.0):
    A = V(at); bar = M("pole_cage", (90, 96, 106), 0.3); R = {}
    rbox(name + "_floor", (w, d, 0.3), A + V((0, 0, 0.15)), M("cage_floor", (50, 54, 60), 0.5), r=0.04)
    rbox(name + "_roof", (w, d, 0.3), A + V((0, 0, h)), bar, r=0.04)
    for x in [i * 1.0 - w / 2 for i in range(int(w) + 1)]:
        rbox(name + "_barB", (0.14, 0.14, h), A + V((x, d / 2, h / 2)), bar, r=0.03)
    for y in [i * 1.0 - d / 2 for i in range(1, int(d))]:
        for s in (-1, 1): rbox(name + "_barS", (0.14, 0.14, h), A + V((s * w / 2, y, h / 2)), bar, r=0.03)
    piv = empty(name + "_doorPiv", A + V((-w / 2, -d / 2, 0))); piv.rotation_mode = "XYZ"; R["door"] = piv
    for x in [i * 1.0 - w / 2 for i in range(int(w) + 1)]:
        rbox(name + "_barF", (0.14, 0.14, h), A + V((x, -d / 2, h / 2)), bar, r=0.03, parent=piv)
    rbox(name + "_rail", (w, 0.2, 0.3), A + V((0, -d / 2, h * 0.5)), bar, r=0.04, parent=piv)
    rbox(name + "_lock", (0.6, 0.4, 0.8), A + V((w / 2 - 0.3, -d / 2 - 0.2, h * 0.5)), K.glow("btn_red", (255, 40, 50), 6.0), r=0.1, parent=piv)
    R["in"] = A
    return R


# ================================================================== V004: small props
def notebook(name, loc, s=1.0):
    root = empty(name, V(loc)); root.rotation_mode = "XYZ"; L = V(loc)
    rbox(name + "_b", (1.6 * s, 1.1 * s, 0.08 * s), L, M("plate_white", (236, 234, 228), 0.3), r=0.02, parent=root)
    rbox(name + "_l", (1.2 * s, 0.05 * s, 0.1 * s), L + V((0, 0, 0.05)), M("ink_blue", (40, 60, 160), 0.5), r=0.01, parent=root)
    return root


def pencil(name, loc, s=1.0):
    root = empty(name, V(loc)); root.rotation_mode = "XYZ"; L = V(loc)
    rbox(name + "_b", (0.16 * s, 0.16 * s, 1.5 * s), L, M("pencil_y", (250, 196, 40), 0.5), r=0.04, parent=root)
    rbox(name + "_t", (0.12 * s, 0.12 * s, 0.25 * s), L + V((0, 0, -0.85 * s)), M("wood_tip", (230, 190, 140), 0.6), r=0.04, parent=root)
    rbox(name + "_e", (0.17 * s, 0.17 * s, 0.22 * s), L + V((0, 0, 0.82 * s)), M("eraser", (240, 120, 140), 0.6), r=0.05, parent=root)
    return root


def cap(name, loc, s=1.0):
    root = empty(name, V(loc)); root.rotation_mode = "XYZ"; L = V(loc)
    rbox(name + "_top", (1.5 * s, 1.4 * s, 0.5 * s), L, M("guard_cap", (28, 36, 70), 0.5), r=0.2 * s, parent=root)
    rbox(name + "_brim", (1.2 * s, 0.6 * s, 0.08 * s), L + V((0, -0.9 * s, -0.2 * s)), M("black", (24, 24, 28), 0.4), r=0.04, parent=root)
    return root


def door_panel(name, loc, yaw_deg, w=3.0, h=7.4, col=(70, 52, 40)):
    """A free door on a hinge empty (the hinge at the door's -X edge in its own frame). Returns the pivot."""
    L = V(loc); piv = empty(name + "_piv", L); piv.rotation_mode = "XYZ"
    d = rbox(name, (w - 0.12, 0.25, h - 0.08), L + V((w / 2, 0, h / 2 + 0.06)), M("wood_door_" + name, col, 0.5), r=0.05, parent=piv)
    rbox(name + "_knob", (0.3, 0.5, 0.3), L + V((w - 0.4, 0, h * 0.48)), M("brass", (230, 190, 80), 0.3), r=0.1, parent=piv)
    piv.rotation_euler = (0, 0, math.radians(yaw_deg))
    return piv


# ================================================================== V005: TYLER'S NOOK with a door (mom walks in)
def nook2(at):
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z)); R = {}
    wl = M("nk_wall", (126, 96, 210), 0.8)
    rbox("NK_Floor", (24, 20, 0.4), P(0, 4, -0.2), M("plank_floor_nk", (170, 118, 78), 0.7), r=0)
    rbox("NK_WallN", (24, 0.4, 12), P(0, 10, 6), wl, r=0)
    B.wall("NK_WallW", "y", -10, 0.4, -6, 14, 0, 12, wl, [(-2.2, 1.0, 0, 7.6)], at=A)
    rbox("NK_Hall", (0.4, 10, 12), P(-15, -1, 6), M("nk_hall", (236, 200, 120), 0.8), r=0)       # the lit hallway behind the door
    rbox("NK_HallF", (6, 10, 0.4), P(-12.5, -1, -0.19), M("plank_floor_nk", (170, 118, 78), 0.7), r=0)
    K.point_light("NK_HallLt", P(-13, -0.6, 8), (255, 230, 190), 900, 2.0)
    tr = M("trim_nk", (246, 242, 232), 0.5)
    rbox("NK_DoorHead", (0.5, 4.0, 0.4), P(-10, -0.6, 7.8), tr, r=0.04)
    for y in (-2.4, 1.2): rbox("NK_DoorJamb", (0.5, 0.4, 7.8), P(-10, y, 3.9), tr, r=0.04)
    R["door"] = door_panel("NK_Door", P(-10.0, -2.2, 0), 90, w=3.2, h=7.6, col=(190, 120, 70))
    rbox("NK_Desk", (9, 3.2, 0.3), P(0, 7.6, 3.2), M("wood_nkdesk", (90, 60, 44), 0.5), r=0.06)
    for dx in (-4, 4): rbox("NK_DeskLeg", (0.3, 2.8, 3.1), P(dx, 7.6, 1.55), M("pole_nk", (30, 30, 34), 0.4), r=0.04)
    rbox("NK_Mon", (6.6, 0.3, 3.8), P(0, 8.6, 5.9), M("tv_nk", (20, 20, 24), 0.3), r=0.1)
    scr, _ = K.img_plane("NK_Screen", IMG("game_tv"), 6.2, 3.45, P(0, 8.43, 5.9), emit=1.4); R["screen"] = scr
    rbox("NK_RGB", (9, 0.12, 0.12), P(0, 9.2, 3.4), K.glow("neon_pink", (255, 60, 200), 12.0), r=0.03)
    chair = M("chair_gamer", (200, 40, 50), 0.4)
    rbox("NK_ChairSeat", (2.6, 2.4, 0.5), P(0, 3.4, 2.0), chair, r=0.2)
    rbox("NK_ChairBack", (2.6, 0.5, 4.6), P(0, 2.2, 4.4), chair, r=0.3)
    rbox("NK_ChairPost", (0.35, 0.35, 1.8), P(0, 3.4, 0.9), M("pole_nk", (30, 30, 34), 0.4), r=0.05)
    rbox("NK_Poster", (0.1, 3.0, 4.0), P(-9.75, 6.0, 7.0), M("poster_nk", (60, 200, 230), 0.5), r=0.02)
    for x in (-6, 6): K.point_light("NK_Lt", P(x, 2, 9), (240, 225, 255), 2200, 2.0)
    K.point_light("NK_Scr", P(0, 6.5, 6), (120, 180, 255), 500, 2.0)
    R["seat"] = P(0, 3.6, 2.25); R["mom_in"] = P(-9.0, -0.6, 0); R["mom_out"] = P(-13.0, -0.6, 0)
    return R


# ================================================================== V005: EYE CLINIC — office (y -10..12) + secret room behind the bookcase (y 12..48)
OX, OY0, OY1, OH = 14.0, -10.0, 12.0, 12.0
SX, SY1, SH = 24.0, 48.0, 18.0


def glasses_prop(name, loc, frame_mat, lens_mat, s=1.0, crack=False):
    """Loose glasses (on a pedestal, in a hand): two rims + bridge + temples + lenses, along X, facing -Y."""
    root = empty(name, V(loc)); root.rotation_mode = "XYZ"; L = V(loc)
    for sx in (-1, 1):
        c = L + V((sx * 0.34 * s, 0, 0))
        for dz in (-0.21, 0.21): rbox(name + "_rim", (0.62 * s, 0.06 * s, 0.06 * s), c + V((0, 0, dz * s)), frame_mat, r=0.02, parent=root)
        for dx in (-0.3, 0.3): rbox(name + "_rim", (0.06 * s, 0.06 * s, 0.46 * s), c + V((dx * s, 0, 0)), frame_mat, r=0.02, parent=root)
        rbox(name + "_lens", (0.56 * s, 0.02 * s, 0.38 * s), c, lens_mat, r=0.01, parent=root)
        rbox(name + "_temple", (0.05 * s, 0.6 * s, 0.06 * s), L + V((sx * 0.64 * s, 0.3 * s, 0.17 * s)), frame_mat, r=0.01, parent=root)
    rbox(name + "_bridge", (0.12 * s, 0.06 * s, 0.06 * s), L + V((0, 0, 0.08 * s)), frame_mat, r=0.02, parent=root)
    if crack:
        w = M("crack_white", (250, 250, 255), 0.2)
        for ang, dx in ((35, -0.3), (-50, -0.22), (20, 0.25)):
            rbox(name + "_crack", (0.03 * s, 0.03 * s, 0.24 * s), L + V((dx * s, -0.02 * s, 0)), w, r=0.005, parent=root, rot=(0, math.radians(ang), 0))
    return root


def clinic(at=(0, 0, 0), lens_mat=None, frame_mat=None):
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z)); R = {}
    wall = M("clinic_wall", (150, 214, 204), 0.8); ceil = M("clinic_ceil", (240, 242, 244), 0.8)
    floor = M("plank_floor_clinic", (196, 150, 104), 0.7)
    rbox("CN_Floor", (2 * OX + 1, OY1 - OY0 + 1, 0.4), P(0, (OY0 + OY1) / 2, -0.2), floor, r=0)
    rbox("CN_Ceil", (2 * OX + 1, OY1 - OY0 + 1, 0.4), P(0, (OY0 + OY1) / 2, OH + 0.2), ceil, r=0)
    B.wall("CN_WallS", "x", OY0 - 0.2, 0.4, -OX - 0.4, OX + 0.4, 0, OH, wall, [(-1.8, 1.8, 0, 8.0), (-11, -5, 3.0, 8.5), (5, 11, 3.0, 8.5)], at=A)
    B.wall("CN_WallN", "x", OY1 + 0.2, 0.4, -OX - 0.4, OX + 0.4, 0, OH, wall, [(-1.6, 1.6, 0, 7.6)], at=A)
    for s in (-1, 1): rbox("CN_WallSide", (0.4, OY1 - OY0, OH), P(s * (OX + 0.2), (OY0 + OY1) / 2, OH / 2), wall, r=0)
    for s_ in (-1, 1): rbox("CN_Wains", (OX - 1.8, 0.12, 2.6), P(s_ * (OX + 1.8) / 2, OY1 - 0.05, 1.3), M("wood_wains_cn", (120, 170, 196), 0.6), r=0)   # no wainscot across the secret door
    for x in (-7, 7):
        rbox("CN_Lamp", (6.0, 1.2, 0.2), P(x, 1, OH - 0.15), K.glow("cls_lampglow", (255, 240, 210), 3.0), r=0.04)
        K.point_light("CN_Fill", P(x, 0, OH - 2), (255, 240, 220), 3200, 3.0)
    K.point_light("CN_FaceFill", P(0, -6, 7), (255, 236, 215), 1800, 3.0)
    # the doctor's desk, his chair, a patient stool, the eye chart (west wall), glasses on shelves (east wall)
    wd = M("wood_desk_cn", (120, 76, 48), 0.55)
    rbox("CN_Desk", (8.0, 3.0, 0.3), P(0, 5.0, 3.2), wd, r=0.06)
    rbox("CN_DeskFront", (8.0, 0.3, 3.1), P(0, 3.6, 1.55), wd, r=0.04)
    for x in (-3.8, 3.8): rbox("CN_DeskSide", (0.3, 3.0, 3.1), P(x, 5.0, 1.55), wd, r=0.04)
    rbox("CN_DocChair", (2.2, 2.0, 0.4), P(0, 8.0, 2.0), M("chair_doc", (40, 90, 160), 0.4), r=0.15)
    rbox("CN_DocChairB", (2.2, 0.4, 3.0), P(0, 9.1, 3.6), M("chair_doc", (40, 90, 160), 0.4), r=0.2)
    rbox("CN_DocChairP", (0.3, 0.3, 1.8), P(0, 8.0, 0.9), M("pole_cn", (60, 64, 72), 0.4), r=0.05)
    R["stool_seat"] = P(-5.0, -1.0, 2.2)
    _cyl("CN_Stool", P(-5.0, -1.0, 2.0), 1.0, 0.4, M("stool_red", (220, 70, 70), 0.4)); _cyl("CN_StoolP", P(-5.0, -1.0, 1.0), 0.2, 2.0, M("pole_cn", (60, 64, 72), 0.4))
    K.img_plane("CN_Chart", IMG("eyechart"), 3.6, 5.4, P(-OX + 0.25, -2.0, 6.0), rot=(math.radians(90), 0, math.radians(90)), emit=0.35)
    sh = M("wood_shelf_cn", (230, 230, 232), 0.5)
    for z in (4.0, 6.0, 8.0):
        rbox("CN_Shelf", (1.0, 7.0, 0.2), P(OX - 0.7, 2.0, z), sh, r=0.03)
        for k in range(5):
            g = glasses_prop(f"CN_Disp{z}{k}", P(OX - 0.7, -0.8 + k * 1.4, z + 0.32), frame_mat or M("frame_disp", (30, 30, 36), 0.3),
                             K.glass("glass_disp", (170, 220, 255), 0.3), s=0.9)
            g.rotation_euler = (0, 0, math.radians(90))
    # the bookcase on the north wall; its middle part is the secret door (swings into the secret room)
    bk = M("wood_bookcase", (110, 70, 44), 0.6)
    rbox("CN_BookL", (3.6, 1.2, 9.0), P(-3.4, OY1 - 0.6, 4.5), bk, r=0.04); rbox("CN_BookR", (3.6, 1.2, 9.0), P(3.4, OY1 - 0.6, 4.5), bk, r=0.04)
    rbox("CN_BookTop", (10.4, 1.3, 1.4), P(0, OY1 - 0.6, 8.3), bk, r=0.04)
    piv = empty("CN_SecretPiv", P(-1.6, OY1 - 0.1, 0)); piv.rotation_mode = "XYZ"; R["secret"] = piv
    rbox("CN_SecretPanel", (3.2, 1.0, 7.6), P(0, OY1 - 0.6, 3.8), bk, r=0.04, parent=piv)
    r = random.Random(3); cols = [(200, 60, 60), (60, 120, 200), (240, 190, 60), (70, 160, 90), (150, 90, 190), (236, 236, 230)]
    for (x0, x1, par) in ((-5.0, -1.8, None), (1.8, 5.0, None), (-1.4, 1.4, piv)):
        for z in (1.2, 3.4, 5.6):
            rbox("CN_Plank", (x1 - x0, 1.0, 0.15), P((x0 + x1) / 2, OY1 - 1.15, z - 0.1), bk, r=0.02, parent=par)
            x = x0 + 0.1
            while x < x1 - 0.35:
                w = r.uniform(0.25, 0.45); h = r.uniform(1.2, 1.8)
                rbox("CN_Book", (w, 0.8, h), P(x + w / 2, OY1 - 1.2, z + h / 2), M(f"book{cols[r.randrange(6)]}", cols[r.randrange(6)], 0.6), r=0.03, parent=par); x += w + 0.05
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
    R["marks"] = dict(entrance=P(0, OY0 - 2.0), outside=P(0, OY0 - 30), desk_front=P(0, 1.0), behind_desk=P(0, 9.6), stool=P(-5.0, -1.0),
                      secret_in=P(0, OY1 + 3.0))
    # ---------------- the secret room
    sw = M("secret_wall", (104, 84, 186), 0.75)
    rbox("SR_Floor", (2 * SX + 1, SY1 - OY1 + 1, 0.4), P(0, (OY1 + SY1) / 2, -0.2), M("concrete_secret", (120, 122, 142), 0.4), r=0)
    rbox("SR_Ceil", (2 * SX + 1, SY1 - OY1 + 1, 0.4), P(0, (OY1 + SY1) / 2, SH + 0.2), M("secret_ceil", (200, 204, 220), 0.8), r=0)
    rbox("SR_WallN", (2 * SX, 0.4, SH), P(0, SY1 + 0.2, SH / 2), sw, r=0)
    B.wall("SR_WallS", "x", OY1 + 0.6, 0.4, -SX, SX, 0, SH, sw, [(-1.6, 1.6, 0, 7.6)], at=A)
    for s in (-1, 1): rbox("SR_WallSide", (0.4, SY1 - OY1, SH), P(s * (SX + 0.2), (OY1 + SY1) / 2, SH / 2), sw, r=0)
    # hundreds of screens: the north wall + both side walls, little futures; Nick's one is the black NO DATA in the middle row
    sv = []; k = 0
    for row in range(5):
        for col in range(9):
            x = -19.2 + col * 4.8; z = 2.8 + row * 3.0
            nm = "nodata" if (row, col) == (1, 4) else f"fut{(row * 5 + col * 7) % 12}"
            o, _ = K.img_plane(f"SR_Scr{row}{col}", IMG(nm), 4.4, 2.5, P(x, SY1 - 0.1, z), emit=1.3); sv.append(o)
            if nm == "nodata": R["nodata"] = o; R["nodata_at"] = P(x, SY1 - 0.1, z)
    for s in (-1, 1):
        for row in range(5):
            for col in range(6):
                y = 18 + col * 4.8; z = 2.8 + row * 3.0
                o, _ = K.img_plane(f"SR_ScrS{s}{row}{col}", IMG(f"fut{(row * 3 + col * 5 + (s > 0)) % 12}"), 4.4, 2.5, P(s * (SX - 0.1), y, z),
                                   rot=(math.radians(90), 0, math.radians(-90 * s)), emit=1.3); sv.append(o)
    R["screens"] = sv
    for x in range(-22, 23, 11): rbox("SR_Strip", (0.15, 0.15, SH - 1), P(x + 0.3, SY1 - 0.15, SH / 2), K.glow("neon_teal", (40, 220, 255), 8.0), r=0.03)
    # the future machine (right): a core with rings in the lens colour, a screen, the console with the big red BUTTON
    metal = M("pole_machine", (96, 104, 118), 0.3); dark = M("machine_dark", (40, 44, 56), 0.45)
    ring = lens_mat or K.glow("neon_lensring", (60, 230, 255), 9.0)
    MX, MY = 13.0, 36.0
    _cyl("SR_MBase", P(MX, MY, 0.8), 5.0, 1.6, metal)
    _cyl("SR_MCore", P(MX, MY, 8.0), 3.6, 13.0, dark)
    R["rings"] = [_cyl("SR_MRing", P(MX, MY, 3.0 + k * 2.4), 3.72, 0.4, ring) for k in range(5)]
    _sphere("SR_MDome", P(MX, MY, 14.4), 3.7, metal, sc=(1, 1, 0.55))
    _sphere("SR_MEye", P(MX, MY - 3.4, 10.0), 1.3, ring, sc=(1, 0.45, 1))
    ms, _ = K.img_plane("SR_MScreen", IMG("machine_scr"), 6.4, 3.6, P(MX, MY - 3.7, 6.0), emit=1.3); R["mscreen"] = ms
    rbox("SR_Console", (5, 2.6, 3.0), P(MX - 3.0, MY - 9.0, 1.5), dark, r=0.15)
    rbox("SR_ConsoleTop", (5.4, 3.0, 0.3), P(MX - 3.0, MY - 9.2, 3.1), metal, r=0.08)
    R["button"] = _cyl("SR_Button", P(MX - 3.0, MY - 9.4, 3.45), 0.65, 0.45, K.glow("btn_red", (255, 40, 50), 6.0))
    R["button_stand"] = P(MX - 3.0, MY - 11.6, 0)
    R["machine"] = P(MX, MY, 0)
    # the pedestal with the ORIGINAL glasses under a glass dome (left)
    PX, PY = -9.0, 30.0
    rbox("SR_Ped", (2.6, 2.6, 3.6), P(PX, PY, 1.8), M("ped_white", (240, 240, 244), 0.4), r=0.12)
    rbox("SR_PedTop", (3.0, 3.0, 0.25), P(PX, PY, 3.7), M("gold_ped", (240, 196, 60), 0.3), r=0.05)
    R["dome"] = _sphere("SR_Dome", P(PX, PY, 3.8), 1.3, K.glass("glass_dome", (200, 235, 255), 0.18), sc=(1, 1, 1.1))
    lab_, _ = K.img_plane("SR_Label", IMG("original"), 2.6, 0.75, P(PX, PY - 1.33, 2.9), emit=0.5)
    R["ped_top"] = P(PX, PY, 4.25); R["ped_stand"] = P(PX + 0.4, PY - 3.0, 0)
    # a metal chair by the console (he smashes the machine with it)
    R["chair_at"] = P(MX - 8.0, MY - 9.0, 0)
    for x in (-8, 8):
        for y in (22, 38): K.point_light("SR_Fill", P(x, y, SH - 2), (235, 235, 255), 5200, 3.0)
    K.point_light("SR_Face", P(0, 20, 8), (255, 236, 215), 2600, 3.0)
    K.point_light("SR_Glow", P(-0.0, 14.5, 6), (90, 220, 255), 900, 2.0)
    return R


def metal_chair(name, loc):
    """A metal chair (seat 1.8, back, four legs) on an empty at the seat centre's floor point."""
    root = empty(name, V(loc)); root.rotation_mode = "XYZ"; L = V(loc); m = M("pole_chair_sr", (90, 96, 108), 0.35); s = M("chair_sr", (40, 120, 200), 0.4)
    rbox(name + "_seat", (1.8, 1.7, 0.25), L + V((0, 0, 2.0)), s, r=0.06, parent=root)
    rbox(name + "_back", (1.8, 0.2, 1.8), L + V((0, 0.8, 3.0)), s, r=0.06, parent=root)
    for dx in (-0.75, 0.75):
        for dy in (-0.7, 0.7): rbox(name + "_leg", (0.14, 0.14, 2.0), L + V((dx, dy, 1.0)), m, r=0.03, parent=root)
    return root


# ================================================================== V005: town props
def kiosk(at):
    A = V(at); P = lambda x, y, z=0.0: A + V((x, y, z)); R = {}
    w = M("kiosk_red", (220, 60, 70), 0.5); wt = M("kiosk_white", (246, 244, 238), 0.5)
    rbox("KI_Body", (7.0, 4.0, 3.4), P(0, 0, 1.7), w, r=0.1)
    rbox("KI_Counter", (7.4, 1.0, 0.3), P(0, -2.2, 3.5), wt, r=0.05)
    for x in (-3.3, 3.3): rbox("KI_Post", (0.4, 0.4, 4.2), P(x, -1.6, 5.6), wt, r=0.05)
    rbox("KI_Back", (7.0, 0.4, 4.2), P(0, 1.8, 5.6), w, r=0.05)
    rbox("KI_Roof", (8.0, 5.0, 0.5), P(0, 0, 7.9), wt, r=0.1)
    for k in range(7): rbox("KI_Stripe", (8.04, 0.7, 0.52), P(0, -2.1 + k * 0.7, 7.9), w if k % 2 else wt, r=0.08)
    K.img_plane("KI_Sign", IMG("lottery"), 7.0, 2.1, P(0, -2.6, 9.4), emit=0.6)
    rbox("KI_SignBack", (7.2, 0.2, 2.3), P(0, -2.4, 9.4), wt, r=0.04)
    r = random.Random(8)
    for i in range(6):
        for j in range(3):
            rbox("KI_Ticket", (0.8, 0.06, 0.5), P(-2.6 + i * 1.05, 1.55, 4.4 + j * 0.8),
                 M(f"ticket{i % 3}", ((250, 210, 60), (120, 210, 120), (110, 180, 250))[(i + j) % 3], 0.5), r=0.02)
    K.point_light("KI_Lt", P(0, -1.0, 7.0), (255, 236, 200), 600, 1.5)
    R["buyer"] = P(0.6, -4.6, 0.05); R["counter"] = P(0, -2.2, 3.7)
    return R


def stroller(name, at, col=(120, 190, 230)):
    A = V(at); root = empty(name, A); root.rotation_mode = "XYZ"; c = M(f"stroller{col}", col, 0.45); dk = M("pole_stroller", (40, 40, 46), 0.4)
    rbox(name + "_tub", (2.4, 3.6, 1.6), A + V((0, 0, 2.6)), c, r=0.5, parent=root)
    rbox(name + "_hood", (2.5, 1.4, 1.6), A + V((0, 1.3, 3.9)), c, r=0.6, parent=root)
    rbox(name + "_handle", (2.2, 0.2, 0.2), A + V((0, 3.0, 4.6)), dk, r=0.08, parent=root)
    for s in (-1, 1): rbox(name + "_bar", (0.16, 1.6, 0.16), A + V((s * 1.0, 2.3, 3.9)), dk, r=0.05, parent=root, rot=(math.radians(40), 0, 0))
    for x in (-1.1, 1.1):
        for y in (-1.3, 1.3):
            w = _cyl(name + "_wheel", A + V((x, y, 0.7)), 0.7, 0.25, dk, rot=(0, math.radians(90), 0)); keep_parent(w, root)
    return root


def flowerpot(name, loc):
    root = empty(name, V(loc)); root.rotation_mode = "XYZ"; L = V(loc)
    keep_parent(_cyl(name + "_pot", L, 0.7, 1.1, M("pot_terracotta", (200, 100, 60), 0.6)), root)
    keep_parent(_sphere(name + "_leaf", L + V((0, 0, 0.9)), 0.8, M("leaf_pot", (70, 160, 70), 0.6)), root)
    for k, c in enumerate(((240, 80, 120), (255, 210, 60))):
        keep_parent(_sphere(name + "_fl", L + V((0.3 - k * 0.6, 0, 1.6)), 0.3, M(f"flower{k}", c, 0.5)), root)
    return root


def rope_coil(name, loc, s=1.0):
    """A coil of rope: three thick loops lying slightly tilted, with a hanging end."""
    root = empty(name, V(loc)); root.rotation_mode = "XYZ"; m = M("rope", (176, 130, 70), 0.9)
    for k in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=(0.75 - k * 0.05) * s, minor_radius=0.16 * s, location=V(loc) + V((0, 0, (k - 1) * 0.22 * s)),
                                         rotation=(math.radians(60 + k * 6), 0, 0))
        o = bpy.context.object; o.name = name + "_coil"; o.data.materials.append(m); keep_parent(o, root)
        for p in o.data.polygons: p.use_smooth = True
    rbox(name + "_end", (0.3, 0.3, 1.8), V(loc) + V((0.55 * s, -0.2, -1.2 * s)), m, r=0.14, parent=root)
    return root


def backpack(name, loc, col=(60, 110, 200)):
    root = empty(name, V(loc)); root.rotation_mode = "XYZ"; L = V(loc); c = M(f"bag{col}", col, 0.6)
    rbox(name + "_body", (1.8, 0.9, 2.2), L, c, r=0.3, parent=root)
    rbox(name + "_pocket", (1.3, 0.3, 0.9), L + V((0, 0.5, -0.4)), M("bag_pocket", (250, 196, 60), 0.6), r=0.15, parent=root)
    return root


def police_car(name, at, rz):
    car = B.car(V(at), rz, (236, 240, 246), name)
    lb = rbox(name + "_bar", (1.2, 3.0, 0.4), V(at) + V((0, 0, 5.3)), K.glow("neon_siren", (255, 40, 60), 12.0), r=0.1)
    lb2 = rbox(name + "_bar2", (1.2, 1.4, 0.42), V(at) + V((0, 0.8, 5.3)), K.glow("neon_sirenB", (40, 90, 255), 14.0), r=0.1)
    return car


# ================================================================== V006 MIRROR BIRTHDAY
# A mirror = a framed opening in a wall + a closed "mirror world" box behind it (where the reflection lives) + a faint glass.
# Built in local space: the glass at y=0 facing -Y (the room), the box goes to +Y. root.location / rotation place it.
#   yaw 0: on a north wall (room at -Y); yaw 90: on a west wall (room at +X); yaw -90: on an east wall.
MW = M("mirror_world", (196, 206, 238), 0.35)


def _mw_mat():
    m = bpy.data.materials.get("mirror_world_glow")
    if m: return m
    m = K.glow("mirror_world_glow", (170, 188, 236), 0.42, base=(184, 198, 238), rough=0.3); m["look_done"] = True
    return m


def _plane_y(name, sx, sz, loc, mat, parent, rz_deg):
    """A single-sided plane facing -Y (no back face, no thickness)."""
    me = bpy.data.meshes.new(name); hx, hz = sx / 2, sz / 2
    me.from_pydata([(-hx, 0, -hz), (hx, 0, -hz), (hx, 0, hz), (-hx, 0, hz)], [], [(0, 1, 2, 3)]); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.rotation_mode = "XYZ"
    o.location = loc; o.rotation_euler = (0, math.radians(rz_deg), 0); keep_parent(o, parent)
    return o


def mirror(name, at, yaw, w=3.6, h=5.8, depth=4.5, z0=0.0, frame_rgb=(214, 168, 70), floor_rgb=None, light=260, box_z0=None):
    """A tall framed mirror in a wall opening (w x h, bottom at z0) + its mirror world. Returns dict(root, glass, inside(u, v), frame)."""
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"; R = {"root": root, "w": w, "h": h, "depth": depth, "z0": z0}
    fm = M(f"mframe{frame_rgb}", frame_rgb, 0.3); fd = M(f"mframe_dk{frame_rgb}", tuple(int(c * 0.72) for c in frame_rgb), 0.35)
    t = 0.42; parts = []
    parts.append(rbox(name + "_FrT", (w + 2 * t, 0.36, t), V((0, -0.16, z0 + h + t / 2)), fm, r=0.08, parent=root))
    parts.append(rbox(name + "_FrB", (w + 2 * t, 0.36, 0.34), V((0, -0.16, z0 + 0.18)), fm, r=0.06, parent=root))     # rests ON the floor (+0.01: no z-fight with it)
    for sx in (-1, 1): parts.append(rbox(name + "_FrS", (t, 0.44, h + t * 1.3), V((sx * (w / 2 + t / 2), -0.20, z0 + h / 2 + t * 0.2 + 0.01)), fm, r=0.08, parent=root))   # sides stick out 0.08: no shared faces with the bars
    parts.append(rbox(name + "_Crest", (w * 0.45, 0.3, 0.55), V((0, -0.28, z0 + h + t + 0.2)), fd, r=0.18, parent=root))
    for sx in (-1, 1): parts.append(rbox(name + "_Knob", (0.5, 0.34, 0.5), V((sx * (w / 2 + t / 2), -0.26, z0 + h + t * 0.5)), fd, r=0.2, parent=root))
    R["frame"] = parts
    mw = _mw_mat(); fl = M(f"mw_floor{floor_rgb}", floor_rgb, 0.5) if floor_rgb else mw
    bz = z0 if box_z0 is None else box_z0; bh = z0 + h + 0.4 - bz
    rbox(name + "_InFloor", (w + 1.2, depth, 0.2), V((0, depth / 2 + 0.08, bz - 0.1 + 0.025)), fl, r=0, parent=root)    # 0.025 above the room floor: no z-fight
    rbox(name + "_InBack", (w + 1.2, 0.2, bh), V((0, depth + 0.18, bz + bh / 2)), mw, r=0, parent=root)
    rbox(name + "_InTop", (w + 1.2, depth, 0.2), V((0, depth / 2 + 0.08, z0 + h + 0.3)), mw, r=0, parent=root)
    for sx in (-1, 1): rbox(name + "_InSide", (0.2, depth, bh), V((sx * (w / 2 + 0.5), depth / 2 + 0.08, bz + bh / 2)), mw, r=0, parent=root)
    # sparkle bands on the back of the mirror world: it reads as "glass", not as a room
    sp = K.glow("mw_sparkle", (235, 240, 255), 1.6); sp["look_done"] = True
    for k, (x, rz) in enumerate(((-w * 0.28, 32), (w * 0.12, 32), (w * 0.34, 32))):
        rbox(name + "_InGlint", (0.18 if k != 1 else 0.38, 0.05, h * 0.9), V((x, depth + 0.06, z0 + h / 2)), sp, r=0, parent=root, rot=(0, math.radians(rz), 0))
    # glass: ONE blended layer only (several overlapping blended objects re-sort per frame = flicker). No glass box;
    # two thin streak planes, far apart (never overlap on screen), fully inside the opening, tilted.
    st = K.glass("mirror_streak", (255, 255, 255), 0.22, emit=0.4); st["look_done"] = True; R["glass"] = None
    for k, sx in enumerate((-1, 1)):
        o = _plane_y(name + "_Streak", (0.3 if k == 0 else 0.2), h * 0.4, V((sx * w * 0.28, -0.1, z0 + h * 0.55)), st, root, 28)
        R["glass"] = R["glass"] or o
    lt = bpy.data.lights.new(name + "_InLight", "AREA"); lt.shape = "RECTANGLE"; lt.size = w; lt.size_y = depth * 0.8
    lt.energy = light; lt.color = (0.9, 0.93, 1.0)
    lo = bpy.data.objects.new(name + "_InLight", lt); bpy.context.collection.objects.link(lo); lo.location = (0, depth * 0.5, z0 + h + 0.1)
    keep_parent(lo, root)
    root.location = V(at); root.rotation_euler = (0, 0, math.radians(yaw)); bpy.context.view_layer.update()
    R["inside"] = lambda u, v=0.0: root.matrix_world @ V((u, v, bz))      # u along the mirror, v deep (v>0 inside)
    R["front"] = lambda u, v=0.0, z=None: root.matrix_world @ V((u, -v, bz if z is None else z))   # in the room, v in front of the glass
    R["yaw_in"] = yaw                # a character inside facing out (to the room)
    R["yaw_out"] = yaw + 180         # a character in the room facing the mirror
    return R


def stanchions(name, x0, x1, y, n=3, rope=(170, 30, 50)):
    """Brass posts + a sagging velvet rope in front of a mirror (along X at y)."""
    br = M("brass_post", (226, 182, 74), 0.3); rp = M(f"velvet{rope}", rope, 0.7); out = []
    xs = [x0 + (x1 - x0) * i / (n - 1) for i in range(n)]
    for x in xs:
        out.append(_cyl(name + "_Base", (x, y, 0.08), 0.55, 0.16, br))
        out.append(_cyl(name + "_Post", (x, y, 1.7), 0.13, 3.3, br))
        out.append(_sphere(name + "_Top", (x, y, 3.45), 0.24, br))
    for a, b in zip(xs, xs[1:]):
        for k in range(8):
            u0, u1 = k / 8, (k + 1) / 8; s0 = 0.7 * 4 * u0 * (1 - u0); s1 = 0.7 * 4 * u1 * (1 - u1)
            p0 = V((a + (b - a) * u0, y, 3.2 - s0)); p1 = V((a + (b - a) * u1, y, 3.2 - s1)); d = p1 - p0
            o = _cyl(name + "_Rope", (p0 + p1) / 2, 0.11, d.length + 0.06, rp, rot=(0, math.atan2(d.x, d.z), 0), v=12)
            out.append(o)
    return out


def shirt_rack(name, x, y, cols, rz=0):
    """A clothes rail with hanging shirts (blocks)."""
    root = empty(name, V((x, y, 0))); pole = M("rail_chrome", (196, 200, 210), 0.25)
    for sx in (-1, 1): rbox(name + "_Leg", (0.18, 0.18, 6.2), V((x + sx * 3.2, y, 3.1)), pole, r=0.04, parent=root)
    rbox(name + "_Bar", (6.6, 0.16, 0.16), V((x, y, 6.1)), pole, r=0.04, parent=root)
    for sx in (-1, 1): rbox(name + "_Foot", (0.3, 2.0, 0.16), V((x + sx * 3.2, y, 0.08)), pole, r=0.04, parent=root)
    for i, c in enumerate(cols):
        xx = x - 2.6 + i * 5.2 / max(1, len(cols) - 1)
        rbox(name + "_Shirt", (0.32, 2.0, 2.8), V((xx, y, 4.4)), M(f"shirt{c}", c, 0.8), r=0.12, parent=root)
        rbox(name + "_Hook", (0.06, 0.06, 0.5), V((xx, y, 5.9)), pole, r=0, parent=root)
    root.rotation_euler = (0, 0, math.radians(rz))
    return root


def store(at=(0, 0, 0)):
    """Clothing store: x -18..18, y -8..18, h 12. Mirrors in the north wall (boxes behind it): x=-9 (the hook), 0 and 9 roped."""
    A_ = V(at); R = {}
    X0, X1, Y0, Y1, H_ = -18.0, 18.0, -8.0, 18.0, 12.0
    wall = M("store_wall", (238, 150, 170), 0.8); wall2 = M("store_wall2", (120, 190, 220), 0.8)
    rbox("ST_Floor", (X1 - X0 + 1, Y1 - Y0 + 1, 0.4), A_ + V((0, (Y0 + Y1) / 2, -0.2)), M("plank_floor_store", (196, 150, 104), 0.6), r=0)
    rbox("ST_Ceil", (X1 - X0 + 1, Y1 - Y0 + 1, 0.4), A_ + V((0, (Y0 + Y1) / 2, H_ + 0.2)), M("store_ceil", (246, 244, 240), 0.8), r=0)
    MX = (-9.0, 0.0, 9.0); mw, mh = 3.6, 6.6
    B.wall("ST_WallN", "x", Y1 + 0.2, 0.4, X0 - 0.4, X1 + 0.4, 0, H_, wall, [(x - mw / 2, x + mw / 2, 0.0, mh) for x in MX], at=A_)
    B.wall("ST_WallS", "x", Y0 - 0.2, 0.4, X0 - 0.4, X1 + 0.4, 0, H_, wall2, [], at=A_)
    B.wall("ST_WallW", "y", X0 - 0.2, 0.4, Y0, Y1, 0, H_, wall2, [], at=A_)
    B.wall("ST_WallE", "y", X1 + 0.2, 0.4, Y0, Y1, 0, H_, wall2, [], at=A_)
    xs = [X0] + [v for x in MX for v in (x - mw / 2 - 0.5, x + mw / 2 + 0.5)] + [X1]      # the white wainscot stops at each mirror frame
    for a, b in zip(xs[0::2], xs[1::2]): rbox("ST_Wains", (b - a, 0.12, 2.6), A_ + V(((a + b) / 2, Y1 - 0.06, 1.3)), M("store_wains", (250, 246, 240), 0.6), r=0)
    R["mirrors"] = [mirror(f"STM{i}", A_ + V((x, Y1, 0.0)), 0, w=mw, h=mh, depth=5.0, floor_rgb=(196, 150, 104)) for i, x in enumerate(MX)]
    stanchions("ST_RopeA", -2.6, 2.6, Y1 - 3.0); stanchions("ST_RopeB", 6.4, 11.6, Y1 - 3.0)
    # sign on the rope: PLEASE DO NOT TOUCH THE MIRRORS
    sg, _ = K.img_plane("ST_Sign", IMG("sign_mirrors"), 2.4, 1.2, A_ + V((0.0, Y1 - 3.12, 2.5)), rot=(math.radians(90), 0, 0), emit=0.3)
    sg2, _ = K.img_plane("ST_Sign2", IMG("sign_mirrors"), 2.4, 1.2, A_ + V((9.0, Y1 - 3.12, 2.5)), rot=(math.radians(90), 0, 0), emit=0.3)
    # clothes: rails along the side walls, a table with folded shirts, the counter
    pal = [(240, 90, 80), (250, 200, 70), (90, 170, 240), (120, 200, 120), (250, 250, 246), (60, 60, 80), (200, 120, 220)]
    for k, (x, y, rz) in enumerate(((-15.2, 2.0, 90), (-15.2, 10.0, 90), (15.2, 2.0, 90), (15.2, 10.0, 90))):
        shirt_rack(f"ST_Rack{k}", A_.x + x, A_.y + y, [pal[(k * 2 + i) % 7] for i in range(6)], rz)
    rbox("ST_Table", (6.0, 3.4, 3.0), A_ + V((-8.0, 2.0, 1.5)), M("wood_store", (150, 100, 64), 0.6), r=0.08)
    for i in range(5):
        for j in range(2): rbox("ST_Fold", (1.0, 1.2, 0.5), A_ + V((-10.2 + i * 1.1, 1.2 + j * 1.6, 3.25 + 0.0)), M(f"fold{pal[(i + j) % 7]}", pal[(i + j * 3) % 7], 0.8), r=0.1)
    rbox("ST_Counter", (7.0, 2.6, 3.6), A_ + V((10.0, -5.0, 1.8)), M("store_counter", (90, 70, 130), 0.6), r=0.08)
    sgn, _ = K.img_plane("ST_Logo", IMG("sign_store"), 10.0, 2.2, A_ + V((0.0, Y0 + 0.02, 9.6)), rot=(math.radians(90), 0, math.radians(180)), emit=0.4)
    for x in (-9, 0, 9):
        rbox("ST_Lamp", (6.0, 1.0, 0.2), A_ + V((x, 6, H_ - 0.15)), K.glow("st_lampglow", (255, 240, 210), 3.0), r=0.04)
        K.point_light("ST_Fill", A_ + V((x, 7, H_ - 2)), (255, 238, 215), 2600, 3.0)
    K.point_light("ST_FaceFill", A_ + V((0, 8, 7)), (255, 236, 215), 1600, 3.0)
    R["marks"] = dict(m=[V((x, Y1, 0)) + A_ for x in MX])
    return R


def bathroom(at=(0, 0, 0)):
    """School bathroom: x -9..9, y -6..8, h 11. Sinks on the north wall with one long mirror (x -4..4) above them."""
    A_ = V(at); R = {}
    X0, X1, Y0, Y1, H_ = -9.0, 9.0, -6.0, 8.0, 11.0
    tile = M("tile_bath_school", (150, 214, 210), 0.5); tile2 = M("tile_bath_school2", (250, 250, 246), 0.5)
    rbox("BT_Floor", (X1 - X0 + 1, Y1 - Y0 + 1, 0.4), A_ + V((0, (Y0 + Y1) / 2, -0.2)), M("tile_floor_bath", (220, 226, 236), 0.5), r=0)
    rbox("BT_Ceil", (X1 - X0 + 1, Y1 - Y0 + 1, 0.4), A_ + V((0, (Y0 + Y1) / 2, H_ + 0.2)), M("store_ceil", (246, 244, 240), 0.8), r=0)
    mw, mh, mz = 7.0, 4.6, 4.2
    B.wall("BT_WallN", "x", Y1 + 0.2, 0.4, X0 - 0.4, X1 + 0.4, 0, H_, tile, [(-mw / 2, mw / 2, mz, mz + mh)], at=A_)
    B.wall("BT_WallS", "x", Y0 - 0.2, 0.4, X0 - 0.4, X1 + 0.4, 0, H_, tile, [], at=A_)
    B.wall("BT_WallW", "y", X0 - 0.2, 0.4, Y0, Y1, 0, H_, tile, [], at=A_)
    B.wall("BT_WallE", "y", X1 + 0.2, 0.4, Y0, Y1, 0, H_, tile, [], at=A_)
    rbox("BT_Band", (X1 - X0, 0.1, 0.5), A_ + V((0, Y1 - 0.05, 3.0)), M("tile_band", (60, 120, 190), 0.5), r=0)
    R["mirror"] = mirror("BTM", A_ + V((0, Y1, 0)), 0, w=mw, h=mh, depth=5.0, z0=mz, frame_rgb=(200, 204, 214), light=320, box_z0=0.0)
    pm = M("porcelain", (250, 250, 252), 0.25)
    for x in (-2.4, 2.4):
        rbox("BT_Sink", (3.0, 2.2, 0.8), A_ + V((x, Y1 - 1.2, 3.2)), pm, r=0.25)
        rbox("BT_SinkPost", (0.8, 0.8, 3.0), A_ + V((x, Y1 - 1.0, 1.5)), pm, r=0.1)
        rbox("BT_Tap", (0.25, 0.8, 0.25), A_ + V((x, Y1 - 0.55, 3.9)), M("chrome", (190, 196, 204), 0.25), r=0.08)
    for k, x in enumerate((-7.6, -4.6)):
        rbox("BT_Stall", (0.2, 6.0, 8.0), A_ + V((x + 1.5, -2.0, 4.2)), M("stall", (240, 180, 70), 0.6), r=0.04)
    rbox("BT_StallDoor", (2.8, 0.2, 7.6), A_ + V((-6.1, -5.0, 4.2)), M("stall", (240, 180, 70), 0.6), r=0.04)
    K.point_light("BT_Fill", A_ + V((0, 2, H_ - 2)), (255, 242, 225), 2400, 3.0)
    K.point_light("BT_FaceFill", A_ + V((0, -2, 6)), (255, 240, 220), 1000, 3.0)
    return R


def cake(name, loc, s=1.0, mirror_x=False):
    """A two-tier birthday cake with 12 candles; returns (root, flames)."""
    root = empty(name, V(loc)); L = V(loc)
    _cyl(name + "_Plate", L + V((0, 0, 0.04 * s)), 1.7 * s, 0.08 * s, M("plate", (250, 250, 252), 0.3)).parent = None
    objs = [bpy.context.object]
    objs.append(_cyl(name + "_T1", L + V((0, 0, 0.5 * s)), 1.35 * s, 0.85 * s, M("cake_pink", (250, 170, 196), 0.6)))
    objs.append(_cyl(name + "_Icing1", L + V((0, 0, 0.95 * s)), 1.42 * s, 0.14 * s, M("icing", (252, 246, 240), 0.4)))
    objs.append(_cyl(name + "_T2", L + V((0, 0, 1.35 * s)), 0.9 * s, 0.7 * s, M("cake_choc", (140, 84, 58), 0.6)))
    objs.append(_cyl(name + "_Icing2", L + V((0, 0, 1.72 * s)), 0.95 * s, 0.12 * s, M("icing", (252, 246, 240), 0.4)))
    flames = []; cm = [M("candle_a", (90, 170, 240), 0.5), M("candle_b", (250, 210, 70), 0.5)]
    fl = K.glow("flame", (255, 190, 70), 18.0, base=(255, 220, 120)); fl["look_done"] = True
    for i in range(12):
        a = 2 * math.pi * i / 12; r_ = (0.62 if i % 2 else 0.45) * s
        p = L + V((math.cos(a) * r_, math.sin(a) * r_, 1.78 * s))
        objs.append(_cyl(name + "_Candle", p + V((0, 0, 0.3 * s)), 0.07 * s, 0.6 * s, cm[i % 2], v=10))
        f = _sphere(name + "_Flame", p + V((0, 0, 0.72 * s)), 0.1 * s, fl, sc=(1, 1, 1.7), seg=10); flames.append(f)
    for o in objs + flames: keep_parent(o, root)
    for i in range(8):
        a = 2 * math.pi * i / 8
        keep_parent(_sphere(name + "_Berry", L + V((math.cos(a) * 1.15 * s, math.sin(a) * 1.15 * s, 1.08 * s)), 0.13 * s, M("berry", (220, 40, 60), 0.4)), root)
    return root, flames


def party_hat(name, col=(80, 180, 240)):
    """A cone party hat (built at the origin; parent it to a neck)."""
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.5, radius2=0.04, depth=1.3, location=(0, 0, 0.65))
    o = bpy.context.object; o.name = name; o.data.materials.append(_stripe_mat(col))
    for p in o.data.polygons: p.use_smooth = True
    b = _sphere(name + "_Pom", (0, 0, 1.36), 0.16, M("pom", (250, 230, 90), 0.6)); keep_parent(b, o)
    return o


def _stripe_mat(col):
    m = bpy.data.materials.get(f"hat{col}")
    if m: return m
    m = bpy.data.materials.new(f"hat{col}"); m.use_nodes = True; nt = m.node_tree; N_ = nt.nodes; L_ = nt.links
    bs = next(n for n in N_ if n.type == "BSDF_PRINCIPLED"); bs.inputs["Roughness"].default_value = 0.5
    tc = N_.new("ShaderNodeTexCoord"); sp = N_.new("ShaderNodeSeparateXYZ"); L_.new(tc.outputs["Object"], sp.inputs[0])
    mul = N_.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 4.0; L_.new(sp.outputs["Z"], mul.inputs[0])
    fr = N_.new("ShaderNodeMath"); fr.operation = "FRACT"; L_.new(mul.outputs[0], fr.inputs[0])
    gt = N_.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5; L_.new(fr.outputs[0], gt.inputs[0])
    mix = N_.new("ShaderNodeMix"); mix.data_type = "RGBA"; L_.new(gt.outputs[0], mix.inputs["Factor"])
    mix.inputs["A"].default_value = cast.srgb(*col); mix.inputs["B"].default_value = cast.srgb(250, 246, 240); L_.new(mix.outputs["Result"], bs.inputs["Base Color"])
    return m


def dining(at=(0, 0, 0)):
    """Dining room: x -10..12, y -8..12, h 10. The tall mirror is in the WEST wall (x=-10), its world goes to x<-10.
    The birthday table runs along y (x -7.5..-4.5); the hero sits at its north end facing -Y; the cake in front of him.
    Everything near the mirror is built twice: in the room and mirrored into the mirror world (x -> -20 - x)."""
    A_ = V(at); R = {}
    X0, X1, Y0, Y1, H_ = -10.0, 12.0, -8.0, 12.0, 10.0
    wall = M("dining_wall", (130, 186, 236), 0.8); wall2 = M("dining_wall2", (250, 196, 110), 0.8)
    rbox("DN_Floor", (X1 - X0 + 1, Y1 - Y0 + 1, 0.4), A_ + V(((X0 + X1) / 2, (Y0 + Y1) / 2, -0.2)), M("plank_floor_dn", (186, 132, 86), 0.6), r=0)
    rbox("DN_Ceil", (X1 - X0 + 1, Y1 - Y0 + 1, 0.4), A_ + V(((X0 + X1) / 2, (Y0 + Y1) / 2, H_ + 0.2)), M("store_ceil", (246, 244, 240), 0.8), r=0)
    MY0, MY1, MH = 1.8, 5.4, 5.8
    B.wall("DN_WallW", "y", X0 - 0.2, 0.4, Y0, Y1, 0, H_, wall, [(MY0, MY1, 0.0, MH)], at=A_)
    B.wall("DN_WallN", "x", Y1 + 0.2, 0.4, X0 - 0.4, X1 + 0.4, 0, H_, wall2, [(4.0, 8.0, 3.0, 7.6)], at=A_)
    B.wall("DN_WallS", "x", Y0 - 0.2, 0.4, X0 - 0.4, X1 + 0.4, 0, H_, wall2, [], at=A_)
    B.wall("DN_WallE", "y", X1 + 0.2, 0.4, Y0, Y1, 0, H_, wall, [], at=A_)
    tr = M("trim", (250, 250, 248), 0.5)
    rbox("DN_WinSill", (4.8, 0.8, 0.3), A_ + V((6.0, Y1 - 0.3, 2.85)), tr, r=0.04)
    rbox("DN_WinOut", (4.0, 0.1, 4.6), A_ + V((6.0, Y1 + 0.5, 5.3)), M("win_sky", (160, 214, 250), 0.3), r=0)
    for x in (3.85, 8.15): rbox("DN_WinJamb", (0.3, 0.6, 4.7), A_ + V((x, Y1 - 0.05, 5.3)), tr, r=0.04)
    rbox("DN_WinHead", (4.9, 0.6, 0.3), A_ + V((6.0, Y1 - 0.05, 7.75)), tr, r=0.04)
    R["mirror"] = mirror("DNM", A_ + V((X0, (MY0 + MY1) / 2, 0.0)), 90, w=MY1 - MY0, h=MH, depth=7.0, floor_rgb=(186, 132, 86), light=420)
    # garland + balloons + a HAPPY BIRTHDAY banner on the north wall
    bn, _ = K.img_plane("DN_Banner", IMG("banner_bday"), 9.0, 1.6, A_ + V((-1.0, Y1 - 0.05, 8.4)), rot=(math.radians(90), 0, math.radians(180)), emit=0.3)
    for k, (x, z, c) in enumerate(((-6.5, 8.2, (240, 80, 90)), (-5.6, 7.4, (90, 170, 240)), (2.8, 8.0, (250, 200, 70)), (10.4, 7.6, (150, 220, 120)), (11.0, 8.4, (220, 120, 230)))):
        _sphere(f"DN_Balloon{k}", A_ + V((x, Y1 - 0.9, z)), 0.75, M(f"balloon{c}", c, 0.25), sc=(1, 1, 1.18))
        rbox(f"DN_String{k}", (0.03, 0.03, 2.6), A_ + V((x, Y1 - 0.9, z - 2.1)), M("str", (245, 245, 240)), r=0)
    R["bday"] = {}
    def furn(mx, tag):
        X = (lambda x: -20.0 - x) if mx else (lambda x: x)
        P = lambda x, y, z: A_ + V((X(x), y, z))
        tm = M("dn_table", (160, 104, 66), 0.55); cloth = M("tablecloth", (250, 250, 246), 0.7)
        rbox(f"DN{tag}_Table", (3.6, 9.0, 0.3), P(-6.0, -1.2, 3.25), tm, r=0.08)
        rbox(f"DN{tag}_Cloth", (3.7, 9.1, 0.06), P(-6.0, -1.2, 3.43), cloth, r=0.02)
        for dx in (-1.5, 1.5):
            for dy in (-5.2, 2.8): rbox(f"DN{tag}_TLeg", (0.3, 0.3, 3.1), P(-6.0 + dx, dy, 1.55), tm, r=0.05)
        cm = M("dn_chair", (90, 170, 160), 0.6)
        rbox(f"DN{tag}_Chair", (1.9, 1.9, 0.3), P(-6.0, 4.6, 2.0), cm, r=0.1)
        rbox(f"DN{tag}_ChairBack", (1.9, 0.3, 2.6), P(-6.0, 5.45, 3.4), cm, r=0.1)
        for dx in (-0.75, 0.75):
            for dy in (-0.75, 0.75): rbox(f"DN{tag}_ChairLeg", (0.18, 0.18, 1.9), P(-6.0 + dx, 4.6 + dy, 0.95), M("pole", (70, 74, 84), 0.4), r=0.04)
        ck, flames = cake(f"DN{tag}_Cake", P(-6.0, 1.8, 3.46), 1.0)
        for k, y in enumerate((-2.0, -4.6)):
            _cyl(f"DN{tag}_Plate{k}", P(-6.0, y, 3.5), 0.7, 0.06, M("plate", (250, 250, 252), 0.3))
            _cyl(f"DN{tag}_Cup{k}", P(-5.0, y + 0.6, 3.85), 0.28, 0.7, M(f"cup{k}", ((240, 90, 90), (90, 170, 240))[k], 0.4))
        R["bday"][tag] = dict(cake=ck, flames=flames, seat=P(-6.0, 4.6, 2.15), cake_at=P(-6.0, 1.8, 3.46))
    furn(False, ""); furn(True, "M")
    # the rest of the room: sideboard, plant, rug, lamp
    rbox("DN_Sideboard", (2.0, 7.0, 3.4), A_ + V((X1 - 1.1, 2.0, 1.7)), M("dn_side", (120, 84, 60), 0.6), r=0.08)
    _cyl("DN_Vase", A_ + V((X1 - 1.1, 0.4, 4.3)), 0.4, 1.4, M("vase", (240, 120, 80), 0.4))
    B.plane("DN_Rug", 9.0, 13.0, A_ + V((-4.0, -1.0, 0.02)), M("dn_rug", (220, 120, 110), 0.9), rot=(0, 0, 0))
    for x, y in ((-4, -2), (6, 4)):
        K.point_light("DN_Fill", A_ + V((x, y, H_ - 1.6)), (255, 238, 215), 2400, 3.0)
    K.point_light("DN_FaceFill", A_ + V((0, -4, 6)), (255, 236, 215), 1200, 3.0)
    rbox("DN_Lamp", (3.0, 3.0, 0.3), A_ + V((-4.0, -1.0, H_ - 0.2)), K.glow("st_lampglow", (255, 240, 210), 3.0), r=0.3)
    R["marks"] = dict(mom=A_ + V((-1.8, -1.0, 0)), door=A_ + V((11.0, -6.0, 0)))
    return R


def puddle(name, loc, r=1.6, seed=1):
    rr = random.Random(seed); m = M("puddle", (70, 110, 150), 0.05)
    o = _cyl(name, loc, r, 0.04, m, v=24); o.scale = (1.0, rr.uniform(0.6, 0.85), 1.0)
    ring = _cyl(name + "_Mud", V(loc) - V((0, 0, 0.01)), r * 1.18, 0.03, M("mud_ring", (110, 80, 52), 0.8), v=24); ring.scale = o.scale
    return o


def dog(name, loc, yaw=0, col=(214, 160, 90)):
    """A blocky Roblox-style dog, facing -Y at yaw 0. Returns dict(root, tail, head)."""
    root = empty(name, V(loc)); L = V(loc); fur = M(f"dog{col}", col, 0.7); dk = M(f"dogdk{col}", tuple(int(c * 0.7) for c in col), 0.7)
    blk = M("dog_black", (24, 22, 26), 0.3); wht = M("dog_white", (250, 246, 240), 0.6)
    R = {"root": root}
    rbox(name + "_Body", (1.4, 2.6, 1.3), L + V((0, 0.2, 1.75)), fur, r=0.3, parent=root)
    rbox(name + "_Chest", (1.1, 0.4, 0.9), L + V((0, -1.1, 1.65)), wht, r=0.2, parent=root)
    head = empty(name + "_HeadPiv", L + V((0, -1.2, 2.4)), root); R["head"] = head
    rbox(name + "_Head", (1.3, 1.2, 1.15), L + V((0, -1.55, 2.85)), fur, r=0.3, parent=head)
    rbox(name + "_Snout", (0.75, 0.6, 0.55), L + V((0, -2.3, 2.6)), wht, r=0.18, parent=head)
    rbox(name + "_Nose", (0.32, 0.18, 0.22), L + V((0, -2.62, 2.78)), blk, r=0.08, parent=head)
    for sx in (-1, 1):
        rbox(name + "_Eye", (0.18, 0.08, 0.24), L + V((sx * 0.32, -2.16, 3.08)), blk, r=0.06, parent=head)
        rbox(name + "_Ear", (0.34, 0.3, 0.75), L + V((sx * 0.66, -1.5, 3.05)), dk, r=0.12, parent=head)
    rbox(name + "_Tongue", (0.24, 0.1, 0.3), L + V((0, -2.58, 2.3)), M("tongue", (240, 110, 130), 0.4), parent=head, r=0.06)
    for sx in (-1, 1):
        for sy in (-0.85, 1.25): rbox(name + "_Leg", (0.38, 0.38, 1.2), L + V((sx * 0.45, sy, 0.6)), fur, r=0.12, parent=root)
    tail = empty(name + "_TailPiv", L + V((0, 1.5, 2.2)), root); tail.rotation_mode = "XYZ"; R["tail"] = tail
    rbox(name + "_Tail", (0.24, 0.24, 1.0), L + V((0, 1.75, 2.6)), dk, r=0.1, parent=tail, rot=(math.radians(-30), 0, 0))
    root.rotation_mode = "XYZ"; root.rotation_euler = (0, 0, math.radians(yaw))
    return R


def yard(at=(0, 0, 0)):
    """Porch + backyard at `at`: the house wall runs along X at y=0 (the yard is at -Y), the porch deck y -6..0,
    the mirror on the wall left of the back door (its world goes into the house, y>0). Lawn, fence, trees, puddles, dog house."""
    A_ = V(at); R = {}
    sid = M("siding", (240, 214, 150), 0.7); tr = M("trim", (250, 250, 248), 0.5)
    mw, mh = 3.6, 5.8; mx = -5.0
    B.wall("YD_House", "x", 0.2, 0.4, -16, 16, 0, 13.0, sid, [(mx - mw / 2, mx + mw / 2, 1.0, 1.0 + mh), (2.0, 5.2, 1.0, 8.6), (9.0, 13.0, 4.0, 8.4)], at=A_)
    holes = [(mx - mw / 2 - 0.55, mx + mw / 2 + 0.55, 0.5, 1.0 + mh + 1.3), (1.6, 5.6, 0.5, 9.0), (8.6, 13.4, 3.6, 8.8)]
    for k in range(12):
        z = 1.4 + k * 1.0; xs = [-16.0]
        for a, b, z0_, z1_ in holes:
            if z0_ <= z <= z1_: xs += [a, b]
        xs.append(16.0)
        for a, b in zip(xs[0::2], xs[1::2]):
            if b - a > 0.1: rbox("YD_SidingLine", (b - a, 0.06, 0.08), A_ + V(((a + b) / 2, -0.02, z)), M("siding_ln", (214, 186, 124), 0.7), r=0)
    rbox("YD_Roof", (36.0, 8.0, 0.6), A_ + V((0, 2.0, 13.3)), M("roof_red", (200, 80, 70), 0.6), r=0.1, rot=(math.radians(-14), 0, 0))
    R["mirror"] = mirror("YDM", A_ + V((mx, 0.0, 0.0)), 0, w=mw, h=mh, depth=4.6, z0=1.0, light=380)
    # back door (closed panel), a window with curtains (opaque)
    rbox("YD_Door", (3.0, 0.25, 7.4), A_ + V((3.6, 0.1, 4.8)), M("back_door", (90, 140, 200), 0.5), r=0.06)
    rbox("YD_DoorIn", (3.4, 0.2, 7.8), A_ + V((3.6, 0.45, 4.8)), M("dark_in", (60, 50, 50), 0.8), r=0)
    for x in (1.85, 5.35): rbox("YD_DoorJamb", (0.35, 0.6, 7.8), A_ + V((x, -0.05, 4.9)), tr, r=0.04)
    rbox("YD_DoorHead", (3.9, 0.6, 0.35), A_ + V((3.6, -0.05, 8.75)), tr, r=0.04)
    rbox("YD_Win", (4.0, 0.1, 4.4), A_ + V((11.0, 0.35, 6.2)), M("curtain_in", (240, 200, 120), 0.8), r=0)
    for x in (8.85, 13.15): rbox("YD_WinJamb", (0.3, 0.6, 4.6), A_ + V((x, -0.05, 6.2)), tr, r=0.04)
    rbox("YD_WinSill", (4.9, 0.8, 0.3), A_ + V((11.0, -0.3, 3.85)), tr, r=0.04); rbox("YD_WinHead", (4.9, 0.6, 0.3), A_ + V((11.0, -0.05, 8.55)), tr, r=0.04)
    # porch deck + steps + posts + a small table beside the mirror
    deck = M("deck_wood", (176, 120, 78), 0.6)
    rbox("YD_Deck", (24.0, 6.4, 1.0), A_ + V((-1.0, -3.0, 0.5)), deck, r=0.04)
    for k in range(3): rbox("YD_Step", (5.0, 1.0, 0.34), A_ + V((3.6, -6.7 - k * 0.9, 0.83 - k * 0.33)), deck, r=0.04)
    for x in (-12.6, -8.0, 9.2): rbox("YD_Post", (0.5, 0.5, 12.0), A_ + V((x, -5.9, 6.5)), tr, r=0.06)
    rbox("YD_Rail", (10.6, 0.3, 0.3), A_ + V((-7.3 - 0.0, -5.9, 3.6)), tr, r=0.04)
    for k in range(9): rbox("YD_Baluster", (0.16, 0.16, 2.6), A_ + V((-12.4 + k * 1.2, -5.9, 2.3)), tr, r=0.03)
    rbox("YD_Table", (2.2, 1.6, 0.2), A_ + V((-1.4, -1.2, 3.6)), M("table_white", (250, 250, 246), 0.5), r=0.06)
    for dx in (-0.8, 0.8): rbox("YD_TLeg", (0.16, 1.4, 2.5), A_ + V((-1.4 + dx, -1.2, 2.25)), M("table_white", (250, 250, 246), 0.5), r=0.03)
    R["table_top"] = A_ + V((-1.4, -1.2, 3.7))
    # lawn, puddles, fence, trees, dog house, sky stuff
    rbox("YD_Lawn", (400, 400, 1), A_ + V((0, -200, -0.5)), M("lawn", (110, 186, 82), 0.9), r=0)
    R["puddles"] = [puddle(f"YD_Puddle{k}", A_ + V((x, y, 0.03)), r, seed=k) for k, (x, y, r) in enumerate(((-9.0, -15.0, 1.8), (-2.0, -20.0, 2.2), (6.0, -16.0, 1.7), (12.0, -23.0, 2.0), (-12.0, -25.0, 1.9)))]
    fn = M("fence", (250, 250, 246), 0.6)
    for k in range(40): rbox("YD_Picket", (0.5, 0.25, 3.0), A_ + V((-30 + k * 1.5, -34.0, 1.5)), fn, r=0.06)
    rbox("YD_FenceRail", (60.0, 0.2, 0.3), A_ + V((0, -33.85, 2.2)), fn, r=0.04)
    trees = [B.tree_proto("round"), B.tree_proto("pine")]; bush = B.bush_proto()
    for t in trees + [bush]: t.hide_render = True; t.hide_viewport = True
    r = random.Random(9)
    for k in range(9): B.place(trees[k % 2], A_ + V((-36 + k * 9 + r.uniform(-2, 2), -44 - r.uniform(0, 10), 0)), rz=r.uniform(0, 6), s=r.uniform(1.1, 1.5))
    for k in range(5): B.place(bush, A_ + V((-26 + k * 12, -32.0, 0)), rz=r.uniform(0, 6), s=0.9)
    for x in (-24, 22): B.place(trees[0], A_ + V((x, -12, 0)), rz=r.uniform(0, 6), s=1.3)
    dh = M("doghouse", (200, 70, 60), 0.6)
    rbox("YD_DogHouse", (4.0, 4.0, 3.4), A_ + V((15.0, -9.0, 1.7)), dh, r=0.1)
    rbox("YD_DogRoof", (4.6, 4.6, 0.4), A_ + V((15.0, -9.0, 3.7)), M("roof_blue", (70, 110, 180), 0.6), r=0.1)
    rbox("YD_DogHole", (1.8, 0.1, 2.0), A_ + V((15.0, -11.02, 1.1)), M("dark_in", (60, 50, 50), 0.8), r=0)
    K.point_light("YD_PorchFill", A_ + V((-4, -8, 8)), (255, 236, 215), 1400, 4.0)
    R["marks"] = dict(mirror_front=A_ + V((mx, -1.8, 1.0)), door=A_ + V((3.6, -1.6, 1.0)))
    return R


def carried_mirror(name, w=3.6, h=5.8, frame_rgb=(214, 168, 70)):
    """The mirror as a loose prop for the carry (seen from its wooden back): frame + back board, built at the origin, glass to -Y."""
    root = empty(name, V((0, 0, 0))); fm = M(f"mframe{frame_rgb}", frame_rgb, 0.3); t = 0.42
    rbox(name + "_Back", (w + 2 * t, 0.2, h + 2 * t), V((0, 0.1, h / 2)), M("mirror_back", (150, 104, 66), 0.7), r=0.06, parent=root)
    for sx in (-1, 1): rbox(name + "_FrS", (t, 0.48, h + 2 * t + 0.02), V((sx * (w / 2 + t / 2), -0.14, h / 2)), fm, r=0.08, parent=root)
    for z in (-t / 2, h + t / 2): rbox(name + "_FrH", (w + 2 * t, 0.4, t), V((0, -0.1, z)), fm, r=0.08, parent=root)
    rbox(name + "_Crest", (w * 0.45, 0.3, 0.55), V((0, -0.1, h + t + 0.2)), fm, r=0.18, parent=root)
    g = K.glass("mirror_glass_c", (200, 220, 250), 0.6, emit=0.3); g["look_done"] = True
    rbox(name + "_Glass", (w, 0.04, h), V((0, -0.05, h / 2)), g, r=0, parent=root)
    root.rotation_mode = "XYZ"
    return root


def photo(name, img, w=1.6, h=1.2):
    """A printed photo with a white border (built at the origin, standing, facing -Y)."""
    root = empty(name, V((0, 0, 0)))
    rbox(name + "_Paper", (w + 0.16, 0.03, h + 0.16), V((0, 0.02, 0)), M("photo_paper", (252, 252, 250), 0.5), r=0.01, parent=root)
    pl, _ = K.img_plane(name + "_Img", img, w, h, V((0, -0.01, 0)), rot=(math.radians(90), 0, 0), emit=0.2)
    keep_parent(pl, root); root.rotation_mode = "XYZ"
    return root


def phone(name, s=1.0):
    root = empty(name, V((0, 0, 0)))
    rbox(name + "_Body", (0.7 * s, 0.1 * s, 1.3 * s), V((0, 0, 0)), M("phone_body", (40, 40, 48), 0.3), r=0.06, parent=root)
    rbox(name + "_Cam", (0.14 * s, 0.04 * s, 0.14 * s), V((-0.2 * s, -0.06 * s, 0.48 * s)), M("phone_lens", (10, 10, 14), 0.1), r=0.03, parent=root)
    root.rotation_mode = "XYZ"
    return root
