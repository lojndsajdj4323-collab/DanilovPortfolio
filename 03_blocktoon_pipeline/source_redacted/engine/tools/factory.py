# одежда, аксессуары, лицо в материале головы. Персонаж задаётся словарём SPEC; роли — готовые пресеты,
# random_spec(seed) — случайный прохожий.
#   import factory as F; J = F.build(F.ROLES["referee"], origin=(x, 0, 0), face="shock")
import bpy, json, math, os, random
from mathutils import Vector, Euler
import cast, settings, hair2
from cast import matte, lock, hair_shell_v2, head_center, _meta_cloud
from rig import rbox, empty, keep_parent, srgb

V = Vector
FACES = settings.FACES_DIR
GAP = 0.03

SKINS = {"pale": (246, 222, 196), "light": (238, 208, 172), "tan": (214, 170, 124), "brown": (166, 112, 72), "dark": (110, 72, 48)}
HAIRC = {"blond": (236, 196, 110), "ginger": (206, 98, 40), "brown": (98, 64, 42),
         "black": (34, 32, 38), "gray": (176, 176, 182), "pink": (246, 140, 190), "blue": (70, 140, 240)}

BODIES = {   # torso (ш, г, в), рука ширина, нога (ширина, высота), голова (ш, г, в), живот, общий масштаб
    "normal": dict(torso=(2.0, 1.0, 2.0), arm=1.0, leg=(1.0, 2.0), head=(1.42, 1.3, 1.32), belly=0.0, s=1.0),
    "kid":    dict(torso=(1.8, 0.95, 1.6), arm=0.9, leg=(0.9, 1.5), head=(1.5, 1.38, 1.4), belly=0.0, s=0.82),
    "tall":   dict(torso=(2.0, 1.0, 2.3), arm=1.0, leg=(1.0, 2.5), head=(1.38, 1.28, 1.3), belly=0.0, s=1.05),
    "fat":    dict(torso=(2.6, 1.6, 2.1), arm=1.1, leg=(1.3, 1.8), head=(1.5, 1.38, 1.36), belly=1.0, s=1.0),
    "muscle": dict(torso=(2.9, 1.25, 2.2), arm=1.35, leg=(1.25, 2.0), head=(1.36, 1.26, 1.3), belly=0.0, s=1.12),
    "skinny": dict(torso=(1.6, 0.8, 2.1), arm=0.75, leg=(0.75, 2.2), head=(1.36, 1.26, 1.32), belly=0.0, s=1.0),
    "old":    dict(torso=(2.0, 1.05, 1.9), arm=0.95, leg=(0.95, 1.8), head=(1.42, 1.3, 1.32), belly=0.3, s=0.95),
}

# --------------------------------------------------------------------------- тело
def _part(name, size, loc, mat, parent, r=0.12):
    return rbox(name, tuple(size), V(loc), mat, r=r, parent=parent)

def body(spec, origin):
    B = dict(BODIES[spec.get("body", "normal")]); B.update(spec.get("body_over", {}))
    O = V(origin); tw, td, th = B["torso"]; aw = B["arm"]; lw, lh = B["leg"]; H = V(B["head"])
    skin = SKINS[spec.get("skin", "light")] if isinstance(spec.get("skin", "light"), str) else spec["skin"]
    sk = matte(f"skin{skin}", skin, 0.55)
    root = empty("Char", O)
    tz = lh + th / 2
    torso_p = empty("TorsoPivot", O + V((0, 0, tz)), root)
    J = {"root": root, "torso": torso_p, "O": O, "H": H, "skin": skin, "B": B, "spec": spec}
    J["torso_obj"] = _part("Torso", (tw, td, th), O + V((0, 0, tz)), matte("tmp_torso", (200, 200, 200)), torso_p, 0.12)
    if B["belly"] > 0:
        J["belly"] = _part("Belly", (tw * 0.78, 0.5 * B["belly"] + 0.1, th * 0.55), O + V((0, -td / 2 - 0.08 * B["belly"], tz - th * 0.18)),
                           matte("tmp_torso", (200, 200, 200)), torso_p, 0.24)
    neck_z = lh + th
    for side, sx in (("R", -1), ("L", 1)):
        sh = empty(f"Shoulder{side}", O + V((sx * (tw / 2 + aw / 2), 0, neck_z - 0.5)), torso_p)
        hip = empty(f"Hip{side}", O + V((sx * tw / 4, 0, lh)), torso_p)
        J[f"shoulder{side}"] = sh; J[f"hip{side}"] = hip
        if spec.get("_joints"):                             # локоть/колено посередине конечности (гнутся по ключам act.py)
            J[f"elbow{side}"] = empty(f"Elbow{side}", O + V((sx * (tw / 2 + aw / 2), 0, neck_z - th / 2)), sh)
            J[f"knee{side}"] = empty(f"Knee{side}", O + V((sx * tw / 4, 0, lh / 2)), hip)
        J[f"arm{side}_geom"] = (O + V((sx * (tw / 2 + aw / 2 + GAP / 2), 0, neck_z)), aw, th, sx)   # верх руки, ширина, длина
        J[f"leg{side}_geom"] = (O + V((sx * tw / 4, 0, lh - GAP)), min(lw, tw / 2 - GAP), lh - GAP, sx)
    neck = empty("Neck", O + V((0, 0, neck_z)), torso_p); J["neck"] = neck
    J["hc"] = O + V((0, 0, neck_z + GAP + H.z / 2))
    head = rbox("Head", tuple(H), J["hc"], sk, r=0.3, parent=neck); J["head"] = head
    J["sk"] = sk
    return J

def _limb(J, key, parent, segs):
    """segs: [(доля длины сверху вниз, материал)] — рукав/штанина и кожа одним столбиком."""
    top, w, L, sx = J[key]; z = top.z
    for i, (frac, mat) in enumerate(segs):
        h = L * frac
        _part(f"{key}_{i}", (w - GAP, w, h - 0.01), V((top.x, top.y, z - h / 2)), mat, parent, 0.12 if h > 0.3 else 0.08)
        z -= h

