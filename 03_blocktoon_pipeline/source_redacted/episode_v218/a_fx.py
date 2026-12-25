# ================================================================== V215 shared helpers: HUSS fx, 6-7 meme, wrist counters, props
M = S12.M
GOLD = (245, 196, 70)


def gold_m(name="gold_metal", rgb=GOLD, rough=0.22):
    m = S12.gloss(name, rgb, rough, 0.7)
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    try: b.inputs["Metallic"].default_value = 0.6
    except KeyError: pass
    return S12.done(m)


def glow_key(mat, keys):
    b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for f, v in keys:
        b.inputs["Emission Strength"].default_value = v; b.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)


def stand(J, f, at, yaw, **pose):
    stand_now(J, f, at, yaw, **pose)


def show_only(objs, ranges):
    """Objects visible only inside the frame ranges [(f0, f1), ...] (scale keys, constant)."""
    for o in objs:
        if "base_scale" not in o: o["base_scale"] = list(o.scale)
        s = tuple(o["base_scale"]); A.scale(o, 0, (0, 0, 0), "CONSTANT")
        for a, b in ranges:
            A.scale(o, a, s, "CONSTANT"); A.scale(o, b + 1, (0, 0, 0), "CONSTANT")


def torso_d(J):
    s = J["root"].scale.x; return (J["B"]["torso"][1] if "torso" in J["B"] else 1.0) * s


def lie(J, f, feet, yaw, surf_z, **pose):
    """On his back on a surface at height surf_z, feet at `feet` (x, y), head toward rot_z(+Y, yaw)."""
    p = V((feet[0], feet[1], surf_z + torso_d(J) * 0.5))
    tp(J, f, p, yaw, extra=A.q(-90, 0, 0)); hold_pose(J, f - 1)
    A.pose(J, f, **dict(dict(hipR=(0, 0, 0), hipL=(0, 0, 0), kneeR=(0, 0, 0), kneeL=(0, 0, 0), torso=(0, 0, 0), neck=(0, 0, 0),
                             shoulderR=(0, 0, 0), shoulderL=(0, 0, 0), elbowR=(0, 0, 0), elbowL=(0, 0, 0)), **pose))


def sit_floor(J, f, at, yaw, **arms):
    """Sitting on the floor, legs forward."""
    s = J["root"].scale.x; lh = J["B"]["leg"][1] * s
    tp(J, f, V(at) + V((0, 0, 0.35 * s - lh)), yaw); hold_pose(J, f - 1)
    A.pose(J, f, **dict(dict(hipR=(-90, 0, 0), hipL=(-90, 0, 0), kneeR=(0, 0, 0), kneeL=(0, 0, 0), torso=(0, 0, 0), neck=(0, 0, 0)), **arms))


def crouch(J, f, at, yaw, **arms):
    """Squatting low (knees up to the chest): fits under a podium."""
    s = J["root"].scale.x; lh = J["B"]["leg"][1] * s
    tp(J, f, V(at) + V((0, 0, -lh * 0.55)), yaw); hold_pose(J, f - 1)
    A.pose(J, f, **dict(dict(hipR=(-110, 0, 6), hipL=(-110, 0, -6), kneeR=(120, 0, 0), kneeL=(120, 0, 0), torso=(12, 0, 0), neck=(-10, 0, 0)), **arms))


# ------------------------------------------------------------------ HUSS: squash + breath puff + HUSS! pop + (camera jolt via hits)
HUSS_N = [0]


def cam_at(k, f):
    """(position, rotation) of shot k's manual camera at frame f."""
    fn = MANUAL[E.shot_at(SW[k])]; a, b = SF(k), SE(k); sc.frame_set(f)
    p, q, _ = fn(f - a, (f - a) / max(1, b - a)); return V(p), q


