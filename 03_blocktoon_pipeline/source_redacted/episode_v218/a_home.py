# ================================================================== HOME blend "hm": bathroom (BA), parents' bedroom (PB), the hero's room (KB),
# hallway with the front door (HL). Every room is a box open to -Y (the camera side), extended past the cameras.
BA = V((0.0, 0.0, 0.0))            # bathroom 22 x 14
PB = V((100.0, 0.0, 0.0))          # parents' bedroom 36 x 24
KB = V((200.0, 0.0, 0.0))          # the hero's room 34 x 24
HL = V((300.0, 0.0, 0.0))          # hallway 30 x 16 with the front door in the back wall


def room(prefix, at, w, d, h, wall, floor, ceil=(246, 244, 240), lights=2000, ext=18.0):
    """S12.box_room + its floor/walls/ceiling extended toward -Y (cameras stand there) + a closing wall."""
    S12.box_room(prefix, at, w, d, h, wall, floor, ceil=ceil, lights=lights)
    wm = S12.gloss(prefix + "_wall", wall, 0.7, 0.0)
    rbox(prefix + "_FloorX", (w, ext, 0.4), at + V((0, -d / 2 - ext / 2, -0.2)), S12.gloss("plank_floor_" + prefix + "x", floor, 0.3, 0.3), r=0)
    for x_ in (-w / 2 - 0.2, w / 2 + 0.2): rbox(prefix + "_WallX", (0.4, ext, h), at + V((x_, -d / 2 - ext / 2, h / 2)), wm, r=0)
    rbox(prefix + "_CeilX", (w, ext, 0.4), at + V((0, -d / 2 - ext / 2, h + 0.2)), M(prefix + "_ceilx", ceil, 0.8), r=0)
    rbox(prefix + "_WallXS", (w + 0.8, 0.4, h), at + V((0, -d / 2 - ext - 0.2, h / 2)), wm, r=0)


def night_window(prefix, at, w=7.0, h=5.0, moon=900):
    K.img_plane(prefix + "_Win", IMG("window_night"), w, h, at + V((0, -0.23, 0)), emit=1.3)
    trim = S12.gloss("shop_trim", (250, 250, 246), 0.45, 0.1)
    rbox(prefix + "_WinFr", (w + 0.6, 0.3, h + 0.6), at, trim, r=0.05)
    rbox(prefix + "_WinMul", (0.25, 0.1, h), at + V((0, -0.3, 0)), trim, r=0.03)
    rbox(prefix + "_WinSill", (w + 1.2, 0.9, 0.3), at + V((0, -0.45, -h / 2 - 0.25)), trim, r=0.05)
    K.point_light(prefix + "_Moon", at + V((0, -3.5, 0.6)), (150, 180, 255), moon, 3.0)


def lamp_stand(prefix, at, col=(250, 210, 110), shade=(255, 226, 160), e=900):
    rbox(prefix + "_Night", (2.6, 2.6, 2.8), at + V((0, 0, 1.4)), S12.gloss(f"nightstand{col}", col, 0.4, 0.2), r=0.15)
    SL._cyl(prefix + "_LampB", at + V((0, 0, 3.3)), 0.35, 1.0, S12.gloss("lamp_base", (90, 140, 240), 0.4, 0.2), v=12)
    SL._cyl(prefix + "_LampS", at + V((0, 0, 4.4)), 0.9, 1.2, S12.done(K.glow("lamp_shade", shade, 2.5)), v=16)
    K.point_light(prefix + "_LampL", at + V((1.2, -1.6, 5.4)), (255, 206, 140), e, 1.2)


