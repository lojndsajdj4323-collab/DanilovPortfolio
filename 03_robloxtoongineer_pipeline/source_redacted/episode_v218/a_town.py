# ================================================================== TOWN blend "tw": our street (houses with doors, walks, lawns, a corner
# with a street lamp), later the square (fountain, clock tower, police station, the gold truck), the river + bridge, station rooms.
ST = V((0.0, 0.0, 0.0))            # street along +Y at x = 0: road 22 wide, walks at x = +-14.3, houses at x = +-28 facing the road
NH = 5                             # houses per side
SQ = V((0.0, 210.0, 0.0))          # the square (fountain centre)
CORNER = V((0.0, -64.0, 0.0))      # cross street (along X) at y = -64: dad's corner, the lamp at (12.6, -50)
DECOR = []                         # trees, lamps, mailboxes, pickets on the street (can be hidden per shot)
DOORS = {}                         # (side, i) -> dict(door=threshold point, out=unit vector to the street, yaw_out)


def town_street():
    P = lambda x, y, z=0.0: ST + V((x, y, z)); r = random.Random(11)
    rbox("TW_Lawn", (2600, 2600, 1), P(0, 0, -0.5), M("lawn", (96, 178, 74), 0.9), r=0)
    rbox("TW_Road", (22, 1200, 0.1), P(0, 300, 0.0), M("road_asphalt", (72, 74, 84), 0.85), r=0)
    for s in (-1, 1):
        rbox("TW_Curb", (0.8, 1200, 0.5), P(s * 11.4, 300, 0.2), M("conc", (205, 202, 196), 0.85), r=0.06)
        rbox("TW_Walk", (5, 1200, 0.3), P(s * 14.3, 300, 0.1), M("conc", (205, 202, 196), 0.85), r=0)
    for i in range(60):
        y = -40 + i * 12
        if abs(y - CORNER.y) > 14 and not (150 < y < 290): rbox("TW_Dash", (0.5, 4.5, 0.03), P(0, y, 0.06), M("road_line", (250, 226, 110), 0.6), r=0)
    # the cross street (dad's corner)
    rbox("TW_XRoad", (600, 22, 0.105), P(0, CORNER.y, 0.0), M("road_asphalt", (72, 74, 84), 0.85), r=0)
    for s in (-1, 1):
        rbox("TW_XCurb", (600, 0.8, 0.5), P(0, CORNER.y + s * 11.4, 0.2), M("conc", (205, 202, 196), 0.85), r=0.06)
        for sx in (-1, 1): rbox("TW_XWalk", (290, 5, 0.3), P(sx * 156, CORNER.y + s * 14.3, 0.1), M("conc", (205, 202, 196), 0.85), r=0)
    for k_ in range(-4, 5):
        for s in (-1, 1): rbox("TW_Zebra", (2.0, 4.6, 0.03), P(k_ * 2.4, CORNER.y + s * 15.5, 0.08), M("road_white", (250, 250, 250), 0.6), r=0)
    protos = [B.house_proto(k_, at=(0, 0, -300 - k_ * 40)) for k_ in range(5)]
    trees = [B.tree_proto("round"), B.tree_proto("pine")]; lamp = B.lamp_proto(); mb = B.mailbox_proto(); pick = B.picket_proto()
    bush = B.bush_proto()
    for o in [x[0] for x in protos] + trees + [lamp, mb, pick, bush]: o.hide_render = True; o.hide_viewport = True
    houses = []; before_dec = set(bpy.data.objects)
    for s in (-1, 1):
        for i in range(NH):
            y = -30 + i * 34 + (s + 1) * 6; k_ = (i * 2 + (s + 1)) % 5
            hp_ = P(s * 28, y); rz = math.radians(-90 * s)
            houses.append(B.place(protos[k_][0], hp_, rz=rz))
            dl = protos[k_][1]                                   # guest point at the door, house-local
            c, sn = math.cos(rz), math.sin(rz)
            door = hp_ + V((dl.x * c - (-0.1) * sn, dl.x * sn + (-0.1) * c, B.FOUND))
            guest = hp_ + V((dl.x * c - dl.y * sn, dl.x * sn + dl.y * c, 0))
            out = V((-s, 0, 0))
            DOORS[(s, i)] = dict(door=door, guest=guest, out=out, yaw_out=A.yaw_to((out.x, out.y)), house=hp_)
            B.place(trees[i % 2], P(s * 19.5, y + 16), rz=r.uniform(0, 6), s=1.25)
            if i % 2: B.place(lamp, P(s * 12.4, y + 9), rz=math.radians(90 * s))
            B.place(mb, P(s * 12.6, y - 7, 0.3), rz=math.radians(-90 * s)); B.place(pick, P(s * 17, y + 3), rz=math.radians(90))
    # dad's corner: a lamp on the corner of the walks
    B.place(lamp, P(12.6, CORNER.y + 13.4), rz=math.radians(90))
    for x in (-60, -40, 40, 60): B.place(trees[0], P(x, CORNER.y - 26), rz=r.uniform(0, 6), s=1.2)
    for k_, x in enumerate((-52, 52)):
        hp_ = P(x, CORNER.y - 40); houses.append(B.place(protos[(k_ + 3) % 5][0], hp_, rz=0))
    DECOR[:] = [o for o in bpy.data.objects if o not in before_dec and o not in houses]
    B.surroundings(P(0, 150), r0=360, r1=1300, n_trees=120, seed=5, protos=trees)
    PL.clouds(P(0, 900))
    return houses


def porch(name, D_, col=(250, 250, 246), roof=(120, 150, 200)):
    """A front porch on the door: a wooden deck (z 0.86), white posts, a railing with a gap at the steps, a little roof."""
    out = D_["out"]; side = rot_z(out, 90); d0 = D_["door"].copy(); d0.z = 0
    wd = S12.gloss("porch_deck", (196, 150, 110), 0.5, 0.1); wm = S12.gloss(f"porch_white{col}", col, 0.45, 0.1)
    c = d0 + out * 1.9
    objs = [rbox(name + "_Deck", (abs(out.x) * 3.6 + abs(side.x) * 8.0, abs(out.y) * 3.6 + abs(side.y) * 8.0, 0.86), c + V((0, 0, 0.43)), wd, r=0.05)]
    for u in (-3.8, 3.8):
        p = c + out * 1.6 + side * u
        objs.append(rbox(name + "_Post", (0.35, 0.35, 8.4), p + V((0, 0, 4.9)), wm, r=0.06))
        for v in (-1.6, 0.0):
            objs.append(rbox(name + "_RailS", (abs(out.x) * 1.8 + 0.18, abs(out.y) * 1.8 + 0.18, 0.18), c + side * u + out * (v + 0.8) + V((0, 0, 2.6)), wm, r=0.04))
    for u0, u1 in ((-3.8, -1.6), (1.6, 3.8)):
        L_ = u1 - u0; mid = c + out * 1.6 + side * ((u0 + u1) / 2)
        objs.append(rbox(name + "_Rail", (abs(side.x) * L_ + 0.18, abs(side.y) * L_ + 0.18, 0.2), mid + V((0, 0, 2.6)), wm, r=0.04))
        for k_ in range(4):
            q = c + out * 1.6 + side * (u0 + (k_ + 0.5) * L_ / 4)
            objs.append(rbox(name + "_Bal", (0.14, 0.14, 1.7), q + V((0, 0, 1.75)), wm, r=0.03))
    objs.append(rbox(name + "_Roof", (abs(out.x) * 4.4 + abs(side.x) * 9.2, abs(out.y) * 4.4 + abs(side.y) * 9.2, 0.4), c + out * 0.2 + V((0, 0, 9.3)),
                     S12.gloss(f"porch_roof{roof}", roof, 0.5, 0.1), r=0.08))
    objs.append(rbox(name + "_Step", (abs(out.x) * 1.2 + abs(side.x) * 3.0, abs(out.y) * 1.2 + abs(side.y) * 3.0, 0.43), c + out * 2.4 + V((0, 0, 0.215)), wd, r=0.04))
    return objs


def flower_bed(name, a, b, seed=1):
    """A soil bed from a to b with colourful flower clusters and green leaves."""
    a, b = V(a), V(b); d = b - a; L_ = d.length; u = d.normalized(); n = V((-u.y, u.x, 0)); rr = random.Random(seed)
    rbox(name + "_Soil", (abs(u.x) * L_ + abs(n.x) * 1.6 + 0.01, abs(u.y) * L_ + abs(n.y) * 1.6 + 0.01, 0.3), (a + b) / 2 + V((0, 0, 0.15)), M("soil", (110, 76, 52), 0.9), r=0.1)
    cols = [(250, 90, 120), (255, 200, 60), (250, 250, 250), (200, 110, 240), (255, 140, 60)]
    k_ = 0; t = 0.4
    while t < L_ - 0.3:
        p = a + u * t + n * rr.uniform(-0.4, 0.4)
        SL._sphere(name + "_Leaf", p + V((0, 0, 0.55)), 0.42, M("leafy", (70, 160, 70), 0.8), sc=(1, 1, 0.7), seg=8)
        col = cols[(k_ + seed) % len(cols)]
        for j in range(3):
            SL._sphere(name + "_Fl", p + V((rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), 0.95 + rr.uniform(0, 0.25))), 0.16, S12.gloss(f"flower{col}", col, 0.5, 0.1), seg=8)
        t += 0.9; k_ += 1


def bike(name, at, rz, col=(240, 70, 70)):
    root = empty(name, V(at)); root.rotation_mode = "XYZ"; fm = S12.gloss(f"bike{col}", col, 0.3, 0.4); tm = M("tyre", (30, 30, 36), 0.6)
    for y in (-1.1, 1.1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.75, minor_radius=0.1, location=V(at) + V((0, y, 0.85)), rotation=(0, math.radians(90), 0))
        t = bpy.context.object; t.name = name + "_Wheel"; t.data.materials.append(tm); keep_parent(t, root)
    for (a, b) in (((0, -1.1, 0.85), (0, 0.2, 1.8)), ((0, 0.2, 1.8), (0, 1.1, 0.85)), ((0, -0.6, 1.9), (0, 0.4, 1.9)), ((0, -1.0, 2.2), (0, -0.9, 1.4))):
        a, b = V(at) + V(a), V(at) + V(b); o = SL._cyl(name + "_Bar", (a + b) / 2, 0.07, (b - a).length, fm, v=8)
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (b - a).to_track_quat("Z", "Y"); keep_parent(o, root)
    keep_parent(rbox(name + "_Seat", (0.3, 0.7, 0.15), V(at) + V((0, 0.3, 2.0)), M("seat", (40, 40, 46), 0.6), r=0.05), root)
    root.rotation_euler = (0, math.radians(12), math.radians(rz))
    return root


def trash_bin(name, at, col=(60, 140, 90)):
    m = S12.gloss(f"bin{col}", col, 0.4, 0.2)
    rbox(name, (1.4, 1.4, 2.4), V(at) + V((0, 0, 1.2)), m, r=0.15); rbox(name + "_Lid", (1.5, 1.5, 0.25), V(at) + V((0, 0, 2.5)), m, r=0.08)


def hydrant(name, at):
    m = S12.gloss("hydrant", (230, 50, 50), 0.3, 0.4)
    SL._cyl(name, V(at) + V((0, 0, 0.8)), 0.35, 1.6, m, v=14); SL._sphere(name + "_Top", V(at) + V((0, 0, 1.6)), 0.38, m, seg=10)
    SL._cyl(name + "_Nz", V(at) + V((0, 0, 1.1)), 0.15, 1.0, m, rot=(0, math.radians(90), 0), v=10)


def gnome(name, at, rz=0):
    root = empty(name, V(at)); root.rotation_mode = "XYZ"
    for p, r_, col, sc_ in (((0, 0, 0.45), 0.36, (60, 110, 220), (1, 1, 1.2)), ((0, -0.05, 0.95), 0.24, (250, 210, 180), (1, 1, 1)),
                            ((0, 0, 1.05), 0.28, (250, 250, 250), (1, 0.8, 0.9))):
        keep_parent(SL._sphere(name + "_P", V(at) + V(p), r_, S12.gloss(f"gnome{col}", col, 0.4, 0.2), sc=sc_, seg=10), root)
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.26, radius2=0.0, depth=0.8, location=V(at) + V((0, 0, 1.5)))
    c = bpy.context.object; c.name = name + "_Hat"; c.data.materials.append(S12.gloss("gnome_hat", (230, 40, 50), 0.4, 0.2)); keep_parent(c, root)
    root.rotation_euler = (0, 0, math.radians(rz))


CAR_COLS = [(240, 80, 70), (90, 170, 230), (250, 200, 60), (120, 200, 120), (250, 250, 250), (180, 120, 230)]


def car(name, at, rz, col):
    A_ = V(at); root = empty(name, A_); root.rotation_mode = "XYZ"
    bd = S12.gloss(f"car{col}", col, 0.25, 0.7)
    objs = [rbox(name + "_Body", (9.0, 4.2, 2.0), A_ + V((0, 0, 1.6)), bd, r=0.5), rbox(name + "_Cab", (5.0, 3.8, 1.8), A_ + V((-0.4, 0, 3.3)), bd, r=0.6),
            rbox(name + "_Glass", (5.1, 3.6, 1.2), A_ + V((-0.4, 0, 3.4)), S12.gloss("car_glass", (120, 170, 220), 0.1, 0.8), r=0.4)]
    for sx in (-3.0, 3.0):
        for sy in (-2.1, 2.1): objs.append(SL._cyl(name + "_Wh", A_ + V((sx, sy, 0.9)), 0.9, 0.6, M("tyre", (30, 30, 36), 0.6), rot=(math.radians(90), 0, 0), v=16))
    for o in objs: keep_parent(o, root)
    root.rotation_euler = (0, 0, math.radians(rz))
    return root


def dress_street():
    """V218 v2: the street gets lived-in: porches, flower beds, fences, parked cars, bikes, bins, hydrants, gnomes, more trees."""
    rr = random.Random(21); P = lambda x, y, z=0.0: ST + V((x, y, z))
    for (s_, i_), D_ in DOORS.items():
        porch(f"PO{s_}{i_}", D_, roof=[(120, 150, 200), (200, 110, 90), (110, 170, 140), (160, 120, 200), (90, 120, 160)][i_ % 5])
        hx = D_["house"]
        flower_bed(f"FB{s_}{i_}a", V((hx.x + (-s_) * 1.0, D_["door"].y - 11.5, 0)), V((hx.x + (-s_) * 1.0, D_["door"].y - 5.0, 0)), seed=i_ + (s_ + 1))
        flower_bed(f"FB{s_}{i_}b", V((hx.x + (-s_) * 1.0, D_["door"].y + 5.0, 0)), V((hx.x + (-s_) * 1.0, D_["door"].y + 9.5, 0)), seed=i_ + 3)
        if (i_ + s_) % 2 == 0: bike(f"BK{s_}{i_}", V((hx.x + (-s_) * 6.0, D_["door"].y + 7.0, 0)), 90 + rr.uniform(-20, 20), CAR_COLS[(i_ + 2) % 6])
        trash_bin(f"BN{s_}{i_}", V((s_ * 17.6, D_["door"].y - 9.0, 0)), [(60, 140, 90), (70, 110, 200)][i_ % 2])
        if i_ % 2: gnome(f"GN{s_}{i_}", V((hx.x + (-s_) * 3.2, D_["door"].y + 4.2, 0)), rz=90 * s_)
    for k_, (x, y) in enumerate(((8.8, -14.0), (-8.8, 92.0), (8.8, 118.0), (-8.8, -40.0))):
        car(f"CarP{k_}", V((x, y, 0)), 90 if x > 0 else -90, CAR_COLS[k_ % 6])
    for y in (-26.0, 60.0, 96.0): hydrant(f"HY{y}", V((12.0, y, 0.25)))
    tr = B.tree_proto("round"); tr.hide_render = True; tr.hide_viewport = True
    for s_ in (-1, 1):
        for y in (-44, -8, 26, 62, 96):
            B.place(tr, P(s_ * 40.0, y + rr.uniform(-4, 4)), rz=rr.uniform(0, 6), s=rr.uniform(1.2, 1.6))


DRESS_PRE = ("PO", "FB", "BK", "BN", "GN", "HY", "CarP")