def pop(img, p, f, k, size=2.2, hold=9, toward=0.0):
    hold = max(3, min(hold, SE(k) - f - 3))                     # gone before the cut
    """A flat 2D sticker (HUSS! / pff...) that faces shot k's camera, pops 0 -> 1.25 -> 1 and vanishes."""
    HUSS_N[0] += 1; n = HUSS_N[0]
    cp, cq = cam_at(k, f); p = V(p)
    if toward: p = p + (cp - p).normalized() * toward
    o, _ = K.img_plane(f"Pop{n}", IMG(img), size * 1.5, size, V((0, 0, 0)), rot=(0, 0, 0), emit=0.9, alpha=True)
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = cq @ A.q(0, 0, random.Random(n).uniform(-10, 10)); o.location = p
    o.visible_shadow = False
    for ff, s in ((0, 0.0), (f - 1, 0.0), (f + 2, 1.28), (f + 4, 0.95), (f + 6, 1.0), (f + hold, 1.0), (f + hold + 3, 0.0)):
        A.scale(o, max(0, ff), s)
    return o


def squash(J, f, k=1.0, dur=8):
    """Squash & stretch on the root: short + wide on f+1, tall + thin on f+3, settle by f+dur."""
    r = J["root"]; sc.frame_set(f - 1); s0 = J["B"]["s"]
    A.scale(r, f - 1, (s0, s0, s0))
    A.scale(r, f + 1, (s0 * (1 + 0.16 * k), s0 * (1 + 0.16 * k), s0 * (1 - 0.2 * k)))
    A.scale(r, f + 3, (s0 * (1 - 0.06 * k), s0 * (1 - 0.06 * k), s0 * (1 + 0.1 * k)))
    A.scale(r, f + dur, (s0, s0, s0))


def huss(J, f, k_shot, k=1.0, side=1.0, img="huss_pop", size=2.0, puff_n=7, up=1.2, toward=1.5):
    """One HUSS by the husser J at frame f (the word start): body squash, a breath puff from the mouth, the HUSS! sticker."""
    squash(J, f, k)
    s = J["root"].scale.x / max(1e-4, J["B"]["s"]) * J["B"]["s"]
    mp = mouth_pt(J, f); fw = (J["head"].matrix_world.to_3x3().normalized() @ V((0, -1, 0))).normalized()
    vfx.puff(mp + fw * 0.5 * s, f + 1, n=puff_n, size=0.32 * s * k, color=(250, 252, 255), spread=0.9 * s * k, rise=0.9 * s, life=10, seed=HUSS_N[0] + 7)
    cp, cq = cam_at(k_shot, f); rt = cq @ V((1, 0, 0))
    pop(img, head_at(J, f) + rt * 1.9 * side * s + V((0, 0, up * s)), f, k_shot, size=size * s, toward=toward)


def words_like(lo, hi, *keys):
    """Frames of the words in [lo, hi) whose text starts with one of keys (case-insensitive)."""
    return [FW(i) for i in range(lo, hi) if E.W[i]["w"].strip(".,!?").lower().startswith(keys)]


def jolts(k):
    """Frames inside shot k on which the camera jolts: every huss / six / seven word."""
    lo = PLAN[k]["w"]; hi = PLAN[k + 1]["w"] if k + 1 < len(PLAN) else len(E.W)
    return words_like(lo, hi, "huss", "six!", "seven", "swish", "now!")


# ------------------------------------------------------------------ the 6-7 meme: palms up, hands see-saw
SS_BASE = dict(shoulderR=(-28, 0, 10), elbowR=(-72, 0, 0), shoulderL=(-28, 0, -10), elbowL=(-72, 0, 0))


def six_seven(J, f0, f1, f_six, f_seven, period=10, lying=False, amp=1.0):
    """The 6-7 gesture: both forearms forward palms up, on 'Six' the right goes up, on 'Seven' the left; then they keep see-sawing."""
    up = lambda a: (-28 - 26 * amp * a, 0, 10)
    A.pose(J, f0, **SS_BASE)
    f = f_six; sgn = 1
    while f <= f1:
        A.pose(J, f, shoulderR=up(sgn), elbowR=(-72 - 22 * sgn * amp, 0, 0), shoulderL=(-28 + 26 * amp * sgn, 0, -10), elbowL=(-72 + 22 * sgn * amp, 0, 0),
               torso=(0, 0 if lying else 4 * sgn, 0))
        if f < f_seven <= f + period: f = f_seven
        else: f += period
        sgn = -sgn


