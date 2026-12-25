# crowd.py: a big crowd of full heroes that builds in about a minute. A few real heroes are posed and baked into one mesh each, then repeated as linked copies.
# A copy cannot move its arms, it can only move as a whole. Use real heroes for anyone close to the camera.
# The head stays a separate object: its face is projected from the head's own centre.
#   import crowd
#   P = crowd.protos(seed, faces=["scream", "shock"], poses=["panicR", "panicL", "sprint"])
#   people = crowd.field(P, center=(0, 40, 0), width=30, depth=40, n=80, facing=(0, 0))
#   crowd.hop(people, FW(30))                 a jump of the whole crowd on a word
#   crowd.bob(people, FW(20), FW(50))         a small bounce so the crowd in the frame is never frozen
#   crowd.swap(calm, scared, FW(44))          on a cut only: one crowd leaves, another comes
import math, random
import bpy
from mathutils import Vector as V, Matrix
import act as A, factory as F, hero_gen


# joint name -> (x, y, z) degrees. Shoulder X negative raises the arm forward.
POSES = {
    "stand": {},
    "lookup": dict(neck=(-24, 0, 0), torso=(-4, 0, 0), shoulderR=(-6, 12, 0), shoulderL=(-6, -12, 0)),
    "panicR": dict(torso=(14, 0, 4), neck=(-8, 0, 0), shoulderR=(-172, 10, 0), shoulderL=(-160, -14, 0), elbowR=(-22, 0, 0), elbowL=(-34, 0, 0), hipR=(-38, 0, 0), hipL=(30, 0, 0), kneeL=(62, 0, 0), kneeR=(14, 0, 0)),
    "panicL": dict(torso=(14, 0, -4), neck=(-8, 0, 0), shoulderR=(-155, 16, 0), shoulderL=(-175, -6, 0), elbowR=(-40, 0, 0), elbowL=(-16, 0, 0), hipR=(30, 0, 0), hipL=(-38, 0, 0), kneeR=(62, 0, 0), kneeL=(14, 0, 0)),
    "sprint": dict(torso=(18, 0, 0), neck=(-12, 0, 0), shoulderR=(38, 8, 0), shoulderL=(-62, -8, 0), elbowR=(-88, 0, 0), elbowL=(-88, 0, 0), hipR=(-46, 0, 0), hipL=(34, 0, 0), kneeL=(78, 0, 0), kneeR=(20, 0, 0)),
    "wide": dict(shoulderR=(-10, 112, 0), shoulderL=(-10, -112, 0), elbowR=(-30, 0, 0), elbowL=(-30, 0, 0), hipR=(0, 12, 0), hipL=(0, -12, 0)),
    "wave": dict(torso=(0, -5, 0), neck=(0, 6, 0), shoulderR=(-10, 150, 0), elbowR=(-34, 0, 0), shoulderL=(-8, -14, 0), hipR=(0, 6, 0), hipL=(0, -6, 0)),
    "jump": dict(torso=(6, 0, 0), shoulderR=(-168, 24, 0), shoulderL=(-168, -24, 0), elbowR=(-14, 0, 0), elbowL=(-14, 0, 0), hipR=(-60, 10, 0), hipL=(-16, -10, 0), kneeR=(96, 0, 0), kneeL=(72, 0, 0)),
    "point": dict(torso=(4, 0, 10), neck=(0, 0, -8), shoulderR=(-92, 0, 0), elbowR=(-4, 0, 0), shoulderL=(-2, -34, 0), elbowL=(-100, 0, 0), hipR=(-8, 8, 0), hipL=(4, -8, 0)),
    "cheer": dict(torso=(0, 6, 0), shoulderR=(-30, 172, 0), elbowR=(-18, 0, 0), shoulderL=(-60, -50, 0), elbowL=(-120, 0, 0), hipR=(0, 8, 0), hipL=(0, -8, 0)),
    "scream": dict(torso=(10, 0, 0), neck=(-5, 0, 0), shoulderR=(-96, 22, 0), shoulderL=(-96, -22, 0), elbowR=(-104, 0, 0), elbowL=(-104, 0, 0)),
}


