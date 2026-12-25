# ================================================================== V218 Wind-Up Key: the world's mechanics + shared props
# Keyhole = a brass plate between the shoulder blades of everybody but the hero. Key = a brass butterfly key (cartoon size);
# wind = half a turn per crank, the wound one jolts and "switches on"; running down = freeze in the pose, head droops, eyes shut.
# Golden keys turn BACKWARDS: sparks leak out of the keyhole.
BRASS = (222, 170, 72); GOLDK = (255, 204, 52)
TOD = {p["k"]: p.get("tod", 0) for p in PLAN}


def brass_m(name="brass", rgb=BRASS, rough=0.24, metal=0.55):
    m = S12.gloss(name, rgb, rough, 0.6)
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    try: b.inputs["Metallic"].default_value = metal
    except KeyError: pass
    return S12.done(m)


def torso_bb(J):
    """World bbox of the torso mesh at the rest pose (frame 0)."""
    sc.frame_set(0); bpy.context.view_layer.update()
    o = J["torso_obj"]; cs = [o.matrix_world @ V(c) for c in o.bound_box]
    return V([min(c[i] for c in cs) for i in range(3)]), V([max(c[i] for c in cs) for i in range(3)])


def flat_shape(name, pts, thick, mat, y0=0.0):
    """A flat plate in the XZ plane from a 2D outline [(x, z)...], extruded along Y from y0 to y0+thick (both faces + sides)."""
    import bmesh
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    f_ = [bm.verts.new((x, y0, z)) for x, z in pts]; b_ = [bm.verts.new((x, y0 + thick, z)) for x, z in pts]
    bm.faces.new(f_[::-1]); bm.faces.new(b_)
    n = len(pts)
    for i in range(n): bm.faces.new((f_[i], f_[(i + 1) % n], b_[(i + 1) % n], b_[i]))
    bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for pl in me.polygons: pl.use_smooth = False
    return o


def ellipse_pts(cx, cz, rx, rz, n=28): return [(cx + rx * math.cos(2 * math.pi * i / n), cz + rz * math.sin(2 * math.pi * i / n)) for i in range(n)]


def keyhole(J, name):
    """The brass keyhole plate on J's back (+Y side of the torso at rest): a bevelled disc, a dark rim, four screws and a real
    keyhole cut-out; a socket empty for keys (local +Y = out of the back)."""
    t0, t1 = torso_bb(J); w = t1.x - t0.x; h = t1.z - t0.z
    c = V(((t0.x + t1.x) / 2, t1.y, t0.z + h * 0.64))
    r = 0.23 * w; m = brass_m(); rim = brass_m("brass_rim", (150, 100, 36), 0.35, 0.5); dk = M("keyhole_dark", (20, 16, 14), 0.6)
    plate = K.lathe(name + "_Plate", [(0.0, 0.0), (r, 0.0), (r, 0.05), (r * 0.9, 0.11), (0.0, 0.11)], m, segs=36)
    plate.rotation_euler = (math.radians(-90), 0, 0); plate.location = c + V((0, 0.005, 0))
    ring = K.lathe(name + "_Ring", [(r * 0.74, 0.11), (r * 0.8, 0.11), (r * 0.8, 0.14), (r * 0.74, 0.14)], rim, segs=36, close_top=False, close_bot=False)
    ring.rotation_euler = (math.radians(-90), 0, 0); ring.location = c + V((0, 0.005, 0))
    hole = flat_shape(name + "_Hole", ellipse_pts(0, r * 0.2, r * 0.17, r * 0.17, 18), 0.02, dk, y0=0.0)
    slot = flat_shape(name + "_Slot", [(-r * 0.07, r * 0.12), (r * 0.07, r * 0.12), (r * 0.13, -r * 0.36), (-r * 0.13, -r * 0.36)], 0.02, dk, y0=0.0)
    for o in (hole, slot): o.location = c + V((0, 0.115, 0))
    screws = []
    for a in (45, 135, 225, 315):
        sp = c + V((math.cos(math.radians(a)) * r * 0.62, 0.12, math.sin(math.radians(a)) * r * 0.62))
        screws.append(SL._sphere(name + "_Screw", sp, r * 0.08, rim, sc=(1, 0.5, 1), seg=8))
    sock = empty(name + "_Sock", c + V((0, 0.12, 0)))
    # REF1 state language: a neon ring around the plate, GREEN = wound, RED = ran down, a white flash on the change
    nm = K.glow(name + "_neon", NEON["on"], 2.4); nm["look_done"] = True
    neon = K.lathe(name + "_Neon", [(r * 1.0, 0.0), (r * 1.3, 0.0), (r * 1.3, 0.08), (r * 1.0, 0.08)], nm, segs=40, close_top=False, close_bot=False)
    neon.rotation_euler = (math.radians(-90), 0, 0); neon.location = c + V((0, 0.0, 0)); neon.visible_shadow = False
    J["neon_m"] = nm
    parts = [plate, ring, hole, slot, neon] + screws
    for o in parts + [sock]: keep_parent(o, J["torso"])
    for o in parts: o.visible_shadow = False
    J["sock"] = sock; J["objs"] += parts
    return sock


