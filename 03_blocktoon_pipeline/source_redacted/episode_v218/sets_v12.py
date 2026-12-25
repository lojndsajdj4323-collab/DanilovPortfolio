# sets_v12.py — V212 Slowpoke (shot-for-shot remake of RefBlox): the wrist watch (per-frame face sequence + rust crust),
# Flash the whippet, the rabbit, skates, helmet, cap, Oak Street (2-storey shops) ending at the river with a lighthouse,
# the school front, the garbage truck, signs, interiors (bedroom, kitchen, school hallway), speed streaks.
import math, random, os, shutil
import bpy
from mathutils import Vector as V, Matrix, Quaternion
import cast, burbs as B, setkit as K, vfx
from rig import rbox, empty, keep_parent
import sets_local as SL
import act as A

M = cast.matte
IMG = SL.IMG
HERE = os.path.dirname(os.path.abspath(__file__))
_cyl, _sphere = SL._cyl, SL._sphere


def done(m):
    m["look_done"] = True; return m


def gloss(name, rgb, rough=0.3, coat=0.3):
    m = M(name, rgb, rough); b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    try: b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.15
    except KeyError: pass
    return m


def _par(objs, root):
    for o in objs: keep_parent(o, root)


def disc(name, r, loc, mat, n=40):
    """A flat disc in the XZ plane facing -Y with UVs 0..1 over its bounding square (for picture faces)."""
    vs = [(0.0, 0.0, 0.0)] + [(r * math.cos(2 * math.pi * i / n), 0.0, r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    fs = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    uv = me.uv_layers.new(name="UV")
    for p in me.polygons:
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (0.5 - v.x / (2 * r), 0.5 + v.z / (2 * r))
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o.location = loc; me.materials.append(mat)
    for p in me.polygons: p.flip()
    return o


def seq_mat(name, first_png, nf, emit=4.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tx = nt.nodes.new("ShaderNodeTexImage"); img = bpy.data.images.load(os.path.abspath(first_png), check_existing=False)
    img.source = "SEQUENCE"; tx.image = img; iu = tx.image_user; iu.frame_duration = nf; iu.frame_start = 1; iu.use_auto_refresh = True
    nt.links.new(tx.outputs["Color"], b.inputs["Base Color"]); nt.links.new(tx.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = emit; b.inputs["Roughness"].default_value = 0.6
    b.inputs["Specular IOR Level"].default_value = 0.0                  # a glowing screen: no sky reflection greying it
    return done(m)


# ================================================================== WATCH
STUB = os.path.join(HERE, "src", "watch_stub.png")


def watch(J, who, nf, side="L", r=None, at_k=0.62):
    """A big cartoon wrist watch on the FRONT of the forearm (rest pose: facing -Y like the body), near the wrist.
    at_k = how far down the forearm (0 = elbow, 1 = hand end). Face = per-frame sequence watches/<who>/w_NNNN.png."""
    sc = bpy.context.scene; sc.frame_set(0); bpy.context.view_layer.update()
    top, aw, L, sx = J[f"arm{side}_geom"]; el = J["elbow" + side]; s = J["root"].scale.x
    rq = J["root"].matrix_world.to_quaternion(); depth = aw * 0.99
    r = r or aw * 0.52
    c0 = el.matrix_world.translation + rq @ V((0, 0, -(L / 2) * at_k * s))
    fw = rq @ V((0, -1, 0))
    d = os.path.join(HERE, "watches", who); os.makedirs(d, exist_ok=True)
    p1 = os.path.join(d, "w_0001.png")
    if not os.path.exists(p1): shutil.copy(STUB, p1)
    root = empty(f"Watch_{who}", c0); root.rotation_mode = "QUATERNION"; root.rotation_quaternion = rq
    band = gloss("watch_band", (34, 36, 44), 0.35, 0.4)
    o1 = rbox(f"WBand_{who}", ((aw + 0.1) * s, (depth + 0.1) * s, 0.36 * s), c0, band, r=0.06 * s)
    o1.rotation_mode = "QUATERNION"; o1.rotation_quaternion = rq
    bz = gloss("watch_bezel", (52, 56, 66), 0.25, 0.6)
    sxv = 1.0 if side == "L" else -1.0
    nv = rq @ V((sxv, 0, 0))                                  # outer side of the wrist (where a real watch sits)
    qf = rq @ Quaternion((0, 0, 1), math.radians(90 * sxv))  # disc -Y -> outer side
    o2 = _cyl(f"WBezel_{who}", c0 + nv * (aw / 2 + 0.07) * s, r * 1.08 * s, 0.16 * s, bz)
    o2.rotation_mode = "QUATERNION"; o2.rotation_quaternion = qf @ Quaternion((1, 0, 0), math.radians(90))
    fm = seq_mat(f"watchface_{who}", p1, nf)
    o3 = disc(f"WFace_{who}", r * s, c0 + nv * (aw / 2 + 0.155) * s, fm)
    o3.rotation_mode = "QUATERNION"; o3.rotation_quaternion = qf
    fw = nv; depth = aw
    for o in (o1, o2, o3): keep_parent(o, root)
    keep_parent(root, el)
    for o in (o1, o2, o3): o.visible_shadow = False
    W = dict(root=root, face=o3, r=r * s, fw=fw, c=c0 + fw * (depth / 2 + 0.16) * s, el=el, rust=[])
    J["watch"] = W
    return W


def rust(J, n=26, seed=3):
    """Rust crust over the bezel (the jammed watch): chunky brown cubes in a ring, parented to the watch root."""
    W = J["watch"]; sc = bpy.context.scene; sc.frame_set(0); bpy.context.view_layer.update()
    rnd = random.Random(seed); rq = W["root"].matrix_world.to_quaternion(); r = W["r"]
    mats = [M(f"rust{k}", c, 0.85) for k, c in enumerate(((150, 66, 32), (118, 52, 28), (178, 92, 44), (96, 46, 30)))]
    for k in range(n):
        a = 2 * math.pi * k / n + rnd.uniform(-0.1, 0.1); rr = r * rnd.uniform(0.86, 1.12)
        sz = r * rnd.uniform(0.22, 0.36)
        p = W["face"].matrix_world @ V((rr * math.cos(a), -rnd.uniform(0.02, 0.1) * r, rr * math.sin(a)))   # a ring in the face plane
        o = rbox(f"Rust_{k}", (sz, sz * rnd.uniform(0.7, 1.1), sz * rnd.uniform(0.7, 1.2)), p, mats[k % 4], r=sz * 0.12)
        o.rotation_euler = (rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3)); keep_parent(o, W["root"]); W["rust"].append(o)
    return W["rust"]


def rust_glow(J, f0, f1):
    """The crust heats up white-orange before it cracks (emission keyed on the rust materials)."""
    for k in range(4):
        m = bpy.data.materials.get(f"rust{k}"); b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Emission Color"].default_value = cast.srgb(255, 170, 60)
        b.inputs["Emission Strength"].default_value = 0.0; b.inputs["Emission Strength"].keyframe_insert("default_value", frame=f0)
        b.inputs["Emission Strength"].default_value = 2.5; b.inputs["Emission Strength"].keyframe_insert("default_value", frame=f1)


def rust_crack(J, f, seed=5, life=24):
    """Crack! every chunk flies off outward + falls, spinning, then vanishes."""
    W = J["watch"]; rnd = random.Random(seed)
    for o in W["rust"]:
        p0 = o.location.copy(); dirv = V((p0.x, p0.y - 0.6, p0.z)).normalized() if p0.length > 1e-4 else V((0, -1, 0))
        o.keyframe_insert("location", frame=f - 1); o.keyframe_insert("rotation_euler", frame=f - 1)
        sp = rnd.uniform(2.5, 4.5)
        for k in range(1, life, 3):
            t = k / 30.0
            o.location = p0 + dirv * sp * t + V((0, 0, -9.0 * t * t)); o.keyframe_insert("location", frame=f + k)
        o.rotation_euler = (rnd.uniform(-9, 9), rnd.uniform(-9, 9), rnd.uniform(-9, 9)); o.keyframe_insert("rotation_euler", frame=f + life)
        s0 = tuple(o.scale); A.scale(o, f + life - 4, s0); A.scale(o, f + life, (0, 0, 0))
        if not (o.animation_data and o.animation_data.action): continue


# ================================================================== FLASH THE WHIPPET
def whippet(name, s=1.0, body=(196, 202, 214), chest=(246, 246, 250), ear=(120, 126, 140), collar=(40, 110, 230)):
    """Cartoon whippet facing -Y: deep chest, tucked waist, long thin legs, long snout, big eyes, folded ears, collar.
    Returns D: root, body, neck (head pivot), legs {FR, FL, HR, HL: (upper pivot, lower pivot)}, tail, ears, tongue, leash_pt."""
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "QUATERNION"
    mb = gloss(f"dog_body_{name}", body, 0.45, 0.2); mc = gloss(f"dog_chest_{name}", chest, 0.45, 0.2); me_ = gloss(f"dog_ear_{name}", ear, 0.5, 0.1)
    mk = gloss("dog_nose", (20, 20, 26), 0.2, 0.5); mw = gloss("dog_eyewhite", (255, 255, 255), 0.15, 0.6); mp = gloss("dog_pupil", (14, 14, 20), 0.1, 0.8)
    mt = gloss("dog_tongue", (240, 110, 140), 0.3, 0.3); mcol = gloss(f"dog_collar{collar}", collar, 0.3, 0.4); mg = gloss("dog_tag", (250, 200, 60), 0.2, 0.6)
    H = 3.0 * s                                         # back height
    P = lambda x, y, z: V((x * s, y * s, z * s))
    bodyp = empty(name + "_Body", P(0, 0, 2.55), root)
    parts = [_sphere(name + "_Chest", P(0, -0.75, 2.55), 1.0 * s, mb, sc=(0.78, 1.05, 1.0)),
             _sphere(name + "_ChestW", P(0, -1.25, 2.3), 0.78 * s, mc, sc=(0.7, 0.9, 1.0)),
             _sphere(name + "_Loin", P(0, 0.75, 2.75), 0.68 * s, mb, sc=(0.85, 1.25, 0.85)),
             _sphere(name + "_Waist", P(0, 0.05, 2.75), 0.55 * s, mb, sc=(0.8, 1.3, 0.8)),
             _sphere(name + "_Hip", P(0, 1.3, 2.62), 0.62 * s, mb, sc=(0.9, 0.9, 0.95))]
    _par(parts, bodyp)
    # neck + head
    neck = empty(name + "_Neck", P(0, -1.35, 3.05), bodyp); neck.rotation_mode = "XYZ"
    nk = _cyl(name + "_NeckM", P(0, -1.6, 3.5), 0.36 * s, 1.3 * s, mb, rot=(math.radians(-35), 0, 0))
    col = SL._cyl(name + "_Collar", P(0, -1.62, 3.55), 0.44 * s, 0.28 * s, mcol, rot=(math.radians(-35), 0, 0))
    tag = _sphere(name + "_Tag", P(0, -2.0, 3.3), 0.14 * s, mg)
    head = empty(name + "_Head", P(0, -1.95, 4.05), neck); head.rotation_mode = "XYZ"
    hp = [_sphere(name + "_Skull", P(0, -1.95, 4.15), 0.55 * s, mb, sc=(0.95, 1.0, 0.9)),
          _sphere(name + "_Snout", P(0, -2.75, 3.98), 0.36 * s, mc, sc=(0.72, 1.55, 0.62)),
          _sphere(name + "_Nose", P(0, -3.28, 4.04), 0.15 * s, mk, sc=(1.2, 1.0, 0.9)),
          _sphere(name + "_Jaw", P(0, -2.6, 3.78), 0.26 * s, mc, sc=(0.7, 1.4, 0.5))]
    for sx in (-1, 1):
        ew = _sphere(name + f"_Eye{sx}", P(0.3 * sx, -2.32, 4.38), 0.27 * s, mw, sc=(0.85, 0.8, 1.0))
        pu = _sphere(name + f"_Pup{sx}", P(0.31 * sx, -2.55, 4.38), 0.13 * s, mp, sc=(0.85, 0.6, 1.1))
        hl = _sphere(name + f"_Hl{sx}", P(0.27 * sx, -2.63, 4.46), 0.04 * s, mw)
        er = _sphere(name + f"_Ear{sx}", P(0.42 * sx, -1.6, 4.45), 0.3 * s, me_, sc=(0.45, 1.25, 0.55)); er.rotation_euler = (math.radians(-25), math.radians(25 * sx), 0)
        hp += [ew, pu, hl, er]
    tg = _sphere(name + "_Tongue", P(0, -2.95, 3.66), 0.14 * s, mt, sc=(0.8, 1.2, 0.35))
    hp.append(tg)
    _par(hp, head); _par([nk, col, tag], neck)
    # legs: upper pivot at the body, lower pivot at the knee
    legs = {}
    for key, y, x in (("FR", -1.0, -0.42), ("FL", -1.0, 0.42), ("HR", 1.25, -0.42), ("HL", 1.25, 0.42)):
        up = empty(name + "_Up" + key, P(x, y, 2.35), bodyp); up.rotation_mode = "XYZ"
        lo = empty(name + "_Lo" + key, P(x, y + (0.18 if key[0] == "H" else 0), 1.15), up); lo.rotation_mode = "XYZ"
        th = 0.22 if key[0] == "F" else 0.3
        u1 = _cyl(name + "_UpM" + key, P(x, y + (0.1 if key[0] == "H" else 0), 1.75), th * s, 1.3 * s, mb if key[0] == "H" else mc)
        if key[0] == "H": u1.scale = (1.0, 1.4, 1.0)
        l1 = _cyl(name + "_LoM" + key, P(x, y + (0.18 if key[0] == "H" else 0), 0.62), 0.12 * s, 1.15 * s, mc)
        pw = _sphere(name + "_Paw" + key, P(x, y - 0.08 + (0.18 if key[0] == "H" else 0), 0.1), 0.19 * s, mc, sc=(0.9, 1.35, 0.6))
        keep_parent(u1, up); keep_parent(l1, lo); keep_parent(pw, lo)
        legs[key] = (up, lo)
    tail = empty(name + "_Tail", P(0, 1.75, 2.85), bodyp); tail.rotation_mode = "XYZ"
    tl = _cyl(name + "_TailM", P(0, 2.35, 2.35), 0.09 * s, 1.5 * s, mb, rot=(math.radians(-50), 0, 0)); keep_parent(tl, tail)
    lp = empty(name + "_LeashPt", P(0, -1.75, 3.45), neck)
    D = dict(root=root, body=bodyp, neck=neck, head=head, legs=legs, tail=tail, tongue=tg, leash_pt=lp, s=s, name=name,
             objs=[o for o in bpy.data.objects if o.name.startswith(name)])
    return D


def dog_pose(D, f, run=0.0, phase=0.0, head=(0, 0, 0), tail=20.0, interp="BEZIER"):
    """One pose key: run = gallop amount (0 stand ... 1 full stretch), phase 0..1 inside the stride."""
    ph = 2 * math.pi * phase
    for key, (up, lo) in D["legs"].items():
        fr = key[0] == "F"; off = 0.0 if fr else math.pi; lr = 0.15 if key[1] == "L" else 0.0
        a = math.sin(ph + off + lr) * 48 * run
        b = (max(0, math.sin(ph + off + lr + 1.2)) * (60 if fr else -60)) * run
        up.rotation_euler = (math.radians(a), 0, 0); lo.rotation_euler = (math.radians(b), 0, 0)
        up.keyframe_insert("rotation_euler", frame=f); lo.keyframe_insert("rotation_euler", frame=f)
    D["body"].rotation_euler = (math.radians(math.sin(ph) * 7 * run), 0, 0); D["body"].keyframe_insert("rotation_euler", frame=f)
    D["neck"].rotation_euler = tuple(math.radians(x) for x in head); D["neck"].keyframe_insert("rotation_euler", frame=f)
    D["tail"].rotation_euler = (math.radians(tail + math.sin(ph) * 10 * run), 0, 0); D["tail"].keyframe_insert("rotation_euler", frame=f)


def dog_place(D, f, p, yaw, interp="CONSTANT"):
    r = D["root"]; r.location = V(p); r.rotation_quaternion = A.q(0, 0, yaw)
    r.keyframe_insert("location", frame=f); r.keyframe_insert("rotation_quaternion", frame=f)


def dog_gallop(D, f0, f1, p0, p1, period=10, head=(10, 0, 0), bob=0.35, face=True):
    """Gallop from p0 to p1 over [f0, f1]: the root slides at constant speed (linear), legs cycle, body bobs."""
    p0, p1 = V(p0), V(p1); d = p1 - p0; r = D["root"]
    yaw = A.yaw_to((d.x, d.y)) if face and d.length > 1e-3 else None
    if yaw is not None: r.rotation_quaternion = A.q(0, 0, yaw); r.keyframe_insert("rotation_quaternion", frame=f0)
    step = 2
    for f in range(f0, f1 + 1, step):
        u = (f - f0) / max(1, f1 - f0); ph = ((f - f0) % period) / period
        r.location = p0.lerp(p1, u) + V((0, 0, abs(math.sin(math.pi * ph * 2)) * bob * D["s"])); r.keyframe_insert("location", frame=f)
        dog_pose(D, f, run=1.0, phase=ph, head=head)
    for fc in A._fcurves(r.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"


def dog_stand(D, f, p, yaw, head=(0, 0, 0), tail=25):
    dog_place(D, f, p, yaw); dog_pose(D, f, run=0.0, head=head, tail=tail)


# ================================================================== RABBIT
def rabbit(name, s=1.0, fur=(176, 112, 62), belly=(250, 240, 226)):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "QUATERNION"; P = lambda x, y, z: V((x * s, y * s, z * s))
    mf = gloss(f"rab_fur_{name}", fur, 0.5, 0.15); mb = gloss("rab_belly", belly, 0.5, 0.1); mi = gloss("rab_inner", (250, 160, 180), 0.5, 0.1)
    mw = gloss("dog_eyewhite", (255, 255, 255), 0.15, 0.6); mp = gloss("dog_pupil", (14, 14, 20), 0.1, 0.8); mn = gloss("rab_nose", (240, 110, 140), 0.3, 0.3)
    body = empty(name + "_Body", P(0, 0, 0.8), root); body.rotation_mode = "XYZ"
    o = [_sphere(name + "_B", P(0, 0.15, 0.85), 0.75 * s, mf, sc=(0.85, 1.15, 0.9)), _sphere(name + "_Bel", P(0, -0.25, 0.75), 0.55 * s, mb, sc=(0.8, 0.8, 0.9)),
         _sphere(name + "_Head", P(0, -0.65, 1.55), 0.55 * s, mf), _sphere(name + "_Muz", P(0, -1.12, 1.42), 0.25 * s, mb, sc=(1.1, 0.8, 0.8)),
         _sphere(name + "_Nose", P(0, -1.32, 1.5), 0.08 * s, mn), _sphere(name + "_Tail", P(0, 0.95, 0.9), 0.28 * s, mb)]
    for sx in (-1, 1):
        o += [_sphere(name + f"_Eye{sx}", P(0.25 * sx, -1.02, 1.72), 0.2 * s, mw, sc=(0.9, 0.7, 1.05)),
              _sphere(name + f"_Pup{sx}", P(0.27 * sx, -1.16, 1.72), 0.1 * s, mp, sc=(0.9, 0.5, 1.1)),
              _sphere(name + f"_Hl{sx}", P(0.24 * sx, -1.22, 1.79), 0.03 * s, mw)]
        e1 = _sphere(name + f"_Ear{sx}", P(0.22 * sx, -0.45, 2.45), 0.22 * s, mf, sc=(0.6, 0.35, 2.2)); e1.rotation_euler = (math.radians(-15), math.radians(12 * sx), 0)
        e2 = _sphere(name + f"_EarIn{sx}", P(0.22 * sx, -0.52, 2.45), 0.15 * s, mi, sc=(0.55, 0.3, 2.0)); e2.rotation_euler = e1.rotation_euler
        ft = _sphere(name + f"_Foot{sx}", P(0.35 * sx, 0.1, 0.15), 0.22 * s, mf, sc=(0.8, 1.9, 0.6))
        o += [e1, e2, ft]
    _par(o, body)
    return dict(root=root, body=body, s=s, objs=[x for x in bpy.data.objects if x.name.startswith(name)])


def rabbit_hop(R, f0, f1, p0, p1, period=8, h=1.4):
    p0, p1 = V(p0), V(p1); d = p1 - p0; r = R["root"]
    r.rotation_quaternion = A.q(0, 0, A.yaw_to((d.x, d.y))); r.keyframe_insert("rotation_quaternion", frame=f0)
    for f in range(f0, f1 + 1):
        u = (f - f0) / max(1, f1 - f0); ph = ((f - f0) % period) / period
        r.location = p0.lerp(p1, u) + V((0, 0, math.sin(math.pi * ph) * h * R["s"])); r.keyframe_insert("location", frame=f)
        R["body"].rotation_euler = (math.radians(-25 * math.cos(math.pi * ph)), 0, 0); R["body"].keyframe_insert("rotation_euler", frame=f)
    for fc in A._fcurves(r.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"


def rabbit_sit(R, f, p, yaw):
    r = R["root"]; r.location = V(p); r.rotation_quaternion = A.q(0, 0, yaw)
    r.keyframe_insert("location", frame=f); r.keyframe_insert("rotation_quaternion", frame=f)
    R["body"].rotation_euler = (math.radians(12), 0, 0); R["body"].keyframe_insert("rotation_euler", frame=f)


# ================================================================== GEAR: skates, helmet, cap, leash, bag, slipper
SKZ = 0.42                                               # how much skates lift a body (wheels under the soles)


def skates(J, col=(250, 250, 252), trim=(230, 40, 50)):
    sc = bpy.context.scene; sc.frame_set(0); bpy.context.view_layer.update()
    rq = J["root"].matrix_world.to_quaternion(); s = J["root"].scale.x
    mb = gloss("skate_boot", col, 0.35, 0.3); mt = gloss(f"skate_trim{trim}", trim, 0.35, 0.3); mw = gloss("skate_wheel", (255, 210, 30), 0.3, 0.4)
    out = []
    for side in "RL":
        top, lw, L, sx = J[f"leg{side}_geom"]; kn = J["knee" + side]
        bot = kn.matrix_world.translation + rq @ V((0, 0, -L / 2 * s))
        b1 = rbox(f"Skate{side}", ((lw + 0.12) * s, (lw + 0.55) * s, 0.62 * s), bot + rq @ V((0, -0.12 * s, 0.22 * s)), mb, r=0.12 * s)
        b2 = rbox(f"SkateTrim{side}", ((lw + 0.14) * s, (lw + 0.57) * s, 0.14 * s), bot + rq @ V((0, -0.12 * s, 0.5 * s)), mt, r=0.05 * s)
        pl = rbox(f"SkatePlate{side}", ((lw * 0.6) * s, (lw + 0.4) * s, 0.1 * s), bot + rq @ V((0, -0.12 * s, -0.12 * s)), mt, r=0.03 * s)
        ws = []
        for k, y in enumerate((-0.6, -0.2, 0.2, 0.6)):
            w = _cyl(f"SkateWheel{side}{k}", bot + rq @ V((0, (y - 0.12) * s, -0.26 * s)), 0.17 * s, 0.26 * s, mw, rot=(0, math.radians(90), 0))
            ws.append(w)
        for o in [b1, b2, pl] + ws:
            o.rotation_mode = "QUATERNION"; o.rotation_quaternion = rq @ (o.rotation_quaternion if o.rotation_mode == "QUATERNION" else Quaternion())
            keep_parent(o, kn); out.append(o)
        for w in ws: w.rotation_mode = "XYZ"; w.rotation_euler = (0, math.radians(90), A.yaw_of(J) if hasattr(A, "yaw_of") else 0)
    J["skates"] = out
    return out


def helmet(J, col=(230, 40, 50), stripe=(250, 250, 252)):
    """A bike helmet = a dome sized to head + hair, in the HEAD's own frame, rim just above the brows (eyes stay clear)."""
    import bmesh
    sc = bpy.context.scene; sc.frame_set(0); bpy.context.view_layer.update()
    s = J["root"].scale.x; Hd = J["H"] * s
    hc = J["head"].matrix_world.translation.copy(); hq = J["root"].matrix_world.to_quaternion(); hi = hq.inverted()   # root axes: front = -Y
    pts = []                                                            # head + hair corners in head-local axes
    for o in J.get("objs", []):
        nm = o.name.lower()
        if o.type == "MESH" and ("hair" in nm or o is J.get("head_obj")):
            pts += [hi @ (o.matrix_world @ V(c) - hc) for c in o.bound_box]
    pts += [V((sx * Hd.x / 2, sy * Hd.y / 2, sz * Hd.z / 2)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    zc = Hd.z * 0.16                                                    # rim height (brows sit just below)
    top = max(p.z for p in pts) + 0.06 * s
    rx = max(abs(p.x) for p in pts if p.z > zc - 0.2 * s) * 1.08 + 0.04 * s
    ry = max(abs(p.y) for p in pts if p.z > zc - 0.2 * s) * 1.08 + 0.04 * s
    rz = max(top - zc, Hd.z * 0.4)
    piv = empty("HelmetPiv", hc + hq @ V((0, 0, zc)), J["neck"]); piv.rotation_mode = "XYZ"
    m = gloss(f"helmet{col}", col, 0.2, 0.7); ms = gloss("helmet_stripe", stripe, 0.25, 0.6)

    def dome(name, mat, kx, ky, kz):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0, location=(0, 0, 0))
        o = bpy.context.object; o.name = name; me = o.data; bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.08], context="VERTS"); bm.to_mesh(me); bm.free()
        for v in me.vertices: v.co = V((v.co.x * kx, v.co.y * ky, v.co.z * kz))
        for pl in me.polygons: pl.use_smooth = True
        sol = o.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.12 * s; sol.offset = 1.0
        me.materials.append(mat); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = hq; o.location = hc + hq @ V((0, 0, zc))
        return o
    h = dome("Helmet", m, rx, ry, rz)
    st = dome("HelmetStripe", ms, rx * 0.2, ry * 1.025, rz * 1.025)
    vis = rbox("HelmetVisor", (rx * 1.3, ry * 0.55, 0.1 * s), hc + hq @ V((0, -ry * 0.92, zc + 0.02 * s)), m, r=0.03 * s)
    vis.rotation_mode = "QUATERNION"; vis.rotation_quaternion = hq @ Quaternion((1, 0, 0), math.radians(-10))
    for o in (h, st, vis): keep_parent(o, piv)
    J["helmet"] = piv
    return piv


def ball_cap(J, col=(30, 60, 160)):
    sc = bpy.context.scene; sc.frame_set(0); bpy.context.view_layer.update()
    s = J["root"].scale.x; hc = J["head"].matrix_world.translation.copy(); Hd = J["H"] * s; rq = J["root"].matrix_world.to_quaternion()
    piv = empty("CapPiv", hc + V((0, 0, Hd.z * 0.45)), J["neck"]); piv.rotation_mode = "XYZ"
    m = gloss(f"cap{col}", col, 0.4, 0.2)
    top = _sphere("CapTop", hc + V((0, 0, Hd.z * 0.36)), Hd.x * 0.6, m, sc=(1.0, 1.05, 0.55))
    br = rbox("CapBrim", (Hd.x * 0.85, Hd.x * 0.6, 0.08 * s), hc + rq @ V((0, -Hd.x * 0.75, Hd.z * 0.33)), m, r=0.04 * s)
    br.rotation_mode = "QUATERNION"; br.rotation_quaternion = rq
    for o in (top, br): keep_parent(o, piv)
    J["cap"] = piv
    return piv


def leash_line(name, get_a, get_b, f0, f1, col=(220, 30, 40), r=0.07, sag=0.35):
    """A leash as a curve between two moving points (functions frame -> point), rebuilt by keyed hook empties."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(2)
    o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o); cu.materials.append(gloss(f"leash{col}", col, 0.35, 0.3))
    hooks = []
    for i in range(3):
        e = empty(f"{name}_h{i}", V((0, 0, 0))); hooks.append(e)
    sc = bpy.context.scene
    for f in range(f0, f1 + 1):
        a, b = V(get_a(f)), V(get_b(f)); m = a.lerp(b, 0.5) - V((0, 0, sag))
        for e, p in zip(hooks, (a, m, b)): e.location = p; e.keyframe_insert("location", frame=f)
    for i, bp in enumerate(sp.bezier_points):
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        mod = o.modifiers.new(f"h{i}", "HOOK"); mod.object = hooks[i]; mod.vertex_indices_set([i * 3, i * 3 + 1, i * 3 + 2])
    return o, hooks


def parcel_bag(name, s=1.0):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    m = gloss("bag_brown", (150, 100, 60), 0.6, 0.0); st = gloss("bag_strap", (60, 40, 30), 0.5, 0.0)
    b = rbox(name + "_B", (1.6 * s, 0.7 * s, 1.3 * s), V((0, 0, 0)), m, r=0.15 * s, parent=root)
    f = rbox(name + "_Flap", (1.62 * s, 0.72 * s, 0.5 * s), V((0, -0.02, 0.45 * s)), gloss("bag_flap", (120, 78, 46), 0.6, 0.0), r=0.12 * s, parent=root)
    for x in (-0.5, 0.5): rbox(name + "_Pk", (0.35 * s, 0.75 * s, 0.25 * s), V((x * s, 0, 0.0)), gloss("box_tan", (210, 170, 110), 0.6, 0), r=0.04, parent=root)
    return root


def slipper(name, s=1.0, col=(90, 160, 240)):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    m = gloss(f"slipper{col}", col, 0.6, 0.0)
    rbox(name + "_Sole", (0.9 * s, 2.0 * s, 0.3 * s), V((0, 0, 0)), m, r=0.14 * s, parent=root)
    _sphere(name + "_Pom", V((0, -0.55 * s, 0.32 * s)), 0.34 * s, gloss("slipper_pom", (255, 255, 255), 0.7, 0)).parent = root
    return root


# ================================================================== SPEED VFX
def streaks(cam, f0, f1, n=14, seed=1, depth=(6, 18), spread=5.0, col=(255, 255, 255), length=(2.5, 6.0), axis="z"):
    """White speed streaks flying past the camera (parented to it): thin glowing bars along the view axis."""
    rnd = random.Random(seed); m = done(K.glow("streak_glow", col, 3.5)); objs = []
    for i in range(n):
        ln = rnd.uniform(*length); x = rnd.uniform(-spread, spread); y = rnd.uniform(-spread * 1.7, spread * 1.7)
        if abs(x) < spread * 0.35 and abs(y) < spread * 0.5: x += math.copysign(spread * 0.5, x or 1)
        o = rbox(f"Streak{seed}_{i}", (0.035, 0.035, ln), V((0, 0, 0)), m, r=0)
        o.parent = cam; o.location = (x, y, -rnd.uniform(*depth)); o.rotation_euler = (0, 0, 0)
        z0 = o.location.z; sp = rnd.uniform(1.4, 2.6)
        o.visible_shadow = False
        for f in range(f0, f1 + 1, 1):
            z = z0 + ((f - f0) * sp) % 26 - 6
            o.location = (x, y, -max(1.5, abs(z)) if z < -1.5 else -1.5 - ((f - f0) * sp) % 20); o.keyframe_insert("location", frame=f)
        A.scale(o, f0 - 1, (0, 0, 0), "CONSTANT"); A.scale(o, f0, (1, 1, 1), "CONSTANT"); A.scale(o, f1, (1, 1, 1), "CONSTANT"); A.scale(o, f1 + 1, (0, 0, 0), "CONSTANT")
        objs.append(o)
    return objs


def ground_streaks(at, yaw_deg, f0, f1, n=10, seed=2, length=8.0, width=4.0):
    """Streaks along the ground behind a speeding runner (world-space, like the ref's light trails)."""
    rnd = random.Random(seed); m = done(K.glow("streak_glow", (255, 255, 255), 3.5)); out = []
    a = math.radians(yaw_deg)
    for i in range(n):
        o = rbox(f"GStreak{seed}_{i}", (0.05, rnd.uniform(length * 0.5, length), 0.05), V(at) + V((rnd.uniform(-width, width), 0, rnd.uniform(0.3, 4.0))), m, r=0)
        o.rotation_euler = (0, 0, a); o.visible_shadow = False
        A.scale(o, f0 - 1, (0, 0, 0), "CONSTANT"); A.scale(o, f0, (1, 1, 1), "CONSTANT"); A.scale(o, f1, (1, 1, 1), "CONSTANT"); A.scale(o, f1 + 1, (0, 0, 0), "CONSTANT")
        out.append(o)
    return out


# ================================================================== TOWN: Oak Street (shops) + river + lighthouse
SHOP_COLS = [(236, 150, 160), (150, 214, 190), (250, 214, 120), (150, 190, 236), (200, 80, 70), (246, 186, 140), (186, 160, 220),
             (120, 190, 160), (240, 120, 100), (250, 236, 200)]
AWN = [(230, 50, 60), (40, 120, 220), (40, 160, 90), (250, 160, 30), (120, 60, 160), (230, 80, 140)]


def awning_mat(i):
    """Striped awning: a wave texture in two colours."""
    name = f"awning{i}"
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.inputs["Scale"].default_value = 3.0
    wv.bands_direction = "X"
    try: wv.wave_profile = "SAW"
    except Exception: pass
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = cast.srgb(*AWN[i % len(AWN)]); ramp.color_ramp.elements[1].position = 0.5; ramp.color_ramp.elements[1].color = cast.srgb(250, 250, 248)
    nt.links.new(wv.outputs["Fac"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.55
    return m


def shop(name, at, w, h, face, col, sign_img=None, awn=0, floors=2, depth=16.0):
    """A 2-storey shop: facade at `at` (ground centre of the front wall), facing `face` (+1 = +X, -1 = -X).
    Shop window + door + striped awning + sign board + upper windows with white trim, cornice."""
    A_ = V(at); fx = face
    R_ = lambda dx, y, z: A_ + V((-fx * dx, y, z))          # dx = into the building
    wall = gloss(f"shopwall{col}", col, 0.55, 0.05); trim = gloss("shop_trim", (250, 250, 246), 0.45, 0.1)
    glass = gloss("shop_glass", (60, 110, 170), 0.08, 0.8); dark = gloss("shop_dark", (40, 50, 70), 0.3, 0.2)
    objs = [rbox(name + "_Box", (depth, w, h), R_(depth / 2, 0, h / 2), wall, r=0.08)]
    for o in objs: o.rotation_euler = (0, 0, 0)
    # cornice + base band
    objs.append(rbox(name + "_Corn", (1.0, w + 0.6, 0.9), R_(0.2, 0, h - 0.2), trim, r=0.1))
    objs.append(rbox(name + "_Mid", (0.6, w + 0.2, 0.5), R_(0.1, 0, 8.4), trim, r=0.06))
    # shop window + door
    objs.append(rbox(name + "_Win", (0.3, w * 0.58, 5.2), R_(-0.05, -w * 0.12, 3.6), glass, r=0.05))
    objs.append(rbox(name + "_WinFr", (0.25, w * 0.62, 5.6), R_(0.02, -w * 0.12, 3.6), trim, r=0.05))
    objs.append(rbox(name + "_Door", (0.3, 3.0, 6.6), R_(-0.05, w * 0.32, 3.3), dark, r=0.05))
    objs.append(rbox(name + "_DoorFr", (0.25, 3.5, 7.0), R_(0.02, w * 0.32, 3.5), trim, r=0.05))
    # awning
    aw = rbox(name + "_Awn", (3.2, w * 0.66, 0.25), R_(-1.5, -w * 0.12, 6.7), awning_mat(awn), r=0.05)
    aw.rotation_euler = (math.radians(-18 * fx), 0, 0) if False else (0, math.radians(18 * fx), 0); objs.append(aw)
    # sign
    if sign_img:
        sg, _ = K.img_plane(name + "_Sign", sign_img, w * 0.62, 2.0, R_(-0.12, -w * 0.05, 7.6), rot=(math.radians(90), 0, math.radians(90 * fx)), emit=0.25)
        objs.append(rbox(name + "_SignBk", (0.2, w * 0.66, 2.3), R_(0.0, -w * 0.05, 7.6), dark, r=0.04)); objs.append(sg)
    # upper windows
    if floors >= 2:
        n = max(2, int(w // 6))
        for i in range(n):
            y = -w / 2 + w * (i + 0.5) / n
            objs.append(rbox(name + f"_UW{i}", (0.25, 2.6, 3.6), R_(-0.05, y, 12.2), glass, r=0.04))
            objs.append(rbox(name + f"_UWf{i}", (0.22, 3.1, 4.1), R_(0.02, y, 12.2), trim, r=0.04))
            objs.append(rbox(name + f"_UWs{i}", (0.6, 3.3, 0.3), R_(-0.15, y, 10.1), trim, r=0.04))
    return objs


SIGNS = ["BAKERY", "FLOWERS", "CANDY", "DELI", "BOOKS", "TOYS", "PHARMACY", "SHOES", "PIZZA", "BURGERS", "FABRIC", "LAUNDRY",
         "SEAFOOD", "MUSIC", "BIKES", "DINER", "GIFTS", "HATS", "PAINT", "PETS", "CAFE", "ICE CREAM", "TAILOR", "MARKET"]


def oak_street(x0=260.0, y0=-60.0, y1=540.0, river_y=560.0, cross=(110.0, 260.0, 410.0)):
    """Main street along +Y at x0: road 22 wide, curbs, walks, crosswalks at the cross streets, shops both sides, lamps,
    trees in pots, then a quay with a railing and the river with a lighthouse on the far bank."""
    P = lambda x, y, z=0.0: V((x0 + x, y, z))
    L = y1 - y0; cy = (y0 + y1) / 2
    road = M("road_asphalt", (64, 66, 76), 0.85)
    rbox("OakRoad", (22, L + 60, 0.12), P(0, cy + 30, 0.0), road, r=0)
    conc = M("conc", (214, 212, 206), 0.85)
    for s in (-1, 1):
        rbox("OakCurb", (0.8, L, 0.5), P(s * 11.4, cy, 0.2), conc, r=0.06); rbox("OakWalk", (6, L, 0.3), P(s * 14.8, cy, 0.12), conc, r=0)
    line = done(K.glow("road_yellow", (255, 214, 40), 0.15, base=(255, 210, 40), rough=0.6))
    y = y0
    while y < y1 + 20:
        if not any(abs(y - c) < 16 for c in cross): rbox("OakDash", (0.6, 5.0, 0.03), P(0, y, 0.08), line, r=0)
        y += 11
    white = M("road_white", (250, 250, 250), 0.6)
    for c in cross:
        for sy in (-1, 1):
            for k in range(-4, 5):
                rbox("Zebra", (2.0, 4.6, 0.03), P(k * 2.4, c + sy * 14.8, 0.08), white, r=0)
        rbox("CrossRoad", (420, 22, 0.115), P(0, c, 0.0), road, r=0)
        for s in (-1, 1):
            for sx in (-1, 1): rbox("CrossWalk", (190, 6, 0.3), P(sx * (17.8 + 95), c + s * 14.8, 0.12), conc, r=0)
    # shops: blocks between cross streets, both sides
    rnd = random.Random(12); k = 0; shops = []
    blocks = [(y0, cross[0] - 17)] + [(cross[i] + 17, cross[i + 1] - 17) for i in range(len(cross) - 1)] + [(cross[-1] + 17, y1)]
    ROT = [x for x in SIGNS if x != "BAKERY"]; first = True
    for side in (-1, 1):
        for bi, (a, b) in enumerate(blocks):
            y = a; first = True
            while y < b - 8:
                w = min(rnd.choice((14, 16, 18, 20)), b - y)
                if w < 10: break
                h = rnd.choice((18, 20, 22, 24))
                label = "BAKERY" if (side == -1 and bi == 1 and first) else ROT[k % len(ROT)]; first = False
                nm = label.replace(" ", "_")
                shop(f"Shop{k}", P(side * 17.9, y + w / 2), w - 0.2, h, -side, (250, 190, 200) if label == "BAKERY" else SHOP_COLS[k % len(SHOP_COLS)],
                     sign_img=IMG(f"sign_{nm.lower()}"), awn=k)
                shops.append((side, y + w / 2, label)); k += 1; y += w
    # lamps + planters along the walks
    lamp = B.lamp_proto(at=(0, 0, -470)); trees = PL_trees()
    for s in (-1, 1):
        y = y0 + 6
        while y < y1:
            if not any(abs(y - c) < 20 for c in cross):
                B.place(lamp, P(s * 12.6, y), rz=math.radians(90 * s))
            y += 36
    # quay + railing + river + far bank + lighthouse
    rbox("Quay", (90, 14, 0.4), P(0, y1 + 7, 0.1), conc, r=0)
    rail = gloss("rail_white", (250, 250, 250), 0.4, 0.1)
    for i in range(-22, 23):
        rbox("RailPost", (0.3, 0.3, 3.0), P(i * 2.0, river_y - 6.5, 1.6), rail, r=0.05)
    for z in (1.4, 2.9): rbox("RailBar", (90, 0.25, 0.25), P(0, river_y - 6.5, z), rail, r=0.05)
    water = gloss("river_water", (40, 150, 230), 0.06, 0.9)
    bw = water.node_tree.nodes; bsdf = next(n for n in bw if n.type == "BSDF_PRINCIPLED")
    nz = water.node_tree.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.4
    bm = water.node_tree.nodes.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = 0.25
    water.node_tree.links.new(nz.outputs["Fac"], bm.inputs["Height"]); water.node_tree.links.new(bm.outputs["Normal"], bsdf.inputs["Normal"])
    rbox("RiverWall", (2600, 3, 3.0), P(0, river_y - 4.5, -1.4), M("quay_stone", (170, 166, 160), 0.85), r=0)
    rbox("River", (2600, 260, 0.2), P(0, river_y + 126, -1.6), water, r=0)
    rbox("FarBank", (2600, 400, 2.0), P(0, river_y + 455, -0.6), M("lawn", (96, 178, 74), 0.9), r=0)
    lh = V((x0 + 18, river_y + 280, 0.4)); red = gloss("lh_red", (220, 40, 40), 0.35, 0.3); wh = gloss("lh_white", (250, 250, 250), 0.35, 0.3)
    for i in range(8):
        _cyl(f"LH_{i}", lh + V((0, 0, 3 + i * 6)), 5.0 - i * 0.28, 6.0, red if i % 2 == 0 else wh)
    _cyl("LH_Deck", lh + V((0, 0, 50.5)), 4.6, 1.0, M("lh_dark", (40, 44, 52), 0.5))
    _cyl("LH_Lamp", lh + V((0, 0, 54)), 2.6, 6.0, done(K.glow("lh_glow", (255, 236, 160), 2.0)))
    SL._sphere("LH_Roof", lh + V((0, 0, 57.5)), 3.0, red, sc=(1, 1, 0.8))
    for i in range(40):
        a = rnd.uniform(-1, 1); B.place(trees[i % 2], V((x0 + a * 300, river_y + 300 + rnd.uniform(0, 140), 0.4)), rz=rnd.uniform(0, 6), s=rnd.uniform(1.4, 2.4))
    return dict(shops=shops, x0=x0, river_y=river_y, cross=cross, lh=lh)


_TREES = []


def PL_trees():
    if not _TREES: _TREES.extend([B.tree_proto("round", at=(0, 0, -520)), B.tree_proto("pine", at=(0, 0, -540))])
    return _TREES


def pole_sign(name, at, img, w, h, yaw_deg=0.0, pole_h=7.0, col=(70, 74, 84)):
    root = empty(name, V(at)); root.rotation_mode = "XYZ"
    pm = gloss("sign_pole", col, 0.3, 0.3)
    p = _cyl(name + "_Pole", V(at) + V((0, 0.1, pole_h / 2)), 0.14, pole_h, pm)
    o, _ = K.img_plane(name + "_Img", img, w, h, V(at) + V((0, -0.06, pole_h - h / 2 + 0.2)), emit=0.25)
    bk = rbox(name + "_Bk", (w + 0.1, 0.08, h + 0.1), V(at) + V((0, 0.0, pole_h - h / 2 + 0.2)), pm, r=0.02)
    _par([p, o, bk], root); root.rotation_euler = (0, 0, math.radians(yaw_deg))
    return root


def street_name(name, at, txt_img, yaw_deg=0.0):
    """Green street-name blade on a pole (two blades crossed)."""
    return pole_sign(name, at, txt_img, 3.6, 0.9, yaw_deg, pole_h=9.0)


# ================================================================== garbage truck
def garbage_truck(name, at, rz=0.0, col=(40, 160, 80)):
    L = V(at); root = empty(name, L); root.rotation_mode = "XYZ"
    c = gloss(f"gtruck{col}", col, 0.35, 0.4); w = gloss("gtruck_white", (240, 240, 238), 0.35, 0.3); dk = M("tire", (30, 30, 34), 0.8)
    gl = gloss("truck_glass", (110, 160, 210), 0.08, 0.8); rl = done(K.glow("tail_red", (255, 30, 30), 2.5))
    objs = [rbox(name + "_Cab", (6.4, 5.0, 6.0), L + V((0, -7.6, 3.6)), w, r=0.4),
            rbox(name + "_Win", (5.8, 0.25, 2.4), L + V((0, -10.15, 4.8)), gl, r=0.08),
            rbox(name + "_Body", (7.2, 13.0, 8.0), L + V((0, 1.6, 5.2)), c, r=0.6),
            rbox(name + "_Hop", (7.0, 2.6, 7.0), L + V((0, 9.0, 4.6)), gloss("gtruck_dark", (50, 56, 64), 0.4, 0.2), r=0.5),
            rbox(name + "_HopMouth", (5.6, 0.4, 3.2), L + V((0, 10.35, 4.0)), M("gtruck_in", (20, 22, 26), 0.9), r=0.1),
            rbox(name + "_Stripe", (7.3, 13.1, 0.6), L + V((0, 1.6, 3.2)), w, r=0.1)]
    for x in (-3.1, 3.1):
        objs.append(rbox(name + "_TL", (0.6, 0.3, 1.0), L + V((x, 10.4, 2.4)), rl, r=0.05))
        for y in (-7.6, 0.0, 5.0):
            objs.append(_cyl(name + "_Wh", L + V((x, y, 1.5)), 1.5, 1.0, dk, rot=(0, math.radians(90), 0)))
    _par(objs, root); root.rotation_euler = (0, 0, math.radians(rz))
    return root


# ================================================================== school front
def brick_mat(name, base=(186, 66, 50), dark=(150, 48, 38), mortar=(236, 226, 212), scale=0.42):
    """Brick wall in WORLD units (works on any box without UVs): brick texture on (x+y, z)."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    g = nt.nodes.new("ShaderNodeNewGeometry"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"
    cb = nt.nodes.new("ShaderNodeCombineXYZ"); br = nt.nodes.new("ShaderNodeTexBrick")
    nt.links.new(g.outputs["Position"], sp.inputs[0]); nt.links.new(sp.outputs[0], ad.inputs[0]); nt.links.new(sp.outputs[1], ad.inputs[1])
    nt.links.new(ad.outputs[0], cb.inputs[0]); nt.links.new(sp.outputs[2], cb.inputs[1]); nt.links.new(cb.outputs[0], br.inputs["Vector"])
    br.inputs["Color1"].default_value = cast.srgb(*base); br.inputs["Color2"].default_value = cast.srgb(*dark)
    br.inputs["Mortar"].default_value = cast.srgb(*mortar); br.inputs["Scale"].default_value = scale
    br.inputs["Mortar Size"].default_value = 0.025; br.inputs["Brick Width"].default_value = 0.5; br.inputs["Row Height"].default_value = 0.25
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.75
    b.inputs["Base Color"].default_value = cast.srgb(*base); m["look_done"] = True      # the look pass must not repaint it
    return m


def school_front(at, sign_img, banner_img=None):
    """Red-brick school with an OPEN doorway: through the doors you see a lit hallway (lockers, floor, posters, ceiling lights)."""
    A_ = V(at); P = lambda x, y, z=0.0: A_ + V((x, y, z))
    brick = brick_mat("school_brick"); trim = gloss("shop_trim", (250, 250, 246), 0.45, 0.1)
    glass = gloss("shop_glass", (60, 110, 170), 0.08, 0.8); dark = gloss("school_door", (30, 90, 200), 0.35, 0.3)
    DW, DH = 5.6, 9.2                                                  # half door width, door height
    rbox("School", (90 / 2 - DW, 24, 26), P(-(45 + DW) / 2, 12, 13), brick, r=0.1)
    rbox("SchoolR", (90 / 2 - DW, 24, 26), P((45 + DW) / 2, 12, 13), brick, r=0.1)
    rbox("SchoolTop", (2 * DW, 24, 26 - DH), P(0, 12, DH + (26 - DH) / 2), brick, r=0.1)
    rbox("SchoolCorn", (91, 25, 1.2), P(0, 12, 26), trim, r=0.1)
    rbox("SchoolBase", (90.4, 0.4, 1.4), P(0, -0.1, 0.7), gloss("school_base", (120, 120, 126), 0.7, 0.0), r=0.05)
    for row, z in enumerate((6.5, 17.5)):
        for i in range(10):
            x = -40 + i * 8.9
            if row == 0 and abs(x) < 9: continue
            rbox("SchWin", (4.4, 0.3, 5.4), P(x, -0.1, z), glass, r=0.04); rbox("SchWinF", (5.0, 0.25, 6.0), P(x, 0.02, z), trim, r=0.04)
    # door frame: two posts + lintel (the opening stays open)
    for sx in (-1, 1): rbox("SchDoorPost", (0.7, 0.6, DH + 0.4), P(sx * (DW + 0.2), -0.05, (DH + 0.4) / 2), trim, r=0.05)
    rbox("SchDoorLin", (2 * DW + 1.1, 0.6, 0.7), P(0, -0.05, DH + 0.35), trim, r=0.05)
    doors = []
    for k, x in enumerate((-DW / 2, DW / 2)):
        piv = empty(f"SchDoorPiv{k}", P(x + (-DW / 2 if k == 0 else DW / 2), -0.25, 0.0)); piv.rotation_mode = "XYZ"
        d = rbox(f"SchDoor{k}", (DW - 0.1, 0.3, DH - 0.2), P(x, -0.25, (DH - 0.2) / 2), dark, r=0.05); keep_parent(d, piv)
        gw = rbox(f"SchDoorGl{k}", (DW * 0.5, 0.34, DH * 0.35), P(x, -0.25, DH * 0.68), glass, r=0.03); keep_parent(gw, piv)
        doors.append(piv)
    # the hallway behind the doors
    L = 22.0; HW = 2 * DW - 0.2
    rbox("SchIn_Floor", (HW, L, 0.3), P(0, L / 2, 0.02), gloss("sch_floor", (90, 150, 230), 0.15, 0.2), r=0)
    for j in range(int(L // 2.2)):
        if j % 2: rbox("SchIn_Tile", (HW, 1.1, 0.02), P(0, 1.1 + j * 2.2, 0.18), gloss("sch_tile", (240, 240, 236), 0.2, 0.1), r=0)
    rbox("SchIn_Ceil", (HW, L, 0.3), P(0, L / 2, DH + 0.1), M("sch_ceil", (246, 244, 236), 0.8), r=0)
    for sx in (-1, 1):
        rbox("SchIn_Wall", (0.3, L, DH), P(sx * (HW / 2 + 0.15), L / 2, DH / 2), gloss("sch_wall", (250, 214, 90), 0.6, 0.0), r=0)
        for i in range(int((L - 3) // 1.7)):
            rbox("SchIn_Locker", (0.8, 1.55, 5.6), P(sx * (HW / 2 - 0.4), 2.2 + i * 1.7, 2.8),
                 gloss("locker_red" if sx < 0 else "locker_blue", (220, 60, 60) if sx < 0 else (60, 120, 220), 0.35, 0.3), r=0.05)
    rbox("SchIn_Back", (HW, 0.3, DH), P(0, L, DH / 2), gloss("sch_back", (60, 170, 120), 0.6, 0.0), r=0)
    rbox("SchIn_Poster", (3.6, 0.1, 2.6), P(-1.6, L - 0.2, 5.2), gloss("poster_yellow", (255, 214, 40), 0.6, 0), r=0.04)
    rbox("SchIn_Poster2", (2.4, 0.1, 3.0), P(2.4, L - 0.2, 5.0), gloss("poster_red", (230, 60, 60), 0.6, 0), r=0.04)
    for j in range(3):
        rbox("SchIn_Lamp", (2.4, 1.0, 0.12), P(0, 4 + j * 6.5, DH - 0.1), M("sch_lamp", (255, 255, 250), 0.3), r=0.02)
        K.point_light("SchIn_Light", P(0, 4 + j * 6.5, DH - 1.4), (255, 246, 226), 900, 3.0)
    K.img_plane("SchSign", sign_img, 40, 3.2, P(0, -0.3, 22.6), emit=0.3)
    if banner_img: K.img_plane("SchBanner", banner_img, 15.0, 3.4, P(0, -0.45, DH + 2.6), emit=0.35)
    for sx in (-1, 1):                                                 # balloon bunches at the banner ends
        for j, c in enumerate(((240, 60, 60), (255, 210, 40), (60, 140, 240))):
            _sphere("SchBalloon", P(sx * 8.4 + 0.5 * (j - 1), -0.9, DH + 3.6 + 0.6 * (j % 2)), 0.7, gloss(f"balloon{c}", c, 0.15, 0.3), sc=(1, 1, 1.18))
    rbox("SchStep", (16, 4, 0.5), P(0, -2.0, 0.25), M("conc", (214, 212, 206), 0.85), r=0.05)
    bell = SL._cyl("SchBell", P(0, -1.2, 13.6), 1.3, 1.6, gloss("bell_gold", (240, 190, 60), 0.2, 0.6))
    return dict(doors=doors, bell=bell, front=P(0, -4, 0))


# ================================================================== interiors
def wall_stripes(name, w, h, loc, rot_z, c1, c2, n=12):
    """A striped wallpaper wall: vertical bands of two colours (single plane facing -Y before rot_z)."""
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
        tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"
        wv.inputs["Scale"].default_value = n / 2.0
        try: wv.wave_profile = "SAW"
        except Exception: pass
        nt.links.new(tc.outputs["UV"], wv.inputs["Vector"])
        rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.interpolation = "CONSTANT"
        rp.color_ramp.elements[0].color = cast.srgb(*c1); rp.color_ramp.elements[1].position = 0.5; rp.color_ramp.elements[1].color = cast.srgb(*c2)
        nt.links.new(wv.outputs["Fac"], rp.inputs[0]); nt.links.new(rp.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.7
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=(math.radians(90), 0, rot_z))
    o = bpy.context.object; o.name = name + "_Pl"; o.scale = (w, h, 1); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(m)
    return o


def box_room(prefix, at, w, d, h, wall, floor, ceil=(246, 244, 240), lights=2200, open_s=True):
    A_ = V(at); P = lambda x, y, z=0.0: A_ + V((x, y, z))
    wm = gloss(prefix + "_wall", wall, 0.7, 0.0) if wall else None
    objs = [rbox(prefix + "_Floor", (w, d, 0.4), P(0, 0, -0.2), gloss("plank_floor_" + prefix, floor, 0.3, 0.3), r=0),
            rbox(prefix + "_Ceil", (w, d, 0.4), P(0, 0, h + 0.2), M(prefix + "_ceil", ceil, 0.8), r=0)]
    if wm:
        objs += [rbox(prefix + "_WallN", (w, 0.4, h), P(0, d / 2 + 0.2, h / 2), wm, r=0), rbox(prefix + "_WallW", (0.4, d, h), P(-w / 2 - 0.2, 0, h / 2), wm, r=0),
                 rbox(prefix + "_WallE", (0.4, d, h), P(w / 2 + 0.2, 0, h / 2), wm, r=0)]
        if not open_s: objs.append(rbox(prefix + "_WallS", (w, 0.4, h), P(0, -d / 2 - 0.2, h / 2), wm, r=0))
    for x in (-w / 4, w / 4):
        for y in (-d / 4, d / 4):
            K.point_light(prefix + "_Fill", P(x, y, h - 2), (255, 244, 226), lights, 3.0)
    K.point_light(prefix + "_FaceFill", P(0, -d / 4, 7), (255, 240, 222), 1400, 3.0)
    return objs


def window_view(name, at, w, h, rot_z=0.0):
    """A window in a wall: white frame + bright sky/garden picture behind glass (so interiors read as daytime)."""
    trim = gloss("shop_trim", (250, 250, 246), 0.45, 0.1)
    o, _ = K.img_plane(name + "_View", IMG("window_view"), w, h, V(at), rot=(math.radians(90), 0, rot_z), emit=1.0)
    fr = rbox(name + "_Fr", (w + 0.6, 0.3, h + 0.6), V(at) + V((0, 0.05, 0)), trim, r=0.05); fr.rotation_euler = (0, 0, rot_z)
    mid = rbox(name + "_Mul", (0.25, 0.35, h), V(at), trim, r=0.03); mid.rotation_euler = (0, 0, rot_z)
    return [o, fr, mid]


def wall_clock(name, at, r=1.4, rot_z=0.0):
    o, _ = K.img_plane(name, IMG("clock"), 2 * r, 2 * r, V(at), rot=(math.radians(90), 0, rot_z), emit=0.2, alpha=True)
    return o


def robe(J, col=(236, 170, 214), cuff=(255, 255, 255)):
    """A fluffy bathrobe over a Studio avatar: torso/arms/legs get a soft pastel terry material + a white belt and collar."""
    m = bpy.data.materials.new("robe_terry"); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = cast.srgb(*col); b.inputs["Roughness"].default_value = 0.85
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60.0; bm = nt.nodes.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = 0.25
    nt.links.new(nz.outputs["Fac"], bm.inputs["Height"]); nt.links.new(bm.outputs["Normal"], b.inputs["Normal"]); done(m)
    for o in [J["torso_obj"]] + list(J["limbs"]):
        if o.name.startswith("Leg"):
            continue
        o.data.materials.clear(); o.data.materials.append(m)
    for o in J["limbs"]:
        if o.name.startswith("Leg"):
            o.data.materials.clear(); o.data.materials.append(m)
    sc = bpy.context.scene; sc.frame_set(0); bpy.context.view_layer.update()
    s = J["root"].scale.x; t = J["torso_obj"]; c = t.matrix_world.translation; d = t.dimensions
    rq = J["root"].matrix_world.to_quaternion()
    wm = gloss("robe_belt", cuff, 0.7, 0)
    belt = rbox("RobeBelt", (d.x * 1.04, d.y * 1.12, 0.32 * s), c + V((0, 0, -d.z * 0.12)), wm, r=0.1 * s); belt.rotation_mode = "QUATERNION"; belt.rotation_quaternion = rq
    col_ = rbox("RobeCollar", (d.x * 0.7, d.y * 1.1, 0.5 * s), c + V((0, 0, d.z * 0.42)), wm, r=0.2 * s); col_.rotation_mode = "QUATERNION"; col_.rotation_quaternion = rq
    for o in (belt, col_): keep_parent(o, J["torso"])
    return m


def trash_bag(name, s=1.0):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    m = gloss("trash_bag", (30, 34, 40), 0.25, 0.4)
    o = _sphere(name + "_B", V((0, 0, 0)), 0.9 * s, m, sc=(1.0, 0.9, 1.15)); o.parent = root
    t = _sphere(name + "_T", V((0, 0, 1.0 * s)), 0.25 * s, m, sc=(1, 1, 1.4)); t.parent = root
    return root


def ball(name, s=1.0, col=(230, 40, 40)):
    return _sphere(name, V((0, 0, 0)), 0.7 * s, gloss(f"ball{col}", col, 0.3, 0.5))


def jam_jar(name, s=1.0, jam=(170, 20, 50)):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    g = K.glass("jar_glass", (230, 240, 250), 0.3); j = gloss(f"jam{jam}", jam, 0.25, 0.5); lid = gloss("jar_lid", (240, 190, 50), 0.25, 0.6)
    o1 = _cyl(name + "_Jam", V((0, 0, 0.55 * s)), 0.5 * s, 1.0 * s, j); o2 = _cyl(name + "_Glass", V((0, 0, 0.6 * s)), 0.56 * s, 1.2 * s, g)
    o3 = _cyl(name + "_Lid", V((0, 0, 1.28 * s)), 0.6 * s, 0.22 * s, lid); o4 = rbox(name + "_Label", (0.9 * s, 0.1 * s, 0.45 * s), V((0, -0.55 * s, 0.6 * s)), gloss("jar_label", (250, 246, 230), 0.6, 0), r=0.02)
    for o in (o1, o2, o3, o4): o.parent = root
    return dict(root=root, lid=o3)


def bowl(name, s=1.0, food=(226, 196, 150)):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    w = gloss("bowl_white", (250, 250, 250), 0.25, 0.5); f = gloss(f"food{food}", food, 0.6, 0.1)
    o1 = _cyl(name + "_B", V((0, 0, 0.4 * s)), 1.1 * s, 0.8 * s, w); o2 = _cyl(name + "_F", V((0, 0, 0.78 * s)), 1.0 * s, 0.1 * s, f)
    o3 = rbox(name + "_Spoon", (0.18 * s, 1.8 * s, 0.08 * s), V((0.3 * s, 0.4 * s, 0.95 * s)), gloss("spoon", (200, 204, 212), 0.2, 0.7), r=0.03)
    o3.rotation_euler = (math.radians(25), 0, math.radians(20))
    for o in (o1, o2, o3): o.parent = root
    return dict(root=root, spoon=o3)


def kitchen(at):
    """Yellow kitchen: 4 walls, window, wall clock, wooden table + stools, a long counter (jars) along the back wall."""
    A_ = V(at); P = lambda x, y, z=0.0: A_ + V((x, y, z))
    box_room("KT", A_, 34, 26, 15, (250, 214, 110), (176, 116, 70), open_s=False)
    window_view("KT_Win", P(-4.0, 12.85, 8.6), 7.0, 5.0)
    wall_clock("KT_Clock", P(6.5, 12.85, 10.4), 1.5)
    wood = gloss("kt_wood", (150, 92, 52), 0.4, 0.2); top = gloss("kt_top", (240, 240, 236), 0.3, 0.3)
    rbox("KT_Table", (10.0, 6.0, 0.4), P(0, 0, 3.0), wood, r=0.1)
    for x in (-4.5, 4.5):
        for y in (-2.5, 2.5): rbox("KT_TLeg", (0.4, 0.4, 3.0), P(x, y, 1.5), wood, r=0.05)
    for y in (-4.6, 4.6): rbox("KT_Stool", (2.4, 2.4, 2.0), P(0, y, 1.0), gloss("kt_stool", (220, 60, 60), 0.4, 0.2), r=0.2)
    rbox("KT_Counter", (30.0, 3.6, 3.6), P(0, 11.2, 1.8), gloss("kt_cab", (60, 140, 200), 0.4, 0.2), r=0.08)
    rbox("KT_CounterTop", (30.4, 4.0, 0.3), P(0, 11.1, 3.75), top, r=0.05)
    return dict(table=P(0, 0, 3.2), seatN=P(0, 4.6, 2.0), seatS=P(0, -4.6, 2.0), counter=P(0, 9.6, 3.9))


def mustard(name, s=1.0):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    y = gloss("mustard_yellow", (255, 210, 20), 0.25, 0.5); r = gloss("mustard_red", (220, 40, 40), 0.3, 0.4)
    o1 = _cyl(name + "_B", V((0, 0, 0.9 * s)), 0.45 * s, 1.8 * s, y); o2 = _cyl(name + "_Cap", V((0, 0, 1.95 * s)), 0.3 * s, 0.3 * s, r)
    o3 = _cyl(name + "_Tip", V((0, 0, 2.3 * s)), 0.08 * s, 0.4 * s, r)
    for o in (o1, o2, o3): o.parent = root
    return root


def fries(name, s=1.0):
    root = empty(name, V((0, 0, 0))); w = gloss("plate_white", (250, 250, 250), 0.25, 0.5); f = gloss("fries", (250, 200, 70), 0.5, 0.1)
    _cyl(name + "_Plate", V((0, 0, 0.05 * s)), 1.5 * s, 0.1 * s, w).parent = root
    rnd = random.Random(4)
    for i in range(14):
        o = rbox(name + f"_F{i}", (0.16 * s, 1.2 * s, 0.16 * s), V((rnd.uniform(-0.8, 0.8) * s, rnd.uniform(-0.6, 0.6) * s, (0.2 + 0.1 * (i % 3)) * s)), f, r=0.03)
        o.rotation_euler = (0, 0, rnd.uniform(0, 3)); o.parent = root
    return root


def splat(name, at, f, s=1.0, n=14, seed=3):
    """All of the mustard at once: a yellow heap on the plate + blobs flying out (appear at f)."""
    rnd = random.Random(seed); y = gloss("mustard_yellow", (255, 210, 20), 0.25, 0.5); objs = []
    heap = _sphere(name + "_Heap", V(at), 0.9 * s, y, sc=(1.3, 1.3, 0.5)); objs.append(heap)
    A.scale(heap, f - 1, (0, 0, 0), "CONSTANT"); A.scale(heap, f, (0.3, 0.3, 0.3)); A.scale(heap, f + 4, (1.3, 1.3, 0.5))
    for i in range(n):
        b = _sphere(name + f"_Blob{i}", V(at), 0.2 * s, y)
        d = V((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.3, 1.2))).normalized() * rnd.uniform(1.5, 3.5) * s
        A.scale(b, f - 1, (0, 0, 0), "CONSTANT"); A.scale(b, f, (1, 1, 1))
        for k in range(0, 13, 3):
            t = k / 30; A.loc(b, f + k, V(at) + d * t * 4 + V((0, 0, -6 * t * t)))
        objs.append(b)
    return objs


def body_streaks(J, f0, f1, n=12, seed=5, col=(255, 255, 255)):
    """Speed lines riding with a runner: thin glowing bars behind and around the body, flickering."""
    rnd = random.Random(seed); m = done(K.glow("streak_glow", col, 3.5)); s = J["root"].scale.x; out = []
    sc = bpy.context.scene; sc.frame_set(0); bpy.context.view_layer.update(); o0 = J["root"].matrix_world.translation.copy()
    rq = J["root"].matrix_world.to_quaternion()
    for i in range(n):
        ln = rnd.uniform(2.5, 6.0) * s; x = rnd.uniform(-2.2, 2.2) * s; z = rnd.uniform(0.4, 5.6) * s
        o = rbox(f"BStreak{seed}_{i}", (0.05 * s, ln, 0.05 * s), o0 + rq @ V((x, ln / 2 + rnd.uniform(0.6, 2.0) * s, z)), m, r=0)
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = rq; o.visible_shadow = False; keep_parent(o, J["root"])
        A.scale(o, 0, (0, 0, 0), "CONSTANT")
        for f in range(f0, f1 + 1, 2):
            on = rnd.random() < 0.75; A.scale(o, f, (1, 1, 1) if on else (0, 0, 0), "CONSTANT")
        A.scale(o, f1 + 1, (0, 0, 0), "CONSTANT"); out.append(o)
    return out


def fence_post(name, at, h=3.0):
    w = gloss("post_wood", (130, 84, 48), 0.6, 0.0)
    o = rbox(name, (1.0, 1.0, h), V(at) + V((0, 0, h / 2)), w, r=0.08)
    rbox(name + "_Rail", (7.0, 0.5, 0.6), V(at) + V((3.5, 0, h * 0.7)), w, r=0.06)
    return V(at) + V((0, 0, h))
