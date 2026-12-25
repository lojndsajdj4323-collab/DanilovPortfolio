# house.py — стартовая локация: жилой дом изнутри. Одна открытая зона 32×24 (потолок 10.5), чтобы камеры помещались:
#   юг: гостиная (запад) · прихожая с входной дверью (центр) · кухня с холодильником (восток);
#   север за перегородкой с широкими проёмами: спальня (запад) · ванная с ванной (восток).
# Окна прозрачные: снаружи крыльцо, газон, улица с домами, задний двор, деревья до горизонта (не чёрные дыры).
#   import house as HS; H = HS.build((0, 0, 0)) → {"door_pivot", "tv_screen", "fridge_door", "bathtub", "bed", "marks", ...}
# Оси: Z вверх, пол z=0, входная дверь в южной стене (y=0) по центру x=0, улица — в −Y. Персонажи по умолчанию смотрят в −Y.
# Повороты: door_pivot +угол вокруг Z → дверь внутрь; fridge_door −угол → дверца наружу (≈ −100°).
# Потолок — объект "ceiling": для кадров сверху его прячут (hide_render). Мир/солнце/камеру создаёт эпизод (clip_end ≥ 1500).
import bpy, math, random
from mathutils import Vector
import cast
import burbs as B
from rig import rbox, empty, keep_parent

V = Vector; M = cast.matte
X0, X1, Y0, Y1 = -16.0, 16.0, 0.0, 24.0     # внутренний контур
H = 10.5                                    # высота потолка
T = 0.4                                     # толщина наружных стен
SPLIT_Y = 14.0                              # перегородка юг/север
SPLIT_X = 2.0                               # перегородка спальня/ванная
GROUND = -1.2                               # уровень земли снаружи (дом на цоколе)
DOOR = (-1.6, 1.6, 0.0, 7.5)

COL = {"living": (250, 236, 210), "kitchen": (252, 238, 176), "bed": (186, 212, 246), "bath": (186, 234, 222)}

def win_hole(name, axis, fixed, a0, a1, z0, z1, inward, at, curtain=None):
    """Наличники вокруг проёма изнутри + переплёт + прозрачное стекло. inward — знак направления в комнату."""
    A = V(at); tr = M("trim", (250, 250, 248), 0.5); out = []; w = a1 - a0; h = z1 - z0; c = (a0 + a1) / 2
    def bx(n, along, depth, height, a, off, z):
        if axis == "x": return rbox(n, (along, depth, height), A + V((a, fixed + off, z)), tr, r=0.04)
        return rbox(n, (depth, along, height), A + V((fixed + off, a, z)), tr, r=0.04)
    io = inward * (T / 2 + 0.05)
    out.append(bx(name + "T", w + 0.9, 0.2, 0.45, c, io, z1 + 0.2))
    out.append(bx(name + "S", w + 1.2, 0.9, 0.25, c, inward * (T / 2 + 0.25), z0 - 0.1))
    for s in (-1, 1): out.append(bx(name + "J", 0.45, 0.2, h + 0.4, c + s * (w / 2 + 0.2), io, (z0 + z1) / 2))
    out.append(bx(name + "Mv", 0.18, 0.14, h, c, 0, (z0 + z1) / 2))
    out.append(bx(name + "Mh", w, 0.14, 0.18, c, 0, z0 + h * 0.55))
    g = bx(name + "G", w, 0.04, h, c, -inward * 0.05, (z0 + z1) / 2); g.data.materials.clear(); g.data.materials.append(B.glass_see())
    g.modifiers.clear(); out.append(g)
    if curtain:
        cm = M(f"curt{curtain}", curtain, 0.85)
        for s in (-1, 1):
            a = c + s * (w / 2 + 0.7); off = fixed + inward * 0.55; zc = (z0 + z1) / 2 + 0.3
            if axis == "x": out.append(rbox(name + "C", (0.9, 0.3, h + 1.0), A + V((a, off, zc)), cm, r=0.12))
            else: out.append(rbox(name + "C", (0.3, 0.9, h + 1.0), A + V((off, a, zc)), cm, r=0.12))
    return out

def plank_floor(name, x0, x1, y0, y1, at):
    A = V(at)
    o = B.plane(name, x1 - x0, y1 - y0, A + V(((x0 + x1) / 2, (y0 + y1) / 2, 0.012)), B.img_mat("floor_planks", "floor_planks.png", (196, 146, 96)), rot=(0, 0, 0))
    return o