NEON = dict(on=(60, 255, 70), off=(255, 28, 28), flash=(255, 255, 255))


def ring_state(J, f, state, flash=True):
    """The keyhole neon at frame f: "on" (green) / "off" (red); a 2-frame white flash before the new colour."""
    m = J.get("neon_m")
    if m is None: return
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    def key(ff, rgb, st):
        c = cast.srgb(*rgb); b.inputs["Emission Color"].default_value = c; b.inputs["Base Color"].default_value = c
        b.inputs["Emission Strength"].default_value = st
        for s_ in ("Emission Color", "Base Color", "Emission Strength"): b.inputs[s_].keyframe_insert("default_value", frame=ff)
    if flash: key(max(0, f - 2), NEON["flash"], 5.0)
    key(f, NEON[state], 3.4 if state == "on" else 4.2)
    if m.node_tree.animation_data and m.node_tree.animation_data.action:
        for fc in A._fcurves(m.node_tree.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"


def wkey(name, gold=False, s=1.0):
    """A wind-up key: tip at the root, a square shaft along +Y, a collar, then the flat butterfly bow (figure-8 plate) in the XZ plane
    with dark inset windows and a rim. Turning = rotation about Y. Cartoon size: the bow is ~1.9 wide at s=1."""
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    if gold: m = brass_m("gold_key", GOLDK, 0.14, 0.75); m2 = brass_m("gold_key_dk", (200, 140, 20), 0.2, 0.7); win = brass_m("gold_key_win", (150, 90, 10), 0.3, 0.6)
    else: m = brass_m(); m2 = brass_m("brass_rim", (150, 100, 36), 0.35, 0.5); win = M("key_window", (60, 40, 20), 0.5)
    L = 0.7 * s; objs = []
    objs.append(rbox(name + "_Shaft", (0.16 * s, L, 0.16 * s), V((0, L / 2, 0)), m, r=0.03 * s))
    objs.append(K.lathe(name + "_Collar", [(0.0, 0.0), (0.2 * s, 0.0), (0.24 * s, 0.06 * s), (0.24 * s, 0.14 * s), (0.18 * s, 0.2 * s), (0.0, 0.2 * s)], m2, segs=20))
    objs[-1].rotation_euler = (math.radians(-90), 0, 0); objs[-1].location = V((0, L - 0.08 * s, 0))
    bow_y = L + 0.1 * s
    for sx in (-1, 1):                                       # two round wings (cartoon butterfly bow), a darker rim, an inset window
        objs.append(flat_shape(f"{name}_Wing", ellipse_pts(sx * 0.55 * s, 0.0, 0.46 * s, 0.42 * s, 32), 0.12 * s, m, y0=bow_y))
        objs.append(flat_shape(f"{name}_WRim", ellipse_pts(sx * 0.55 * s, 0.0, 0.52 * s, 0.48 * s, 32), 0.06 * s, m2, y0=bow_y + 0.03 * s))
        objs.append(flat_shape(f"{name}_Win", [(sx * 0.18 * s, -0.08 * s), (sx * 0.86 * s, -0.22 * s), (sx * 0.86 * s, 0.22 * s), (sx * 0.18 * s, 0.08 * s)], 0.14 * s, m2, y0=bow_y - 0.01 * s))
    objs.append(SL._cyl(name + "_Waist", V((0, bow_y + 0.065 * s, 0)), 0.2 * s, 0.17 * s, m2, rot=(math.radians(90), 0, 0), v=16))
    if gold: objs.append(SL._sphere(name + "_Gem", V((0, bow_y + 0.16 * s, 0)), 0.1 * s, S12.done(K.glow("key_gem", (255, 60, 70), 2.5)), seg=10))
    for o in objs: keep_parent(o, root)
    return root


def key_in(KY, J, f0, f1=None, spin0=0.0):
    """Key KY sits in J's keyhole from f0 (to f1): parented to the socket, visible only then."""
    sk = J["sock"]; KY.parent = None
    sc.frame_set(f0); bpy.context.view_layer.update()
    KY.matrix_world = sk.matrix_world.copy(); bpy.context.view_layer.update(); keep_parent(KY, sk)
    KY.rotation_mode = "XYZ"; r = KY.rotation_euler.copy(); KY.rotation_euler = (r.x, math.radians(spin0), r.z)
    KY.keyframe_insert("rotation_euler", frame=f0); key_interp(KY, f0, "CONSTANT")
    show_only([KY], [(f0, f1 if f1 is not None else E.NF)])
    return KY


def key_spin(KY, f, ang, dur=5, interp="BEZIER"):
    """Turn the key by ang degrees about its shaft (positive = winding, negative = backwards) from f to f+dur."""
    sc.frame_set(f); a0 = KY.rotation_euler.y
    KY.keyframe_insert("rotation_euler", frame=f)
    KY.rotation_euler.y = a0 + math.radians(ang); KY.keyframe_insert("rotation_euler", frame=f + dur)
    key_interp(KY, f + dur, interp)


def crank(KY, J, f, n=1, gap=6, half=True, jolt=0.10, Wd=None, side=None):
    """n cranks from f (every `gap` frames): the key snaps half a turn (fast in, soft out), the wound body gets a little squash-and-
    shudder (knees dip, torso rocks, arms twitch), the winder's winding arm draws a circle (shoulder x/z) with the turn."""
    for i in range(n):
        ff = f + i * gap
        key_spin(KY, ff, 180 if half else 360, dur=max(3, gap - 2))
        if J is not None and jolt:
            sc.frame_set(ff); bpy.context.view_layer.update()
            cur = {k_: tuple(math.degrees(x) for x in J[k_].rotation_quaternion.to_euler("XYZ")) for k_ in ("torso", "kneeR", "kneeL", "neck", "shoulderR", "shoulderL")}
            k_ = jolt * 100
            A.pose(J, ff, **cur)
            A.pose(J, ff + 3, torso=(cur["torso"][0] + k_ * 0.6, cur["torso"][1], cur["torso"][2] + (k_ * 0.4 if i % 2 else -k_ * 0.4)),
                   kneeR=(cur["kneeR"][0] + k_, 0, 0), kneeL=(cur["kneeL"][0] + k_, 0, 0), neck=(cur["neck"][0] - k_ * 0.5, cur["neck"][1], cur["neck"][2]),
                   shoulderR=(cur["shoulderR"][0] - k_ * 0.6, cur["shoulderR"][1], cur["shoulderR"][2]), shoulderL=(cur["shoulderL"][0] - k_ * 0.6, cur["shoulderL"][1], cur["shoulderL"][2]))
            A.pose(J, ff + gap - 1, **cur)
            r = J["root"]; p = r.location.copy(); hl = J["B"]["leg"][1] * r.scale.z
            A.loc(r, ff, p); A.loc(r, ff + 3, p - V((0, 0, hl * (1 - math.cos(math.radians(k_))) * 0.5))); A.loc(r, ff + gap - 1, p)
        if Wd is not None:
            sc.frame_set(ff); bpy.context.view_layer.update()
            for sd in ((side,) if side else ("R", "L")):
                e = Wd["shoulder" + sd].rotation_quaternion.to_euler("XYZ"); bx, by, bz = (math.degrees(x) for x in (e.x, e.y, e.z))
                ee = Wd["elbow" + sd].rotation_quaternion.to_euler("XYZ"); ex = math.degrees(ee.x)
                sg = 1 if sd == "R" else -1; q = max(2, gap // 3)
                A.pose(Wd, ff, **{"shoulder" + sd: (bx, by, bz), "elbow" + sd: (ex, 0, 0)})
                A.pose(Wd, ff + q, **{"shoulder" + sd: (bx - 10, by, bz + 14 * sg), "elbow" + sd: (ex - 12, 0, 0)})
                A.pose(Wd, ff + 2 * q, **{"shoulder" + sd: (bx + 6, by, bz + 6 * sg), "elbow" + sd: (ex + 6, 0, 0)})
                A.pose(Wd, ff + gap - 1, **{"shoulder" + sd: (bx, by, bz), "elbow" + sd: (ex, 0, 0)})
            sc.frame_set(ff); t = Wd["torso"].rotation_quaternion.to_euler("XYZ")
            A.rot(Wd["torso"], ff + gap // 2, math.degrees(t.x) + 1.5, 0, math.degrees(t.z) + 2); A.rot(Wd["torso"], ff + gap - 1, math.degrees(t.x), 0, math.degrees(t.z))


def spin_back(KY, f0, f1, rate=-34.0, sparks_at=None, seed=1):
    """A golden key turning backwards by itself (degrees per frame); sparks puff out of the keyhole."""
    sc.frame_set(f0); a0 = KY.rotation_euler.y; KY.keyframe_insert("rotation_euler", frame=f0); key_interp(KY, f0, "LINEAR")
    KY.rotation_euler.y = a0 + math.radians(rate * (f1 - f0)); KY.keyframe_insert("rotation_euler", frame=f1)
    if sparks_at is not None:
        for i, ff in enumerate(range(f0, f1, 5)):
            sc.frame_set(ff); bpy.context.view_layer.update()
            p = sparks_at() if callable(sparks_at) else V(sparks_at)
            vfx.debris(p, ff, n=6, color=(255, 214, 90), size=0.09, speed=4.0, up=3.5, ground=p.z - 6, life=14, seed=seed + i)


def wind_stance(Wd, J, f, dist=None, side=0.0, spread=12, one=None, kneel=False, base_z=None):
    """Put the winder Wd behind J, facing J's back, both hands on the key wings: the shoulder angle is searched so the palms
    are at the key's height, then the body slides so the palms meet the wings. Returns the arm pose."""
    sk = J["sock"]; sc.frame_set(f); bpy.context.view_layer.update()
    P = sk.matrix_world.translation.copy(); n = (sk.matrix_world.to_3x3() @ V((0, 1, 0))); n.z = 0; n.normalize()
    Q = P + n * 0.66 * J["root"].scale.z                                 # the wings, ~0.66 out of the back
    s = Wd["root"].scale.z; d0 = dist or 2.2 * s
    root = Q + n * d0 + rot_z(n, 90) * side; root.z = 0 if f > 0 else 0
    root.z = J["root"].matrix_world.translation.z if J["root"].matrix_world.translation.z > 0.05 else 0.0
    if base_z is not None: root.z = base_z                               # the winder stands/kneels on something (a bed)
    yaw = A.yaw_to((-n.x, -n.y)); best = None
    if kneel: root = root - V((0, 0, Wd["B"]["leg"][1] * s * 0.5)); d0 = d0 * 1.1
    LEGS = dict(hipR=(-90, 0, 4), kneeR=(90, 0, 0), hipL=(0, 0, -4), kneeL=(90, 0, 0)) if kneel else {}
    def P_(a):
        if one == "L": d_ = dict(shoulderR=(0, 34, -12), elbowR=(0, 0, -95), shoulderL=(a, 0, -spread), elbowL=(-40, 0, 0), torso=(0, 0, 0), neck=(6, 0, 0))
        elif one == "R": d_ = dict(shoulderR=(a, 0, spread), elbowR=(-40, 0, 0), shoulderL=(0, -34, 12), elbowL=(0, 0, 95), torso=(0, 0, 0), neck=(6, 0, 0))
        else: d_ = dict(shoulderR=(a, 0, spread), elbowR=(-40, 0, 0), shoulderL=(a, 0, -spread), elbowL=(-40, 0, 0), torso=(0, 0, 0), neck=(6, 0, 0))
        d_.update(LEGS); return d_
    def M_():
        if one: return hand_pt(Wd, one, f)
        return (hand_pt(Wd, "R", f) + hand_pt(Wd, "L", f)) / 2
    for a in range(-10, -125, -5):
        stand(Wd, f, root, yaw, **P_(a))
        m = M_()
        if best is None or abs(m.z - Q.z) < best[0]: best = (abs(m.z - Q.z), a)
    a = best[1]; pose = P_(a)
    stand(Wd, f, root, yaw, **pose)
    m = M_(); dv = Q - m; dv.z = 0
    stand(Wd, f, root + dv + n * 0.12, yaw, **pose)
    return pose


def run_down(J, f, droop=10, face_f=None):
    """J runs down at f: a short sag (head droops, arms sink a little), then everything holds still."""
    sc.frame_set(f); bpy.context.view_layer.update()
    hold_pose(J, f); hold_root(J, f)
    e = J["neck"].rotation_quaternion.to_euler("XYZ"); t = J["torso"].rotation_quaternion.to_euler("XYZ")
    A.rot(J["neck"], f + 8, math.degrees(e.x) + droop, math.degrees(e.y), math.degrees(e.z))
    A.rot(J["torso"], f + 8, math.degrees(t.x) + droop * 0.3, math.degrees(t.y), math.degrees(t.z))
    for k_ in JOINTS:
        if k_ in J: J[k_].keyframe_insert("rotation_quaternion", frame=f + 9)


def switch_on(J, f, name="proud", hop=0.35, sparks=True):
    """J switches on (after a wind): a 3-frame squash (knees + torso dip), a springy hop with the reaction pose (wind-up -> overshoot ->
    settle from the pose library), a soft landing squash; a few warm sparkles pop off the keyhole."""
    r = J["root"]; sc.frame_set(f); bpy.context.view_layer.update(); p = r.location.copy(); s = J["root"].scale.z
    # MOTION FIX 12-07: slower squash (5 f), rise (6 f), soft landing, then the pose keeps living (alive)
    A.pose(J, f, kneeR=(0, 0, 0), kneeL=(0, 0, 0)); A.pose(J, f + 5, kneeR=(34, 0, 0), kneeL=(34, 0, 0), hipR=(-20, 0, 0), hipL=(-20, 0, 0), torso=(8, 0, 0))
    A.loc(r, f, p); A.loc(r, f + 5, p - V((0, 0, 0.16 * s))); A.loc(r, f + 11, p + V((0, 0, hop * s))); A.loc(r, f + 17, p - V((0, 0, 0.06 * s))); A.loc(r, f + 22, p)
    A.pose(J, f + 11, kneeR=(6, 0, 0), kneeL=(6, 0, 0), hipR=(-4, 0, 0), hipL=(-4, 0, 0), torso=(0, 0, 0))
    A.pose(J, f + 17, kneeR=(16, 0, 0), kneeL=(16, 0, 0), hipR=(-10, 0, 0), hipL=(-10, 0, 0)); A.pose(J, f + 22, kneeR=(0, 0, 0), kneeL=(0, 0, 0), hipR=(0, 0, 0), hipL=(0, 0, 0))
    react(J, f + 9, name, feet=False, ant=7, settle=12)
    ke = max(k_ for k_ in range(len(SW)) if SF(k_) <= f)                    # keep the living loop inside this shot
    if f + 24 < SE(ke): alive(J, f + 22, SE(ke), name)
    if sparks and "sock" in J:
        sc.frame_set(f + 4); bpy.context.view_layer.update(); q = J["sock"].matrix_world.translation.copy()
        vfx.debris(q, f + 4, n=9, color=(255, 220, 90), size=0.1, speed=4.5, up=4.0, ground=q.z - 4, life=12, seed=int(f))


# ------------------------------------------------------------------ small props
def grocery_bag(name, s=1.0):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    keep_parent(rbox(name + "_Bag", (1.2 * s, 0.8 * s, 1.4 * s), V((0, 0, 0.7 * s)), M("paper_bag", (200, 160, 110), 0.8), r=0.05 * s), root)
    keep_parent(SL._sphere(name + "_Bread", V((0.25 * s, 0, 1.55 * s)), 0.32 * s, M("bread", (226, 170, 90), 0.6), sc=(0.6, 0.6, 1.4), seg=12), root)
    keep_parent(rbox(name + "_Leaf", (0.5 * s, 0.4 * s, 0.6 * s), V((-0.3 * s, 0.1 * s, 1.55 * s)), M("lettuce", (110, 200, 80), 0.6), r=0.2 * s), root)
    return root


def apple(name, s=1.0):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    keep_parent(SL._sphere(name + "_A", V((0, 0, 0.3 * s)), 0.3 * s, S12.gloss("apple", (220, 40, 40), 0.25, 0.4), seg=14), root)
    keep_parent(SL._cyl(name + "_Stem", V((0, 0, 0.64 * s)), 0.03 * s, 0.14 * s, M("stem", (90, 60, 30), 0.6), v=6), root)
    return root


def toothbrush(name, s=1.0):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    keep_parent(rbox(name + "_H", (0.12 * s, 0.12 * s, 1.0 * s), V((0, 0, 0)), S12.gloss("brush_h", (80, 170, 240), 0.3, 0.3), r=0.04 * s), root)
    keep_parent(rbox(name + "_B", (0.14 * s, 0.2 * s, 0.26 * s), V((0, -0.1 * s, 0.5 * s)), M("bristle", (250, 250, 250), 0.6), r=0.03 * s), root)
    return root


def pillow(name, s=1.0, col=(250, 250, 255)):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    keep_parent(rbox(name + "_P", (1.8 * s, 0.6 * s, 1.2 * s), V((0, 0, 0)), M(f"pillow{col}", col, 0.7), r=0.28 * s), root)
    return root


def mug(name, s=1.0, col=(240, 90, 80)):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    m = S12.gloss(f"mug{col}", col, 0.3, 0.3)
    keep_parent(SL._cyl(name + "_C", V((0, 0, 0.32 * s)), 0.3 * s, 0.64 * s, m, v=16), root)
    keep_parent(SL._cyl(name + "_Coffee", V((0, 0, 0.6 * s)), 0.26 * s, 0.04 * s, M("coffee", (90, 50, 30), 0.3), v=16), root)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.17 * s, minor_radius=0.05 * s, location=(0.32 * s, 0, 0.34 * s), rotation=(math.radians(90), 0, 0))
    t = bpy.context.object; t.name = name + "_Handle"; t.data.materials.append(m); keep_parent(t, root)
    return root


def bird(name, s=1.0, col=(90, 150, 240)):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"; m = S12.gloss(f"bird{col}", col, 0.4, 0.2)
    keep_parent(SL._sphere(name + "_Body", V((0, 0, 0.3 * s)), 0.3 * s, m, sc=(0.8, 1.2, 0.8), seg=12), root)
    keep_parent(SL._sphere(name + "_Head", V((0, -0.32 * s, 0.6 * s)), 0.2 * s, m, seg=12), root)
    keep_parent(SL._sphere(name + "_Beak", V((0, -0.52 * s, 0.6 * s)), 0.07 * s, M("beak", (250, 170, 40), 0.5), sc=(1, 1.6, 0.7), seg=8), root)
    for sx in (-1, 1): keep_parent(SL._sphere(name + "_Eye", V((sx * 0.1 * s, -0.46 * s, 0.68 * s)), 0.04 * s, M("eye_blk", (20, 20, 24), 0.3), seg=6), root)
    keep_parent(SL._sphere(name + "_Tail", V((0, 0.36 * s, 0.4 * s)), 0.14 * s, m, sc=(0.8, 1.4, 0.4), seg=8), root)
    return root


def backpack_on(J, name, col=(60, 110, 200)):
    """A school backpack on J's back (kids being wound at the door wear them low, under the keyhole)."""
    t0, t1 = torso_bb(J); w = t1.x - t0.x; h = t1.z - t0.z
    c = V(((t0.x + t1.x) / 2, t1.y + 0.32 * w * 0.5, t0.z + h * 0.3))
    o = rbox(name, (w * 0.66, 0.5 * w * 0.5, h * 0.42), c, S12.gloss(f"bp{col}", col, 0.5, 0.1), r=0.08)
    keep_parent(o, J["torso"]); J["objs"].append(o)
    return o


def put(root, p, rz=0.0, s=1.0):
    root.location = V(p); root.rotation_mode = "XYZ"; root.rotation_euler = (0, 0, math.radians(rz)); root.scale = (s, s, s)
    return root


def key_interp(o, f, interp):
    for fc in A._fcurves(o.animation_data.action):
        for kp in fc.keyframe_points:
            if round(kp.co.x) == f: kp.interpolation = interp


def wipe_keys(J, fa, fb):
    """Deletes every key of J's rig objects in [fa, fb] (stray keys spilling over from a neighbour shot)."""
    for o in [J["root"]] + list(J["root"].children_recursive):
        ad = o.animation_data
        if not ad or not ad.action: continue
        for fc in A._fcurves(ad.action):
            if fc.data_path in ("scale", "hide_render", "hide_viewport"): continue
            for kp in [kp for kp in fc.keyframe_points if fa <= kp.co.x <= fb][::-1]: fc.keyframe_points.remove(kp)


def hold_root(J, f):
    """Keys the root where it is at frame f (CONSTANT): the next shot's first key can't pull it early."""
    r = J["root"]; sc.frame_set(f); bpy.context.view_layer.update()
    r.keyframe_insert("location", frame=f); r.keyframe_insert("rotation_quaternion", frame=f); key_interp(r, f, "CONSTANT")



def in_hand(R, J, side, f, off=(0, 0, 0), rz=0.0):
    """A small prop in one hand from frame f (palm point, rides on the forearm)."""
    grip1(R, J, side, f, off=off, rz=rz)


# ------------------------------------------------------------------ from V216 a_home
def room_lights(prefix, fac):
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.name.startswith(prefix): ROOM_NIGHT.append((o, fac))


def kid_bed(name, at, rz, col, blanket=True, thrown=False, legs=False):
    """Kid's bed, head end at +Y before rz; a thick blanket hump over the leg half (legs of a sitter stay inside it).
    legs=True: the frame stands on four legs (a box fits under it)."""
    L = V(at); root = empty(name, L); root.rotation_mode = "XYZ"
    wd = S12.gloss("bed_wood", (196, 136, 86), 0.4, 0.2)
    if legs:
        objs = [rbox(name + "_Frame", (4.6, 7.4, 0.55), L + V((0, 0, 1.125)), wd, r=0.12)]
        for sx in (-1.95, 1.95):
            for sy in (-3.3, 3.3): objs.append(rbox(name + "_Leg", (0.5, 0.5, 0.86), L + V((sx, sy, 0.43)), wd, r=0.08))
    else: objs = [rbox(name + "_Frame", (4.6, 7.4, 1.4), L + V((0, 0, 0.7)), wd, r=0.12)]
    objs += [rbox(name + "_Head", (4.6, 0.6, 4.2), L + V((0, 3.7, 2.1)), wd, r=0.2),
            rbox(name + "_Foot", (4.6, 0.5, 2.4), L + V((0, -3.7, 1.2)), wd, r=0.15),
            rbox(name + "_Mat", (4.2, 6.8, 0.9), L + V((0, 0, 1.85)), M("mattress", (250, 250, 250), 0.6), r=0.2),
            rbox(name + "_Pillow", (3.0, 1.3, 0.7), L + V((0, 2.6, 2.65)), S12.gloss("pillow", (252, 252, 255), 0.6, 0.1), r=0.3)]
    if blanket:
        if thrown: objs.append(rbox(name + "_Blanket", (4.6, 2.8, 0.5), L + V((0.5, -2.2, 2.5)), S12.gloss(f"blanket{col}", col, 0.7, 0.0), r=0.2,
                                    rot=(0, 0, math.radians(14))))
        else: objs.append(rbox(name + "_Blanket", (4.7, 4.2, 0.85), L + V((0, -1.4, 2.62)), S12.gloss(f"blanket{col}", col, 0.7, 0.0), r=0.35))
    for o in objs: keep_parent(o, root)
    root.rotation_euler = (0, 0, math.radians(rz))
    return root




# ------------------------------------------------------------------ runners caught mid-stride
RUNP = dict(hipR=(-50, 0, 0), hipL=(45, 0, 0), kneeR=(10, 0, 0), kneeL=(95, 0, 0), shoulderR=(55, 0, 0), shoulderL=(-60, 0, 0), elbowR=(-30, 0, 0),
            elbowL=(-40, 0, 0), torso=(-14, 0, 4))


def run_still(J, f, at, yaw, flip=False, **extra):
    """A runner caught mid-stride (static pose): flip swaps legs/arms."""
    p = dict(RUNP)
    if flip: p.update(hipR=(45, 0, 0), hipL=(-50, 0, 0), kneeR=(95, 0, 0), kneeL=(10, 0, 0), shoulderR=(-60, 0, 0), shoulderL=(55, 0, 0))
    p.update(extra); stand(J, f, V(at) + V((0, 0, 0.35 * J["root"].scale.z)), yaw, **p)