def _bend_limbs(J, limbs, blend=0.42, cuts=20):   # blend шире (было 0.26): сгиб на большее число колец, мягче складка
    """Конечности одним мешем на двух костях, рукав/кожа — разными материалами по высоте.
    limbs: [(имя, (верх, ширина, длина, sx), segs, пустышка_верх, пустышка_низ)] — сгиб посередине длины."""
    import bmesh
    ad = bpy.data.armatures.new("CharRig"); arm = bpy.data.objects.new("CharRig", ad); bpy.context.collection.objects.link(arm)
    arm.hide_render = True; bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (top, w, L, sx), segs, up, lo in limbs:
        jt = top - V((0, 0, L / 2)); end = top - V((0, 0, L))
        for bn, h, tl in ((name + "_up", top, jt), (name + "_lo", jt, end)):
            eb = ad.edit_bones.new(bn); eb.head = h; eb.tail = tl; eb.roll = 0.0
    bpy.ops.object.mode_set(mode="OBJECT")
    out = []
    for name, (top, w, L, sx), segs, up, lo in limbs:
        jz = top.z - L / 2
        bpy.ops.mesh.primitive_cube_add(size=1, location=top - V((0, 0, L / 2)))
        o = bpy.context.object; o.name = name; o.scale = (w - GAP, w, L - 0.01)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        # раньше нарезка шла до самых торцов, а модификатор скругления (0.12) был шире шага колец (~0.1) → зазубрины на углах
        R = 0.12; bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.bevel(bm, geom=list(bm.verts) + list(bm.edges), offset=R, offset_type="OFFSET", segments=6, profile=0.5,
                        affect="EDGES", clamp_overlap=True)
        zl, zh = -L / 2 + R + 0.02, L / 2 - R - 0.02; cut_z = [zl + (zh - zl) * k / cuts for k in range(cuts + 1)]
        zb_ = top.z - o.location.z; acc = 0.0
        for frac, _ in segs[:-1]: acc += L * frac; cut_z.append(zb_ - acc)          # и по границам рукав/кожа — ровный край
        for zc in sorted(set(round(z_, 4) for z_ in cut_z if zl - 1e-4 <= z_ <= zh + 1e-4)):
            bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, zc), plane_no=(0, 0, 1))
        bm.to_mesh(o.data); bm.free()
        for mat in [m for _, m in segs]:
            if mat.name not in [x.name for x in o.data.materials]: o.data.materials.append(mat)
        names = [x.name for x in o.data.materials]
        bounds = []; z = top.z
        for frac, mat in segs: bounds.append((z - L * frac, names.index(mat.name))); z -= L * frac
        for pg in o.data.polygons:
            cz = (o.matrix_world @ pg.center).z
            pg.material_index = next((mi for zb, mi in bounds if cz >= zb - 1e-4), bounds[-1][1])
        gu = o.vertex_groups.new(name=name + "_up"); gl = o.vertex_groups.new(name=name + "_lo")
        for v in o.data.vertices:
            zz = (o.matrix_world @ v.co).z
            u = min(1.0, max(0.0, (zz - (jz - blend)) / (2 * blend))); u = u * u * (3 - 2 * u)
            gu.add([v.index], u, "REPLACE"); gl.add([v.index], 1.0 - u, "REPLACE")
        am = o.modifiers.new("bend", "ARMATURE"); am.object = arm
        for p_ in o.data.polygons: p_.use_smooth = True
        for bn, src in ((name + "_up", up), (name + "_lo", lo)):
            ref = bpy.data.objects.new(bn + "_ref", None); bpy.context.collection.objects.link(ref); ref.empty_display_size = 0.15
            ref.matrix_world = arm.matrix_world @ ad.bones[bn].matrix_local
            keep_parent(ref, src)
            cn = arm.pose.bones[bn].constraints.new("COPY_TRANSFORMS"); cn.target = ref
            cn.owner_space = "WORLD"; cn.target_space = "WORLD"
        out.append(o)
    # арматуру НЕ родительствуем: кости берут мировые матрицы пустышек (с учётом масштаба/поворота/хода корня)
    return out

