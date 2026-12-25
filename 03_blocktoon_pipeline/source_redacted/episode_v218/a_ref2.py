# ================================================================== REF1 gag format, part 2: shots 19.. (acts 1 end - 7)
# Sets: field FD, street ST, house RH (a_ref.py) + nursery NU, bedroom BR, park PKX (here). Pills (LAP / counters) are drawn in build.py.
NU = V((0.0, -600.0, 0.0)); BR = V((0.0, -800.0, 0.0)); PKX = V((600.0, 0.0, 0.0))


def clear_line(a, b, skip=3.0):
    """True if nothing solid lies between the subject a and the camera b (hits closer than `skip` to the subject are the subject itself)."""
    dg = bpy.context.evaluated_depsgraph_get(); d = V(b) - V(a); L = d.length
    if L <= skip + 0.5: return True
    n = d.normalized()
    hit = sc.ray_cast(dg, V(a) + n * skip, n, distance=L - skip + 0.8)[0]
    return not hit


def rcam2(t, az, d, h, **kw):
    """rcam that looks for a clear line: tries az, then az +-15 .. +-150, and shorter distances (never through trees, walls, trucks)."""
    t = V(t)
    for dd in (d, d * 0.8, d * 0.62):
        for off in (0, 15, -15, 30, -30, 45, -45, 60, -60, 80, -80, 100, -100, 125, -125, 150, -150):
            a_ = az + off; p = t + cdir(a_) * dd + V((0, 0, h)); p1 = t + cdir(a_) * dd * (1 - kw.get("push", 0.12)) + V((0, 0, h))
            sd = V((-(p - t).y, (p - t).x, 0)).normalized()     # side strip: no lamp post / tree trunk in the frame between camera and subject
            if clear_line(t, p) and clear_line(t, p1) and clear_line(t + V((0, 0, -1.2)), p) and \
                    all(clear_line(t + sd * (2.0 * s_), p + sd * (0.5 * s_)) for s_ in (-1, -0.5, 0.5, 1)):
                if off or dd != d: print("RCAM2 moved", round(az), "->", round(a_), "d", round(dd, 1))
                return rcam(t, a_, dd, h, **kw)
    print("RCAM2 no clear line", t); return rcam(t, az, d, h, **kw)


def rf_nursery():
    o = NU; wm = m_paint("rf_wall_nurse", (206, 226, 246)); tr = m_trim()
    box("NU_Floor", (26, 20, 0.4), o + V((0, -1, -0.2)), m_concrete("rf_nurse_floor", (226, 230, 236), 2.5), r=0)
    box("NU_Ceil", (26, 20, 0.4), o + V((0, -1, 11.2)), m_paint("rf_ceil_n", (246, 246, 250), 0.8), r=0)
    wall_x("NU_WallN", o.y + 9.2, o.x - 13.4, o.x + 13.4, 11, wm, holes=[(o.x - 6.0, 5.0, 4.0, 8.0)]); box("NU_WallS", (26.8, 0.4, 11), o + V((0, -11.2, 5.5)), wm, r=0)
    for x_ in (-13.2, 13.2): box("NU_WallX", (0.4, 20, 11), o + V((x_, -1, 5.5)), wm, r=0)
    box("NU_Stripe", (26, 0.1, 0.8), o + V((0, 8.98, 3.4)), m_plain("rf_nurse_stripe", (250, 190, 210), 0.5), r=0)
    window_x("NU_Win", o.x - 6.0, o.y + 9.2, 4.0, 5.0, 4.0, "window_view", inside=-1, curtains=(250, 200, 220))
    box("NU_ClockFr", (1.8, 0.2, 1.8), o + V((6.0, 8.95, 8.0)), tr, r=0.9); K.img_plane("NU_Clock", IMG("clock"), 1.6, 1.6, o + V((6.0, 8.8, 8.0)), emit=0.25)
    for i, x_ in enumerate((-6.0, 0.0, 6.0)):                            # bassinets on wheels
        p = o + V((x_, 2.0, 0))
        box(f"NU_Cot{i}", (3.4, 2.4, 1.4), p + V((0, 0, 3.0)), m_plain("rf_cot", (250, 250, 252), 0.3, 0.3), r=0.3)
        box(f"NU_CotIn{i}", (3.0, 2.0, 0.2), p + V((0, 0, 3.78)), m_carpet(f"rf_cotbed{i}", ((180, 220, 250), (250, 210, 220), (210, 240, 200))[i]), r=0.1)
        for dx in (-1.4, 1.4): box(f"NU_CotLeg{i}", (0.16, 0.16, 2.3), p + V((dx, 0, 1.15)), m_plain("rf_steel", (200, 204, 210), 0.25, 0.3, 0.5), r=0.04)
    for x_ in (-6, 6):
        for y_ in (-4, 4): recessed(f"NU_Rec{x_}_{y_}", o + V((x_, y_, 11.0)), e=420, col=(255, 230, 200))
    K.point_light("NU_Fill", o + V((0, -8.0, 6.0)), (255, 244, 230), 1100, 0.6)
    return [o + V((x_, 2.0, 3.7)) for x_ in (-6.0, 0.0, 6.0)]


