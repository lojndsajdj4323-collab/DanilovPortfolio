def fix_soles(J):
    """The kid R6 rig's left sole is one plate under both feet (1.45 wide): replace it with a copy of the right sole under the left foot."""
    sc.frame_set(0); bpy.context.view_layer.update()
    soles = [o for o in J["objs"] if o.name.startswith("Sole") and o.type == "MESH" and o.parent]
    R_s = next((o for o in soles if o.parent.name.startswith("KneeR")), None)
    for o in soles:
        if o is R_s or R_s is None or not o.parent.name.startswith("KneeL") or o.dimensions.x < 1.1 * R_s.dimensions.x: continue
        d = o.parent.matrix_world.translation - R_s.parent.matrix_world.translation
        mw = R_s.matrix_world.copy(); mw.translation = mw.translation + d
        o.data = R_s.data.copy(); o.matrix_world = mw
    bpy.context.view_layer.update()


def dummy():
    """The first R6 built in a scene gets a broken wide sole: build a throwaway one far away first."""
    char2("zz_dummy", ADULT, FAR + V((900, 0, 0)))


JOINTS = ("shoulderR", "shoulderL", "neck", "torso", "hipR", "hipL", "elbowR", "elbowL", "kneeR", "kneeL")
FAR = V((0, 2000, -400))
CHEST = dict(shoulderR=(-50, 0, 25), elbowR=(-60, 0, 0), shoulderL=(-50, 0, -25), elbowL=(-60, 0, 0))
FACE = dict(shoulderR=(-45, 0, 30), elbowR=(-100, 0, 0), shoulderL=(-45, 0, -30), elbowL=(-100, 0, 0))
REST = dict(shoulderR=(0, 0, 0), elbowR=(0, 0, 0), shoulderL=(0, 0, 0), elbowL=(0, 0, 0))
UPV = dict(shoulderR=(0, 140, 0), elbowR=(-20, 0, 0), shoulderL=(0, -140, 0), elbowL=(-20, 0, 0))
CROSS = dict(shoulderR=(-50, 0, 40), elbowR=(-100, 0, 0), shoulderL=(-45, 0, -40), elbowL=(-100, 0, 0))
PUSHA = dict(shoulderR=(-85, 0, 8), elbowR=(-20, 0, 0), shoulderL=(-85, 0, -8), elbowL=(-20, 0, 0))
POINTR = dict(shoulderR=(-88, 0, 0), elbowR=(0, 0, 0))
THINK = dict(shoulderR=(-40, 0, 30), elbowR=(-125, 0, 0), shoulderL=(-30, 0, -30), elbowL=(-80, 0, 0))
UP2 = dict(shoulderR=(-170, 0, 8), elbowR=(0, 0, 0), shoulderL=(-170, 0, -8), elbowL=(0, 0, 0))          # both arms straight up (holding strings)
REACH = dict(shoulderR=(-165, 0, 4), elbowR=(-10, 0, 0))                                                 # right arm reaches up


# ------------------------------------------------------------------ helpers (from V003-V106)
def hold_pose(J, f, keys=JOINTS):
    sc.frame_set(f)
    for k in keys:
        if k in J: J[k].keyframe_insert("rotation_quaternion", frame=f)


def move(J, f, dur, **joints):
    hold_pose(J, f, tuple(joints)); A.pose(J, f + dur, **joints)


def hold_root(J, f):
    sc.frame_set(f); r = J["root"]
    for path in ("location", "rotation_quaternion"):
        r.keyframe_insert(path, frame=f); A._interp(r, path, f, "CONSTANT")


def walk(J, f0, f1, p0, p1, run=False, face=True):
    hold_root(J, f0 - 1); hold_pose(J, f0 - 1)
    A.locomote(J, f0, f1, V(p0), V(p1), run=run, face=face)


def turn(J, f, yaw, dur=6):
    sc.frame_set(f); r = J["root"]; r.keyframe_insert("rotation_quaternion", frame=f)
    r.rotation_quaternion = A.q(0, 0, yaw); r.keyframe_insert("rotation_quaternion", frame=f + dur)


def wiggle(J, joint, f0, f1, base, amp, axis=2, step=4):
    f = f0; s = 1
    while f <= f1:
        v = list(base); v[axis] += amp * s; A.rot(J[joint], f, *v); s = -s; f += step


def keep(J, f0, f1, step=4, **joints):
    for f in range(f0, f1 + 1, step): A.pose(J, f, **joints)


def freeze(J, f0, f1):
    """Hold every joint and the root still from f0 to f1 (time is paused for him)."""
    hold_pose(J, f0); hold_pose(J, f1); hold_root(J, f0)
    for k in JOINTS:
        if k in J: A._interp(J[k], "rotation_quaternion", f0, "CONSTANT")