def clear_box(x0, x1, y0, y1, f0, f1):
    """Street decor and dressing (trees, pickets, lamps, mailboxes, porches, beds, bikes, bins, cars) with its origin inside the box
    is hidden in [f0, f1] (it blocked a camera path)."""
    n = 0; objs = list(DECOR) + [o for o in bpy.data.objects if o.name.startswith(DRESS_PRE) and o.parent is None]
    for o in objs:
        p = o.matrix_world.translation
        if x0 <= p.x <= x1 and y0 <= p.y <= y1:
            if "base_scale" not in o: o["base_scale"] = list(o.scale)
            s0 = tuple(o["base_scale"])
            A.scale(o, 0, s0, "CONSTANT"); A.scale(o, f0, (0, 0, 0), "CONSTANT"); A.scale(o, f1 + 1, s0, "CONSTANT"); n += 1
    return n


def door_pair(side, i, gap=2.4):
    """A mom winding a kid at the door of house (side, i): the kid stands on the path facing the street, the mom behind him."""
    D_ = DOORS[(side, i)]; out = D_["out"]
    kid = D_["guest"] + out * (1.6 + gap); kid.z = 0.0
    return kid, D_["yaw_out"]


RV = V((0.0, 330.0, 0.0))          # the river along X at y = 330 (30 wide), the road bridge over it
PS = V((700.0, 0.0, 0.0))          # police station room (the chief's desk), open to -Y
PI = V((800.0, 0.0, 0.0))          # interrogation room
FR = 5.6                           # fountain rim radius (rim top z 1.6); the chase ring r = 8.6


def fountain2(name, at):
    A_ = V(at); st = S12.gloss("fountain_stone", (226, 222, 236), 0.45, 0.2)
    wat = S12.gloss("fountain_water", (90, 190, 250), 0.05, 0.9)
    SL._cyl(name + "_Rim", A_ + V((0, 0, 0.8)), FR, 1.6, st, v=64)
    SL._cyl(name + "_Water", A_ + V((0, 0, 1.45)), FR - 0.6, 0.1, wat, v=64)
    SL._cyl(name + "_Col", A_ + V((0, 0, 3.2)), 0.7, 3.4, st, v=24)
    SL._cyl(name + "_Bowl", A_ + V((0, 0, 4.9)), 2.4, 0.6, st, v=40)
    SL._cyl(name + "_BowlW", A_ + V((0, 0, 5.22)), 2.0, 0.08, wat, v=40)
    SL._cyl(name + "_Top", A_ + V((0, 0, 6.0)), 0.4, 1.6, st, v=16)
    SL._sphere(name + "_Spout", A_ + V((0, 0, 7.0)), 0.55, S12.gloss("spout", (150, 220, 255), 0.05, 0.9), seg=16)
    for a in range(0, 360, 45):                                      # water arcs (small droplets)
        for j in range(4):
            r_ = 0.8 + j * 0.45; z = 6.8 - j * j * 0.28
            SL._sphere(name + "_Drop", A_ + V((math.cos(math.radians(a)) * r_, math.sin(math.radians(a)) * r_, z)), 0.16, wat, seg=8)


def clock_tower(name, at):
    A_ = V(at); w = S12.gloss("tower_wall", (236, 196, 150), 0.6, 0.0); tr = S12.gloss("tower_trim", (250, 246, 236), 0.45, 0.1)
    rbox(name + "_Base", (11, 11, 34), A_ + V((0, 0, 17)), w, r=0.2)
    for z in (12.0, 24.0): rbox(name + "_Band", (11.6, 11.6, 0.8), A_ + V((0, 0, z)), tr, r=0.1)
    rbox(name + "_Top", (12.4, 12.4, 1.2), A_ + V((0, 0, 34.6)), tr, r=0.1)
    o = B.prism_roof(name + "_Roof", 12.4, 12.4, 7.0, 35.2, S12.gloss("tower_roof", (70, 110, 180), 0.5, 0.1), A_ + V((0, -6.2, 0)))
    face, _ = K.img_plane(name + "_Face", IMG("tower_clock"), 8.0, 8.0, A_ + V((0, -5.56, 28.0)), emit=0.6, alpha=True)
    rbox(name + "_Ring", (9.0, 0.3, 9.0), A_ + V((0, -5.45, 28.0)), tr, r=4.0)
    hm = S12.gloss("clock_hand", (40, 36, 32), 0.4, 0.1)
    piv_m = empty(name + "_MinP", A_ + V((0, -5.72, 28.0))); piv_m.rotation_mode = "XYZ"
    piv_h = empty(name + "_HourP", A_ + V((0, -5.68, 28.0))); piv_h.rotation_mode = "XYZ"
    keep_parent(rbox(name + "_Min", (0.3, 0.1, 3.4), A_ + V((0, -5.72, 29.5)), hm, r=0.05), piv_m)
    keep_parent(rbox(name + "_Hour", (0.4, 0.1, 2.3), A_ + V((0, -5.68, 28.95)), hm, r=0.05), piv_h)
    piv_h.rotation_euler = (0, math.radians(-60), 0)
    rbox(name + "_Door", (4.0, 0.3, 7.0), A_ + V((0, -5.6, 3.5)), S12.gloss("tower_door", (120, 70, 50), 0.4, 0.1), r=0.05)
    return dict(minute=piv_m, hour=piv_h)


def facade(name, at, w, d, h, col, sign_img, face=1, door_col=(60, 110, 180)):
    """A public building on the square: box with its front facing +X (face=1) or -X; a recessed lit doorway, windows, a sign."""
    A_ = V(at); fx = A_.x + face * d / 2
    rbox(name + "_Body", (d, w, h), A_ + V((0, 0, h / 2)), S12.gloss(name + "_wall", col, 0.6, 0.0), r=0.15)
    rbox(name + "_Cornice", (d + 1.0, w + 1.0, 1.0), A_ + V((0, 0, h + 0.5)), S12.gloss("cornice", (250, 246, 236), 0.45, 0.1), r=0.1)
    pl, _ = K.img_plane(name + "_Sign", IMG(sign_img), 12.0, 3.0, V((fx + face * 0.06, A_.y, h - 3.0)), rot=(math.radians(90), 0, math.radians(90 * face)), emit=0.4)
    # recessed doorway: a lit little hall behind the opening (never a white slab)
    rbox(name + "_DoorHole", (2.0, 5.0, 7.6), V((fx - face * 0.9, A_.y, 3.8)), S12.gloss("hall_in", (250, 230, 190), 0.6, 0.0), r=0.02)
    K.point_light(name + "_HallL", V((fx + face * 1.5, A_.y, 6.0)), (255, 230, 190), 300, 1.0)
    for sy in (-1, 1): rbox(name + "_Jamb", (0.8, 0.7, 8.2), V((fx + face * 0.1, A_.y + sy * 2.85, 4.1)), S12.gloss("cornice", (250, 246, 236), 0.45, 0.1), r=0.05)
    rbox(name + "_Lintel", (0.8, 6.4, 0.8), V((fx + face * 0.1, A_.y, 8.2)), S12.gloss("cornice", (250, 246, 236), 0.45, 0.1), r=0.05)
    rbox(name + "_Steps", (3.0, 9.0, 0.5), V((fx + face * 1.5, A_.y, 0.25)), M("conc", (205, 202, 196), 0.85), r=0.05)
    for dy in (-w / 2 + 3.5, w / 2 - 3.5):
        for z in (4.5, 10.0):
            rbox(name + "_Win", (0.3, 3.4, 3.2), V((fx + face * 0.05, A_.y + dy, z)), M("bld_win", (150, 200, 240), 0.2), r=0.05)
    return V((fx + face * 3.0, A_.y, 0.0))


def chain_key(J, name):
    """The last real key on a gold chain around the man's neck: a ring of links over the shoulders + the brass key on his chest."""
    t0, t1 = torso_bb(J); w = t1.x - t0.x; cx = (t0.x + t1.x) / 2; top = t1.z
    gm = gold_m("chain_gold", (250, 206, 70), 0.2); objs = []
    for i in range(22):
        a = i / 22 * 2 * math.pi; p = V((cx + math.cos(a) * w * 0.26, (t0.y + t1.y) / 2 + math.sin(a) * (t1.y - t0.y) * 0.62, top + 0.02))
        if math.sin(a) < -0.3: p.z -= (-math.sin(a) - 0.3) * w * 0.55       # the front of the chain dips onto the chest
        objs.append(SL._sphere(f"{name}_L{i}", p, 0.07, gm, seg=6))
    KY = wkey(name + "_Key", s=0.75); KY.location = V((cx, t0.y - 0.12, top - w * 0.55 - 0.47)); KY.rotation_euler = (math.radians(90), 0, 0)
    for o in objs: keep_parent(o, J["torso"])
    keep_parent(KY, J["torso"])
    J["chain"] = objs; J["chainkey"] = KY
    return KY


def gold_truck(name):
    """The con man's gold truck, built at the origin facing -Y (cab at -Y). The +X side opens up like a shop window (flap on a hinge)."""
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    gm = gold_m("truck_gold", (246, 196, 60), 0.2); dk = S12.gloss("truck_dark", (50, 40, 30), 0.4, 0.2)
    objs = [rbox(name + "_Box", (7.0, 13.0, 7.0), V((0, 2.5, 4.6)), gm, r=0.3), rbox(name + "_Cab", (6.6, 5.0, 5.0), V((0, -7.0, 3.6)), gm, r=0.5),
            rbox(name + "_Glass", (6.0, 0.3, 2.2), V((0, -9.45, 4.6)), S12.gloss("car_glass", (120, 170, 220), 0.1, 0.8), r=0.2),
            rbox(name + "_Chassis", (6.4, 19.0, 1.0), V((0, -1.0, 1.4)), dk, r=0.1)]
    for sx in (-3.2, 3.2):
        for sy in (-7.0, 0.0, 6.0): objs.append(SL._cyl(name + "_Wh", V((sx, sy, 1.2)), 1.2, 0.8, M("tyre", (30, 30, 36), 0.6), rot=(0, math.radians(90), 0), v=18))
    # the open side (+X): inside shelves with rows of golden keys + the banner above + the price card
    objs.append(rbox(name + "_Inside", (0.2, 11.6, 5.6), V((3.0, 2.5, 4.6)), S12.gloss("truck_in", (120, 30, 40), 0.6, 0.0), r=0))
    for z in (3.2, 5.0, 6.6):
        objs.append(rbox(name + "_Shelf", (1.0, 11.0, 0.2), V((3.3, 2.5, z - 0.3)), dk, r=0.03))
        for j in range(9):
            kk = wkey(f"{name}_GK", gold=True, s=0.55); kk.location = V((3.4, -2.2 + j * 1.2, z + 0.35)); kk.rotation_euler = (math.radians(-90), 0, math.radians(90))
            kk.parent = root
    ban, _ = K.img_plane(name + "_Banner", IMG("truck_banner"), 11.0, 2.9, V((3.62, 2.5, 9.3)), rot=(math.radians(90), 0, math.radians(90)), emit=0.5)
    objs.append(ban)
    pc, _ = K.img_plane(name + "_Price", IMG("price_card"), 2.4, 1.7, V((3.65, 7.3, 2.2)), rot=(math.radians(90), 0, math.radians(90)), emit=0.4, alpha=True)
    objs.append(pc)
    hg = empty(name + "_FlapH", V((3.6, 2.5, 8.1))); hg.rotation_mode = "XYZ"; hg.parent = root
    keep_parent(rbox(name + "_Flap", (0.25, 12.6, 5.8), V((3.7, 2.5, 5.2)), gm, r=0.1), hg)
    # details (V218 review: "the van is primitive"): a real cab face, chrome, lights, trim stripes, rear doors, wheel hubs + fenders
    ch = S12.gloss("truck_chrome", (214, 218, 226), 0.15, 1.0); rd = S12.gloss("truck_red", (190, 36, 40), 0.35, 0.1)
    gl = S12.gloss("car_glass", (120, 170, 220), 0.1, 0.8)
    hl = S12.done(K.glow("truck_head", (255, 246, 214), 2.0)); tl = S12.done(K.glow("truck_tail", (255, 40, 30), 2.0)); am = S12.done(K.glow("truck_amber", (255, 170, 30), 2.0))
    objs += [rbox(name + "_Grille", (3.4, 0.3, 1.6), V((0, -9.6, 2.4)), dk, r=0.1),
             rbox(name + "_Bumper", (6.8, 0.6, 0.7), V((0, -9.75, 1.3)), ch, r=0.15),
             rbox(name + "_RBumper", (6.8, 0.5, 0.6), V((0, 9.25, 1.3)), ch, r=0.12),
             rbox(name + "_Visor", (6.2, 0.8, 0.25), V((0, -9.35, 5.95)), dk, r=0.08)]
    for gz in (2.0, 2.4, 2.8): objs.append(rbox(name + "_GBar", (3.2, 0.12, 0.12), V((0, -9.8, gz)), ch, r=0.04))
    for sx in (-1, 1):
        objs.append(rbox(name + "_Head", (1.0, 0.25, 0.7), V((sx * 2.5, -9.62, 2.5)), hl, r=0.12))
        objs.append(rbox(name + "_Blink", (0.5, 0.25, 0.4), V((sx * 2.5, -9.62, 1.85)), am, r=0.08))
        objs.append(rbox(name + "_SideWin", (0.2, 2.2, 1.8), V((sx * 3.32, -7.6, 4.5)), gl, r=0.1))
        objs.append(rbox(name + "_Mirror", (0.25, 0.5, 0.9), V((sx * 3.75, -8.6, 4.6)), dk, r=0.08))
        if sx < 0:                                                       # the closed side only (the +X side is the shop flap)
            objs.append(rbox(name + "_Stripe", (0.12, 13.0, 0.45), V((-3.53, 2.5, 1.75)), rd, r=0.04))
            objs.append(rbox(name + "_StripeT", (0.12, 13.0, 0.3), V((-3.53, 2.5, 7.75)), rd, r=0.04))
        objs.append(rbox(name + "_Tail", (0.7, 0.2, 1.0), V((sx * 2.9, 9.12, 2.0)), tl, r=0.1))
        objs.append(rbox(name + "_RDoor", (3.3, 0.12, 6.0), V((sx * 1.72, 9.04, 4.6)), gm, r=0.05))
        objs.append(rbox(name + "_RHandle", (0.15, 0.25, 1.4), V((sx * 0.35, 9.15, 4.2)), ch, r=0.05))
        for sy in (-7.0, 0.0, 6.0):
            objs.append(SL._cyl(name + "_Hub", V((sx * 3.62, sy, 1.2)), 0.55, 0.12, ch, rot=(0, math.radians(90), 0), v=14))
            objs.append(rbox(name + "_Fender", (0.6, 3.0, 0.3), V((sx * 3.3, sy, 2.55)), dk, r=0.1))
    for mx in (-2.2, 0.0, 2.2): objs.append(rbox(name + "_Marker", (0.5, 0.3, 0.2), V((mx, -9.0, 6.2)), am, r=0.06))
    sb, _ = K.img_plane(name + "_BannerL", IMG("truck_banner"), 11.0, 2.9, V((-3.62, 2.5, 5.0)), rot=(math.radians(90), 0, math.radians(-90)), emit=0.5)
    objs.append(sb)
    for o in objs: keep_parent(o, root)
    return dict(root=root, flap=hg)


def bucket(name, full=0):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    bm = S12.gloss("bucket", (180, 190, 204), 0.25, 0.5)
    keep_parent(SL._cyl(name + "_B", V((0, 0, 0.7)), 0.85, 1.4, bm, v=20), root)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.85, minor_radius=0.06, location=(0, 0, 1.4)); t = bpy.context.object; t.name = name + "_Lip"
    t.data.materials.append(bm); keep_parent(t, root)
    heap = []
    if full:
        for j in range(full):
            kk = wkey(f"{name}_K", s=0.5); r_ = random.Random(j); kk.location = V((r_.uniform(-0.5, 0.5), r_.uniform(-0.5, 0.5), 1.3 + r_.uniform(0, 0.5)))
            kk.rotation_euler = (r_.uniform(0, 6), r_.uniform(0, 6), r_.uniform(0, 6)); kk.parent = root; heap.append(kk)
    return root


