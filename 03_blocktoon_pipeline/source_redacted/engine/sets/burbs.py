# burbs.py — общие детали пригорода для сетов: дома-прототипы, деревья,
# заборы, фонари, почтовые ящики, машины, стены с проёмами. Повторяемое склеиваем в один меш (bake) и
# расставляем связанными копиями (obj.copy() — общий меш), чтобы не раздувать сцену.
#   import burbs as B; tree = B.tree_proto(); B.place(tree, (x, y, 0), rz=0.3, s=1.2)
# Оси: Z вверх. Фасад дома-прототипа смотрит в −Y, локальный (0,0,0) — центр фасада на уровне земли.
import bpy, math, os, random
from mathutils import Vector, Matrix
import cast, settings
from rig import rbox, empty, keep_parent

V = Vector; M = cast.matte
TEX = settings.TEX_DIR    # текстуры от sets/suburb_tex.py (системный python + PIL)

# ------------------------------------------------------------------ служебное
def bake(objs, name, origin=(0, 0, 0)):
    """Склеивает детали в один меш с применёнными модификаторами; origin — точка привязки (мир)."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.convert(target="MESH")
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = name
    bpy.context.view_layer.update()
    # перенос точки привязки: меш в мировых координатах → сдвиг к origin
    o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4)
    o.data.transform(Matrix.Translation(-V(origin))); o.location = V(origin)
    o.select_set(False)
    return o

def place(proto, loc, rz=0.0, s=1.0, name=None):
    """Связанная копия прототипа (общий меш)."""
    c = proto.copy(); c.name = name or proto.name + "_c"
    bpy.context.collection.objects.link(c)
    c.location = V(loc); c.rotation_euler = (0, 0, rz); c.scale = (s, s, s)
    c.hide_render = False; c.hide_viewport = False          # прототипы скрыты — копии видимы
    return c

def mesh_obj(name, verts, faces, mat, loc=(0, 0, 0), smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.location = V(loc)
    me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o

def prism_roof(name, w, d, h, z0, mat, loc=(0, 0, 0), over=1.0):
    """Двускатная крыша: конёк вдоль X. loc — центр основания."""
    W, D = w / 2 + over, d / 2 + over
    vs = [(-W, -D, 0), (W, -D, 0), (W, D, 0), (-W, D, 0), (-W, 0, h), (W, 0, h)]
    fs = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
    return mesh_obj(name, vs, fs, mat, V(loc) + V((0, 0, z0)))

def img_mat(name, fname, fallback, emit=0.0):
    """Материал с картинкой из sets/tex (если файла нет — ровный цвет)."""
    p = os.path.join(TEX, fname)
    if not os.path.exists(p): return M(name, fallback)
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(p, check_existing=True)
    nt.links.new(tx.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.6
    if emit:
        try:
            nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
        except KeyError: pass
    return m

def plane(name, w, h, loc, mat, rot=(math.radians(90), 0, 0)):
    """Плоскость w×h (по умолчанию вертикальная, лицом к −Y)."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = (w, h, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    return o

def wall(name, axis, fixed, t, a0, a1, z0, z1, mat, holes=(), parent=None, at=(0, 0, 0)):
    """Стена с проёмами. axis="x": стена вдоль X на y=fixed (толщина t по Y); axis="y": вдоль Y на x=fixed.
    holes: [(a_from, a_to, z_from, z_to)] — окна/двери. Все числа — относительно at.
    Возвращает список кусков (без скруглений — стыки не видны)."""
    cuts = sorted({a0, a1} | {h[0] for h in holes} | {h[1] for h in holes})
    cuts = [c for c in cuts if a0 <= c <= a1]; out = []
    for i in range(len(cuts) - 1):
        ca, cb = cuts[i], cuts[i + 1]
        if cb - ca < 1e-4: continue
        mid = (ca + cb) / 2
        hz = sorted((h[2], h[3]) for h in holes if h[0] <= mid <= h[1])
        z = z0; spans = []
        for hz0, hz1 in hz:
            if hz0 > z: spans.append((z, hz0))
            z = max(z, hz1)
        if z < z1: spans.append((z, z1))
        for sz0, sz1 in spans:
            if sz1 - sz0 < 1e-4: continue
            if axis == "x": size, loc = (cb - ca, t, sz1 - sz0), (mid, fixed, (sz0 + sz1) / 2)
            else: size, loc = (t, cb - ca, sz1 - sz0), (fixed, mid, (sz0 + sz1) / 2)
            out.append(rbox(f"{name}{len(out)}", size, V(loc) + V(at), mat, r=0, parent=parent))
    return out