def magnifier(name):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    ring = K.lathe(name + "_Ring", [(0.5, -0.05), (0.62, -0.05), (0.62, 0.05), (0.5, 0.05)], m_plain("rf_steel_dk", (90, 96, 104), 0.35, 0.2, 0.5), segs=24,
                   close_top=False, close_bot=False)
    ring.rotation_euler = (math.radians(90), 0, 0); ring.location = (0, 0, 0.0); keep_parent(ring, root)
    keep_parent(cyl(name + "_Glass", (0, 0, 0), 0.5, 0.04, m_glass_view("rf_lens"), rot=(math.radians(90), 0, 0), v=24), root)
    keep_parent(box(name + "_Handle", (0.16, 0.16, 1.2), (0, 0, -1.2), m_wood("rf_wood_dk", (96, 60, 34)), r=0.05), root)
    return root


def rf_bedroom():
    o = BR; wm = m_paint("rf_wall_bed", (120, 170, 230)); tr = m_trim()
    box("BR_Floor", (28, 22, 0.4), o + V((0, -1, -0.2)), m_planks("rf_floor_bed", (176, 112, 62), 0.6, 4.5), r=0)
    box("BR_Ceil", (28, 22, 0.4), o + V((0, -1, 12.2)), m_paint("rf_ceil_b", (236, 236, 246), 0.8), r=0)
    wall_x("BR_WallN", o.y + 10.2, o.x - 14.4, o.x + 14.4, 12, wm, holes=[(o.x + 4.0, 6.0, 4.0, 9.0)]); box("BR_WallS", (28.8, 0.4, 12), o + V((0, -12.2, 6)), wm, r=0)
    for x_ in (-14.2, 14.2): box("BR_WallX", (0.4, 22, 12), o + V((x_, -1, 6)), wm, r=0)
    for i in range(14): box("BR_Stripe", (0.9, 0.06, 12), o + V((-13.0 + i * 2.0, 9.98, 6)), m_paint("rf_wall_bed2", (96, 146, 214)), r=0)
    for y_ in (9.98,): box("BR_Base", (28, 0.12, 0.55), o + V((0, y_, 0.27)), tr, r=0.02)
    window_x("BR_Win", o.x + 4.0, o.y + 10.2, 4.0, 6.0, 5.0, "window_night", inside=-1, curtains=(240, 70, 60))
    K.point_light("BR_Moon", o + V((4.0, 7.0, 7.0)), (150, 180, 255), 500, 0.5)
    box("BR_ClockFr", (2.0, 0.2, 2.0), o + V((-6.0, 9.95, 9.4)), tr, r=0.9); K.img_plane("BR_Clock", IMG("clock_2am"), 1.8, 1.8, o + V((-6.0, 9.8, 9.4)), emit=0.4)
    kid_bed("BR_Bed", o + V((-7.5, 5.0, 0)), 0, (240, 120, 60), blanket=True)
    lamp_stand("BR_L", o + V((-2.6, 8.4, 0)), e=700)
    box("BR_Rug", (9.0, 6.0, 0.05), o + V((2.0, -1.0, 0.03)), m_carpet("rf_rug_bed", (250, 200, 60)), r=0.3)
    tw_ = blocks_tower("BR_Tower", o + V((3.0, 0.0, 0)), n=12, s=1.0)
    box("BR_Shelf", (6.0, 1.6, 0.3), o + V((9.0, 9.4, 6.0)), m_wood("rf_wood_mid", (150, 98, 56)), r=0.04)
    for i, col in enumerate(((240, 70, 80), (80, 170, 240), (250, 200, 60), (120, 210, 110))):
        box("BR_Toy", (1.0, 1.0, 1.2), o + V((6.8 + i * 1.4, 9.4, 6.8)), m_plain(f"rf_toy{col}", col, 0.35, 0.3), r=0.2)
    K.point_light("BR_Fill", o + V((0, -8.0, 6.5)), (255, 220, 180), 700, 0.6)
    return tw_


