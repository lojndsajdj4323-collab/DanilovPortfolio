# ================================================================== PARK blend "pk": the football field (FD) with a scoreboard, the school yard (SY),
# the park path loop with the playground slide (PG).
FD = V((0.0, 0.0, 0.0))            # pitch 70 x 40 along X; scoreboard north (+Y) facing -Y
SY = V((220.0, 0.0, 0.0))          # school front (faces -Y) + the paved yard in front of it
PG = V((440.0, 0.0, 0.0))          # park: a path ring (r 16) around a lawn, the slide on its north side


def field():
    P = lambda x, y, z=0.0: FD + V((x, y, z))
    wl = M("pitch_line", (250, 250, 250), 0.6)
    rbox("FD_Pitch", (74, 44, 0.1), P(0, 0, 0.0), M("pitch_grass", (80, 176, 70), 0.9), r=0)
    for i in range(9): rbox("FD_Stripe", (74 / 9 * 0.5, 44, 0.02), P(-37 + 74 / 9 * (i + 0.25), 0, 0.06), M("pitch_grass2", (96, 190, 84), 0.9), r=0)
    for x, w, d in ((0, 70, 0.4), (0, 0.4, 40)): pass
    rbox("FD_LineN", (70, 0.4, 0.03), P(0, 20, 0.08), wl, r=0); rbox("FD_LineS", (70, 0.4, 0.03), P(0, -20, 0.08), wl, r=0)
    rbox("FD_LineW", (0.4, 40, 0.03), P(-35, 0, 0.08), wl, r=0); rbox("FD_LineE", (0.4, 40, 0.03), P(35, 0, 0.08), wl, r=0)
    rbox("FD_LineM", (0.4, 40, 0.03), P(0, 0, 0.08), wl, r=0)
    bpy.ops.mesh.primitive_torus_add(major_radius=7.0, minor_radius=0.2, location=P(0, 0, 0.06)); t = bpy.context.object; t.name = "FD_Circle"; t.scale.z = 0.15
    t.data.materials.append(wl)
    gm = S12.gloss("goal_white", (250, 250, 250), 0.3, 0.2)
    for sx in (-1, 1):
        x = sx * 35.5
        for y in (-5, 5): SL._cyl("FD_GoalPost", P(x, y, 3.6), 0.25, 7.2, gm, v=12)
        rbox("FD_GoalBar", (0.5, 10.5, 0.5), P(x, 0, 7.2), gm, r=0.1)
        rbox("FD_Net", (3.0, 10.0, 7.0), P(x + sx * 1.6, 0, 3.6), K.glass("goal_net", (240, 240, 250), 0.25), r=0.1)
    # scoreboard on two posts behind the north line
    pm = S12.gloss("sb_post", (60, 64, 76), 0.4, 0.2)
    for x in (-5.0, 5.0): rbox("FD_SBPost", (0.7, 0.7, 12), P(x, 27, 6), pm, r=0.1)
    rbox("FD_SBBox", (15.0, 1.2, 8.6), P(0, 27.4, 15.2), pm, r=0.2)
    K.img_plane("FD_Score", IMG("scoreboard"), 14.0, 7.6, P(0, 26.75, 15.2), emit=1.1)
    # bleachers south-east + a bench
    bm = S12.gloss("bleacher", (90, 150, 230), 0.4, 0.2)
    for k_ in range(4): rbox("FD_Bleach", (30, 2.4, 0.8), P(-6, 28 + k_ * 2.4, 0.8 + k_ * 1.4), bm, r=0.1)
    rbox("FD_Bench", (10, 1.6, 1.6), P(-20, -26, 0.8), S12.gloss("bench_red", (230, 70, 60), 0.4, 0.2), r=0.15)