# --------------------------------------------------------------------------- одежда
def stripes_mat(name, a, b, freq=6.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    bs = next(n for n in N if n.type == "BSDF_PRINCIPLED"); bs.inputs["Roughness"].default_value = 0.65
    tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sp.inputs[0])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = freq; L.new(sp.outputs["X"], mul.inputs[0])
    fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"; L.new(mul.outputs[0], fr.inputs[0])
    gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5; L.new(fr.outputs[0], gt.inputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; L.new(gt.outputs[0], mix.inputs["Factor"])
    mix.inputs["A"].default_value = srgb(*a); mix.inputs["B"].default_value = srgb(*b); L.new(mix.outputs["Result"], bs.inputs["Base Color"])
    return m

def outfit(J, spec):
    o = spec.get("outfit", "tshirt"); top = spec.get("top", (60, 120, 220)); pants = spec.get("pants", (50, 56, 70))
    shoes = spec.get("shoes", (245, 245, 240)); B = J["B"]; tw, td, th = B["torso"]; O = J["O"]; T = J["torso"]
    sk = J["sk"]; tm = matte(f"top{top}", top, 0.65); pm = matte(f"pants{pants}", pants, 0.7); shm = matte(f"shoe{shoes}", shoes, 0.5)
    if spec.get("fabric"): tm["fabric"] = spec["fabric"]
    lh = B["leg"][1]; tz = lh + th / 2; front = -td / 2
    if o == "referee": tm = stripes_mat("ref_stripes", (245, 245, 245), (24, 24, 28), 5.0)
    for ob in [J["torso_obj"]] + ([J["belly"]] if "belly" in J else []):
        ob.data.materials.clear(); ob.data.materials.append(tm)
    # рукава
    sleeve = {"tshirt": 0.42, "referee": 0.42, "polo": 0.42, "tank": 0.0, "dress": 0.3, "apron": 0.42}.get(o, 0.8)
    am = tm if o not in ("suit", "labcoat") else matte(f"jk{spec.get('jacket', top)}", spec.get("jacket", top), 0.6)
    bend = []
    for s in "RL":
        segs = [(sleeve, am), (1 - sleeve, sk)] if sleeve < 0.8 else [(0.8, am), (0.2, sk)]
        if sleeve == 0: segs = [(1.0, sk)]
        legsegs = [(1.0, pm)]
        if o == "dress" or spec.get("shorts"): legsegs = [(0.42, pm if spec.get("shorts") else sk), (0.58, sk)]
        if f"elbow{s}" in J:
            bend += [(f"Arm{s}", J[f"arm{s}_geom"], segs, J[f"shoulder{s}"], J[f"elbow{s}"]),
                     (f"Leg{s}", J[f"leg{s}_geom"], legsegs, J[f"hip{s}"], J[f"knee{s}"])]
        else:
            _limb(J, f"arm{s}_geom", J[f"shoulder{s}"], segs); _limb(J, f"leg{s}_geom", J[f"hip{s}"], legsegs)
        top_, w, L, sx = J[f"leg{s}_geom"]
        _part(f"Shoe{s}", (w + 0.06, td * 0.9 + 0.22, 0.34), V((top_.x, O.y - 0.08, O.z + 0.17)), shm, J.get(f"knee{s}", J[f"hip{s}"]), 0.12)
    if bend: J["limbs"] = _bend_limbs(J, bend)
    # детали торса
    if o == "hoodie":
        dk = matte(f"dk{top}", tuple(int(c * 0.8) for c in top), 0.8)
        _part("Hood", (tw * 0.85, 0.7, 0.62), O + V((0, td / 2, lh + th + 0.12)), tm, T, 0.25)
        _part("Pocket", (tw * 0.65, 0.05, th * 0.3), O + V((0, front - 0.02, lh + th * 0.22)), dk, T, 0.04)
        for sx in (-1, 1): _part("String", (0.06, 0.06, 0.6), O + V((sx * 0.25, front - 0.04, lh + th - 0.38)), matte("str", (245, 245, 240)), T, 0.02)
    elif o == "tshirt":
        _part("Collar", (tw * 0.36, 0.06, 0.12), O + V((0, front - 0.01, lh + th - 0.08)), matte(f"dk{top}", tuple(int(c * 0.8) for c in top)), T, 0.04)
        if spec.get("print"):
            pr = spec["print"]; _part("Print", (tw * 0.34, 0.05, tw * 0.34), O + V((0, front - 0.02, tz + 0.1)), matte(f"pr{pr}", pr, 0.6), T, 0.12)
    elif o == "suit":
        jk = matte(f"jk{spec.get('jacket', top)}", spec.get("jacket", top), 0.6)
        for ob in [J["torso_obj"]] + ([J["belly"]] if "belly" in J else []): ob.data.materials.clear(); ob.data.materials.append(jk)
        tie_m = matte(f"tie{spec.get('tie', (200, 30, 40))}", spec.get("tie", (200, 30, 40)))
        if B["belly"] > 0:
            bb = B["belly"]; btop = tz - th * 0.18 + th * 0.275 + 0.05; z1 = lh + th - 0.05; bf = front - 0.08 * bb - (0.5 * bb + 0.1) / 2
            _part("Shirt", (tw * 0.3, 0.05, z1 - btop), O + V((0, front - 0.01, (btop + z1) / 2)), matte("white", (246, 246, 244)), T, 0.04)
            _part("Tie", (0.2, 0.06, z1 - btop - 0.1), O + V((0, front - 0.05, (btop + z1) / 2 - 0.05)), tie_m, T, 0.04)
            _part("TieLow", (0.24, 0.06, th * 0.3), O + V((0, bf - 0.03, btop - 0.05 - th * 0.15)), tie_m, T, 0.05)
        else:
            _part("Shirt", (tw * 0.3, 0.05, th * 0.6), O + V((0, front - 0.01, lh + th * 0.7)), matte("white", (246, 246, 244)), T, 0.04)
            _part("Tie", (0.2, 0.06, th * 0.5), O + V((0, front - 0.04, lh + th * 0.68)), tie_m, T, 0.04)
    elif o == "referee":
        _part("Whistle", (0.14, 0.1, 0.32), O + V((0.4, front - 0.06, lh + th * 0.62)), matte("silver", (210, 210, 220), 0.2), T, 0.04)
        _part("Lanyard", (0.05, 0.04, th * 0.4), O + V((0.4, front - 0.03, lh + th * 0.82)), matte("black", (24, 24, 28)), T, 0.02)
    elif o == "polo":                                                         # униформа: значок, нагрудный карман
        _part("Badge", (0.32, 0.06, 0.36), O + V((-tw * 0.24, front - 0.03, lh + th * 0.72)), matte("gold", (240, 196, 60), 0.3), T, 0.08)
        _part("Belt", (tw + 0.02, td + 0.02, 0.18), O + V((0, 0, lh + 0.12)), matte("black", (24, 24, 28)), T, 0.06)
    elif o == "apron":
        ac = spec.get("apron", (246, 246, 244))
        _part("Apron", (tw * 0.8, 0.06, th * 0.85 + lh * 0.45), O + V((0, front - 0.04, lh + th * 0.42 - lh * 0.22)), matte(f"ap{ac}", ac, 0.7), T, 0.08)
    elif o == "labcoat":
        coat = matte("coat", (246, 246, 244), 0.7)
        for ob in [J["torso_obj"]] + ([J["belly"]] if "belly" in J else []): ob.data.materials.clear(); ob.data.materials.append(coat)
        _part("CoatTail", (tw + 0.08, td + 0.08, lh * 0.5), O + V((0, 0, lh - lh * 0.25)), coat, T, 0.08)
        _part("Shirt", (tw * 0.28, 0.05, th * 0.5), O + V((0, front - 0.01, lh + th * 0.75)), matte(f"top{top}", top), T, 0.04)
    elif o == "dress":
        _part("Skirt", (tw + 0.3, td + 0.3, lh * 0.55), O + V((0, 0, lh - lh * 0.27)), tm, T, 0.14)
    elif o == "cardigan":
        _part("Placket", (0.12, 0.05, th * 0.9), O + V((0, front - 0.02, tz)), matte(f"dk{top}", tuple(int(c * 0.75) for c in top)), T, 0.03)
        for i in range(3): _part("Btn", (0.12, 0.05, 0.12), O + V((0.16, front - 0.04, lh + th * (0.3 + i * 0.22))), matte("btn", (240, 230, 200)), T, 0.05)
    elif o == "tank":
        _part("Strap", (tw * 0.6, 0.05, 0.1), O + V((0, front - 0.01, lh + th - 0.1)), matte(f"dk{top}", tuple(int(c * 0.8) for c in top)), T, 0.03)

# --------------------------------------------------------------------------- волосы
def hair(J, spec):
    style = spec.get("hair", "short"); c = spec.get("hair_color", "brown"); rgb = HAIRC[c] if isinstance(c, str) else c
    if style == "bald": return
    if style in hair2.STYLES: hair2.build(J, style, HAIRC[c] if isinstance(c, str) else c, spec.get("seed", 1)); return
    H = J["H"]; hx, hy, hz = H.x / 2, H.y / 2, H.z / 2; m = matte(f"hair{rgb}", rgb, 0.6); rnd = random.Random(spec.get("seed", 1))
    dk = matte(f"hairdk{rgb}", tuple(int(v * 0.82) for v in rgb), 0.8)
    if style == "curly": cast.hair_v2(J, "broccoli", rgb); return
    if style == "balding":                                           # венчик: пряди над ушами и полоса на затылке, макушка голая
        hc = head_center(J); N = J["neck"]
        for sx in (-1, 1): _part("Fringe", (0.1, H.y * 0.7, 0.34), hc + V((sx * (hx + 0.03), 0.1, 0.02)), m, N, 0.05)
        _part("BackRing", (H.x + 0.1, 0.16, 0.45), hc + V((0, hy + 0.04, -0.05)), m, N, 0.07)
        return
    if style in ("short", "spiky", "mohawk", "slick"):
        hair_shell_v2(J, m if style != "mohawk" else dk, front_z=hz - (0.14 if style != "slick" else 0.1), back_z=-hz * 0.35, pad=0.04 if style != "slick" else 0.06)
        C = V((0, 0.1, hz + 0.12))
        if style == "short":
            for i in range(12):
                a = math.radians(i * 30 + rnd.uniform(-8, 8)); d = V((math.cos(a), math.sin(a), 0))
                E = V((d.x * (hx + 0.06), d.y * (hy + 0.06), hz + 0.02)); T = E + d * 0.08 + V((0, 0, -0.1))
                lock(J, m, [C, V((E.x * 0.5, E.y * 0.5, hz + 0.14)), E, T], [0.13, 0.14, 0.1, 0.0], "Short")
        elif style == "spiky":
            for i in range(9):
                a = math.radians(i * 40 + rnd.uniform(-10, 10)); d = V((math.cos(a), math.sin(a), 0)); rr = rnd.uniform(0.15, 0.55)
                base = V((d.x * hx * rr, d.y * hy * rr, hz + 0.08)); tip = base + d * 0.3 + V((0, 0, 0.55 + rnd.uniform(0, 0.2)))
                lock(J, m, [base, base.lerp(tip, 0.5) + V((0, 0, 0.05)), tip], [0.2, 0.14, 0.0], "Spike")
        elif style == "mohawk":
            for i in range(6):
                y = -hy + 0.1 + i * (2 * hy - 0.2) / 5; base = V((0, y, hz + 0.05))
                lock(J, m, [base, base + V((0, 0.05, 0.3)), base + V((0, 0.18, 0.65))], [0.18, 0.13, 0.0], "Mohawk")
        return
    if style in ("long", "bob"):
        hair_shell_v2(J, m, front_z=hz - 0.18, back_z=-hz - 0.05, pad=0.08)
        L = -hz - (0.9 if style == "long" else 0.1)
        for sx in (-1, 1):
            for y in ((-0.3, 0.05, 0.4) if style == "long" else (-0.35, 0.1)):
                lock(J, m, [V((sx * (hx + 0.06), y, hz - 0.1)), V((sx * (hx + 0.12), y, -0.2)), V((sx * (hx + 0.1), y - 0.04, L))],
                     [0.2, 0.2, 0.0 if style == "long" else 0.16], "Long")
        for x in (-0.5, -0.17, 0.17, 0.5):
            lock(J, m, [V((x, hy + 0.06, hz - 0.1)), V((x, hy + 0.14, -0.2)), V((x, hy + 0.1, L))], [0.2, 0.2, 0.0 if style == "long" else 0.16], "LongB")
        if style == "bob":
            for i, x in enumerate((-0.5, -0.2, 0.1, 0.4)):
                lock(J, m, [V((x, -hy + 0.25, hz + 0.12)), V((x + 0.02, -hy - 0.06, hz + 0.04)), V((x + 0.08, -hy - 0.08, hz - 0.26))], [0.18, 0.17, 0.0], "Bang")
        return
    if style == "bun":
        hair_shell_v2(J, m, front_z=hz - 0.12, back_z=-hz * 0.4, pad=0.05)
        _meta_cloud(J, "Bun", [((0, 0.25, hz + 0.32), (0.34, 0.32, 0.3))], m)
        return

# --------------------------------------------------------------------------- аксессуары
def accessories(J, spec):
    H = J["H"]; hx, hy, hz = H.x / 2, H.y / 2, H.z / 2; hc = head_center(J); N = J["neck"]; fz = 0.06   # высота глаз от центра головы
    fy = -hy - 0.03
    for a in spec.get("acc", []):
        if a in ("glasses", "sunglasses"):
            fr = matte("frame", (28, 28, 32), 0.3)
            for sx in (-1, 1):
                if a == "sunglasses":
                    _part("Lens", (0.46, 0.06, 0.3), hc + V((sx * 0.26, fy - 0.02, fz)), matte("lensD", (20, 22, 30), 0.15), N, 0.08)
                else:                                                  # оправа-рамка из тонких планок, глаза видны
                    for dz in (-0.15, 0.15): _part("Rim", (0.44, 0.05, 0.05), hc + V((sx * 0.26, fy - 0.02, fz + dz)), fr, N, 0.02)
                    for dx in (-0.2, 0.2): _part("Rim", (0.05, 0.05, 0.32), hc + V((sx * 0.26 + dx, fy - 0.02, fz)), fr, N, 0.02)
            _part("Bridge", (0.14, 0.05, 0.05), hc + V((0, fy - 0.02, fz + 0.06)), fr, N, 0.02)
        elif a == "mustache":
            c = spec.get("hair_color", "brown"); rgb = HAIRC[c] if isinstance(c, str) else c
            _part("Mustache", (0.62, 0.1, 0.16), hc + V((0, fy - 0.02, -0.17)), matte(f"hair{rgb}", rgb, 0.6), N, 0.07)
        elif a == "beard":
            c = spec.get("hair_color", "brown"); rgb = HAIRC[c] if isinstance(c, str) else c; m = matte(f"hair{rgb}", rgb, 0.6)
            _part("Beard", (H.x + 0.06, 0.4, 0.3), hc + V((0, -hy + 0.05, -hz + 0.08)), m, N, 0.14)
            _part("BeardChin", (0.7, 0.3, 0.3), hc + V((0, -hy - 0.05, -hz - 0.1)), m, N, 0.14)
        elif a in ("cap", "police_cap"):
            cc = spec.get("cap_color", (40, 60, 140)) if a == "cap" else (28, 36, 70)
            m = matte(f"cap{cc}", cc, 0.6)
            _part("CapTop", (H.x + 0.1, H.y + 0.1, 0.42 if a == "cap" else 0.5), hc + V((0, 0, hz + 0.08)), m, N, 0.2)
            _part("CapBrim", (H.x * 0.8, 0.6, 0.08), hc + V((0, -hy - 0.25, hz - 0.1)), m if a == "cap" else matte("black", (24, 24, 28)), N, 0.04)
            if a == "police_cap": _part("CapBadge", (0.26, 0.05, 0.22), hc + V((0, -hy - 0.07, hz + 0.12)), matte("gold", (240, 196, 60), 0.3), N, 0.06)
        elif a == "chef_hat":
            w = matte("white", (246, 246, 244))
            _part("ChefBand", (H.x + 0.08, H.y + 0.08, 0.3), hc + V((0, 0, hz + 0.05)), w, N, 0.1)
            _meta_cloud(J, "ChefPuff", [((0, 0, hz + 0.75), (hx + 0.2, hy + 0.18, 0.5)), ((0, 0, hz + 0.4), (hx * 0.9, hy * 0.85, 0.3))], w)
        elif a == "headband":
            _part("Headband", (H.x + 0.06, H.y + 0.06, 0.16), hc + V((0, 0, hz - 0.12)), matte(f"hb{spec.get('hb', (230, 40, 50))}", spec.get("hb", (230, 40, 50))), N, 0.06)
        elif a == "crown":
            g = matte("gold", (240, 196, 60), 0.3); _part("CrownBand", (H.x * 0.8, H.y * 0.8, 0.22), hc + V((0, 0, hz + 0.12)), g, N, 0.04)
            for i in range(5):
                bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.14, depth=0.3, location=hc + V((-0.4 + i * 0.2, -hy * 0.8 + 0.02, hz + 0.36)))
                cn = bpy.context.object; cn.data.materials.append(g); keep_parent(cn, N)
        elif a == "chain":
            B = J["B"]; td = B["torso"][1]
            _part("Chain", (B["torso"][0] * 0.5, 0.06, 0.1), J["O"] + V((0, -td / 2 - 0.13, B["leg"][1] + B["torso"][2] * 0.78)), matte("gold", (240, 196, 60), 0.3), J["torso"], 0.04)
        elif a == "antennae":
            g = matte("antenna", (150, 230, 110), 0.4); tip = matte("antennaTip", (255, 230, 80), 0.3)
            for sx in (-1, 1):
                rbox("Antenna", (0.1, 0.1, 0.9), hc + V((sx * 0.35, 0, hz + 0.42)), g, r=0.04, parent=N, rot=(0, math.radians(sx * 18), 0))
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, location=hc + V((sx * 0.5, 0, hz + 0.86)))
                b = bpy.context.object; b.data.materials.append(tip); keep_parent(b, N)
        elif a == "sash":                                      # лента мэра через плечо
            B = J["B"]; tw, td, th = B["torso"]
            rbox("Sash", (0.42, 0.06, th * 1.25), J["O"] + V((0, -td / 2 - 0.05, B["leg"][1] + th / 2)), matte("sash", (220, 40, 50), 0.5), r=0.03,
                 parent=J["torso"], rot=(0, math.radians(38), 0))
        elif a == "mail_bag":                                  # сумка почтальона на боку + ремень
            B = J["B"]; tw, td, th = B["torso"]; lh = B["leg"][1]; bm = matte("mailbag", (120, 84, 50), 0.7)
            rbox("MailBag", (0.5, 1.1, 0.9), J["O"] + V((tw / 2 + 0.3, 0, lh + 0.2)), bm, r=0.1, parent=J["torso"])
            rbox("MailStrap", (0.14, 0.06, th * 1.3), J["O"] + V((0.2, -td / 2 - 0.04, lh + th / 2)), bm, r=0.03, parent=J["torso"], rot=(0, math.radians(-35), 0))
        elif a == "cape":
            B = J["B"]; tw, td, th = B["torso"]; lh = B["leg"][1]; cm = matte("cape", spec.get("cape_color", (40, 34, 120)), 0.6)
            rbox("Cape", (tw + 0.5, 0.12, th + lh * 0.75), J["O"] + V((0, td / 2 + 0.12, lh * 0.62 + th / 2)), cm, r=0.05, parent=J["torso"], rot=(math.radians(-6), 0, 0))
            rbox("CapeCollar", (tw + 0.3, 0.5, 0.42), J["O"] + V((0, td / 2 + 0.2, lh + th - 0.08)), matte("capeFur", (250, 248, 240), 0.9), r=0.18, parent=J["torso"])
            st = cast.matte("capeStar", (255, 226, 90), 0.3); rs = random.Random(7)
            for i in range(14):
                rbox("CapeStar", (0.16, 0.04, 0.16), J["O"] + V((rs.uniform(-tw / 2, tw / 2), td / 2 + 0.2, lh * 0.35 + rs.uniform(0, th + lh * 0.55))), st, r=0.02,
                     parent=J["torso"], rot=(0, math.radians(45), 0))
        elif a == "whistle":
            B = J["B"]; td = B["torso"][1]; lh = B["leg"][1]; th = B["torso"][2]
            _part("WhistleCord", (0.5, 0.04, 0.5), J["O"] + V((0, -td / 2 - 0.03, lh + th - 0.35)), matte("black", (24, 24, 28)), J["torso"], 0.02)
            _part("Whistle", (0.24, 0.14, 0.16), J["O"] + V((0, -td / 2 - 0.1, lh + th - 0.62)), matte("silver", (200, 204, 212), 0.25), J["torso"], 0.05)
        elif a == "jetpack":
            B = J["B"]; tw, td, th = B["torso"]; lh = B["leg"][1]; mt = matte("jetMetal", (190, 196, 206), 0.3); rd = matte("jetRed", (222, 50, 46), 0.5)
            for sx in (-1, 1):
                rbox("JetTank", (0.55, 0.55, th * 0.95), J["O"] + V((sx * 0.38, td / 2 + 0.36, lh + th * 0.52)), mt, r=0.25, parent=J["torso"])
                rbox("JetNozzle", (0.4, 0.4, 0.3), J["O"] + V((sx * 0.38, td / 2 + 0.36, lh + 0.02)), rd, r=0.08, parent=J["torso"])
            J["jet_nozzles"] = [J["O"] + V((sx * 0.38, td / 2 + 0.36, lh - 0.15)) for sx in (-1, 1)]
        elif a == "bowtie":
            B = J["B"]; td = B["torso"][1]
            _part("Bowtie", (0.46, 0.08, 0.2), J["O"] + V((0, -td / 2 - 0.04, B["leg"][1] + B["torso"][2] - 0.14)), matte("black", (24, 24, 28)), J["torso"], 0.06)
        else:
            _acc_extra(J, spec, a)

