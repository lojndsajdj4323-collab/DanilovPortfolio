# ================================================================== REF1 gag format, part 3: shots 35-89 (the man in gold .. the 2 a.m. ending)
# Old builders from a_town (town_square, river_bridge, station_rooms, gold_truck, chain_key, ...) re-used at new places; their materials
# are re-skinned with the textured REF1 library after building.
SQ = V((1200.0, 0.0, 0.0)); RV = V((1200.0, 320.0, 0.0)); PS = V((1600.0, -300.0, 0.0)); PI = V((1700.0, -300.0, 0.0))
RESKIN = {"square_pave": lambda: m_concrete("rf_pavers", (222, 208, 186), 2.2), "square_ring": lambda: m_brick("rf_ringbrick", (186, 110, 84)),
          "fountain_stone": lambda: m_concrete("rf_stone", (226, 222, 230), 1.6), "tower_wall": lambda: m_brick("rf_towerbrick", (190, 120, 90)),
          "bridge_deck": lambda: m_concrete("rf_bridge", (196, 192, 184), 3.0), "road_asphalt": lambda: m_asphalt(), "quay_stone": lambda: m_brick("rf_quay", (150, 146, 140)),
          "plank_floor_PS": lambda: m_planks("rf_floor_ps", (150, 120, 96), 0.6, 4.0), "plank_floor_PSx": lambda: m_planks("rf_floor_ps", (150, 120, 96), 0.6, 4.0),
          "PS_wall": lambda: m_paint("rf_wall_ps", (176, 200, 232)), "plank_floor_PI": lambda: m_concrete("rf_floor_pi", (150, 150, 158), 3.0),
          "plank_floor_PIx": lambda: m_concrete("rf_floor_pi", (150, 150, 158), 3.0), "PI_wall": lambda: m_paint("rf_wall_pi", (206, 206, 196)),
          "ps_desk": lambda: m_wood("rf_wood_dk", (96, 60, 34)), "plank_bench": lambda: m_wood("rf_wood_mid", (150, 98, 56))}


def reskin(prefixes):
    n = 0
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.name.startswith(prefixes): continue
        for i, m in enumerate(o.data.materials):
            if m is None: continue
            base = m.name.split(".")[0]
            if base in RESKIN: o.data.materials[i] = RESKIN[base](); n += 1
    return n


def chase_ring(a, r=8.6, z=0.08): return SQ + V((math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r, z))


def ring_run2(J, f0, f1, a0, a1, period=10, r=8.6, **kw):
    n = max(2, int(abs(a1 - a0) / 15))
    for i in range(n):
        fa = f0 + round((f1 - f0) * i / n); fb = f0 + round((f1 - f0) * (i + 1) / n)
        run_pose(J, fa, fb, chase_ring(a0 + (a1 - a0) * i / n, r), chase_ring(a0 + (a1 - a0) * (i + 1) / n, r), period=period, **kw)


def clear_area(p, r):
    """Removes set dressing (planters, placed trees, benches) whose centre is within r of p (xy) — space for staged action."""
    n = 0
    for o in list(bpy.data.objects):
        if o.type != "MESH" or not o.name.startswith(("SQ_Planter", "SQ_Bench", "tree", "Tree")) and not o.name.endswith("_c"): continue
        q = o.matrix_world.translation
        if (V((q.x, q.y, 0)) - V((p.x, p.y, 0))).length < r: bpy.data.objects.remove(o, do_unlink=True); n += 1
    print("CLEAR_AREA", n)


def desk_legs(name, at, size, mat, front=True):
    """A desk/table with a top, legs (or side panels + a modesty board): people sit and stand behind it, never inside a solid block."""
    w, d, h = size; p = V(at)
    box(name + "_Top", (w, d, 0.3), p + V((0, 0, h - 0.15)), mat, r=0.06)
    if front:
        for sx in (-1, 1): box(name + "_Side", (0.3, d - 0.2, h - 0.3), p + V((sx * (w / 2 - 0.3), 0, (h - 0.3) / 2)), mat, r=0.04)
        box(name + "_Modesty", (w - 0.6, 0.2, (h - 0.3) * 0.6), p + V((0, -d / 2 + 0.3, h - 0.3 - (h - 0.3) * 0.3)), mat, r=0.03)
        box(name + "_Drawer", (2.2, d - 0.6, 0.6), p + V((w / 2 - 1.6, 0, h - 0.65)), mat, r=0.03)
    else:
        for sx in (-1, 1):
            for sy in (-1, 1): box(name + "_Leg", (0.3, 0.3, h - 0.3), p + V((sx * (w / 2 - 0.4), sy * (d / 2 - 0.4), (h - 0.3) / 2)), mat, r=0.04)


def door_unit(name, at, face=-1):
    """(layers >= 0.04 apart: no z-fight flicker) A real door: white casing, a panelled blue door with a small window, a knob and a kick plate (face = -1: front toward -Y)."""
    p = V(at); tr = m_trim(); dm = m_plain("rf_ps_door", (40, 70, 140), 0.35, 0.3); y0 = p.y + face * 0.05
    for sx in (-1, 1): box(name + "_Jamb", (0.45, 0.5, 8.0), V((p.x + sx * 2.35, p.y, 4.0)), tr, r=0.04)
    box(name + "_Head", (5.2, 0.5, 0.5), V((p.x, p.y, 8.2)), tr, r=0.04)
    box(name + "_Leaf", (4.2, 0.3, 7.8), V((p.x, p.y + face * 0.1, 3.9)), dm, r=0.05)
    for z_ in (2.0,): box(name + "_Panel", (3.0, 0.1, 2.6), V((p.x, y0 + face * 0.25, z_ + 0.4)), m_plain("rf_ps_door2", (30, 56, 120), 0.35, 0.3), r=0.08)
    box(name + "_Win", (2.4, 0.1, 1.8), V((p.x, y0 + face * 0.27, 6.0)), m_glass_view(), r=0.05)
    box(name + "_WinF", (2.7, 0.08, 2.1), V((p.x, y0 + face * 0.22, 6.0)), tr, r=0.04)
    box(name + "_Kick", (4.0, 0.08, 0.6), V((p.x, y0 + face * 0.25, 0.35)), m_plain("rf_steel", (200, 204, 210), 0.25, 0.3, 0.5), r=0.02)
    ball(name + "_Knob", V((p.x + 1.5, y0 + face * 0.45, 3.8)), 0.22, brass_m(), seg=10)


def sit_down(J, fa, fb, seat, yaw, **arms):
    """Sits down from standing between fa and fb: root glides down/back while hips and knees bend (smooth, no snap)."""
    r = J["root"]; hold_pose(J, fa); sc.frame_set(fa)
    r.keyframe_insert("location", frame=fa); r.keyframe_insert("rotation_quaternion", frame=fa); key_interp(r, fa, "BEZIER")
    s = r.scale.x; lh = J["B"]["leg"][1] * s; p = V(seat) - V((0, 0, lh))
    A.loc(r, fb, p, "BEZIER"); r.rotation_quaternion = A.q(0, 0, yaw); r.keyframe_insert("rotation_quaternion", frame=fb); key_interp(r, fb, "BEZIER")
    A.pose(J, fb, **dict(dict(hipR=(-90, 0, 0), hipL=(-90, 0, 0), kneeR=(90, 0, 0), kneeL=(90, 0, 0)), **arms))


LUNGE_RUN = dict(hipR=(-50, 0, 0), kneeR=(30, 0, 0), hipL=(30, 0, 0), kneeL=(60, 0, 0), shoulderR=(-60, 0, 0), elbowR=(-20, 0, 0), shoulderL=(40, 0, 0), elbowL=(-30, 0, 0))