def bob_root(J, f0, f1, h=0.25, period=10):
    """A little bounce on the beat (the 6-7 groove)."""
    sc.frame_set(f0); r = J["root"]; p = r.location.copy(); f = f0
    while f <= f1:
        A.loc(r, f, p); A.loc(r, min(f1, f + period // 2), p + V((0, 0, h * J["root"].scale.x))); f += period
    A.loc(r, f1, p)


# ------------------------------------------------------------------ wrist counters (display on the outer side of the left forearm)
def wrist(J, who, img=None, k=0.78, side="L"):
    """A HUSS counter on the wrist: band + square glowing display on the FRONT of the forearm (rest pose: faces -Y like the body;
    a forearm raised across the chest turns it to the eyes). img = img/<name>.png (static) or None = watches/<who> per-frame."""
    sc.frame_set(0); bpy.context.view_layer.update()
    top, aw, L, sx = J[f"arm{side}_geom"]; el = J["elbow" + side]
    rq = J["root"].matrix_world.to_quaternion()
    c0 = el.matrix_world.translation + rq @ V((0, 0, -(L / 2) * 0.82))
    band = S12.gloss("cnt_band", (30, 32, 40), 0.35, 0.4)
    o1 = rbox(f"CBand_{who}", (aw + 0.12, aw + 0.12, 0.42), c0, band, r=0.06); o1.rotation_mode = "QUATERNION"; o1.rotation_quaternion = rq
    nv = rq @ V((0, -1, 0)); w = aw * k
    o2 = rbox(f"CBox_{who}", (w + 0.1, 0.14, w + 0.1), c0 + nv * (aw / 2 + 0.07), band, r=0.05); o2.rotation_mode = "QUATERNION"; o2.rotation_quaternion = rq
    if img: m, _ = K.img_mat(f"cnt_{who}", IMG(img), 2.2, False)
    else:
        d = os.path.join(E.HERE, "watches", who); m = S12.seq_mat(f"cnt_{who}", os.path.join(d, "w_0001.png"), E.NF, emit=2.2)
    o3, _ = K.img_plane(f"CFace_{who}", IMG("cnt_11"), w, w, V((0, 0, 0)), rot=(0, 0, 0), emit=2.0)
    o3.data.materials.clear(); o3.data.materials.append(m)
    o3.rotation_mode = "QUATERNION"; o3.rotation_quaternion = rq @ A.q(90, 0, 0); o3.location = c0 + nv * (aw / 2 + 0.15)
    bpy.context.view_layer.update()
    root = empty(f"Cnt_{who}", c0)
    for o in (o1, o2, o3): keep_parent(o, root); o.visible_shadow = False
    keep_parent(root, el)
    o3.rotation_quaternion = o3.rotation_quaternion.copy(); o3.keyframe_insert("rotation_quaternion", frame=0)
    J["cnt"] = dict(root=root, face=o3, w=w, q0=o3.rotation_quaternion.copy())
    return J["cnt"]


def align_display(J, f0, f1):
    """Inside [f0, f1] the display spins in its own plane so its digits stand upright for the camera (world up)."""
    o = J["cnt"]["face"]; sc.frame_set(f0); bpy.context.view_layer.update()
    mw = o.matrix_world.copy(); n = (mw.to_3x3() @ V((0, 0, 1))).normalized()
    up = V((0, 0, 1)) - n * n.z
    if up.length < 1e-3: up = mw.to_3x3() @ V((0, 1, 0))
    up.normalize(); x = up.cross(n).normalized()
    R = Matrix((x, up, n)).transposed()
    pw = o.parent.matrix_world.to_3x3().normalized()
    ql = (pw.inverted() @ R).to_quaternion()
    for f, q in ((f0 - 1, J["cnt"]["q0"]), (f0, ql), (f1, ql), (f1 + 1, J["cnt"]["q0"])):
        o.rotation_quaternion = q; o.keyframe_insert("rotation_quaternion", frame=f)
    for fc in A._fcurves(o.animation_data.action):
        for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"


LOOKW = dict(shoulderL=(-55, 0, -35), elbowL=(-95, 0, 0), neck=(22, 0, -12))      # looks at his wrist (forearm across the chest)
SHOWW = dict(shoulderL=(-18, 0, -12), elbowL=(-25, 0, 0))                           # wrist down in front: the counter faces forward


def cnt_view(J, f, d=2.6, lens=40, up=0.3, side=0.0):
    """A camera point in front of the counter display at frame f (for the wrist inserts): (cam_pos, look_point)."""
    sc.frame_set(f); bpy.context.view_layer.update(); o = J["cnt"]["face"]
    c = o.matrix_world.translation.copy(); n = (o.matrix_world.to_3x3() @ V((0, 0, 1))).normalized()
    up_ = V((0, 0, 1)); sd = n.cross(up_).normalized() if abs(n.z) < 0.95 else V((1, 0, 0))
    return c + n * d + up_ * up + sd * side, c


def wrist_insert(J, k, d=1.8, up=0.7, side=0.0, lens=(34, 38), push=0.35):
    """The counter insert for shot k (the pose must be keyed at SF(k)): digits upright, camera in front of the display."""
    align_display(J, SF(k), SE(k)); cp, ct = cnt_view(J, SF(k) + 1, d=d, up=up, side=side)
    shot(k, fly(cp, ct + (cp - ct) * (1 - push), ct, ct, lens=lens, e="inout", fstop=3.5))


# ------------------------------------------------------------------ props
def barbell(name, w=6.4, plate=1.25, col=(40, 40, 48)):
    """A barbell along local X, centre at the root."""
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "QUATERNION"
    st = S12.gloss("bar_steel", (200, 204, 212), 0.2, 0.6); pm = S12.gloss(f"plate{col}", col, 0.35, 0.3); rd = S12.gloss("plate_red", (220, 50, 60), 0.35, 0.3)
    objs = [SL._cyl(name + "_Bar", V((0, 0, 0)), 0.1, w, st, rot=(0, math.radians(90), 0), v=12)]
    for sx in (-1, 1):
        objs.append(SL._cyl(name + "_P1", V((sx * (w / 2 - 0.9), 0, 0)), plate, 0.34, rd, rot=(0, math.radians(90), 0), v=28))
        objs.append(SL._cyl(name + "_P2", V((sx * (w / 2 - 0.5), 0, 0)), plate * 0.8, 0.3, pm, rot=(0, math.radians(90), 0), v=28))
    for o in objs: keep_parent(o, root)
    return root


def dumbbell(name, s=1.0, col=(230, 60, 70)):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "QUATERNION"
    st = S12.gloss("bar_steel", (200, 204, 212), 0.2, 0.6); pm = S12.gloss(f"db{col}", col, 0.35, 0.3)
    objs = [SL._cyl(name + "_H", V((0, 0, 0)), 0.12 * s, 1.3 * s, st, rot=(0, math.radians(90), 0), v=12)]
    for sx in (-1, 1): objs.append(rbox(name + "_W", (0.42 * s, 0.85 * s, 0.85 * s), V((sx * 0.75 * s, 0, 0)), pm, r=0.12 * s))
    for o in objs: keep_parent(o, root)
    return root


def follow_hands(R, J, f0, f1, step=1, lift=0.0, yaw_axis=True):
    """A two-hand prop (bar) rides between the palms every `step` frames (location keys, no parenting), along the shoulder line."""
    r = R["root"] if isinstance(R, dict) else R; r.rotation_mode = "QUATERNION"
    for f in range(f0, f1 + 1, step):
        pr, pl = hand_pt(J, "R", f), hand_pt(J, "L", f); mid = (pr + pl) / 2 + V((0, 0, lift))
        ax = (pl - pr); ax = ax.normalized() if ax.length > 1e-3 else V((1, 0, 0))
        q = V((1, 0, 0)).rotation_difference(ax)
        r.location = mid; r.keyframe_insert("location", frame=f); r.rotation_quaternion = q; r.keyframe_insert("rotation_quaternion", frame=f)


def follow_hand(R, J, side, f0, f1, step=1, off=(0, 0, 0)):
    r = R["root"] if isinstance(R, dict) else R
    for f in range(f0, f1 + 1, step):
        r.location = hand_pt(J, side, f) + V(off); r.keyframe_insert("location", frame=f)


def weight_bench(name, at, yaw=0.0, L=8.6, Wd=2.2, Hh=3.6):
    """A tall pro bench (pad on two end frames, open underneath so a kid fits), along local Y; uprights at the +Y (head) end."""
    A_ = V(at); root = empty(name, A_); root.rotation_mode = "XYZ"
    pad = S12.gloss("bench_pad", (40, 44, 56), 0.5, 0.3); fr = S12.gloss("bench_frame", (220, 40, 50), 0.3, 0.6)
    objs = [rbox(name + "_Pad", (Wd, L, 0.55), A_ + V((0, 0, Hh - 0.28)), pad, r=0.2)]
    for y in (-L / 2 + 0.5, L / 2 - 0.5):
        objs.append(rbox(name + "_Leg", (Wd + 0.6, 0.4, Hh - 0.5), A_ + V((0, y, (Hh - 0.5) / 2)), fr, r=0.08))
        objs.append(rbox(name + "_Foot", (Wd + 1.6, 0.9, 0.3), A_ + V((0, y, 0.15)), fr, r=0.08))
    for sx in (-1, 1):
        objs.append(rbox(name + "_Up", (0.35, 0.35, 3.2), A_ + V((sx * (Wd / 2 + 1.4), L / 2 - 2.0, Hh + 1.6)), fr, r=0.06))
        objs.append(rbox(name + "_Hook", (0.5, 0.6, 0.25), A_ + V((sx * (Wd / 2 + 1.4), L / 2 - 2.3, Hh + 2.9)), fr, r=0.05))
        objs.append(rbox(name + "_UpBase", (0.6, 1.4, 0.6), A_ + V((sx * (Wd / 2 + 1.4), L / 2 - 2.0, Hh - 0.0)), fr, r=0.06))
        objs.append(rbox(name + "_Arm", (1.4, 0.35, 0.35), A_ + V((sx * (Wd / 2 + 0.7), L / 2 - 2.0, Hh - 0.0)), fr, r=0.06))
    for o in objs: keep_parent(o, root)
    root.rotation_euler = (0, 0, math.radians(yaw))
    return dict(root=root, at=A_, L=L, H=Hh, yaw=yaw)


def phone_tripod(name, at, yaw=0.0, h=5.0):
    """A phone on a thin tripod with a ring light, screen (REC) toward -Y before yaw."""
    A_ = V(at); root = empty(name, A_); root.rotation_mode = "XYZ"; blk = S12.gloss("tri_blk", (30, 30, 36), 0.4, 0.3)
    objs = []
    for kk in range(3):
        a = math.radians(90 + kk * 120); objs.append(rbox(name + "_Leg", (0.12, 0.12, h), A_ + V((math.cos(a) * 0.7, math.sin(a) * 0.7, h / 2)), blk, r=0.03,
                                                       rot=(math.radians(-8) * math.sin(a), math.radians(8) * math.cos(a), 0)))
    objs.append(rbox(name + "_Phone", (1.0, 0.14, 1.8), A_ + V((0, 0, h + 0.9)), blk, r=0.1))
    sc_, _ = K.img_plane(name + "_Scr", IMG("phone_rec"), 0.9, 1.62, A_ + V((0, 0.08, h + 0.9)), rot=(math.radians(90), 0, math.radians(180)), emit=1.2); objs.append(sc_)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.25, minor_radius=0.12, location=A_ + V((0, 0.12, h + 0.9)), rotation=(math.radians(90), 0, 0))
    t = bpy.context.object; t.name = name + "_Ring"; t.data.materials.append(S12.done(K.glow("ring_light", (255, 246, 230), 5.0))); objs.append(t)
    rl = SL._sphere(name + "_Rec", A_ + V((0.35, -0.1, h + 1.6)), 0.09, S12.done(K.glow("rec_red", (255, 40, 40), 8.0)), seg=8); objs.append(rl)
    for o in objs: keep_parent(o, root)
    root.rotation_euler = (0, 0, math.radians(yaw))
    return dict(root=root)


def tv_camera(name, at, yaw=0.0, h=4.2):
    """A modern TV studio camera on a pedestal (lens toward -Y before yaw) with a red tally light."""
    A_ = V(at); root = empty(name, A_); root.rotation_mode = "XYZ"
    gr = S12.gloss("tv_grey", (70, 74, 86), 0.35, 0.4); bl = S12.gloss("tv_black", (24, 26, 32), 0.3, 0.4)
    objs = [SL._cyl(name + "_Ped", A_ + V((0, 0, h / 2)), 0.35, h, gr, v=16), SL._cyl(name + "_Base", A_ + V((0, 0, 0.2)), 1.6, 0.4, bl, v=24),
            rbox(name + "_Body", (1.5, 2.8, 1.6), A_ + V((0, 0.2, h + 0.8)), gr, r=0.2),
            SL._cyl(name + "_Lens", A_ + V((0, -1.6, h + 0.75)), 0.55, 1.2, bl, rot=(math.radians(90), 0, 0), v=24),
            rbox(name + "_Mon", (1.1, 0.4, 0.8), A_ + V((0, 1.55, h + 1.2)), bl, r=0.08),
            rbox(name + "_Handle", (2.6, 0.2, 0.2), A_ + V((0, 1.8, h + 0.3)), gr, r=0.06)]
    t = SL._sphere(name + "_Tally", A_ + V((0, -0.6, h + 1.75)), 0.2, S12.done(K.glow("tally_red", (255, 30, 30), 9.0)), seg=10); objs.append(t)
    for o in objs: keep_parent(o, root)
    root.rotation_euler = (0, 0, math.radians(yaw))
    return dict(root=root)


def plant(name, at, s=1.0, col=(80, 190, 90)):
    A_ = V(at)
    objs = [SL._cyl(name + "_Pot", A_ + V((0, 0, 1.0 * s)), 1.1 * s, 2.0 * s, S12.gloss("pot_white", (250, 250, 250), 0.4, 0), v=16)]
    for i, (dx, dy, dz, r) in enumerate(((0, 0, 3.4, 1.7), (0.8, 0.3, 4.4, 1.2), (-0.7, -0.2, 4.6, 1.1), (0.1, 0.5, 5.4, 0.9))):
        objs.append(SL._sphere(name + f"_Leaf{i}", A_ + V((dx * s, dy * s, dz * s)), r * s, S12.gloss(f"leaf{col}", col, 0.6, 0), seg=12))
    return objs


def bush_body(J, name, r=1.9):
    """A bush worn over the torso and head (the running husser in the park): legs stick out below."""
    sc.frame_set(0); bpy.context.view_layer.update(); s = J["root"].scale.x
    t = J["torso"].matrix_world.translation.copy(); h = hp(J); c = (t + h) / 2
    m = S12.gloss("bush_leaf", (70, 170, 70), 0.75, 0.0); m2 = S12.gloss("bush_leaf2", (100, 200, 80), 0.75, 0.0)
    out = []
    for i, (dx, dy, dz, rr, mm) in enumerate(((0, 0, 0, 1.0, m), (0.9, 0.2, 0.6, 0.62, m2), (-0.85, -0.1, 0.5, 0.64, m2), (0.1, -0.7, 0.9, 0.55, m),
                                             (0.2, 0.6, 1.1, 0.5, m2))):
        o = SL._sphere(f"{name}{i}", c + V((dx * s, dy * s, dz * s)), r * rr * s, mm, seg=14); keep_parent(o, J["torso"]); out.append(o)
    return out


def handbag(name, s=1.0, col=(240, 90, 160)):
    root = empty(name, V((0, 0, 0))); m = S12.gloss(f"bag{col}", col, 0.35, 0.4)
    objs = [rbox(name + "_Body", (1.2 * s, 0.6 * s, 0.9 * s), V((0, 0, -0.55 * s)), m, r=0.15 * s)]
    bpy.ops.mesh.primitive_torus_add(major_radius=0.42 * s, minor_radius=0.06 * s, location=(0, 0, -0.05 * s), rotation=(math.radians(90), 0, 0))
    t = bpy.context.object; t.name = name + "_Strap"; t.data.materials.append(gold_m()); objs.append(t)
    for o in objs: keep_parent(o, root)
    return root


def pickle_jar(name, s=1.0):
    root = empty(name, V((0, 0, 0)))
    g = K.glass("jar_glass", (190, 240, 190), 0.5, 0.0)
    objs = [SL._cyl(name + "_Jar", V((0, 0, 0)), 0.55 * s, 1.3 * s, g, v=24),
            SL._cyl(name + "_Lid", V((0, 0, 0.72 * s)), 0.58 * s, 0.22 * s, gold_m("lid_gold", (250, 200, 60)), v=24)]
    for i in range(5): objs.append(SL._cyl(name + f"_Pk{i}", V(((i % 3 - 1) * 0.22 * s, (i // 3 - 0.5) * 0.2 * s, 0)), 0.15 * s, 1.0 * s, S12.gloss("pickle", (90, 160, 60), 0.5, 0), v=8))
    lb, _ = K.img_plane(name + "_Lab", IMG("pickle_label"), 0.8 * s, 0.9 * s, V((0, -0.57 * s, 0)), emit=0.2); objs.append(lb)
    for o in objs: keep_parent(o, root)
    return root


def bills(name, s=1.0, n=3):
    root = empty(name, V((0, 0, 0)))
    for i in range(n):
        o, _ = K.img_plane(f"{name}_{i}", IMG("bill"), 1.4 * s, 0.62 * s, V((0.05 * i, 0, 0.02 * i)), rot=(0, 0, math.radians(8 * i - 8)), emit=0.2); keep_parent(o, root)
    return root


def ball_obj(name, r=0.62):
    o = SL._sphere(name, V((0, 0, 0)), r, M("basketball", (236, 110, 40), 0.5), seg=20)
    for k_ in range(2):
        t = SL._cyl(f"{name}_Seam{k_}", V((0, 0, 0)), r * 1.01, 0.05, M("ball_seam", (30, 20, 20), 0.5), rot=(0, math.radians(90 * k_), 0), v=24)
        keep_parent(t, o)
    return o


def ball_path(o, keys):
    """keys = [(frame, point)]: linear between keys (arc = many keys)."""
    for f, p in keys: A.loc(o, f, V(p), "LINEAR")


def ball_spin(o, f0, f1, r=0.62):
    """Roll the ball: per-frame rotation keys from its own path (rolls on the floor, spins in the air)."""
    sc = bpy.context.scene; sc.frame_set(f0); prev = o.location.copy(); rx, ry = o.rotation_euler.x, o.rotation_euler.y
    for f in range(f0, f1 + 1):
        sc.frame_set(f); p = o.location.copy(); d = p - prev; prev = p
        rx -= d.y / r; ry += d.x / r
        o.rotation_euler = (rx, ry, 0.0); o.keyframe_insert("rotation_euler", frame=f)


def arc_keys(f0, f1, p0, p1, h, n=10):
    p0, p1 = V(p0), V(p1); return [(round(f0 + (f1 - f0) * i / n), p0.lerp(p1, i / n) + V((0, 0, 4 * h * (i / n) * (1 - i / n)))) for i in range(n + 1)]


# ------------------------------------------------------------------ crowd: baked Studio avatars (copies move whole, heads keep faces)
def crowd_proto(role, face, pose, name, kid=False):
    before = set(bpy.data.objects); at = V((0, 0, -500))
    spec = dict(KIDSPEC if kid else ADULT, studio=role)
    J = F.build(spec, at, face_seq=(os.path.join(E.HERE, "faces", face, "face_0001.png"), None), joints=True)
    for kk, v in pose.items():
        if kk in J: J[kk].rotation_quaternion = A.q(*v)
    head = J["head"]; bpy.context.view_layer.update(); new = [o for o in bpy.data.objects if o not in before]; meshes = [o for o in new if o.type == "MESH"]
    for o in list(bpy.context.selected_objects): o.select_set(False)
    for o in meshes: o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]; bpy.ops.object.convert(target="MESH"); bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    head.select_set(False); bpy.context.view_layer.objects.active = next(o for o in meshes if o != head); bpy.ops.object.join()
    m = bpy.context.view_layer.objects.active; m.name = name; m.data.transform(m.matrix_world); m.matrix_world = Matrix.Identity(4); m.data.transform(Matrix.Translation(-at)); m.location = at
    for o in [o for o in bpy.data.objects if o not in before and o not in (m, head)]: bpy.data.objects.remove(o)
    bpy.context.view_layer.update(); mw = head.matrix_world.copy(); head.parent = m; head.matrix_parent_inverse = m.matrix_world.inverted(); head.matrix_world = mw
    m["crowd_head"] = head.name; head.hide_render = True; m.hide_render = True
    return m


CPOSE = {
    "cheer": dict(shoulderR=(-30, 160, 0), elbowR=(-18, 0, 0), shoulderL=(-30, -160, 0), elbowL=(-18, 0, 0)),
    "clap": dict(shoulderR=(-70, 0, 30), elbowR=(-60, 0, 0), shoulderL=(-70, 0, -30), elbowL=(-60, 0, 0)),
    "sixR": dict(shoulderR=(-54, 0, 10), elbowR=(-94, 0, 0), shoulderL=(-2, 0, -10), elbowL=(-50, 0, 0)),
    "sixL": dict(shoulderR=(-2, 0, 10), elbowR=(-50, 0, 0), shoulderL=(-54, 0, -10), elbowL=(-94, 0, 0)),
    "watch": dict(shoulderR=(-8, 0, 6), shoulderL=(-8, 0, -6), neck=(4, 0, 0)),
}


def crowd_copy(proto, loc, rz=0.0, s=1.0):
    c = proto.copy(); bpy.context.collection.objects.link(c); c.location = V(loc); c.rotation_mode = "XYZ"; c.rotation_euler = (0, 0, rz); c.scale = (s, s, s)
    c.hide_render = False
    src = bpy.data.objects[proto["crowd_head"]]; local = proto.matrix_world.inverted() @ src.matrix_world
    h = src.copy(); bpy.context.collection.objects.link(h); h.parent = c; h.matrix_parent_inverse = Matrix.Identity(4); h.matrix_basis = local; h.hide_render = False
    c["head_obj"] = h.name
    return c


def vis_key(objs, keys):
    """keys = [(frame, visible)], constant; heads follow their bodies."""
    for o in objs:
        h = bpy.data.objects.get(o.get("head_obj", ""))
        for f, v in keys:
            for x in (o, h):
                if x is None: continue
                x.hide_render = not v; x.keyframe_insert("hide_render", frame=f)