def _prism(name, pts, depth, loc, mat, parent, smooth=False):
    """Плоская фигура pts=[(x, z)] (лицом к −Y), толщина depth по Y. Центр — loc."""
    n = len(pts); vs = [(x, -depth / 2, z) for x, z in pts] + [(x, depth / 2, z) for x, z in pts]
    fs = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update(); me.validate()
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.location = loc
    keep_parent(o, parent); return o

def _stripes_z(name, a, b, freq=3.2):
    """Горизонтальные полосы (по Z объекта) — тельняшка пирата."""
    if name in cast._mats: return cast._mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    bs = next(n for n in N if n.type == "BSDF_PRINCIPLED"); bs.inputs["Roughness"].default_value = 0.65
    tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sp.inputs[0])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = freq; L.new(sp.outputs["Z"], mul.inputs[0])
    fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"; L.new(mul.outputs[0], fr.inputs[0])
    gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5; L.new(fr.outputs[0], gt.inputs[0])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; L.new(gt.outputs[0], mix.inputs["Factor"])
    mix.inputs["A"].default_value = srgb(*a); mix.inputs["B"].default_value = srgb(*b); L.new(mix.outputs["Result"], bs.inputs["Base Color"])
    cast._mats[name] = m; return m


def _cap_fit(J, m, back=False, brim_m=None):
    """Кепка ПОВЕРХ стрижки-оболочки (slick/short без прядей): шире головы на 0.1 с каждой стороны — волосы не протыкают.
    back=True — козырьком назад (диджей)."""
    H = J["H"]; hx, hy, hz = H.x / 2, H.y / 2, H.z / 2; hc = head_center(J); N = J["neck"]
    _part("CapTop", (H.x + 0.2, H.y + 0.2, 0.46), hc + V((0, 0, hz + 0.06)), m, N, 0.22)
    _part("CapButton", (0.16, 0.16, 0.08), hc + V((0, 0, hz + 0.3)), m, N, 0.04)
    sy = 1 if back else -1
    _part("CapBrim", (H.x * 0.82, 0.62, 0.08), hc + V((0, sy * (hy + 0.36), hz - 0.12)), brim_m or m, N, 0.04)