def money_bag(name, s=1.0):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"; bm = M("moneybag", (196, 170, 110), 0.8)
    keep_parent(SL._sphere(name + "_Sack", V((0, 0, 0.75 * s)), 0.75 * s, bm, sc=(1.0, 0.9, 1.0), seg=16), root)
    keep_parent(SL._cyl(name + "_Neck", V((0, 0, 1.5 * s)), 0.22 * s, 0.4 * s, bm, v=10), root)
    keep_parent(SL._sphere(name + "_Tuft", V((0, 0, 1.78 * s)), 0.3 * s, bm, sc=(1.2, 1.2, 0.6), seg=10), root)
    pl, _ = K.img_plane(name + "_Dollar", IMG("bag_dollar"), 0.8 * s, 0.8 * s, V((0, -0.74 * s, 0.8 * s)), emit=0.2, alpha=True); keep_parent(pl, root)
    return root


def tv_set(name, s=1.0):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    keep_parent(rbox(name + "_Body", (2.6 * s, 0.6 * s, 1.7 * s), V((0, 0, 0)), S12.gloss("tv_body", (40, 42, 50), 0.3, 0.3), r=0.1 * s), root)
    keep_parent(rbox(name + "_Scr", (2.3 * s, 0.05 * s, 1.4 * s), V((0, -0.3 * s, 0)), S12.gloss("tv_scr", (30, 50, 80), 0.05, 0.9), r=0.02), root)
    return root


def mower(name):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    rm = S12.gloss("mower_red", (230, 60, 50), 0.35, 0.3); bk = M("mower_blk", (40, 40, 46), 0.5)
    keep_parent(rbox(name + "_Deck", (2.4, 2.6, 0.9), V((0, 0, 0.8)), rm, r=0.3), root)
    keep_parent(rbox(name + "_Eng", (1.2, 1.2, 0.8), V((0, 0.2, 1.5)), bk, r=0.2), root)
    for sx in (-1.15, 1.15):
        for sy in (-1.0, 1.0): keep_parent(SL._cyl(name + "_Wh", V((sx, sy, 0.4)), 0.4, 0.3, bk, rot=(0, math.radians(90), 0), v=12), root)
        keep_parent(rbox(name + "_Bar", (0.15, 0.15, 3.2), V((sx * 0.8, 2.4, 2.0)), bk, r=0.05, rot=(math.radians(-35), 0, 0)), root)
    keep_parent(rbox(name + "_Grip", (1.8, 0.2, 0.2), V((0, 3.3, 3.3)), bk, r=0.08), root)
    return root


def river_bridge():
    P = lambda x, y, z=0.0: RV + V((x, y, z))
    rbox("RV_Cut", (600, 30, 0.2), P(0, 0, 0.02), M("river_mud", (120, 100, 80), 0.9), r=0)
    water = S12.gloss("river_water", (40, 150, 230), 0.06, 0.9)
    rbox("RV_Water", (600, 30, 0.2), P(0, 0, 0.1), water, r=0)
    for sy in (-1, 1): rbox("RV_Bank", (600, 2.0, 1.6), P(0, sy * 16.0, 0.4), M("quay_stone", (170, 166, 160), 0.85), r=0.1)
    rbox("RV_Deck", (24, 40, 1.2), P(0, 0, 2.2), M("bridge_deck", (186, 180, 172), 0.8), r=0.1)
    rbox("RV_Road", (16, 40, 0.1), P(0, 0, 2.85), M("road_asphalt", (72, 74, 84), 0.85), r=0)
    rm = S12.gloss("rail_blue", (70, 120, 200), 0.4, 0.2)
    for sx in (-1, 1):
        rbox("RV_Rail", (0.4, 40, 0.4), P(sx * 11.6, 0, 5.0), rm, r=0.1)
        for j in range(11): rbox("RV_Post", (0.3, 0.3, 2.2), P(sx * 11.6, -20 + j * 4, 3.9), rm, r=0.05)
    for sy in (-1, 1): rbox("RV_Ramp", (24, 10, 1.4), P(0, sy * 24.0, 1.0), M("bridge_deck", (186, 180, 172), 0.8), r=0.1, rot=(math.radians(-8 * sy), 0, 0))


def town_square():
    P = lambda x, y, z=0.0: SQ + V((x, y, z))
    pv = S12.gloss("square_pave", (226, 214, 196), 0.6, 0.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=46, depth=0.3, location=P(0, 0, 0.08)); o = bpy.context.object; o.name = "SQ_Pave"; o.data.materials.append(pv)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=13.0, depth=0.32, location=P(0, 0, 0.1)); o = bpy.context.object; o.name = "SQ_Ring"
    o.data.materials.append(S12.gloss("square_ring", (200, 150, 120), 0.6, 0.0))
    fountain2("SQ_Fountain", SQ)
    TWR = clock_tower("SQ_Tower", P(0, 52))
    POL = facade("SQ_Police", P(-42, 4), 22, 18, 15, (170, 196, 236), "sign_police", face=1)
    HALL = facade("SQ_Hall", P(42, 4), 24, 18, 17, (236, 200, 170), "sign_town_hall", face=-1)
    for x, y, face, img, col in ((-38, 30, 1, "sign_bakery", (250, 190, 200)), (38, 30, -1, "sign_toys", (190, 220, 250)),
                                 (-38, -24, 1, "sign_books", (200, 230, 190)), (38, -24, -1, "sign_cafe", (250, 220, 170))):
        S12.shop(f"SQ_Shop{x}{y}", P(x, y), 16, 16, face, col, sign_img=IMG(img), awn=abs(x + y) % 5, floors=2, depth=14.0)
    lamp = B.lamp_proto(at=(0, 0, -470)); lamp.hide_render = True
    for a in range(30, 360, 60): B.place(lamp, P(math.cos(math.radians(a)) * 30, math.sin(math.radians(a)) * 30), rz=math.radians(a + 90))
    tm = S12.gloss("planter", (190, 120, 90), 0.5, 0.1); tr = B.tree_proto("round"); tr.hide_render = True
    for a in (60, 120, 240, 300):
        p = P(math.cos(math.radians(a)) * 22, math.sin(math.radians(a)) * 22); rbox("SQ_Planter", (4, 4, 1.4), p + V((0, 0, 0.7)), tm, r=0.2)
        B.place(tr, p + V((0, 0, 1.2)), s=0.9)
    for a in (0, 180):
        p = P(math.cos(math.radians(a)) * 17, math.sin(math.radians(a)) * 17)
        rbox("SQ_Bench", (1.5, 5.4, 0.28), p + V((0, 0, 1.5)), M("plank_bench", (176, 118, 70), 0.6), r=0.08)
    return TWR, POL, HALL


def station_rooms():
    room_ = lambda pre, at, w, d, h, wall, floor: S12.box_room(pre, at, w, d, h, wall, floor, lights=1900)
    room_("PS", PS, 30, 22, 13, (150, 186, 230), (176, 176, 190))
    rbox("PS_FloorX", (30, 18, 0.4), PS + V((0, -20, -0.2)), S12.gloss("plank_floor_PSx", (176, 176, 190), 0.3, 0.3), r=0)
    for x_ in (-15.2, 15.2): rbox("PS_WallX", (0.4, 18, 13), PS + V((x_, -20, 6.5)), S12.gloss("PS_wall", (150, 186, 230), 0.7, 0.0), r=0)
    rbox("PS_Desk", (8.0, 3.6, 3.0), PS + V((0, 4.0, 1.5)), S12.gloss("ps_desk", (150, 100, 70), 0.4, 0.2), r=0.1)
    rbox("PS_Monitor", (2.6, 0.4, 1.8), PS + V((-2.4, 5.0, 3.9)), S12.gloss("tv_body", (40, 42, 50), 0.3, 0.3), r=0.1)
    rbox("PS_Board", (8.0, 0.2, 5.0), PS + V((6.0, 10.9, 7.0)), S12.gloss("cork", (196, 150, 100), 0.8, 0), r=0.05)
    K.img_plane("PS_Sign", IMG("sign_police"), 6.0, 1.5, PS + V((-7.0, 10.8, 10.0)), emit=0.4)
    rbox("PS_DoorFr", (5.0, 0.5, 8.4), PS + V((-11.0, 10.8, 4.2)), S12.gloss("shop_trim", (250, 250, 246), 0.45, 0.1), r=0.05)
    rbox("PS_DoorIn", (4.2, 0.3, 7.8), PS + V((-11.0, 10.95, 3.9)), K.glow("ps_outside", (250, 240, 220), 1.2), r=0)
    room_("PI", PI, 22, 18, 12, (200, 200, 190), (150, 150, 160))
    rbox("PI_FloorX", (22, 16, 0.4), PI + V((0, -17, -0.2)), S12.gloss("plank_floor_PIx", (150, 150, 160), 0.3, 0.3), r=0)
    for x_ in (-11.2, 11.2): rbox("PI_WallX", (0.4, 16, 12), PI + V((x_, -17, 6.0)), S12.gloss("PI_wall", (200, 200, 190), 0.7, 0.0), r=0)
    rbox("PI_Table", (7.0, 4.0, 2.6), PI + V((0, 1.0, 1.3)), S12.gloss("pi_table", (120, 126, 140), 0.3, 0.3), r=0.08)
    SL._cyl("PI_Lamp", PI + V((0, 1.0, 11.0)), 1.4, 0.8, S12.done(K.glow("pi_lamp", (255, 240, 200), 3.0)), v=20)
    return dict(desk=PS + V((0, 4.0, 3.0)), table=PI + V((0, 1.0, 2.6)))