def rf_park():
    """A park: lawn, a path loop, a playground (slide with a ladder, swings), benches, trees. Slide platform at SLP, chute down to +X."""
    o = PKX; box("PK_Grass", (260, 260, 0.4), o + V((0, 0, -0.32)), m_grass("rf_grass_pk"), r=0)
    ring = K.lathe("PK_Path", [(22.0, 0.0), (27.0, 0.0), (27.0, 0.12), (22.0, 0.12)], m_concrete("rf_path_pk", (214, 206, 190), 3.0), segs=96, close_top=True, close_bot=False)
    ring.location = o
    box("PK_Sand", (18, 14, 0.2), o + V((0, 0, 0.02)), m_concrete("rf_sand", (236, 214, 160), 30.0), r=0.2)
    pm = m_plain("rf_play_red", (230, 60, 50), 0.35, 0.3); ym = m_plain("rf_play_yel", (250, 200, 40), 0.35, 0.3); bm = m_plain("rf_play_blue", (50, 120, 220), 0.35, 0.3)
    SLP = o + V((-4.0, 0.0, 6.0))
    for dx in (-1.4, 1.4):
        for dy in (-1.4, 1.4): cyl("PK_Post", SLP + V((dx, dy, -3.0)), 0.18, 6.0 + 3.6, bm, v=10)
    box("PK_Deck", (3.4, 3.4, 0.4), SLP + V((0, 0, -0.2)), ym, r=0.06)
    box("PK_Roof", (4.2, 4.2, 0.5), SLP + V((0, 0, 3.8)), pm, r=0.2)
    for i in range(7): box("PK_Rung", (2.4, 0.2, 0.2), SLP + V((0, 1.9, -5.4 + i * 0.85)), bm, r=0.04)
    for dx in (-1.2, 1.2): box("PK_LadSide", (0.2, 0.2, 6.2), SLP + V((dx, 1.9, -3.0)), bm, r=0.04)
    ang = math.radians(32); L = 6.0 / math.sin(ang)
    chute_c = SLP + V((1.7 + L * math.cos(ang) / 2, 0, -0.1 - L * math.sin(ang) / 2))
    box("PK_Chute", (L, 2.4, 0.25), chute_c, m_plain("rf_chute", (250, 150, 30), 0.25, 0.5), r=0.05, rot=(0, ang, 0))
    for sy in (-1, 1): box("PK_ChuteSide", (L, 0.2, 0.7), chute_c + V((0, sy * 1.25, 0.35)), m_plain("rf_chute", (250, 150, 30), 0.25, 0.5), r=0.05, rot=(0, ang, 0))
    SW = o + V((10.0, 2.0, 0))                                         # swings
    for dx in (-4.0, 4.0): box("PK_SwingA", (0.3, 0.3, 8.0), SW + V((dx, 0, 4.0)), bm, r=0.05)
    box("PK_SwingTop", (8.6, 0.4, 0.4), SW + V((0, 0, 8.0)), bm, r=0.05)
    for dx in (-1.8, 1.8):
        for dy in (-0.5, 0.5): cyl("PK_Chain", SW + V((dx + dy, 0, 5.4)), 0.04, 5.2, m_plain("rf_steel", (200, 204, 210), 0.25, 0.3, 0.5), v=6)
        box("PK_Seat", (1.4, 0.7, 0.15), SW + V((dx, 0, 2.8)), pm, r=0.05)
    for a in (40, 140, 220, 320):
        p = o + V((math.cos(math.radians(a)) * 30.5, math.sin(math.radians(a)) * 30.5, 0))
        box("PK_Bench", (5.0, 1.6, 0.3), p + V((0, 0, 1.6)), m_wood("rf_wood_mid", (150, 98, 56)), r=0.06, rot=(0, 0, math.radians(a + 90)))
    rr = random.Random(5)
    for i in range(22):
        a = rr.uniform(0, 6.28); r_ = rr.uniform(36, 70); tree(f"PK_Tree{i}", o + V((math.cos(a) * r_, math.sin(a) * r_, 0)), rr.uniform(1.1, 1.7), rgb=((50, 116, 46), (64, 136, 54), (44, 100, 52))[i % 3], seed=500 + i)
    for i in range(4): street_lamp(f"PK_Lamp{i}", o + V((math.cos(i * 1.57 + 0.6) * 28.0, math.sin(i * 1.57 + 0.6) * 28.0, 0)), side=1)
    for i in range(30):                                                # horizon: a thick tree belt + a ring of houses facing the park
        a = i * 12.0 + rr.uniform(-4, 4); r_ = rr.uniform(76, 92)
        tree(f"PK_FarT{i}", o + V((math.cos(math.radians(a)) * r_, math.sin(math.radians(a)) * r_, 0)), rr.uniform(1.4, 2.1), rgb=((50, 116, 46), (64, 136, 54), (44, 100, 52))[i % 3], seed=700 + i)
    for i in range(14):
        a = i * (360 / 14) + 8; p = o + V((math.cos(math.radians(a)) * 108, math.sin(math.radians(a)) * 108, 0))
        house_box(f"PK_House{i}", p, a - 90.0, HOUSE_COLS[i % 5], brick=(i % 4 == 1))
    return SLP, ang, L


def soccer_ball(name, r=0.6):
    """A football: white ball, 12 black pentagon patches (icosahedron vertices) — not a basketball."""
    b = SL._sphere(name, FAR, r, m_plain("rf_ball", (250, 250, 250), 0.4, 0.2), seg=24); b.rotation_mode = "XYZ"
    ph = (1 + 5 ** 0.5) / 2; dk = m_plain("rf_ball_dk", (24, 24, 28), 0.4)
    for i, v in enumerate([(0, 1, ph), (0, -1, ph), (0, 1, -ph), (0, -1, -ph), (1, ph, 0), (-1, ph, 0), (1, -ph, 0), (-1, -ph, 0),
                           (ph, 0, 1), (-ph, 0, 1), (ph, 0, -1), (-ph, 0, -1)]):
        n = V(v).normalized(); c = SL._cyl(f"{name}_Pent{i}", FAR, r * 0.34, r * 0.1, dk, v=5)
        c.rotation_mode = "QUATERNION"; c.rotation_quaternion = n.to_track_quat("Z", "Y"); c.location = b.location + n * (r * 0.97)
        bpy.context.view_layer.update(); keep_parent(c, b)
    return b