def slide(name, at, rz=0.0):
    """Playground slide: a ladder tower (platform at z 7) on the north end, the chute goes down to -Y (before rz) to z 1."""
    L_ = V(at); root = empty(name, L_); root.rotation_mode = "XYZ"
    fr = S12.gloss("slide_frame", (60, 150, 240), 0.35, 0.3); ch = S12.gloss("slide_chute", (255, 190, 40), 0.25, 0.5)
    objs = []
    for sx in (-1.6, 1.6):
        for sy in (3.4, 6.6): objs.append(rbox(name + "_Leg", (0.4, 0.4, 7.4), L_ + V((sx, sy, 3.7)), fr, r=0.1))
    objs.append(rbox(name + "_Deck", (3.8, 3.8, 0.4), L_ + V((0, 5.0, 7.0)), fr, r=0.1))
    for sx in (-1.6, 1.6): objs.append(rbox(name + "_Rail", (0.25, 3.6, 2.2), L_ + V((sx, 5.0, 8.2)), fr, r=0.08))
    for k_ in range(6): objs.append(rbox(name + "_Rung", (3.0, 0.25, 0.25), L_ + V((0, 6.7, 1.0 + k_ * 1.1)), fr, r=0.05))
    # chute: from the deck edge (y 3.1, z 7) down to (y -6, z 1): a tilted box + side rails
    ang = math.atan2(6.0, 9.1); Lc = math.hypot(6.0, 9.1)
    c = L_ + V((0, (3.1 - 6.0) / 2, (7.0 + 1.0) / 2))
    o = rbox(name + "_Chute", (3.0, Lc, 0.3), c, ch, r=0.08); o.rotation_euler = (-ang, 0, 0); objs.append(o)
    for sx in (-1.45, 1.45):
        o = rbox(name + "_Side", (0.3, Lc, 0.9), c + V((sx, 0, 0.45)), ch, r=0.1); o.rotation_euler = (-ang, 0, 0); objs.append(o)
    objs.append(rbox(name + "_Lip", (3.0, 1.6, 0.3), L_ + V((0, -6.6, 0.95)), ch, r=0.08))
    for o in objs: keep_parent(o, root)
    root.rotation_euler = (0, 0, math.radians(rz))
    return dict(root=root, slope=ang, top=L_ + V((0, 3.1, 7.15)), bottom=L_ + V((0, -6.0, 1.15)))


def park_area():
    P = lambda x, y, z=0.0: PG + V((x, y, z))
    pm = M("conc_path", (214, 204, 182), 0.85)
    bpy.ops.mesh.primitive_torus_add(major_radius=18.0, minor_radius=2.4, major_segments=72, location=P(0, 0, 0.0)); t = bpy.context.object
    t.name = "PG_Path"; t.scale.z = 0.04; t.data.materials.append(pm)
    rbox("PG_Sand", (16, 14, 0.12), P(0, 34, 0.0), M("sand_pit", (236, 214, 160), 0.9), r=0.5)
    SLD = slide("PG_Slide", P(0, 36, 0.06), rz=0)
    trees = [B.tree_proto("round"), B.tree_proto("pine")]; bush = B.bush_proto()
    for o in trees + [bush]: o.hide_render = True; o.hide_viewport = True
    r = random.Random(3)
    for i in range(14):
        a = i / 14 * 2 * math.pi; rr = r.uniform(26, 40)
        if abs(math.degrees(a) - 90) < 30: continue
        B.place(trees[i % 2], P(math.cos(a) * rr, math.sin(a) * rr), rz=r.uniform(0, 6), s=r.uniform(1.1, 1.5))
    for i in range(10):
        a = r.uniform(0, 2 * math.pi); B.place(bush, P(math.cos(a) * 11, math.sin(a) * 11), rz=r.uniform(0, 6), s=r.uniform(0.8, 1.2))
    wood = M("plank_bench", (176, 118, 70), 0.6)
    for x in (-9, 9): rbox("PG_Bench", (5.4, 1.5, 0.28), P(x, -22.5, 1.5), wood, r=0.08)
    return SLD


def school_area():
    D = S8.school_yard(SY)
    for o in bpy.data.objects:
        if o.name.startswith("SY_Sign"): o.hide_render = True
    K.img_plane("SY_Sign2", IMG("sign_school"), 10, 2.6, SY + V((0, 10.9, 17.5)), emit=0.3)
    # hopscotch + a basketball hoop on the yard
    for i in range(5): rbox("SY_Hop", (2.2, 2.2, 0.03), SY + V((-14, -6 - i * 2.6, 0.1)), M("chalk_y", (250, 230, 120), 0.7), r=0.05)
    return D