if LOC == "tw":
    dummy()
    HOUSES = town_street(); dress_street()
    tick("town street")
    # ---------------- cast (everybody but the hero has a keyhole)
    hero = char2("hero"); mom = char2("mom"); dad = char2("dad"); gma = char2("gma")
    nmom = char2("nmom"); nkid = char2("nkid"); oldman = char2("oldman"); karen = char2("karen"); boy = char2("boy"); spinner = char2("spinner")
    mom2 = char2("mom2"); mom3 = char2("mom3"); mom4 = char2("mom4"); kidA = char2("kidA"); kidB = char2("kidB"); kidC = char2("kidC"); kidD = char2("kidD")
    gpa = char2("gpa"); nb2 = char2("nb2")
    TOWNIES = [mom, dad, gma, nmom, nkid, oldman, karen, boy, spinner, mom2, mom3, mom4, kidA, kidB, kidC, kidD, gpa, nb2]
    for J in TOWNIES: keyhole(J, "KH_" + J["root"].name)
    away([hero] + TOWNIES, 1)
    tick("town cast")
    BAG = put(grocery_bag("P_Bag"), FAR); APL = put(apple("P_Apple"), FAR)
    for J, col in ((kidA, (230, 80, 80)), (kidB, (90, 190, 120)), (kidC, (250, 190, 60)), (nkid, (90, 140, 240))): backpack_on(J, "BP_" + J["root"].name, col)

    # ================= HOOK =================
    # ---- 0 "In this town," macro on the key in the kid's back: two cranks (mom's hand), the kid switches on and jumps; the camera snaps back
    k = 0; f0 = SF(k); f1 = SE(k)
    KP, yo = door_pair(-1, 1)
    stand(nkid, f0, KP, yo, shoulderR=(4, 8, 0), elbowR=(-16, 0, 0), shoulderL=(4, -8, 0), elbowL=(-16, 0, 0), neck=(12, 0, 0))
    K0 = key_in(wkey("P_Key0", s=1.0), nkid, f0, SE(0))
    wind_stance(nmom, nkid, f0, spread=8, one="L")
    crank(K0, nkid, f0, n=2, gap=6, Wd=nmom, side="L", jolt=0.07)
    switch_on(nkid, f0 + 12, "cheer", hop=0.6)
    move(nmom, f0 + 14, 6, shoulderL=(-40, -30, 0), elbowL=(-60, 0, 0))
    sc.frame_set(f0); bpy.context.view_layer.update(); kc = nkid["sock"].matrix_world.translation.copy()
    n0 = -fwd_of(nkid, f0)
    hk = head_at(nkid, f0 + 20)
    shot(k, fly(kc + rot_z(n0, -55) * 2.3 + V((0, 0, 0.35)), hk + rot_z(n0, -140) * 7.6 + V((0, 0, -0.9)), kc + V((0, 0, 0.1)), (hk + head_at(nmom, f0)) / 2 + V((0, 0, -1.4)),
                lens=(32, 26), roll=(6, 0), e="expo_out", el="out", fstop=4.0, hits=(f0 + 12,), hit_amp=0.06))

    # ---- 1 "everybody has a little keyhole in their back." neighbours on the east walk face the road; the camera slides along their backs
    k = 1; f0 = SF(k); f1 = SE(k)
    ROW = [(oldman, 24.0), (karen, 29.5), (spinner, 35.5), (mom2, 41.5), (gpa, 47.0), (nb2, 52.5)]
    yawW = A.yaw_to((-1, 0))
    POSE1 = ["relaxed", "wave", "arms_crossed", "explain", "hands_hips", "wave"]
    for (J, y), pn in zip(ROW, POSE1):
        stand(J, f0, V((13.0, y, 0.3)), yawW + random.Random(int(y)).uniform(-12, 12), **PZ.full_for(J, pn))
        breathe(J, f0 + 1, f1)
    clear_box(15.0, 24.0, 10.0, 62.0, f0 - 1, f1 + 1)
    move(oldman, f0 + 8, 10, neck=(0, 0, -62), shoulderR=(-150, 30, 0), elbowR=(-100, 0, 0))     # looks back at us, thumb over his shoulder
    shot(k, fly(V((21.6, 19.0, 4.8)), V((21.6, 45.0, 5.0)), V((13.0, 25.0, 3.0)), V((13.0, 50.0, 3.2)), lens=(22, 22), e="inout", fstop=6.0))

    # ---- 2 "You see, one wind with a key lasts all day." dad at his door shows the key like a magician, winks; push past the key to his face
    k = 2; f0 = SF(k); f1 = SE(k)
    DD = DOORS[(1, 1)]; DP = DD["guest"] + DD["out"] * 1.0; DP.z = 0
    stand(dad, f0, DP, DD["yaw_out"], **PZ.full_for(dad, "relaxed"))
    react(dad, f0 + 4, "point_up")
    move(dad, f0 + 4, 8, shoulderR=(-120, 0, 24), elbowR=(-70, 0, 0), neck=(-4, 0, 6))
    K2 = wkey("P_Key2", s=1.15); sc.frame_set(f0 + 14); bpy.context.view_layer.update()
    grip1(K2, dad, "R", f0 + 14, off=(0, 0, -0.1), rz=0)
    show_only([K2], [(f0, f1)])
    key_spin(K2, f0 + 14, 90, dur=20)
    hd2 = head_at(dad, f0 + 14)
    kp2 = hand_pt(dad, "R", f0 + 14)
    fw2 = fwd_of(dad, f0)
    shot(k, fly(hd2 + fw2 * 8.0 + rot_z(fw2, 90) * 2.4 + V((0, 0, 0.3)), hd2 + fw2 * 5.4 + rot_z(fw2, 90) * 1.4 + V((0, 0, 0.3)), (kp2 + hd2) / 2 + V((0, 0, -0.6)), hd2 + V((0, 0, -0.6)),
                lens=(34, 30), e="inout", fstop=4.5))

    # ---- 3 "When it runs out, you stop right where you are" Karen walks with her groceries, slows, freezes mid-step; an apple rolls out
    k = 3; f0 = SF(k); f1 = SE(k); fz = f0 + 30
    KW0 = V((-14.3, 30.0, 0.3)); KW1 = V((-14.3, 37.0, 0.3))
    walk_w(karen, f0, fz, KW0, KW1, period=18, arms=14)
    keep(karen, f0, fz, step=4, shoulderL=(-60, 0, -18), elbowL=(-70, 0, 0))
    run_down(karen, fz, droop=12)
    sc.frame_set(f0); bpy.context.view_layer.update()
    put(BAG, hand_pt(karen, "L", f0) + V((0, 0, -0.4)), 0, 0.9); keep_parent(BAG, karen["elbowL"])
    show_only([BAG], [(f0, SE(4))])
    sc.frame_set(fz); bpy.context.view_layer.update(); bp = BAG.matrix_world.translation.copy()
    APL.location = FAR; APL.keyframe_insert("location", frame=0)
    for ff, p in ((fz + 3, bp + V((0, 0, 1.4))), (fz + 9, V((bp.x + 0.5, bp.y + 0.8, 0.3))), (fz + 13, V((bp.x + 0.7, bp.y + 1.4, 0.55))),
                  (fz + 17, V((bp.x + 0.9, bp.y + 2.0, 0.3))), (f1, V((bp.x + 1.4, bp.y + 3.6, 0.3)))):
        APL.location = p; APL.keyframe_insert("location", frame=ff)
    key_interp(APL, 0, "CONSTANT"); show_only([APL], [(fz + 3, SE(4))])
    APL.rotation_mode = "XYZ"; APL.rotation_euler = (0, 0, 0); APL.keyframe_insert("rotation_euler", frame=fz + 9)
    APL.rotation_euler = (math.radians(-400), 0, 0); APL.keyframe_insert("rotation_euler", frame=SE(4))
    shot(k, fly(V((-3.0, 26.0, 4.2)), V((-5.0, 30.5, 3.8)), V((-14.3, 33.0, 2.6)), V((-14.3, 36.5, 2.6)), lens=(26, 28), e="inout", fstop=6.0))

    # ---- 4 "until somebody winds you again." a passing boy winds her: she switches on and walks on
    k = 4; f0 = SF(k); f1 = SE(k)
    sc.frame_set(f0); bpy.context.view_layer.update()
    K4 = key_in(wkey("P_Key4"), karen, f0, f0 + 20)
    wind_stance(boy, karen, f0)
    crank(K4, karen, f0 + 2, n=2, gap=7, Wd=boy, jolt=0.0)
    switch_on(karen, f0 + 16, "relaxed", hop=0.2)
    walk_w(karen, f0 + 22, f1, KW1, KW1 + V((0, 3.0, 0)), period=18, arms=14)
    keep(karen, f0 + 22, f1, step=4, shoulderL=(-60, 0, -18), elbowL=(-70, 0, 0))
    hk4 = head_at(karen, f0)
    shot(k, fly(hk4 + V((6.6, 6.0, -0.9)), hk4 + V((6.0, 5.2, -0.9)), hk4 + V((0, -0.6, -1.4)), hk4 + V((0, 0.4, -1.4)), lens=(26, 27), e="inout", fstop=5.6))

    # ---- 7 "and nobody can reach their own keyhole." the spinner turns in circles trying to reach his back with the key
    k = 9; f0 = SF(k); f1 = SE(k)
    SPP_ = DOORS[(1, 2)]["guest"] + V((-5.0, 0, 0)); SPP_.z = 0
    sc.frame_set(f0)
    r_ = spinner["root"]; tp(spinner, f0, SPP_, 0.0); hold_pose(spinner, f0 - 1)
    A.pose(spinner, f0, shoulderR=(-150, -20, -40), elbowR=(-100, 0, 0), shoulderL=(-30, 0, -20), elbowL=(-40, 0, 0), torso=(4, 0, -18), neck=(10, 0, -30),
           kneeR=(10, 0, 0), kneeL=(10, 0, 0))
    for i, ff in enumerate(range(f0, f1 + 1, 4)):
        r_.rotation_quaternion = A.q(0, 0, -i * 34.0); r_.keyframe_insert("rotation_quaternion", frame=ff)
        A.loc(r_, ff, SPP_ + V((0, 0, 0.12 if i % 2 else 0.0)))
    K7 = wkey("P_Key7", s=1.1); sc.frame_set(f0); bpy.context.view_layer.update(); grip1(K7, spinner, "R", f0, off=(0, 0, -0.1))
    show_only([K7], [(f0, f1)])
    hs7 = head_at(spinner, f0)
    shot(k, fly(hs7 + V((-8.8, -5.0, -0.6)), hs7 + V((-7.6, -3.0, -0.6)), hs7 + V((0, 0, -1.4)), hs7 + V((0, 0, -1.4)), lens=(26, 27), e="inout", fstop=5.6,
                pivot=hs7 + V((0, 0, -1.4))))

    # ---- 8 "So every morning, moms wind kids at the front door." three doors on the west side, three moms winding; crane down
    k = 10; f0 = SF(k); f1 = SE(k)
    PAIRS8 = [(mom2, kidA, 2), (mom3, kidB, 3), (mom4, kidC, 4)]
    for j, (Mo, Kd, i) in enumerate(PAIRS8):
        kp, yo = door_pair(-1, i)
        stand(Kd, f0, kp, yo, **PZ.full_for(Kd, "relaxed"))
        KY = key_in(wkey(f"P_Key8_{j}"), Kd, f0, f1)
        wind_stance(Mo, Kd, f0)
        crank(KY, Kd, f0 + 3 + j * 5, n=int((f1 - f0 - 10) / 9), gap=9, Wd=Mo, jolt=0.06)
    c2 = DOORS[(-1, 2)]["guest"]; c4 = DOORS[(-1, 4)]["guest"]
    clear_box(-21.0, -9.0, c2.y - 30.0, c4.y + 4.0, f0 - 1, f1 + 1)
    shot(k, fly(V((-13.0, c2.y - 20.0, 9.0)), V((-15.5, c2.y - 9.0, 4.4)), V((-22.0, (c2.y + c4.y) / 2, 2.0)), V((-22.0, c2.y + 12.0, 2.8)),
                lens=(24, 26), e="inout", fstop=7.0))

    # ---- 9 "Crank, crank, crank." the neighbour mom and the little girl, one crank per word: the girl jolts; 3 camera jolts
    k = 11; f0 = SF(k); f1 = SE(k)
    KP9, yo9 = door_pair(-1, 1)
    stand(kidD, f0, KP9, yo9, **PZ.full_for(kidD, "relaxed"))
    K9 = key_in(wkey("P_Key9"), kidD, f0, f1)
    wind_stance(nmom, kidD, f0, spread=8, one="L")
    CR = [FW(65), FW(66), FW(67)]
    for ff in CR: crank(K9, kidD, ff, n=1, gap=8, Wd=nmom, side="L", jolt=0.08)
    hd9 = head_at(kidD, f0)
    sc.frame_set(f0); bpy.context.view_layer.update(); kc9 = kidD["sock"].matrix_world.translation.copy()
    n9 = -fwd_of(kidD, f0)
    mid9 = kc9 + n9 * 0.9 + V((0, 0, 0.6))
    shot(k, fly(mid9 + rot_z(n9, -118) * 6.6 + V((0, 0, 0.2)), mid9 + rot_z(n9, -122) * 5.8 + V((0, 0, 0.2)), mid9, mid9, lens=(28, 29), e="inout", fstop=5.0,
                hits=tuple(CR), hit_amp=0.06))

    # ---- 10 "Any key fits any back." a neighbour mom winds somebody else's kid in passing; thumbs up
    k = 12; f0 = SF(k); f1 = SE(k)
    KC10 = V((-14.3, 64.0, 0.3))
    stand(kidC, f0, KC10, A.yaw_to((1, 0)), **PZ.full_for(kidC, "relaxed"))
    K10 = key_in(wkey("P_Key10"), kidC, f0, f1)
    wind_stance(mom3, kidC, f0)
    crank(K10, kidC, f0 + 3, n=2, gap=7, Wd=mom3, jolt=0.1)
    react(kidC, f0 + 18, "fist_pump")
    h10 = head_at(kidC, f0)
    shot(k, fly(h10 + V((5.6, -6.4, 0.2)), h10 + V((4.8, -5.2, 0.1)), h10 + V((-1.2, 0, -0.8)), h10 + V((-1.2, 0, -0.8)), lens=(26, 27), e="inout", fstop=5.6))
    tick("tw hook keys")

    # ================= ACT 1 end: dad's jog (dusk) + the hero =================
    DADC = V((12.9, CORNER.y + 17.0, 0.25))                          # dad's freeze spot on the east walk by the corner lamp
    BIRD = put(bird("P_Bird", 1.0), FAR)
    # ---- 15 "My dad went jogging once after dinner" sunset: dad jogs down the east walk toward the corner, happy
    k = 21; f0 = SF(k); f1 = SE(k)
    run_pose(dad, f0, f1 + 2, V((14.3, CORNER.y + 52.0, 0.25)), V((14.3, CORNER.y + 32.0, 0.25)), period=14, arms=40, lean=-8, hop=0.2)
    shot(k, track(dad, (-8.5, -2.0, -0.4), 26, tz=-1.0, fstop=6.0, lead=(0, -1.4, 0)))
    # ---- 16 "and ran down at the corner." he reaches the lamp and freezes mid-stride; wide high, jolt
    k = 22; f0 = SF(k); f1 = SE(k); fz = f0 + 12
    run_pose(dad, f0, fz, V((14.3, CORNER.y + 27.0, 0.25)), DADC, period=14, arms=40, lean=-8, hop=0.2)
    run_still(dad, fz, DADC - V((0, 0, 0.35 * dad["root"].scale.z)), 180.0, torso=(-10, 0, 4)); freeze(dad, fz, SE(25))
    shot(k, fly(DADC + V((-14.0, -8.0, 12.0)), DADC + V((-12.5, -7.0, 10.6)), DADC + V((0, 0, 2.6)), DADC + V((0, 0, 2.6)), lens=(24, 25), e="inout", fstop=7.0,
                hits=(fz,), hit_amp=0.08))
    # ---- 17 "He stood there until breakfast." morning: dad still mid-run, a bird on his head; mom comes with a mug and the key
    k = 23; f0 = SF(k); f1 = SE(k)
    sc.frame_set(f0); bpy.context.view_layer.update(); hd17 = head_at(dad, f0)
    BIRD.location = hd17 + V((0, 0, 0.95 * dad["root"].scale.z)); BIRD.rotation_euler = (0, 0, math.radians(200)); BIRD.keyframe_insert("location", frame=f0)
    show_only([BIRD], [(f0, SE(25))])
    MUG = put(mug("P_Mug"), FAR)
    walk_w(mom, f0, f1, DADC + V((-1.2, -9.0, 0)), DADC + V((-0.6, -4.2, 0)), period=18, arms=10)
    keep(mom, f0, f1, step=4, shoulderR=(-50, 0, 18), elbowR=(-70, 0, 0))
    sc.frame_set(f0); bpy.context.view_layer.update(); grip1(MUG, mom, "R", f0, off=(0, 0, 0.05)); show_only([MUG], [(f0, f1)])
    shot(k, fly(hd17 + V((-7.0, -6.0, -1.0)), hd17 + V((-5.8, -5.0, -1.0)), hd17 + V((0, -1.0, -1.2)), hd17 + V((0, -1.0, -1.0)), lens=(26, 27), e="inout", fstop=5.6))
    # ---- 18 "Me, I was born without a keyhole," the hero pops up by frozen dad, points at himself, beams; turns his back: no keyhole
    k = 24; f0 = SF(k); f1 = SE(k); ft = f0 + 22
    away([mom], f0)
    HP18 = DADC + V((-2.6, -2.2, -0.25))
    stand(hero, f0, HP18 - V((0, 0, 1.6)), -20.0, **PZ.full_for(hero, "relaxed"))
    A.loc(hero["root"], f0 + 4, HP18 + V((0, 0, 0.5))); A.loc(hero["root"], f0 + 7, HP18)
    react(hero, f0 + 6, "proud"); move(hero, f0 + 8, 5, shoulderR=(-60, 0, 30), elbowR=(-110, 0, 0))
    turn(hero, ft, 160.0, dur=7)
    move(hero, ft + 6, 6, shoulderR=(-140, -30, -10), elbowR=(-120, 0, 0), neck=(0, 0, 40))
    h18 = head_at(hero, f0 + 8)
    shot(k, fly(h18 + V((-2.0, -5.6, -1.4)), h18 + V((-1.6, -4.6, -1.0)), h18 + V((0, 0, -0.6)), h18 + V((0, 0, -1.0)), lens=(26, 28), e="inout", fstop=5.0,
                hits=(f0 + 4,), hit_amp=0.05))
    # ---- 19 "so I never run down." the hero runs laps around frozen dad and the lamp
    k = 25; f0 = SF(k); f1 = SE(k)
    C19 = DADC + V((-1.2, 0.4, -0.25)); n19 = 10
    for i in range(n19):
        a0 = math.radians(-120 + i * 360 / n19 * 1.25); a1 = math.radians(-120 + (i + 1) * 360 / n19 * 1.25)
        run_pose(hero, f0 + i * 3, f0 + (i + 1) * 3, C19 + V((math.cos(a0) * 3.6, math.sin(a0) * 3.6, 0)), C19 + V((math.cos(a1) * 3.6, math.sin(a1) * 3.6, 0)),
                 period=8, arms=55, lean=-14, hop=0.3)
    shot(k, fly(C19 + V((-12.0, -10.0, 5.0)), C19 + V((-11.0, -9.0, 4.6)), C19 + V((0, 0, 2.0)), C19 + V((0, 0, 2.0)), lens=(24, 24), e="inout", fstop=7.0))
    tick("tw keys 15-19")