def _acc_extra(J, spec, a):
    H = J["H"]; hx, hy, hz = H.x / 2, H.y / 2, H.z / 2; hc = head_center(J); N = J["neck"]; fz = 0.06; fy = -hy - 0.03
    B = J["B"]; tw, td, th = B["torso"]; lh = B["leg"][1]; O = J["O"]; T = J["torso"]; front = -td / 2
    gold = matte("gold", (240, 196, 60), 0.3); blk = matte("black", (24, 24, 28))
    if a == "bandana":                                   # пират: косынка на макушке (низ — над бровями), узел и хвосты сзади
        bc = spec.get("bandana", (210, 36, 40)); m = matte(f"bandana{bc}", bc, 0.7); z0 = hz - 0.24; z1 = hz + 0.07
        _part("Bandana", (H.x + 0.1, H.y + 0.1, z1 - z0), hc + V((0, 0, (z0 + z1) / 2)), m, N, 0.16)
        dot = matte("bandanaDot", (250, 246, 236), 0.6)
        for x, z in ((-0.45, 0.06), (-0.12, 0.13), (0.22, 0.05), (0.5, 0.14)):
            _part("BandanaDot", (0.11, 0.03, 0.09), hc + V((x, -hy - 0.06, z0 + 0.04 + z * 0.6)), dot, N, 0.03)
        _part("BandanaKnot", (0.32, 0.26, 0.26), hc + V((0.2, hy + 0.08, z0 + 0.08)), m, N, 0.1)
        for i, (dx, ang) in enumerate(((0.12, 18), (0.34, -14))):
            rbox("BandanaTail", (0.24, 0.07, 0.55), hc + V((dx, hy + 0.14, z0 - 0.18)), m, r=0.03, parent=N, rot=(math.radians(14), math.radians(ang), 0))
    elif a == "eye_patch":                               # повязка на правый глаз (−X) + ремешок наискось через лоб
        _part("EyePatch", (0.44, 0.07, 0.38), hc + V((-0.27, fy - 0.02, fz - 0.02)), blk, N, 0.12)
        p0 = V((-0.27, fz + 0.1)); p1 = V((hx - 0.02, hz - 0.3)); d = p1 - p0
        rbox("PatchStrap", (d.length, 0.04, 0.06), hc + V(((p0.x + p1.x) / 2, fy - 0.01, (p0.y + p1.y) / 2)), blk, r=0.015, parent=N,
             rot=(0, -math.atan2(d.y, d.x), 0))
        _part("PatchStrapSide", (hx - 0.47, 0.04, 0.06), hc + V((-(hx + 0.49) / 2 - 0.01, fy - 0.01, fz + 0.04)), blk, N, 0.015)
        rbox("PatchStrapSide2", (0.05, H.y * 0.92, 0.06), hc + V((-hx - 0.015, 0, fz + 0.04)), blk, r=0.015, parent=N)
    elif a == "earring":                                 # золотое кольцо-серьга сбоку головы (слева, +X)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.13, minor_radius=0.035, location=hc + V((hx + 0.05, -0.1, -0.33)), rotation=(math.radians(90), 0, 0))
        e = bpy.context.object; e.name = "Earring"; e.data.materials.append(gold)
        for p in e.data.polygons: p.use_smooth = True
        keep_parent(e, N)
    elif a == "stripe_shirt":                            # тельняшка: торс и рукава в горизонтальную полоску (после outfit)
        top = spec.get("top", (60, 120, 220)); sm = _stripes_z(f"stripesZ{top}{spec.get('stripe', (30, 40, 90))}", top, spec.get("stripe", (30, 40, 90)))
        for ob in [J["torso_obj"]] + ([J["belly"]] if "belly" in J else []): ob.data.materials[0] = sm
        tname = f"top{top}"
        arms = [o for o in J.get("limbs", []) if o.name.startswith("Arm")] or [o for o in bpy.data.objects if o.name.startswith("arm") and o.parent in (J["shoulderR"], J["shoulderL"])]
        for o in arms:
            for i, mm in enumerate(o.data.materials):
                if mm and mm.name == tname: o.data.materials[i] = sm
    elif a == "star_badge":                              # шериф: золотая звезда на груди (заменяет прямоугольный значок polo)
        for o in [c for c in T.children if c.name.startswith("Badge")]: bpy.data.objects.remove(o)
        pts = [((0.34 if i % 2 == 0 else 0.15) * math.sin(i * math.pi / 5), (0.34 if i % 2 == 0 else 0.15) * math.cos(i * math.pi / 5)) for i in range(10)]
        _prism("StarBadge", pts, 0.07, O + V((-tw * 0.24, front - 0.06 - (0.08 * B["belly"] if B["belly"] > 0 else 0), lh + th * 0.74)), gold, T)
        for i in range(0, 10, 2):
            x, z = pts[i]; _part("StarTip", (0.07, 0.08, 0.07), O + V((-tw * 0.24 + x, front - 0.07, lh + th * 0.74 + z)), gold, T, 0.03)
    elif a == "sweater":                                 # кузен: свитер (outfit="sweater" — длинные рукава): полоса с ромбами, горло, резинка
        top = spec.get("top", (60, 120, 220)); c2 = spec.get("sweater2", (250, 246, 236)); c3 = spec.get("sweater3", (220, 60, 60))
        dk = matte(f"dk{top}", tuple(int(c * 0.8) for c in top))
        _part("SweaterBand", (tw + 0.04, td + 0.04, th * 0.2), O + V((0, 0, lh + th * 0.62)), matte(f"sw2{c2}", c2, 0.75), T, 0.1)
        for i in range(5):
            rbox("SweaterDiamond", (0.16, 0.05, 0.16), O + V((-tw * 0.36 + i * tw * 0.18, front - 0.04, lh + th * 0.62)), matte(f"sw3{c3}", c3, 0.7), r=0.02, parent=T,
                 rot=(0, math.radians(45), 0))
        _part("SweaterCollar", (tw * 0.5, td * 0.75, 0.16), O + V((0, 0, lh + th - 0.04)), dk, T, 0.06)
        _part("SweaterHem", (tw + 0.04, td + 0.04, 0.2), O + V((0, 0, lh + 0.1)), dk, T, 0.08)
    elif a in ("cap_fit", "cap_back"):                   # кепка поверх оболочки-стрижки; cap_back — козырьком назад
        cc = spec.get("cap_color", (40, 60, 140)); _cap_fit(J, matte(f"cap{cc}", cc, 0.6), back=(a == "cap_back"))
    elif a == "headphones":                              # диджей: большие наушники НА голове (дужка над кепкой, чашки снаружи стрижки)
        hp = spec.get("phones", (30, 30, 36)); acc_c = spec.get("phones_accent", (60, 230, 240))
        m = matte(f"phones{hp}", hp, 0.35); am = matte(f"phonesAcc{acc_c}", acc_c, 0.3)
        rx, rz, cz = hx + 0.34, hz + 0.42, -0.02; n = 16
        pts = [V((rx * math.cos(math.pi * i / n), 0.0, cz + (rz - cz) * math.sin(math.pi * i / n))) for i in range(n + 1)]
        for i in range(n):
            p0, p1 = pts[i], pts[i + 1]; d = p1 - p0
            rbox("PhonesBand", (d.length + 0.05, 0.22, 0.12), hc + (p0 + p1) / 2, m, r=0.04, parent=N, rot=(0, -math.atan2(d.z, d.x), 0))
        for sx in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.36, depth=0.28, location=hc + V((sx * (hx + 0.22), 0, cz)), rotation=(0, math.radians(90), 0))
            c = bpy.context.object; c.name = "PhonesCup"; c.data.materials.append(m)
            bv = c.modifiers.new("b", "BEVEL"); bv.width = 0.06; bv.segments = 3; bv.limit_method = "ANGLE"
            for p in c.data.polygons: p.use_smooth = True
            keep_parent(c, N)
            bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.24, depth=0.04, location=hc + V((sx * (hx + 0.37), 0, cz)), rotation=(0, math.radians(90), 0))
            r_ = bpy.context.object; r_.name = "PhonesRing"; r_.data.materials.append(am); keep_parent(r_, N)
    elif a == "name_tag":                                # кассир: бейдж на груди слева (+X), поверх фартука
        y = front - 0.12
        _part("NameTag", (0.56, 0.05, 0.32), O + V((tw * 0.24, y, lh + th * 0.7)), matte("white", (246, 246, 244)), T, 0.04)
        _part("NameTagTop", (0.56, 0.055, 0.09), O + V((tw * 0.24, y - 0.005, lh + th * 0.7 + 0.115)), matte("tagRed", (220, 40, 50), 0.5), T, 0.03)
        for i, w in enumerate((0.34, 0.24)):
            _part("NameTagText", (w, 0.055, 0.045), O + V((tw * 0.24, y - 0.006, lh + th * 0.7 - 0.01 - i * 0.08)), blk, T, 0.01)