def sit_at(J, f, seat, yaw, straight=False, **arms):
    s = J["root"].scale.x
    if s < 0.05 * J["B"]["s"]: s = J["B"]["s"]          # vanished right now (scale ~0): sit at full size, she appears into this pose
    lh = J["B"]["leg"][1] * s; p = V(seat) - V((0, 0, lh))
    tp(J, f, p, yaw); hold_pose(J, f - 1)
    A.pose(J, f, **dict(dict(hipR=(-90, 0, 0), hipL=(-90, 0, 0), kneeR=(0 if straight else 90, 0, 0), kneeL=(0 if straight else 90, 0, 0)), **arms))


def stand_now(J, f, at, yaw, **arms):
    tp(J, f, at, yaw); hold_pose(J, f - 1)
    A.pose(J, f, **dict(dict(hipR=(0, 0, 0), hipL=(0, 0, 0), kneeR=(0, 0, 0), kneeL=(0, 0, 0), torso=(0, 0, 0), neck=(0, 0, 0),
                             shoulderR=(0, 0, 0), shoulderL=(0, 0, 0), elbowR=(0, 0, 0), elbowL=(0, 0, 0)), **arms))


def yaw_to(a, b): return A.yaw_to((b[0] - a[0], b[1] - a[1]))


def mk_push(p0, t0, lens, d=1.2):
    fn = push(V(p0), V(t0), lens, d); fn.fstop = 5.6          # look R: crisp backgrounds like the reference (was f/2.2)
    return fn


def deep(fn, fstop=6.0):
    fn.fstop = fstop; return fn


def man(w0, w1, fn):
    for k, (a, b, lab) in enumerate(E.SHOTS):
        if (FW(w0) if w0 else 0) <= a < (FW(w1) if w1 < len(E.W) else 10 ** 9): MANUAL[k] = fn


def body_cam(J, dist=6.0, lens=32, az=25, h=0.5, tz=-1.3, d=0.6, at=None, fstop=4.5):
    """3/4 acting medium: face in the upper third, hands and torso in frame. az = degrees around the character from its facing."""
    def fn(i, u):
        sc.frame_set(at if at is not None else sc.frame_current)
        M_ = J["root"].matrix_world.to_3x3(); fw = M_ @ V((0, -1, 0)); fw.z = 0; fw.normalize()
        a = math.radians(az); dv = V((fw.x * math.cos(a) - fw.y * math.sin(a), fw.x * math.sin(a) + fw.y * math.cos(a), 0))
        s = J["root"].scale.x; t = hp(J) + V((0, 0, tz * s)); p = t + dv * (dist - d * ease(u)) * s + V((0, 0, (h - tz) * s))
        return look(p, t, lens)
    fn.fstop = fstop; fn.smooth = True              # V212: LINEAR camera inside the shot (a tracked runner stays sharp under motion blur)
    return fn


def leap(J, f0, f1, p0, p1, h=2.0, steps=8):
    p0, p1 = V(p0), V(p1)
    for i in range(steps + 1):
        u = i / steps; A.loc(J["root"], round(f0 + (f1 - f0) * u), p0.lerp(p1, u) + V((0, 0, 4 * h * u * (1 - u))), "LINEAR")


def vis_range(objs, f0, f1):
    """Objects exist only inside [f0, f1] (scale keys)."""
    for o in objs:
        o = R_(o) if isinstance(o, dict) else o
        if "base_scale" not in o: o["base_scale"] = list(o.scale)
        s = tuple(o["base_scale"])
        if not (o.animation_data and o.animation_data.action and any(fc.data_path == "scale" for fc in A._fcurves(o.animation_data.action))):
            A.scale(o, 0, (0, 0, 0) if f0 > 1 else s, "CONSTANT")
        if f0 > 1: A.scale(o, f0 - 1, (0, 0, 0), "CONSTANT"); A.scale(o, f0, s, "CONSTANT")
        A.scale(o, f1, s, "CONSTANT"); A.scale(o, f1 + 1, (0, 0, 0), "CONSTANT")


def unfight(names, m=0.06):
    bpy.context.view_layer.update()
    for o in bpy.data.objects:
        if o.type == "MESH" and any(o.name == n or o.name.startswith(n + ".") for n in names):
            d = o.dimensions; o.scale = tuple(sv * (dd + m) / dd if dd > 1e-4 else sv for sv, dd in zip(o.scale, d))


def hide_objs(prefixes):
    for o in bpy.data.objects:
        if any(o.name.startswith(p) for p in prefixes): o.hide_render = True; o.hide_viewport = True


def fallback_subjects():
    for w, lab in ANCH:
        nm = lab.split(":")[0]
        if nm not in SUB: SUB[nm] = Subject(V((0, 0, 4)), (0, -1, 0), 3.0)


# ------------------------------------------------------------------ remote helpers
NL = [0]