def roll_ball(B_, pts, r):
    """Keys the ball along [(frame, point)], spinning by the distance it travels (rolls, never slides)."""
    ang = V((0, 0, 0)); prev = None
    for ff, p in pts:
        p = V(p)
        if prev is not None:
            d = p - prev; d.z = 0
            if d.length > 1e-4: ang += V((-d.y, d.x, 0)).normalized() * (d.length / r)
        B_.location = p; B_.keyframe_insert("location", frame=ff); key_interp(B_, ff, "LINEAR")
        B_.rotation_euler = ang; B_.keyframe_insert("rotation_euler", frame=ff); key_interp(B_, ff, "LINEAR"); prev = p


def headband(J, name, col=(230, 40, 40)):
    sc.frame_set(0); bpy.context.view_layer.update(); h = head_at(J, 0); s = J["root"].scale.z
    o = cyl(name, h + V((0, 0, 0.55 * s)), 0.98 * s, 0.32 * s, m_plain(f"rf_band{col}", col, 0.5), v=24); keep_parent(o, J["head"]); J["objs"].append(o)
    return o


def cartwheel(J, f0, f1, p0, p1, n=2):
    """Cartwheels from p0 to p1: star pose, the root rolls 360 deg per wheel about the travel axis, the hips ride high."""
    p0, p1 = V(p0), V(p1); d = (p1 - p0); yaw = A.yaw_to((d.x, d.y)); r = J["root"]; s = r.scale.z; lh = J["B"]["leg"][1] * s
    STAR = dict(shoulderR=(0, 0, 150), shoulderL=(0, 0, -150), elbowR=(0, 0, 0), elbowL=(0, 0, 0), hipR=(0, 0, 30), hipL=(0, 0, -30), kneeR=(0, 0, 0), kneeL=(0, 0, 0))
    tp(J, f0, p0, yaw); hold_pose(J, f0 - 1); A.pose(J, f0, **STAR)
    steps = n * 8
    for i in range(steps + 1):
        u = i / steps; ff = round(f0 + (f1 - f0) * u)
        r.rotation_quaternion = A.q(0, 0, yaw) @ A.q(0, 360 * n * u, 0); r.keyframe_insert("rotation_quaternion", frame=ff); key_interp(r, ff, "LINEAR")
        A.loc(r, ff, p0.lerp(p1, u) + V((0, 0, lh * 0.55 * abs(math.sin(math.pi * n * u)))), "LINEAR")
    tp(J, f1 + 1, p1, yaw)


def slope_sit(J, f, at, yaw, ang_deg, **arms):
    """Sitting on a slope (the slide chute), legs forward down the slope."""
    s = J["root"].scale.z; lh = J["B"]["leg"][1] * s
    tp(J, f, V(at) + V((0, 0, 0.35 * s - lh)), yaw, extra=A.q(ang_deg, 0, 0)); hold_pose(J, f - 1)
    A.pose(J, f, **dict(dict(hipR=(-90, 0, 0), hipL=(-90, 0, 0), kneeR=(0, 0, 0), kneeL=(0, 0, 0), torso=(0, 0, 0), neck=(0, 0, 0)), **arms))