def fridge(A, R):
    """Холодильник у восточной стены, дверца на −X, петля у северного края. Внутри полки и подсветка."""
    sh = M("fridge", (214, 236, 242), 0.35); inn = M("fridge_in", (250, 252, 252), 0.4)
    x0, x1, y0, y1, zt = 12.6, 15.95, 9.6, 13.4, 8.2
    root = empty("Fridge", A + V(((x0 + x1) / 2, (y0 + y1) / 2, 0)))
    rb = lambda n, s, c, m, r=0.05: rbox(n, s, A + V(c), m, r=r, parent=root)
    rb("FrBack", (0.3, y1 - y0, zt), (x1 - 0.15, (y0 + y1) / 2, zt / 2), sh)
    for y in (y0 + 0.15, y1 - 0.15): rb("FrSide", (x1 - x0, 0.3, zt), ((x0 + x1) / 2, y, zt / 2), sh)
    rb("FrBase", (x1 - x0, y1 - y0, 0.6), ((x0 + x1) / 2, (y0 + y1) / 2, 0.3), sh)
    rb("FrTop", (x1 - x0, y1 - y0, 0.3), ((x0 + x1) / 2, (y0 + y1) / 2, zt - 0.15), sh)
    rb("FrLiner", (0.05, y1 - y0 - 0.6, zt - 0.9), (x1 - 0.32, (y0 + y1) / 2, zt / 2 + 0.15), inn, 0)
    for z in (2.9, 5.4): rb("FrShelf", (x1 - x0 - 0.9, y1 - y0 - 0.6, 0.1), ((x0 + x1) / 2 + 0.25, (y0 + y1) / 2, z), M("fr_shelf", (200, 230, 240), 0.1), 0.02)
    lt = bpy.data.lights.new("FridgeLight", "POINT"); lt.energy = 60; lt.shadow_soft_size = 0.5; lt.color = (0.9, 0.97, 1.0)
    lo = bpy.data.objects.new("FridgeLight", lt); bpy.context.collection.objects.link(lo); lo.location = A + V((x1 - 1.0, (y0 + y1) / 2, zt - 0.8)); keep_parent(lo, root)
    piv = empty("FridgeDoorPivot", A + V((x0 - 0.17, y1, 0.6)), root)
    rbox("FrDoor", (0.35, y1 - y0, zt - 0.6), A + V((x0 - 0.17, (y0 + y1) / 2, 0.6 + (zt - 0.6) / 2)), sh, r=0.1, parent=piv)
    rbox("FrHandle", (0.3, 0.3, 3.0), A + V((x0 - 0.5, y0 + 0.5, 4.6)), M("chrome", (190, 196, 204), 0.25), r=0.1, parent=piv)
    for i, (dy, dz, c) in enumerate(((1.4, 6.2, (240, 80, 80)), (2.4, 5.6, (80, 170, 240)), (1.9, 3.8, (250, 210, 60)))):
        rbox("FrMagnet", (0.1, 0.5, 0.5), A + V((x0 - 0.38, y0 + dy, dz)), M(f"mag{i}", c, 0.4), r=0.1, parent=piv)
    for z in (2.0, 4.5):    # полочки на внутренней стороне дверцы (внутри камеры, пока закрыто)
        rbox("FrBin", (0.4, y1 - y0 - 1.2, 0.5), A + V((x0 + 0.25, (y0 + y1) / 2, z)), M("fr_shelf", (200, 230, 240), 0.1), r=0.05, parent=piv)
    R["fridge"] = root; R["fridge_door"] = piv
    R["fridge_inside"] = A + V(((x0 + x1) / 2 + 0.2, (y0 + y1) / 2, 0.6))
    R["fridge_inside_size"] = (x1 - x0 - 0.9, y1 - y0 - 0.6, zt - 0.9)

def bathtub(A, R):
    """Ванна вдоль северной стены ванной: полая (дно + 4 борта), кран на восточном конце."""
    wm = M("porcelain", (250, 250, 252), 0.25)
    x0, x1, y0, y1, h = 7.4, 15.8, 19.4, 23.85, 2.7
    root = empty("Bathtub", A + V(((x0 + x1) / 2, (y0 + y1) / 2, 0.5)))
    rb = lambda n, s, c, r=0.2: rbox(n, s, A + V(c), wm, r=r, parent=root)
    rb("TubFloor", (x1 - x0, y1 - y0, 0.5), ((x0 + x1) / 2, (y0 + y1) / 2, 0.25), 0.15)
    for y in (y0 + 0.25, y1 - 0.25): rb("TubSide", (x1 - x0, 0.5, h), ((x0 + x1) / 2, y, h / 2))
    for x in (x0 + 0.25, x1 - 0.25): rb("TubEnd", (0.5, y1 - y0, h), (x, (y0 + y1) / 2, h / 2))
    rbox("TubWater", (x1 - x0 - 0.9, y1 - y0 - 0.9, 0.05), A + V(((x0 + x1) / 2, (y0 + y1) / 2, 0.55)), M("tub_in", (220, 238, 248), 0.2), r=0, parent=root)
    ch = M("chrome", (190, 196, 204), 0.25)
    rbox("TubTap", (1.2, 0.3, 0.3), A + V((x1 - 0.9, (y0 + y1) / 2, h + 0.9)), ch, r=0.1, parent=root)
    rbox("TubTapPost", (0.3, 0.3, 1.2), A + V((x1 - 0.3, (y0 + y1) / 2, h + 0.4)), ch, r=0.1, parent=root)
    rbox("TubRod", (x1 - x0, 0.12, 0.12), A + V(((x0 + x1) / 2, y0 + 0.1, 9.2)), ch, r=0.05, parent=root)
    R["bathtub"] = root; R["bathtub_inside"] = A + V(((x0 + x1) / 2, (y0 + y1) / 2, 0.5)); R["bathtub_inside_size"] = (x1 - x0 - 1.0, y1 - y0 - 1.0, h - 0.5)