def light_pulse(at, keys, col=(140, 200, 255), radius=1.0):
    NL[0] += 1; lt = K.point_light(f"Pulse{NL[0]}", V(at), col, 0, radius)
    for fr, e in keys: lt.data.energy = e; lt.data.keyframe_insert("energy", frame=fr)
    return lt


def age(J, f, k, dur=8, puff=True, seed=1):
    """Scale the whole character (k x its built size) over dur frames: ageing / turning into a baby; k=0 = vanish."""
    r = J["root"]; s0 = J["B"]["s"]
    sc.frame_set(f); cur = r.scale.x
    A.scale(r, f, cur); A.scale(r, f + dur, max(k * s0, 0.0001))
    if puff:
        p = J["root"].matrix_world.translation.copy()
        vfx.puff(p + V((0, 0, 2.0)), f + 1, n=10, size=0.6, color=(255, 236, 170), spread=1.8, rise=2.0, life=14, seed=seed)
        vfx.debris(p + V((0, 0, 3.0)), f + 1, n=10, color=(255, 246, 200), size=0.14, speed=6, up=5, ground=-50, life=14, seed=seed + 40)


def set_scale(J, f, k):
    A.scale(J["root"], f, k * J["B"]["s"], "CONSTANT")




def hold_front(R, J, fwd=1.1, down=1.6, side=0.0, face_back=False, tilt=0.0, parent="torso"):
    """A prop held in front of the chest (rest pose, frame 0), parented to the torso. face_back: its -Y side (picture/page)
    turns toward the holder (he reads it; a camera behind him sees it over his shoulder)."""
    sc.frame_set(0); bpy.context.view_layer.update()
    s = J["B"]["s"]; rq = J["root"].matrix_world.to_quaternion(); fw = rq @ V((0, -1, 0)); rt = rq @ V((-1, 0, 0))
    h = J["head"].matrix_world.translation
    rot = rq.to_matrix() @ (Matrix.Rotation(math.pi, 3, "Z") if face_back else Matrix.Identity(3)) @ Matrix.Rotation(math.radians(tilt), 3, "X")
    root = R["root"] if isinstance(R, dict) else R; root.rotation_mode = "QUATERNION"
    root.matrix_world = Matrix.Translation(h + fw * fwd * s + V((0, 0, -down * s)) + rt * side * s) @ rot.to_4x4()
    bpy.context.view_layer.update(); keep_parent(root, J[parent])


def hand_pt(J, side, f=None, k=0.40):
    """The palm of an R6 hand in world space at frame f: the arm is L long from its top, the elbow empty sits at its middle,
    the palm k*L below it (0.5 = the very end of the arm)."""
    if f is not None: sc.frame_set(f)
    bpy.context.view_layer.update(); top, aw, L, sx = J[f"arm{side}_geom"]
    return J["elbow" + side].matrix_world @ V((0, 0, -L * k))


def grip2(R, J, f, centre=(0.0, 0.0, 0.0), face_back=False, tilt=0.0, parent="torso"):
    """A two-handed prop: its root goes between the two palms at frame f (the pose must already be keyed there) and rides
    on the torso. centre = the prop point (in its own space) that should sit between the hands."""
    pr, pl = hand_pt(J, "R", f), hand_pt(J, "L", f); mid = (pr + pl) / 2
    rq = J["root"].matrix_world.to_quaternion()
    rot = rq.to_matrix() @ (Matrix.Rotation(math.pi, 3, "Z") if face_back else Matrix.Identity(3)) @ Matrix.Rotation(math.radians(tilt), 3, "X")
    root = R["root"] if isinstance(R, dict) else R; root.rotation_mode = "QUATERNION"
    root.matrix_world = Matrix.Translation(mid - rot @ V(centre)) @ rot.to_4x4()
    bpy.context.view_layer.update(); keep_parent(root, J[parent])
    return (pr - pl).length


def edge_grip(R, J, f, width, face_back=False, tilt=0.0, centre=(0.0, 0.0, 0.0), parent="torso"):
    """Hold a flat prop (photo, frame) by its SIDE EDGES: spread the shoulders (z) at frame f until the palms are exactly the
    prop's width + one hand apart, then grip2 it. Returns the arm pose used (to reuse in later moves)."""
    sc.frame_set(f); bpy.context.view_layer.update()
    eR = J["shoulderR"].rotation_quaternion.to_euler("XYZ"); eL = J["shoulderL"].rotation_quaternion.to_euler("XYZ")
    bx, by = math.degrees(eR.x), math.degrees(eR.y); lx, ly = math.degrees(eL.x), math.degrees(eL.y)
    aw = J["B"]["arm"]; aw = (aw[0] if isinstance(aw, (tuple, list)) else aw) * J["root"].scale.x
    target = width + aw + 0.06; best = None
    for z in range(-60, 61, 2):
        A.pose(J, f, shoulderR=(bx, by, z), shoulderL=(lx, ly, -z))
        d = (hand_pt(J, "R", f) - hand_pt(J, "L", f)).length
        if best is None or abs(d - target) < best[0]: best = (abs(d - target), z)
    z = best[1]; pose = dict(shoulderR=(bx, by, z), shoulderL=(lx, ly, -z))
    A.pose(J, f, **pose)
    grip2(R, J, f, centre=centre, face_back=face_back, tilt=tilt, parent=parent)
    return pose