def double_bed(name, at, col=(120, 160, 230)):
    """Parents' bed 9 wide x 10 long, head at +Y; mattress top z ~2.3."""
    L_ = V(at); root = empty(name, L_); wd = S12.gloss("bed_wood", (196, 136, 86), 0.4, 0.2)
    objs = [rbox(name + "_Frame", (9.0, 10.0, 1.4), L_ + V((0, 0, 0.7)), wd, r=0.12), rbox(name + "_Head", (9.0, 0.6, 5.0), L_ + V((0, 5.0, 2.5)), wd, r=0.2),
            rbox(name + "_Mat", (8.6, 9.4, 0.9), L_ + V((0, 0, 1.85)), M("mattress", (250, 250, 250), 0.6), r=0.2),
            rbox(name + "_Blanket", (9.1, 6.0, 0.5), L_ + V((0, -1.8, 2.45)), S12.gloss(f"blanket{col}", col, 0.7, 0.0), r=0.2),
            rbox(name + "_PillowL", (3.4, 1.4, 0.7), L_ + V((-2.2, 3.6, 2.65)), S12.gloss("pillow", (252, 252, 255), 0.6, 0.1), r=0.3)]
    for o in objs: keep_parent(o, root)
    return root


if LOC == "hm":
    dummy()
    # ---------------- BATHROOM: mint tiles, white sink + mirror on the east wall, towels, bath mat
    room("BA", BA, 22, 14, 13, (170, 226, 214), (226, 232, 240), ceil=(246, 248, 250), lights=1900)
    rbox("BA_Band", (0.12, 14, 0.5), BA + V((10.93, 0, 3.2)), M("tile_band", (60, 140, 190), 0.5), r=0)
    pm = M("porcelain", (250, 250, 252), 0.25)
    rbox("BA_Sink", (2.4, 3.4, 0.8), BA + V((9.6, 1.0, 3.2)), pm, r=0.25)
    rbox("BA_SinkPost", (0.9, 0.9, 3.0), BA + V((10.0, 1.0, 1.5)), pm, r=0.1)
    rbox("BA_Tap", (0.8, 0.25, 0.25), BA + V((10.5, 1.0, 3.9)), M("chrome", (190, 196, 204), 0.25), r=0.08)
    rbox("BA_MirFr", (0.2, 4.4, 5.0), BA + V((10.9, 1.0, 7.0)), S12.gloss("mirror_fr", (250, 200, 90), 0.4, 0.2), r=0.06)
    rbox("BA_Mirror", (0.1, 3.8, 4.4), BA + V((10.78, 1.0, 7.0)), S12.gloss("mirror_glass", (200, 220, 236), 0.02, 1.0), r=0.02)
    rbox("BA_Tub", (9.0, 4.6, 2.6), BA + V((-5.0, 4.4, 1.3)), pm, r=0.6)
    rbox("BA_Towel", (0.3, 2.2, 3.2), BA + V((-10.8, -1.0, 6.0)), M("towel", (250, 170, 190), 0.8), r=0.1)
    rbox("BA_Mat", (4.0, 3.0, 0.06), BA + V((6.8, 0.6, 0.03)), M("bathmat", (120, 190, 240), 0.8), r=0.3)
    night_window("BA", BA + V((-2.0, 6.95, 8.4)), w=4.0, h=3.0, moon=300)
    room_lights("BA_Fill", 0.9)

    # ---------------- PARENTS' BEDROOM: lilac walls, double bed against the back wall, lamps, a moonlit window; a door on the west side
    room("PB", PB, 36, 24, 14, (196, 176, 236), (196, 140, 96), ceil=(236, 230, 246), lights=1800)
    PBED = double_bed("PB_Bed", PB + V((2.0, 6.4, 0)))
    lamp_stand("PB_L1", PB + V((-4.6, 10.0, 0))); lamp_stand("PB_L2", PB + V((8.6, 10.0, 0)))
    night_window("PB", PB + V((-11.0, 11.93, 8.6)))
    rbox("PB_Rug", (12, 7, 0.06), PB + V((2.0, -2.5, 0.03)), S12.gloss("rug_teal", (90, 190, 190), 0.8, 0), r=0.5)
    DW_ = PB + V((-17.9, -1.0, 0.0))                                  # door opening in the west wall, the hallway beyond
    rbox("PB_DoorFr", (0.5, 5.0, 8.4), DW_ + V((0.1, 0, 4.2)), S12.gloss("shop_trim", (250, 250, 246), 0.45, 0.1), r=0.05)
    rbox("PB_DoorGap", (0.3, 4.0, 7.8), DW_ + V((0.05, 0, 3.9)), M("hall_dark", (90, 70, 60), 0.9), r=0)
    room_lights("PB_Fill", 0.25); room_lights("PB_FaceFill", 0.35)

    # ---------------- cast
    hero = char2("hero"); mom = char2("mom"); dad = char2("dad"); dadpj = char2("dadpj")
    for J in (mom, dad, dadpj): keyhole(J, "KH_" + J["root"].name)
    away([hero, mom, dad, dadpj], 1)
    BRUSH = put(toothbrush("P_Brush"), FAR); BRUSH2 = put(toothbrush("P_Brush2"), FAR); PIL = put(pillow("P_Pillow"), FAR)
    tick("home sets + cast")

    # ---- 5 "Most people run down right at bedtime," dad brushing his teeth at the sink, freezes mid-brush
    k = 5; f0 = SF(k); f1 = SE(k); fz = f0 + 26
    DP5 = BA + V((3.0, -1.0, 0)); yaw5 = A.yaw_to((0.35, -1))
    BR5 = dict(shoulderR=(-62, 0, 30), elbowR=(-112, 0, 0), shoulderL=(-8, 0, -6), elbowL=(-20, 0, 0), neck=(-6, 0, 0))
    stand(dadpj, f0, DP5, yaw5, **BR5)
    for i, ff in enumerate(range(f0 + 2, fz, 4)): A.pose(dadpj, ff, shoulderR=(-62, 0, 30 + (8 if i % 2 else -8)), elbowR=(-112, 0, 0))
    run_down(dadpj, fz, droop=8)
    sc.frame_set(f0); bpy.context.view_layer.update(); mp = mouth_pt(dadpj, f0)
    grip1(BRUSH, dadpj, "R", f0, off=(0, 0, -0.1)); BRUSH.rotation_euler.x += math.radians(-60)
    show_only([BRUSH], [(f0, f1)])
    h5 = head_at(dadpj, f0)
    shot(k, fly(h5 + V((-1.2, -6.8, -0.4)), h5 + V((-1.0, -5.8, -0.4)), h5 + V((0.6, 0, -1.0)), h5 + V((0.6, 0, -0.9)), lens=(26, 27), e="inout", fstop=5.0))

    # ---- 6 "and that's how we sleep," the bedroom by moonlight: mom frozen with a pillow by the bed, dad frozen in the doorway
    k = 8; f0 = SF(k); f1 = SE(k)
    stand(mom, f0, PB + V((-7.0, 1.0, 0)), A.yaw_to((0.5, -1)), shoulderR=(-36, 0, 22), elbowR=(-60, 0, 0), shoulderL=(-36, 0, -22), elbowL=(-60, 0, 0), neck=(14, 0, 0), torso=(6, 0, 0))
    sc.frame_set(f0); bpy.context.view_layer.update()
    PIL.location = (hand_pt(mom, "R", f0) + hand_pt(mom, "L", f0)) / 2 + V((0, 0, 0.1)); PIL.rotation_euler = (0, 0, mom["root"].rotation_quaternion.to_euler().z)
    keep_parent(PIL, mom["torso"]); show_only([PIL], [(f0, f1)])
    stand(dadpj, f0, DW_ + V((1.6, 0, 0)), A.yaw_to((1, 0)), **dict(BR5, neck=(14, 0, 0)))
    grip1(BRUSH2, dadpj, "R", f0, off=(0, 0, -0.1)); show_only([BRUSH2], [(f0, f1)])
    for J in (mom, dadpj): freeze(J, f0, f1)
    c6 = PB + V((-10.0, 1.0, 3.6))
    shot(k, fly(c6 + V((4.0, -13.0, 1.6)), c6 + V((4.6, -16.0, 2.4)), c6, c6 + V((0, 0, 0.2)), lens=(24, 24), e="inout", fstop=6.0))
    tick("hm keys")