def bed(A, R):
    """Кровать изголовьем к западной стене спальни. Матрас сверху z=2.4."""
    wd = M("bed_wood", (170, 116, 72), 0.7); x0, x1, y0, y1 = -15.9, -6.7, 16.2, 21.8; cy = (y0 + y1) / 2; top = 2.4
    root = empty("Bed", A + V(((x0 + x1) / 2, cy, top)))
    rb = lambda n, s, c, m, r=0.15: rbox(n, s, A + V(c), m, r=r, parent=root)
    rb("BedFrame", (x1 - x0, y1 - y0, 1.0), ((x0 + x1) / 2, cy, 1.0), wd, 0.1)
    for x in (x0 + 0.4, x1 - 0.4):
        for y in (y0 + 0.4, y1 - 0.4): rb("BedLeg", (0.5, 0.5, 0.5), (x, y, 0.25), wd, 0.05)
    rb("BedHead", (0.6, y1 - y0, 5.0), (x0 + 0.3, cy, 2.5), wd, 0.2)
    rb("BedFoot", (0.5, y1 - y0, 2.6), (x1 - 0.25, cy, 1.3), wd, 0.2)
    rb("Mattress", (x1 - x0 - 1.1, y1 - y0 - 0.2, 0.9), ((x0 + x1) / 2 + 0.05, cy, top - 0.45), M("mattress", (250, 250, 246), 0.8), 0.25)
    rb("Blanket", (5.6, y1 - y0, 0.3), (x1 - 3.4, cy, top + 0.1), M("blanket", (240, 120, 60), 0.85), 0.12)
    rb("BlanketFold", (0.8, y1 - y0 + 0.05, 0.4), (x1 - 6.0, cy, top + 0.2), M("blanket_w", (250, 250, 246), 0.85), 0.15)
    rb("Pillow", (1.6, 3.6, 0.7), (x0 + 1.6, cy, top + 0.3), M("pillow", (250, 250, 250), 0.85), 0.3)
    R["bed"] = root; R["bed_top_z"] = A.z + top
    R["bed_head"] = A + V((x0 + 1.6, cy, top)); R["bed_foot"] = A + V((x1 - 0.6, cy, top))