if LOC == "tw":
    TWR, POL_DOOR, HALL_DOOR = town_square(); river_bridge(); ROOMS = station_rooms()
    TRK = gold_truck("P_Truck"); TRK["root"].location = FAR
    gold = char2("gold"); mayor = char2("mayor"); chief = char2("chief"); cop = char2("cop"); fire1 = char2("fire1"); fire2 = char2("fire2")
    for J in (gold, mayor, chief, cop, fire1, fire2): keyhole(J, "KH_" + J["root"].name)
    CHAINK = chain_key(gold, "P_Chain")
    away([gold, mayor, chief, cop, fire1, fire2], 1)
    CROWD = [oldman, karen, spinner, mom2, mom3, mom4, gpa, nb2, boy, kidA, kidB, kidD]
    TRK_AT = SQ + V((15.0, -14.0, 0.0)); TRK_YAW = 180.0              # parked: cab to +Y, the open shop side faces -X (the fountain)
    SIDE_X = TRK_AT.x - 4.4                                            # just in front of the open side
    tick("square + river + stations + cast 2")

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

    # ================= ACT 3: the man in gold =================
    # ---- 28 "Then last Saturday, a man in a gold suit" the truck rolls in and stops; the man steps out, arms wide, shiny grin; low push
    k = 34; f0 = SF(k); f1 = SE(k); fs = f0 + 26
    truck_at(f0, TRK_AT + V((0, -60, 0)), interp="BEZIER"); truck_at(fs, TRK_AT, interp="CONSTANT")
    GP28 = V((SIDE_X - 0.4, TRK_AT.y - 6.0, 0.08))
    stand(gold, f0, GP28 + V((0, 0, -30)), yaw_to(GP28, SQ + V((-10, -30, 0))), **PZ.full_for(gold, "relaxed"))
    stand(gold, fs + 2, GP28, yaw_to(GP28, SQ + V((-10, -30, 0))), **PZ.full_for(gold, "relaxed"))
    react(gold, fs + 6, "cheer", feet=True)
    h28 = head_at(gold, fs + 10)
    shot(k, fly(h28 + V((-7.0, -13.0, -4.6)), h28 + V((-4.6, -7.4, -4.2)), TRK_AT + V((0, -14, 3.0)), h28 + V((0, 0, -0.6)), lens=(22, 26), e="inout", fstop=6.0))

    # ---- 29 "sold golden keys out of his truck." the side opens like a shop window: rows of golden keys; the crowd starstruck
    k = 35; f0 = SF(k); f1 = SE(k)
    flap(f0, 0); flap(f0 + 10, 92)
    stand(gold, f0, V((SIDE_X - 0.6, TRK_AT.y - 8.6, 0.08)), yaw_to(V((SIDE_X, TRK_AT.y - 8.6, 0)), V((0, TRK_AT.y + 2, 0))), **PZ.full_for(gold, "explain"))
    crowd_line(f0, CROWD[:6], SIDE_X - 7.0, TRK_AT.y - 7.0, 2.6, V((SIDE_X + 2, TRK_AT.y + 2, 3)), ["hands_face", "relaxed", "point", "hands_face", "cheer", "relaxed"])
    shot(k, fly(V((SIDE_X - 5.0, TRK_AT.y - 4.0, 5.4)), V((SIDE_X - 5.0, TRK_AT.y + 8.0, 5.4)), V((TRK_AT.x, TRK_AT.y - 2.0, 4.6)), V((TRK_AT.x, TRK_AT.y + 8.0, 4.6)),
                lens=(24, 24), e="inout", fstop=6.0))

    # ---- 30 "One wind lasts a whole month," he said. the man holds a golden key up by his face, winks; low close
    k = 36; f0 = SF(k); f1 = SE(k)
    GP30 = V((SIDE_X - 1.0, TRK_AT.y - 2.0, 0.08))
    stand(gold, f0, GP30, yaw_to(GP30, V((-6, TRK_AT.y - 2, 0))), shoulderR=(-130, 0, 20), elbowR=(-80, 0, 0), shoulderL=(0, -30, 0), elbowL=(0, 0, 60))
    GK30 = wkey("P_GKey30", gold=True, s=1.1); sc.frame_set(f0); bpy.context.view_layer.update(); grip1(GK30, gold, "R", f0, off=(0, 0, -0.1))
    show_only([GK30], [(f0, f1)])
    crowd_line(f0, CROWD[:4], SIDE_X - 9.0, TRK_AT.y - 6.0, 2.8, GP30 + V((0, 0, 4)), ["hands_face", "shock", "hands_face", "relaxed"], seed=3)
    shot(k, talk(gold, f0 + 2, az=-16, d=5.6, h=-0.6, push=0.9, lens=(28, 31), tz=-0.6, fstop=4.0))

    # ---- 31 "Just $50 and your old key." he holds out the bucket; Karen drops in her brass key and a bill
    k = 37; f0 = SF(k); f1 = SE(k)
    BKT = put(bucket("P_Bucket", full=0), FAR); BKT_F = put(bucket("P_BucketFull", full=40), FAR)
    stand(gold, f0, GP30, yaw_to(GP30, V((-6, TRK_AT.y - 2, 0))), shoulderR=(-70, 0, 6), elbowR=(-20, 0, 0), shoulderL=(-10, -30, 0))
    sc.frame_set(f0); bpy.context.view_layer.update(); BKT.location = hand_pt(gold, "R", f0) + V((0, 0, -1.4)); keep_parent(BKT, gold["elbowR"])
    show_only([BKT], [(f0, f1)])
    KP31 = GP30 + rot_z(fwd_of(gold, f0), 0) * 3.2; KP31.z = 0.08
    stand(karen, f0, KP31, yaw_to(KP31, GP30), shoulderR=(-60, 0, 0), elbowR=(-30, 0, 0))
    move(karen, f0 + 10, 10, shoulderR=(-80, 0, -10), elbowR=(-10, 0, 0))
    BK31 = wkey("P_Key31"); sc.frame_set(f0); bpy.context.view_layer.update(); grip1(BK31, karen, "R", f0, off=(0, 0, -0.1))
    show_only([BK31], [(f0, f0 + 22)])
    BILL = K.img_plane("P_Bill31", IMG("bill"), 1.4, 0.7, FAR, emit=0.2)[0]; grip1(BILL, karen, "R", f0, off=(0.3, 0, 0.0)); show_only([BILL], [(f0, f1)])
    m31 = (head_at(gold, f0) + head_at(karen, f0)) / 2
    shot(k, fly(m31 + rot_z(fwd_of(gold, f0), 90) * 7.0 + V((0, 0, -1.6)), m31 + rot_z(fwd_of(gold, f0), 90) * 6.0 + V((0, 0, -1.4)), m31 + V((0, 0, -1.6)),
                m31 + V((0, 0, -1.4)), lens=(26, 27), e="inout", fstop=5.0))

    # ---- 32 "He wound up the mayor, who's 81," the frail mayor on a cane; the man winds him with a golden key; the crowd watches
    k = 38; f0 = SF(k); f1 = SE(k)
    MY_ = V((SIDE_X - 6.0, TRK_AT.y - 6.0, 0.08))
    stand(mayor, f0, MY_, -90.0 + 180.0, **PZ.full_for(mayor, "tired"))
    CANE = SL._cyl("P_Cane", FAR, 0.12, 3.4, S12.gloss("cane", (120, 70, 40), 0.4, 0.1), v=8); CANE.rotation_mode = "XYZ"
    sc.frame_set(f0); bpy.context.view_layer.update(); CANE.location = hand_pt(mayor, "R", f0) + V((0, 0, -1.6)); keep_parent(CANE, mayor["elbowR"])
    GK32 = key_in(wkey("P_GKey32", gold=True), mayor, f0, SE(39))
    wind_stance(gold, mayor, f0, one="R")
    crank(GK32, mayor, f0 + 4, n=4, gap=10, Wd=gold, jolt=0.04)
    crowd_line(f0, CROWD[2:8], MY_.x - 8.0, MY_.y - 6.0, 2.6, MY_ + V((0, 0, 3)), ["relaxed", "think", "arms_crossed", "relaxed", "hands_face", "think"], seed=5)
    hm32 = head_at(mayor, f0)
    shot(k, fly(hm32 + V((-5.0, -9.0, 0.4)), hm32 + V((-4.2, -7.8, 0.2)), hm32 + V((1.0, 1.0, -1.2)), hm32 + V((1.0, 1.0, -1.2)), lens=(24, 25), e="inout", fstop=6.0))

    # ---- 33 "and the mayor did a backflip." a full backflip, the cane flies; the crowd cheers, arms up; jolt on the landing
    k = 39; f0 = SF(k); f1 = SE(k); fl = f0 + 18
    r_ = mayor["root"]; sc.frame_set(f0)
    stand(mayor, f0, MY_, 90.0, hipR=(-80, 0, 0), hipL=(-80, 0, 0), kneeR=(110, 0, 0), kneeL=(110, 0, 0), shoulderR=(0, 140, 0), shoulderL=(0, -140, 0))
    for i in range(10):
        u = i / 9; ff = f0 + round(u * 18)
        A.loc(r_, ff, MY_ + V((0, 0, 4 * 4.2 * u * (1 - u))), "LINEAR")
        r_.rotation_quaternion = A.q(0, 0, 90.0) @ A.q(-360 * u, 0, 0); r_.keyframe_insert("rotation_quaternion", frame=ff)
    A.pose(mayor, fl, **PZ.full_for(mayor, "cheer")); react(mayor, fl + 1, "proud")
    CANE.parent = None; sc.frame_set(f0); bpy.context.view_layer.update()
    for ff, p, rx in ((f0, MY_ + V((1.0, 0, 1.6)), 0), (f0 + 10, MY_ + V((3.0, 2.0, 7.0)), 300), (f0 + 20, MY_ + V((5.0, 3.6, 0.3)), 640)):
        CANE.location = p; CANE.keyframe_insert("location", frame=ff); CANE.rotation_euler = (math.radians(rx), 0, 0); CANE.keyframe_insert("rotation_euler", frame=ff)
    show_only([CANE], [(SF(38), f1)])
    for J in CROWD[2:8]: react(J, fl + 2, "cheer")
    shot(k, fly(MY_ + V((-9.0, -12.0, 4.0)), MY_ + V((-8.0, -11.0, 3.6)), MY_ + V((0, 0, 4.0)), MY_ + V((0, 0, 3.4)), lens=(24, 24), e="inout", fstop=7.0,
                hits=(fl,), hit_amp=0.07))

    # ---- 34 "By lunch, every key in town was in his bucket." a queue to the truck; the full bucket; the man counts money
    k = 40; f0 = SF(k); f1 = SE(k)
    stand(gold, f0, GP30, yaw_to(GP30, V((-6, TRK_AT.y - 6, 0))), shoulderR=(-60, 0, 30), elbowR=(-90, 0, 0), shoulderL=(-60, 0, -30), elbowL=(-90, 0, 0), neck=(16, 0, 0))
    BL34 = K.img_plane("P_Bills34", IMG("bill"), 1.6, 0.8, FAR, emit=0.2)[0]; sc.frame_set(f0); bpy.context.view_layer.update()
    grip1(BL34, gold, "L", f0, off=(0, -0.2, 0.0)); show_only([BL34], [(f0, f1)])
    for ff in range(f0, f1, 6): A.pose(gold, ff, shoulderR=(-60 + (8 if (ff // 6) % 2 else 0), 0, 30), elbowR=(-90, 0, 0))
    BKT_F.location = GP30 + V((-1.8, -1.0, 0.08)); BKT_F.keyframe_insert("location", frame=f0); key_interp(BKT_F, f0, "CONSTANT")
    show_only([BKT_F], [(f0, f1)])
    Q = CROWD[:8]
    for i, J in enumerate(Q):
        p = V((GP30.x - 4.0 - i * 2.9, GP30.y - 3.0 - i * 0.6, 0.08)); stand(J, f0, p, yaw_to(p, GP30), **PZ.full_for(J, ["relaxed", "hands_hips"][i % 2]))
    shot(k, fly(V((GP30.x - 20.0, GP30.y - 12.0, 5.0)), V((GP30.x - 5.0, GP30.y - 7.0, 3.4)), V((GP30.x - 12.0, GP30.y - 3.0, 2.6)), BKT_F.location + V((0, 0, 1.6)),
                lens=(26, 30), e="inout", fstop=5.6))

    # ---- 35 "Mom bought two and checked my back again." mom, two golden keys in one hand, lifts the hero's hood and peers at his back
    k = 41; f0 = SF(k); f1 = SE(k)
    HP35 = SQ + V((-12.0, -22.0, 0.08)); stand(hero, f0, HP35, 200.0, **PZ.full_for(hero, "arms_crossed"))
    MP35 = HP35 + rot_z(fwd_of(hero, f0), 180) * 2.4; MP35.z = 0.08
    stand(mom, f0, MP35, yaw_to(MP35, HP35), shoulderR=(-80, 0, 10), elbowR=(-20, 0, 0), shoulderL=(-120, 0, -20), elbowL=(-60, 0, 0), torso=(16, 0, 0), neck=(12, 0, 0))
    GKs = [wkey("P_GKey35a", gold=True, s=0.8), wkey("P_GKey35b", gold=True, s=0.8)]
    sc.frame_set(f0); bpy.context.view_layer.update()
    for j, g in enumerate(GKs): grip1(g, mom, "L", f0, off=(0.15 * (j - 0.5), 0, 0.2 + 0.1 * j))
    show_only(GKs, [(f0, f1)])
    m35 = (head_at(hero, f0) + head_at(mom, f0)) / 2
    shot(k, fly(m35 + V((6.0, -6.0, -0.4)), m35 + V((5.2, -5.2, -0.4)), m35 + V((0, 0, -0.8)), m35 + V((0, 0, -0.8)), lens=(26, 27), e="inout", fstop=5.0))

    # ---- 36 "For two hours, grandma did laps around the block." grandma sprints past like an athlete; neighbours on the lawns amazed
    k = 42; f0 = SF(k); f1 = SE(k)
    run_pose(gma, f0, f1, V((-14.3, 40.0, 0.25)), V((-14.3, 84.0, 0.25)), period=8, arms=70, lean=-20, hop=0.4)
    GK36 = key_in(wkey("P_GKey36", gold=True), gma, f0, SE(47))
    for J, p in ((oldman, V((-20.0, 58.0, 0))), (gpa, V((-19.0, 66.0, 0)))):
        stand(J, f0, p, yaw_to(p, V((-14.3, 50, 0))), **PZ.full_for(J, "hands_face"))
    shot(k, fly(V((-4.0, 44.0, 3.6)), V((-4.0, 70.0, 3.6)), lambda f: head_at(gma, f) + V((0, 0, -1.6)), lambda f: head_at(gma, f) + V((0, 0, -1.6)),
                lens=(24, 24), e="linear", fstop=6.0))

    # ================= ACT 4: everybody stops =================
    # ---- 37 "Then, one by one, everybody stopped." the square: people freeze one by one; grandma frozen mid-sprint in front; crane up
    k = 43; f0 = SF(k); f1 = SE(k)
    run_still(gma, f0, SQ + V((-6.0, -26.0, 0.08)), 200.0); freeze(gma, f0, f1)
    SPOT37 = [(-14, -12, 40), (-8, -4, 160), (8, -6, 200), (14, -16, 300), (-20, 4, 90), (20, 6, 250), (-4, 14, 180), (6, 18, 120), (0, -16, 20)]
    PZ37 = ["explain", "laugh", "point", "wave", "hands_hips", "cheer", "explain", "relaxed", "proud"]
    for i, (J, (x, y, yw), pn) in enumerate(zip(CROWD[:9], SPOT37, PZ37)):
        stand(J, f0, SQ + V((x, y, 0.08)), yw, **PZ.full_for(J, pn))
        run_down(J, f0 + 4 + i * 4, droop=10)
    shot(k, fly(SQ + V((-8.0, -38.0, 3.6)), SQ + V((-6.0, -46.0, 20.0)), SQ + V((-6.0, -24.0, 3.0)), SQ + V((0, -6.0, 1.0)), lens=(24, 24), e="inout", fstop=7.0))

    # ---- 38 "Dad froze behind his mower." his lawn: dad frozen pushing the mower, half the lawn cut (stripes); a golden key in his back
    k = 44; f0 = SF(k); f1 = SE(k)
    MOW = put(mower("P_Mower"), FAR)
    LW = DOORS[(1, 1)]["house"] + V((-7.0, -10.0, 0.0))
    for j in range(4): rbox("TW_Cut", (2.6, 11.0, 0.02), LW + V((-j * 2.8, 5.0, 0.03)), M("lawn_cut", (130, 200, 100), 0.9), r=0)
    DM = LW + V((-11.4, 4.0, 0.0))
    stand(dad, f0, DM, 0.0, shoulderR=(-70, 0, 8), elbowR=(-30, 0, 0), shoulderL=(-70, 0, -8), elbowL=(-30, 0, 0), torso=(14, 0, 0), hipR=(-20, 0, 0), kneeR=(20, 0, 0))
    put(MOW, DM + V((0, -3.2, 0)), 0); MOW.keyframe_insert("location", frame=f0); key_interp(MOW, f0, "CONSTANT"); show_only([MOW], [(f0, SE(50))])
    freeze(dad, f0, f1); GK38 = key_in(wkey("P_GKey38", gold=True), dad, f0, SE(50))
    hd38 = head_at(dad, f0)
    shot(k, fly(hd38 + V((6.0, -9.0, 0.4)), hd38 + V((5.0, -7.6, 0.2)), hd38 + V((0, -2.0, -1.6)), hd38 + V((0, -2.0, -1.4)), lens=(24, 25), e="inout", fstop=6.0))

    # ---- 39 "Mom froze in the middle of a yawn." the porch: mom mid-stretch, yawning, frozen
    k = 45; f0 = SF(k); f1 = SE(k)
    DPm = DOORS[(1, 1)]["guest"] + DOORS[(1, 1)]["out"] * 1.0; DPm.z = 0
    stand(mom, f0, DPm, DOORS[(1, 1)]["yaw_out"], shoulderR=(-170, 0, 10), elbowR=(-30, 0, 0), shoulderL=(-170, 0, -10), elbowL=(-30, 0, 0), torso=(-8, 0, 0), neck=(-14, 0, 0))
    freeze(mom, f0, f1); GK39 = key_in(wkey("P_GKey39", gold=True), mom, f0, SE(45))
    hm39 = head_at(mom, f0)
    shot(k, fly(hm39 + rot_z(fwd_of(mom, f0), 25) * 7.4 + V((0, 0, -0.4)), hm39 + rot_z(fwd_of(mom, f0), 25) * 6.4 + V((0, 0, -0.4)), hm39 + V((0, 0, -0.6)), hm39 + V((0, 0, -0.6)),
                lens=(26, 27), e="inout", fstop=5.0))

    # ---- 40 "Those golden keys only turned backwards." detail: the golden key in grandma's back spins backwards, sparks -> pull back
    k = 46; f0 = SF(k); f1 = SE(k)
    run_still(gma, f0, SQ + V((-6.0, -26.0, 0.08)), 200.0); freeze(gma, f0, SE(47))
    spin_back(GK36, f0, f1, rate=-30, sparks_at=lambda: GK36.matrix_world.translation + (GK36.matrix_world.to_3x3() @ V((0, 0.5, 0))), seed=40)
    sc.frame_set(f0); bpy.context.view_layer.update(); kc40 = GK36.matrix_world.translation.copy(); n40 = (gma["sock"].matrix_world.to_3x3() @ V((0, 1, 0)))
    shot(k, fly(kc40 + n40 * 2.2 + rot_z(n40, 90) * 0.8 + V((0, 0, 0.2)), kc40 + n40 * 8.0 + rot_z(n40, 90) * 3.0 + V((0, 0, 0.6)), kc40, kc40 + V((0, 0, 0.6)),
                lens=(34, 28), e="inout", fstop=4.5))

    # ---- 41 "They let a whole day out in two hours." glowing sparks rise from the backs of all the frozen people; high wide
    k = 47; f0 = SF(k); f1 = SE(k)
    for i, (J, (x, y, yw), pn) in enumerate(zip(CROWD[:9], SPOT37, PZ37)):
        stand(J, f0, SQ + V((x, y, 0.08)), yw, **PZ.full_for(J, pn)); freeze(J, f0, f1)
        sc.frame_set(f0); bpy.context.view_layer.update(); p = J["sock"].matrix_world.translation.copy()
        dots(f"P_Spark{i}", vline(p, p + V((random.Random(i).uniform(-3, 3), random.Random(i + 7).uniform(-3, 3), 24.0))), f0, f1, col=(255, 214, 90), n=5, speed=1.4, size=0.22)
    shot(k, fly(SQ + V((-24.0, -40.0, 18.0)), SQ + V((-26.0, -44.0, 24.0)), SQ + V((0, -6.0, 4.0)), SQ + V((0, -6.0, 8.0)), lens=(24, 24), e="inout", fstop=8.0))

    # ---- 42 "The man dumped the bucket of old keys in the river." on the bridge he tips the full bucket: a waterfall of keys, splashes
    k = 48; f0 = SF(k); f1 = SE(k)
    GB = RV + V((-10.6, -2.0, 2.9))
    stand(gold, f0, GB, -90.0, shoulderR=(-100, 0, 14), elbowR=(-30, 0, 0), shoulderL=(-100, 0, -14), elbowL=(-30, 0, 0))
    move(gold, f0 + 6, 10, shoulderR=(-150, 0, 14), shoulderL=(-150, 0, -14), torso=(18, 0, 0))
    BKT2 = put(bucket("P_Bucket42", full=30), FAR); sc.frame_set(f0); bpy.context.view_layer.update()
    BKT2.location = (hand_pt(gold, "R", f0) + hand_pt(gold, "L", f0)) / 2 + V((0, 0, -0.6)); BKT2.rotation_euler = (0, 0, 0)
    keep_parent(BKT2, gold["torso"]); show_only([BKT2], [(f0, f1)])
    BKT2.keyframe_insert("rotation_euler", frame=f0 + 6); BKT2.rotation_euler = (0, math.radians(-120), 0); BKT2.keyframe_insert("rotation_euler", frame=f0 + 16)
    for i in range(16):
        kk = wkey(f"P_Fall{i}", s=0.6); rr = random.Random(i); fa = f0 + 14 + rr.randint(0, 12)
        p0 = RV + V((-13.0 + rr.uniform(-0.6, 0.6), -2.0 + rr.uniform(-0.8, 0.8), 6.0)); p1 = p0 + V((-1.0 - rr.uniform(0, 1.5), 0, -6.4))
        for ff, p, rx in ((fa, p0, 0), (fa + 10, p1, 400)):
            kk.location = p; kk.keyframe_insert("location", frame=ff); kk.rotation_euler = (math.radians(rx), math.radians(rx * 0.5), 0); kk.keyframe_insert("rotation_euler", frame=ff)
        show_only([kk], [(fa, fa + 10)])
        vfx.puff(p1 + V((0, 0, 0.4)), fa + 10, n=3, size=0.5, color=(240, 248, 255), spread=1.2, rise=1.4, life=10, seed=i)
    shot(k, fly(RV + V((-30.0, -22.0, 4.0)), RV + V((-28.0, -20.0, 4.6)), RV + V((-12.0, -1.0, 3.6)), RV + V((-12.0, -1.0, 3.2)), lens=(24, 25), e="inout", fstop=7.0))

    # ---- 43 "That left one real key in town, on a chain around his neck." detail: the key on his chest, he pats it -> rise to his smug grin
    k = 49; f0 = SF(k); f1 = SE(k)
    stand(gold, f0, GB, -90.0, **PZ.full_for(gold, "relaxed"))
    move(gold, f0 + 30, 10, shoulderL=(-60, 0, -40), elbowL=(-90, 0, 0))
    sc.frame_set(f0); bpy.context.view_layer.update(); kp43 = CHAINK.matrix_world.translation.copy() + V((0, 0, 0.3)); fw43 = fwd_of(gold, f0)
    h43 = head_at(gold, f0)
    shot(k, fly(kp43 + fw43 * 2.6 + rot_z(fw43, 90) * 0.4, h43 + fw43 * 5.0 + rot_z(fw43, 90) * 1.2 + V((0, 0, -1.6)), kp43, h43 + V((0, 0, -0.3)),
                lens=(34, 30), e="inout", fstop=4.5))

    # ---- 44 "Then he started carrying TVs out of every house." the street: he carries a TV past frozen dad + the mower; the truck full of TVs;
    #      the hero in the foreground clenches his fists
    k = 50; f0 = SF(k); f1 = SE(k)
    truck_at(f0, V((5.0, 30.0, 0)), 180.0)
    TVS = [put(tv_set(f"P_TVpile{i}"), FAR) for i in range(5)]
    for i, tv in enumerate(TVS):
        tv.location = V((5.0 - 3.0 + (i % 2) * 1.2, 30.0 - 2.0 + i * 1.8, 7.6 + (i % 3) * 1.6)); tv.keyframe_insert("location", frame=f0); key_interp(tv, f0, "CONSTANT")
    show_only(TVS, [(f0, f1)])
    stand(dad, f0, DM, 0.0, shoulderR=(-70, 0, 8), elbowR=(-30, 0, 0), shoulderL=(-70, 0, -8), elbowL=(-30, 0, 0), torso=(14, 0, 0), hipR=(-20, 0, 0), kneeR=(20, 0, 0))
    freeze(dad, f0, f1)
    walk_w(gold, f0, f1, V((17.0, 12.0, 0.25)), V((12.0, 24.0, 0.25)), period=18, arms=0)
    keep(gold, f0, f1, step=2, shoulderR=(-80, 0, 20), elbowR=(-40, 0, 0), shoulderL=(-80, 0, -20), elbowL=(-40, 0, 0))
    TV44 = put(tv_set("P_TV44", 1.0), FAR); sc.frame_set(f0); bpy.context.view_layer.update()
    TV44.location = (hand_pt(gold, "R", f0) + hand_pt(gold, "L", f0)) / 2 + V((0, 0, 0.6)); TV44.rotation_euler = (0, 0, gold["root"].rotation_quaternion.to_euler().z)
    keep_parent(TV44, gold["torso"]); show_only([TV44], [(f0, f1)])
    HP44 = V((4.0, 2.0, 0.0)); stand(hero, f0, HP44, yaw_to(HP44, V((14, 20, 0))), **PZ.full_for(hero, "angry"))
    h44 = head_at(hero, f0)
    shot(k, fly(h44 + V((-3.4, -6.0, 0.2)), h44 + V((-3.0, -5.2, 0.2)), V((12.0, 20.0, 3.0)), V((12.0, 21.0, 3.0)), lens=(24, 25), e="inout", fstop=6.0))
    tick("tw keys 28-44")


def donut(name, s=1.0):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    bpy.ops.mesh.primitive_torus_add(major_radius=0.36 * s, minor_radius=0.17 * s, location=(0, 0, 0)); t = bpy.context.object; t.name = name + "_D"
    t.data.materials.append(M("dough", (222, 160, 90), 0.6)); keep_parent(t, root)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.36 * s, minor_radius=0.15 * s, location=(0, 0, 0.06 * s)); t = bpy.context.object; t.name = name + "_Icing"
    t.scale.z = 0.7; t.data.materials.append(S12.gloss("icing_pink", (250, 140, 190), 0.3, 0.4)); keep_parent(t, root)
    return root


def magnet(name, s=1.0):
    """A giant red horseshoe magnet (opening down) with silver tips."""
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"; rm = S12.gloss("magnet_red", (230, 40, 40), 0.3, 0.4); sm = S12.gloss("magnet_tip", (220, 224, 232), 0.2, 0.6)
    bpy.ops.mesh.primitive_torus_add(major_radius=2.4 * s, minor_radius=0.8 * s, major_segments=32, location=(0, 0, 0), rotation=(math.radians(90), 0, 0))
    t = bpy.context.object; t.name = name + "_U"; t.data.materials.append(rm)
    bm = bpy.data.objects.new(name + "_cut", None)
    for v in t.data.vertices:                                         # keep the upper half only (the U)
        if v.co.z < -0.0: v.co.z = 0.0
    keep_parent(t, root)
    for sx in (-1, 1):
        keep_parent(rbox(name + "_Leg", (1.6 * s, 1.6 * s, 2.4 * s), V((sx * 2.4 * s, 0, -1.2 * s)), rm, r=0.2 * s), root)
        keep_parent(rbox(name + "_Tip", (1.62 * s, 1.62 * s, 0.9 * s), V((sx * 2.4 * s, 0, -2.85 * s)), sm, r=0.15 * s), root)
    return root


def fire_truck(name):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    rm = S12.gloss("fire_red", (220, 40, 40), 0.25, 0.6); wm = S12.gloss("fire_white", (250, 250, 250), 0.3, 0.3)
    objs = [rbox(name + "_Body", (6.6, 18.0, 5.6), V((0, 0, 3.6)), rm, r=0.4), rbox(name + "_Cab", (6.4, 5.0, 6.4), V((0, -10.0, 4.0)), rm, r=0.5),
            rbox(name + "_Stripe", (6.7, 18.2, 0.5), V((0, 0, 3.0)), wm, r=0.1), rbox(name + "_Glass", (5.8, 0.3, 2.2), V((0, -12.45, 5.2)), S12.gloss("car_glass", (120, 170, 220), 0.1, 0.8), r=0.2)]
    for sx in (-3.2, 3.2):
        for sy in (-9.0, 0.0, 6.0): objs.append(SL._cyl(name + "_Wh", V((sx, sy, 1.3)), 1.3, 0.8, M("tyre", (30, 30, 36), 0.6), rot=(0, math.radians(90), 0), v=18))
    for o in objs: keep_parent(o, root)
    arm = empty(name + "_ArmP", V((0, 4.0, 6.6))); arm.rotation_mode = "XYZ"; arm.parent = root
    keep_parent(rbox(name + "_Arm", (1.2, 22.0, 1.2), V((0, 4.0 + 11.0, 6.6)), wm, r=0.2), arm)
    tip = empty(name + "_Tip", V((0, 4.0 + 21.6, 6.6))); keep_parent(tip, arm)
    return dict(root=root, arm=arm, tip=tip)


if LOC == "tw":
    goldsh = char2("goldsh"); keyhole(goldsh, "KH_goldsh"); CHAINK2 = chain_key(goldsh, "P_Chain2"); away([goldsh], 1)
    DONUT = put(donut("P_Donut"), FAR)
    CHAIR = S11.chair("PS_Chair", 1.0, (60, 70, 90)); CHAIR.location = PS + V((0, 6.8, 0)); CHAIR.rotation_euler = (0, 0, math.radians(180))
    CHAIR2 = S11.chair("PI_Chair", 1.0, (90, 90, 100)); CHAIR2.location = PI + V((0, 4.8, 0)); CHAIR2.rotation_euler = (0, 0, math.radians(180))
    CHIEF_SEAT = PS + V((0, 6.6, 2.2)); MAN_SEAT = PI + V((0, 4.6, 2.2))
    RING = 8.6

    def on_ring(a, r=RING, z=0.08): return SQ + V((math.cos(math.radians(a)) * r, math.sin(math.radians(a)) * r, z))

    def ring_run(J, f0, f1, a0, a1, period=10, r=RING, **kw):
        """Run along the ring around the fountain from angle a0 to a1 (degrees, counter-clockwise if a1 > a0)."""
        n = max(2, int(abs(a1 - a0) / 15))
        for i in range(n):
            fa = f0 + round((f1 - f0) * i / n); fb = f0 + round((f1 - f0) * (i + 1) / n)
            run_pose(J, fa, fb, on_ring(a0 + (a1 - a0) * i / n, r), on_ring(a0 + (a1 - a0) * (i + 1) / n, r), period=period, **kw)

    def chief_frozen(f0, f1):
        sit_at(chief, f0, CHIEF_SEAT, 180.0, shoulderR=(-62, 0, 28), elbowR=(-110, 0, 0), shoulderL=(-30, 0, -10), elbowL=(-60, 0, 0), neck=(-6, 0, 0))
        freeze(chief, f0, f1)
        sc.frame_set(f0); bpy.context.view_layer.update(); DONUT.parent = None
        DONUT.location = hand_pt(chief, "R", f0) + V((0, 0, 0.25)); DONUT.rotation_euler = (math.radians(80), 0, 0)
        DONUT.keyframe_insert("location", frame=f0); DONUT.keyframe_insert("rotation_euler", frame=f0); key_interp(DONUT, f0, "CONSTANT")

    # ---- 45 "At the police station, the chief was frozen" the hero bursts in through the door, hopeful; the chief at his desk behind
    k = 51; f0 = SF(k); f1 = SE(k)
    chief_frozen(f0, SE(53)); show_only([DONUT], [(f0, SE(53)), (SF(73), SE(73))])
    run_pose(hero, f0, f0 + 24, PS + V((-11.0, 9.6, 0)), PS + V((-6.0, 1.0, 0)), period=10)
    stand(hero, f0 + 25, PS + V((-6.0, 1.0, 0)), yaw_to(PS + V((-6, 1, 0)), CHIEF_SEAT), **PZ.full_for(hero, "beg"))
    shot(k, fly(PS + V((2.0, -18.0, 6.0)), PS + V((0.5, -14.0, 5.4)), PS + V((-4.0, 4.0, 3.0)), PS + V((-3.0, 4.0, 3.0)), lens=(24, 25), e="inout", fstop=6.0))
    # ---- 46 "with a donut halfway to his mouth." the chief frozen with the donut at his open mouth; the hero pokes his cheek: nothing
    k = 52; f0 = SF(k); f1 = SE(k)
    HP46 = CHIEF_SEAT + V((-2.6, -2.4, -2.2)); stand(hero, f0, HP46, yaw_to(HP46, CHIEF_SEAT), shoulderR=(-100, 0, 10), elbowR=(-20, 0, 0))
    move(hero, f0 + 12, 6, shoulderR=(-112, 0, 4), elbowR=(0, 0, 0)); move(hero, f0 + 20, 6, shoulderR=(-100, 0, 10), elbowR=(-20, 0, 0))
    hc46 = head_at(chief, f0)
    shot(k, fly(hc46 + V((2.4, -7.6, -0.2)), hc46 + V((1.8, -5.8, -0.2)), hc46 + V((-0.8, 0, -0.6)), hc46 + V((-0.6, 0, -0.5)), lens=(26, 28), e="inout", fstop=5.0))

    # ---- 47 "I tried winding mom with her golden key." the porch: the hero cranks the golden key in frozen yawning mom with all his strength
    k = 53; f0 = SF(k); f1 = SE(k)
    YAWN = dict(shoulderR=(-170, 0, 10), elbowR=(-30, 0, 0), shoulderL=(-170, 0, -10), elbowL=(-30, 0, 0), torso=(-8, 0, 0), neck=(-14, 0, 0))
    stand(mom, f0, DPm, DOORS[(1, 1)]["yaw_out"], **YAWN); freeze(mom, f0, SE(54))
    GK47 = key_in(wkey("P_GKey47", gold=True), mom, f0, SE(54))
    wind_stance(hero, mom, f0, spread=14)
    crank(GK47, None, f0 + 4, n=4, gap=10, Wd=hero, jolt=0.0)
    m47 = (head_at(mom, f0) + head_at(hero, f0)) / 2
    shot(k, fly(m47 + rot_z(fwd_of(mom, f0), 95) * 8.0 + V((0, 0, -0.6)), m47 + rot_z(fwd_of(mom, f0), 95) * 6.8 + V((0, 0, -0.6)), m47 + V((0, 0, -0.8)), m47 + V((0, 0, -0.8)),
                lens=(26, 27), e="inout", fstop=5.0))
    # ---- 48 "It just turned backwards." over the hero's shoulder: the key spins backwards freely, sparks; his face desperate
    k = 54; f0 = SF(k); f1 = SE(k)
    wind_stance(hero, mom, f0, spread=14)
    spin_back(GK47, f0, f1, rate=-40, sparks_at=lambda: GK47.matrix_world.translation + (GK47.matrix_world.to_3x3() @ V((0, 0.5, 0))), seed=48)
    sc.frame_set(f0); bpy.context.view_layer.update(); kc48 = GK47.matrix_world.translation.copy(); hh48 = head_at(hero, f0); n48 = (mom["sock"].matrix_world.to_3x3() @ V((0, 1, 0)))
    shot(k, fly(kc48 + rot_z(n48, 60) * 3.4 + V((0, 0, -0.6)), kc48 + rot_z(n48, 55) * 2.9 + V((0, 0, -0.5)), (kc48 + hh48) / 2, (kc48 + hh48) / 2, lens=(28, 30), e="inout", fstop=4.0))

    # ================= ACT 5: the fountain chase =================
    GP49 = SQ + V((6.0, -16.0, 0.08)); truck_at(SF(55), TRK_AT, TRK_YAW)
    # ---- 49 "I jumped for his key," the hero leaps at the key on the tall man's chest; low, jolt
    k = 55; f0 = SF(k); f1 = SE(k)
    stand(gold, f0, GP49, 200.0, **PZ.full_for(gold, "hands_hips"))
    fwg = fwd_of(gold, f0); HJ0 = GP49 + fwg * 4.2; HJ0.z = 0.08
    stand(hero, f0, HJ0, yaw_to(HJ0, GP49), **PZ.full_for(hero, "ready"))
    leap(hero, f0 + 8, f0 + 22, HJ0, GP49 + fwg * 1.6, h=2.2)
    A.pose(hero, f0 + 10, shoulderR=(-170, 0, 6), elbowR=(0, 0, 0), shoulderL=(-160, 0, -6), elbowL=(0, 0, 0), hipR=(-30, 0, 0), kneeR=(60, 0, 0))
    m49 = (head_at(gold, f0) + head_at(hero, f0)) / 2
    shot(k, fly(m49 + rot_z(fwg, 90) * 9.0 + V((0, 0, -3.0)), m49 + rot_z(fwg, 90) * 8.0 + V((0, 0, -2.6)), m49 + V((0, 0, 0.4)), m49 + V((0, 0, 0.6)),
                lens=(24, 25), e="inout", fstop=6.0, hits=(f0 + 14,), hit_amp=0.06))
    # ---- 50 "but he just lifted me by my hood." he holds the hero up by the hood at arm's length, grinning; the hero kicks
    k = 56; f0 = SF(k); f1 = SE(k)
    stand(gold, f0, GP49, 200.0, shoulderR=(-105, 0, 4), elbowR=(-10, 0, 0), shoulderL=(-10, -20, 0), elbowL=(-30, 0, 0), torso=(-6, 0, 0))
    sc.frame_set(f0); bpy.context.view_layer.update(); hand50 = hand_pt(gold, "R", f0)
    # the hood sits at the back of his neck: hang him so that point is in the man's fist, facing the man
    tp(hero, f0, V((0, 0, 0)), yaw_to(hand50, GP49)); hold_pose(hero, f0 - 1)
    A.pose(hero, f0, shoulderR=(-30, 30, 0), shoulderL=(-30, -30, 0), elbowR=(-40, 0, 0), elbowL=(-40, 0, 0), hipR=(-20, 0, 0), hipL=(10, 0, 0), kneeR=(30, 0, 0), kneeL=(20, 0, 0))
    sc.frame_set(f0); bpy.context.view_layer.update()
    nk = hero["neck"].matrix_world.translation + (hero["root"].matrix_world.to_3x3() @ V((0, 0.55, 0))) * hero["root"].scale.z
    tp(hero, f0, hand50 - nk + hero["root"].matrix_world.translation + V((0, 0, -0.1)), yaw_to(hand50, GP49))
    for i, ff in enumerate(range(f0 + 2, f1, 5)):
        A.pose(hero, ff, hipR=(-40 if i % 2 else 10, 0, 0), hipL=(10 if i % 2 else -40, 0, 0), kneeR=(50 if i % 2 else 10, 0, 0), kneeL=(10 if i % 2 else 50, 0, 0))
    m50 = (head_at(gold, f0) + head_at(hero, f0)) / 2; fw50 = fwd_of(gold, f0)
    shot(k, fly(m50 + rot_z(fw50, 80) * 9.0 + V((0, 0, -3.2)), m50 + rot_z(fw50, 75) * 8.0 + V((0, 0, -3.0)), m50, m50 + V((0, 0, 0.2)), lens=(24, 25), e="inout", fstop=6.0))
    # ---- 51 "The only thing I could reach was his bag of money," detail: the dangling hero's hand stretches to the money bag in the man's left hand
    k = 57; f0 = SF(k); f1 = SE(k)
    stand(gold, f0, GP49, 200.0, shoulderR=(-105, 0, 4), elbowR=(-10, 0, 0), shoulderL=(-20, -10, 14), elbowL=(-30, 0, 0), torso=(-6, 0, 0))
    tp(hero, f0, hero["root"].matrix_world.translation.copy(), yaw_to(hand50, GP49)); hold_pose(hero, f0 - 1)
    A.pose(hero, f0, shoulderL=(-60, 0, -30), elbowL=(0, 0, 0), shoulderR=(-30, 30, 0))
    move(hero, f0 + 10, 16, shoulderL=(-20, 0, -60), elbowL=(0, 0, 0))
    BAG = put(money_bag("P_MoneyBag"), FAR); sc.frame_set(f0); bpy.context.view_layer.update()
    BAG.location = hand_pt(gold, "L", f0) + V((0, 0, -1.9)); keep_parent(BAG, gold["elbowL"]); show_only([BAG], [(SF(55), SE(59))])
    sc.frame_set(f0); bpy.context.view_layer.update(); bp51 = BAG.matrix_world.translation + V((0, 0, 1.0))
    shot(k, fly(bp51 + rot_z(fw50, 70) * 5.0 + V((0, 0, -0.4)), bp51 + rot_z(fw50, 70) * 3.8 + V((0, 0, -0.2)), bp51, bp51 + V((0, 0, 0.6)), lens=(30, 32), e="inout", fstop=4.0))
    # ---- 52 "so I grabbed it and ran." he yanks the bag, drops to the ground and runs; the man's grin -> shock; jolt
    k = 58; f0 = SF(k); f1 = SE(k); fy = f0 + 6
    stand(gold, f0, GP49, 200.0, shoulderR=(-105, 0, 4), elbowR=(-10, 0, 0), shoulderL=(-20, -10, 14), elbowL=(-30, 0, 0))
    react(gold, fy + 4, "shock")
    sc.frame_set(f0); hp52 = hero["root"].matrix_world.translation.copy(); land = V((hp52.x, hp52.y, 0.08))
    A.loc(hero["root"], fy, hp52); A.loc(hero["root"], fy + 6, land)
    run_pose(hero, fy + 7, f1 + 4, land, land + rot_z(fw50, 30) * 9.0, period=8)
    BAG.parent = None; sc.frame_set(fy); bpy.context.view_layer.update()
    BAG2 = put(money_bag("P_MoneyBag2", 0.7), FAR); grip1(BAG2, hero, "L", fy, off=(0, 0, -1.0)); show_only([BAG2], [(fy, SE(72))])
    A.scale(BAG, fy, (0, 0, 0), "CONSTANT")
    m52 = (head_at(gold, f0) + land) / 2 + V((0, 0, 2.0))
    shot(k, fly(m52 + rot_z(fw50, 90) * 12.0 + V((0, 0, 0.0)), m52 + rot_z(fw50, 90) * 11.0 + V((0, 0, 0.0)), m52, m52, lens=(24, 24), e="inout", fstop=7.0,
                hits=(fy,), hit_amp=0.07))
    # ---- 53 "He wasn't leaving without it, so he came after me." the man charges after him in a rage, toward the low camera; the hero ahead
    k = 59; f0 = SF(k); f1 = SE(k)
    run_pose(hero, f0, f1, on_ring(-140, 16.0), on_ring(-115, 10.0), period=8)
    run_pose(gold, f0 + 8, f1, on_ring(-150, 24.0), on_ring(-128, 14.0), period=10, arms=70, lean=-18)
    stand(gold, f0, on_ring(-150, 24.0), yaw_to(on_ring(-150, 24.0), on_ring(-128, 14.0)), **PZ.full_for(gold, "angry"))
    shot(k, fly(on_ring(-112, 7.0) + V((0, 0, 1.6)), on_ring(-114, 6.4) + V((0, 0, 1.4)), lambda f: head_at(gold, f) + V((0, 0, -0.6)), lambda f: head_at(gold, f) + V((0, 0, -0.6)),
                lens=(22, 23), e="inout", fstop=6.0))
    # ---- 54 "I ran around the fountain," the square from above: the round fountain, the hero on the ring, the man behind; drone rise
    k = 60; f0 = SF(k); f1 = SE(k)
    ring_run(hero, f0, f1 + 2, -110, -40, period=8); ring_run(gold, f0, f1 + 2, -160, -95, period=10, arms=70, lean=-18)
    shot(k, fly(SQ + V((-4.0, -26.0, 10.0)), SQ + V((-3.0, -16.0, 38.0)), SQ + V((0, -4.0, 0)), SQ + V((0, -1.0, 0)), lens=(24, 22), e="out", fstop=8.0))
    # ---- 55 "and every minute he ran cost him an hour." the man runs below the clock tower: the minute hand whirls
    k = 61; f0 = SF(k); f1 = SE(k)
    ring_run(gold, f0, f1 + 2, 50, 110, period=10, arms=70, lean=-18); ring_run(hero, f0, f1 + 2, 95, 150, period=8)
    mp = TWR["minute"]; mp.rotation_euler = (0, 0, 0); mp.keyframe_insert("rotation_euler", frame=f0)
    mp.rotation_euler = (0, math.radians(-360 * 6), 0); mp.keyframe_insert("rotation_euler", frame=f1); key_interp(mp, f0, "LINEAR")
    hp_ = TWR["hour"]; hp_.keyframe_insert("rotation_euler", frame=f0); hp_.rotation_euler = (0, math.radians(-60 - 180), 0); hp_.keyframe_insert("rotation_euler", frame=f1)
    key_interp(hp_, f0, "LINEAR")
    shot(k, fly(SQ + V((-6.0, -6.0, 1.2)), SQ + V((-5.0, -5.0, 1.4)), SQ + V((2.0, 14.0, 6.0)), SQ + V((0.0, 40.0, 24.0)), lens=(20, 20), e="inout", fstop=8.0))
    # ---- 56 "If he ran down here, nobody could ever wind him back up." tracking beside the hero: he glances back at the key, a sly grin
    k = 62; f0 = SF(k); f1 = SE(k)
    ring_run(hero, f0, f1 + 2, 150, 260, period=8); ring_run(gold, f0, f1 + 2, 110, 215, period=10, arms=70, lean=-18)
    keep(hero, f0 + 20, f1, step=2, neck=(0, 0, 60))
    shot(k, track(hero, (2.0, 6.5, -0.4), 26, tz=-0.8, fstop=5.0))
    # ---- 57 "So I kept the fountain between us," the two on opposite sides; the man feints, the hero mirrors; high 3/4
    k = 63; f0 = SF(k); f1 = SE(k)
    for J, a0, pn in ((hero, 270.0, "ready"), (gold, 90.0, "angry")):
        p = on_ring(a0, RING + 0.4); stand(J, f0, p, yaw_to(p, SQ), **PZ.full_for(J, pn))
    for i, ff in enumerate((f0 + 8, f0 + 20, f0 + 30)):
        s_ = 1 if i % 2 == 0 else -1
        for J, a0 in ((gold, 90.0), (hero, 270.0)):
            p = on_ring(a0 + s_ * 14, RING + 0.4); A.loc(J["root"], ff, p); J["root"].rotation_quaternion = A.q(0, 0, yaw_to(p, SQ)); J["root"].keyframe_insert("rotation_quaternion", frame=ff)
    shot(k, fly(SQ + V((-20.0, -16.0, 16.0)), SQ + V((-18.0, -15.0, 14.0)), SQ + V((0, 0, 1.0)), SQ + V((0, 0, 1.0)), lens=(24, 24), e="inout", fstop=8.0))
    # ---- 58 "just close enough that he could almost grab me." his hand almost at the hood; the hero dodges, teasing; jolt on the lunge
    k = 64; f0 = SF(k); f1 = SE(k); fl58 = f0 + 18
    ring_run(hero, f0, f1 + 2, 270, 330, period=8); ring_run(gold, f0, f1 + 2, 248, 312, period=10, arms=40, lean=-18)
    move(gold, fl58, 4, shoulderR=(-100, 0, 0), elbowR=(0, 0, 0)); move(gold, fl58 + 10, 6, shoulderR=(-30, 0, 0), elbowR=(-30, 0, 0))
    shot(k, track(hero, (6.0, -3.0, -1.2), 24, tz=-0.6, fstop=5.6, lead=(-1.6, 0, 0)))
    # ---- 59-63 laps: sweat (5), the jacket (12), slower x3 (20)
    k = 65; f0 = SF(k); f1 = SE(k)
    ring_run(gold, f0, f1 + 2, 0, 50, period=10, arms=70, lean=-18); ring_run(hero, f0, f1 + 2, 30, 80, period=8)
    for i, ff in enumerate(range(f0, f1, 6)):
        vfx.debris(head_at(gold, ff) + V((0, 0, 0.6)), ff, n=4, color=(160, 210, 255), size=0.13, speed=3.0, up=3.0, ground=-5, life=12, seed=590 + i)
    shot(k, track(gold, (-5.6, 3.0, -0.6), 26, tz=-0.6, fstop=5.0))
    k = 66; f0 = SF(k); f1 = SE(k); fj = f0 + 18
    ring_run(gold, f0, fj, 60, 80, period=10, arms=70, lean=-18); ring_run(goldsh, fj, f1 + 2, 80, 120, period=11, arms=70, lean=-20)
    ring_run(hero, f0, f1 + 2, 95, 150, period=8)
    A.scale(goldsh["root"], 0, (0.0001,) * 3, "CONSTANT"); A.scale(goldsh["root"], fj, tuple(goldsh["root"].scale) if goldsh["root"].scale.x > 0.01 else (1.12 * 1.08, 1.12 * 1.08, 1.12), "CONSTANT")
    away([gold], fj)
    JK = rbox("P_Jacket", (2.2, 1.0, 2.2), FAR, gold_m("jacket_gold", (240, 190, 50), 0.4), r=0.4); JK.rotation_mode = "XYZ"
    sc.frame_set(fj); bpy.context.view_layer.update(); pj = head_at(goldsh, fj) + V((0, 0, -1.6))
    for ff, p, rx in ((fj, pj, 0), (fj + 8, pj + V((-2.0, 1.0, 2.6)), 200), (fj + 18, SQ + V((-2.4, 2.0, 1.5)), 420)):
        JK.location = p; JK.keyframe_insert("location", frame=ff); JK.rotation_euler = (math.radians(rx), math.radians(rx * 0.4), 0); JK.keyframe_insert("rotation_euler", frame=ff)
    show_only([JK], [(fj, SE(72))])
    shot(k, fly(SQ + V((14.0, -14.0, 5.0)), SQ + V((12.0, -12.0, 4.6)), lambda f: (head_at(goldsh, f) if f >= fj else head_at(gold, f)) + V((0, 0, -1.4)),
                lambda f: (head_at(goldsh, f) if f >= fj else head_at(gold, f)) + V((0, 0, -1.4)), lens=(26, 26), e="linear", fstop=6.0))
    for kk_, (a0, a1, per, cam_off) in zip((61, 62, 63), ((130, 150, 18, (-6.0, -2.0, -0.8)), (150, 158, 28, (-1.0, -5.0, -0.8)), (158, 162, 40, (-0.6, -3.6, -0.7)))):
        f0 = SF(kk_); f1 = SE(kk_)
        ring_run(goldsh, f0, f1 + 2, a0, a1, period=per, arms=40, lean=-24, hop=0.08)
        ring_run(hero, f0, f1 + 2, a0 + 40, a1 + 46, period=10)
        shot(kk_, track(goldsh, cam_off, 26, tz=-0.6, fstop=4.5))
    # ---- 64 "He froze in the middle of a jump," the last lunge: one foot on the fountain rim, arm out - frozen; arc around the tableau
    k = 70; f0 = SF(k); f1 = SE(k); fz64 = f0 + 10
    LUNGE = dict(hipR=(-70, 0, 0), kneeR=(60, 0, 0), hipL=(40, 0, 0), kneeL=(10, 0, 0), shoulderR=(-100, 0, 0), elbowR=(0, 0, 0), shoulderL=(30, -20, 0),
                 elbowL=(-20, 0, 0), torso=(20, 0, 0), neck=(-20, 0, 0))
    GL = on_ring(170, FR - 0.2, 1.6 + 0.08); HL_ = on_ring(196, RING + 0.6)
    stand(hero, f0, HL_, yaw_to(HL_, on_ring(230, RING)), **dict(RUNP)); freeze(hero, f0, SE(71))
    stand(goldsh, f0, GL + V((0, 0, 0.6)), yaw_to(GL, HL_), **LUNGE)
    A.loc(goldsh["root"], fz64, GL + V((0, 0, 1.4))); freeze(goldsh, fz64, SE(72))
    mid64 = (head_at(goldsh, fz64) + head_at(hero, fz64)) / 2
    shot(k, fly(mid64 + V((0.0, -11.0, 1.0)), mid64 + V((5.0, -9.6, 0.4)), mid64 + V((0, 0, -0.6)), mid64 + V((0, 0, -0.6)), lens=(26, 28), e="inout", fstop=5.0,
                pivot=mid64, hits=(fz64,), hit_amp=0.05))
    # ---- 65 "one inch from my hood." CLOSE: his fingertips an inch from the hood; the hero looks back, gulps
    k = 71; f0 = SF(k); f1 = SE(k)
    move(hero, f0 + 4, 6, neck=(0, 0, 70))
    sc.frame_set(f0); bpy.context.view_layer.update(); fing = hand_pt(goldsh, "R", f0, k=0.5); hh65 = head_at(hero, f0)
    mid65 = fing.lerp(hh65, 0.5)
    shot(k, fly(mid65 + V((2.6, -3.8, 0.2)), mid65 + V((2.2, -3.2, 0.2)), mid65, mid65, lens=(32, 34), e="inout", fstop=3.2))
    # ---- 66 "I climbed the fountain and took the key off his neck." the hero on the rim lifts the chain off the frozen man, key up; low on the hero
    k = 72; f0 = SF(k); f1 = SE(k); ft66 = f0 + 24
    HR66 = on_ring(176, FR - 0.5, 1.6 + 0.08)
    stand(hero, f0, HR66 + V((0.0, -1.4, 0)), yaw_to(HR66, GL), shoulderR=(-110, 0, 10), elbowR=(-20, 0, 0), shoulderL=(-110, 0, -10), elbowL=(-20, 0, 0))
    move(hero, ft66, 8, shoulderR=(-175, 0, 4), elbowR=(0, 0, 0), shoulderL=(-20, -20, 0), elbowL=(-20, 0, 0), torso=(-8, 0, 0))
    KHOLD = wkey("P_KeyHeld", s=0.9); sc.frame_set(ft66 + 8); bpy.context.view_layer.update(); grip1(KHOLD, hero, "R", ft66 + 8, off=(0, 0, -0.2))
    show_only([KHOLD], [(ft66, SE(76))])
    A.scale(CHAINK2, ft66 - 1, tuple(CHAINK2.scale), "CONSTANT"); A.scale(CHAINK2, ft66, (0, 0, 0), "CONSTANT")
    h66 = head_at(hero, ft66 + 8)
    shot(k, fly(h66 + V((4.0, -6.0, -4.0)), h66 + V((3.2, -5.0, -3.6)), h66 + V((0, 0, -0.4)), h66 + V((0, 0, 0.6)), lens=(24, 26), e="inout", fstop=6.0))
    tick("tw keys 45-66")

if LOC == "tw":
    # ================= ACT 6: resolution =================
    # ---- 67 "I wound the chief first," the station: the hero winds the chief, he switches on and bites the donut; jolt on the bite
    k = 73; f0 = SF(k); f1 = SE(k); fb = f0 + 18
    sit_at(chief, f0, CHIEF_SEAT, 180.0, shoulderR=(-62, 0, 28), elbowR=(-110, 0, 0), shoulderL=(-30, 0, -10), elbowL=(-60, 0, 0), neck=(-6, 0, 0))
    sc.frame_set(f0); bpy.context.view_layer.update()
    DONUT.location = hand_pt(chief, "R", f0) + V((0, 0, 0.25)); DONUT.keyframe_insert("location", frame=f0); key_interp(DONUT, f0, "CONSTANT")
    move(chief, fb - 4, 4, shoulderR=(-70, 0, 34), elbowR=(-125, 0, 0), neck=(4, 0, 0))
    sc.frame_set(fb); bpy.context.view_layer.update(); DONUT.location = mouth_pt(chief, fb) + V((0, -0.3, 0)); DONUT.keyframe_insert("location", frame=fb)
    K67 = key_in(wkey("P_Key67"), chief, f0, f1)
    HP67 = CHIEF_SEAT + V((0, 2.4, -2.2))                                  # behind the chair back? no: the chair faces -Y, his back is at +Y
    wind_stance(hero, chief, f0, spread=14)
    crank(K67, chief, f0 + 2, n=2, gap=6, Wd=hero, jolt=0.0)
    hc67 = head_at(chief, f0)
    shot(k, fly(hc67 + V((4.0, -7.4, 0.2)), hc67 + V((3.4, -6.2, 0.2)), hc67 + V((0, 1.0, -0.4)), hc67 + V((0, 1.0, -0.4)), lens=(24, 26), e="inout", fstop=5.0,
                hits=(fb,), hit_amp=0.05))
    # ---- 68 "then mom and dad," the porch: mom finishes her yawn, dad beside her; both hug the hero
    k = 74; f0 = SF(k); f1 = SE(k)
    stand(hero, f0, DPm + DOORS[(1, 1)]["out"] * 2.2, DOORS[(1, 1)]["yaw_out"] + 180, shoulderR=(-60, 30, 0), shoulderL=(-60, -30, 0))
    stand(mom, f0, DPm + rot_z(DOORS[(1, 1)]["out"], 90) * 1.6, DOORS[(1, 1)]["yaw_out"] + 20, **YAWN)
    move(mom, f0 + 4, 10, shoulderR=(-80, 0, 30), elbowR=(-40, 0, 0), shoulderL=(-80, 0, -30), elbowL=(-40, 0, 0), torso=(14, 0, 0), neck=(6, 0, 0))
    stand(dad, f0, DPm + rot_z(DOORS[(1, 1)]["out"], -90) * 1.8, DOORS[(1, 1)]["yaw_out"] - 20, shoulderR=(-80, 0, 30), elbowR=(-40, 0, 0), shoulderL=(-80, 0, -30), elbowL=(-40, 0, 0), torso=(12, 0, 0))
    h68 = head_at(hero, f0)
    shot(k, fly(h68 + DOORS[(1, 1)]["out"] * 8.0 + V((0, -3.0, 1.0)), h68 + DOORS[(1, 1)]["out"] * 7.0 + V((0, -2.6, 0.8)), h68 + V((0, 0, 0.4)), h68 + V((0, 0, 0.4)),
                lens=(24, 25), e="inout", fstop=5.6))
    # ---- 69 "then 900 more people." the square from above: people switch on in a wave (hops), the hero running from one to the next; drone rise
    k = 75; f0 = SF(k); f1 = SE(k)
    for i, (J, (x, y, yw), pn) in enumerate(zip(CROWD[:9], SPOT37, PZ37)):
        stand(J, f0, SQ + V((x, y, 0.08)), yw, **PZ.full_for(J, "tired"))
        switch_on(J, f0 + 2 + i * 3, "cheer", hop=0.4)
    run_pose(hero, f0, f1 + 2, SQ + V((-16.0, -14.0, 0.08)), SQ + V((14.0, 10.0, 0.08)), period=8)
    shot(k, fly(SQ + V((-10.0, -40.0, 12.0)), SQ + V((-8.0, -46.0, 30.0)), SQ + V((0, -4.0, 1.0)), SQ + V((0, 0, 0.0)), lens=(24, 22), e="out", fstop=8.0))
    # ---- 70 "My arm got tired." the hero cranks Karen's key feebly, his arm hanging, exhausted face
    k = 76; f0 = SF(k); f1 = SE(k)
    KP70 = SQ + V((-20.0, -18.0, 0.08)); stand(karen, f0, KP70, 30.0, **PZ.full_for(karen, "tired")); freeze(karen, f0, f1)
    K70 = key_in(wkey("P_Key70"), karen, f0, f1)
    wind_stance(hero, karen, f0, one="R")
    move(hero, f0, 1, torso=(18, 0, 0), neck=(16, 0, 0), shoulderL=(10, -4, 0))
    key_spin(K70, f0 + 4, 60, dur=20)
    m70 = (head_at(hero, f0) + head_at(karen, f0)) / 2
    shot(k, fly(m70 + rot_z(fwd_of(hero, f0), 70) * 7.0 + V((0, 0, -0.6)), m70 + rot_z(fwd_of(hero, f0), 70) * 6.0 + V((0, 0, -0.6)), m70 + V((0, 0, -0.6)), m70 + V((0, 0, -0.6)),
                lens=(26, 27), e="inout", fstop=5.0))
    # ---- 71 "The rest of me didn't." he shoots off to the next person, full speed, fresh
    k = 77; f0 = SF(k); f1 = SE(k)
    run_pose(hero, f0, f1 + 2, SQ + V((-18.0, -16.0, 0.08)), SQ + V((-2.0, -2.0, 0.08)), period=8, arms=70, lean=-20, hop=0.45)
    shot(k, track(hero, (-4.0, -8.0, -0.6), 24, tz=-0.8, fstop=6.0, lead=(1.6, 1.6, 0)))
    # ---- 72 "Firefighters got the old keys back with a giant magnet." the fire truck's crane lifts a giant magnet with a cluster of wet keys
    k = 78; f0 = SF(k); f1 = SE(k)
    FT = fire_truck("P_FireTruck"); FT["root"].location = RV + V((-20.0, -28.0, 0)); FT["root"].rotation_euler = (0, 0, math.radians(180))
    FT["arm"].rotation_euler = (math.radians(-10), 0, 0)
    MAG = magnet("P_Magnet", 1.0); sc.frame_set(f0); bpy.context.view_layer.update()
    for ff, ang in ((f0, -24), (f1, 8)):
        FT["arm"].rotation_euler = (math.radians(ang), 0, 0); FT["arm"].keyframe_insert("rotation_euler", frame=ff)
    def tip_at(f):
        sc.frame_set(f); bpy.context.view_layer.update(); return FT["tip"].matrix_world.translation.copy()
    MAG.rotation_mode = "XYZ"
    for ff in range(f0, f1 + 1, 3):
        MAG.location = tip_at(ff) + V((0, 0, -4.0)); MAG.keyframe_insert("location", frame=ff)
    CL = []
    for i in range(18):
        kk = wkey(f"P_MagKey{i}", s=0.6); rr = random.Random(i + 70)
        kk.location = V((rr.uniform(-3.2, 3.2), rr.uniform(-0.8, 0.8), -3.6 - rr.uniform(0, 1.6))); kk.rotation_euler = (rr.uniform(0, 6), rr.uniform(0, 6), rr.uniform(0, 6))
        kk.parent = MAG; CL.append(kk)
    show_only([FT["root"], MAG], [(f0, f1)])
    for i in range(0, f1 - f0, 6):
        vfx.debris(tip_at(f0 + i) + V((0, 0, -8.0)), f0 + i, n=4, color=(160, 210, 255), size=0.12, speed=1.5, up=0.5, ground=RV.z - 1, life=12, seed=720 + i)
    for J, p in ((fire1, RV + V((-12.0, -22.0, 0.08))), (fire2, RV + V((-26.0, -22.0, 0.08)))):
        stand(J, f0, p, yaw_to(p, RV + V((-20, 0, 0))), **PZ.full_for(J, "cheer"))
    shot(k, fly(RV + V((-4.0, -48.0, 2.0)), RV + V((-6.0, -44.0, 3.0)), RV + V((-20.0, -6.0, 8.0)), RV + V((-20.0, -6.0, 12.0)), lens=(22, 23), e="inout", fstop=7.0))
    # ---- 73 "The police wind the man for five minutes a day, just for questions." the interrogation room: the frozen man on a chair; a cop
    #      cranks him; the chief with a notepad; an hourglass on the table
    k = 79; f0 = SF(k); f1 = SE(k); fw73 = f0 + 30
    sit_at(goldsh, f0, MAN_SEAT, 180.0, shoulderR=(0, 4, 0), shoulderL=(0, -4, 0), neck=(18, 0, 0), torso=(6, 0, 0))
    K73 = key_in(wkey("P_Key73"), goldsh, f0, SE(80))
    wind_stance(cop, goldsh, f0, one="R")
    crank(K73, goldsh, f0 + 4, n=3, gap=8, Wd=cop, jolt=0.0)
    move(goldsh, fw73, 8, neck=(-4, 0, 0), torso=(0, 0, 0))
    CP73 = PI + V((5.0, 0.0, 0.08)); stand(chief, f0, CP73, yaw_to(CP73, MAN_SEAT), shoulderR=(-60, 0, 20), elbowR=(-70, 0, 0), shoulderL=(-60, 0, -20), elbowL=(-70, 0, 0))
    NP = S8.notepad("P_Notepad", IMG("notepad_questions"), 1.2); sc.frame_set(f0); bpy.context.view_layer.update(); grip1(NP["root"], chief, "L", f0, off=(0, 0, 0.1))
    show_only([NP["root"]], [(f0, SE(80))])
    HG = empty("P_Hourglass", PI + V((-1.6, 0.4, 2.6)))
    for z, r_ in ((0.1, 0.5), (1.6, 0.5)): keep_parent(SL._cyl("P_HGcap", PI + V((-1.6, 0.4, 2.6 + z)), r_, 0.2, S12.gloss("hg_wood", (150, 100, 60), 0.4, 0.1), v=16), HG)
    keep_parent(SL._sphere("P_HGglass", PI + V((-1.6, 0.4, 3.45)), 0.45, K.glass("hg_glass", (230, 240, 255), 0.35), sc=(1, 1, 1.7), seg=14), HG)
    keep_parent(SL._sphere("P_HGsand", PI + V((-1.6, 0.4, 3.1)), 0.28, M("sand_hg", (240, 200, 110), 0.6), sc=(1, 1, 0.8), seg=10), HG)
    c73 = PI + V((0, 2.0, 4.0))
    shot(k, fly(c73 + V((6.0, -16.0, 2.6)), c73 + V((3.0, -11.0, 1.4)), c73, c73 + V((0, 1.0, -0.2)), lens=(24, 26), e="inout", fstop=6.0))
    # ---- 74 "He said one wind lasts a month." the man drowsily lifts a finger ("a month...") and freezes mid-word; the cops roll their eyes
    k = 80; f0 = SF(k); f1 = SE(k); fz74 = f0 + 30
    sit_at(goldsh, f0, MAN_SEAT, 180.0, shoulderR=(-100, 0, 0), elbowR=(-60, 0, 0), shoulderL=(0, -4, 0), neck=(-4, 0, 0))
    run_down(goldsh, fz74, droop=12)
    stand(chief, f0, CP73, yaw_to(CP73, MAN_SEAT), **PZ.full_for(chief, "arms_crossed")); react(chief, fz74 + 4, "facepalm")
    CO74 = MAN_SEAT + V((-3.6, 1.0, -2.2)); stand(cop, f0, CO74, yaw_to(CO74, MAN_SEAT), **PZ.full_for(cop, "hands_hips"))
    hg74 = head_at(goldsh, f0)
    shot(k, fly(hg74 + V((1.4, -7.6, -0.4)), hg74 + V((1.2, -6.4, -0.4)), hg74 + V((0.6, 0, -0.6)), hg74 + V((0.6, 0, -0.6)), lens=(26, 27), e="inout", fstop=5.0))
    tick("tw keys 67-74")