# --------------------------------------------------------------------------- сборка
def build(spec, origin=(0, 0, 0), face=None, face_seq=None, joints=False):
    """face_seq=(первый_png, кадров) — мимика по дорожке (tools/face2d.py track): кадр лица = кадр сцены."""
    if joints: spec = dict(spec, _joints=True)              # локти/колени гнутся (J["elbowR/L"], J["kneeR/L"])
    if face_seq and settings.LOOK == "rich" and "mustache" in (spec.get("acc") or []):    # a mustache would cover the talking mouth of a bold face
        spec = dict(spec, acc=[a for a in spec["acc"] if a != "mustache"])
    J = body(spec, origin)
    fw = J["H"].x * (1.0 if settings.LOOK == "rich" else 0.9)
    if face_seq: fp, nfr = face_seq
    else: fp, nfr = os.path.join(FACES, (face or spec.get("face", "smile")) + ".png"), None
    J["face_mat"] = cast.face_material(f"face_{id(J)}", J["skin"], fp, fw, -0.04, frames=nfr)
    J["head"].data.materials.clear(); J["head"].data.materials.append(J["face_mat"])
    outfit(J, spec); hair2.wear(J, spec); hair(J, spec); accessories(J, spec)
    s = J["B"]["s"]; J["root"].scale = (s, s, s)
    return J