def glass_see(name="glass_see", rgb=(170, 215, 245), alpha=0.22):
    """Полупрозрачное стекло: сквозь окно видно, что за ним (Eevee, режим BLENDED)."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = cast.srgb(*rgb); b.inputs["Roughness"].default_value = 0.05
    b.inputs["Alpha"].default_value = alpha
    try: m.surface_render_method = "BLENDED"
    except Exception: pass
    return m

def window(name, cx, cy, z0, w, h, axis="x", face=-1, frame=(250, 250, 248), glass=(150, 200, 235), mullion=True):
    """Рама + стекло + переплёт на фасаде. face=−1 — наружу в −Y (для axis="x"), +1 — в +Y; для axis="y" — по X.
    Возвращает список деталей (для bake) — рама стоит перед стеной на cy."""
    fr = M("trim", frame, 0.5); gl = M(f"glass{glass}", glass, 0.15); out = []
    if axis == "x":
        out.append(rbox(name + "F", (w + 0.5, 0.3, h + 0.5), V((cx, cy + face * 0.1, z0 + h / 2)), fr, r=0.06))
        out.append(rbox(name + "G", (w, 0.1, h), V((cx, cy + face * 0.27, z0 + h / 2)), gl, r=0))
        if mullion:
            out.append(rbox(name + "Mv", (0.18, 0.12, h), V((cx, cy + face * 0.33, z0 + h / 2)), fr, r=0))
            out.append(rbox(name + "Mh", (w, 0.12, 0.18), V((cx, cy + face * 0.33, z0 + h / 2)), fr, r=0))
        out.append(rbox(name + "Sill", (w + 0.9, 0.6, 0.22), V((cx, cy + face * 0.3, z0 - 0.2)), fr, r=0.05))
    else:
        out.append(rbox(name + "F", (0.3, w + 0.5, h + 0.5), V((cx + face * 0.1, cy, z0 + h / 2)), fr, r=0.06))
        out.append(rbox(name + "G", (0.1, w, h), V((cx + face * 0.27, cy, z0 + h / 2)), gl, r=0))
        if mullion:
            out.append(rbox(name + "Mv", (0.12, 0.18, h), V((cx + face * 0.33, cy, z0 + h / 2)), fr, r=0))
            out.append(rbox(name + "Mh", (0.12, w, 0.18), V((cx + face * 0.33, cy, z0 + h / 2)), fr, r=0))
        out.append(rbox(name + "Sill", (0.6, w + 0.9, 0.22), V((cx + face * 0.3, cy, z0 - 0.2)), fr, r=0.05))
    return out

# ------------------------------------------------------------------ дома
HOUSE_STYLES = [   # стена, крыша, дверь, ширина, высота стен, этажей
    dict(wall=(150, 190, 235), roof=(70, 80, 110), door=(230, 190, 60), w=22, h=11.5, floors=1, garage=False),
    dict(wall=(250, 214, 160), roof=(170, 70, 60), door=(60, 120, 170), w=22, h=19.5, floors=2, garage=False),
    dict(wall=(180, 225, 205), roof=(90, 70, 60), door=(220, 70, 80), w=26, h=12.0, floors=1, garage=True),
    dict(wall=(245, 170, 160), roof=(80, 84, 96), door=(250, 250, 248), w=22, h=19.5, floors=2, garage=False),
    dict(wall=(236, 236, 226), roof=(60, 110, 90), door=(200, 60, 60), w=24, h=11.5, floors=1, garage=True),
]
HOUSE_D = 18.0         # глубина дома
FOUND = 0.8            # цоколь: пол дома/порог двери на этой высоте

def house_proto(k, at=(0, 0, 0), drive=11.0):
    """Дом-прототип стиля k, склеенный в один меш. Фасад на y=at.y, смотрит в −Y.
    drive — длина подъездной дорожки/тропинки до тротуара. Возвращает (obj, door_local) — door_local: где стоит гость у двери."""
    st = HOUSE_STYLES[k % len(HOUSE_STYLES)]; A = V(at); w, h, d = st["w"], st["h"], HOUSE_D
    wallm = M(f"hwall{k}", st["wall"], 0.75); roofm = M(f"hroof{k}", st["roof"], 0.7); P = []
    P.append(rbox("hb", (w, d, h), A + V((0, d / 2, h / 2)), wallm, r=0.12))
    P.append(rbox("hf", (w + 0.4, d + 0.4, FOUND), A + V((0, d / 2, FOUND / 2)), M("found", (150, 146, 140), 0.85), r=0.06))
    P.append(prism_roof("hr", w, d, 6.5 if st["floors"] == 1 else 7.5, h, roofm, A + V((0, d / 2, 0))))
    P.append(rbox("hch", (2.0, 2.0, 5.0), A + V((w * 0.28, d * 0.62, h + 4.5)), M("brick", (170, 90, 70), 0.85), r=0.08))
    dx = -w * 0.18 if not st["garage"] else -w * 0.05
    # дверь + козырёк + крыльцо-ступени
    P.append(rbox("hd", (3.2, 0.3, 7.5), A + V((dx, -0.1, FOUND + 3.75)), M(f"hdoor{k}", st["door"], 0.5), r=0.08))
    P.append(rbox("hdk", (0.35, 0.3, 0.35), A + V((dx + 1.1, -0.35, FOUND + 3.6)), M("brass", (230, 190, 80), 0.3), r=0.1))
    P.append(rbox("hdt", (4.2, 0.35, 0.5), A + V((dx, -0.15, FOUND + 7.8)), M("trim", (250, 250, 248), 0.5), r=0.06))
    P.append(rbox("hst", (4.6, 2.2, FOUND), A + V((dx, -1.1, FOUND / 2)), M("conc", (205, 202, 196), 0.85), r=0.06))
    P.append(rbox("hwk", (3.0, drive - 2.2, 0.06), A + V((dx, -2.2 - (drive - 2.2) / 2, 0.03)), M("conc", (205, 202, 196), 0.85), r=0))
    # окна: первый этаж (+ второй), с фасада и с тыла
    wxs = [w * 0.22]
    for side, y0 in ((-1, 0.0), (1, d)):
        xs = wxs if side < 0 else [-w * 0.25, w * 0.25]
        for i, x in enumerate(xs): P += window(f"hw{side}{i}", A.x + x, A.y + y0, A.z + FOUND + 2.6, 4.2, 4.0, face=side)
        if st["floors"] == 2:
            for i, x in enumerate((-w * 0.25, w * 0.25)): P += window(f"hu{side}{i}", A.x + x, A.y + y0, A.z + FOUND + 11.6, 4.0, 3.8, face=side)
    if st["garage"]:   # гараж сбоку: ворота + подъездная дорожка
        gx = -w / 2 - 6.0
        P.append(rbox("hg", (11, d * 0.8, 9.5), A + V((gx, d * 0.4, 4.75)), wallm, r=0.12))
        P.append(rbox("hgr", (12, d * 0.8 + 1.2, 0.6), A + V((gx, d * 0.4, 9.8)), roofm, r=0.1))
        P.append(rbox("hgd", (8.6, 0.25, 7.6), A + V((gx, -0.1, 3.8)), M("garage", (240, 240, 236), 0.6), r=0.05))
        for j in range(4): P.append(rbox("hgl", (8.6, 0.32, 0.12), A + V((gx, -0.12, 1.2 + j * 1.8)), M("gline", (200, 200, 196), 0.6), r=0))
        P.append(rbox("hdr", (9.5, drive, 0.07), A + V((gx, -drive / 2, 0.035)), M("conc", (205, 202, 196), 0.85), r=0))
    # кусты у фасада
    for i, bx in enumerate((dx - 4.0, dx + 4.2, w * 0.38)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.5, location=A + V((bx, -1.6, 0.9)))
        b = bpy.context.object; b.scale = (1.3, 0.9, 0.85); b.data.materials.append(M("bush", (70, 150, 70), 0.85)); P.append(b)
    o = bake(P, f"HouseProto{k}", A)
    return o, V((dx, -2.6, 0))

# ------------------------------------------------------------------ природа и улица
def tree_proto(kind="round", at=(0, 0, -50)):
    P = []; A = V(at)
    if kind == "round":
        P.append(rbox("tt", (1.0, 1.0, 6.0), A + V((0, 0, 3.0)), M("trunk", (120, 84, 56), 0.85), r=0.2))
        for r, off in ((3.6, (0, 0, 7.6)), (2.8, (1.9, 0.4, 6.4)), (2.6, (-1.7, -0.6, 6.6)), (2.4, (0.3, 1.2, 9.6))):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=A + V(off))
            b = bpy.context.object; b.data.materials.append(M("leaf", (90, 175, 80), 0.85)); P.append(b)
    else:   # ёлка — стопка конусов
        P.append(rbox("tt", (0.9, 0.9, 3.0), A + V((0, 0, 1.5)), M("trunk", (120, 84, 56), 0.85), r=0.2))
        for i, (r, z) in enumerate(((3.8, 4.2), (3.0, 7.0), (2.1, 9.6))):
            bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=r, depth=4.0, location=A + V((0, 0, z)))
            b = bpy.context.object; b.data.materials.append(M("pine", (50, 130, 80), 0.85)); P.append(b)
    return bake(P, f"Tree_{kind}", A)

def bush_proto(at=(0, 0, -60)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.6, location=at)
    b = bpy.context.object; b.scale = (1.3, 1.0, 0.8); b.data.materials.append(M("bush", (70, 150, 70), 0.85))
    return bake([b], "BushProto", at)

def lamp_proto(at=(0, 0, -70)):
    A = V(at); mt = M("pole", (70, 74, 84), 0.4); P = []
    P.append(rbox("lp", (0.45, 0.45, 13.0), A + V((0, 0, 6.5)), mt, r=0.15))
    P.append(rbox("la", (0.35, 3.2, 0.35), A + V((0, -1.4, 12.8)), mt, r=0.12))
    P.append(rbox("lh", (1.2, 1.6, 0.6), A + V((0, -2.9, 12.6)), mt, r=0.2))
    P.append(rbox("lg", (0.9, 1.2, 0.12), A + V((0, -2.9, 12.25)), M("lampglow", (255, 244, 200), 0.3), r=0.04))
    P.append(rbox("lb", (1.0, 1.0, 0.5), A + V((0, 0, 0.25)), mt, r=0.1))
    return bake(P, "LampProto", A)

def mailbox_proto(at=(0, 0, -80)):
    A = V(at); P = []
    P.append(rbox("mp", (0.35, 0.35, 3.6), A + V((0, 0, 1.8)), M("wood", (176, 120, 72), 0.7), r=0.06))
    P.append(rbox("mb", (1.0, 1.9, 1.0), A + V((0, 0, 4.0)), M("mailbox", (60, 110, 200), 0.45), r=0.4))
    P.append(rbox("mf", (0.08, 0.25, 0.9), A + V((0.55, 0.3, 4.5)), M("red", (220, 50, 50), 0.5), r=0.03))
    return bake(P, "MailboxProto", A)

def picket_proto(length=8.0, h=3.0, at=(0, 0, -90), col=(250, 250, 246)):
    """Секция штакетника вдоль X, от 0 до length."""
    A = V(at); m = M(f"picket{col}", col, 0.6); P = []
    for z in (h * 0.3, h * 0.75): P.append(rbox("fr", (length, 0.15, 0.3), A + V((length / 2, 0, z)), m, r=0.04))
    n = int(length / 0.9)
    for i in range(n): P.append(rbox("fp", (0.45, 0.12, h), A + V((0.45 + i * length / n, -0.12, h / 2)), m, r=0.08))
    return bake(P, f"Picket{col}", A)

def plank_proto(length=8.0, h=5.6, at=(0, 0, -95), col=(176, 124, 80)):
    """Секция дощатого забора (задний двор) вдоль X, от 0 до length; доски с лица в −Y."""
    A = V(at); P = []
    m = M(f"plank{col}", col, 0.8); m2 = M(f"plankd{col}", tuple(int(c * 0.82) for c in col), 0.8)
    for z in (h * 0.22, h * 0.78): P.append(rbox("fr", (length, 0.2, 0.35), A + V((length / 2, 0.15, z)), m2, r=0.04))
    P.append(rbox("fpo", (0.5, 0.5, h + 0.3), A + V((0, 0.15, (h + 0.3) / 2)), m2, r=0.08))
    n = int(length / 0.95)
    for i in range(n):
        hh = h - (0.15 if i % 2 else 0.0)
        P.append(rbox("fp", (0.9, 0.14, hh), A + V((0.5 + i * length / n, -0.05, hh / 2)), m if i % 3 else m2, r=0.05))
    return bake(P, f"Plank{col}", A)

def car(loc, rz=0.0, col=(240, 80, 70), name="Car"):
    """Простая машина: длина 12 вдоль X (перед в +X), ширина 5.6, высота 5. Один меш, точка привязки — центр на земле."""
    A = V((0, 0, -120)); P = []; body = M(f"car{col}", col, 0.35); gl = M("carglass", (90, 130, 170), 0.12)
    P.append(rbox("cb", (12.0, 5.4, 2.2), A + V((0, 0, 2.1)), body, r=0.6))
    P.append(rbox("cc", (6.4, 4.8, 2.4), A + V((-0.6, 0, 4.1)), body, r=0.7))
    P.append(rbox("cw", (6.0, 4.9, 1.6), A + V((-0.6, 0, 4.15)), gl, r=0.5))
    P.append(rbox("cws", (0.2, 4.4, 1.7), A + V((2.7, 0, 4.0)), gl, r=0.08))
    for sx in (-1, 1):
        P.append(rbox("chl", (0.2, 1.0, 0.6), A + V((sx * 6.0, 0, 2.4)) + V((0, 1.8, 0)), M("hl" if sx > 0 else "tl", (255, 250, 220) if sx > 0 else (220, 40, 40), 0.3), r=0.1))
        P.append(rbox("chr", (0.2, 1.0, 0.6), A + V((sx * 6.0, -1.8, 2.4)), M("hl" if sx > 0 else "tl", (255, 250, 220) if sx > 0 else (220, 40, 40), 0.3), r=0.1))
        P.append(rbox("cbm", (0.4, 5.6, 0.6), A + V((sx * 6.0, 0, 1.2)), M("bumper", (60, 62, 70), 0.5), r=0.2))
    for x in (-3.8, 3.8):
        for y in (-2.6, 2.6):
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.1, depth=0.8, location=A + V((x, y, 1.1)), rotation=(math.radians(90), 0, 0))
            wh = bpy.context.object; wh.data.materials.append(M("tire", (30, 30, 34), 0.8)); P.append(wh)
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.5, depth=0.84, location=A + V((x, y, 1.1)), rotation=(math.radians(90), 0, 0))
            hb = bpy.context.object; hb.data.materials.append(M("hub", (200, 200, 206), 0.3)); P.append(hb)
    o = bake(P, name, A); o.location = V(loc); o.rotation_euler = (0, 0, rz)
    return o

def surroundings(center, r0=160, r1=900, n_trees=140, n_hills=16, seed=4, protos=None, skip=None):
    """Кольцо до горизонта: деревья связанными копиями + низкие холмы. skip(x,y)→True — не ставить (дорога)."""
    rnd = random.Random(seed); C = V(center); out = []
    tr = protos or [tree_proto("round"), tree_proto("pine")]
    for i in range(n_trees):
        a = rnd.uniform(0, 2 * math.pi); rad = r0 + (r1 - r0) * rnd.random() ** 1.4
        p = C + V((math.cos(a) * rad, math.sin(a) * rad, 0))
        if skip and skip(p.x, p.y): continue
        out.append(place(tr[i % len(tr)], p, rz=rnd.uniform(0, 6.3), s=rnd.uniform(1.3, 2.6) * (1 + rad / r1)))
    hm = M("hill", (100, 178, 92), 0.9)
    for i in range(n_hills):
        a = i / n_hills * 2 * math.pi + rnd.uniform(-0.1, 0.1); rad = rnd.uniform(1050, 1250)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=C + V((math.cos(a) * rad, math.sin(a) * rad, -20)))
        h = bpy.context.object; h.name = f"Hill{i}"; h.scale = (rnd.uniform(220, 360), rnd.uniform(160, 260), rnd.uniform(60, 130))
        h.rotation_euler = (0, 0, a); h.data.materials.append(hm)
        for p in h.data.polygons: p.use_smooth = True
        out.append(h)
    return out

def shoot(cam, out, name, loc, target, lens):
    sc = bpy.context.scene
    cam.location = loc; cam.data.lens = lens
    d = V(target) - V(loc); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(out, name + ".png"); bpy.ops.render.render(write_still=True); print("SHOT", name)
