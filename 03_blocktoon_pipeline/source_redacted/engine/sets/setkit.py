# setkit.py — общие помощники сетов (Blender): материалы со светом и
# картинкой, слитые меши из сотни коробок (толпа), протяжка профиля по пути, лут-вращение (lathe), «беговая дорожка»
# (прямые + полукруги) и сбор всех новых объектов сета под один корень.
#   import setkit as K; o, tx = K.img_plane("Scr", path_png, 2, 4, loc); K.set_image(tx, other_png)
import bpy, bmesh, math, os, sys, json, hashlib, subprocess, shutil
from mathutils import Vector, Matrix
import cast
from rig import rbox, empty, keep_parent

V = Vector; M = cast.matte



# --------------------------------------------------------------------------- материалы
_em = {}
def glow(name, rgb, strength=2.0, base=None, rough=0.5):
    """Матовый материал, который ещё и светится (окна, лампы, жар печи, звёзды)."""
    if name in _em: return _em[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = cast.srgb(*(base or rgb)); b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = cast.srgb(*rgb); b.inputs["Emission Strength"].default_value = strength
    _em[name] = m; return m

def glass(name, rgb=(150, 210, 245), alpha=0.35, emit=0.0):
    if name in _em: return _em[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = cast.srgb(*rgb); b.inputs["Roughness"].default_value = 0.08
    b.inputs["Alpha"].default_value = alpha
    if emit: b.inputs["Emission Color"].default_value = cast.srgb(*rgb); b.inputs["Emission Strength"].default_value = emit
    for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
        try: setattr(m, attr, val)
        except Exception: pass
    _em[name] = m; return m

def img_mat(name, path, emit=0.25, alpha=False, rough=0.6, repeat=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tx = nt.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(os.path.abspath(path), check_existing=True)
    if repeat:
        tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (repeat[0], repeat[1], 1)
        nt.links.new(tc.outputs["UV"], mp.inputs[0]); nt.links.new(mp.outputs[0], tx.inputs[0])
    nt.links.new(tx.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough
    if emit:
        nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    if alpha:
        nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
        for attr, val in (("surface_render_method", "DITHERED"), ("blend_method", "HASHED")):
            try: setattr(m, attr, val)
            except Exception: pass
    m["tex_node"] = tx.name
    return m, tx

def set_image(target, path):
    """Сменить картинку: target — узел ShaderNodeTexImage, материал или объект с img_mat."""
    if isinstance(target, bpy.types.Object): target = target.active_material
    if isinstance(target, bpy.types.Material): target = target.node_tree.nodes[target["tex_node"]]
    target.image = bpy.data.images.load(os.path.abspath(path), check_existing=True)
    return target

def apply_image_keys(scene, *_):
    f = scene.frame_current
    for o in scene.objects:
        if "img_keys" not in o: continue
        cur = None
        for fr, p in json.loads(o["img_keys"]):
            if fr <= f: cur = p
        if cur: set_image(o, cur)

def img_plane(name, path, w, h, loc, rot=(math.radians(90), 0, 0), emit=0.25, alpha=False, parent=None):
    """Плоскость с картинкой; по умолчанию стоит вертикально лицом к −Y. Возвращает (объект, узел картинки)."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = (w, h, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    m, tx = img_mat(name + "_mat", path, emit, alpha); o.data.materials.append(m)
    if parent: keep_parent(o, parent)
    return o, tx

# --------------------------------------------------------------------------- геометрия
def mesh_obj(name, verts, faces, mats, mat_idx=None, smooth=False, uvs=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    for m in mats: me.materials.append(m)
    if mat_idx is not None: me.polygons.foreach_set("material_index", mat_idx)
    if smooth: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if uvs is not None:
        uv = me.uv_layers.new(name="UV"); loops = []
        for p in me.polygons:
            for li in p.loop_indices: loops.extend(uvs[me.loops[li].vertex_index])
        uv.data.foreach_set("uv", loops)
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    return o

_BOX_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
def boxes_mesh(name, boxes, mats):
    """Один меш из множества коробок: boxes=[(центр, (sx,sy,sz), индекс_материала, поворот_z)] — толпа, ряды, кирпичи."""
    verts, faces, idx = [], [], []
    for c, s, mi, rz in boxes:
        cz, sz_ = math.cos(rz), math.sin(rz); hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2; b = len(verts)
        for (x, y, z) in ((-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz), (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)):
            verts.append((c[0] + x * cz - y * sz_, c[1] + x * sz_ + y * cz, c[2] + z))
        faces += [tuple(b + i for i in f) for f in _BOX_F]; idx += [mi] * 6
    return mesh_obj(name, verts, faces, mats, idx)

def sweep(name, path, profile, mats, closed=False, prof_mats=None, up=V((0, 0, 1)), cap=False, smooth=False, uv=False):
    """Протяжка 2D-профиля [(u, v)] вдоль пути [Vector]: u — вбок (вправо от касательной), v — вверх.
    prof_mats — индекс материала для каждого отрезка профиля. Возвращает объект."""
    n = len(path); P = len(profile); verts, faces, idx, uvs = [], [], [], []
    acc = [0.0]
    for i in range(1, n): acc.append(acc[-1] + (path[i] - path[i - 1]).length)
    for i in range(n):
        t = (path[(i + 1) % n] - path[i - 1]) if closed else (path[min(i + 1, n - 1)] - path[max(i - 1, 0)])
        t.normalize(); side = t.cross(up)
        if side.length < 1e-6: side = V((1, 0, 0))
        side.normalize(); upv = side.cross(t).normalized()
        for j, (u, v) in enumerate(profile):
            verts.append(path[i] + side * u + upv * v); uvs.append((acc[i], j / max(1, P - 1)))
    segs = n if closed else n - 1
    for i in range(segs):
        a, b = i, (i + 1) % n
        for j in range(P - 1):
            faces.append((a * P + j, b * P + j, b * P + j + 1, a * P + j + 1)); idx.append(prof_mats[j] if prof_mats else 0)
    o = mesh_obj(name, verts, faces, mats, idx, smooth, uvs if uv else None)
    return o

def lathe(name, prof, mat, segs=48, loc=(0, 0, 0), smooth=True, close_top=True, close_bot=True, uv=False):
    """Тело вращения вокруг Z: prof=[(радиус, z)] снизу вверх. uv=True — развёртка u по кругу (0..1, со швом),
    v по профилю (0..1); крышки при uv не закрываются."""
    verts, faces, uvs = [], [], []; P = len(prof); cols = segs + 1 if uv else segs
    for k in range(cols):
        a = 2 * math.pi * k / segs
        for j, (r, z) in enumerate(prof): verts.append((r * math.cos(a), r * math.sin(a), z)); uvs.append((k / segs, j / max(1, P - 1)))
    for k in range(segs):
        k2 = k + 1 if uv else (k + 1) % segs
        for j in range(P - 1): faces.append((k * P + j, k2 * P + j, k2 * P + j + 1, k * P + j + 1))
    if not uv:
        if close_bot and prof[0][0] > 0: faces.append(tuple(k * P for k in range(segs))[::-1])
        if close_top and prof[-1][0] > 0: faces.append(tuple(k * P + P - 1 for k in range(segs)))
    o = mesh_obj(name, verts, faces, [mat], smooth=smooth, uvs=uvs if uv else None); o.location = loc
    return o

def track_path(R, A, n_arc=40, n_straight=10):
    """Замкнутый путь по «стадиону» (против часовой) — для sweep."""
    pts = []
    for i in range(n_straight): pts.append(V((-A + 2 * A * i / n_straight, -R, 0)))
    for i in range(n_arc): a = -math.pi / 2 + math.pi * i / n_arc; pts.append(V((A + R * math.cos(a), R * math.sin(a), 0)))
    for i in range(n_straight): pts.append(V((A - 2 * A * i / n_straight, R, 0)))
    for i in range(n_arc): a = math.pi / 2 + math.pi * i / n_arc; pts.append(V((-A + R * math.cos(a), R * math.sin(a), 0)))
    return pts

# --------------------------------------------------------------------------- сборка сета
class Collector:
    """with Collector("Stadium", origin) as C: ...  — все созданные внутри объекты без родителя
    подвешиваются к C.root; в конце корень переносится в origin (сет строится в нуле)."""
    def __init__(self, name, origin=(0, 0, 0)):
        self.name = name; self.origin = V(origin)
    def __enter__(self):
        self.before = set(bpy.data.objects); self.root = empty(self.name, V((0, 0, 0))); return self
    def __exit__(self, *a):
        for o in set(bpy.data.objects) - self.before:
            if o is self.root or o.parent is not None: continue
            o.parent = self.root; o.matrix_parent_inverse = Matrix.Identity(4)
        self.root.location = self.origin
        bpy.context.view_layer.update()

def adopt(child, parent):
    """Родитель без сдвига ребёнка и без view_layer.update на каждый вызов: у корня без родителя matrix_basis
    всегда актуальна (matrix_world свежесозданной пустышки — ещё единичная!)."""
    if parent.parent is None: mw = parent.matrix_basis.copy()
    else: bpy.context.view_layer.update(); mw = parent.matrix_world.copy()
    child.parent = parent; child.matrix_parent_inverse = mw.inverted()
    return child

def linked(src, loc, rot=None, scale=None, parent=None, name=None):
    """Связанный дубликат (общая сетка)."""
    o = src.copy(); o.name = name or src.name + "_d"
    for c in src.users_collection[:1] or [bpy.context.collection]: c.objects.link(o)
    o.location = loc
    if rot is not None:
        o.rotation_mode = "XYZ"; o.rotation_euler = rot
    if scale is not None: o.scale = scale if hasattr(scale, "__len__") else (scale, scale, scale)
    if parent: adopt(o, parent)
    return o

def bake_mods(o):
    """Применить модификаторы (булевы и пр.) без операторов: новый меш из вычисленного объекта."""
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    old = o.data; o.modifiers.clear(); o.data = me
    if old.users == 0: bpy.data.meshes.remove(old)
    return o

def join(objs, name):
    """Слить список мешей в один объект (для статичного фона — меньше объектов)."""
    objs = [o for o in objs if o.type == "MESH"]
    if not objs: return None
    for o in objs:
        if o.modifiers: bake_mods(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); objs[0].name = name
    return objs[0]

def point_light(name, loc, rgb=(255, 170, 90), energy=800, radius=1.0, parent=None):
    L = bpy.data.lights.new(name, "POINT"); L.energy = energy; L.color = tuple(cast.srgb(*rgb))[:3]; L.shadow_soft_size = radius
    o = bpy.data.objects.new(name, L); bpy.context.collection.objects.link(o); o.location = loc
    if parent: keep_parent(o, parent)
    return o

def metacloud(name, blobs, mat, res=None):
    """Мультяшное облако из метаболов: blobs=[((x,y,z), радиус)] → гладкий меш без швов."""
    mb = bpy.data.metaballs.new(name); mx = max(r for _, r in blobs); mb.resolution = mb.render_resolution = res or mx * 0.12
    mb.threshold = 0.6
    ob = bpy.data.objects.new(name + "_mb", mb); bpy.context.collection.objects.link(ob)
    for c, r in blobs:
        e = mb.elements.new(); e.type = "BALL"; e.co = c; e.radius = r * 1.25; e.stiffness = 2.0
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob); bpy.data.metaballs.remove(mb)
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(mat)
    return o

# --------------------------------------------------------------------------- лаборатория (только lab-скрипты)

def shoot(sc, cam, out, name, loc, target, lens=30):
    cam.location = loc; cam.data.lens = lens
    d = V(target) - V(loc); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(out, name + ".png"); bpy.ops.render.render(write_still=True); print("SHOT", name)
    return sc.render.filepath