def build(origin=(0, 0, 0), outside=True, seed=5):
    A = V(origin); R = {}; marks = {}
    P = lambda x, y, z=0.0: A + V((x, y, z))
    # пол, цоколь, потолок
    rbox("HS_Slab", (X1 - X0 + 2 * T, Y1 - Y0 + 2 * T, 0.4), P(0, (Y0 + Y1) / 2, -0.2), M("found", (150, 146, 140), 0.85), r=0)
    rbox("HS_Found", (X1 - X0 + 2 * T + 0.4, Y1 - Y0 + 2 * T + 0.4, -GROUND - 0.4), P(0, (Y0 + Y1) / 2, (GROUND - 0.4) / 2), M("found", (150, 146, 140), 0.85), r=0)
    plank_floor("HS_FloorLiving", X0, 4.0, Y0, SPLIT_Y, A)
    plank_floor("HS_FloorBed", X0, SPLIT_X, SPLIT_Y, Y1, A)
    B.plane("HS_TileKitchen", X1 - 4.0, SPLIT_Y, P((X1 + 4.0) / 2, SPLIT_Y / 2, 0.012), B.img_mat("tile_kitchen", "tile_kitchen.png", (240, 230, 220)), rot=(0, 0, 0))
    B.plane("HS_TileBath", X1 - SPLIT_X, Y1 - SPLIT_Y, P((X1 + SPLIT_X) / 2, (SPLIT_Y + Y1) / 2, 0.012), B.img_mat("tile_bath", "tile_bath.png", (200, 235, 225)), rot=(0, 0, 0))
    R["ceiling"] = rbox("HS_Ceiling", (X1 - X0 + 2 * T, Y1 - Y0 + 2 * T, 0.4), P(0, (Y0 + Y1) / 2, H + 0.2), M("kh_ceil", (255, 240, 214), 0.85), r=0)
    # наружные стены по комнатам (цвет изнутри — цвет комнаты), с проёмами
    wm = {k: M(f"khw_{k}", c, 0.8) for k, c in COL.items()}
    lw = (-12.5, -6.5, 2.8, 8.2); kw = (8.0, 12.0, 3.6, 7.8); bw = (-11.5, -5.5, 3.4, 8.2); tw = (10.5, 13.5, 6.0, 8.6); ew = (3.0, 8.0, 4.6, 8.2)
    B.wall("HS_S_liv", "x", -T / 2, T, X0 - T, -3.0, 0, H, wm["living"], [lw], at=A)
    B.wall("HS_S_ent", "x", -T / 2, T, -3.0, 4.0, 0, H, wm["living"], [DOOR], at=A)
    B.wall("HS_S_kit", "x", -T / 2, T, 4.0, X1 + T, 0, H, wm["kitchen"], [kw], at=A)
    B.wall("HS_N_bed", "x", Y1 + T / 2, T, X0 - T, SPLIT_X, 0, H, wm["bed"], [bw], at=A)
    B.wall("HS_N_bath", "x", Y1 + T / 2, T, SPLIT_X, X1 + T, 0, H, wm["bath"], [tw], at=A)
    B.wall("HS_W_liv", "y", X0 - T / 2, T, Y0, SPLIT_Y, 0, H, wm["living"], [], at=A)
    B.wall("HS_W_bed", "y", X0 - T / 2, T, SPLIT_Y, Y1, 0, H, wm["bed"], [], at=A)
    B.wall("HS_E_kit", "y", X1 + T / 2, T, Y0, SPLIT_Y, 0, H, wm["kitchen"], [ew], at=A)
    B.wall("HS_E_bath", "y", X1 + T / 2, T, SPLIT_Y, Y1, 0, H, wm["bath"], [], at=A)
    for nm, axis, fx, a0, a1, z0, z1, inw, cur in (("HS_WinLiv", "x", -T / 2, *lw, 1, (250, 200, 90)), ("HS_WinKit", "x", -T / 2, *kw, 1, None),
                                                    ("HS_WinBed", "x", Y1 + T / 2, *bw, -1, (90, 140, 220)), ("HS_WinBath", "x", Y1 + T / 2, *tw, -1, None),
                                                    ("HS_WinKitE", "y", X1 + T / 2, *ew, -1, (240, 120, 110))):
        win_hole(nm, axis, fx, a0, a1, z0, z1, inw, A, cur)
    # перегородки (два слоя — каждая сторона своего цвета), широкие проёмы
    bed_open = (-7.5, -1.5, 0.0, 8.0); bath_open = (5.0, 10.5, 0.0, 8.0)
    B.wall("HS_P_livS", "x", SPLIT_Y - 0.075, 0.15, X0, 4.0, 0, H, wm["living"], [bed_open, bath_open], at=A)
    B.wall("HS_P_kitS", "x", SPLIT_Y - 0.075, 0.15, 4.0, X1, 0, H, wm["kitchen"], [bath_open], at=A)
    B.wall("HS_P_bedN", "x", SPLIT_Y + 0.075, 0.15, X0, SPLIT_X, 0, H, wm["bed"], [bed_open], at=A)
    B.wall("HS_P_bathN", "x", SPLIT_Y + 0.075, 0.15, SPLIT_X, X1, 0, H, wm["bath"], [bath_open], at=A)
    B.wall("HS_P_midW", "y", SPLIT_X - 0.075, 0.15, SPLIT_Y + 0.15, Y1, 0, H, wm["bed"], [], at=A)
    B.wall("HS_P_midE", "y", SPLIT_X + 0.075, 0.15, SPLIT_Y + 0.15, Y1, 0, H, wm["bath"], [], at=A)
    tr = M("trim", (250, 250, 248), 0.5)
    for (a0, a1, _, z1) in (bed_open, bath_open):           # наличники проёмов
        rbox("HS_OpenHead", (a1 - a0 + 0.6, 0.5, 0.4), P((a0 + a1) / 2, SPLIT_Y, z1 + 0.2), tr, r=0.05)
        for x in (a0 - 0.15, a1 + 0.15): rbox("HS_OpenJamb", (0.3, 0.5, z1), P(x, SPLIT_Y, z1 / 2), tr, r=0.05)
    # плинтусы по периметру комнат
    for (x0, x1, y) in ((X0, -1.7, 0.08), (1.7, X1, 0.08), (X0, X1, Y1 - 0.08), (X0, -7.6, SPLIT_Y - 0.23), (-1.4, 4.9, SPLIT_Y - 0.23), (10.6, X1, SPLIT_Y - 0.23)):
        rbox("HS_Base", (x1 - x0, 0.16, 0.5), P((x0 + x1) / 2, y, 0.25), tr, r=0)
    for (x, y0, y1) in ((X0 + 0.08, Y0, Y1), (X1 - 0.08, Y0, Y1)):
        rbox("HS_Base", (0.16, y1 - y0, 0.5), P(x, (y0 + y1) / 2, 0.25), tr, r=0)
    # ---------------- входная дверь (петля на −X, +угол → внутрь) + проём
    for x in (DOOR[0] - 0.25, DOOR[1] + 0.25): rbox("HS_DoorJamb", (0.5, T + 0.3, DOOR[3] + 0.2), P(x, -T / 2, DOOR[3] / 2 + 0.1), tr, r=0.05)
    rbox("HS_DoorHead", (DOOR[1] - DOOR[0] + 1.0, T + 0.3, 0.5), P(0, -T / 2, DOOR[3] + 0.25), tr, r=0.05)
    piv = empty("HS_DoorPivot", P(DOOR[0] + 0.12, -T / 2, 0)); R["door_pivot"] = piv
    R["door"] = rbox("HS_Door", (2.95, 0.25, 7.35), P(0.0, -T / 2, 3.7), M("front_door", (220, 60, 60), 0.5), r=0.06, parent=piv)
    for s in (-1, 1):
        for pz in (1.0, 4.3): rbox("HS_DoorPanel", (2.2, 0.08, 2.6), P(0.0, -T / 2 + s * 0.15, pz + 1.3), M("front_door_dk", (190, 46, 50), 0.5), r=0.05, parent=piv)
        rbox("HS_Knob", (0.35, 0.3, 0.35), P(1.05, -T / 2 + s * 0.25, 3.6), M("brass", (230, 190, 80), 0.3), r=0.12, parent=piv)
    B.plane("HS_Mat", 3.4, 1.8, P(0, 1.6, 0.03), B.img_mat("doormat", "doormat.png", (150, 100, 60)), rot=(0, 0, math.pi))
    # ---------------- прихожая: вешалка, обувница, картина
    rbox("HS_CoatRack", (0.3, 0.3, 6.5), P(-4.2, 1.0, 3.25), M("wood", (176, 120, 72), 0.7), r=0.08)
    rbox("HS_CoatRackBase", (1.4, 1.4, 0.2), P(-4.2, 1.0, 0.1), M("wood", (176, 120, 72), 0.7), r=0.06)
    rbox("HS_Coat", (1.2, 0.8, 2.4), P(-4.2, 1.3, 4.7), M("coat", (240, 180, 60), 0.85), r=0.3)
    rbox("HS_ShoeRack", (2.8, 1.2, 1.4), P(3.0, 0.75, 0.7), M("wood", (176, 120, 72), 0.7), r=0.08)
    for i, c in enumerate(((60, 60, 70), (240, 240, 240))): rbox("HS_Shoe", (0.8, 1.0, 0.45), P(2.3 + i * 1.2, 0.8, 1.62), M(f"shoe{i}", c, 0.6), r=0.15)
    # ---------------- гостиная: ТВ на тумбе у западной стены, диван лицом к ТВ, столик, ковёр
    rbox("HS_TVStand", (1.8, 7.5, 2.2), P(X0 + 0.95, 7.0, 1.1), M("tvstand", (120, 86, 60), 0.7), r=0.1)
    rbox("HS_TV", (0.4, 7.6, 4.5), P(X0 + 0.9, 7.0, 2.2 + 0.3 + 2.25), M("tv", (34, 36, 44), 0.35), r=0.12)
    rbox("HS_TVFoot", (1.0, 2.0, 0.3), P(X0 + 0.9, 7.0, 2.35), M("tv", (34, 36, 44), 0.35), r=0.05)
    scr = B.plane("HS_TVScreen", 7.0, 3.9, P(X0 + 1.12, 7.0, 4.75), B.img_mat("tv_idle", "tv_idle.png", (40, 110, 200), emit=1.0), rot=(math.radians(90), 0, math.radians(90)))
    R["tv_screen"] = scr
    sm = M("sofa", (90, 120, 200), 0.85); sx = -6.4
    rbox("HS_SofaSeat", (3.4, 10.0, 1.2), P(sx, 7.0, 1.4), sm, r=0.35)
    rbox("HS_SofaBase", (3.4, 10.0, 0.9), P(sx, 7.0, 0.45), M("sofa_dk", (70, 96, 170), 0.85), r=0.2)
    rbox("HS_SofaBack", (1.0, 10.0, 4.4), P(sx + 1.7, 7.0, 2.2), sm, r=0.4)
    for y in (1.6, 12.4): rbox("HS_SofaArm", (3.8, 1.0, 3.0), P(sx + 0.2, y, 1.5), sm, r=0.4)
    for i, y in enumerate((4.6, 9.4)): rbox("HS_Cushion", (0.6, 2.0, 2.0), P(sx + 0.95, y, 3.0), M(f"cush{i}", ((250, 200, 80), (240, 110, 120))[i], 0.85), r=0.3, rot=(0, math.radians(-15), 0))
    rbox("HS_CoffeeTable", (2.6, 4.6, 0.3), P(-10.4, 7.0, 1.75), M("wood", (176, 120, 72), 0.7), r=0.08)
    for dx in (-1, 1):
        for dy in (-1, 1): rbox("HS_CTLeg", (0.25, 0.25, 1.6), P(-10.4 + dx * 1.1, 7.0 + dy * 2.1, 0.8), M("wood", (176, 120, 72), 0.7), r=0.05)
    B.plane("HS_RugLiving", 8.0, 11.0, P(-10.0, 7.0, 0.025), B.img_mat("rug_living", "rug_living.png", (200, 80, 70)), rot=(0, 0, math.pi / 2))
    rbox("HS_FloorLampPole", (0.25, 0.25, 6.0), P(-14.8, 12.8, 3.0), M("pole", (70, 74, 84), 0.4), r=0.05)
    rbox("HS_FloorLampShade", (1.5, 1.5, 1.3), P(-14.8, 12.8, 6.4), M("shade", (255, 240, 200), 0.7), r=0.3)
    rbox("HS_PlantPot", (1.4, 1.4, 1.4), P(-14.8, 1.2, 0.7), M("pot", (220, 110, 70), 0.7), r=0.25)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.4, location=P(-14.8, 1.2, 2.5)); bpy.context.object.data.materials.append(M("leaf", (90, 175, 80), 0.85))
    B.plane("HS_PicLiving", 4.4, 3.3, P(-10.0, SPLIT_Y - 0.17, 6.4), B.img_mat("pic_sunset", "pic_sunset.png", (250, 170, 120)))
    # ---------------- кухня: шкафы вдоль восточной стены, мойка, плита, верхние шкафы, стол с двумя стульями
    cab = M("cabinet", (150, 210, 200), 0.6); top = M("counter", (240, 240, 236), 0.4)
    rbox("HS_Counter", (2.4, 9.1, 3.0), P(X1 - 1.25, 4.85, 1.5), cab, r=0.08)
    rbox("HS_CounterTop", (2.7, 9.2, 0.25), P(X1 - 1.35, 4.85, 3.12), top, r=0.06)
    for y in (1.4, 3.8, 6.2, 8.6): rbox("HS_CabLine", (0.06, 0.08, 2.4), P(X1 - 2.48, y - 1.2 + 1.2, 1.5), M("cab_dk", (110, 170, 160), 0.6), r=0)
    rbox("HS_Sink", (1.6, 2.6, 0.1), P(X1 - 1.3, 3.6, 3.25), M("sink", (150, 156, 166), 0.25), r=0.05)
    rbox("HS_Faucet", (0.25, 0.25, 1.2), P(X1 - 0.4, 3.6, 3.8), M("chrome", (190, 196, 204), 0.25), r=0.08)
    rbox("HS_FaucetArm", (0.9, 0.22, 0.22), P(X1 - 0.8, 3.6, 4.35), M("chrome", (190, 196, 204), 0.25), r=0.08)
    rbox("HS_Stove", (2.5, 2.8, 0.12), P(X1 - 1.35, 7.6, 3.28), M("stove", (40, 40, 46), 0.4), r=0.05)
    for dy in (-0.65, 0.65):
        for dx in (-0.6, 0.5):
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.4, depth=0.05, location=P(X1 - 1.35 + dx, 7.6 + dy, 3.36))
            bpy.context.object.data.materials.append(M("burner", (90, 90, 96), 0.5))
    for (y0, y1) in ((0.3, 2.7), (8.4, 9.4)):
        rbox("HS_Upper", (1.4, y1 - y0, 3.0), P(X1 - 0.75, (y0 + y1) / 2, 7.6), cab, r=0.08)
    rbox("HS_KTable", (4.0, 4.0, 0.3), P(8.5, 5.5, 3.25), M("ktable", (250, 250, 246), 0.5), r=0.1)
    rbox("HS_KTableLeg", (0.5, 0.5, 3.1), P(8.5, 5.5, 1.55), M("pole", (70, 74, 84), 0.4), r=0.1)
    rbox("HS_KTableFoot", (2.0, 2.0, 0.15), P(8.5, 5.5, 0.08), M("pole", (70, 74, 84), 0.4), r=0.05)
    for s in (-1, 1):
        cx = 8.5 + s * 3.0
        rbox("HS_Chair", (1.8, 1.8, 0.3), P(cx, 5.5, 2.0), M("chair", (240, 120, 60), 0.6), r=0.1)
        rbox("HS_ChairBack", (0.3, 1.8, 2.2), P(cx + s * 0.85, 5.5, 3.2), M("chair", (240, 120, 60), 0.6), r=0.1)
        for dx in (-0.7, 0.7):
            for dy in (-0.7, 0.7): rbox("HS_ChairLeg", (0.2, 0.2, 1.9), P(cx + dx, 5.5 + dy, 0.95), M("pole", (70, 74, 84), 0.4), r=0.04)
    fridge(A, R)
    # ---------------- ванная: ванна, унитаз, раковина с зеркалом, коврик
    bathtub(A, R)
    pm = M("porcelain", (250, 250, 252), 0.25)
    rbox("HS_ToiletTank", (2.2, 0.9, 2.4), P(4.4, Y1 - 0.5, 3.0), pm, r=0.2)
    rbox("HS_ToiletBowl", (1.8, 2.2, 1.9), P(4.4, Y1 - 1.9, 0.95), pm, r=0.5)
    rbox("HS_ToiletSeat", (1.9, 2.3, 0.2), P(4.4, Y1 - 1.95, 1.95), M("seat", (240, 240, 236), 0.4), r=0.08)
    rbox("HS_Vanity", (1.9, 3.2, 3.0), P(SPLIT_X + 1.1, 17.6, 1.5), M("vanity", (240, 240, 236), 0.5), r=0.08)
    rbox("HS_Basin", (1.4, 2.2, 0.15), P(SPLIT_X + 1.2, 17.6, 3.08), M("sink", (150, 156, 166), 0.25), r=0.05)
    rbox("HS_Mirror", (0.08, 2.8, 3.2), P(SPLIT_X + 0.2, 17.6, 6.0), M("mirror", (200, 230, 245), 0.05), r=0.02)
    rbox("HS_MirrorFrame", (0.06, 3.2, 3.6), P(SPLIT_X + 0.17, 17.6, 6.0), tr, r=0.02)
    B.plane("HS_BathMat", 3.0, 1.8, P(11.6, 18.3, 0.03), M("bathmat", (240, 150, 170), 0.9), rot=(0, 0, 0))
    rbox("HS_TowelBar", (2.4, 0.15, 0.15), P(9.0, Y1 - 0.15, 5.5), M("chrome", (190, 196, 204), 0.25), r=0.05)
    rbox("HS_Towel", (2.0, 0.2, 2.6), P(9.0, Y1 - 0.3, 4.4), M("towel", (250, 200, 90), 0.9), r=0.08)
    # ---------------- спальня: кровать, тумбочка с лампой, постер, стол с монитором, ковёр
    bed(A, R)
    rbox("HS_Night", (2.0, 1.8, 2.4), P(X0 + 1.2, Y1 - 1.1, 1.2), M("bed_wood", (170, 116, 72), 0.7), r=0.12)
    rbox("HS_NightDrawer", (0.08, 1.4, 0.7), P(X0 + 2.22, Y1 - 1.1, 1.6), M("bed_wood_dk", (140, 94, 58), 0.7), r=0.02)
    rbox("HS_LampBase", (0.7, 0.7, 1.2), P(X0 + 1.2, Y1 - 1.1, 3.0), M("lampbase", (250, 200, 80), 0.5), r=0.2)
    rbox("HS_LampShade", (1.3, 1.3, 1.0), P(X0 + 1.2, Y1 - 1.1, 4.0), M("shade", (255, 240, 200), 0.7), r=0.25)
    lt = bpy.data.lights.new("HS_NightLamp", "POINT"); lt.energy = 40; lt.color = (1.0, 0.85, 0.6); lt.shadow_soft_size = 0.6
    lo = bpy.data.objects.new("HS_NightLamp", lt); bpy.context.collection.objects.link(lo); lo.location = P(X0 + 1.2, Y1 - 1.1, 4.0)
    R["nightstand"] = P(X0 + 1.2, Y1 - 1.1, 2.4); R["night_lamp"] = lo
    B.plane("HS_Poster", 3.3, 4.4, P(X0 + 0.02, 19.0, 7.3), B.img_mat("poster_rocket", "poster_rocket.png", (34, 30, 80)), rot=(math.radians(90), 0, math.radians(90)))
    rbox("HS_Desk", (1.8, 5.0, 0.3), P(SPLIT_X - 1.05, 19.6, 3.2), M("desk", (250, 250, 246), 0.5), r=0.08)
    for y in (17.4, 21.8): rbox("HS_DeskLeg", (1.6, 0.3, 3.05), P(SPLIT_X - 1.05, y, 1.53), M("desk", (250, 250, 246), 0.5), r=0.05)
    rbox("HS_Monitor", (0.25, 3.0, 1.8), P(SPLIT_X - 0.5, 19.6, 4.6), M("tv", (34, 36, 44), 0.35), r=0.08)
    rbox("HS_DeskChair", (1.8, 1.8, 0.35), P(SPLIT_X - 3.0, 19.6, 2.0), M("chair_r", (220, 50, 60), 0.6), r=0.15)
    rbox("HS_DeskChairBack", (0.3, 1.8, 2.4), P(SPLIT_X - 3.85, 19.6, 3.3), M("chair_r", (220, 50, 60), 0.6), r=0.12)
    rbox("HS_DeskChairPost", (0.3, 0.3, 1.8), P(SPLIT_X - 3.0, 19.6, 0.9), M("pole", (70, 74, 84), 0.4), r=0.05)
    B.plane("HS_RugBed", 6.0, 7.5, P(-4.6, 19.2, 0.025), B.img_mat("rug_bed", "rug_bed.png", (90, 140, 210)), rot=(0, 0, math.pi / 2))
    # ---------------- свет под потолком (мягкие прямоугольники) — без него комнаты в тени
    R["lights"] = [lo]
    for nm, (x, y, sx_, sy_, e) in {"Liv": (-9.5, 7, 10, 9, 900), "Kit": (9, 7, 10, 9, 900), "Bed": (-7, 19, 10, 6, 600), "Bath": (9, 19, 9, 6, 500)}.items():
        lt = bpy.data.lights.new(f"HS_Ceil{nm}", "AREA"); lt.shape = "RECTANGLE"; lt.size = sx_; lt.size_y = sy_; lt.energy = e; lt.color = (1.0, 0.86, 0.68)   # тёплый: гасит синеву от неба в окнах
        lo = bpy.data.objects.new(f"HS_Ceil{nm}", lt); bpy.context.collection.objects.link(lo); lo.location = P(x, y, H - 0.4); R["lights"].append(lo)
        rbox(f"HS_CeilLamp{nm}", (2.0, 2.0, 0.3), P(x, y, H - 0.15), M("lampglow", (255, 244, 200), 0.3), r=0.1)
    # ---------------- снаружи (видно в окна и дверь)
    if outside: _outside(A, seed)
    # ---------------- анкеры
    marks["porch"] = P(0, -3.0, 0)                   # курьер/гость за дверью, лицом к +Y
    marks["entry"] = P(0, 3.4, 0)
    marks["living"] = P(-9.0, 10.8, 0)                # между диваном и ТВ
    marks["sofa_seats"] = [P(sx - 0.3, 4.6, 2.0), P(sx - 0.3, 9.4, 2.0)]   # сидя, лицом к −X (поворот −90°)
    marks["tv_front"] = P(-12.0, 7.0, 0)
    marks["kitchen"] = P(7.0, 10.0, 0)
    marks["fridge"] = P(9.2, 11.0, 0)                 # перед холодильником, лицом к +X (поворот +90°)
    marks["kitchen_table"] = [P(8.5 - 3.0, 5.5, 2.15), P(8.5 + 3.0, 5.5, 2.15)]
    marks["bath"] = P(11.0, 17.0, 0)                  # перед ванной, лицом к +Y (поворот 180°)
    marks["bedroom"] = P(-5.0, 17.5, 0)
    marks["bed_side"] = P(-10.5, 15.4, 0)             # у кровати, лицом к +Y (поворот 180°)
    marks["desk"] = P(SPLIT_X - 3.0, 19.6, 2.15)
    R["marks"] = marks
    R["rooms"] = {"living": ((X0, -3.0), (Y0, SPLIT_Y)), "entry": ((-3.0, 4.0), (Y0, SPLIT_Y)), "kitchen": ((4.0, X1), (Y0, SPLIT_Y)),
                  "bedroom": ((X0, SPLIT_X), (SPLIT_Y, Y1)), "bath": ((SPLIT_X, X1), (SPLIT_Y, Y1))}
    R["rooms"] = {k: ((A.x + a[0], A.x + a[1]), (A.y + b[0], A.y + b[1])) for k, (a, b) in R["rooms"].items()}
    R["ceiling_z"] = A.z + H; R["floor_z"] = A.z
    return R