ROLES = {
    # запасной герой, пока покупатель не выбрал своего (my/heroes/current.json заменяет его ниже)
    "hero":        dict(body="normal", skin="tan", hair="spiky", hair_color="ginger", outfit="tshirt", top=(60, 150, 120), pants=(70, 74, 90), face="smile"),
    "referee":     dict(body="normal", skin="tan", hair="balding", hair_color="black", outfit="referee", pants=(24, 24, 28), shoes=(24, 24, 28), acc=["mustache"], face="annoyed"),
    "grandpa":     dict(body="old", skin="light", hair="balding", hair_color="gray", outfit="cardigan", top=(120, 100, 70), pants=(80, 76, 70), acc=["glasses", "mustache"], face="bored"),
    "strongman":   dict(body="muscle", skin="tan", hair="mohawk", hair_color="black", outfit="tank", top=(40, 40, 46), pants=(60, 90, 160), acc=["headband"], face="sly"),
    "doctor":      dict(body="skinny", skin="light", hair="short", hair_color="brown", outfit="labcoat", top=(120, 180, 230), pants=(60, 70, 90), acc=["glasses"], face="surprised"),
    "chef":        dict(body="fat", skin="light", hair="short", hair_color="ginger", outfit="apron", top=(246, 246, 244), apron=(246, 246, 244), pants=(40, 40, 46), acc=["chef_hat", "mustache"], face="happy"),
    "nerd":        dict(body="skinny", skin="tan", hair="short", hair_color="black", outfit="polo", top=(120, 170, 90), pants=(170, 150, 110), acc=["glasses", "bowtie"], face="nervous"),
    "rich_kid":    dict(body="kid", skin="pale", hair="slick", hair_color="blond", outfit="suit", jacket=(250, 250, 250), tie=(30, 30, 36), pants=(250, 250, 250), acc=["crown"], face="sly"),
}