def bake_hero(spec, face, pose, name):
    """Builds one posed hero far below the scene and leaves one static mesh."""
    before = set(bpy.data.objects); at = V((0, 0, -500)); J = F.build(spec, at, face=face, joints=True)
    for k, v in (POSES[pose] if isinstance(pose, str) else pose or {}).items():
        if k in J:
            J[k].rotation_quaternion = A.q(*v)
    head = J["head"]; bpy.context.view_layer.update(); new = [o for o in bpy.data.objects if o not in before]; meshes = [o for o in new if o.type == "MESH"]
    for o in list(bpy.context.selected_objects):
        o.select_set(False)
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]; bpy.ops.object.convert(target="MESH"); bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    head.select_set(False); bpy.context.view_layer.objects.active = next(o for o in meshes if o != head); bpy.ops.object.join()
    m = bpy.context.view_layer.objects.active; m.name = name; m.data.transform(m.matrix_world); m.matrix_world = Matrix.Identity(4); m.data.transform(Matrix.Translation(-at)); m.location = at
    for o in [o for o in bpy.data.objects if o not in before and o not in (m, head)]:
        bpy.data.objects.remove(o)
    bpy.context.view_layer.update(); mw = head.matrix_world.copy(); head.parent = m; head.matrix_parent_inverse = m.matrix_world.inverted(); head.matrix_world = mw
    m["crowd_head"] = head.name; head.hide_render = True; head.hide_viewport = True; m.hide_render = True; m.hide_viewport = True; return m


def protos(seed, faces, poses, n=12):
    specs = []; k = 0
    while len(specs) < n:
        specs += hero_gen.roll(seed + k, 12); k += 1
    return [bake_hero(specs[i], faces[i % len(faces)], poses[i % len(poses)], f"CrowdHero{i}") for i in range(n)]


def place(proto, loc, rz=0.0, s=1.0):
    c = proto.copy(); bpy.context.collection.objects.link(c); c.location = V(loc); c.rotation_mode = "XYZ"; c.rotation_euler = (0, 0, rz); c.scale = (s, s, s)
    c.hide_render = False; c.hide_viewport = False
    src = bpy.data.objects[proto["crowd_head"]]; local = proto.matrix_world.inverted() @ src.matrix_world     # head relative to the body, whatever the copy does
    h = src.copy(); bpy.context.collection.objects.link(h); h.parent = c; h.matrix_parent_inverse = Matrix.Identity(4); h.matrix_basis = local; h.hide_render = False; h.hide_viewport = False
    return c


def field(P, center=(0, 0, 0), width=30.0, depth=30.0, n=60, facing=None, seed=1, gap=4.2, keep_clear=()):
    """n copies scattered over a rectangle in rows. facing: the (x, y) point everyone looks at, None for along -Y.
    keep_clear: (x, y, radius) spots to leave empty, for real characters and props. Returns the copies."""
    r = random.Random(seed); c = V(center); out = []; cols = max(1, int(width / gap)); rows = max(1, int(depth / gap))
    cells = [(i, j) for j in range(rows) for i in range(cols)]; r.shuffle(cells)
    for i, j in cells:
        if len(out) >= n: break
        x = c.x + (i + 0.5) / cols * width - width / 2 + r.uniform(-0.25, 0.25) * gap; y = c.y + (j + 0.5) / rows * depth - depth / 2 + r.uniform(-0.25, 0.25) * gap
        if any((x - a) ** 2 + (y - b) ** 2 < rad ** 2 for a, b, rad in keep_clear): continue
        rz = r.uniform(-0.3, 0.3)
        if facing is not None: rz += math.atan2(facing[0] - x, -(facing[1] - y))
        out.append(place(P[len(out) % len(P)], (x, y, c.z), rz=rz, s=r.uniform(0.95, 1.06)))
    print("CROWD", len(out), "copies of", len(P), flush=True); return out


def _key_z(o, f, z):
    o.location.z = z; o.keyframe_insert("location", index=2, frame=f)


def hop(people, f, h=3.0, dur=14, spread=6, seed=3):
    """Everyone jumps once around frame f, not quite together."""
    r = random.Random(seed)
    for o in people:
        z = o.location.z; a = f + r.randint(0, spread); top = h * r.uniform(0.75, 1.2)
        _key_z(o, a - 1, z); _key_z(o, a + dur // 2, z + top); _key_z(o, a + dur, z)


def bob(people, f0, f1, h=0.35, period=8, seed=4):
    """Small bounce from f0 to f1."""
    r = random.Random(seed)
    for o in people:
        z = o.location.z; f = f0 - r.randint(0, period)
        while f < f1:
            _key_z(o, f, z); _key_z(o, f + period // 2, z + h); f += period
        _key_z(o, f, z)


def swap(old, new, f):
    """On a cut only: old copies leave the world and new ones arrive at frame f. A jump seen on screen smears, so never use it inside a shot."""
    for o in old:
        p = o.location.copy(); o.keyframe_insert("location", frame=f - 1); o.location = (p.x, p.y, p.z - 3000); o.keyframe_insert("location", frame=f); o.location = p
    for o in new:
        p = o.location.copy(); o.location = (p.x, p.y, p.z - 3000); o.keyframe_insert("location", frame=f - 1); o.location = p; o.keyframe_insert("location", frame=f)
    for o in list(old) + list(new):
        for fc in A._fcurves(o.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
