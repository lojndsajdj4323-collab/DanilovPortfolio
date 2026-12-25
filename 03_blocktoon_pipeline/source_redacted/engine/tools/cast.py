# cast.py — материалы персонажей и причёски: лицо слоем в материале головы, пряди, оболочка стрижки.
import bpy, math, os

from mathutils import Vector


from rig import srgb, rbox, empty, keep_parent

_mats = {}

def matte(name, rgb, rough=0.62):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = srgb(*rgb); b.inputs["Roughness"].default_value = rough
    try: b.inputs["Specular IOR Level"].default_value = 0.3
    except KeyError: pass
    _mats[name] = m
    return m

def face_material(name, skin, face_png, face_w, z_off=0.0, frames=None):
    """Кожа + лицо по альфе на передней грани. Проекция спереди по объектным координатам головы (центр = начало объекта),
    маска по нормали — только грань, смотрящая в −Y (бока и затылок без лица)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 0.55
    try: b.inputs["Specular IOR Level"].default_value = 0.3
    except KeyError: pass
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    def lin(src, k, c):                                 # src*k + c
        mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY_ADD"
        L.new(src, mul.inputs[0]); mul.inputs[1].default_value = k; mul.inputs[2].default_value = c
        return mul.outputs[0]
    u = lin(sep.outputs["X"], 1.0 / face_w, 0.5)           # зритель спереди видит −X слева = левый край картинки
    v = lin(sep.outputs["Z"], 1.0 / face_w, 0.5 - z_off / face_w)
    comb = N.new("ShaderNodeCombineXYZ"); L.new(u, comb.inputs[0]); L.new(v, comb.inputs[1])
    tex = N.new("ShaderNodeTexImage"); tex.extension = "CLIP"; tex.interpolation = "Cubic"
    img = bpy.data.images.load(os.path.abspath(face_png), check_existing=True); tex.image = img
    if frames:
        img.source = "SEQUENCE"; iu = tex.image_user; iu.frame_duration = frames; iu.frame_start = 1; iu.use_auto_refresh = True
    L.new(comb.outputs[0], tex.inputs["Vector"])
    nrm = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Normal"], nrm.inputs[0])
    front = N.new("ShaderNodeMapRange"); L.new(nrm.outputs["Y"], front.inputs[0])
    front.inputs[1].default_value = -0.55; front.inputs[2].default_value = -0.8; front.inputs[3].default_value = 0; front.inputs[4].default_value = 1
    a = N.new("ShaderNodeMath"); a.operation = "MULTIPLY"; L.new(tex.outputs["Alpha"], a.inputs[0]); L.new(front.outputs[0], a.inputs[1])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    L.new(a.outputs[0], mix.inputs["Factor"]); mix.inputs["A"].default_value = srgb(*skin); L.new(tex.outputs["Color"], mix.inputs["B"])
    L.new(mix.outputs["Result"], b.inputs["Base Color"])
    return m

def _meta_mesh(name, elems, loc, mat, parent, res=0.045, thresh=0.6, rots=None):
    """elems: [(type, (x,y,z), radius, (sx,sy,sz), stiffness, negative)] в координатах от центра головы."""
    mb = bpy.data.metaballs.new(name); mb.resolution = res; mb.render_resolution = res; mb.threshold = thresh
    ob = bpy.data.objects.new(name + "_mb", mb); bpy.context.collection.objects.link(ob); ob.location = loc
    for typ, co, r, sz, st, neg in elems:
        e = mb.elements.new(); e.type = typ; e.co = co; e.radius = r; e.stiffness = st; e.use_negative = neg
        if typ in ("ELLIPSOID", "CAPSULE", "CUBE"): e.size_x, e.size_y, e.size_z = sz
        if rots and (co in rots): e.rotation = rots[co]
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob); bpy.data.metaballs.remove(mb)
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.location = loc
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    sm = o.modifiers.new("smooth", "CORRECTIVE_SMOOTH"); sm.iterations = 6
    keep_parent(o, parent)
    return o

def head_center(J):
    if "hc" in J: return J["hc"].copy()                   # фабрика: пропорции тела свои
    return J["O"] + Vector((0, 0, 4.0 + 0.03 + J["H"].z / 2))

def hair_shell_v2(J, mat, front_z, back_z=None, pad=0.08):
    """Основа стрижки: оболочка по форме головы-куба (чуть больше), спереди вырезано окно под лицо ниже front_z
    (от центра головы), сзади волосы до back_z. Читается как стрижка, а не как шапка сверху."""
    H, N = J["H"], J["neck"]; hc = head_center(J); hx, hy, hz = H.x / 2, H.y / 2, H.z / 2
    back_z = -hz * 0.55 if back_z is None else back_z
    top = hz + pad + 0.05; z0 = back_z
    o = rbox("HairBase", (H.x + 2 * pad, H.y + 2 * pad, top - z0), hc + Vector((0, 0.01, (top + z0) / 2)), mat, r=0.3, parent=None)
    for m in list(o.modifiers): pass
    lo = z0 - 0.5
    bpy.ops.mesh.primitive_cube_add(size=1, location=hc + Vector((0, -hy - 0.5 + 0.25, (lo + front_z) / 2)))
    cut = bpy.context.object; cut.scale = (H.x - 0.1, 1.2, front_z - lo)
    bpy.ops.object.modifier_apply(modifier="bevel") if False else None
    bo = o.modifiers.new("cut", "BOOLEAN"); bo.operation = "DIFFERENCE"; bo.object = cut
    bpy.context.view_layer.objects.active = o
    for mname in ("bevel", "cut"): bpy.ops.object.modifier_apply(modifier=mname)
    bpy.data.objects.remove(cut)
    o.data.materials.clear(); o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True; p.material_index = 0
    ws = o.modifiers.new("wn", "WEIGHTED_NORMAL") if hasattr(bpy.types, "WeightedNormalModifier") else None
    keep_parent(o, N)
    return o


K = 1 / 0.84          # поверхность метабола (порог 0.6, жёсткость 2) — ~0.84 от размера: размеры задаём «как видно»

def _meta_cloud(J, name, blobs, mat):
    """blobs: [(центр, видимые полуоси, наклон_вбок_град=0)]"""
    from mathutils import Euler
    E = []; R = {}
    for b in blobs:
        c, s = b[0], b[1]; E.append(("ELLIPSOID", c, 1.0, tuple(v * K for v in s), 2.0, False))
        if len(b) > 2: R[c] = Euler((math.radians(b[3] if len(b) > 3 else 0), math.radians(b[2]), 0)).to_quaternion()
    return _meta_mesh(name, E, head_center(J), mat, J["neck"], res=0.032, rots=R)


def hair_v2(J, kind, rgb, cap=False):
    """kind: broccoli — кудрявый верх, короткие виски. cap=True — головной убор сверху: только оболочка."""
    H = J["H"]; hx, hy, hz = H.x / 2, H.y / 2, H.z / 2
    m = matte(f"hair{rgb}", rgb, 0.68)
    rnd = __import__("random").Random(len(kind) * 7 + rgb[0])
    if kind == "broccoli":
        hair_shell_v2(J, m, front_z=hz - 0.18, back_z=-hz * 0.35, pad=0.04)
        if not cap:
            bl = []
            for i in range(30):
                u, v = rnd.uniform(-1, 1), rnd.uniform(-1, 1)
                bl.append(((u * hx * 0.9, v * hy * 0.85, hz + 0.2 + rnd.uniform(0, 0.12) - 0.1 * (u * u + v * v)), (0.24, 0.24, 0.22)))
            for x in (-0.5, -0.25, 0.0, 0.25, 0.5): bl.append(((x, -hy - 0.02, hz - 0.08), (0.2, 0.17, 0.2)))
            _meta_cloud(J, "Curls", bl, m)
        return

def lock(J, mat, pts, radii, name="Lock"):
    """Прядь: кривая Безье через точки (от центра головы), толщина по точкам, последняя точка — острый кончик (радиус 0)."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 1.0; cu.bevel_resolution = 5
    cu.use_fill_caps = True; cu.resolution_u = 10
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1); sp.use_smooth = True
    for bp, co, r in zip(sp.bezier_points, pts, radii):
        bp.co = co; bp.radius = r; bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o); o.location = head_center(J)
    cu.materials.append(mat)
    bpy.context.view_layer.update()                         # кривую → в меш: камера-луч (autocam) видит волосы, рендер быстрее
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    m = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(m); m.matrix_world = o.matrix_world.copy()
    bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
    for p_ in me.polygons: p_.use_smooth = True
    keep_parent(m, J["neck"])
    return m



def reset_caches():
    """После read_factory_settings старые материалы удалены: кэш обязан забыть ссылки на них."""
    _mats.clear()