if LOC == "pk":
    dummy()
    rbox("PK_Lawn", (2600, 2600, 1), V((0, 0, -0.5)), M("lawn", (96, 178, 74), 0.9), r=0)
    field(); SCH = school_area(); SLD = park_area()
    trees = [B.tree_proto("round"), B.tree_proto("pine")]
    for o in trees: o.hide_render = True; o.hide_viewport = True
    B.surroundings(V((220, 0, 0)), r0=380, r1=1300, n_trees=120, seed=7, protos=trees); PL.clouds(V((220, 900, 0)))
    tick("park sets")
    coach = char2("coach"); PLY = [char2(f"pl{i}") for i in range(1, 7)]
    hero = char2("hero"); mom = char2("mom"); SK = [char2(f"sk{i}") for i in range(1, 9)]
    for J in [coach, mom] + PLY + SK: keyhole(J, "KH_" + J["root"].name)
    away([coach, hero, mom] + PLY + SK, 1)
    WATCH = empty("P_Watch", FAR)
    keep_parent(SL._cyl("P_WatchB", FAR + V((0, 0, 0)), 0.32, 0.14, S12.gloss("watch_body", (240, 60, 60), 0.3, 0.3), rot=(math.radians(90), 0, 0), v=20), WATCH)
    keep_parent(SL._cyl("P_WatchF", FAR + V((0, -0.08, 0)), 0.25, 0.02, M("watch_face", (250, 250, 250), 0.4), rot=(math.radians(90), 0, 0), v=20), WATCH)
    tick("park cast")

    # ---- 11 "Coach winds the whole football team with one," the line of players, the coach at the first one; slide along the line
    k = 13; f0 = SF(k); f1 = SE(k)
    LX = [-13.0 + i * 5.0 for i in range(6)]; LY = -4.0; yawS = 0.0                     # players face -Y (the camera side)
    PZN = ["relaxed", "bored", "tired", "bored", "arms_crossed", "tired"]
    for J, x, pn in zip(PLY, LX, PZN):
        stand(J, f0, V((x, LY, 0)), yawS + random.Random(int(x * 10)).uniform(-10, 10), **PZ.full_for(J, pn)); breathe(J, f0 + 1, f1)
    K11 = key_in(wkey("P_Key11"), PLY[0], f0, SE(14))
    wind_stance(coach, PLY[0], f0, one="R")
    crank(K11, PLY[0], f0 + 2, n=(f1 - f0 - 4) // 8, gap=8, Wd=coach, jolt=0.06)
    shot(k, fly(V((LX[0] - 2.0, LY - 11.0, 4.6)), V((LX[-1] + 1.0, LY - 11.5, 4.6)), V((LX[0] + 1.0, LY, 3.4)), V((LX[-1] - 1.0, LY, 3.4)),
                lens=(26, 26), e="inout", fstop=6.0))

    # ---- 12 "so our games start at halftime." the coach, exhausted, winds the last player; the scoreboard HALF TIME behind
    k = 14; f0 = SF(k); f1 = SE(k)
    for J, x, pn in zip(PLY, LX, ["proud", "relaxed", "hands_hips", "relaxed", "proud", "tired"]):
        stand(J, f0, V((x, LY, 0)), yawS, **PZ.full_for(J, pn))
    K12 = key_in(wkey("P_Key12"), PLY[-1], f0, f1)
    wind_stance(coach, PLY[-1], f0, one="R")
    crank(K12, PLY[-1], f0 + 2, n=4, gap=9, Wd=coach, jolt=0.04)
    hc12 = head_at(coach, f0)
    shot(k, fly(hc12 + V((5.0, -8.0, -0.6)), hc12 + V((3.4, -9.6, 1.4)), hc12 + V((-1.0, 0, -0.6)), V((0, 26.0, 13.0)), lens=(26, 24), e="inout", fstop=7.0))

    # ---- 13 "But one minute of running" a player sprints across the field (tracked from the side)
    k = 19; f0 = SF(k); f1 = SE(k)
    away([coach] + PLY[:2] + PLY[3:], f0)
    R0 = V((-14.0, 2.0, 0)); R1 = V((4.0, 2.0, 0))
    run_pose(PLY[2], f0, f1 + 6, R0, R1 + V((2.4, 0, 0)), period=10)
    shot(k, track(PLY[2], (1.5, -8.0, -0.8), 26, tz=-1.0, fstop=5.6, lead=(1.4, 0, 0)))

    # ---- 14 "burns a whole hour." he freezes mid-stride; the coach checks his stopwatch and facepalms
    k = 20; f0 = SF(k); f1 = SE(k); fz = f0 + 3
    run_down(PLY[2], fz, droop=10)
    stand(coach, f0, V((12.0, -4.0, 0)), A.yaw_to((-1, 0.3)), shoulderL=(-70, 0, -30), elbowL=(-90, 0, 0), neck=(18, 0, 10))
    sc.frame_set(f0); bpy.context.view_layer.update(); grip1(WATCH, coach, "L", f0, off=(0, 0, 0.1)); show_only([WATCH], [(f0, f1)])
    react(coach, f0 + 12, "facepalm")
    hp14 = head_at(PLY[2], fz)
    mid14 = (hp14 + head_at(coach, f0)) / 2
    shot(k, fly(mid14 + V((-1.0, -15.0, 1.0)), mid14 + V((-1.0, -13.6, 0.9)), mid14 + V((0, 0, -1.2)), mid14 + V((0, 0, -1.2)), lens=(24, 25), e="inout", fstop=7.0,
                hits=(fz,), hit_amp=0.05))
    tick("pk keys 11-14")


def slide_sit(J, f, SLD, u, **arms):
    """J sits on the chute at fraction u (0 top .. 1 bottom), facing down the slide, legs straight along it, body tilted with the slope."""
    p = SLD["top"].lerp(SLD["bottom"], u); s = J["root"].scale.z; lh = J["B"]["leg"][1] * s
    ang = math.degrees(SLD["slope"])
    tp(J, f, p + V((0, 0, 0.15 - lh * 0.15)), 0.0, extra=A.q(-ang, 0, 0)); hold_pose(J, f - 1)
    A.pose(J, f, **dict(dict(hipR=(-90, 0, 0), hipL=(-90, 0, 0), kneeR=(0, 0, 0), kneeL=(0, 0, 0)), **arms))


if LOC == "pk":
    # ---- 20 "In tag, the whole school ran down," the school yard: 8 kids frozen mid-run; crane up from one of them
    k = 26; f0 = SF(k); f1 = SE(k)
    SPOTS = [(-12, -8, 40), (-6, -16, -20), (0, -6, 160), (6, -14, 70), (12, -9, -120), (-9, -24, 10), (9, -22, -60), (2, -28, 120)]
    for i, (J, (x, y, yw)) in enumerate(zip(SK, SPOTS)):
        run_still(J, f0, SY + V((x, y, 0)), yw, flip=bool(i % 2)); freeze(J, f0, SE(27))
    sc.frame_set(f0); h20 = head_at(SK[2], f0)
    shot(k, fly(h20 + V((2.4, -6.0, -0.4)), SY + V((4.0, -46.0, 20.0)), h20 + V((0, 0, -0.6)), SY + V((0, -14.0, 1.0)), lens=(26, 24), e="inout", fstop=7.0))

    # ---- 21 "and I tag them anyway." the hero runs through them tapping one, two, three; sly grin; side tracking
    k = 27; f0 = SF(k); f1 = SE(k)
    H0 = SY + V((-16.0, -11.5, 0)); H1 = SY + V((14.0, -11.5, 0))
    run_pose(hero, f0, f1, H0, H1, period=10)
    for i, ff in enumerate((f0 + 6, f0 + 15, f0 + 24)):
        A.pose(hero, ff, shoulderR=(-90, 0, 0), elbowR=(0, 0, 0)); A.pose(hero, ff + 3, shoulderR=(30, 0, 0), elbowR=(-30, 0, 0))
    shot(k, track(hero, (0.0, -9.0, -0.6), 26, tz=-1.0, fstop=6.0, lead=(1.0, 0, 0)))

    # ---- 23 "Mom tried to tire me out with laps around the park." mom jogs, determined; the hero runs backwards in front, waving
    k = 29; f0 = SF(k); f1 = SE(k)
    def ring(a, r=18.0): return PG + V((math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r, 0))
    for i in range(6):
        a0, a1 = -150 + i * 9, -150 + (i + 1) * 9
        fa = f0 + round((f1 - f0 + 4) * i / 6); fb = f0 + round((f1 - f0 + 4) * (i + 1) / 6)
        run_pose(mom, fa, fb, ring(a0), ring(a1), period=16, arms=40, lean=-10, hop=0.2)
        run_pose(hero, fa, fb, ring(a0 + 12), ring(a1 + 12), period=12, arms=20, lean=6, hop=0.25)
    for ff in range(f0, f1 + 5, 4):                                      # the hero runs BACKWARDS: he faces mom
        sc.frame_set(ff); bpy.context.view_layer.update()
        d = mom["root"].matrix_world.translation - hero["root"].matrix_world.translation
        hero["root"].rotation_quaternion = A.q(0, 0, A.yaw_to((d.x, d.y))); hero["root"].keyframe_insert("rotation_quaternion", frame=ff)
    PZ.wave(hero, f0 + 4, f1)
    shot(k, fly(lambda f: head_at(mom, f) + V((8.0, -6.0, 0.4)), lambda f: head_at(mom, f) + V((7.0, -5.0, 0.4)),
                lambda f: (head_at(mom, f) + head_at(hero, f)) / 2 + V((0, 0, -1.0)), lambda f: (head_at(mom, f) + head_at(hero, f)) / 2 + V((0, 0, -1.0)),
                lens=(26, 26), e="linear", fstop=6.0))

    # ---- 24 "On lap three, she ran down on the slide." mom frozen halfway down the slide, arms up; the hero at the bottom shrugs
    k = 30; f0 = SF(k); f1 = SE(k)
    slide_sit(mom, f0, SLD, 0.5, shoulderR=(0, 140, 0), elbowR=(-20, 0, 0), shoulderL=(0, -140, 0), elbowL=(-20, 0, 0), neck=(10, 0, 0))
    freeze(mom, f0, SE(31))
    stand(hero, f0, SLD["bottom"] + V((2.6, -4.0, -1.15)), A.yaw_to((-0.3, -1)), **PZ.full_for(hero, "relaxed"))
    react(hero, f0 + 14, "shrug")
    cm = SLD["top"].lerp(SLD["bottom"], 0.5)
    shot(k, fly(cm + V((14.0, -14.0, 3.0)), cm + V((10.0, -10.0, 1.6)), cm + V((0, -2.0, -1.4)), cm + V((0, -1.0, -0.6)), lens=(24, 26), e="inout", fstop=6.0))

    # ---- 25 "That was the most sleep she's had since I was born." mom on the slide, a blissful sleeping smile; a leaf lands on her hair
    k = 31; f0 = SF(k); f1 = SE(k)
    LEAF = rbox("P_Leaf", (0.5, 0.36, 0.04), FAR, S12.gloss("leaf_y", (240, 170, 50), 0.6, 0.0), r=0.08); LEAF.rotation_mode = "XYZ"
    hm25 = head_at(mom, f0)
    for ff, p, rz in ((f0, hm25 + V((1.4, -0.4, 4.0)), 0), (f0 + 16, hm25 + V((-0.6, -0.2, 2.6)), 120), (f0 + 32, hm25 + V((0.7, 0.0, 1.6)), 240),
                      (f0 + 46, hm25 + V((0.1, 0.1, 0.95)), 330), (f1, hm25 + V((0.1, 0.1, 0.92)), 340)):
        LEAF.location = p; LEAF.keyframe_insert("location", frame=ff); LEAF.rotation_euler = (math.radians(20), 0, math.radians(rz)); LEAF.keyframe_insert("rotation_euler", frame=ff)
    show_only([LEAF], [(f0, f1)])
    shot(k, talk(mom, f0, az=-10, d=5.6, h=0.6, push=0.8, lens=(30, 32), tz=-0.4, fstop=4.0))
    tick("pk keys 20-25")