def front_door(prefix, at, w=4.4, h=8.0):
    """A front door in a back (north) wall: frame, a sunny outside picture behind the opening, the panel on a hinge (left edge)."""
    trim = S12.gloss("shop_trim", (250, 250, 246), 0.45, 0.1)
    for sx in (-1, 1): rbox(prefix + "_Jamb", (0.5, 0.7, h + 0.4), at + V((sx * (w / 2 + 0.25), -0.15, (h + 0.4) / 2)), trim, r=0.05)
    rbox(prefix + "_Head", (w + 1.0, 0.7, 0.5), at + V((0, -0.15, h + 0.45)), trim, r=0.05)
    K.img_plane(prefix + "_Out", IMG("window_view"), w + 0.4, h + 0.2, at + V((0, 0.9, h / 2)), emit=1.1)
    K.point_light(prefix + "_Sun", at + V((0, -2.0, h * 0.7)), (255, 240, 210), 900, 2.0)
    hg = empty(prefix + "_Hinge", at + V((-w / 2, 0, 0))); hg.rotation_mode = "XYZ"
    pn = rbox(prefix + "_Panel", (w - 0.12, 0.3, h - 0.06), at + V((0, 0.05, h / 2 + 0.06)), S12.gloss("front_door", (220, 80, 70), 0.35, 0.3), r=0.06)
    kn = SL._sphere(prefix + "_Knob", at + V((w / 2 - 0.6, -0.25, h * 0.45)), 0.22, brass_m(), seg=10)
    keep_parent(pn, hg); keep_parent(kn, hg)
    hg.rotation_euler = (0, 0, 0); hg.keyframe_insert("rotation_euler", frame=0)
    return hg