def grip1(R, J, side, f, off=(0.0, 0.0, 0.0), rz=0.0):
    """A one-hand prop: its root at the palm at frame f, oriented with the forearm, parented to the forearm (elbow empty)."""
    p = hand_pt(J, side, f); el = J["elbow" + side]; rot = el.matrix_world.to_3x3().normalized() @ Matrix.Rotation(math.radians(rz), 3, "Z")
    root = R["root"] if isinstance(R, dict) else R; root.rotation_mode = "QUATERNION"
    root.matrix_world = Matrix.Translation(p + rot @ V(off)) @ rot.to_4x4()
    bpy.context.view_layer.update(); keep_parent(root, el)


def grip_handle(R, J, side, f, grip_z):
    """A tool held by its handle (local +Z, grip at grip_z): the fist closes on the grip, the handle stands across the forearm,
    head up and away; parented to the forearm so it swings with it."""
    p = hand_pt(J, side, f); el = J["elbow" + side]
    a = (el.matrix_world.to_3x3().normalized() @ V((0, 0, -1))).normalized()
    u = V((0, 0, 1)) - a * a.z; u = u.normalized() if u.length > 1e-3 else V((0, 1, 0))
    z = -u; y = a; x = y.cross(z).normalized()
    rot = Matrix((x, y, z)).transposed()
    root = R["root"] if isinstance(R, dict) else R; root.rotation_mode = "QUATERNION"
    root.matrix_world = Matrix.Translation(p + u * grip_z) @ rot.to_4x4()
    bpy.context.view_layer.update(); keep_parent(root, el)


def on_palm(R, J, side, f, lift=0.3, fwd=0.0):
    """A box resting upright on the open hand (not through it): root (box bottom centre) just above the palm, turned with the body."""
    p = hand_pt(J, side, f, k=0.5); rq = J["root"].matrix_world.to_quaternion()
    root = R["root"] if isinstance(R, dict) else R; root.rotation_mode = "QUATERNION"
    root.matrix_world = Matrix.Translation(p + V((0, 0, lift)) + rq @ V((0, -fwd, 0))) @ rq.to_matrix().to_4x4()
    bpy.context.view_layer.update(); keep_parent(root, J["elbow" + side])


def vanish(J, f, seed=1, dur=4):
    """Photographed: a flash, the body shrinks to nothing in a burst of paper squares."""
    sc.frame_set(f); bpy.context.view_layer.update(); p = J["root"].matrix_world.translation.copy()
    S8.paper_burst(p + V((0, 0, 3.0)), f, seed=seed)
    r = J["root"]; s0 = r.scale.x; A.scale(r, f - 1, s0, "CONSTANT"); A.scale(r, f, s0); A.scale(r, f + dur, 0.0001)


def appear(J, f, seed=1, dur=5):
    sc.frame_set(f); bpy.context.view_layer.update(); p = J["root"].matrix_world.translation.copy()
    S8.paper_burst(p + V((0, 0, 3.0)), f, seed=seed)
    r = J["root"]; s0 = J["B"]["s"]
    A.scale(r, 0, s0, "CONSTANT")       # full size before: without this key the whole earlier video had him at scale 0 (invisible)
    A.scale(r, f - 1, 0.0001, "CONSTANT"); A.scale(r, f, 0.0001); A.scale(r, f + dur, s0)


def away(Js, f, k=0):
    for i, J in enumerate(Js): tp(J, f, FAR + V((k * 40 + i * 9, 0, 0)), 0)


def deep_push(p0, t0, lens, d=1.0, fstop=6.0):
    return deep(mk_push(p0, t0, lens, d), fstop)



# ------------------------------------------------------------------ V009 helpers
def mouth_pt(J, f):
    """The mouth in world space at frame f (in front of the face, a bit below its middle)."""
    sc.frame_set(f); bpy.context.view_layer.update(); M_ = J["head"].matrix_world; s = J["root"].scale.x
    return M_.translation + (M_.to_3x3().normalized() @ V((0, -0.75, -0.25))) * s