if LOC == "rf":
    for w in ("gold", "goldsh", "mayor", "chief", "cop", "fire1", "fire2"):
        C[w] = char2(w); keyhole(C[w], "KH_" + C[w]["root"].name); ring_state(C[w], 0, "on", flash=False)
    GOLD = C["gold"]; GSH = C["goldsh"]; CHIEF = C["chief"]; COP = C["cop"]; MAYOR = C["mayor"]
    CHK = chain_key(GOLD, "P_Chain"); CHK2 = chain_key(GSH, "P_Chain2")
    away([C[w] for w in ("gold", "goldsh", "mayor", "chief", "cop", "fire1", "fire2")], 1)
    box("SQ_Ground", (760, 760, 0.4), SQ + V((0, 150, -0.32)), m_grass("rf_grass_sq"), r=0)
    TWR, POL_DOOR, HALL_DOOR = town_square(); river_bridge(); ROOMS = station_rooms()
    for o in bpy.data.objects:
        if o.name.startswith("PS_Monitor"): o.scale = (0.0001, 0.0001, 0.0001)            # it hid the frozen chief
    print("RESKIN", reskin(("SQ_", "RV_", "PS_", "PI_")))
    clear_area(SQ + V((11.0, -19.0, 0)), 4.5)                                  # the planter tree stood where the truck parks (gold man was inside it)
    for nm in ("PS_Desk", "PI_Table", "PS_DoorIn", "PS_DoorFr"):
        o = bpy.data.objects.get(nm)
        if o: bpy.data.objects.remove(o, do_unlink=True)
    desk_legs("PS_Desk2", PS + V((0, 4.0, 0)), (8.0, 3.6, 3.0), m_wood("rf_wood_dk", (96, 60, 34)), front=True)
    desk_legs("PI_Table2", PI + V((0, 1.0, 0)), (7.0, 4.0, 2.6), m_plain("rf_pi_table", (120, 126, 140), 0.3, 0.3, 0.4), front=False)
    door_unit("PS_Door", PS + V((-11.0, 10.8, 0)), -1)
    TRK = gold_truck("P_Truck"); TRK["root"].location = FAR
    CROWD = [C[w] for w in ("karen", "oldman", "spinner", "mom2", "mom3", "mom4", "nmom", "boy", "kidA", "kidB", "kidD", "nkid")]
    TRK_AT = SQ + V((15.0, -14.0, 0.0)); TRK_YAW = 180.0; SIDE_X = TRK_AT.x - 4.4
    DONUT = put(donut("P_Donut"), FAR)
    CHAIR = S11.chair("PS_Chair", 1.0, (60, 70, 90)); CHAIR.location = PS + V((0, 6.8, 0)); CHAIR.rotation_euler = (0, 0, 0)          # back behind the sitter
    CHAIR2 = S11.chair("PI_Chair", 1.0, (90, 90, 100)); CHAIR2.location = PI + V((0, 4.8, 0)); CHAIR2.rotation_euler = (0, 0, 0)
    CHIEF_SEAT = PS + V((0, 6.6, 2.2)); MAN_SEAT = PI + V((0, 4.6, 2.2))
    HY = -4.0; PORCHM = ST + V((15.8, HY - 2.8, 0.1)); YAW_OUT = A.yaw_to((-0.35, -1))   # mom on the porch side-on: the winder stands on the porch, not in the door
    tick("rf3: square, river, station")

    def truck_at(f, p, yaw=TRK_YAW, interp="CONSTANT"):
        r = TRK["root"]; r.location = V(p); r.rotation_euler = (0, 0, math.radians(yaw))
        r.keyframe_insert("location", frame=f); r.keyframe_insert("rotation_euler", frame=f); key_interp(r, f, interp)

    def flap(f, ang):
        h = TRK["flap"]; h.rotation_euler = (0, math.radians(-ang), 0); h.keyframe_insert("rotation_euler", frame=f)

    def crowd_line(f, Js, x0, y0, dy, face_pt, poses, seed=1):
        rr = random.Random(seed)
        for i, (J, pn) in enumerate(zip(Js, poses)):
            p = V((x0 + rr.uniform(-1.2, 1.2) + (i % 2) * 2.4, y0 + i * dy, 0.08))
            stand(J, f, p, yaw_to(p, face_pt) + rr.uniform(-8, 8), **PZ.full_for(J, pn))

    truck_at(0, FAR); flap(0, 0)

    # ================= 35-43 THE MAN IN GOLD =================
    k = 35; f0 = SF(k); f1 = SE(k); fs = f0 + 24
    truck_at(f0, TRK_AT + V((0, -50, 0)), interp="BEZIER"); truck_at(fs, TRK_AT, interp="CONSTANT")
    GP = V((SIDE_X - 2.4, TRK_AT.y - 6.0, 0.08))
    stand(GOLD, f0, GP + V((0, 0, -40)), yaw_to(GP, SQ + V((-10, -30, 0))), **PZ.full_for(GOLD, "relaxed")); key_interp(GOLD["root"], f0, "CONSTANT")
    stand(GOLD, fs + 2, GP, yaw_to(GP, SQ + V((-10, -30, 0))), **PZ.full_for(GOLD, "relaxed")); react(GOLD, fs + 6, "cheer", feet=True)
    shot(k, rcam2(TRK_AT + V((-3.0, -6.0, 3.6)), -150, 22.0, 0.6, lens=26, push=0.12, slide=0.6, fstop=6.0, t1=GP + V((0, 0, 3.6))))
    pop("st_wow", TRK_AT + V((-4.0, -14.0, 8.0)), fs + 4, k, size=1.8, hold=12, toward=2.0)
    k = 36; f0 = SF(k); f1 = SE(k)
    truck_at(f0, TRK_AT); flap(f0, 0); flap(f0 + 10, 92)
    stand(GOLD, f0, V((SIDE_X - 2.6, TRK_AT.y - 8.6, 0.08)), yaw_to(V((SIDE_X - 2.0, TRK_AT.y - 8.6, 0)), V((SQ.x, TRK_AT.y + 2, 0))), **PZ.full_for(GOLD, "explain"))
    crowd_line(f0, CROWD[:6], SIDE_X - 8.0, TRK_AT.y - 8.0, 2.8, V((SIDE_X + 2, TRK_AT.y + 2, 3)), ["hands_face", "relaxed", "point", "hands_face", "cheer", "relaxed"])
    yG36 = yaw_to(V((SIDE_X - 2.0, TRK_AT.y - 8.6, 0)), V((SQ.x, TRK_AT.y + 2, 0)))        # 3/4 front of him with the crowd beside: never a back
    shot(k, rcam2(head_at(GOLD, f0) + V((-2.0, 2.0, -1.4)), yG36 - 40, 15.0, 1.2, lens=26, push=0.1, slide=0.5, fstop=6.0))
    pop("st_wow", V((SIDE_X - 8.0, TRK_AT.y - 4.0, 7.5)), f0 + 14, k, size=1.8, hold=16, toward=2.0)
    k = 37; f0 = SF(k); f1 = SE(k)
    GP30 = V((SIDE_X - 2.6, TRK_AT.y - 2.0, 0.08))
    stand(GOLD, f0, GP30, yaw_to(GP30, V((SQ.x - 6, TRK_AT.y - 2, 0))), shoulderR=(-130, 0, 20), elbowR=(-80, 0, 0), shoulderL=(0, -30, 0), elbowL=(0, 0, 60))
    GK30 = wkey("P_GKey30", gold=True, s=1.1); sc.frame_set(f0); bpy.context.view_layer.update(); grip1(GK30, GOLD, "R", f0, off=(0, 0, -0.1)); show_only([GK30], [(f0, f1)])
    crowd_line(f0, CROWD[:4], SIDE_X - 10.0, TRK_AT.y - 6.0, 2.8, GP30 + V((0, 0, 4)), ["hands_face", "shock", "hands_face", "relaxed"], seed=3)
    yG37 = yaw_to(GP30, V((SQ.x - 6, TRK_AT.y - 2, 0)))
    shot(k, rcam2(head_at(GOLD, f0) + V((0, 0, -0.6)), yG37 - 25, 10.0, 0.4, lens=28, push=0.12, slide=0.3, fstop=4.0))   # his face, the key up; not through the crowd
    # draft3 QC (2026-12-08): 32 from behind again, 35 under a canopy, 36 into a bystander's hair, 37 a bystander's arm in front.
    # Cameras solved on the saved blend (3/4 front, ray grid clear at start/mid/end) + bystanders shifted out of the frame: cam_fix_v3.json
    _FX = json.load(open(os.path.join(E.HERE, "cam_fix_v3.json")))
    for _k, (_p0, _p1, _t0, _t1, _ln, _fs) in _FX["cams"].items():
        shot(int(_k), fly(V(_p0), V(_p1), V(_t0), V(_t1), lens=(_ln, _ln), e="out", fstop=_fs))
    for _k, _w, _sh in _FX["moves"]:
        _r = C[_w]["root"]
        if _r.animation_data and _r.animation_data.action:
            for _fc in A._fcurves(_r.animation_data.action):
                if _fc.data_path == "location" and _fc.array_index in (0, 1):
                    for _kp in _fc.keyframe_points:
                        if SF(_k) <= _kp.co.x <= SE(_k) - 1:
                            for _h in ("co", "handle_left", "handle_right"): getattr(_kp, _h).y += _sh[_fc.array_index]
    k = 38; f0 = SF(k); f1 = SE(k)
    BKT = put(bucket("P_Bucket", full=0), FAR)
    stand(GOLD, f0, GP30, yaw_to(GP30, V((SQ.x - 6, TRK_AT.y - 2, 0))), shoulderR=(-70, 0, 6), elbowR=(-20, 0, 0), shoulderL=(-10, -30, 0))
    sc.frame_set(f0); bpy.context.view_layer.update(); BKT.location = hand_pt(GOLD, "R", f0) + V((0, 0, -1.4)); keep_parent(BKT, GOLD["elbowR"]); show_only([BKT], [(f0, f1)])
    KR = C["karen"]; KP31 = GP30 + fwd_of(GOLD, f0) * 3.4; KP31.z = 0.08
    stand(KR, f0, KP31, yaw_to(KP31, GP30), shoulderR=(-60, 0, 0), elbowR=(-30, 0, 0)); move(KR, f0 + 10, 10, shoulderR=(-80, 0, -10), elbowR=(-10, 0, 0))
    BK31 = wkey("P_Key31"); sc.frame_set(f0); bpy.context.view_layer.update(); grip1(BK31, KR, "R", f0, off=(0, 0, -0.1)); show_only([BK31], [(f0, f0 + 22)])
    BILL = K.img_plane("P_Bill31", IMG("bill"), 1.4, 0.7, FAR, emit=0.2)[0]; grip1(BILL, KR, "R", f0, off=(0.3, 0, 0.0)); show_only([BILL], [(f0, f1)])
    PC = K.img_plane("P_PriceBig", IMG("price_card"), 2.6, 1.85, FAR, emit=0.4, alpha=True)[0]; sc.frame_set(f0); bpy.context.view_layer.update()
    PC.location = head_at(GOLD, f0) + V((0, 0, 1.6)); show_only([PC], [(f0, f1)])
    m31 = (head_at(GOLD, f0) + head_at(KR, f0)) / 2
    shot(k, rcam2(m31 + V((0, 0, -0.8)), -110, 12.0, 0.6, lens=28, push=0.1, slide=0.5, fstop=5.0))
    _cp = cam_at(k, f0 + 5)[0]; _v = _cp - PC.location; _v.z = 0; PC.location = PC.location + V((0, 0, 0.7)) + _v.normalized() * 1.2   # not behind his head
    PC.rotation_mode = "QUATERNION"; PC.rotation_quaternion = cam_at(k, f0)[1]
    k = 39; f0 = SF(k); f1 = SE(k)
    MY_ = V((SIDE_X - 6.0, TRK_AT.y - 6.0, 0.08))
    stand(MAYOR, f0, MY_, 90.0, **PZ.full_for(MAYOR, "tired")); ring_state(MAYOR, f0, "off", flash=False)
    CANE = SL._cyl("P_Cane", FAR, 0.12, 3.4, m_wood("rf_cane", (120, 70, 40), "Z"), v=8); CANE.rotation_mode = "XYZ"
    sc.frame_set(f0); bpy.context.view_layer.update(); CANE.location = hand_pt(MAYOR, "R", f0) + V((0, 0, -1.6)); keep_parent(CANE, MAYOR["elbowR"])
    GK32 = key_in(wkey("P_GKey32", gold=True), MAYOR, f0, SE(40))
    wind_stance(GOLD, MAYOR, f0, one="R")
    crank(GK32, MAYOR, f0 + 4, n=3, gap=10, Wd=GOLD, jolt=0.03); ring_state(MAYOR, f0 + 34, "on")
    crowd_line(f0, CROWD[2:8], MY_.x - 9.0, MY_.y - 6.0, 2.6, MY_ + V((0, 0, 3)), ["relaxed", "think", "arms_crossed", "relaxed", "hands_face", "think"], seed=5)
    shot(k, rcam2(head_at(MAYOR, f0) + V((0.6, 0.6, -1.6)), -70, 15.0, 0.6, lens=28, push=0.1, slide=0.5, fstop=5.0))
    k = 40; f0 = SF(k); f1 = SE(k); fl = f0 + 20
    r_ = MAYOR["root"]
    stand(MAYOR, f0, MY_, 90.0, hipR=(-80, 0, 0), hipL=(-80, 0, 0), kneeR=(110, 0, 0), kneeL=(110, 0, 0), shoulderR=(0, 140, 0), shoulderL=(0, -140, 0))
    hc40 = 2.6 * r_.scale.z                                              # body centre above the feet
    for i in range(21):
        u = i / 20; ff = f0 + round(u * 20); ue = u * u * (3 - 2 * u)
        q_ = A.q(0, 0, 90.0) @ A.q(-360 * ue, 0, 0)
        if i and q_.dot(qprev40) < 0: q_.negate()                        # same hemisphere as the last key: no backwards 333-degree flip
        qprev40 = q_.copy(); c_ = MY_ + V((0, 0, hc40 + 4 * 4.2 * u * (1 - u)))
        A.loc(r_, ff, c_ - q_.to_matrix() @ V((0, 0, hc40)), "LINEAR")
        r_.rotation_quaternion = q_; r_.keyframe_insert("rotation_quaternion", frame=ff); key_interp(r_, ff, "LINEAR")
    A.pose(MAYOR, fl, **PZ.full_for(MAYOR, "cheer")); react(MAYOR, fl + 1, "proud")
    CANE.parent = None; sc.frame_set(f0); bpy.context.view_layer.update()
    for ff, p, rx in ((f0, MY_ + V((1.0, 0, 1.6)), 0), (f0 + 10, MY_ + V((3.0, 2.0, 7.0)), 300), (f0 + 20, MY_ + V((5.0, 3.6, 0.3)), 640)):
        CANE.location = p; CANE.keyframe_insert("location", frame=ff); CANE.rotation_euler = (math.radians(rx), 0, 0); CANE.keyframe_insert("rotation_euler", frame=ff)
    show_only([CANE], [(SF(39), f1)])
    crowd_line(f0, CROWD[2:8], MY_.x - 9.0, MY_.y - 6.0, 2.6, MY_ + V((0, 0, 3)), ["relaxed", "think", "arms_crossed", "relaxed", "hands_face", "think"], seed=5)
    for J in CROWD[2:8]: react(J, fl + 2, "cheer")
    shot(k, rcam2(MY_ + V((0, 0, 3.6)), -60, 18.0, 1.6, lens=26, push=0.08, slide=0.6, fstop=6.0))
    pop("st_wow", MY_ + V((-2.0, 0, 9.0)), fl, k, size=1.8, hold=14, toward=2.0)
    k = 41; f0 = SF(k); f1 = SE(k)
    hold_root(MAYOR, SE(40)); away([MAYOR], f0)                              # he was left standing where the crowd lines up
    BKT_F = put(bucket("P_BucketFull", full=40), FAR)
    stand(GOLD, f0, GP30, yaw_to(GP30, V((SQ.x - 6, TRK_AT.y - 6, 0))), shoulderR=(-60, 0, 30), elbowR=(-90, 0, 0), shoulderL=(-60, 0, -30), elbowL=(-90, 0, 0), neck=(10, 0, 0))
    BL34 = K.img_plane("P_Bills34", IMG("bill"), 1.6, 0.8, FAR, emit=0.2)[0]; sc.frame_set(f0); bpy.context.view_layer.update(); grip1(BL34, GOLD, "L", f0, off=(0, -0.2, 0.0)); show_only([BL34], [(f0, f1)])
    for ff in range(f0, f1, 6): A.pose(GOLD, ff, shoulderR=(-60 + (8 if (ff // 6) % 2 else 0), 0, 30), elbowR=(-90, 0, 0))
    BKT_F.location = GP30 + V((-1.8, -1.0, 0.08)); BKT_F.keyframe_insert("location", frame=f0); key_interp(BKT_F, f0, "CONSTANT"); show_only([BKT_F], [(f0, f1)])
    for i, J in enumerate(CROWD[:9]):
        p = V((GP30.x - 4.0 - i * 2.9, GP30.y - 3.0 - i * 0.6, 0.08)); stand(J, f0, p, yaw_to(p, GP30), **PZ.full_for(J, ["relaxed", "hands_hips"][i % 2]))
    shot(k, fly(V((GP30.x - 26.0, GP30.y - 16.0, 5.0)), V((GP30.x - 15.0, GP30.y - 13.0, 4.4)), V((GP30.x - 12.0, GP30.y - 3.0, 2.6)), BKT_F.location + V((0, 0, 1.6)),
                lens=(26, 28), e="inout", fstop=5.6))
    k = 42; f0 = SF(k); f1 = SE(k)
    HP35 = SQ + V((-24.0, -32.0, 0.08)); stand(HERO, f0, HP35, 200.0, **PZ.full_for(HERO, "arms_crossed"))
    MP35 = HP35 + rot_z(fwd_of(HERO, f0), 180) * 2.6; MP35.z = 0.08
    stand(MOM, f0, MP35, yaw_to(MP35, HP35), shoulderR=(-80, 0, 10), elbowR=(-20, 0, 0), shoulderL=(-110, 0, -20), elbowL=(-60, 0, 0))
    GKs = [wkey("P_GKey35a", gold=True, s=0.8), wkey("P_GKey35b", gold=True, s=0.8)]; sc.frame_set(f0); bpy.context.view_layer.update()
    for j, g in enumerate(GKs): grip1(g, MOM, "L", f0, off=(0.15 * (j - 0.5), 0, 0.2 + 0.1 * j))
    show_only(GKs, [(f0, f1)])
    MAG2 = magnifier("P_Mag42"); grip1(MAG2, MOM, "R", f0, off=(0, 0, 0.3)); show_only([MAG2], [(f0, f1)])
    react(HERO, f0 + 14, "shrug")
    m35 = (head_at(HERO, f0) + head_at(MOM, f0)) / 2 + V((0, 0, -1.0))
    shot(k, rcam2(m35, 150, 11.5, 0.4, lens=28, push=0.1, slide=0.5, fstop=5.0))
    k = 43; f0 = SF(k); f1 = SE(k)
    G0 = ST + V((9.9, 50.0, 0.18)); G1 = ST + V((9.9, 18.0, 0.18))
    run_pose(GMA, f0, f1, G0, G1, period=8, arms=70, lean=-6, hop=0.4); ring_state(GMA, f0, "on", flash=False)
    GK36 = key_in(wkey("P_GKey36", gold=True), GMA, f0, SE(48))
    for J, p in ((C["oldman"], ST + V((17.2, 31.5, 0.08))), (C["spinner"], ST + V((17.0, 27.0, 0.08)))):        # on the lawn behind the hedge, not in it
        stand(J, f0, p, yaw_to(p, ST + V((9.9, 31, 0))), **PZ.full_for(J, "hands_face"))
    shot(k, fly(lambda f: rootf(GMA, (0, 0, 3.0))(f) + V((-11.0, -4.0, 0.4)), lambda f: rootf(GMA, (0, 0, 3.0))(f) + V((-11.0, -3.0, 0.4)),
                rootf(GMA, (0, -1.0, 2.6)), rootf(GMA, (0, -1.0, 2.6)), lens=(26, 26), e="linear", fstop=6.0))

    # ================= 44-53 EVERYBODY STOPS =================
    SPOT = [(-14, -12, 40), (-8, -4, 160), (8, -6, 200), (14, -16, 300), (-20, 4, 90), (20, 6, 250), (-4, 14, 180), (6, 18, 120), (0, -16, 20)]
    PZS = ["explain", "laugh", "point", "wave", "hands_hips", "cheer", "explain", "relaxed", "proud"]
    k = 44; f0 = SF(k); f1 = SE(k)
    run_still(GMA, f0, SQ + V((-6.0, -26.0, 0.08)), 200.0); freeze(GMA, f0, f1); ring_state(GMA, f0, "off", flash=False)
    for i, (J, (x, y, yw), pn) in enumerate(zip(CROWD[:9], SPOT, PZS)):
        stand(J, f0, SQ + V((x, y, 0.08)), yw, **PZ.full_for(J, pn)); ring_state(J, f0, "on", flash=False)
        run_down(J, f0 + 4 + i * 4, droop=6); ring_state(J, f0 + 4 + i * 4, "off")
    shot(k, fly(SQ + V((-20.0, -40.0, 4.0)), SQ + V((-10.0, -42.0, 4.6)), SQ + V((-8.0, -10.0, 2.6)), SQ + V((2.0, -6.0, 2.6)), lens=(26, 26), e="linear", fstop=7.0))
    k = 45; f0 = SF(k); f1 = SE(k)
    for i, (J, (x, y, yw), pn) in enumerate(zip(CROWD[:9], SPOT, PZS)):
        stand(J, f0, SQ + V((x, y, 0.08)), yw, **PZ.full_for(J, pn)); run_down(J, f0, droop=6); ring_state(J, f0, "off", flash=False)
    run_still(GMA, f0, SQ + V((-6.0, -26.0, 0.08)), 200.0); freeze(GMA, f0, f1)
    PG = put(bird("P_Pigeon", 1.2, (150, 150, 160)), FAR)
    for ff, p in ((f0, SQ + V((-4.0, -20.0, 0.1))), (f1, SQ + V((1.0, -16.0, 0.1)))): PG.location = p; PG.keyframe_insert("location", frame=ff)
    PG.rotation_euler = (0, 0, math.radians(-40)); show_only([PG], [(f0, f1)])
    shot(k, fly(SQ + V((-10.0, -44.0, 8.0)), SQ + V((-8.0, -50.0, 26.0)), SQ + V((-2.0, -16.0, 1.0)), SQ + V((0, -6.0, 0.0)), lens=(26, 24), e="inout", fstop=8.0))
    k = 46; f0 = SF(k); f1 = SE(k)
    MOW = put(mower("P_Mower46"), FAR); DM = ST + V((17.6, HY + 9.0, 0.08))
    stand(DAD, f0, DM, A.yaw_to((0, -1)), shoulderR=(-70, 0, 8), elbowR=(-30, 0, 0), shoulderL=(-70, 0, -8), elbowL=(-30, 0, 0), hipR=(-20, 0, 0), kneeR=(20, 0, 0))
    run_down(DAD, f0 + 2, droop=4); ring_state(DAD, f0 + 2, "off"); GK38 = key_in(wkey("P_GKey38", gold=True), DAD, f0, SE(53))
    MOW.rotation_euler = (0, 0, 0)
    for ff, p in ((f0, DM + V((-1.4, -3.4, -0.08))), (f0 + 4, DM + V((-1.4, -3.6, -0.08))), (f1, DM + V((-1.4, -4.8, -0.08)))): MOW.location = p; MOW.keyframe_insert("location", frame=ff)   # clear of the porch
    key_interp(MOW, f0 + 4, "LINEAR"); show_only([MOW], [(f0, f1)])
    shot(k, rcam2(DM + V((0, -3.0, 2.6)), -40, 14.0, 0.8, lens=28, push=0.1, slide=0.5, fstop=5.0))
    k = 47; f0 = SF(k); f1 = SE(k)
    YAWN = dict(shoulderR=(-170, 0, 10), elbowR=(-30, 0, 0), shoulderL=(-170, 0, -10), elbowL=(-30, 0, 0))
    stand(MOM, f0, PORCHM, YAW_OUT, **YAWN); freeze(MOM, f0, f1); ring_state(MOM, f0, "off", flash=False)
    GK39 = key_in(wkey("P_GKey39", gold=True), MOM, f0, SE(57))
    shot(k, rcam2(head_at(MOM, f0) + V((0, 0, -1.4)), -95, 11.0, 0.4, lens=28, push=0.12, slide=0.4, fstop=4.5))
    k = 48; f0 = SF(k); f1 = SE(k)
    run_still(GMA, f0, SQ + V((-6.0, -26.0, 0.08)), 200.0); freeze(GMA, f0, f1); ring_state(GMA, f0, "off", flash=False)
    spin_back(GK36, f0, f1, rate=-30, sparks_at=lambda: GK36.matrix_world.translation + (GK36.matrix_world.to_3x3() @ V((0, 0.5, 0))), seed=40)
    sc.frame_set(f0); bpy.context.view_layer.update(); kc40 = GK36.matrix_world.translation.copy(); n40 = (GMA["sock"].matrix_world.to_3x3() @ V((0, 1, 0)))
    shot(k, fly(kc40 + n40 * 3.0 + rot_z(n40, 90) * 1.0 + V((0, 0, 0.2)), kc40 + n40 * 11.0 + rot_z(n40, 90) * 4.0 + V((0, 0, 0.8)), kc40, kc40 + V((0, 0, 0.6)),
                lens=(32, 28), e="inout", fstop=4.5))
    pop("st_creak", kc40 + V((0.8, 0, 1.4)), f0 + 6, k, size=1.4, hold=24, toward=1.2)
    k = 49; f0 = SF(k); f1 = SE(k)
    for i, (J, (x, y, yw), pn) in enumerate(zip(CROWD[:9], SPOT, PZS)):
        stand(J, f0, SQ + V((x, y, 0.08)), yw, **PZ.full_for(J, pn)); run_down(J, f0, droop=6); freeze(J, f0, f1); ring_state(J, f0, "off", flash=False)
        sc.frame_set(f0); bpy.context.view_layer.update(); p = J["sock"].matrix_world.translation.copy()
        dots(f"P_Spark{i}", vline(p, p + V((random.Random(i).uniform(-3, 3), random.Random(i + 7).uniform(-3, 3), 24.0))), f0, f1, col=(255, 214, 90), n=5, speed=1.4, size=0.22)
    mp = TWR["minute"]; mp.rotation_euler = (0, 0, 0); mp.keyframe_insert("rotation_euler", frame=f0); mp.rotation_euler = (0, math.radians(-360 * 4), 0); mp.keyframe_insert("rotation_euler", frame=f1)
    key_interp(mp, f0, "LINEAR")
    shot(k, fly(SQ + V((-24.0, -44.0, 18.0)), SQ + V((-26.0, -48.0, 24.0)), SQ + V((0, -2.0, 6.0)), SQ + V((0, 8.0, 12.0)), lens=(24, 24), e="inout", fstop=8.0))
    k = 50; f0 = SF(k); f1 = SE(k)
    GB = RV + V((-10.6, -2.0, 2.9))
    stand(GOLD, f0, GB, -90.0, shoulderR=(-100, 0, 14), elbowR=(-30, 0, 0), shoulderL=(-100, 0, -14), elbowL=(-30, 0, 0))
    move(GOLD, f0 + 6, 10, shoulderR=(-150, 0, 14), shoulderL=(-150, 0, -14))
    BKT2 = put(bucket("P_Bucket42", full=30), FAR); sc.frame_set(f0); bpy.context.view_layer.update()
    BKT2.location = (hand_pt(GOLD, "R", f0) + hand_pt(GOLD, "L", f0)) / 2 + V((0, 0, -0.6)); BKT2.rotation_euler = (0, 0, 0); keep_parent(BKT2, GOLD["torso"]); show_only([BKT2], [(f0, f1)])
    BKT2.keyframe_insert("rotation_euler", frame=f0 + 6); BKT2.rotation_euler = (0, math.radians(-120), 0); BKT2.keyframe_insert("rotation_euler", frame=f0 + 16)
    heap50 = [o for o in BKT2.children if o.name.startswith("P_Bucket42_K")]          # the keys leave the bucket as they fall: it ends EMPTY
    for j, o in enumerate(heap50):
        fe = f0 + 14 + round(j * 14 / max(1, len(heap50))); A.scale(o, fe - 1, tuple(o.scale), "CONSTANT"); A.scale(o, fe, (0, 0, 0), "CONSTANT")
    for i in range(16):
        kk = wkey(f"P_Fall{i}", s=0.6); rr = random.Random(i); fa = f0 + 14 + rr.randint(0, 12)
        p0 = RV + V((-13.0 + rr.uniform(-0.6, 0.6), -2.0 + rr.uniform(-0.8, 0.8), 6.0)); p1 = p0 + V((-1.0 - rr.uniform(0, 1.5), 0, -6.4))
        for ff, p, rx in ((fa, p0, 0), (fa + 10, p1, 400)):
            kk.location = p; kk.keyframe_insert("location", frame=ff); kk.rotation_euler = (math.radians(rx), math.radians(rx * 0.5), 0); kk.keyframe_insert("rotation_euler", frame=ff)
        show_only([kk], [(fa, fa + 10)])
        vfx.puff(p1 + V((0, 0, 0.4)), fa + 10, n=3, size=0.5, color=(240, 248, 255), spread=1.2, rise=1.4, life=10, seed=i)
    shot(k, fly(RV + V((-26.0, -18.0, 4.6)), RV + V((-24.0, -16.0, 5.0)), RV + V((-12.0, -1.0, 3.6)), RV + V((-12.0, -1.0, 3.2)), lens=(26, 26), e="inout", fstop=7.0))
    pop("st_splash", RV + V((-15.0, -1.0, 3.0)), f0 + 26, k, size=2.0, hold=12, toward=2.0)
    k = 51; f0 = SF(k); f1 = SE(k)
    stand(GOLD, f0, GB, -90.0, **PZ.full_for(GOLD, "relaxed")); move(GOLD, f0 + 14, 8, shoulderL=(-60, 0, -40), elbowL=(-90, 0, 0))
    sc.frame_set(f0); bpy.context.view_layer.update(); kp43 = CHK.matrix_world.translation.copy() + V((0, 0, 0.3)); fw43 = fwd_of(GOLD, f0)
    shot(k, fly(kp43 + fw43 * 4.0 + rot_z(fw43, 90) * 0.8, kp43 + fw43 * 3.0 + rot_z(fw43, 90) * 0.6, kp43, kp43, lens=(34, 36), e="inout", fstop=4.0))
    k = 52; f0 = SF(k); f1 = SE(k)
    stand(GOLD, f0, GB, -90.0, shoulderL=(-60, 0, -40), elbowL=(-90, 0, 0)); h43 = head_at(GOLD, f0)
    shot(k, fly(kp43 + fw43 * 5.0 + V((0, 0, -0.4)), h43 + fw43 * 8.0 + rot_z(fw43, 90) * 2.0 + V((0, 0, -1.4)), kp43, h43 + V((0, 0, -0.4)), lens=(32, 30), e="inout", fstop=4.5))
    k = 53; f0 = SF(k); f1 = SE(k)
    truck_at(f0, ST + V((3.5, HY + 20.0, 0)), 180.0)
    TVS = [put(tv_set(f"P_TVpile{i}"), FAR) for i in range(5)]
    for i, tv in enumerate(TVS):
        tv.location = ST + V((3.5 - 3.0 + (i % 2) * 1.2, HY + 18.0 + i * 1.8, 7.6 + (i % 3) * 1.6)); tv.keyframe_insert("location", frame=f0); key_interp(tv, f0, "CONSTANT")
    show_only(TVS, [(f0, f1)])
    stand(DAD, f0, DM, A.yaw_to((0, -1)), shoulderR=(-70, 0, 8), elbowR=(-30, 0, 0), shoulderL=(-70, 0, -8), elbowL=(-30, 0, 0), hipR=(-20, 0, 0), kneeR=(20, 0, 0))
    freeze(DAD, f0, f1); ring_state(DAD, f0, "off", flash=False)
    walk_w(GOLD, f0, f1, ST + V((10.6, HY + 2.0, 0.18)), ST + V((9.6, HY + 14.0, 0.18)), period=18, arms=None)
    keep(GOLD, f0, f1, step=f1 - f0, shoulderR=(-80, 0, 20), elbowR=(-40, 0, 0), shoulderL=(-80, 0, -20), elbowL=(-40, 0, 0))
    TV44 = put(tv_set("P_TV44", 1.0), FAR); sc.frame_set(f0); bpy.context.view_layer.update()
    TV44.location = (hand_pt(GOLD, "R", f0) + hand_pt(GOLD, "L", f0)) / 2 + V((0, 0, 0.6)); TV44.rotation_euler = (0, 0, GOLD["root"].rotation_quaternion.to_euler().z)
    keep_parent(TV44, GOLD["torso"]); show_only([TV44], [(f0, f1)])
    HP44 = ST + V((7.4, HY - 6.0, 0.18)); stand(HERO, f0, HP44, yaw_to(HP44, ST + V((12, HY + 10, 0))), **PZ.full_for(HERO, "angry"))
    shot(k, rcam2(ST + V((9.0, HY + 4.0, 3.0)), -30, 17.0, 0.8, lens=26, push=0.08, slide=0.5, fstop=6.0))

    # ================= 54-62 POLICE, MOM, THE HOOD, THE BAG =================
    def chief_frozen(f0_, f1_):
        sit_at(CHIEF, f0_, CHIEF_SEAT, 0.0, shoulderR=(-62, 0, 28), elbowR=(-110, 0, 0), shoulderL=(-30, 0, -10), elbowL=(-60, 0, 0), neck=(-6, 0, 0))
        freeze(CHIEF, f0_, f1_); ring_state(CHIEF, f0_, "off", flash=False)
        sc.frame_set(f0_); bpy.context.view_layer.update(); DONUT.parent = None
        DONUT.location = hand_pt(CHIEF, "R", f0_) + V((0, 0, 0.25)); DONUT.rotation_euler = (math.radians(80), 0, 0)
        DONUT.keyframe_insert("location", frame=f0_); DONUT.keyframe_insert("rotation_euler", frame=f0_); key_interp(DONUT, f0_, "CONSTANT")
    k = 54; f0 = SF(k); f1 = SE(k)
    chief_frozen(f0, SE(55)); show_only([DONUT], [(f0, SE(55)), (SF(76), SE(76))])
    run_pose(HERO, f0, f0 + 24, PS + V((-11.0, 9.6, 0)), PS + V((-6.0, 1.0, 0)), period=10)
    stand(HERO, f0 + 25, PS + V((-6.0, 1.0, 0)), yaw_to(PS + V((-11.0, 9.6, 0)), PS + V((-6.0, 1.0, 0))), **PZ.full_for(HERO, "beg"))
    turn(HERO, f0 + 25, yaw_to(PS + V((-6, 1, 0)), CHIEF_SEAT), dur=6)
    CPP = PS + V((7.0, 2.0, 0.0)); stand(COP, f0, CPP, yaw_to(CPP, PS + V((0, -4, 0))), shoulderR=(-80, 0, 30), elbowR=(-110, 0, 0)); freeze(COP, f0, SE(55))
    ring_state(COP, f0, "off", flash=False)
    CUP = put(mug("P_CopMug", 1.0, (250, 250, 250)), FAR); sc.frame_set(f0); bpy.context.view_layer.update(); CUP.location = mouth_pt(COP, f0) + V((0, -0.3, -0.4)); show_only([CUP], [(f0, SE(55))])
    shot(k, fly(PS + V((2.0, -22.0, 6.0)), PS + V((0.5, -18.0, 5.4)), PS + V((-3.0, 4.0, 3.0)), PS + V((-2.0, 4.0, 3.0)), lens=(26, 26), e="inout", fstop=6.0))
    k = 55; f0 = SF(k); f1 = SE(k)
    hold_root(CHIEF, f0); hold_root(COP, f0)                              # still frozen here: a root key in this shot, or auto_away parks them
    HP46 = PS + V((-5.8, 6.4, 0)); stand(HERO, f0, HP46, yaw_to(HP46, CHIEF_SEAT), shoulderR=(-100, 0, 10), elbowR=(-20, 0, 0))
    move(HERO, f0 + 12, 6, shoulderR=(-112, 0, 4), elbowR=(0, 0, 0)); move(HERO, f0 + 20, 6, shoulderR=(-100, 0, 10), elbowR=(-20, 0, 0))
    hc46 = head_at(CHIEF, f0)
    shot(k, rcam2((hc46 + head_at(HERO, f0)) / 2 + V((0, 0, -0.4)), -55, 12.0, 3.2, lens=28, push=0.12, slide=0.4, fstop=4.5))
    pop("st_q", head_at(HERO, f0 + 20) + V((0.6, 0, 1.4)), f0 + 22, k, size=1.2, hold=12, toward=1.0)
    k = 56; f0 = SF(k); f1 = SE(k)
    stand(MOM, f0, PORCHM, YAW_OUT, **YAWN); freeze(MOM, f0, SE(57)); ring_state(MOM, f0, "off", flash=False)
    wind_stance(HERO, MOM, f0, spread=14)
    crank(GK39, None, f0 + 4, n=4, gap=10, Wd=HERO, jolt=0.0)
    m47 = (head_at(MOM, f0) + head_at(HERO, f0)) / 2 + V((0, 0, -1.0))
    shot(k, rcam2(m47, -70, 11.0, 0.4, lens=28, push=0.1, slide=0.4, fstop=5.0))
    k = 57; f0 = SF(k); f1 = SE(k)
    hold_root(MOM, f0)
    wind_stance(HERO, MOM, f0, spread=14)
    spin_back(GK39, f0, f1, rate=-40, sparks_at=lambda: GK39.matrix_world.translation + (GK39.matrix_world.to_3x3() @ V((0, 0.5, 0))), seed=48)
    react(HERO, f0 + 6, "shock")
    sc.frame_set(f0); bpy.context.view_layer.update(); kc48 = GK39.matrix_world.translation.copy(); hh48 = head_at(HERO, f0); n48 = (MOM["sock"].matrix_world.to_3x3() @ V((0, 1, 0)))
    shot(k, rcam2((kc48 + hh48) / 2, -80, 8.0, 0.2, lens=30, push=0.12, slide=0.3, fstop=4.0))
    pop("st_creak", kc48 + V((0.6, 0, 1.2)), f0 + 3, k, size=1.3, hold=18, toward=1.2)
    GP49 = SQ + V((6.0, -16.0, 0.08)); truck_at(SF(58), TRK_AT, TRK_YAW)
    k = 58; f0 = SF(k); f1 = SE(k)
    stand(GOLD, f0, GP49, 200.0, **PZ.full_for(GOLD, "hands_hips"))
    fwg = fwd_of(GOLD, f0); HJ0 = GP49 + fwg * 4.4; HJ0.z = 0.08
    stand(HERO, f0, HJ0, yaw_to(HJ0, GP49), **PZ.full_for(HERO, "ready"))
    leap(HERO, f0 + 6, f0 + 20, HJ0, GP49 + fwg * 1.6, h=2.2)
    A.pose(HERO, f0 + 8, shoulderR=(-170, 0, 6), elbowR=(0, 0, 0), shoulderL=(-160, 0, -6), elbowL=(0, 0, 0), hipR=(-30, 0, 0), kneeR=(60, 0, 0))
    m49 = (head_at(GOLD, f0) + head_at(HERO, f0)) / 2
    shot(k, rcam2(m49 + V((0, 0, -0.6)), -90, 13.0, -0.4, lens=26, push=0.08, slide=0.5, fstop=6.0))
    k = 59; f0 = SF(k); f1 = SE(k)
    stand(GOLD, f0, GP49, 200.0, shoulderR=(-105, 0, 4), elbowR=(-10, 0, 0), shoulderL=(-10, -20, 0), elbowL=(-30, 0, 0))
    sc.frame_set(f0); bpy.context.view_layer.update(); hand50 = hand_pt(GOLD, "R", f0)
    tp(HERO, f0, V((0, 0, 0)), yaw_to(GP49, hand50)); hold_pose(HERO, f0 - 1)
    A.pose(HERO, f0, shoulderR=(-30, 30, 0), shoulderL=(-30, -30, 0), elbowR=(-40, 0, 0), elbowL=(-40, 0, 0), hipR=(-20, 0, 0), hipL=(10, 0, 0), kneeR=(30, 0, 0), kneeL=(20, 0, 0))
    sc.frame_set(f0); bpy.context.view_layer.update()
    nk = HERO["neck"].matrix_world.translation + (HERO["root"].matrix_world.to_3x3() @ V((0, 0.55, 0))) * HERO["root"].scale.z
    tp(HERO, f0, hand50 - nk + HERO["root"].matrix_world.translation + V((0, 0, -0.1)), yaw_to(GP49, hand50))
    for i, ff in enumerate(range(f0 + 2, f1, 6)):
        A.pose(HERO, ff, hipR=(-40 if i % 2 else 10, 0, 0), hipL=(10 if i % 2 else -40, 0, 0), kneeR=(50 if i % 2 else 10, 0, 0), kneeL=(10 if i % 2 else 50, 0, 0))
    m50 = (head_at(GOLD, f0) + head_at(HERO, f0)) / 2; fw50 = fwd_of(GOLD, f0)
    shot(k, fly(m50 + rot_z(fw50, 80) * 12.0 + V((0, 0, -2.6)), m50 + rot_z(fw50, 75) * 11.0 + V((0, 0, -2.4)), m50, m50 + V((0, 0, 0.2)), lens=(26, 26), e="inout", fstop=6.0))
    k = 60; f0 = SF(k); f1 = SE(k)
    stand(GOLD, f0, GP49, 200.0, shoulderR=(-105, 0, 4), elbowR=(-10, 0, 0), shoulderL=(-20, -10, 14), elbowL=(-30, 0, 0))
    tp(HERO, f0, HERO["root"].matrix_world.translation.copy(), yaw_to(GP49, hand50)); hold_pose(HERO, f0 - 1)
    A.pose(HERO, f0, shoulderL=(-60, 0, -30), elbowL=(0, 0, 0), shoulderR=(-30, 30, 0)); move(HERO, f0 + 8, 14, shoulderL=(-20, 0, -60), elbowL=(0, 0, 0))
    MBAG = put(money_bag("P_MoneyBag"), FAR); sc.frame_set(f0); bpy.context.view_layer.update()
    MBAG.location = hand_pt(GOLD, "L", f0) + V((0, 0, -1.9)); keep_parent(MBAG, GOLD["elbowL"]); show_only([MBAG], [(SF(58), SE(61))])
    sc.frame_set(f0); bpy.context.view_layer.update(); bp51 = MBAG.matrix_world.translation + V((0, 0, 1.0))
    shot(k, fly(bp51 + rot_z(fw50, 70) * 6.0 + V((0, 0, -0.2)), bp51 + rot_z(fw50, 70) * 5.0, bp51, bp51 + V((0, 0, 0.6)), lens=(30, 32), e="inout", fstop=4.0))
    k = 61; f0 = SF(k); f1 = SE(k); fy = f0 + 6
    stand(GOLD, f0, GP49, 200.0, shoulderR=(-105, 0, 4), elbowR=(-10, 0, 0), shoulderL=(-20, -10, 14), elbowL=(-30, 0, 0)); react(GOLD, fy + 4, "shock")
    sc.frame_set(f0); hp52 = HERO["root"].matrix_world.translation.copy(); land = V((hp52.x, hp52.y, 0.08))
    A.loc(HERO["root"], fy, hp52); A.loc(HERO["root"], fy + 6, land)
    rh = HERO["root"]; rh.keyframe_insert("rotation_quaternion", frame=fy)            # turns toward the run while landing (no 100-degree snap)
    d61 = rot_z(fw50, 30); rh.rotation_quaternion = A.q(0, 0, A.yaw_to((d61.x, d61.y))); rh.keyframe_insert("rotation_quaternion", frame=fy + 6)
    run_pose(HERO, fy + 7, f1, land, land + rot_z(fw50, 30) * 9.0, period=8)
    sc.frame_set(fy); bpy.context.view_layer.update()
    BAG2 = put(money_bag("P_MoneyBag2", 0.7), FAR); grip1(BAG2, HERO, "L", fy, off=(0, 0, -1.0)); show_only([BAG2], [(fy, SE(75))])
    A.scale(MBAG, fy, (0, 0, 0), "CONSTANT")
    m52 = (head_at(GOLD, f0) + land) / 2 + V((0, 0, 2.0))
    shot(k, fly(m52 + rot_z(fw50, 90) * 15.0, m52 + rot_z(fw50, 90) * 14.0, m52, m52, lens=(26, 26), e="inout", fstop=7.0))
    k = 62; f0 = SF(k); f1 = SE(k)
    run_pose(HERO, f0, f1, chase_ring(-140, 16.0), chase_ring(-115, 10.0), period=8)
    stand(GOLD, f0, chase_ring(-150, 24.0), yaw_to(chase_ring(-150, 24.0), chase_ring(-128, 14.0)), **PZ.full_for(GOLD, "angry"))
    run_pose(GOLD, f0 + 6, f1, chase_ring(-150, 24.0), chase_ring(-128, 14.0), period=10, arms=60, lean=-8)
    shot(k, rcam2(chase_ring(-130, 16.0) + V((0, 0, 3.0)), -40, 18.0, 0.6, lens=26, push=0.08, slide=0.6, fstop=6.0))

    # ================= 63-75 THE FOUNTAIN CHASE (LAP pills in build) =================
    k = 63; f0 = SF(k); f1 = SE(k)
    ring_run2(HERO, f0, f1, -110, -40, period=8); ring_run2(GOLD, f0, f1, -160, -95, period=10, arms=60, lean=-8)
    shot(k, fly(SQ + V((-4.0, -30.0, 12.0)), SQ + V((-3.0, -22.0, 36.0)), SQ + V((0, -4.0, 0)), SQ + V((0, -1.0, 0)), lens=(26, 24), e="out", fstop=8.0))
    k = 64; f0 = SF(k); f1 = SE(k)
    ring_run2(GOLD, f0, f1, 50, 110, period=10, arms=60, lean=-8); ring_run2(HERO, f0, f1, 95, 150, period=8)
    mp = TWR["minute"]; mp.rotation_euler = (0, 0, 0); mp.keyframe_insert("rotation_euler", frame=f0)
    mp.rotation_euler = (0, math.radians(-360 * 6), 0); mp.keyframe_insert("rotation_euler", frame=f1); key_interp(mp, f0, "LINEAR")
    hp_ = TWR["hour"]; hp_.keyframe_insert("rotation_euler", frame=f0); hp_.rotation_euler = (0, math.radians(-60 - 180), 0); hp_.keyframe_insert("rotation_euler", frame=f1); key_interp(hp_, f0, "LINEAR")
    shot(k, fly(SQ + V((-8.0, -8.0, 2.0)), SQ + V((-7.0, -7.0, 2.2)), SQ + V((2.0, 14.0, 6.0)), SQ + V((0.0, 40.0, 24.0)), lens=(22, 22), e="inout", fstop=8.0))
    k = 65; f0 = SF(k); f1 = SE(k)
    ring_run2(HERO, f0, f1, 150, 260, period=8); ring_run2(GOLD, f0, f1, 110, 215, period=10, arms=60, lean=-8)
    keep(HERO, f0 + 20, f1, step=2, neck=(0, 50, 0))
    sc.frame_set((f0 + f1) // 2); bpy.context.view_layer.update()
    shot(k, rcam2(head_at(HERO, (f0 + f1) // 2) + V((0, 0, -1.0)), 200, 12.0, 0.6, lens=28, push=0.06, fstop=5.0))
    k = 66; f0 = SF(k); f1 = SE(k)
    for J, a0, pn in ((HERO, 270.0, "ready"), (GOLD, 90.0, "angry")):
        p = chase_ring(a0, 9.0); stand(J, f0, p, yaw_to(p, SQ), **PZ.full_for(J, pn))
    prev = {id(GOLD): 0, id(HERO): 0}
    for i, ff in enumerate((f0 + 6, f0 + 18, f0 + 30)):
        s_ = 1 if i % 2 == 0 else -1
        for J, a0 in ((GOLD, 90.0), (HERO, 270.0)):
            r = J["root"]
            for fa, sg in ((ff - 6, prev[id(J)]), (ff, s_)):             # hold the old side, then glide 6 frames to the new one
                if fa < f0: continue
                p = chase_ring(a0 + sg * 14, 9.0); A.loc(r, fa, p, "BEZIER"); r.rotation_quaternion = A.q(0, 0, yaw_to(p, SQ))
                r.keyframe_insert("rotation_quaternion", frame=fa); key_interp(r, fa, "BEZIER")
            A.pose(J, ff - 3, hipR=(-30, 0, 0), kneeR=(40, 0, 0), hipL=(10, 0, 0), kneeL=(10, 0, 0)); A.pose(J, ff, hipR=(0, 0, 0), kneeR=(10, 0, 0), hipL=(0, 0, 0), kneeL=(10, 0, 0))
            prev[id(J)] = s_
    hold_root(GOLD, f1); hold_root(HERO, f1)                              # stop shot 67's keys leaking in (he glided through the fountain)
    shot(k, fly(SQ + V((-24.0, -20.0, 16.0)), SQ + V((-22.0, -19.0, 14.0)), SQ + V((0, 0, 1.0)), SQ + V((0, 0, 1.0)), lens=(26, 26), e="inout", fstop=8.0))
    k = 67; f0 = SF(k); f1 = SE(k); fl58 = f0 + 18
    ring_run2(HERO, f0, f1, 270, 330, period=8); ring_run2(GOLD, f0, f1, 248, 312, period=10, arms=40, lean=-8)
    move(GOLD, fl58, 4, shoulderR=(-100, 0, 0), elbowR=(0, 0, 0)); move(GOLD, fl58 + 10, 6, shoulderR=(-30, 0, 0), elbowR=(-30, 0, 0))
    sc.frame_set((f0 + f1) // 2); bpy.context.view_layer.update()
    shot(k, rcam2((head_at(HERO, (f0 + f1) // 2) + head_at(GOLD, (f0 + f1) // 2)) / 2 + V((0, 0, -1.0)), -60, 13.0, 0.8, lens=28, push=0.06, fstop=5.6))
    k = 68; f0 = SF(k); f1 = SE(k)
    ring_run2(GOLD, f0, f1, 0, 50, period=10, arms=60, lean=-8); ring_run2(HERO, f0, f1, 30, 80, period=8)
    for i, ff in enumerate(range(f0, f1, 6)):
        vfx.debris(head_at(GOLD, ff) + V((0, 0, 0.6)), ff, n=4, color=(160, 210, 255), size=0.13, speed=3.0, up=3.0, ground=-5, life=12, seed=590 + i)
    sc.frame_set((f0 + f1) // 2); bpy.context.view_layer.update()
    shot(k, rcam2(head_at(GOLD, (f0 + f1) // 2) + V((0, 0, -1.0)), -100, 12.0, 0.6, lens=28, push=0.06, fstop=5.0))
    k = 69; f0 = SF(k); f1 = SE(k); fj = f0 + 18
    ring_run2(GOLD, f0, fj, 60, 80, period=10, arms=60, lean=-8); ring_run2(GSH, fj, f1, 80, 120, period=11, arms=60, lean=-8)
    ring_run2(HERO, f0, f1, 95, 150, period=8)
    A.scale(GSH["root"], 0, (0.0001,) * 3, "CONSTANT"); A.scale(GSH["root"], fj, (1.12 * 1.08, 1.12 * 1.08, 1.12), "CONSTANT")
    away([GOLD], fj)
    JK = rbox("P_Jacket", (2.2, 1.0, 2.2), FAR, gold_m("jacket_gold", (240, 190, 50), 0.4), r=0.4); JK.rotation_mode = "XYZ"
    sc.frame_set(fj); bpy.context.view_layer.update(); pj = head_at(GSH, fj) + V((0, 0, -1.6))
    for ff, p, rx in ((fj, pj, 0), (fj + 8, pj + V((-2.0, 1.0, 2.6)), 200), (fj + 18, SQ + V((-2.4, 2.0, 1.5)), 420)):
        JK.location = p; JK.keyframe_insert("location", frame=ff); JK.rotation_euler = (math.radians(rx), math.radians(rx * 0.4), 0); JK.keyframe_insert("rotation_euler", frame=ff)
    show_only([JK], [(fj, SE(75))])
    shot(k, fly(SQ + V((-18.0, 18.0, 6.0)), SQ + V((-16.0, 16.0, 5.6)), lambda f: (head_at(GSH, f) if f >= fj else head_at(GOLD, f)) + V((0, 0, -1.4)),
                lambda f: (head_at(GSH, f) if f >= fj else head_at(GOLD, f)) + V((0, 0, -1.4)), lens=(26, 26), e="linear", fstop=6.0))
    for kk_, (a0, a1, per, cam_off) in zip((70, 71, 72), ((130, 150, 18, (-8.0, -3.0, -0.6)), (150, 158, 28, (-2.0, -7.0, -0.6)), (158, 162, 40, (-1.0, -6.0, -0.6)))):
        f0 = SF(kk_); f1 = SE(kk_)
        ring_run2(GSH, f0, f1, a0, a1, period=per, arms=40, lean=-8, hop=0.08)
        ring_run2(HERO, f0, f1, a0 + 40, a1 + 46, period=10)
        shot(kk_, track(GSH, cam_off, 26, tz=-0.6, fstop=4.5))
    k = 73; f0 = SF(k); f1 = SE(k); fz64 = f0 + 12
    # he leaps at my back and freezes in the AIR (a dive, one arm out); his fingers stop an inch from my hood, right over the fountain rim
    HE = chase_ring(214, 11.0); fwH = (chase_ring(216, 11.0) - chase_ring(212, 11.0)).normalized(); yH = A.yaw_to((fwH.x, fwH.y))
    run_pose(HERO, f0, fz64, HE - fwH * 6.0, HE, period=8)                 # straight run on the tangent, well clear of the fountain rim
    stand(HERO, fz64, HE, yH, **dict(RUNP)); freeze(HERO, fz64, SE(74))
    sc.frame_set(fz64); bpy.context.view_layer.update(); hood = head_at(HERO, fz64) - fwH * 0.55 * HERO["root"].scale.z + V((0, 0, -0.2))
    DIVE = dict(shoulderR=(-115, 0, 4), elbowR=(-6, 0, 0), shoulderL=(-30, 0, -40), elbowL=(-40, 0, 0), hipR=(20, 0, 0), kneeR=(50, 0, 0),
                hipL=(-10, 0, 0), kneeL=(30, 0, 0), torso=(0, 0, 0), neck=(-10, 0, 0))
    G0 = HE - fwH * 9.0; G0.z = 0.08; qD = A.q(0, 0, yaw_to(G0, HE)) @ A.q(32, 0, 0)
    stand(GSH, f0, G0, yaw_to(G0, HE), **LUNGE_RUN)
    tp(GSH, fz64, G0 + V((0, 0, 2.0)), yaw_to(G0, HE)); A.pose(GSH, fz64, **DIVE)
    r_g = GSH["root"]; r_g.rotation_quaternion = qD; r_g.keyframe_insert("rotation_quaternion", frame=fz64)
    sc.frame_set(fz64); bpy.context.view_layer.update(); hnd = hand_pt(GSH, "R", fz64, k=0.6)
    GZ = G0 + V((0, 0, 2.0)) + (hood - fwH * 0.25 - hnd)
    A.loc(r_g, fz64, GZ, "LINEAR")
    for i in range(1, 6):                                                # the leap arc G0 -> GZ (keys LINEAR, the body pitches into the dive)
        u = i / 6; ff = f0 + 2 + round((fz64 - f0 - 2) * u)
        A.loc(r_g, ff, G0.lerp(GZ, u) + V((0, 0, 2.2 * math.sin(math.pi * u * 0.9))), "LINEAR")
        r_g.rotation_quaternion = A.q(0, 0, yaw_to(G0, HE)).slerp(qD, u); r_g.keyframe_insert("rotation_quaternion", frame=ff); key_interp(r_g, ff, "LINEAR")
    A.loc(r_g, f0 + 2, G0, "LINEAR"); key_interp(r_g, f0 + 2, "LINEAR")
    freeze(GSH, fz64, SE(75)); ring_state(GSH, fz64, "off")
    out73 = (HE - SQ); out73.z = 0; out73.normalize()
    mid64 = (hood + head_at(GSH, fz64)) / 2
    shot(k, fly(mid64 + out73 * 15.0 + rot_z(out73, 90) * 4.0 + V((0, 0, 0.4)), mid64 + out73 * 13.0 + rot_z(out73, 90) * 2.0 + V((0, 0, 0.2)), mid64 + V((0, 0, -0.8)), mid64 + V((0, 0, -0.6)),
                lens=(26, 28), e="inout", fstop=5.0))
    k = 74; f0 = SF(k); f1 = SE(k)
    hold_root(GSH, f0)
    move(HERO, f0 + 4, 6, neck=(0, 60, 0))
    sc.frame_set(f0); bpy.context.view_layer.update(); fing = hand_pt(GSH, "R", f0, k=0.6); mid65 = fing.lerp(hood, 0.5)
    side65 = rot_z(fwH, 90); side65 = side65 if side65.dot(out73) > 0 else -side65            # profile camera on the outer side: both faces, the inch between
    shot(k, fly(mid65 + side65 * 7.0 + V((0, 0, 0.3)), mid65 + side65 * 6.2 + V((0, 0, 0.3)), mid65, mid65, lens=(32, 34), e="inout", fstop=3.6))
    k = 75; f0 = SF(k); f1 = SE(k); ft66 = f0 + 24
    hold_root(GSH, f0)
    sc.frame_set(f0); bpy.context.view_layer.update(); nk66 = GSH["neck"].matrix_world.translation.copy()
    rd = nk66 - SQ; rd.z = 0; rd.normalize()
    HR66 = nk66 + fwH * 1.6; HR66.z = 0.08                                 # he turns round, steps under the frozen diver and reaches up to his neck
    yR = yaw_to(HR66, nk66 - fwH * 0.5)
    stand(HERO, f0, HE, yH, **PZ.full_for(HERO, "ready"))
    if (HR66 - HE).length > 1.0:
        turn(HERO, f0 + 1, yaw_to(HE, HR66), dur=5); walk_w(HERO, f0 + 7, f0 + 15, HE, HR66, period=10, arms=None); turn(HERO, f0 + 15, yR, dur=5)
    else:
        HR66 = HE.copy(); turn(HERO, f0 + 2, yR, dur=8)
    move(HERO, ft66 - 8, 8, shoulderR=(-150, 0, 6), elbowR=(-10, 0, 0), shoulderL=(-150, 0, -6), elbowL=(-10, 0, 0))
    move(HERO, ft66 + 2, 8, shoulderR=(-175, 0, 4), elbowR=(0, 0, 0), shoulderL=(-20, -20, 0), elbowL=(-20, 0, 0))
    KHOLD = wkey("P_KeyHeld", s=0.9); sc.frame_set(ft66 + 10); bpy.context.view_layer.update(); grip1(KHOLD, HERO, "R", ft66 + 10, off=(0, 0, -0.2)); show_only([KHOLD], [(ft66, SE(80))])
    A.scale(CHK2, ft66 - 1, tuple(CHK2.scale), "CONSTANT"); A.scale(CHK2, ft66, (0, 0, 0), "CONSTANT")
    h66 = (head_at(HERO, ft66) + nk66) / 2
    shot(k, fly(h66 + rd * 11.0 + rot_z(rd, 90) * 4.0 + V((0, 0, -2.0)), h66 + rd * 9.6 + rot_z(rd, 90) * 3.0 + V((0, 0, -1.6)), h66 + V((0, 0, -0.6)), h66, lens=(26, 26), e="inout", fstop=6.0))

    # ================= 76-83 RESOLUTION =================
    k = 76; f0 = SF(k); f1 = SE(k); fb = f0 + 18
    sit_at(CHIEF, f0, CHIEF_SEAT, 0.0, shoulderR=(-62, 0, 28), elbowR=(-110, 0, 0), shoulderL=(-30, 0, -10), elbowL=(-60, 0, 0), neck=(-6, 0, 0))
    sc.frame_set(f0); bpy.context.view_layer.update()
    DONUT.location = hand_pt(CHIEF, "R", f0) + V((0, 0, 0.25)); DONUT.keyframe_insert("location", frame=f0); key_interp(DONUT, f0, "CONSTANT")
    move(CHIEF, fb - 4, 4, shoulderR=(-70, 0, 34), elbowR=(-125, 0, 0), neck=(4, 0, 0))
    sc.frame_set(fb); bpy.context.view_layer.update(); DONUT.location = mouth_pt(CHIEF, fb) + V((0, -0.3, 0)); DONUT.keyframe_insert("location", frame=fb)
    K67 = key_in(wkey("P_Key67"), CHIEF, f0, f1); ring_state(CHIEF, f0, "off", flash=False); ring_state(CHIEF, f0 + 12, "on")
    wind_stance(HERO, CHIEF, f0, spread=14, base_z=0.08); crank(K67, CHIEF, f0 + 2, n=2, gap=6, Wd=HERO, jolt=0.0)
    shot(k, rcam2(head_at(CHIEF, f0) + V((0, 1.0, -1.2)), 35, 12.0, 2.4, lens=28, push=0.1, slide=0.4, fstop=5.0))
    pop("st_chomp", head_at(CHIEF, fb) + V((1.0, 0, 1.2)), fb, k, size=1.4, hold=12, toward=1.2)
    k = 77; f0 = SF(k); f1 = SE(k)
    stand(HERO, f0, PORCHM + V((-2.0, 3.2, 0)), A.yaw_to((1, -0.6)), shoulderR=(-60, 30, 0), shoulderL=(-60, -30, 0))
    stand(MOM, f0, PORCHM + V((0, 1.6, 0)), YAW_OUT + 20, **YAWN); ring_state(MOM, f0, "on", flash=False)
    move(MOM, f0 + 4, 10, shoulderR=(-80, 0, 30), elbowR=(-40, 0, 0), shoulderL=(-80, 0, -30), elbowL=(-40, 0, 0))
    stand(DAD, f0, PORCHM + V((0, -1.8, 0)), YAW_OUT - 20, shoulderR=(-80, 0, 30), elbowR=(-40, 0, 0), shoulderL=(-80, 0, -30), elbowL=(-40, 0, 0)); ring_state(DAD, f0, "on", flash=False)
    shot(k, rcam2(head_at(HERO, f0) + V((1.0, 0, -0.4)), -90, 12.0, 0.6, lens=28, push=0.1, slide=0.4, fstop=5.0))
    k = 78; f0 = SF(k); f1 = SE(k)
    for i, (J, (x, y, yw), pn) in enumerate(zip(CROWD[:9], SPOT, PZS)):
        stand(J, f0, SQ + V((x, y, 0.08)), yw, **PZ.full_for(J, "tired")); ring_state(J, f0, "off", flash=False)
        ring_state(J, f0 + 2 + i * 3, "on"); switch_on(J, f0 + 2 + i * 3, "cheer", hop=0.4)
    ring_run2(HERO, f0, f1, 120, 215, period=8, r=14.0)                  # around the fountain, never through it
    shot(k, fly(SQ + V((-12.0, -44.0, 12.0)), SQ + V((-10.0, -50.0, 28.0)), SQ + V((0, -4.0, 1.0)), SQ + V((0, 0, 0.0)), lens=(26, 24), e="out", fstop=8.0))
    k = 79; f0 = SF(k); f1 = SE(k)
    KP70 = SQ + V((-20.0, -18.0, 0.08)); stand(KR, f0, KP70, 30.0, **PZ.full_for(KR, "relaxed")); freeze(KR, f0, f1); ring_state(KR, f0, "off", flash=False)
    K70 = key_in(wkey("P_Key70"), KR, f0, f1); wind_stance(HERO, KR, f0, one="R")
    move(HERO, f0, 1, shoulderL=(10, -4, 0), neck=(10, 0, 0)); key_spin(K70, f0 + 4, 60, dur=20)
    m70 = (head_at(HERO, f0) + head_at(KR, f0)) / 2 + V((0, 0, -1.0))
    shot(k, rcam2(m70, -60, 11.5, 0.4, lens=28, push=0.1, slide=0.4, fstop=5.0))
    k = 80; f0 = SF(k); f1 = SE(k)
    # the rest of me didn't: he sprints off to the next frozen ones waiting in a line (red keyholes)
    R80a = SQ + V((-18.0, -23.0, 0.08)); R80b = SQ + V((10.0, -31.5, 0.08))
    run_pose(HERO, f0, f1, R80a, R80b, period=8, arms=60, lean=-8, hop=0.45)
    for i, J in enumerate(CROWD[9:12]):
        p = SQ + V((15.0 + i * 3.0, -33.0 + i * 1.4, 0.08)); stand(J, f0, p, yaw_to(p, R80a), **PZ.full_for(J, ("tired", "relaxed", "tired")[i]))
        freeze(J, f0, f1); ring_state(J, f0, "off", flash=False)
    shot(k, track(HERO, (-3.0, -12.0, -0.4), 26, tz=-0.8, fstop=6.0, lead=(2.4, -0.8, 0)))
    pop("st_zoom", R80a + V((4.0, -2.0, 5.0)), f0 + 4, k, size=1.6, hold=12, toward=1.5)
    k = 81; f0 = SF(k); f1 = SE(k)
    # firefighters fish the old keys out of the river: the ladder truck on the bank, a giant magnet on a cable lifts a dripping clump of keys
    FT = fire_truck("P_FireTruck"); FT["root"].location = RV + V((-34.0, -30.0, 0)); FT["root"].rotation_euler = (0, 0, 0)
    MAGN = magnet("P_Magnet", 1.0); MAGN.rotation_mode = "XYZ"
    for ff, ang in ((f0, -6), (f0 + 6, -6), (f1, 16)): FT["arm"].rotation_euler = (math.radians(ang), 0, 0); FT["arm"].keyframe_insert("rotation_euler", frame=ff)
    def tip_at(f):
        sc.frame_set(f); bpy.context.view_layer.update(); return FT["tip"].matrix_world.translation.copy()
    for ff in range(f0, f1 + 1, 2): MAGN.location = tip_at(ff) + V((0, 0, -5.6)); MAGN.keyframe_insert("location", frame=ff); key_interp(MAGN, ff, "LINEAR")
    CAB = SL._cyl("P_MagCable", V((0, 0, 0)), 0.08, 2.4, m_plain("rf_wire", (24, 24, 26), 0.6), v=6); CAB.parent = MAGN; CAB.location = V((0, 0, 4.4))
    for i in range(22):
        kk = wkey(f"P_MagKey{i}", s=0.6); rr = random.Random(i + 70)
        kk.location = V((rr.choice((-2.4, 2.4)) + rr.uniform(-0.8, 0.8), rr.uniform(-0.8, 0.8), -3.4 - rr.uniform(0, 1.4))); kk.rotation_euler = (rr.uniform(0, 6), rr.uniform(0, 6), rr.uniform(0, 6)); kk.parent = MAGN
    show_only([FT["root"], MAGN], [(f0, f1)])
    sc.frame_set(f0 + 6); bpy.context.view_layer.update(); wp = MAGN.matrix_world.translation.copy(); wp.z = RV.z + 0.3
    vfx.puff(wp, f0 + 8, n=8, size=1.0, color=(220, 240, 255), spread=3.0, rise=2.4, life=14, seed=81)
    for i in range(6): vfx.puff(wp + V((random.Random(i).uniform(-2, 2), 0, 2.0 + i)), f0 + 12 + i * 4, n=2, size=0.3, color=(160, 210, 255), spread=0.6, rise=-2.0, life=10, seed=90 + i)
    for J, p in ((C["fire1"], RV + V((-26.0, -24.0, 0.08))), (C["fire2"], RV + V((-41.0, -22.0, 0.08)))): stand(J, f0, p, yaw_to(p, wp), **PZ.full_for(J, "cheer"))
    tm81 = (tip_at(f1) + V((0, 0, -6.0)) + FT["root"].location + V((0, 0, 4.0))) / 2
    shot(k, fly(tm81 + V((-30.0, -16.0, 3.0)), tm81 + V((-27.0, -14.0, 3.6)), tm81 + V((2.0, 2.0, -1.0)), tm81 + V((2.0, 4.0, 1.0)), lens=(24, 24), e="inout", fstop=7.0))
    k = 82; f0 = SF(k); f1 = SE(k); fw73 = f0 + 30
    sit_at(GSH, f0, MAN_SEAT, 0.0, shoulderR=(0, 4, 0), shoulderL=(0, -4, 0), neck=(10, 0, 0)); ring_state(GSH, f0, "off", flash=False)
    A.scale(GSH["root"], f0, (1.12 * 1.08, 1.12 * 1.08, 1.12), "CONSTANT")
    K73 = key_in(wkey("P_Key73"), GSH, f0, SE(83)); wind_stance(COP, GSH, f0, one="R", base_z=0.08); crank(K73, GSH, f0 + 4, n=3, gap=8, Wd=COP, jolt=0.0)
    ring_state(GSH, fw73, "on"); ring_state(COP, f0, "on", flash=False); ring_state(CHIEF, f0, "on", flash=False)
    move(GSH, fw73, 8, neck=(-4, 0, 0))
    CP73 = PI + V((6.2, 0.0, 0.08)); stand(CHIEF, f0, CP73, yaw_to(CP73, MAN_SEAT), shoulderR=(-60, 0, 20), elbowR=(-70, 0, 0), shoulderL=(-60, 0, -20), elbowL=(-70, 0, 0))
    NPD = S8.notepad("P_Notepad", IMG("notepad_questions"), 1.2); sc.frame_set(f0); bpy.context.view_layer.update(); grip1(NPD["root"], CHIEF, "L", f0, off=(0, 0, 0.1))
    show_only([NPD["root"]], [(f0, SE(83))])
    c73 = PI + V((0, 2.0, 4.0))
    shot(k, fly(c73 + V((7.0, -18.0, 2.6)), c73 + V((4.0, -14.0, 1.6)), c73, c73 + V((0, 1.0, -0.2)), lens=(26, 26), e="inout", fstop=6.0))
    k = 83; f0 = SF(k); f1 = SE(k); fz74 = f0 + 30
    sit_at(GSH, f0, MAN_SEAT, 0.0, shoulderR=(-100, 0, 0), elbowR=(-60, 0, 0), shoulderL=(0, -4, 0), neck=(-4, 0, 0))
    run_down(GSH, fz74, droop=8); ring_state(GSH, fz74, "off")
    stand(CHIEF, f0, CP73, yaw_to(CP73, MAN_SEAT), **PZ.full_for(CHIEF, "arms_crossed")); react(CHIEF, fz74 + 4, "facepalm")
    CO74 = MAN_SEAT + V((-4.6, 1.0, -2.12)); stand(COP, f0, CO74, yaw_to(CO74, MAN_SEAT), **PZ.full_for(COP, "hands_hips"))
    hg74 = head_at(GSH, f0)
    shot(k, rcam2(hg74 + V((0.6, 0, -1.2)), -12, 12.0, 0.4, lens=28, push=0.1, slide=0.4, fstop=5.0))

    # ================= 84-89 2 A.M.: mom on the bed — "Now she knows." — tag? — "Wind me up." =================
    BEDP = BR + V((-7.5, 5.0, 0)); STOOL = BEDP + V((4.5, -0.6, 0)); SEATB = STOOL + V((0, 0, 2.2))
    stool("BR_Stool", STOOL, 1.85, (90, 150, 220))
    YIN = A.yaw_to((-1, -0.25)); YOUT = A.yaw_to((1, 0.25))                # facing the bed (the hero) / back to the bed
    def hero_in_bed(f):
        sit_at(HERO, f, BEDP + V((-0.4, -0.6, 3.4)), A.yaw_to((0.4, -1)), shoulderR=(-20, 10, 0), shoulderL=(-20, -10, 0), hipR=(-90, 0, 0), hipL=(-90, 0, 0), kneeR=(0, 0, 0), kneeL=(0, 0, 0))
    def mom_sits(f, yaw=None, **arms):
        sit_at(MOM, f, SEATB, YIN if yaw is None else yaw, **dict(dict(shoulderR=(-30, 0, 10), shoulderL=(-30, 0, -10)), **arms))
    k = 84; f0 = SF(k); f1 = SE(k); fs84 = f0 + 20
    hero_in_bed(f0); breathe(HERO, f0 + 1, f1)
    M84 = STOOL + V((1.6, 0.4, 0)); walk_w(MOM, f0, fs84, BR + V((-2.0, -8.0, 0)), M84, period=18, arms=10)
    stand(MOM, fs84, M84, yaw_to(BR + V((-2.0, -8.0, 0)), M84), **PZ.full_for(MOM, "relaxed"))   # sit_down turns her to the bed (no snap)               # stops in front of the stool, then sits down onto it (no jump)
    sit_down(MOM, fs84 + 1, fs84 + 10, SEATB, YIN, shoulderR=(-30, 0, 10), shoulderL=(-30, 0, -10)); ring_state(MOM, f0, "on", flash=False)
    shot(k, rcam2(BEDP + V((3.0, -1.0, 3.4)), 20, 16.0, 1.0, lens=26, push=0.1, slide=0.5, fstop=5.0))
    k = 85; f0 = SF(k); f1 = SE(k)
    hero_in_bed(f0); mom_sits(f0, shoulderR=(-130, 0, 30), elbowR=(-40, 0, 0))
    for i, ff in enumerate(range(f0 + 4, f1, 10)): A.pose(MOM, ff, shoulderR=(-130 + (8 if i % 2 else 0), 0, 30 + (6 if i % 2 else -6)), elbowR=(-40, 0, 0))
    t85 = (head_at(MOM, f0) + head_at(HERO, f0)) / 2 + V((0, 0, -0.8))
    shot(k, rcam2(t85, 0, 11.5, 0.6, lens=28, push=0.1, slide=0.4, fstop=4.5))
    k = 86; f0 = SF(k); f1 = SE(k)
    hero_in_bed(f0); mom_sits(f0)
    shot(k, talk(MOM, f0, az=-30, d=6.0, h=0.0, push=0.6, lens=(30, 32), tz=-0.4, fstop=3.2))
    k = 87; f0 = SF(k); f1 = SE(k)
    hero_in_bed(f0); mom_sits(f0)
    move(HERO, f0 + 6, 6, shoulderR=(-150, 0, 10), elbowR=(-10, 0, 0), shoulderL=(-150, 0, -10), elbowL=(-10, 0, 0))     # sits up: both arms up, "tag?"
    move(HERO, f0 + 16, 6, shoulderR=(-120, 0, 20), elbowR=(-30, 0, 0), shoulderL=(-120, 0, -20), elbowL=(-30, 0, 0))
    shot(k, rcam2(t85, 0, 9.5, 0.6, lens=28, push=0.1, slide=0.4, fstop=5.0))
    k = 88; f0 = SF(k); f1 = SE(k)
    hero_in_bed(f0); mom_sits(f0)
    move(MOM, f0 + 2, 6, torso=(4, 0, 0), neck=(10, 0, 0), shoulderR=(-10, 0, 6), shoulderL=(-10, 0, -6))    # the sigh
    turn(MOM, f0 + 10, YOUT, dur=14)                                       # swivels on the stool: her back (the keyhole) to him
    move(HERO, f0 + 18, 6, shoulderR=(-90, 0, 0), elbowR=(-20, 0, 0))
    KEYN = wkey("P_KeyNight", s=0.9); sc.frame_set(f0 + 24); bpy.context.view_layer.update(); grip1(KEYN, HERO, "R", f0 + 24, off=(0, 0, -0.1)); show_only([KEYN], [(f0 + 24, f1)])
    shot(k, rcam2(t85, 0, 9.5, 0.6, lens=28, push=0.1, slide=0.4, fstop=5.0))
    k = 89; f0 = SF(k); f1 = SE(k)
    mom_sits(f0, YOUT, neck=(0, -40, 0))
    KN2 = key_in(wkey("P_KeyNight2", s=0.9), MOM, f0, f1)
    wind_stance(HERO, MOM, f0, spread=10, kneel=True, base_z=BEDP.z + 2.3); crank(KN2, MOM, f0 + 10, n=4, gap=12, Wd=HERO, jolt=0.0)
    t89 = (head_at(MOM, f0) + head_at(HERO, f0)) / 2 + V((0, 0, -0.8))
    shot(k, fly(t89 + cdir(10) * 9.0 + V((0, 0, 0.4)), t89 + cdir(-10) * 14.0 + V((0, 0, 3.0)), t89, t89 + V((0, 0, 1.0)), lens=(28, 26), e="inout", fstop=5.0))
    tick("rf3 keys 35-89")