def blocks_tower(name, at, n=7, s=1.0):
    root = empty(name, V(at)); cols = [(240, 70, 80), (250, 200, 60), (80, 170, 240), (120, 210, 110), (250, 140, 60), (180, 120, 230), (240, 240, 240)]
    for i in range(n):
        o = rbox(f"{name}_B{i}", (1.0 * s, 1.0 * s, 1.0 * s), V(at) + V((0.08 * ((i % 3) - 1), 0, (0.5 + i) * s)), S12.gloss(f"toy{cols[i % 7]}", cols[i % 7], 0.35, 0.3),
                 r=0.1 * s, rot=(0, 0, math.radians(12 * ((i % 4) - 1.5))))
        keep_parent(o, root)
    return root


if LOC == "hm":
    # ---------------- THE HERO'S ROOM: sky-blue walls, his bed, a night lamp, the 2:00 clock, a moonlit window, toys
    room("KB", KB, 34, 24, 14, (150, 196, 250), (204, 150, 104), ceil=(214, 222, 250), lights=1800)
    KBED = kid_bed("KB_Bed", KB + V((-7.0, 6.4, 0.0)), 0, (250, 140, 40))
    lamp_stand("KB_L", KB + V((-12.0, 9.6, 0)))
    night_window("KB", KB + V((5.0, 11.93, 8.4)))
    CLK2, _ = K.img_plane("KB_Clock", IMG("clock_2am"), 4.0, 1.8, KB + V((-6.0, 11.7, 10.2)), emit=2.2)
    K.point_light("KB_ClockGlow", KB + V((-6.0, 10.6, 10.2)), (255, 80, 90), 160, 1.0)
    rbox("KB_Rug", (10, 7, 0.06), KB + V((4.0, -1.0, 0.03)), S12.gloss("rug_star", (250, 200, 80), 0.8, 0), r=0.5)
    rbox("KB_Rug2", (7.6, 5.0, 0.07), KB + V((4.0, -1.0, 0.04)), S12.gloss("rug_pink", (250, 140, 170), 0.8, 0), r=0.5)
    for i, (x, y, col) in enumerate(((9, -5, (240, 70, 80)), (10.4, -3.6, (70, 160, 240)), (1.5, -5.5, (250, 210, 60)), (12, 6, (120, 210, 110)))):
        rbox("KB_Toy", (1.0, 1.0, 1.0), KB + V((x, y, 0.5)), S12.gloss(f"toy{col}", col, 0.4, 0.2), r=0.15, rot=(0, 0, math.radians(20 * i)))
    rbox("KB_Shelf", (6.0, 1.6, 0.3), KB + V((12.0, 11.2, 7.0)), S12.gloss("shelf", (250, 220, 150), 0.4, 0.1), r=0.05)
    TOWER = blocks_tower("P_Tower", KB + V((4.0, 0.0, 0.07)), n=6)
    room_lights("KB_Fill", 0.3); room_lights("KB_FaceFill", 0.45)
    BED_Z = 2.3; BED_C = KB + V((-7.0, 6.4, 0.0))

    # ---------------- HALLWAY: butter walls, the front door in the back wall, a coat rack, a runner rug
    room("HL", HL, 30, 16, 14, (250, 222, 150), (190, 130, 90), ceil=(236, 220, 196), lights=1800)
    HDOOR = front_door("HL_Door", HL + V((2.0, 8.0, 0.0)))
    rbox("HL_Runner", (20, 4, 0.06), HL + V((0, 1.0, 0.03)), S12.gloss("runner_red", (200, 70, 80), 0.8, 0), r=0.1)
    rbox("HL_Rack", (0.4, 0.4, 8.0), HL + V((-9.0, 6.0, 4.0)), S12.gloss("rack", (150, 100, 60), 0.4, 0.1), r=0.1)
    for dz, col in ((7.0, (90, 150, 230)), (6.2, (240, 120, 60))): rbox("HL_Coat", (1.4, 0.8, 2.4), HL + V((-9.0, 5.6, dz - 1.2)), M(f"coat{col}", col, 0.7), r=0.3)
    MUG = put(mug("P_Mug"), FAR)

    # ---- 22 "I've never slept, not even one night." 2:00 a.m.: the hero on the rug, wide awake, puts the last block on a tower
    k = 28; f0 = SF(k); f1 = SE(k)
    sit_floor(hero, f0, KB + V((4.0, -3.2, 0)), 0.0, shoulderR=(-60, 0, 10), elbowR=(-40, 0, 0), shoulderL=(-30, 0, -10), elbowL=(-40, 0, 0))
    move(hero, f0 + 8, 10, shoulderR=(-130, 0, 6), elbowR=(-30, 0, 0))
    move(hero, f0 + 30, 8, shoulderR=(-70, 0, 6), elbowR=(-40, 0, 0))
    BLK = rbox("P_LastBlock", (1.0, 1.0, 1.0), FAR, S12.gloss("toy(240, 70, 80)", (240, 70, 80), 0.35, 0.3), r=0.1)
    tz_ = TOWER.location.z + 6.5
    for ff, p in ((f0, hand_pt(hero, "R", f0) + V((0, -0.3, 0.3))), (f0 + 18, TOWER.location + V((0, 0, 6.6))), (f1, TOWER.location + V((0, 0, 6.5)))):
        BLK.location = p; BLK.keyframe_insert("location", frame=ff)
    show_only([BLK], [(f0, f1)])
    h22 = head_at(hero, f0)
    shot(k, fly(h22 + V((3.0, -10.0, 2.6)), h22 + V((2.4, -8.0, 2.0)), h22 + V((-1.0, 3.0, 0.6)), h22 + V((-0.6, 2.0, 0.2)), lens=(24, 25), e="inout", fstop=6.0))

    # ---- 26 "Now dad winds her twice a day," the hallway: dad cranks mom with both hands; mom with a coffee mug, tired eyes
    k = 32; f0 = SF(k); f1 = SE(k)
    MP26 = HL + V((-2.0, 0.0, 0))
    stand(mom, f0, MP26, A.yaw_to((1, -0.6)), shoulderR=(-50, 0, 20), elbowR=(-70, 0, 0), shoulderL=(-4, -6, 0), torso=(8, 0, 0), neck=(12, 0, 0))
    sc.frame_set(f0); bpy.context.view_layer.update(); grip1(MUG, mom, "R", f0, off=(0, 0, 0.05)); show_only([MUG], [(f0, SE(33))])
    K26 = key_in(wkey("P_Key26", s=1.1), mom, f0, f1)
    wind_stance(dad, mom, f0, spread=14)
    crank(K26, mom, f0 + 2, n=(f1 - f0 - 4) // 7, gap=7, Wd=dad, jolt=0.08)
    mid26 = (head_at(mom, f0) + head_at(dad, f0)) / 2
    shot(k, fly(mid26 + V((3.0, -9.0, -0.6)), mid26 + V((2.6, -7.6, -0.6)), mid26 + V((0, 0, -0.8)), mid26 + V((0, 0, -0.8)), lens=(26, 27), e="inout", fstop=5.6))

    # ---- 27 "just so she can keep up with me." the door flies open, the hero shoots out; mom dashes after him (coffee still in hand)
    k = 33; f0 = SF(k); f1 = SE(k)
    away([dad], f0)
    DOOR_P = HL + V((2.0, 8.0, 0.0))
    HDOOR.rotation_euler = (0, 0, 0); HDOOR.keyframe_insert("rotation_euler", frame=f0)
    HDOOR.rotation_euler = (0, 0, math.radians(-100)); HDOOR.keyframe_insert("rotation_euler", frame=f0 + 5)
    run_pose(hero, f0, f0 + 14, HL + V((-8.0, -1.0, 0)), DOOR_P + V((0, 2.6, 0)), period=8)
    run_pose(mom, f0 + 6, f1 + 4, MP26, DOOR_P + V((0, 1.2, 0)), period=10, arms=50)
    hide_after = f0 + 15; s0h = tuple(hero["root"].scale)
    A.scale(hero["root"], hide_after - 1, s0h, "CONSTANT"); A.scale(hero["root"], hide_after, (0.0001,) * 3, "CONSTANT"); A.scale(hero["root"], f1 + 1, s0h, "CONSTANT")
    shot(k, fly(HL + V((0.0, -16.0, 7.0)), HL + V((0.5, -14.5, 6.6)), HL + V((0.0, 2.0, 4.0)), HL + V((1.0, 3.0, 4.0)), lens=(22, 23), e="inout", fstop=7.0))
    tick("hm keys 22-27")

if LOC == "hm":
    # ================= ACT 7: 2 a.m. =================
    BED_EDGE = BED_C + V((2.6, -1.0, BED_Z + 0.2))                       # mom sits on the bed's open side (+X), facing +X/-Y
    HERO_BED = BED_C + V((-0.4, 0.6, BED_Z + 0.25))                      # the hero sits up in bed, legs under the blanket
    KEY_NS = KB + V((-12.0, 9.6, 2.9))                                   # a brass key on the nightstand
    KNS = put(wkey("P_KeyNS", s=1.0), KEY_NS + V((0, 0, 0.2))); KNS.rotation_euler = (0, 0, math.radians(90))
    # ---- 75 "That night at 2 a.m., mom sat on my bed." the 2:00 clock; the hero wide awake in bed; mom comes in and sits on the edge
    k = 81; f0 = SF(k); f1 = SE(k); fsit = f0 + 34
    sit_at(hero, f0, HERO_BED, 160.0, straight=True, shoulderR=(-40, 0, 10), elbowR=(-40, 0, 0), shoulderL=(-40, 0, -10), elbowL=(-40, 0, 0))
    walk_w(mom, f0, fsit - 4, KB + V((8.0, -6.0, 0)), BED_EDGE + V((2.0, -1.4, -BED_Z - 0.2)), period=20, arms=10)
    sit_at(mom, fsit, BED_EDGE, 120.0, shoulderR=(-20, 0, 10), elbowR=(-40, 0, 0), shoulderL=(-20, 0, -10), elbowL=(-40, 0, 0))
    c75 = BED_C + V((1.0, -1.0, 4.0))
    shot(k, fly(c75 + V((8.0, -20.0, 4.0)), c75 + V((5.0, -15.0, 2.6)), c75 + V((0, 2.0, 1.0)), c75 + V((0, 0, 0)), lens=(22, 24), e="inout", fstop=6.0))
    # ---- 76 "She used to wonder why she got the only kid without a keyhole." mom strokes his hair, tender; he looks up at her
    k = 82; f0 = SF(k); f1 = SE(k)
    sit_at(hero, f0, HERO_BED, 160.0, straight=True, shoulderR=(-40, 0, 10), elbowR=(-40, 0, 0), shoulderL=(-40, 0, -10), elbowL=(-40, 0, 0), neck=(-10, 0, 20))
    sit_at(mom, f0, BED_EDGE, 120.0, shoulderL=(-20, 0, -10), elbowL=(-40, 0, 0), torso=(8, 0, -12), neck=(10, 0, -20))
    move(mom, f0 + 4, 14, shoulderR=(-130, 0, 40), elbowR=(-60, 0, 0))
    for i, ff in enumerate(range(f0 + 20, f1, 14)): A.pose(mom, ff, shoulderR=(-130, 0, 40 + (8 if i % 2 else 0)), elbowR=(-60, 0, 0))
    m76 = (head_at(mom, f0) + head_at(hero, f0)) / 2
    shot(k, fly(m76 + V((6.0, -6.4, 0.6)), m76 + V((5.0, -5.4, 0.4)), m76 + V((0, 0, -0.6)), m76 + V((0, 0, -0.6)), lens=(26, 28), e="inout", fstop=4.5))
    # ---- 77 "Now she knows." CLOSE mom: a proud smile with a tear (peak 2)
    k = 83; f0 = SF(k); f1 = SE(k)
    sit_at(mom, f0, BED_EDGE, 120.0, shoulderR=(-130, 0, 40), elbowR=(-60, 0, 0), torso=(8, 0, -12), neck=(-2, 0, -20))
    shot(k, talk(mom, f0, az=-30, d=4.4, h=0.3, push=0.5, lens=(32, 34), tz=-0.3, fstop=3.0))
    # ---- 78 "Then I asked if she wanted to play tag." the hero bounces on the bed and taps mom's shoulder; mom's eyes widen
    k = 84; f0 = SF(k); f1 = SE(k)
    sit_at(mom, f0, BED_EDGE, 120.0, shoulderR=(-20, 0, 10), elbowR=(-40, 0, 0), shoulderL=(-20, 0, -10), elbowL=(-40, 0, 0))
    HK78 = HERO_BED + V((0.8, -0.2, -0.25))
    stand(hero, f0, HK78 - V((0, 0, 0.0)), yaw_to(HK78, BED_EDGE), **PZ.full_for(hero, "cheer"))
    for i, ff in enumerate(range(f0, f1, 8)): A.loc(hero["root"], ff, HK78 + V((0, 0, 0.6 if i % 2 else 0.0)))
    move(hero, f0 + 22, 6, shoulderR=(-95, 0, 0), elbowR=(-10, 0, 0))
    react(mom, f0 + 26, "shock", feet=False)
    m78 = (head_at(mom, f0) + head_at(hero, f0)) / 2
    shot(k, fly(m78 + V((7.0, -7.0, 0.6)), m78 + V((6.0, -6.0, 0.6)), m78 + V((0, 0, -0.8)), m78 + V((0, 0, -0.8)), lens=(24, 26), e="inout", fstop=5.0))
    # ---- 79 "She sighed and turned around." mom sighs (shoulders drop), stands and turns her back to him; he grabs the key off the nightstand
    k = 85; f0 = SF(k); f1 = SE(k)
    MS79 = BED_EDGE + V((1.8, -1.6, -BED_Z - 0.2))
    stand(mom, f0, MS79, 120.0, **PZ.full_for(mom, "tired"))
    turn(mom, f0 + 14, 120.0 + 170.0, dur=12)
    stand(hero, f0, HK78, yaw_to(HK78, KEY_NS), shoulderR=(-60, 0, 0))
    move(hero, f0 + 6, 8, shoulderR=(-80, 0, -20), elbowR=(-10, 0, 0))
    sc.frame_set(f0 + 14); bpy.context.view_layer.update()
    KNS.keyframe_insert("location", frame=f0 + 13); key_interp(KNS, f0 + 13, "CONSTANT")
    grip_f = f0 + 14; KH79 = wkey("P_KeyHand", s=1.0); grip1(KH79, hero, "R", grip_f, off=(0, 0, -0.1)); show_only([KH79], [(grip_f, SE(85))])
    A.scale(KNS, grip_f - 1, (1, 1, 1), "CONSTANT"); A.scale(KNS, grip_f, (0, 0, 0), "CONSTANT")
    m79 = (head_at(mom, f0) + head_at(hero, f0)) / 2
    shot(k, fly(m79 + V((4.0, -11.0, 1.0)), m79 + V((3.4, -9.6, 0.8)), m79 + V((0, 0, -1.0)), m79 + V((0, 0, -1.0)), lens=(24, 25), e="inout", fstop=5.6))
    # ---- 80 "Wind me up." mom over her shoulder, tired and loving; the hero puts the key in: crank - she switches on, he laughs and runs,
    #      she chases him round the room (tag at 2 a.m.); the camera pulls back (music up)
    k = 86; f0 = SF(k); f1 = SE(k); fk = f0 + 26; fon = f0 + 46
    stand(mom, f0, MS79, 290.0, **dict(PZ.full_for(mom, "relaxed"), neck=(0, 0, 60)))
    K80 = key_in(wkey("P_Key80"), mom, fk, f1)
    wind_stance(hero, mom, f0, spread=14)
    crank(K80, mom, fk, n=2, gap=8, Wd=hero, jolt=0.08)
    switch_on(mom, fon, "cheer", hop=0.4)
    fr0 = fon + 14
    run_pose(hero, fr0, fr0 + 24, hero["root"].location.copy() if False else MS79 + V((2.6, 1.0, 0)), KB + V((8.0, -6.0, 0)), period=8)
    run_pose(mom, fr0 + 8, f1, MS79, KB + V((6.0, -3.0, 0)), period=10, arms=50)
    run_pose(hero, fr0 + 24, f1, KB + V((8.0, -6.0, 0)), KB + V((12.0, 4.0, 0)), period=8)
    hm80 = head_at(mom, f0)
    shot(k, path([(0.0, hm80 + V((4.2, -5.0, 0.2)), hm80 + V((0, 0, -0.5)), 30, 0, "inout"),
                  (0.35, hm80 + V((4.6, -6.0, 0.4)), hm80 + V((0, 0, -0.8)), 30, 0, "inout"),
                  (1.0, KB + V((2.0, -24.0, 10.0)), KB + V((2.0, 0.0, 3.0)), 22, 0, "inout")], fstop=6.0))
    tick("hm keys 75-80")