def load_hero(path=None):
    """Герой покупателя: my/heroes/current.json заменяет роль hero. Списки из JSON снова становятся цветами-кортежами."""
    path = path or settings.CURRENT_HERO
    if not os.path.exists(path): return
    with open(path, encoding="utf8") as fh: spec = json.load(fh)["spec"]
    ROLES["hero"] = {k: (tuple(v) if isinstance(v, list) and k != "acc" else v) for k, v in spec.items()}

load_hero()

def random_spec(seed):
    if settings.LOOK == "rich":
        import hero_gen
        return hero_gen.spec(seed)
    r = random.Random(seed)
    body_ = r.choice(["normal", "normal", "tall", "fat", "skinny", "muscle", "kid", "old"])
    hairs = ["short", "short", "spiky", "curly", "slick", "bob", "long", "bald", "mohawk"]
    hs = r.choice(hairs if body_ != "old" else ["balding", "bun", "short", "bald"])
    col = lambda: tuple(r.randint(30, 250) for _ in range(3))
    out = r.choice(["tshirt", "tshirt", "hoodie", "polo", "suit", "tank", "dress", "apron"])
    acc = [a for a in ["glasses", "sunglasses", "mustache", "cap", "chain", "headband"] if r.random() < 0.15]
    if "cap" in acc and hs in ("spiky", "mohawk", "long", "curly"): acc.remove("cap")
    return dict(body=body_, skin=r.choice(list(SKINS)), hair=hs, hair_color=r.choice(["brown", "black", "blond", "ginger", "brown", "gray" if body_ == "old" else "black", "pink", "blue"]),
                outfit=out, top=col(), pants=col(), jacket=col(), tie=col(), shorts=r.random() < 0.2, acc=acc,
                face=r.choice(["smile", "sly", "shock", "excited", "annoyed", "happy", "surprised"]), seed=seed)