if LOC == "rf":
    for w in ("hero", "nurse", "baby1", "baby2", "babyh", "kidD", "nkid"):
        if w in CAST and w not in C: C[w] = char2(w)
    for w in ("nurse", "baby1", "baby2"): keyhole(C[w], "KH_" + C[w]["root"].name); ring_state(C[w], 0, "on", flash=False)
    away([C[w] for w in ("hero", "nurse", "baby1", "baby2", "babyh", "kidD", "nkid")], 1)
    for w in ("kidD", "nkid"): keyhole(C[w], "KH_" + C[w]["root"].name); ring_state(C[w], 0, "on", flash=False)
    HERO = C["hero"]; MOM = C["mom"]; DAD = C["dad"]; GMA = C["gma"]
    COTS = rf_nursery(); TOWER = rf_bedroom(); SLP, SLA, SLL = rf_park()
    HB = headband(DAD, "P_Headband"); show_only([HB], [(SF(21), SE(23))])
    tick("rf2: sets + cast")

    # ================= 19-20 FIELD: one minute of running burns an hour — frozen mid-kick, the ball stops an inch before the line =================
    STK = PL[2]; GL = FD + V((75.0, 15.0, 0.0))
    BALL = soccer_ball("P_Ball", 0.6)
    k = 19; f0 = SF(k); f1 = SE(k)
    S0 = GL + V((-26.0, -2.0, 0)); S1 = GL + V((-8.0, -0.6, 0))
    run_pose(STK, f0, f1, S0, S1, period=10, arms=55, lean=-6, hop=0.35); ring_state(STK, f0, "on", flash=False)
    pts = []
    for ff in range(f0, f1 + 1, 3):
        sc.frame_set(ff); bpy.context.view_layer.update(); pts.append((ff, STK["root"].matrix_world.translation + fwd_of(STK, ff) * 1.6 + V((0, 0, 0.6))))
    roll_ball(BALL, pts, 0.6)
    shot(k, fly(lambda f: rootf(STK, (0, 0, 3.0))(f) + V((7.0, -12.0, 0.6)), lambda f: rootf(STK, (0, 0, 3.0))(f) + V((7.0, -11.0, 0.6)),
                rootf(STK, (2.0, 0, 2.4)), rootf(STK, (2.0, 0, 2.4)), lens=(28, 28), e="linear", fstop=5.0))
    k = 20; f0 = SF(k); f1 = SE(k); fk = f0 + 6
    KICK = dict(hipR=(-70, 0, 0), kneeR=(20, 0, 0), hipL=(10, 0, 0), kneeL=(10, 0, 0), shoulderR=(-30, 0, 30), shoulderL=(20, 0, -30))
    stand(STK, f0, S1 + V((0.8, 0, 0)), A.yaw_to((1, 0.05)), hipR=(30, 0, 0), kneeR=(60, 0, 0), shoulderR=(30, 0, 10), shoulderL=(-30, 0, -10))
    move(STK, f0 + 1, 5, **KICK); run_down(STK, fk, droop=4); ring_state(STK, fk, "off")
    b0 = S1 + V((2.2, 0.3, 0.6)); bl = b0 + V((40.0, -26.0, 0))           # kicked hard: it rolls straight out of the frame, spinning
    roll_ball(BALL, [(f0, b0), (fk, b0)] + [(fk + i, b0.lerp(bl, (i / 14) ** 0.8)) for i in range(1, 15)], 0.6)
    show_only([BALL], [(SF(19), f1)])
    stand(COACH, f0, FD + V((58.0, 2.0, 0)), A.yaw_to((1, 0.5)), **PZ.full_for(COACH, "relaxed")); react(COACH, f0 + 22, "facepalm")
    shot(k, rcam2(GL + V((-5.0, -1.0, 2.6)), -30, 14.0, 1.0, lens=28, push=0.1, slide=0.5, fstop=5.0))

    # ================= 21-23 dad jogs after dinner, runs down at the corner, stands there till breakfast =================
    CORNER = ST + V((11.6, -22.6, 0.18))
    k = 21; f0 = SF(k); f1 = SE(k)
    run_pose(DAD, f0, f1, CORNER + V((0, 16.0, 0)), CORNER + V((0, 4.0, 0)), period=14, arms=40, lean=-4, hop=0.2); ring_state(DAD, f0, "on", flash=False)
    shot(k, fly(lambda f: rootf(DAD, (0, 0, 3.2))(f) + V((-10.0, -5.0, 0.4)), lambda f: rootf(DAD, (0, 0, 3.2))(f) + V((-9.6, -4.0, 0.4)),
                rootf(DAD, (0, 0, 2.8)), rootf(DAD, (0, 0, 2.8)), lens=(28, 28), e="linear", fstop=5.0))
    k = 22; f0 = SF(k); f1 = SE(k); fz = f0 + 10
    run_pose(DAD, f0, fz, CORNER + V((0, 3.0, 0)), CORNER, period=14, arms=40, lean=-4, hop=0.2)
    run_down(DAD, fz, droop=6); ring_state(DAD, fz, "off")
    shot(k, rcam2(CORNER + V((0, 0, 3.6)), -40, 14.0, 2.0, lens=28, push=0.12, slide=0.5, fstop=5.0, t1=CORNER + V((0, 0, 3.0))))
    k = 23; f0 = SF(k); f1 = SE(k)
    freeze(DAD, f0, f1)
    BRD = put(bird("P_Bird23", 1.0, (240, 100, 70)), FAR); sc.frame_set(f0); bpy.context.view_layer.update()
    BRD.location = head_at(DAD, f0) + V((0, 0, 1.5 * DAD["root"].scale.z)); show_only([BRD], [(f0, f1)])
    NP = box("P_Paper", (1.6, 0.3, 1.0), FAR, m_plain("rf_paper", (236, 232, 220), 0.6), r=0.04); sc.frame_set(f0); bpy.context.view_layer.update()
    NP.location = hand_pt(DAD, "L", f0) + V((0, 0, 0.6)); keep_parent(NP, DAD["torso"]); show_only([NP], [(f0, f1)])
    MP = CORNER + V((-1.0, -9.0, 0)); walk_w(MOM, f0, f1, MP, MP + V((0.6, 4.0, 0)), period=18, arms=None)      # arms: posed, no swing keys
    keep(MOM, f0, f1, step=f1 - f0, shoulderR=(-60, 0, 10), elbowR=(-80, 0, 0), shoulderL=(-4, 0, -6), elbowL=(-10, 0, 0))
    MG = put(mug("P_Mug23", 1.0, (240, 90, 80)), FAR); sc.frame_set(f0); bpy.context.view_layer.update(); grip1(MG, MOM, "R", f0, off=(0, 0, 0.2)); show_only([MG], [(f0, f1)])
    shot(k, rcam2(CORNER + V((0, -3.0, 3.4)), -50, 15.0, 1.2, lens=28, push=0.12, slide=0.5, fstop=5.0))

    # ================= 24 NURSERY: the nurse with a magnifier searches the newborn hero's back — nothing =================
    k = 24; f0 = SF(k); f1 = SE(k)
    for w, p in (("baby1", COTS[0]), ("baby2", COTS[2])): sit_at(C[w], f0, p + V((0, 0, 0.2)), A.yaw_to((0.2, -1)), shoulderR=(-40, 0, 20), shoulderL=(-40, 0, -20))
    sit_at(C["babyh"], f0, COTS[1] + V((0, 0, 0.2)), A.yaw_to((0, -1)), shoulderR=(-30, 0, 30), elbowR=(-60, 0, 0), shoulderL=(-30, 0, -30), elbowL=(-60, 0, 0))
    NR = C["nurse"]; NRP = COTS[1] + V((0.6, 3.0, 0)); NRP.z = NU.z
    stand(NR, f0, NRP, A.yaw_to((-0.15, -1)), shoulderR=(-80, 0, 6), elbowR=(-40, 0, 0), shoulderL=(-30, 0, -20), elbowL=(-70, 0, 0))
    MAG = magnifier("P_Mag"); sc.frame_set(f0); bpy.context.view_layer.update(); grip1(MAG, NR, "R", f0, off=(0, 0, 0.3)); show_only([MAG], [(f0, f1)])
    move(NR, f0 + 10, 8, shoulderR=(-70, 0, -4), elbowR=(-50, 0, 0)); react(NR, f0 + 26, "shrug") if f0 + 26 < f1 - 3 else None
    shot(k, rcam2(COTS[1] + V((0, 1.6, 2.2)), -8, 9.5, 2.2, lens=28, push=0.12, slide=0.4, fstop=4.5))
    pop("st_q", head_at(NR, f0 + 14) + V((0.8, 0, 1.6)), f0 + 14, k, size=1.3, hold=18, toward=1.0)

    # ================= 25 the hero cartwheels around frozen dad and shows his clean back =================
    k = 25; f0 = SF(k); f1 = SE(k)
    freeze(DAD, f0, f1)
    HP0 = CORNER + V((-3.6, 3.0, 0)); HP1 = CORNER + V((-3.6, -3.0, 0)); fw25 = f0 + 14
    walk_w(HERO, f0, fw25, HP0, HP1, period=14, arms=24)                 # strolls past frozen dad, stops, turns his back to us: no keyhole
    stand(HERO, fw25, HP1, A.yaw_to((0, -1)), **PZ.full_for(HERO, "relaxed")); hold_pose(HERO, fw25 + 1)
    turn(HERO, fw25 + 2, A.yaw_to((-cdir(-40).x, -cdir(-40).y)), dur=8)
    move(HERO, fw25 + 4, 7, shoulderR=(-150, 30, 0), elbowR=(-100, 0, 0), neck=(0, 30, 0))
    shot(k, rcam2(CORNER + V((-1.6, -1.0, 2.8)), -40, 15.0, 1.4, lens=28, push=0.1, slide=0.6, fstop=5.0))

    # ================= 26-27 TAG: the whole school froze mid-run; the hero tags them anyway (TAG! x3), one tips over =================
    TK = [C[w] for w in ("sk1", "sk2", "sk3", "sk4", "kidA", "kidB", "kidD")]
    TKP = [FD + V((-30.0 + (i % 4) * 5.5, -8.0 + (i // 4) * 6.0 + (i % 2) * 1.6, 0)) for i in range(len(TK))]
    for i, (J, p) in enumerate(zip(TK, TKP)):
        for kk_ in (26, 27):
            run_still(J, SF(kk_), p, 30.0 * i + 10.0, flip=bool(i % 2)); ring_state(J, SF(kk_), "off", flash=False)
    k = 26; f0 = SF(k); f1 = SE(k)
    run_pose(HERO, f0, f1, FD + V((-36.0, -14.0, 0)), FD + V((-27.0, -10.0, 0)), period=10, arms=55, lean=-6, hop=0.35)
    shot(k, rcam2(FD + V((-22.0, -4.0, 3.0)), -24, 20.0, 2.0, lens=26, push=0.08, slide=0.8, fstop=6.0))
    k = 27; f0 = SF(k); f1 = SE(k)
    TAGS = [0, 1, 2]
    for j, ti in enumerate(TAGS):
        ff = f0 + j * 10; p = TKP[ti] + V((-1.4, -1.6, 0))
        if j: run_pose(HERO, ff - 5, ff - 1, pprev, p, period=4, arms=50, lean=-8)      # a 4-frame dash to the next kid (no teleport)
        stand(HERO, ff, p, yaw_to(p, TKP[ti]), shoulderR=(-90, 0, 0), elbowR=(-10, 0, 0)); pprev = p
        move(HERO, ff + 3, 4, shoulderR=(-10, 0, 10), elbowR=(-30, 0, 0))
    r_t = TK[1]["root"]; sc.frame_set(f0 + 14); bpy.context.view_layer.update(); q0 = r_t.rotation_quaternion.copy()
    r_t.keyframe_insert("rotation_quaternion", frame=f0 + 14); r_t.rotation_quaternion = q0 @ A.q(80, 0, 0); r_t.keyframe_insert("rotation_quaternion", frame=f0 + 24)
    A.loc(r_t, f0 + 14, TKP[1]); A.loc(r_t, f0 + 24, TKP[1] + V((0, 0, 0.4)))
    shot(k, rcam2(FD + V((-25.0, -7.0, 3.0)), -30, 15.0, 1.4, lens=28, push=0.08, slide=0.8, fstop=5.6))
    for j, ti in enumerate(TAGS): pop("st_tag", head_at(TK[ti], f0 + j * 10) + V((0, 0, 1.6)), f0 + j * 10 + 2, k, size=1.3, hold=7, toward=1.2)

    # ================= 28 BEDROOM 2:00 a.m.: wide awake, the block tower reaches the ceiling =================
    k = 28; f0 = SF(k); f1 = SE(k)
    stand(HERO, f0, BR + V((0.6, -2.6, 0)), A.yaw_to((0.3, 1)), shoulderR=(-170, 0, 10), elbowR=(-10, 0, 0), shoulderL=(-170, 0, -10), elbowL=(-10, 0, 0))
    HTOP = box("P_TopBlock", (1.0, 1.0, 1.0), FAR, m_plain("rf_toy(240, 70, 80)", (240, 70, 80), 0.35, 0.3), r=0.1)
    sc.frame_set(f0); bpy.context.view_layer.update(); hp_ = (hand_pt(HERO, "R", f0) + hand_pt(HERO, "L", f0)) / 2; HTOP.location = V((hp_.x, hp_.y, max(hp_.z + 0.6, head_at(HERO, f0).z + 1.9))); keep_parent(HTOP, HERO["torso"])   # held high, clear of the head
    show_only([HTOP], [(f0, f1)])
    for o in bpy.data.objects:
        if o.name.startswith("BR_Tower"): o.scale = (1, 1, 1) if o.type != "EMPTY" else o.scale
    TOWER.scale = (1.0, 1.0, 0.85)
    breathe(HERO, f0 + 1, f1)
    shot(k, rcam2(BR + V((1.0, 1.0, 4.4)), -22, 9.6, 0.6, lens=26, push=0.1, slide=0.5, fstop=5.0))

    # ================= 29-32 PARK: laps; lap 3 she climbs the slide; runs down on it; the most sleep since I was born =================
    def on_path(a, r=24.5): return PKX + V((math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r, 0.18))
    def path_run(J, f0_, f1_, a0, a1, period=12, back=False, r=24.5, **kw):
        n = max(2, int(abs(a1 - a0) / 15))
        for i in range(n):
            fa = f0_ + round((f1_ - f0_) * i / n); fb = f0_ + round((f1_ - f0_) * (i + 1) / n)
            run_pose(J, fa, fb, on_path(a0 + (a1 - a0) * i / n, r), on_path(a0 + (a1 - a0) * (i + 1) / n, r), period=period, **kw)
            if back:
                d_ = on_path(a0 + (a1 - a0) * (i + 1) / n) - on_path(a0 + (a1 - a0) * i / n)
                J["root"].rotation_quaternion = A.q(0, 0, A.yaw_to((-d_.x, -d_.y))); J["root"].keyframe_insert("rotation_quaternion", frame=fa)
    k = 29; f0 = SF(k); f1 = SE(k)
    path_run(MOM, f0, f1, -110, -70, period=14, arms=40, lean=-4, hop=0.2); ring_state(MOM, f0, "on", flash=False)
    path_run(HERO, f0, f1, -100, -60, period=10, r=21.5, arms=55, lean=-6, hop=0.35)         # runs ahead of her (forwards)
    shot(k, fly(lambda f: rootf(MOM, (0, 0, 3.0))(f) + V((0, -13.0, 0.6)) + V((-6, 0, 0)), lambda f: rootf(MOM, (0, 0, 3.0))(f) + V((2, -12.0, 0.6)),
                rootf(MOM, (2.0, 0, 2.6)), rootf(MOM, (2.0, 0, 2.6)), lens=(28, 28), e="linear", fstop=5.0))
    k = 30; f0 = SF(k); f1 = SE(k)
    LADB = SLP + V((0, 2.4, -6.0)); LADT = SLP + V((0, 1.4, -0.4))
    stand(MOM, f0, LADB + V((0, 0, 1.0)), A.yaw_to((0, -1)), shoulderR=(-150, 0, 8), elbowR=(-30, 0, 0), shoulderL=(-120, 0, -8), elbowL=(-30, 0, 0),
          hipR=(-60, 0, 0), kneeR=(80, 0, 0))
    for i, ff in enumerate(range(f0 + 1, f1, 6)):
        A.loc(MOM["root"], ff, LADB + V((0, 0, 1.0 + i * 0.85)), "BEZIER")
        A.pose(MOM, ff, hipR=(-60 if i % 2 == 0 else 0, 0, 0), kneeR=(80 if i % 2 == 0 else 10, 0, 0), hipL=(0 if i % 2 == 0 else -60, 0, 0), kneeL=(10 if i % 2 == 0 else 80, 0, 0),
               shoulderR=(-150 if i % 2 else -120, 0, 8), shoulderL=(-120 if i % 2 else -150, 0, -8))
    stand(HERO, f0, SLP + V((0, 0, 0.2)), A.yaw_to((0.4, 1)), **PZ.full_for(HERO, "wave"))
    shot(k, rcam2(SLP + V((0, 2.0, -2.0)), 35, 14.0, 0.6, lens=28, push=0.1, slide=-0.5, fstop=5.0))
    k = 31; f0 = SF(k); f1 = SE(k)
    CH = SLP + V((1.7 + SLL * math.cos(SLA) * 0.5, 0, -0.1 - SLL * math.sin(SLA) * 0.5 + 0.2))
    slope_sit(MOM, f0, CH, A.yaw_to((1, 0)), math.degrees(SLA), shoulderR=(-30, 0, 20), shoulderL=(-30, 0, -20))
    run_down(MOM, f0 + 4, droop=6); ring_state(MOM, f0 + 4, "off")
    HBP = SLP + V((1.7 + SLL * math.cos(SLA) + 2.0, -1.0, -6.0))
    stand(HERO, f0, HBP, A.yaw_to((-1, 0.2)), **PZ.full_for(HERO, "relaxed")); react(HERO, f0 + 10, "shrug")
    shot(k, rcam2(CH + V((1.0, 0, -0.6)), -55, 14.0, 0.6, lens=28, push=0.1, slide=0.5, fstop=5.0))
    k = 32; f0 = SF(k); f1 = SE(k)
    slope_sit(MOM, f0, CH, A.yaw_to((1, 0)), math.degrees(SLA), shoulderR=(-30, 0, 20), shoulderL=(-30, 0, -20)); run_down(MOM, f0, droop=6)
    ring_state(MOM, f0, "off", flash=False)
    BRD2 = put(bird("P_Bird32", 1.0, (90, 150, 240)), FAR); sc.frame_set(f0); bpy.context.view_layer.update()
    BRD2.location = head_at(MOM, f0) + V((0, 0, 1.75 * MOM["root"].scale.z)); show_only([BRD2], [(f0, f1)])
    QK = [C["kidA"], C["kidB"], C["nkid"]]
    for i, J in enumerate(QK):
        p = SLP + V((-0.4 - i * 0.2, -0.6 + i * 0.9, 0.2)) if i == 0 else LADB + V((0, 0.8 + i * 1.6, 0))
        stand(J, f0, p, A.yaw_to((1, 0)) if i == 0 else A.yaw_to((0, -1)), **PZ.full_for(J, ("arms_crossed", "hands_hips", "relaxed")[i]))
        ring_state(J, f0, "on", flash=False)
    shot(k, rcam2(CH + V((-1.0, 0, 0.6)), 70, 12.0, 1.2, lens=28, push=0.12, slide=0.4, fstop=4.5))
    pop("st_zz", head_at(MOM, f0) + V((1.0, 0, 1.4)), f0 + 4, k, size=1.2, hold=40, toward=1.0)

    # ================= 33-34 dad winds her twice a day (pull-cord), so she can keep up =================
    k = 33; f0 = SF(k); f1 = SE(k)
    MP33 = V((-2.0, 3.0, 0)); stand(MOM, f0, MP33, A.yaw_to((0.3, -1)), **PZ.full_for(MOM, "relaxed")); run_down(MOM, f0, droop=6)
    ring_state(MOM, f0, "off", flash=False)
    K33 = key_in(wkey("P_Key33", s=1.0), MOM, f0, f1)
    wind_stance(DAD, MOM, f0, spread=10)
    for j in range(2):                                                  # two big lawnmower pulls
        ff = f0 + 3 + j * 14
        move(DAD, ff, 4, shoulderR=(-40, 0, 30), elbowR=(-100, 0, 0)); move(DAD, ff + 5, 4, shoulderR=(-90, 0, 10), elbowR=(-20, 0, 0))
        key_spin(K33, ff + 5, 360, dur=5)
    ring_state(MOM, f0 + 30, "on"); switch_on(MOM, f0 + 31, "fist_pump", hop=0.3)
    MGM = put(mug("P_Mug33", 1.0, (250, 250, 240)), FAR); sc.frame_set(f0); bpy.context.view_layer.update(); grip1(MGM, MOM, "L", f0, off=(0, 0, 0.2)); show_only([MGM], [(f0, f1)])
    t33 = (head_at(MOM, f0) + head_at(DAD, f0)) / 2 + V((0, 0, -1.2))
    shot(k, rcam2(t33, -70, 12.5, 0.6, lens=28, push=0.1, slide=0.5, fstop=5.0))
    k = 34; f0 = SF(k); f1 = SE(k)
    R0 = ST + V((9.9, 40.0, 0.18)); R1 = ST + V((9.9, 26.0, 0.18))
    run_pose(HERO, f0, f1, R0 + V((0, -5.0, 0)), R1 + V((0, -5.0, 0)), period=10, arms=55, lean=-6, hop=0.35)
    wipe_keys(MOM, f0, f1)                                           # shot 33's switch-on hop keys spilled into this shot (she vanished)
    run_pose(MOM, f0, f1, R0, R1, period=10, arms=55, lean=-6, hop=0.35); ring_state(MOM, f0, "on", flash=False)
    shot(k, rcam2(ST + V((9.9, 31.0, 3.0)), -62, 17.0, 0.6, lens=26, push=0.06, slide=0.6, fstop=6.0, t1=ST + V((9.9, 27.0, 3.0))))
    tick("rf2 keys A (19-34)")