def _outside(A, seed):
    """Крыльцо, газон, улица с домами напротив, задний двор с забором, деревья и холмы до горизонта."""
    rnd = random.Random(seed); P = lambda x, y, z=0.0: A + V((x, y, z))
    rbox("HS_Ground", (2600, 2600, 1), P(0, 0, GROUND - 0.5), M("grass", (110, 190, 90), 0.9), r=0)
    wood = M("porch_wood", (176, 120, 72), 0.75)
    rbox("HS_Porch", (X1 - X0 + 1.0, 6.0, -GROUND), P(0, -T - 3.0, GROUND / 2), wood, r=0.05)
    for j in range(2): rbox("HS_Step", (5.0, 1.0, -GROUND * (2 - j) / 3), P(0, -T - 6.5 - j, GROUND - GROUND * (2 - j) / 6), wood, r=0.04)
    for x in (X0 + 0.3, -3.0, 3.0, X1 - 0.3): rbox("HS_PorchPost", (0.6, 0.6, H + 0.6), P(x, -T - 5.7, (H + 0.6) / 2), M("trim", (250, 250, 248), 0.5), r=0.08)
    rbox("HS_PorchRoof", (X1 - X0 + 1.6, 6.8, 0.5), P(0, -T - 3.0, H + 0.85), M("trim", (250, 250, 248), 0.5), r=0.08)
    rbox("HS_Walk", (5.0, 12.0, 0.06), P(0, -T - 14.0, GROUND + 0.03), M("conc", (205, 202, 196), 0.85), r=0)
    # улица перед домом (вдоль X) и южный ряд домов фасадами к нам
    yr = -32.0
    rbox("HS_Road", (2400, 14, 0.1), P(0, yr, GROUND + 0.05), M("asphalt", (78, 80, 88), 0.85), r=0)
    for sy in (-1, 1): rbox("HS_Sidewalk", (2400, 4, 0.3), P(0, yr + sy * 9.4, GROUND + 0.15), M("walk", (214, 210, 202), 0.85), r=0)
    dash = rbox("HS_Dash", (3.0, 0.3, 0.02), P(-1200, yr, GROUND + 0.11), M("roadline_y", (250, 200, 50), 0.6), r=0)
    a = dash.modifiers.new("arr", "ARRAY"); a.count = 400; a.relative_offset_displace = (2.0, 0, 0)
    protos = [B.house_proto(k, at=(0, 0, -300 - k * 40)) for k in range(5)]
    for p, _ in protos: p.hide_render = True; p.hide_viewport = True
    trees = [B.tree_proto("round"), B.tree_proto("pine")]
    for t in trees: t.hide_render = True; t.hide_viewport = True
    for k in range(-6, 7):        # дома напротив (через улицу) и соседи слева/справа
        B.place(protos[rnd.randrange(5)][0], P(k * 42 + 21, yr - 22, GROUND), rz=math.pi)
        if k != 0: B.place(protos[rnd.choice((0, 1, 3))][0], P(k * 42, -T, GROUND), rz=0.0)
        B.place(trees[rnd.random() < 0.3], P(k * 42 + rnd.uniform(-14, 14), yr - 14, GROUND), rz=rnd.uniform(0, 6), s=rnd.uniform(0.8, 1.1))
    plank = B.plank_proto(); plank.hide_render = True; plank.hide_viewport = True
    for (x0, y, rz, n) in ((-26, Y1 + 26, 0.0, 7), (26, -T, math.pi / 2, 6), (-26, Y1 + 26, -math.pi / 2, 6)):   # двор: забор и соседний забор
        f = B.place(plank, P(x0, y, GROUND), rz=rz); a = f.modifiers.new("arr", "ARRAY"); a.count = n
        a.use_relative_offset = False; a.use_constant_offset = True; a.constant_offset_displace = (8.0, 0, 0)
    for i in range(10):
        B.place(trees[i % 2], P(rnd.uniform(-60, 60), rnd.uniform(Y1 + 30, Y1 + 60), GROUND), rz=rnd.uniform(0, 6), s=rnd.uniform(1.0, 1.6))
    for k in range(-4, 5):        # задний ряд (за забором двора)
        B.place(protos[rnd.randrange(5)][0], P(k * 42 + 10, Y1 + 75, GROUND), rz=math.pi)
    for i, (x, y) in enumerate(((22, 4), (24, 18), (-24, 10), (-23, 20))):   # деревья у боковых окон
        B.place(trees[0], P(x, y, GROUND), rz=i, s=1.0)
    def skip(x, y):
        x -= A.x; y -= A.y
        return abs(y - yr) < 12 or (abs(x) < 280 and -70 < y < Y1 + 85)
    B.surroundings(A + V((0, 0, GROUND)), r0=90, r1=900, n_trees=200, seed=seed + 1, protos=trees, skip=skip)