def whistle_notes(J, f0, f1, n=None, seed=1, big=1.0):
    """Notes float out of J's mouth while he whistles [f0, f1]."""
    p = mouth_pt(J, f0); s = J["root"].scale.x / max(1e-4, J["B"]["s"])
    fw = (J["head"].matrix_world.to_3x3().normalized() @ V((0, -1, 0)))
    return S9.notes(p + fw * 0.4 * s, f0, f1, n=n or max(3, (f1 - f0) // 7), seed=seed, up=(fw * 0.35 + V((0, 0, 1))).normalized(),
                    spread=1.0 * s * big, rise=4.0 * s * big, s=0.6 * s * big)


def shaken(fn, hits, amp=0.45, dur=12):
    """Camera shake after each impact frame in hits (keeps fn.fstop)."""
    def g(i, u):
        p, q, l = fn(i, u); f = sc.frame_current
        for h in hits:
            if 0 <= f - h < dur:
                k = amp * (1 - (f - h) / dur)
                p = p + V((math.sin(f * 7.3) * k, math.cos(f * 5.1) * k * 0.6, math.sin(f * 9.7 + 1) * k))
        return p, q, l
    g.fstop = getattr(fn, "fstop", 6.0)
    return g


def track(J, off, lens, tz=-1.0, fstop=5.6, lead=(0, 0, 0)):
    """A camera riding with a moving character: at his head + off, looking at the head + (0,0,tz) + lead."""
    def fn(i, u):
        h = hp(J); return look(h + V(off), h + V((0, 0, tz)) + V(lead), lens)
    fn.fstop = fstop; fn.smooth = True
    return fn


def still(p, t, lens, fstop=6.0):
    fn = lambda i, u: look(V(p), V(t), lens)
    fn.fstop = fstop; fn.smooth = True              # V212: LINEAR camera inside the shot (a tracked runner stays sharp under motion blur)
    return fn


def pan(p0, p1, t0, t1, lens, fstop=6.0):
    """The camera glides p0 -> p1 while its target goes t0 -> t1 (eased)."""
    p0, p1, t0, t1 = V(p0), V(p1), V(t0), V(t1)
    fn = lambda i, u: look(p0.lerp(p1, ease(u)), t0.lerp(t1, ease(u)), lens)
    fn.fstop = fstop; fn.smooth = True              # V212: LINEAR camera inside the shot (a tracked runner stays sharp under motion blur)
    return fn


def giant_at(J, f, head, yaw=0.0, tilt=0.0, **joints):
    """Put a giant so that his head is at `head` at frame f, body pitched forward by tilt (degrees; 110 = hanging down over the edge)."""
    extra = A.q(tilt, 0, 0) if tilt else None
    tp(J, f, J["root"].location.copy() if f > 1 else FAR, yaw, extra=extra); hold_pose(J, f - 1)
    if joints: A.pose(J, f, **joints)
    sc.frame_set(f); bpy.context.view_layer.update()
    d = V(head) - hp(J); tp(J, f, J["root"].matrix_world.translation + d, yaw, extra=extra)


def giant_move(J, f0, f1, head1, yaw=0.0, tilt=0.0, steps=6):
    """Glide the giant's head from where it is at f0 to head1 at f1 (root location keys, same tilt)."""
    sc.frame_set(f0); bpy.context.view_layer.update(); r = J["root"]; p0 = r.matrix_world.translation.copy(); h0 = hp(J)
    p1 = p0 + (V(head1) - h0)
    for i in range(steps + 1):
        u = i / steps; A.loc(r, round(f0 + (f1 - f0) * u), p0.lerp(p1, ease(u)), "LINEAR")


def body_show(J, f, show):
    """Giants: hide / show everything below the neck (head, hair and face stay), and the cloud collar the other way round."""
    nk = J["neck"]
    for o in J["objs"]:
        if o.type != "MESH": continue
        p = o; under = False
        while p is not None:
            if p == nk: under = True; break
            p = p.parent
        if under and not o.name.startswith("Collar"): continue
        if o.name.startswith("Collar"): o.hide_render = True            # no collars: the rim clouds of the gap hide the neck
        else: o.hide_render = not show
        o.keyframe_insert("hide_render", frame=f)


def collar(J, name):
    """A cloud collar behind and beside the giant's head (it hides the cut neck); parented to the neck joint."""
    sc.frame_set(0); bpy.context.view_layer.update()
    h = hp(J); n = J["neck"].matrix_world.translation.copy(); d = max(0.5, (h - n).length)
    rq = J["root"].matrix_world.to_quaternion(); cm = cast.matte("cloud_white", (250, 250, 252), 0.9)
    for k, a in enumerate((10, 50, 90, 130, 170, 90)):
        r_ = 2.0 * d if k < 5 else 1.0 * d
        p = n + rq @ V((math.cos(math.radians(a)) * r_, math.sin(math.radians(a)) * r_, -0.9 * d if k < 5 else -2.2 * d))
        o = S9.cloud_blob(f"Collar{name}{k}", p, 1.7 * d, cm, sq=0.6); keep_parent(o, J["neck"]); J["objs"].append(o)
        o.hide_render = True; o.keyframe_insert("hide_render", frame=0)


def peer(J, f, head, yaw=0.0):
    """Giant looks down through the cloud gap: upright, head at `head`, nodding down; body hidden, collar on."""
    set_scale(J, f, GS)
    giant_at(J, f, head, yaw=yaw, tilt=88, neck=(-15, 0, 0), shoulderR=(-25, 0, 0), shoulderL=(-25, 0, 0), elbowR=(0, 0, 0), elbowL=(0, 0, 0), torso=(0, 0, 0))
    body_show(J, f, True)        # lying on the cloud deck, head over the rim of the gap: the whole giant is there, the clouds hide the rest


def clear_area(before, x0, x1, y0, y1):
    """Hide set dressing created by a place builder (objects in `before` excluded) whose origin is inside the box."""
    for o in bpy.data.objects:
        if o in before or o.type not in ("MESH", "EMPTY"): continue
        p = o.matrix_world.translation
        if x0 <= p.x <= x1 and y0 <= p.y <= y1: o.hide_render = True; o.hide_viewport = True
        for c in o.children_recursive:
            if x0 <= p.x <= x1 and y0 <= p.y <= y1: c.hide_render = True; c.hide_viewport = True


def flat_ground(name, rgb, z=-0.5):
    return rbox(name, (2600, 2600, 1), V((0, 0, z)), cast.matte(name, rgb, 0.9), r=0)


def dog_run(D, f0, f1, p0, p1, hop=0.35):
    """The dog trots from p0 to p1: root slides, body bobs, faces the way it goes; tail wags."""
    r = D["root"]; p0, p1 = V(p0), V(p1); yaw = math.degrees(math.atan2((p1 - p0).x, -(p1 - p0).y))
    r.rotation_mode = "XYZ"; r.rotation_euler = (0, 0, math.radians(yaw)); r.keyframe_insert("rotation_euler", frame=f0)
    A.loc(r, f0 - 1, p0, "CONSTANT")
    n = max(2, (f1 - f0) // 3)
    for i in range(n + 1):
        u = i / n; A.loc(r, f0 + round((f1 - f0) * u), p0.lerp(p1, u) + V((0, 0, hop if i % 2 else 0)), "LINEAR")
    wag(D, f0, f1)


def dog_at(D, f, p, yaw):
    r = D["root"]; r.rotation_mode = "XYZ"; A.loc(r, f, V(p), "CONSTANT"); r.rotation_euler = (0, 0, math.radians(yaw)); r.keyframe_insert("rotation_euler", frame=f)
    A._interp(r, "rotation_euler", f, "CONSTANT")


def wag(D, f0, f1, step=3):
    t = D["tail"]; k = 0
    for f in range(f0, f1 + 1, step):
        t.rotation_euler = (0, math.radians(35 if k % 2 else -35), 0); t.keyframe_insert("rotation_euler", frame=f); k += 1


def eat(D, f0, f1, step=5):
    """Head bobs down into the food and up."""
    h = D["head"]; h.rotation_mode = "XYZ"; k = 0
    for f in range(f0, f1 + 1, step):
        h.rotation_euler = (math.radians(-35 if k % 2 == 0 else -10), 0, 0); h.keyframe_insert("rotation_euler", frame=f); k += 1


def hammering(J, f0, f1, step=6):
    for k, f in enumerate(range(f0, f1, step)):
        A.pose(J, f, shoulderR=(-120, 0, 10) if k % 2 == 0 else (-60, 0, 10), elbowR=(-40, 0, 0) if k % 2 == 0 else (-10, 0, 0))


def drumming(J, f0, f1, step=4):
    for k, f in enumerate(range(f0, f1, step)):
        a, b = (-55, -30) if k % 2 == 0 else (-30, -55)
        A.pose(J, f, shoulderR=(a, 0, 20), elbowR=(-70, 0, 0), shoulderL=(b, 0, -20), elbowL=(-70, 0, 0))


def gone(objs, f):
    """Objects vanish from frame f on."""
    for o in objs:
        o = R_(o) if isinstance(o, dict) else o
        if "base_scale" not in o: o["base_scale"] = list(o.scale)
        A.scale(o, f - 1, tuple(o["base_scale"]), "CONSTANT"); A.scale(o, f, (0, 0, 0), "CONSTANT")


def spawn(objs, f):
    """Objects appear from frame f on."""
    for o in objs:
        o = R_(o) if isinstance(o, dict) else o
        if "base_scale" not in o: o["base_scale"] = list(o.scale)
        A.scale(o, 0, (0, 0, 0), "CONSTANT"); A.scale(o, f - 1, (0, 0, 0), "CONSTANT"); A.scale(o, f, tuple(o["base_scale"]), "CONSTANT")




# ------------------------------------------------------------------ designed camera moves (CAMERA_PRO.md / camkit easing)
def ez(name, u):
    u = min(max(u, 0.0), 1.0)
    if name == "linear": return u
    if name == "in": return u * u * u
    if name == "out": return 1 - (1 - u) ** 3
    if name == "inout": return 3 * u * u - 2 * u ** 3
    if name == "expo_out": return 1 - 2 ** (-9 * u) if u < 1 else 1.0
    if name == "expo_in": return 2 ** (9 * (u - 1)) if u > 0 else 0.0
    if name == "back_out": c = 1.4; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2
    return u


def fly(p0, p1, t0, t1, lens=(24, 24), roll=(0, 0), e="expo_out", el=None, fstop=6.0, pivot=None, shake=0.0, hits=(), hit_amp=0.0):
    """One deliberate move: position p0->p1 (straight, or on an arc around pivot), look t0->t1, lens and roll eased.
    t0/t1 may be callables (frame -> point) to follow a moving thing. shake = handheld amplitude; hits = frames of a jolt."""
    el = el or e
    def pt_(t, f): return V(t(f)) if callable(t) else V(t)
    def fn(i, u):
        f = sc.frame_current; a = ez(e, u); b = ez(el, u)
        P0, P1 = pt_(p0, f), pt_(p1, f); sc.frame_set(f)
        if pivot is not None:
            p0_, p1_ = P0, P1
            pv = V(pivot); ra, rb = p0_ - pv, p1_ - pv
            angA, angB = math.atan2(ra.y, ra.x), math.atan2(rb.y, rb.x)
            if angB - angA > math.pi: angB -= 2 * math.pi
            if angA - angB > math.pi: angB += 2 * math.pi
            r = ra.xy.length + (rb.xy.length - ra.xy.length) * a; ang = angA + (angB - angA) * a
            p = pv + V((r * math.cos(ang), r * math.sin(ang), ra.z + (rb.z - ra.z) * a))
        else:
            p = P0.lerp(P1, a)
        t = pt_(t0, f).lerp(pt_(t1, f), b); sc.frame_set(f)
        if shake:
            p = p + V((math.sin(f * 1.7) * 0.6 + math.sin(f * 3.1), math.cos(f * 2.3), math.sin(f * 2.9 + 1) * 0.8)) * shake
        for h in hits:
            if 0 <= f - h < 8:
                k = hit_amp * (1 - (f - h) / 8); p = p + V((math.sin(f * 7.3) * k, math.cos(f * 5.1) * k * 0.6, math.sin(f * 9.7 + 1) * k))
        return look(p, t, lens[0] + (lens[1] - lens[0]) * a, roll[0] + (roll[1] - roll[0]) * a)
    fn.fstop = fstop; fn.smooth = True              # V212: LINEAR camera inside the shot (a tracked runner stays sharp under motion blur)
    return fn


def path(keys, fstop=6.0, shake=0.0):
    """A camera flight through waypoints: keys = [(u, pos, look, lens, roll, ease_into_this_key), ...], u from 0 to 1."""
    def fn(i, u):
        f = sc.frame_current
        for (ua, pa, ta, la, ra, _), (ub, pb, tb, lb, rb, e) in zip(keys, keys[1:]):
            if u <= ub or (ub == keys[-1][0]):
                w = ez(e, (u - ua) / max(1e-6, ub - ua)); break
        P = lambda x: V(x(f)) if callable(x) else V(x)
        p = P(pa).lerp(P(pb), w); t = P(ta).lerp(P(tb), w)
        if shake: p = p + V((math.sin(f * 1.7) * 0.6 + math.sin(f * 3.1), math.cos(f * 2.3), math.sin(f * 2.9 + 1) * 0.8)) * shake
        return look(p, t, la + (lb - la) * w, ra + (rb - ra) * w)
    fn.fstop = fstop; fn.smooth = True              # V212: LINEAR camera inside the shot (a tracked runner stays sharp under motion blur)
    return fn


def capz(g, zmax):
    """A moving look target that stops rising at zmax (the camera does not end on empty sky)."""
    def h(f):
        p = V(g(f)); p.z = min(p.z, zmax); return p
    return h


def head_at(J, f, dz=0.0):
    sc.frame_set(f); bpy.context.view_layer.update(); return hp(J) + V((0, 0, dz * J["root"].scale.x))


def fwd_of(J, f):
    sc.frame_set(f); bpy.context.view_layer.update()
    fw = J["root"].matrix_world.to_3x3() @ V((0, -1, 0)); fw.z = 0; return fw.normalized()


def rot_z(v, deg):
    a = math.radians(deg); return V((v.x * math.cos(a) - v.y * math.sin(a), v.x * math.sin(a) + v.y * math.cos(a), v.z))


def acam(J, f, az=25, dist=6.0, h=0.3, tz=-0.8, lens=28, push=0.8, orbit=0.0, roll=(0, 0), e="inout", fstop=5.6, lift=0.0, look2=None):
    """Acting camera around J (pose at frame f): az = degrees from his facing, dist/h in his own scale, pushes in by `push`,
    orbits by `orbit` degrees around his head, rises by `lift`. look2 = an end look point (else the same)."""
    s = J["root"].scale.x; hd = head_at(J, f); fw = fwd_of(J, f); t = hd + V((0, 0, tz * s))
    p0 = t + rot_z(fw, az) * dist * s + V((0, 0, (h - tz) * s)); p1 = t + rot_z(fw, az + orbit) * (dist - push) * s + V((0, 0, (h - tz + lift) * s))
    return fly(p0, p1, t, look2 if look2 is not None else t, lens=(lens, lens), roll=roll, e=e, fstop=fstop, pivot=(t if orbit else None))


def two_cam(J1, J2, f, side=1, dist=9.0, h=0.4, tz=-1.0, lens=26, push=1.0, orbit=0.0, roll=(0, 0), e="inout", fstop=5.6, bias=0.5, front=0.0):
    """Two-shot: camera off the line between the two heads (side = +1/-1), `front` slides it toward the faces' common front."""
    a, b = head_at(J1, f), head_at(J2, f); m = a.lerp(b, bias) + V((0, 0, tz)); ax = (b - a); ax.z = 0; ax.normalize()
    n = V((-ax.y, ax.x, 0)) * side
    fw = (fwd_of(J1, f) + fwd_of(J2, f)); fw = fw.normalized() if fw.length > 1e-3 else n
    n = (n + fw * front).normalized()
    p0 = m + n * dist + V((0, 0, h - tz)); p1 = m + rot_z(n, orbit) * (dist - push) + V((0, 0, h - tz))
    return fly(p0, p1, m, m, lens=(lens, lens), roll=roll, e=e, fstop=fstop, pivot=(m if orbit else None))


def follow(o, off=(0, 0, 0)):
    """A moving look target: the object's world position each frame."""
    def g(f):
        sc.frame_set(f); bpy.context.view_layer.update(); return R_(o).matrix_world.translation + V(off)
    return g


def hat(J, name, col=(250, 200, 40)):
    """A builder's hard hat on the head (parented to the neck)."""
    sc.frame_set(0); bpy.context.view_layer.update(); s = J["root"].scale.x; h = hp(J)
    m = cast.matte(f"hardhat{col}", col, 0.3)
    o = SL._sphere(name, h + V((0, 0, 0.55 * s)), 0.82 * s, m, sc=(1.0, 1.05, 0.62), seg=20)
    b = rbox(name + "_Brim", (1.9 * s, 2.0 * s, 0.1 * s), h + V((0, -0.1 * s, 0.5 * s)), m, r=0.04 * s)
    keep_parent(o, J["neck"]); keep_parent(b, J["neck"]); J["objs"] += [o, b]
    return o




# ---------------------------------------------------------------- pose library (my/poses, 2026-12-04)
PZ.bind(A, bpy.context.scene)
def react(J, f, name, **kw):
    """Named reaction with wind-up -> overshoot -> settle (PZ.POSES). Sitting / lying / carried: feet=False.
    V217: the wind-up never reaches back into the previous shot (it keyed his pose / z there)."""
    s0 = max([SF(k) for k in range(len(SW)) if SF(k) <= f] or [0])
    ant = kw.pop("ant", 7); ant = max(1, min(ant, f - s0 - 2))
    kw.setdefault("settle", 11); kw.setdefault("over", 1.12)          # MOTION FIX 12-07: big arm moves over >= 7 frames, softer overshoot
    return PZ.react(J, f, name, ant=ant, **kw)


def alive(J, f0, f1, name=None, amp=14, period=12):
    """MOTION FIX 12-07: no dead holds after a reaction — breathing + a small loop on the pose (cheer: arms pump; others: sway)."""
    breathe(J, f0, f1)
    if name not in ("cheer", "fist_pump"): return
    sc.frame_set(f0); bpy.context.view_layer.update()
    base = {k: tuple(math.degrees(x) for x in J[k].rotation_quaternion.to_euler("XYZ")) for k in ("shoulderR", "shoulderL")}
    for i, ff in enumerate(range(f0, f1, period // 2)):
        d = amp if i % 2 else -amp
        A.pose(J, ff, shoulderR=(base["shoulderR"][0], base["shoulderR"][1] + d, base["shoulderR"][2]),
               shoulderL=(base["shoulderL"][0], base["shoulderL"][1] - d, base["shoulderL"][2]))
def pose_hold(J, f0, f1, name, **kw):
    """Hold a named pose with breathing on top."""
    return PZ.hold(J, f0, f1, name, **kw)
def breathe(J, f0, f1, **kw):
    return PZ.breathe(J, f0, f1, **kw)
