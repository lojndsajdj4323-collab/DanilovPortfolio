# ================================================================== REF1 grammar + look (2026-12-07, user: "make it exactly like Ref1.mp4")
# REF1_BREAKDOWN.md: ~1.2 s shots, camera 1-3 body heights from people at chest height with a steady push, OTS with foreground,
# textured "Roblox Future" sets: glossy plank floors, cream walls, white trim, red door, stairs with a red runner, warm lamps;
# street: clapboard houses with gables and porches, lawns, asphalt with paint, trees, poles and wires.
# loc "rf": the house (RH, origin) + a street block (ST, far north). Builders are reusable for the rest of the film.

# ------------------------------------------------------------------ material library (procedural textures, object coordinates)
def _new(name, rough=0.5, coat=0.0, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = rough
    try:
        b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = 0.08
        b.inputs["Specular IOR Level"].default_value = spec
    except KeyError: pass
    m["look_done"] = True
    return m, m.node_tree, b


def _co(nt):
    tc = next((n for n in nt.nodes if n.type == "TEX_COORD"), None) or nt.nodes.new("ShaderNodeTexCoord"); return tc.outputs["Object"]


def _map(nt, vec, scale=(1, 1, 1), rot=(0, 0, 0), loc=(0, 0, 0)):
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = scale; mp.inputs["Rotation"].default_value = rot
    mp.inputs["Location"].default_value = loc; nt.links.new(vec, mp.inputs["Vector"]); return mp.outputs[0]


def _nz(nt, vec, scale, detail=3.0, rough=0.55):
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough; nt.links.new(vec, n.inputs["Vector"]); return n.outputs["Fac"]


def _cs(rgb, k=1.0): return cast.srgb(*[max(0, min(255, c * k)) for c in rgb])


def _ramp(nt, fac, stops):
    """stops = [(pos, rgb_0_255), ...] -> colour socket."""
    r = nt.nodes.new("ShaderNodeValToRGB"); el = r.color_ramp.elements
    el[0].position = stops[0][0]; el[0].color = _cs(stops[0][1]); el[1].position = stops[-1][0]; el[1].color = _cs(stops[-1][1])
    for p, c in stops[1:-1]:
        e = el.new(p); e.color = _cs(c)
    nt.links.new(fac, r.inputs["Fac"]); return r.outputs["Color"]


def _mul(nt, a, b_):
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
    ins = [s for s in mx.inputs if s.type == "RGBA"]; nt.links.new(a, ins[0]); nt.links.new(b_, ins[1])
    return [s for s in mx.outputs if s.type == "RGBA"][0]


def _bmp(nt, b, h, strength=0.4, dist=0.05, invert=False):
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = dist
    bp.invert = invert; nt.links.new(h, bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])


def _brick(nt, vec, c1, c2, mortar, w, h, msize=0.02, offset=0.5, freq=2, bias=0.0, smooth=0.1):
    t = nt.nodes.new("ShaderNodeTexBrick"); t.offset = offset; t.offset_frequency = freq
    t.inputs["Color1"].default_value = _cs(c1); t.inputs["Color2"].default_value = _cs(c2); t.inputs["Mortar"].default_value = _cs(mortar)
    t.inputs["Scale"].default_value = 1.0; t.inputs["Mortar Size"].default_value = msize; t.inputs["Mortar Smooth"].default_value = smooth
    t.inputs["Bias"].default_value = bias; t.inputs["Brick Width"].default_value = w; t.inputs["Row Height"].default_value = h
    nt.links.new(vec, t.inputs["Vector"]); return t


def _fract_rows(nt, vec, axis, pitch):
    sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(vec, sp.inputs[0])
    d = nt.nodes.new("ShaderNodeMath"); d.operation = "DIVIDE"; d.inputs[1].default_value = pitch; nt.links.new(sp.outputs[axis], d.inputs[0])
    fr = nt.nodes.new("ShaderNodeMath"); fr.operation = "FRACT"; nt.links.new(d.outputs[0], fr.inputs[0]); return fr.outputs[0]


def _cached(name):
    return bpy.data.materials.get(name)


def m_planks(name, rgb=(160, 92, 46), board=0.62, length=5.5, along="X"):
    """Glossy floorboards: staggered boards, per-board tone, streaky grain, dark seams; reflections from the coat."""
    m = _cached(name)
    if m: return m
    m, nt, b = _new(name, 0.2, 0.45, 0.55); co = _co(nt)
    vec = co if along == "X" else _map(nt, co, rot=(0, 0, math.pi / 2))
    br = _brick(nt, vec, tuple(c * 1.1 for c in rgb), tuple(c * 0.8 for c in rgb), (44, 26, 14), length, board, msize=0.016, offset=0.37, freq=1, bias=0.0, smooth=0.0)
    grain = _nz(nt, _map(nt, vec, scale=(0.22, 7.0, 7.0)), 2.2, 7.0, 0.62)
    base = _mul(nt, br.outputs["Color"], _ramp(nt, grain, [(0.3, (205, 205, 205)), (0.55, (240, 240, 240)), (0.75, (255, 255, 255))]))
    nt.links.new(base, b.inputs["Base Color"]); _bmp(nt, b, br.outputs["Fac"], 0.35, 0.03, invert=True)
    return m


def m_paint(name, rgb, rough=0.6):
    m = _cached(name)
    if m: return m
    m, nt, b = _new(name, rough, 0.0, 0.35); co = _co(nt)
    n = _nz(nt, co, 0.35, 3.0); nt.links.new(_ramp(nt, n, [(0.3, tuple(c * 0.95 for c in rgb)), (0.7, tuple(c * 1.03 for c in rgb))]), b.inputs["Base Color"])
    _bmp(nt, b, _nz(nt, co, 22.0, 2.0), 0.06, 0.02)
    return m


def m_trim(name="rf_trim", rgb=(250, 248, 242)):
    m = _cached(name)
    if m: return m
    m, nt, b = _new(name, 0.32, 0.2, 0.5); b.inputs["Base Color"].default_value = _cs(rgb); return m


def m_plain(name, rgb, rough=0.5, coat=0.0, metal=0.0):
    m = _cached(name)
    if m: return m
    m, nt, b = _new(name, rough, coat); b.inputs["Base Color"].default_value = _cs(rgb)
    if metal: b.inputs["Metallic"].default_value = metal
    return m


def m_carpet(name, rgb):
    m = _cached(name)
    if m: return m
    m, nt, b = _new(name, 0.95, 0.0, 0.2); co = _co(nt)
    fine = _nz(nt, co, 70.0, 2.0, 0.7); big = _nz(nt, co, 1.5, 2.0)
    nt.links.new(_mul(nt, _ramp(nt, fine, [(0.3, tuple(c * 0.8 for c in rgb)), (0.7, tuple(c * 1.08 for c in rgb))]),
                      _ramp(nt, big, [(0.3, (232, 232, 232)), (0.7, (255, 255, 255))])), b.inputs["Base Color"])
    _bmp(nt, b, fine, 0.45, 0.02)
    try: b.inputs["Sheen Weight"].default_value = 0.6
    except KeyError: pass
    return m


def m_wood(name, rgb, along="X", rough=0.38):
    m = _cached(name)
    if m: return m
    m, nt, b = _new(name, rough, 0.25, 0.5); co = _co(nt)
    sc_ = {"X": (0.22, 6.0, 6.0), "Y": (6.0, 0.22, 6.0), "Z": (6.0, 6.0, 0.22)}[along]
    g = _nz(nt, _map(nt, co, scale=sc_), 2.0, 6.0, 0.6)
    nt.links.new(_ramp(nt, g, [(0.3, tuple(c * 0.74 for c in rgb)), (0.55, rgb), (0.75, tuple(c * 1.12 for c in rgb))]), b.inputs["Base Color"])
    _bmp(nt, b, g, 0.12, 0.02)
    return m


def m_siding(name, rgb, pitch=0.6):
    """Clapboard: a shadow line under each board (rows on Z), a slight wedge bump, faint weathering."""
    m = _cached(name)
    if m: return m
    m, nt, b = _new(name, 0.55, 0.0, 0.4); co = _co(nt)
    fr = _fract_rows(nt, co, "Z", pitch)
    rows = _ramp(nt, fr, [(0.0, tuple(c * 0.58 for c in rgb)), (0.1, tuple(c * 0.9 for c in rgb)), (1.0, tuple(c * 1.04 for c in rgb))])
    nt.links.new(_mul(nt, rows, _ramp(nt, _nz(nt, co, 0.6, 3.0), [(0.3, (236, 236, 236)), (0.7, (255, 255, 255))])), b.inputs["Base Color"])
    _bmp(nt, b, fr, 0.55, 0.08)
    return m


def m_shingles(name, rgb):
    m = _cached(name)
    if m: return m
    m, nt, b = _new(name, 0.7, 0.0, 0.3); co = _co(nt)
    br = _brick(nt, _map(nt, co, rot=(0, 0, math.pi / 2)), tuple(c * 1.08 for c in rgb), tuple(c * 0.82 for c in rgb), tuple(c * 0.45 for c in rgb),
                1.2, 0.6, msize=0.035, offset=0.5, freq=2, smooth=0.2)
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"]); _bmp(nt, b, br.outputs["Fac"], 0.6, 0.06, invert=True)
    return m


def m_brick(name, rgb=(170, 76, 56)):
    m = _cached(name)
    if m: return m
    m, nt, b = _new(name, 0.75, 0.0, 0.3); co = _co(nt)
    br = _brick(nt, _map(nt, co, scale=(1, 1, 1)), tuple(c * 1.05 for c in rgb), tuple(c * 0.78 for c in rgb), (215, 208, 196), 0.95, 0.36, msize=0.03, smooth=0.1)
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"]); _bmp(nt, b, br.outputs["Fac"], 0.5, 0.04, invert=True)
    return m


def m_grass(name="rf_grass"):
    m = _cached(name)
    if m: return m
    m, nt, b = _new(name, 0.88, 0.0, 0.25); co = _co(nt)
    big = _nz(nt, co, 0.12, 3.0); fine = _nz(nt, co, 9.0, 4.0, 0.7)
    c = _mul(nt, _ramp(nt, big, [(0.3, (70, 138, 40)), (0.55, (96, 166, 50)), (0.75, (118, 178, 58))]),
             _ramp(nt, fine, [(0.25, (190, 200, 190)), (0.6, (245, 255, 245)), (0.8, (255, 255, 255))]))
    nt.links.new(c, b.inputs["Base Color"]); _bmp(nt, b, fine, 0.5, 0.06)
    return m


def m_leaf(name, rgb=(70, 150, 60)):
    m = _cached(name)
    if m: return m
    m, nt, b = _new(name, 0.75, 0.0, 0.3); co = _co(nt)
    n = _nz(nt, co, 1.6, 5.0, 0.65)
    nt.links.new(_ramp(nt, n, [(0.3, tuple(c * 0.55 for c in rgb)), (0.55, rgb), (0.72, tuple(c * 1.25 for c in rgb))]), b.inputs["Base Color"])
    _bmp(nt, b, n, 0.8, 0.3)
    return m


def m_asphalt(name="rf_asphalt"):
    m = _cached(name)
    if m: return m
    m, nt, b = _new(name, 0.78, 0.0, 0.35); co = _co(nt)
    n = _nz(nt, co, 14.0, 6.0, 0.7); big = _nz(nt, co, 0.15, 2.0)
    nt.links.new(_mul(nt, _ramp(nt, n, [(0.3, (54, 56, 62)), (0.7, (86, 88, 94))]), _ramp(nt, big, [(0.3, (225, 225, 230)), (0.7, (255, 255, 255))])), b.inputs["Base Color"])
    _bmp(nt, b, n, 0.25, 0.02)
    return m


def m_concrete(name="rf_concrete", rgb=(188, 186, 178), slab=5.0):
    m = _cached(name)
    if m: return m
    m, nt, b = _new(name, 0.72, 0.0, 0.35); co = _co(nt)
    br = _brick(nt, co, rgb, tuple(c * 0.95 for c in rgb), (120, 120, 118), slab, slab, msize=0.012, offset=0.0, freq=1, smooth=0.0)
    n = _nz(nt, co, 3.0, 4.0)
    nt.links.new(_mul(nt, br.outputs["Color"], _ramp(nt, n, [(0.3, (228, 228, 228)), (0.7, (255, 255, 255))])), b.inputs["Base Color"])
    _bmp(nt, b, br.outputs["Fac"], 0.3, 0.03, invert=True)
    return m


def m_glass_view(name="rf_win_glass"):
    m = _cached(name)
    if m: return m
    m, nt, b = _new(name, 0.05, 0.0, 0.8); b.inputs["Base Color"].default_value = _cs((70, 110, 160)); b.inputs["Metallic"].default_value = 0.35
    return m


# ------------------------------------------------------------------ small builders
def box(name, size, at, mat, r=0.04, rot=None, par=None):
    o = rbox(name, size, V(at), mat, r=r, rot=rot) if rot else rbox(name, size, V(at), mat, r=r)
    if par is not None: keep_parent(o, par)
    return o


def cyl(name, at, r, h, mat, rot=(0, 0, 0), v=16, par=None):
    o = SL._cyl(name, V(at), r, h, mat, rot=rot, v=v)
    if par is not None: keep_parent(o, par)
    return o


def ball(name, at, r, mat, sc_=(1, 1, 1), seg=16, par=None):
    o = SL._sphere(name, V(at), r, mat, sc=sc_, seg=seg)
    if par is not None: keep_parent(o, par)
    return o


def wall_x(name, y, x0, x1, h, mat, holes=(), t=0.4):
    """A wall along X at y (from x0 to x1, height h) with rectangular holes [(xc, w, z0, z1)]."""
    hs = sorted(holes); x = x0; out = []
    for xc, w, z0, z1 in hs:
        a, b_ = xc - w / 2, xc + w / 2
        if a > x: out.append(box(f"{name}_P", (a - x, t, h), ((x + a) / 2, y, h / 2), mat, r=0))
        if z0 > 0: out.append(box(f"{name}_Lo", (w, t, z0), (xc, y, z0 / 2), mat, r=0))
        if z1 < h: out.append(box(f"{name}_Hi", (w, t, h - z1), (xc, y, (h + z1) / 2), mat, r=0))
        x = b_
    if x < x1: out.append(box(f"{name}_P", (x1 - x, t, h), ((x + x1) / 2, y, h / 2), mat, r=0))
    return out


def window_x(name, xc, y, z0, w, h, view, inside=-1, curtains=None, sill=True):
    """A window in a wall along X: white frame + cross muntins + sill, a picture behind (view image), optional curtains (rgb)."""
    tr = m_trim(); s = inside
    K.img_plane(name + "_View", IMG(view), w * 1.6, h * 1.6, V((xc, y - s * 2.2, z0 + h / 2)), emit=1.2)
    for dx in (-w / 2, w / 2): box(name + "_FrV", (0.32, 0.5, h + 0.32), (xc + dx, y + s * 0.05, z0 + h / 2), tr, r=0.03)
    for z in (z0, z0 + h): box(name + "_FrH", (w + 0.32, 0.5, 0.32), (xc, y + s * 0.05, z), tr, r=0.03)
    box(name + "_MuV", (0.14, 0.2, h), (xc, y, z0 + h / 2), tr, r=0.02); box(name + "_MuH", (w, 0.2, 0.14), (xc, y, z0 + h * 0.55), tr, r=0.02)
    if sill: box(name + "_Sill", (w + 1.0, 0.8, 0.22), (xc, y + s * 0.45, z0 - 0.1), tr, r=0.04)
    if curtains:
        cm = m_carpet(f"rf_curtain{curtains}", curtains)
        for dx in (-w / 2 - 0.55, w / 2 + 0.55): box(name + "_Cur", (1.1, 0.3, h + 1.6), (xc + dx, y + s * 0.4, z0 + h / 2 + 0.3), cm, r=0.12)
        box(name + "_Rod", (w + 3.2, 0.12, 0.12), (xc, y + s * 0.45, z0 + h + 1.15), m_plain("rf_rod", (40, 40, 44), 0.3, metal=0.6), r=0.04)


def recessed(name, at, e=520, col=(255, 196, 128)):
    cyl(name + "_Disc", V(at) + V((0, 0, -0.02)), 0.55, 0.06, S12.done(K.glow("rf_recessed", (255, 236, 200), 2.2)), v=20)
    K.point_light(name + "_L", V(at) + V((0, 0, -2.6)), col, e, 0.2)


def pendant(name, at, drop=3.2, e=520):
    p = V(at); cyl(name + "_Cord", p - V((0, 0, drop / 2)), 0.04, drop, m_plain("rf_cord", (30, 30, 30), 0.5), v=6)
    sh = K.lathe(name + "_Shade", [(0.08, 0.0), (0.3, -0.1), (1.05, -1.1), (0.95, -1.12)], m_plain("rf_shade", (36, 42, 40), 0.35, 0.3), segs=28, close_top=False, close_bot=False)
    sh.location = p - V((0, 0, drop))
    ball(name + "_Bulb", p - V((0, 0, drop + 0.85)), 0.32, S12.done(K.glow("rf_bulb", (255, 220, 150), 9.0)), seg=12)
    K.point_light(name + "_L", p - V((0, 0, drop + 1.2)), (255, 190, 120), e, 0.15)


def lamp(name, at, h=6.0, col=(255, 232, 180), e=380, base_rgb=(60, 60, 64)):
    p = V(at); bm = m_plain("rf_lampbase" + str(base_rgb), base_rgb, 0.3, 0.2, 0.4)
    cyl(name + "_Foot", p + V((0, 0, 0.08)), 0.7, 0.16, bm, v=20); cyl(name + "_Pole", p + V((0, 0, h / 2)), 0.08, h, bm, v=8)
    sh = K.lathe(name + "_Shade", [(0.55, 0.0), (0.85, 0.0), (0.6, 1.2), (0.42, 1.2)], S12.done(K.glow("rf_lampshade", col, 2.2)), segs=24, close_top=False, close_bot=False)
    sh.location = p + V((0, 0, h - 0.4)); K.point_light(name + "_L", p + V((0, 0, h + 0.1)), (255, 200, 130), e, 0.15)


def frame_pic(name, at, w, h, rgb, along="X"):
    fr = m_wood("rf_picframe", (60, 40, 26), "Z")
    if along == "X":
        box(name + "_Fr", (w, 0.15, h), at, fr, r=0.03); box(name + "_In", (w - 0.5, 0.18, h - 0.5), V(at) + V((0, -0.02, 0)), m_plain(f"rf_pic{rgb}", rgb, 0.4), r=0.02)
    else:
        box(name + "_Fr", (0.15, w, h), at, fr, r=0.03); box(name + "_In", (0.18, w - 0.5, h - 0.5), V(at) + V((0.02, 0, 0)), m_plain(f"rf_pic{rgb}", rgb, 0.4), r=0.02)


# ------------------------------------------------------------------ THE HOUSE (ground floor, one open room, like the Ref1 house)
RH = V((0.0, 0.0, 0.0)); RW = 40.0; RD = 30.0; RHC = 12.0                  # x -20..20, y -16..14, ceiling 12
WALL_RGB = (244, 214, 150); CEIL_RGB = (236, 222, 192)
DOOR_X = -10.5; DOOR_W = 4.2; DOOR_H = 8.2
STAIR_X0 = -20.0; STAIR_X1 = -15.6; STAIR_Y0 = -1.0; STEP_D = 0.95; STEP_H = 0.85; NSTEP = 14
ISL = V((10.0, 4.0, 0.0)); ISL_L = 8.0; ISL_D = 3.2                       # kitchen island (x along), its top height set from grandma


def rf_house(isl_h=3.6):
    wm = m_paint("rf_wall", WALL_RGB); tr = m_trim()
    box("RH_Floor", (RW, RD, 0.4), (0, -1, -0.2), m_planks("rf_floor_planks"), r=0)
    box("RH_Ceil", (RW, RD, 0.4), (0, -1, RHC + 0.2), m_paint("rf_ceil", CEIL_RGB, 0.8), r=0)
    wall_x("RH_WallN", 14.2, -20.4, 20.4, RHC, wm, holes=[(DOOR_X, DOOR_W, 0, DOOR_H), (-1.0, 6.0, 3.4, 8.4), (10.0, 5.0, 4.8, 8.8)])
    box("RH_WallS", (RW + 0.8, 0.4, RHC), (0, -16.2, RHC / 2), wm, r=0)
    box("RH_WallW", (0.4, RD, RHC), (-20.2, -1, RHC / 2), wm, r=0); box("RH_WallE", (0.4, RD, RHC), (20.2, -1, RHC / 2), wm, r=0)
    for y_, sx in ((13.98, 1), (-15.98, -1)):                               # baseboards + crown along N/S
        box("RH_Base", (RW, 0.12, 0.55), (0, y_, 0.27), tr, r=0.02); box("RH_Crown", (RW, 0.3, 0.35), (0, y_, RHC - 0.18), tr, r=0.02)
    for x_ in (-19.98, 19.98):
        box("RH_Base", (0.12, RD, 0.55), (x_, -1, 0.27), tr, r=0.02); box("RH_Crown", (0.3, RD, 0.35), (x_, -1, RHC - 0.18), tr, r=0.02)
    # ---- front door (red, panelled, brass knob) on a hinge; the sunny street picture behind the opening; a doormat
    for dx in (-DOOR_W / 2 - 0.25, DOOR_W / 2 + 0.25): box("RH_DoorJamb", (0.5, 0.6, DOOR_H + 0.5), (DOOR_X + dx, 13.9, (DOOR_H + 0.5) / 2), tr, r=0.04)
    box("RH_DoorHead", (DOOR_W + 1.0, 0.6, 0.5), (DOOR_X, 13.9, DOOR_H + 0.25), tr, r=0.04)
    K.img_plane("RH_DoorView", IMG("window_view"), DOOR_W * 2.4, DOOR_H * 1.6, V((DOOR_X, 17.5, DOOR_H * 0.62)), emit=1.35)
    K.point_light("RH_DoorSun", V((DOOR_X, 16.0, DOOR_H * 0.8)), (255, 240, 210), 1600, 1.6)
    hg = empty("RH_DoorHinge", V((DOOR_X - DOOR_W / 2, 14.0, 0))); hg.rotation_mode = "XYZ"
    dm = m_plain("rf_door_red", (196, 34, 32), 0.3, 0.35); dk = m_plain("rf_door_red_dk", (150, 22, 22), 0.35, 0.3)
    box("RH_DoorPanel", (DOOR_W - 0.1, 0.3, DOOR_H - 0.05), (DOOR_X, 14.0, DOOR_H / 2), dm, r=0.04, par=hg)
    for zc in (DOOR_H * 0.28, DOOR_H * 0.7):
        for dx in (-0.95, 0.95): box("RH_DoorInset", (1.5, 0.34, DOOR_H * 0.32), (DOOR_X + dx, 13.98, zc), dk, r=0.06, par=hg)
    ball("RH_DoorKnob", (DOOR_X + DOOR_W / 2 - 0.45, 13.7, DOOR_H * 0.46), 0.2, brass_m(), seg=12, par=hg)
    hg.rotation_euler = (0, 0, 0); hg.keyframe_insert("rotation_euler", frame=0)
    box("RH_Mat", (4.4, 2.4, 0.06), (DOOR_X, 12.2, 0.03), m_carpet("rf_mat", (150, 100, 60)), r=0.1)
    # ---- entry: coat pegs + coats, shoe bench, framed photos
    box("RH_PegBoard", (4.4, 0.2, 0.45), (-4.6, 13.9, 7.0), m_wood("rf_wood_dk", (96, 60, 34)), r=0.04)
    for i, col in enumerate(((60, 110, 200), (220, 90, 60), (90, 170, 110))):
        box("RH_Coat", (1.2, 0.5, 2.6), (-6.0 + i * 1.4, 13.6, 5.7), m_carpet(f"rf_coat{col}", col), r=0.25)
    box("RH_Bench", (4.4, 1.6, 1.7), (-4.6, 13.0, 0.85), m_wood("rf_wood_mid", (150, 98, 56)), r=0.08)
    for i, col in enumerate(((240, 240, 240), (230, 60, 60), (40, 40, 50))): box("RH_Shoe", (0.6, 1.0, 0.45), (-6.0 + i * 1.3, 11.9, 0.23), m_plain(f"rf_shoe{col}", col, 0.5), r=0.12)
    frame_pic("RH_Pic1", (-4.6, 13.92, 9.6), 2.2, 1.6, (120, 180, 230)); frame_pic("RH_Pic2", (-2.0, 13.92, 9.9), 1.4, 1.8, (240, 190, 110))
    # ---- living: window with curtains, sideboard + lamp, clock, rug, floor lamp, armchair, plant
    window_x("RH_WinL", -1.0, 14.2, 3.4, 6.0, 5.0, "window_view", inside=-1, curtains=(200, 50, 46))
    box("RH_Sideb", (6.2, 1.8, 2.8), (-1.0, 12.9, 1.4), m_wood("rf_wood_mid", (150, 98, 56)), r=0.08)
    box("RH_Clock_Fr", (2.0, 0.2, 2.0), (6.0, 13.95, 9.0), tr, r=0.9)
    K.img_plane("RH_Clock", IMG("clock"), 1.8, 1.8, V((6.0, 13.8, 9.0)), emit=0.25)
    box("RH_Rug", (13.0, 9.0, 0.05), (-3.5, 3.5, 0.03), m_carpet("rf_rug_red", (178, 40, 40)), r=0.2)
    box("RH_RugIn", (11.6, 7.6, 0.06), (-3.5, 3.5, 0.04), m_carpet("rf_rug_navy", (34, 44, 96)), r=0.2)
    lamp("RH_FloorLamp", (3.6, 12.6, 0)); ball("RH_Pot", (-5.6, 12.4, 1.0), 0.9, m_plain("rf_pot", (230, 120, 60), 0.4), sc_=(1, 1, 1.1))
    for i in range(5): ball("RH_Plant", (-5.6 + math.cos(i * 1.3) * 0.5, 12.4 + math.sin(i * 1.3) * 0.5, 2.6 + (i % 2) * 0.6), 0.75, m_leaf("rf_leaf_in", (60, 150, 70)))
    # ---- stairs along the west wall: white blocks, red runner, balusters + a dark handrail, a newel post
    rn = m_carpet("rf_runner", (176, 30, 34)); hr = m_wood("rf_rail", (90, 50, 26), "Y")
    for i in range(NSTEP):
        y_ = STAIR_Y0 + i * STEP_D + STEP_D / 2; z_ = (i + 1) * STEP_H
        box("RH_Step", (STAIR_X1 - STAIR_X0, STEP_D, z_), ((STAIR_X0 + STAIR_X1) / 2, y_, z_ / 2), tr, r=0.02)
        box("RH_Run", (2.6, STEP_D + 0.04, 0.08), ((STAIR_X0 + STAIR_X1) / 2, y_, z_ + 0.04), rn, r=0.02)
        box("RH_RunR", (2.6, 0.06, STEP_H), ((STAIR_X0 + STAIR_X1) / 2, y_ - STEP_D / 2 - 0.03, z_ - STEP_H / 2), rn, r=0.01)
        box("RH_Bal", (0.16, 0.16, 3.2), (STAIR_X1 - 0.25, y_, z_ + 1.6), tr, r=0.03)
    ang = math.atan2(STEP_H, STEP_D); Ls = NSTEP * STEP_D / math.cos(ang)
    box("RH_Rail", (0.32, Ls, 0.3), (STAIR_X1 - 0.25, STAIR_Y0 + NSTEP * STEP_D / 2, NSTEP * STEP_H / 2 + 3.4), hr, r=0.08, rot=(ang, 0, 0))
    box("RH_Newel", (0.6, 0.6, 4.6), (STAIR_X1 - 0.25, STAIR_Y0 - 0.2, 2.3), tr, r=0.05); box("RH_NewelCap", (0.8, 0.8, 0.3), (STAIR_X1 - 0.25, STAIR_Y0 - 0.2, 4.7), hr, r=0.08)
    # ---- kitchen: counters + upper cabinets on the east wall, fridge, window, island with pendants, stools
    cw = m_plain("rf_cab", (246, 244, 236), 0.4, 0.15); ct = m_plain("rf_ctop", (44, 44, 50), 0.22, 0.4); gr = m_plain("rf_groove", (170, 168, 160), 0.6)
    box("RH_Counter", (3.2, 15.0, 3.6), (18.4, 4.5, 1.8), cw, r=0.04); box("RH_CTop", (3.5, 15.2, 0.3), (18.3, 4.5, 3.75), ct, r=0.04)
    for j in range(6): box("RH_CabLine", (0.05, 0.06, 3.0), (16.78, -2.0 + j * 2.6, 1.8), gr, r=0)
    box("RH_Upper", (1.8, 15.0, 3.0), (19.1, 4.5, 8.6), cw, r=0.04)
    for j in range(6): box("RH_UpLine", (0.05, 0.06, 2.6), (18.18, -2.0 + j * 2.6, 8.6), gr, r=0)
    box("RH_Fridge", (3.4, 3.4, 9.0), (18.3, 13.2 - 0.6, 4.5), m_plain("rf_steel", (200, 204, 210), 0.25, 0.3, 0.5), r=0.15)
    window_x("RH_WinK", 10.0, 14.2, 4.8, 5.0, 4.0, "window_view", inside=-1, curtains=None)
    isl_w = m_wood("rf_wood_isl", (120, 78, 44), "X")
    box("RH_Island", (ISL_L, ISL_D, isl_h - 0.3), ISL + V((0, 0, (isl_h - 0.3) / 2)), isl_w, r=0.06)
    box("RH_IslTop", (ISL_L + 0.6, ISL_D + 0.6, 0.3), ISL + V((0, 0, isl_h - 0.15)), ct, r=0.06)
    pendant("RH_Pend1", ISL + V((-2.2, 0, RHC)), drop=2.2); pendant("RH_Pend2", ISL + V((2.2, 0, RHC)), drop=2.2)      # shades above the heads
    bowl = K.lathe("RH_Bowl", [(0.0, 0.0), (0.7, 0.05), (1.0, 0.5), (0.95, 0.55), (0.65, 0.12), (0.0, 0.12)], m_plain("rf_bowl", (40, 120, 150), 0.3, 0.3), segs=24)
    bowl.location = ISL + V((1.6, 0.2, isl_h))
    for i, col in enumerate(((230, 50, 40), (250, 150, 30), (240, 70, 40))): ball("RH_Fruit", ISL + V((1.4 + (i - 1) * 0.5, 0.2 + (i % 2) * 0.3, isl_h + 0.6)), 0.38, S12.gloss(f"rf_fruit{col}", col, 0.3, 0.4), seg=12)
    put(mug("RH_Mug", 1.0, (240, 240, 236)), ISL + V((-2.6, -0.6, isl_h)))
    # ---- lights: recessed warm ceiling discs + a soft fill from the camera side
    for x_ in (-12.0, -3.0, 6.0, 14.0):
        for y_ in (-6.0, 6.0): recessed(f"RH_Rec{x_:.0f}_{y_:.0f}", (x_, y_, RHC))
    K.point_light("RH_Fill", V((0.0, -11.0, 7.5)), (255, 236, 210), 1400, 0.6)
    return hg


def stool(name, at, h, col=(176, 40, 40)):
    p = V(at); wd = m_wood("rf_wood_dk", (96, 60, 34))
    cyl(name + "_Seat", p + V((0, 0, h - 0.18)), 0.95, 0.36, m_carpet(f"rf_stool{col}", col), v=24)
    for a in range(4):
        q = p + V((math.cos(a * math.pi / 2 + 0.785) * 0.6, math.sin(a * math.pi / 2 + 0.785) * 0.6, (h - 0.36) / 2))
        cyl(name + "_Leg", q, 0.1, h - 0.36, wd, v=8)
    cyl(name + "_Ring", p + V((0, 0, h * 0.35)), 0.66, 0.1, wd, v=20)


# ------------------------------------------------------------------ THE STREET (block at ST): road along Y, sidewalks, lawns, houses
ST = V((0.0, 400.0, 0.0))
HOUSE_COLS = [((236, 232, 214), (120, 60, 50), (40, 80, 150)), ((176, 206, 230), (70, 74, 86), (200, 50, 40)), ((240, 214, 150), (110, 64, 46), (40, 120, 80)),
              ((214, 226, 196), (90, 70, 64), (220, 160, 40)), ((230, 196, 190), (64, 70, 90), (60, 60, 140))]


def house_box(name, at, yaw, cols, w=16.0, d=13.0, h=9.0, g=5.0, brick=False):
    """A clapboard house, gable to the front (local -Y = the street side): siding body, shingled roof with overhang, white corner trims,
    two windows + a gable window, a coloured door under a porch roof with white posts, steps, a brick/concrete foundation."""
    wall, roof, door = cols; root = empty(name, V((0, 0, 0))); P = []
    sm = m_brick(f"rf_hbrick{wall}", (176, 90, 66)) if brick else m_siding(f"rf_siding{wall}", wall)
    pts = [(-w / 2, 0.8), (w / 2, 0.8), (w / 2, h), (0, h + g), (-w / 2, h)]
    P.append(flat_shape(name + "_Body", pts, d, sm, y0=-d / 2))
    P.append(box(name + "_Found", (w + 0.4, d + 0.4, 0.8), (0, 0, 0.4), m_concrete("rf_found", (180, 176, 168), 3.0), r=0.02))
    a = math.atan2(g, w / 2); Ls = math.hypot(w / 2, g) + 1.4; rm = m_shingles(f"rf_shing{roof}", roof)
    for sx in (-1, 1):
        nrm = V((sx * math.sin(a), 0, math.cos(a)))
        c = V((sx * (w / 4 + 0.35 * math.cos(a)), 0, h + g / 2 - 0.35 * math.sin(a))) + nrm * 0.3
        P.append(box(name + "_Roof", (Ls, d + 1.6, 0.4), c, rm, r=0.03, rot=(0, sx * a, 0)))
    tr = m_trim()
    for sx in (-1, 1):
        for sy in (-1, 1): P.append(box(name + "_Corner", (0.45, 0.45, h - 0.8), (sx * w / 2, sy * d / 2, (h + 0.8) / 2), tr, r=0.03))
    fy = -d / 2 - 0.05
    for sx in (-1, 1):                                                   # windows: frame, dark glass, muntins
        xc = sx * w * 0.28; zc = 4.6
        P.append(box(name + "_WinG", (3.0, 0.12, 3.6), (xc, fy - 0.02, zc), m_glass_view(), r=0.02))
        P.append(box(name + "_WinF", (3.5, 0.3, 0.3), (xc, fy - 0.1, zc + 1.9), tr, r=0.03)); P.append(box(name + "_WinF", (3.7, 0.5, 0.3), (xc, fy - 0.2, zc - 1.9), tr, r=0.03))
        for dx in (-1.6, 1.6): P.append(box(name + "_WinF", (0.3, 0.3, 4.0), (xc + dx, fy - 0.1, zc), tr, r=0.03))
        P.append(box(name + "_WinM", (0.12, 0.2, 3.6), (xc, fy - 0.12, zc), tr, r=0.02)); P.append(box(name + "_WinM", (3.0, 0.2, 0.12), (xc, fy - 0.12, zc), tr, r=0.02))
        P.append(box(name + "_Shut", (0.9, 0.15, 3.8), (xc + sx * 2.2, fy - 0.08, zc), m_plain(f"rf_shutter{door}", door, 0.45), r=0.03))
    P.append(box(name + "_GWin", (1.8, 0.12, 1.4), (0, fy - 0.02, h + 1.4), m_glass_view(), r=0.02))
    P.append(box(name + "_GWinF", (2.2, 0.25, 1.8), (0, fy + 0.04, h + 1.4), tr, r=0.03))
    P.append(box(name + "_Door", (2.6, 0.2, 5.6), (0, fy - 0.05, 0.8 + 2.8), m_plain(f"rf_hdoor{door}", door, 0.35, 0.3), r=0.04))
    P.append(box(name + "_DoorFr", (3.2, 0.15, 6.0), (0, fy + 0.02, 0.8 + 3.0), tr, r=0.03))
    P.append(ball(name + "_Knob", (0.9, fy - 0.25, 3.3), 0.14, brass_m(), seg=8))
    P.append(box(name + "_Porch", (7.0, 3.6, 0.8), (0, fy - 1.8, 0.4), m_planks("rf_porch_planks", (170, 140, 110), 0.5, 4.0, "Y"), r=0.03))
    P.append(box(name + "_Step", (3.0, 1.0, 0.4), (0, fy - 4.1, 0.2), m_concrete("rf_found", (180, 176, 168), 3.0), r=0.02))
    for sx in (-1, 1): P.append(box(name + "_Post", (0.4, 0.4, 5.4), (sx * 3.1, fy - 3.3, 0.8 + 2.7), tr, r=0.04))
    P.append(box(name + "_PRoof", (7.6, 4.2, 0.35), (0, fy - 1.9, 6.5), rm, r=0.03, rot=(math.radians(-12), 0, 0)))
    P.append(box(name + "_PRail", (2.0, 0.2, 1.5), (-2.2, fy - 3.4, 1.6), tr, r=0.03)); P.append(box(name + "_PRail", (2.0, 0.2, 1.5), (2.2, fy - 3.4, 1.6), tr, r=0.03))
    for o in P: keep_parent(o, root)
    root.rotation_mode = "XYZ"; root.location = V(at); root.rotation_euler = (0, 0, math.radians(yaw))
    return root


def tree(name, at, s=1.0, rgb=(50, 116, 46), seed=1):
    rr = random.Random(seed); p = V(at); lm = m_leaf(f"rf_leaf{rgb}", rgb); bark = m_wood("rf_bark", (100, 70, 46), "Z", 0.8)
    cyl(name + "_Trunk", p + V((0, 0, 3.0 * s)), 0.5 * s, 6.0 * s, bark, v=10)
    for i in range(7):
        a = rr.uniform(0, 6.28); r_ = rr.uniform(0.6, 2.0) * s
        ball(name + "_Leaf", p + V((math.cos(a) * r_, math.sin(a) * r_, (7.4 + rr.uniform(-1.0, 1.8)) * s)), rr.uniform(2.0, 2.8) * s, lm, seg=14)


def hedge(name, at, L, along="Y", h=2.0):
    sz = (1.8, L, h) if along == "Y" else (L, 1.8, h)
    box(name, sz, V(at) + V((0, 0, h / 2)), m_leaf("rf_hedge", (56, 128, 52)), r=0.6)
    for i in range(int(L // 3)):
        off = V((0, -L / 2 + 1.5 + i * 3, h)) if along == "Y" else V((-L / 2 + 1.5 + i * 3, 0, h))
        if i % 2 == 0: ball(name + "_Fl", V(at) + off + V((0.4, 0, 0.05)), 0.28, S12.gloss("rf_flower", (230, 50, 70), 0.4, 0.2), seg=8)


def street_lamp(name, at, side=-1):
    p = V(at); pm = m_plain("rf_pole_dk", (52, 60, 58), 0.4, 0.2, 0.4)
    cyl(name + "_Pole", p + V((0, 0, 6.5)), 0.2, 13.0, pm, v=10)
    box(name + "_Arm", (2.6, 0.2, 0.2), p + V((side * 1.2, 0, 12.8)), pm, r=0.05)
    box(name + "_Head", (1.6, 0.8, 0.35), p + V((side * 2.4, 0, 12.6)), pm, r=0.1)
    box(name + "_Glass", (1.3, 0.6, 0.1), p + V((side * 2.4, 0, 12.4)), S12.done(K.glow("rf_lampglass", (255, 244, 220), 1.0)), r=0.03)


def power_line(name, x, y0, y1, step=34.0, h=15.0):
    wd = m_wood("rf_polewood", (110, 84, 60), "Z", 0.8); wire = m_plain("rf_wire", (24, 24, 26), 0.6)
    ys = [y0 + i * step for i in range(int((y1 - y0) // step) + 1)]
    for y_ in ys:
        cyl(name + "_Pole", (x, y_, h / 2), 0.32, h, wd, v=10); box(name + "_Bar", (4.0, 0.3, 0.3), (x, y_, h - 1.0), wd, r=0.04)
    for dx in (-1.6, 0.0, 1.6):
        L = ys[-1] - ys[0]; cyl(name + "_Wire", (x + dx, (ys[0] + ys[-1]) / 2, h - 0.85 - 0.4), 0.04, L, wire, rot=(math.radians(90), 0, 0), v=6)


def mailbox(name, at, col=(40, 70, 150)):
    p = V(at); cyl(name + "_Post", p + V((0, 0, 1.6)), 0.14, 3.2, m_wood("rf_wood_mid", (150, 98, 56)), v=8)
    box(name + "_Box", (0.9, 1.5, 0.9), p + V((0, 0, 3.4)), m_plain(f"rf_mailbox{col}", col, 0.35, 0.3), r=0.3)


def rf_street():
    """Road along Y at x = 0 (14 wide) through ST; sidewalks x = +-7.4..12.4; lawns; houses on both sides facing the road."""
    o = ST
    box("STR_Grass", (400, 420, 0.4), o + V((0, 40, -0.32)), m_grass(), r=0)
    box("STR_Road", (14.0, 360, 0.2), o + V((0, 40, -0.04)), m_asphalt(), r=0)
    yl = m_plain("rf_paint_y", (250, 200, 40), 0.6); wl = m_plain("rf_paint_w", (246, 246, 240), 0.6)
    for i in range(-20, 21): box("STR_Dash", (0.3, 3.0, 0.04), o + V((0, i * 6.0, 0.07)), yl, r=0)
    for sx in (-1, 1):
        box("STR_Edge", (0.25, 260, 0.04), o + V((sx * 6.4, 0, 0.07)), wl, r=0)
        box("STR_Curb", (0.5, 260, 0.45), o + V((sx * 7.2, 0, 0.12)), m_concrete("rf_curb", (196, 194, 188), 2.0), r=0.05)
        box("STR_Walk", (5.0, 260, 0.36), o + V((sx * 9.9, 0, 0.08)), m_concrete(), r=0)
    for j, y_ in enumerate((-56.0, -30.0, -4.0, 22.0, 48.0, 74.0)):
        house_box(f"STR_HE{j}", o + V((28.0, y_, 0)), -90.0, HOUSE_COLS[j % 5], brick=(j == 3))
        house_box(f"STR_HW{j}", o + V((-28.0, y_ + 12.0, 0)), 90.0, HOUSE_COLS[(j + 2) % 5], brick=(j == 1))
        box(f"STR_Path{j}", (13.0, 2.6, 0.1), o + V((19.5, y_, 0.0)), m_concrete("rf_path", (206, 204, 196), 2.6), r=0)
        box(f"STR_PathW{j}", (13.0, 2.6, 0.1), o + V((-19.5, y_ + 12.0, 0.0)), m_concrete("rf_path", (206, 204, 196), 2.6), r=0)
        hedge(f"STR_Hedge{j}", o + V((14.6, y_ + 8.0, 0)), 9.0, "Y", 1.8)
        mailbox(f"STR_Mail{j}", o + V((13.4, y_ - 2.4, 0)), [(40, 70, 150), (200, 50, 40), (40, 40, 44)][j % 3])
        tree(f"STR_Tree{j}", o + V((34.0 + (j % 2) * 4.0, y_ + 13.0, 0)), 1.0 + (j % 3) * 0.12, seed=j)
        tree(f"STR_TreeW{j}", o + V((-36.0, y_ + 24.0, 0)), 1.1, rgb=(56, 128, 64), seed=j + 20)
        tree(f"STR_TreeS{j}", o + V((17.0, y_ + 13.0, 0)), 0.8, rgb=(84, 156, 60), seed=j + 40)          # x 17: the crown stays off the sidewalk
        street_lamp(f"STR_Lamp{j}", o + V((13.0, y_ + 6.0, 0)), side=-1)
    power_line("STR_PL", o.x - 13.0, o.y - 90.0, o.y + 90.0)
    rr = random.Random(7)                                               # the far end: more houses and a loose tree line, no wall
    for j, y_ in enumerate((100.0, 126.0)):
        house_box(f"STR_HE_f{j}", o + V((28.0, y_, 0)), -90.0, HOUSE_COLS[(j + 1) % 5]); house_box(f"STR_HW_f{j}", o + V((-28.0, y_ + 12.0, 0)), 90.0, HOUSE_COLS[(j + 3) % 5])
    for i in range(26):
        tree(f"STR_FarT{i}", o + V((rr.uniform(-80, 80), rr.uniform(140, 175), 0)), rr.uniform(1.3, 2.0), rgb=((56, 128, 56), (70, 146, 60), (48, 112, 60))[i % 3], seed=100 + i)


# ------------------------------------------------------------------ THE FOOTBALL FIELD (FD): mowing stripes, white lines, goal, scoreboard, bleachers, trees
FD = V((0.0, -400.0, 0.0))


def m_field(name="rf_field"):
    m = _cached(name)
    if m: return m
    m, nt, b = _new(name, 0.85, 0.0, 0.25); co = _co(nt)
    fr = _fract_rows(nt, co, "X", 12.0)
    stripes = _ramp(nt, fr, [(0.0, (76, 150, 52)), (0.499, (76, 150, 52)), (0.5, (96, 172, 62)), (1.0, (96, 172, 62))])
    fine = _nz(nt, co, 9.0, 4.0, 0.7)
    nt.links.new(_mul(nt, stripes, _ramp(nt, fine, [(0.25, (205, 215, 205)), (0.65, (250, 255, 250)), (0.85, (255, 255, 255))])), b.inputs["Base Color"])
    _bmp(nt, b, fine, 0.45, 0.05)
    return m


def rf_field():
    o = FD; wl = m_plain("rf_line", (246, 246, 240), 0.6); tr = m_trim()
    box("FD_Grass", (420, 300, 0.4), o + V((0, 40, -0.2)), m_field(), r=0)
    for y_ in (-30.0, 60.0): box("FD_Side", (170, 0.5, 0.04), o + V((0, y_, 0.02)), wl, r=0)
    box("FD_Mid", (0.5, 90, 0.04), o + V((0, 15, 0.02)), wl, r=0)
    ring = K.lathe("FD_Circle", [(9.0, 0.0), (9.5, 0.0), (9.5, 0.04), (9.0, 0.04)], wl, segs=64, close_top=False, close_bot=False); ring.location = o + V((0, 15, 0.0))
    for sx in (-1, 1):                                                   # goals at both ends, white frames + a dark net back
        gx = o.x + sx * 75.0
        for dy in (-6.0, 6.0): cyl("FD_GoalPost", (gx, o.y + 15 + dy, 4.0), 0.3, 8.0, tr, v=10)
        cyl("FD_GoalBar", (gx, o.y + 15, 8.0), 0.3, 12.6, tr, rot=(math.radians(90), 0, 0), v=10)
        goal_net(f"FD_Net{sx}", gx, o.y + 15, sx)
    # scoreboard on two posts behind the team
    bx = o + V((5.0, 34.0, 0)); pm = m_plain("rf_pole_dk", (52, 60, 58), 0.4, 0.2, 0.4)
    for dx in (-5.5, 5.5): cyl("FD_SBPost", bx + V((dx, 0.6, 6.0)), 0.35, 12.0, pm, v=10)
    box("FD_SBFrame", (15.4, 0.8, 8.6), bx + V((0, 0.5, 14.0)), m_plain("rf_sbframe", (30, 34, 44), 0.4), r=0.1)
    K.img_plane("FD_SB", IMG("scoreboard"), 14.4, 7.8, bx + V((0, 0.0, 14.0)), emit=0.8)
    # bleachers: aluminium steps with blue seats along the far side
    al = m_plain("rf_alu", (190, 196, 204), 0.3, 0.2, 0.6); seat = m_plain("rf_seat", (40, 90, 190), 0.4, 0.2)
    for i in range(6):
        box("FD_Bleach", (60, 2.2, 0.5 + i * 1.1), o + V((-30, 66 + i * 2.2, (0.5 + i * 1.1) / 2)), al, r=0.04)
        box("FD_Seat", (60, 0.8, 0.25), o + V((-30, 65.6 + i * 2.2, 0.62 + i * 1.1)), seat, r=0.04)
    rr = random.Random(11)
    for i in range(34): tree(f"FD_Tree{i}", o + V((rr.uniform(-130, 130), rr.uniform(82, 110), 0)), rr.uniform(1.3, 2.1), rgb=((50, 116, 46), (64, 136, 54), (44, 100, 52))[i % 3], seed=200 + i)
    for i in range(6): street_lamp(f"FD_Lamp{i}", o + V((-75 + i * 30, 63, 0)), side=1)
    # both ends behind the goals: a green ball-stop fence, a tree belt, houses (the horizon is never empty)
    fm = m_plain("rf_fence", (40, 110, 70), 0.5, 0.2, 0.3)
    for sx in (-1, 1):
        fx = o.x + sx * 88.0
        for j in range(15): cyl("FD_FenceP", (fx, o.y - 40 + j * 8.0, 3.0), 0.18, 6.0, fm, v=8)
        for z_ in (0.4, 3.0, 5.9): box("FD_FenceR", (0.15, 112.0, 0.15), (fx, o.y + 16, z_), fm, r=0.03)
        for j in range(56): box("FD_FenceM", (0.06, 0.06, 5.6), (fx, o.y - 40 + j * 2.0, 3.0), fm, r=0)
        for z_ in [0.8 + i * 0.9 for i in range(6)]: box("FD_FenceM", (0.06, 112.0, 0.05), (fx, o.y + 16, z_), fm, r=0)
        for i in range(16):
            tree(f"FD_EndT{sx}_{i}", o + V((sx * rr.uniform(96, 124), rr.uniform(-60, 95), 0)), rr.uniform(1.3, 2.0), rgb=((50, 116, 46), (64, 136, 54), (44, 100, 52))[i % 3], seed=300 + i + (sx + 1) * 20)
        for j in range(5): house_box(f"FD_EndH{sx}_{j}", o + V((sx * 140.0, -45.0 + j * 30.0, 0)), -90.0 * sx, HOUSE_COLS[(j + (sx + 1)) % 5])


def goal_net(name, gx, gy, sx, w=12.0, h=8.0, dep=3.0):
    """A real goal net: a thin white mesh (back, sides, roof) on back posts, not a slab."""
    nm = m_plain("rf_netc", (244, 244, 248), 0.6); tr = m_trim(); bx = gx + sx * dep
    for dy in (-w / 2, w / 2):
        cyl(name + "_BackP", (bx, gy + dy, h * 0.4), 0.12, h * 0.8, tr, v=8)
        box(name + "_Stay", (dep, 0.12, 0.12), (gx + sx * dep / 2, gy + dy, h * 0.8), tr, r=0.02)
        box(name + "_Ground", (dep, 0.12, 0.12), (gx + sx * dep / 2, gy + dy, 0.08), tr, r=0.02)
    box(name + "_GroundB", (0.12, w, 0.12), (bx, gy, 0.08), tr, r=0.02)
    st = 0.6
    for i in range(int(w / st) + 1):                                   # back: verticals
        box(name + "_V", (0.035, 0.035, h * 0.8), (bx, gy - w / 2 + i * st, h * 0.4), nm, r=0)
        box(name + "_T", (dep, 0.035, 0.035), (gx + sx * dep / 2, gy - w / 2 + i * st, h * 0.8 + (h * 0.2) * 0.5), nm, r=0, rot=(0, sx * math.atan2(h * 0.2, dep), 0))
    for j in range(int(h * 0.8 / st) + 1):                             # back: horizontals
        box(name + "_H", (0.035, w, 0.035), (bx, gy, 0.1 + j * st), nm, r=0)
    for dy in (-w / 2, w / 2):                                         # sides
        for i in range(int(dep / st) + 1): box(name + "_SV", (0.035, 0.035, h), (gx + sx * i * st, gy + dy, h / 2), nm, r=0)
        for j in range(int(h / st) + 1): box(name + "_SH", (dep, 0.035, 0.035), (gx + sx * dep / 2, gy + dy, 0.1 + j * st), nm, r=0)


# ------------------------------------------------------------------ REF1 camera: close, chest height, a steady push (+ drift)
def rcam(t, az, d, h, lens=30, push=0.12, slide=0.0, fstop=2.8, roll=(0.0, 0.0), t1=None, lens1=None, e="linear"):
    t = V(t); dv = cdir(az); sd = rot_z(dv, 90)
    p0 = t + dv * d + V((0, 0, h)); p1 = t + dv * d * (1 - push) + sd * slide + V((0, 0, h))
    return fly(p0, p1, t, V(t1) if t1 is not None else t, lens=(lens, lens1 or lens * 1.04), roll=roll, e=e, fstop=fstop)


def sock_at(J, f):
    sc.frame_set(f); bpy.context.view_layer.update(); return J["sock"].matrix_world.translation.copy()


def chest_at(J, f):
    t0, t1 = None, None
    sc.frame_set(f); bpy.context.view_layer.update(); return J["torso_obj"].matrix_world.translation.copy()


def pillow_up(J, name, f, col):
    """A pillow held over the head in both hands, riding on the torso."""
    P_ = pillow(name, 1.15 * J["root"].scale.z, col); sc.frame_set(f); bpy.context.view_layer.update()
    hm_ = (hand_pt(J, "R", f) + hand_pt(J, "L", f)) / 2; top = head_at(J, f) + V((0, 0, 1.0 * J["root"].scale.z))
    P_.location = V((hm_.x, hm_.y, max(hm_.z + 0.5, top.z + 0.75 * J["root"].scale.z))); P_.rotation_mode = "XYZ"
    P_.rotation_euler = (0, 0, J["root"].rotation_quaternion.to_euler().z); bpy.context.view_layer.update(); keep_parent(P_, J["elbowR"])
    return P_


def rf_warm():
    """REF1: the house is lit by warm lamps (the look pass makes every lamp neutral-white): amber recessed + pendants, a warm fill."""
    for o in bpy.data.objects:
        if o.type != "LIGHT" or not o.name.startswith("RH_"): continue
        if "DoorSun" in o.name: o.data.color = (1.0, 0.93, 0.8); continue
        o.data.color = (1.0, 0.70, 0.42) if "Fill" not in o.name else (1.0, 0.82, 0.62)
        o.data.energy *= 1.35


def rf_sky():
    """REF1 daylight sky: pale, almost white at the horizon, clear blue overhead (the look's sky was one flat deep blue)."""
    nt = sc.world.node_tree
    for n in nt.nodes:
        if n.type != "HUE_SAT": continue
        lk = n.outputs[0].links
        if lk and lk[0].to_socket.identifier.endswith("A") or (lk and lk[0].to_socket == [x for x in lk[0].to_node.inputs if x.name == "A" and x.type == "RGBA"][0]):
            n.inputs["Saturation"].default_value = 0.5; n.inputs["Value"].default_value = 1.9
        else:
            n.inputs["Saturation"].default_value = 1.05; n.inputs["Value"].default_value = 1.45


# ------------------------------------------------------------------ GAG PASS sets + props (2026-12-07)
CL = V((0.0, -200.0, 0.0))                                               # the classroom (x -18..18, y -14..12, h 12)


def rf_classroom(seat_h, desk_h):
    o = CL; tr = m_trim(); wm = m_paint("rf_wall_class", (196, 228, 204))
    box("CL_Floor", (36, 26, 0.4), o + V((0, -1, -0.2)), m_planks("rf_floor_class", (176, 118, 66), 0.55, 4.5), r=0)
    box("CL_Ceil", (36, 26, 0.4), o + V((0, -1, 12.2)), m_paint("rf_ceil_c", (240, 236, 222), 0.8), r=0)
    box("CL_WallN", (36.8, 0.4, 12), o + V((0, 12.2, 6)), wm, r=0); box("CL_WallS", (36.8, 0.4, 12), o + V((0, -14.2, 6)), wm, r=0)
    box("CL_WallE", (0.4, 26, 12), o + V((18.2, -1, 6)), wm, r=0)
    for i, yc in enumerate((-8.0, 0.0, 8.0)):                            # west wall with three windows
        pass
    holes = []
    for y0, y1 in ((-14.0, -10.6), (-5.4, -2.6), (2.6, 5.4), (10.6, 12.0)):
        box("CL_WallW", (0.4, y1 - y0, 12), o + V((-18.2, (y0 + y1) / 2, 6)), wm, r=0)
    for yc in (-8.0, 0.0, 8.0):
        box("CL_WallWlo", (0.4, 5.2, 3.6), o + V((-18.2, yc, 1.8)), wm, r=0); box("CL_WallWhi", (0.4, 5.2, 3.4), o + V((-18.2, yc, 10.3)), wm, r=0)
        K.img_plane(f"CL_View{yc:.0f}", IMG("window_view"), 9.0, 7.0, o + V((-21.0, yc, 6.2)), rot=(math.radians(90), 0, math.radians(-90)), emit=1.3)
        for dz in (3.6, 8.6): box("CL_WinH", (0.5, 5.4, 0.3), o + V((-18.0, yc, dz)), tr, r=0.03)
        for dy in (-2.6, 2.6): box("CL_WinV", (0.5, 0.3, 5.3), o + V((-18.0, yc + dy, 6.1)), tr, r=0.03)
        box("CL_WinM", (0.2, 0.14, 5.0), o + V((-18.0, yc, 6.1)), tr, r=0.02)
    for x_ in (-17.98, 17.98): box("CL_Base", (0.12, 26, 0.55), o + V((x_, -1, 0.27)), tr, r=0.02)
    for y_ in (11.98, -13.98): box("CL_Base", (36, 0.12, 0.55), o + V((0, y_, 0.27)), tr, r=0.02)
    # chalkboard + tray, teacher's desk, posters, clock, a door
    box("CL_BoardFr", (18.6, 0.3, 6.6), o + V((0, 11.92, 6.4)), m_wood("rf_wood_mid", (150, 98, 56)), r=0.05)
    K.img_plane("CL_Board", IMG("chalkboard"), 17.6, 5.8, o + V((0, 11.74, 6.4)), emit=0.15)
    box("CL_Tray", (17.6, 0.6, 0.18), o + V((0, 11.5, 3.0)), m_wood("rf_wood_mid", (150, 98, 56)), r=0.03)
    box("CL_TDesk", (6.4, 3.0, 3.4), o + V((-10.5, 7.0, 1.7)), m_wood("rf_wood_dk", (96, 60, 34)), r=0.06)
    put(apple("CL_Apple"), o + V((-9.0, 7.0, 3.4))); put(mug("CL_Mug", 1.0, (240, 200, 60)), o + V((-11.8, 7.4, 3.4)))
    for i, (yc, col) in enumerate(((-10.0, (240, 120, 90)), (-4.0, (110, 180, 240)), (2.0, (250, 210, 90)))):
        frame_pic(f"CL_Poster{i}", o + V((17.92, yc, 7.4)), 3.2, 4.0, col, along="Y")
    box("CL_ClockFr", (1.9, 0.2, 1.9), o + V((10.5, 11.95, 10.3)), tr, r=0.9); K.img_plane("CL_Clock", IMG("clock"), 1.7, 1.7, o + V((10.5, 11.8, 10.3)), emit=0.25)
    box("CL_Door", (0.3, 4.2, 8.2), o + V((18.0, 8.0, 4.1)), m_wood("rf_wood_mid", (150, 98, 56)), r=0.04)
    for xc in (-7.0, 0.0, 7.0):                                         # desks for 3 x 2 kids (seats are stools: the keyholes stay visible)
        for yc in (-2.0, -8.0):
            box("CL_Desk", (4.4, 2.4, 0.3), o + V((xc, yc + 1.9, desk_h)), m_wood("rf_wood_desk", (196, 150, 96)), r=0.06)
            for dx in (-1.9, 1.9): box("CL_DeskLeg", (0.25, 2.0, desk_h - 0.15), o + V((xc + dx, yc + 1.9, (desk_h - 0.15) / 2)), m_plain("rf_steel_dk", (90, 96, 104), 0.35, 0.2, 0.5), r=0.04)
            stool(f"CL_Stool{xc:.0f}_{yc:.0f}", o + V((xc, yc, 0)), seat_h, (60, 130, 200))
    for x_ in (-9.0, 0.0, 9.0):
        for y_ in (-8.0, 4.0): recessed(f"CL_Rec{x_:.0f}_{y_:.0f}", o + V((x_, y_, 12.0)))
    K.point_light("CL_Fill", o + V((0, -10.0, 7.0)), (255, 240, 220), 1300, 0.6)


def grill(name, at):
    p = V(at); bk = m_plain("rf_grill", (34, 34, 38), 0.35, 0.3, 0.5)
    bowl = K.lathe(name + "_Bowl", [(0.0, 0.0), (1.2, 0.3), (1.55, 1.0), (1.6, 1.3), (0.0, 1.3)], bk, segs=28); bowl.location = p + V((0, 0, 2.4))
    box(name + "_Grate", (2.9, 2.9, 0.08), p + V((0, 0, 3.72)), m_plain("rf_grate", (150, 150, 156), 0.3, 0.2, 0.8), r=0.6)
    for a in (0, 120, 240):
        q = p + V((math.cos(math.radians(a)) * 0.9, math.sin(math.radians(a)) * 0.9, 1.25))
        box(name + "_Leg", (0.14, 0.14, 2.6), q, bk, r=0.04, rot=(math.radians(8 * math.sin(math.radians(a))), math.radians(-8 * math.cos(math.radians(a))), 0))
    lid = K.lathe(name + "_Lid", [(0.0, 1.2), (1.0, 1.0), (1.5, 0.4), (1.6, 0.0), (1.4, 0.0), (0.0, 1.0)], bk, segs=28)
    lid.location = p + V((2.0, 0.6, 0.0)); lid.rotation_euler = (math.radians(80), 0, 0)
    for i in range(3): cyl(name + "_Sausage", p + V((-0.6 + i * 0.6, -0.7, 3.84)), 0.16, 1.1, m_plain("rf_sausage", (170, 70, 40), 0.4, 0.3), rot=(math.radians(90), 0, 0), v=10)


def burger(name):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    keep_parent(cyl(name + "_Patty", (0, 0, 0), 0.75, 0.3, m_wood("rf_patty", (110, 58, 30), "X", 0.7), v=20), root)
    keep_parent(cyl(name + "_Cheese", (0, 0, 0.17), 0.8, 0.06, m_plain("rf_cheese", (250, 190, 40), 0.4), v=4), root)
    return root


def spatula(name):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    keep_parent(box(name + "_H", (0.16, 0.16, 1.6), (0, 0, -0.2), m_wood("rf_wood_dk", (96, 60, 34)), r=0.05), root)
    keep_parent(box(name + "_B", (0.9, 0.06, 0.8), (0, 0, -1.3), m_plain("rf_steel", (200, 204, 210), 0.25, 0.3, 0.5), r=0.05), root)
    return root


def school_bus(name, at, rz=0.0):
    """A yellow school bus, front at local -Y, door on the local +X side."""
    root = empty(name, V((0, 0, 0))); yl = m_plain("rf_bus", (250, 190, 20), 0.35, 0.4); bk = m_plain("rf_bus_blk", (30, 30, 34), 0.4, 0.2)
    gl = m_glass_view(); P = []
    P.append(box(name + "_Body", (6.6, 22.0, 6.2), (0, 2.0, 3.9), yl, r=0.5)); P.append(box(name + "_Hood", (6.0, 4.4, 2.8), (0, -11.2, 2.4), yl, r=0.4))
    for sx in (-1, 1):
        P.append(box(name + "_Stripe", (0.1, 22.0, 0.3), (sx * 3.32, 2.0, 3.0), bk, r=0.02))
        for i in range(7): P.append(box(name + "_Win", (0.1, 2.3, 1.9), (sx * 3.32, -6.0 + i * 2.9, 5.4), gl, r=0.1))
        for yy in (-8.0, 8.0): P.append(cyl(name + "_Wheel", (sx * 2.9, yy, 1.1), 1.1, 0.9, bk, rot=(0, math.radians(90), 0), v=20))
    P.append(box(name + "_Wind", (5.6, 0.1, 2.4), (0, -9.02, 5.4), gl, r=0.1)); P.append(box(name + "_Door", (0.12, 2.0, 4.6), (3.34, -6.8, 3.2), gl, r=0.05))
    P.append(box(name + "_Bumper", (6.8, 0.5, 0.6), (0, -13.4, 1.2), bk, r=0.1))
    for sx in (-2.2, 2.2): P.append(ball(name + "_Lamp", (sx, -13.42, 2.4), 0.35, S12.done(K.glow("rf_buslamp", (255, 240, 200), 3.0)), seg=10))
    P.append(cyl(name + "_Stop", (-3.6, -6.0, 4.4), 0.8, 0.12, m_plain("rf_stopsign", (220, 30, 30), 0.4), rot=(0, math.radians(90), 0), v=8))
    # the rear (+Y end, y = 13): two window panes + emergency door frame, red tail lights, amber flashers, a black bumper
    ry = 13.0; tr = m_trim()                                             # layers 0.06 apart (no z-fight flicker): door frame < door < glass
    P.append(box(name + "_RDoor", (3.4, 0.16, 5.0), (0, ry, 3.6), bk, r=0.05)); P.append(box(name + "_RDoorIn", (3.0, 0.16, 4.6), (0, ry + 0.06, 3.6), yl, r=0.05))
    for sx in (-1, 1): P.append(box(name + "_RWinD", (1.1, 0.16, 1.6), (sx * 0.72, ry + 0.12, 4.9), gl, r=0.06))
    for sx in (-2.45, 2.45): P.append(box(name + "_RWin", (1.3, 0.16, 2.0), (sx, ry + 0.06, 5.2), gl, r=0.08))
    tail = S12.done(K.glow("rf_bustail", (255, 40, 30), 2.5)); amb = S12.done(K.glow("rf_busamber", (255, 170, 30), 2.5))
    for sx in (-2.6, 2.6):
        P.append(box(name + "_Tail", (0.7, 0.2, 0.9), (sx, ry + 0.12, 2.6), tail, r=0.1)); P.append(box(name + "_TailB", (0.5, 0.2, 0.5), (sx, ry + 0.12, 1.75), amb, r=0.1))
        for yy in (-9.05, ry + 0.12): P.append(box(name + "_Flash", (0.7, 0.2, 0.5), (sx, yy, 6.75), amb if yy < 0 else tail, r=0.1))
    P.append(box(name + "_RBumper", (6.8, 0.5, 0.6), (0, ry + 0.3, 1.2), bk, r=0.1))
    P.append(box(name + "_RSign", (3.2, 0.16, 0.6), (0, ry + 0.06, 6.55), bk, r=0.05))
    for o in P: keep_parent(o, root)
    root.rotation_mode = "XYZ"; root.location = V(at); root.rotation_euler = (0, 0, math.radians(rz))
    return root


def stopwatch(name):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    keep_parent(cyl(name + "_C", (0, 0, 0), 0.38, 0.14, m_plain("rf_steel", (200, 204, 210), 0.25, 0.3, 0.5), rot=(math.radians(90), 0, 0), v=20), root)
    keep_parent(cyl(name + "_F", (0, -0.08, 0), 0.32, 0.02, m_plain("rf_watchface", (250, 250, 250), 0.3), rot=(math.radians(90), 0, 0), v=20), root)
    keep_parent(box(name + "_Btn", (0.12, 0.12, 0.16), (0, 0, 0.44), m_plain("rf_steel", (200, 204, 210), 0.25, 0.3, 0.5), r=0.03), root)
    return root


def scratcher(name):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    keep_parent(cyl(name + "_Stick", (0, 0, -1.4), 0.08, 3.4, m_wood("rf_wood_mid", (150, 98, 56)), v=8), root)
    keep_parent(box(name + "_Hand", (0.4, 0.14, 0.4), (0, 0, -3.15), m_wood("rf_wood_mid", (150, 98, 56)), r=0.08), root)
    return root


def orange_slice(name):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    keep_parent(ball(name + "_O", (0, 0, 0), 0.32, m_plain("rf_orange", (255, 140, 20), 0.35, 0.3), sc_=(1, 0.5, 0.6), seg=10), root)
    return root


def cards(name):
    root = empty(name, V((0, 0, 0))); root.rotation_mode = "XYZ"
    for i in range(3): keep_parent(box(name + f"_C{i}", (0.42, 0.04, 0.6), ((i - 1) * 0.16, 0, 0.0), m_plain("rf_card", (250, 250, 250), 0.4), r=0.02,
                                       rot=(0, math.radians((i - 1) * 18), 0)), root)
    return root


def kneel_at(J, f, at, yaw, **arms):
    """Kneeling on the right knee (root lowered half a leg), torso upright."""
    s = J["root"].scale.z; lh = J["B"]["leg"][1] * s
    stand(J, f, V(at) - V((0, 0, lh * 0.5)), yaw, **dict(dict(hipR=(-90, 0, 4), kneeR=(90, 0, 0), hipL=(0, 0, -4), kneeL=(90, 0, 0)), **arms))


def shot_end(f):
    return SE(max(k_ for k_ in range(len(SW)) if SF(k_) <= f))


if LOC == "rf":
    POST_LOOK.append(rf_warm); POST_LOOK.append(rf_sky)
    dummy()
    W_ = ["teacher", "boy", "sk1", "sk2", "sk3", "sk4", "kidC", "gma", "dad", "pjA", "pjB", "pjC", "mom", "dadpj", "spinner", "karen", "oldman",
          "mom2", "kidA", "mom3", "kidB", "mom4", "nmom", "mail", "coach", "pl1", "pl2", "pl3", "pl4", "pl5", "pl6", "op1", "op2", "op3", "op4"]
    C = {w: char2(w) for w in W_}
    for J in C.values(): keyhole(J, "KH_" + J["root"].name)
    PL = [C[f"pl{i}"] for i in range(1, 7)]; OP = [C[f"op{i}"] for i in range(1, 5)]
    s_g = C["gma"]["root"].scale.z; LEG_G = C["gma"]["B"]["leg"][1] * s_g
    tb0, tb1 = torso_bb(C["gma"]); TOR_G = tb1.z - tb0.z
    SEAT_H = LEG_G * 0.98; ISL_H = SEAT_H + TOR_G * 0.45
    LEG_K = C["sk1"]["B"]["leg"][1] * C["sk1"]["root"].scale.z; tk0, tk1 = torso_bb(C["sk1"])
    SEAT_K = LEG_K * 0.98; DESK_K = SEAT_K + (tk1.z - tk0.z) * 0.5
    HG = rf_house(ISL_H); rf_street(); rf_field(); rf_classroom(SEAT_K, DESK_K)
    away(list(C.values()), 1)
    for J in C.values(): ring_state(J, 0, "on", flash=False)
    WVIEW = [o for o in bpy.data.objects if o.name.startswith(("RH_DoorView", "RH_WinL_View", "RH_WinK_View"))]
    tick("rf: sets + cast")

    def door(f, ang):
        HG.rotation_euler = (0, 0, math.radians(ang)); HG.keyframe_insert("rotation_euler", frame=f); key_interp(HG, f, "CONSTANT")
    door(0, 0)

    # ================= 0-2 THE CLASS: the teacher runs down mid-word; the prankster pockets her key; silent cheering =================
    TP = CL + V((1.5, 9.8, 0)); KIDS = [("sk1", -7.0, -2.0), ("sk2", 7.0, -2.0), ("sk3", -7.0, -8.0), ("sk4", 7.0, -8.0), ("boy", 0.0, -2.0)]
    WRITE = dict(shoulderR=(-150, 0, 18), elbowR=(-30, 0, 0), shoulderL=(-10, -8, 0), elbowL=(-30, 0, 0))
    def seat_kids(f, skip=()):
        for w, x, y in KIDS:
            if w in skip: continue
            sit_at(C[w], f, CL + V((x, y, SEAT_K)), A.yaw_to((0, 1)), shoulderR=(-60, 0, 10), elbowR=(-40, 0, 0), shoulderL=(-60, 0, -10), elbowL=(-40, 0, 0))
    k = 0; f0 = SF(k); f1 = SE(k); fz = f0 + 16
    T_ = C["teacher"]; stand(T_, f0, TP, A.yaw_to((0, 1)), **WRITE)
    for i, ff in enumerate(range(f0 + 2, fz, 4)): A.pose(T_, ff, shoulderR=(-150 + (6 if i % 2 else -6), 0, 18 + (8 if i % 2 else -8)), elbowR=(-30, 0, 0))
    KT = key_in(wkey("P_KeyT", s=0.95), T_, f0, SE(1))
    key_spin(KT, f0 + 1, -150, dur=SF(1) + 14 - f0 - 1)                   # the key unwinds... slower... stops
    run_down(T_, fz, droop=6); ring_state(T_, fz, "off")
    seat_kids(f0)
    shot(k, rcam(CL + V((0.5, 4.0, 4.6)), -14, 16.5, 1.6, lens=26, push=0.08, slide=0.6, fstop=6.0))
    k = 1; f0 = SF(k); f1 = SE(k)
    seat_kids(f0); freeze(T_, f0, f1)
    for w in ("sk1", "boy"): react(C[w], f0 + 6, "shock", feet=False)
    q1 = sock_at(T_, f0)
    shot(k, fly(q1 + V((-2.6, -7.4, -0.6)), q1 + V((-1.6, -4.6, -0.4)), q1 + V((0, 0, 0.4)), q1, lens=(30, 34), e="inout", fstop=3.2))
    k = 2; f0 = SF(k); f1 = SE(k)
    seat_kids(f0, skip=("boy",)); freeze(T_, f0, f1)
    BP2 = q1 + V((0.4, -2.4, 0)); BP2.z = CL.z
    stand(C["boy"], f0, BP2, A.yaw_to((0, 1)), shoulderR=(-95, 0, 6), elbowR=(-20, 0, 0), shoulderL=(-20, -10, 0), elbowL=(-30, 0, 0))
    KT2 = wkey("P_KeyT2", s=0.95); sc.frame_set(f0); bpy.context.view_layer.update()   # the key is out: in the boy's hand, then his pocket
    grip1(KT2, C["boy"], "R", f0, off=(0, 0, -0.1)); show_only([KT2], [(f0, f1)])
    move(C["boy"], f0 + 8, 6, shoulderR=(-20, 0, 10), elbowR=(-60, 0, 0))
    react(C["boy"], f0 + 18, "sly")
    for i, (w, x, y) in enumerate(KIDS[:4]): react(C[w], f0 + 8 + i * 2, "cheer", feet=False)
    shot(k, rcam(CL + V((0.8, 6.0, 4.0)), 62, 14.0, 3.4, lens=26, push=0.1, slide=-0.6, fstop=6.0, t1=CL + V((0.4, 5.0, 3.6))))

    # ================= 3-4 GRANDMA: one big crank -> she mows the lawn at night with a headlamp =================
    k = 3; f0 = SF(k); f1 = SE(k)
    GP3 = V((-2.0, 3.0, 0)); GMA = C["gma"]; KC = C["kidC"]
    stand(GMA, f0, GP3, A.yaw_to((0.3, -1)), **PZ.full_for(GMA, "relaxed")); run_down(GMA, f0, droop=10); ring_state(GMA, f0, "off", flash=False)
    K3 = key_in(wkey("P_Key3", s=1.0), GMA, f0, f1)
    wind_stance(KC, GMA, f0, spread=10)
    crank(K3, GMA, f0 + 4, n=1, gap=18, Wd=KC, jolt=0.0)
    ring_state(GMA, f0 + 20, "on"); switch_on(GMA, f0 + 21, "cheer", hop=0.45)
    t3 = (head_at(GMA, f0) + head_at(KC, f0)) / 2 + V((0, 0, -1.2))
    shot(k, rcam(t3, -72, 12.5, 0.6, lens=28, push=0.1, slide=0.6, fstop=5.0))
    k = 4; f0 = SF(k); f1 = SE(k)
    MW = put(mower("P_Mower"), FAR); show_only([MW], [(f0, f1)])
    G0 = ST + V((16.3, 57.0, 0.18)); G1 = ST + V((16.3, 52.5, 0.18))   # draft3 review: x 17.5 ran the mower into the porch
    walk_w(GMA, f0, f1, G0, G1, period=16, arms=0, lean=0)
    keep(GMA, f0, f1, step=4, shoulderR=(-70, 0, 8), elbowR=(-20, 0, 0), shoulderL=(-70, 0, -8), elbowL=(-20, 0, 0))
    for ff, p in ((f0, G0), (f1, G1)):
        MW.location = p + V((0, -3.4, -0.18)); MW.rotation_euler = (0, 0, 0); MW.keyframe_insert("location", frame=ff); MW.keyframe_insert("rotation_euler", frame=ff)
    key_interp(MW, f0, "LINEAR")
    for _fc in A._fcurves(MW.animation_data.action):
        if _fc.data_path == "scale":
            for _kp in _fc.keyframe_points: _kp.interpolation = "CONSTANT"   # LINEAR scale shrank the mower over the shot
    LAMPH = ball("P_HeadLamp", FAR, 0.22, S12.done(K.glow("rf_headlamp", (255, 255, 220), 12.0)), seg=10)
    sc.frame_set(f0); bpy.context.view_layer.update(); LAMPH.location = head_at(GMA, f0) + fwd_of(GMA, f0) * 0.75 + V((0, 0, 0.5)); keep_parent(LAMPH, GMA["head"]); LAMPH.hide_render = True   # draft3 review: the glow ball read as a firefly
    HL_ = bpy.data.lights.new("P_HeadLampL", "SPOT"); HL_.energy = 2400; HL_.spot_size = math.radians(50); HL_.color = (1.0, 0.95, 0.8)
    hlo = bpy.data.objects.new("P_HeadLampL", HL_); sc.collection.objects.link(hlo); hlo.location = LAMPH.location
    hlo.rotation_euler = (math.radians(70), 0, 0); keep_parent(hlo, GMA["head"]); show_only([LAMPH], [(f0, f1)])
    hlo.hide_render = True; hlo.keyframe_insert("hide_render", frame=0); hlo.hide_render = False; hlo.keyframe_insert("hide_render", frame=f0)
    hlo.hide_render = True; hlo.keyframe_insert("hide_render", frame=f1 + 1)
    for i, ff in enumerate(range(f0, f1, 4)):
        sc.frame_set(ff); bpy.context.view_layer.update(); mp_ = MW.matrix_world.translation.copy()
        vfx.debris(mp_ + V((0, 0, 0.6)), ff, n=6, color=(90, 200, 70), size=0.12, speed=3.5, up=3.0, ground=ST.z, life=12, seed=300 + i)
    t4 = (G0 + G1) / 2 + V((0, 0, 3.0))
    shot(k, rcam(t4, -62, 14.0, 1.4, lens=28, push=0.1, slide=0.8, fstop=5.6))

    # ================= 5-7 BBQ: dad flips a burger and freezes; SPLAT on his head; the boy winds him, he flips an empty spatula =================
    GR = ST + V((17.0, 42.0, 0.18)); grill("P_Grill", GR)
    DAD = C["dad"]; DP5 = GR + V((0, 2.4, 0))
    BG = burger("P_Burger"); SPT = spatula("P_Spatula")
    k = 5; f0 = SF(k); f1 = SE(k); fz = f0 + 12
    stand(DAD, f0, DP5, A.yaw_to((0, -1)), shoulderR=(-60, 0, 10), elbowR=(-30, 0, 0), shoulderL=(-10, -10, 0), elbowL=(-20, 0, 0))
    move(DAD, f0 + 2, 6, shoulderR=(-135, 0, 10), elbowR=(-10, 0, 0))
    run_down(DAD, fz, droop=0); ring_state(DAD, fz, "off")
    sc.frame_set(f0); bpy.context.view_layer.update(); grip1(SPT, DAD, "R", f0, off=(0, 0, 0.0)); show_only([SPT], [(f0, SE(7))])
    sc.frame_set(f0); bpy.context.view_layer.update(); b0 = GR + V((0, 0, 3.95)); htop = head_at(DAD, fz) + V((0, 0, 0.95 * DAD["root"].scale.z))
    BG.location = FAR; BG.keyframe_insert("location", frame=0)
    for ff, p, rx in ((f0, b0, 0), (f0 + 4, b0, 0), (f0 + 12, b0 + V((0, 0.6, 3.4)), 300), (f1, b0 + V((0, 1.2, 5.0)), 520)):
        BG.location = p; BG.keyframe_insert("location", frame=ff); BG.rotation_mode = "XYZ"; BG.rotation_euler = (math.radians(rx), 0, 0); BG.keyframe_insert("rotation_euler", frame=ff)
    t5 = (head_at(DAD, f0) + GR) / 2 + V((0, 0, 1.6))
    shot(k, rcam(t5, -45, 12.5, 0.6, lens=28, push=0.1, slide=0.5, fstop=5.0, t1=t5 + V((0, 0, 1.4))))
    k = 6; f0 = SF(k); f1 = SE(k); fl = f0 + 9
    freeze(DAD, f0, f1)
    for ff, p, rx in ((f0, b0 + V((0, 1.2, 5.0)), 520), (fl, htop, 720)):
        BG.location = p; BG.keyframe_insert("location", frame=ff); BG.rotation_euler = (math.radians(rx), 0, 0); BG.keyframe_insert("rotation_euler", frame=ff)
    key_interp(BG, fl, "CONSTANT")
    t6 = head_at(DAD, f0) + V((0, 0, -0.6))
    shot(k, rcam(t6, -40, 10.5, 0.4, lens=28, push=0.12, slide=0.4, fstop=4.5, t1=t6 + V((0, 0, 0.3))))
    pop("st_splat", htop + V((1.4, 0, 1.0)), fl, k, size=1.5, hold=16, toward=1.5)
    k = 7; f0 = SF(k); f1 = SE(k)
    freeze(DAD, f0, f0 + 16)
    BG.location = htop; BG.keyframe_insert("location", frame=f0); key_interp(BG, f0, "CONSTANT")
    sc.frame_set(f0); bpy.context.view_layer.update(); BG.location = htop; keep_parent(BG, DAD["head"]); BG.keyframe_insert("location", frame=f0)
    K7 = key_in(wkey("P_Key7", s=0.95), DAD, f0, f0 + 20)
    wind_stance(C["boy"], DAD, f0, spread=10)
    crank(K7, DAD, f0 + 2, n=2, gap=7, Wd=C["boy"], jolt=0.0)
    ring_state(DAD, f0 + 16, "on")
    move(DAD, f0 + 17, 5, neck=(0, 0, 0), shoulderR=(-150, 0, 10), elbowR=(-10, 0, 0))     # finishes the flip
    move(DAD, f0 + 24, 7, shoulderR=(-70, 0, 14), elbowR=(-60, 0, 0), neck=(16, 0, 0))     # looks into the empty spatula
    react(DAD, f0 + 34, "shrug") if f0 + 34 < f1 - 2 else None
    t7 = (head_at(DAD, f0) + head_at(C["boy"], f0)) / 2 + V((0, 0, -1.0))
    shot(k, rcam(t7, -52, 12.0, 0.6, lens=28, push=0.1, slide=0.5, fstop=5.0))

    # ================= 8-9 BEDTIME: the pillow fight freezes; the last pillow smacks mom; mom + dad asleep standing =================
    k = 8; f0 = SF(k); f1 = SE(k)
    door(f0, 0)
    PJ = [(C["pjA"], V((-5.8, 3.2, 0)), (250, 250, 255), 10), (C["pjB"], V((-3.0, 5.4, 0)), (250, 190, 210), 16), (C["pjC"], V((-0.6, 2.8, 0)), (190, 220, 255), 24)]
    ctr8 = V((-3.0, 3.6, 0)); MOMP = V((-9.0, -1.0, 0)); MOM = C["mom"]
    for i, (J, p, col, fz) in enumerate(PJ):
        stand(J, f0, p, yaw_to(p, (ctr8 + V((-3.2, -6.0, 0))) / 2) + (0 if i == 1 else (25 if i == 0 else -25)), **UP2)
        for j, ff in enumerate(range(f0 + 1, f0 + fz, 5)):
            sw = j % 2
            A.pose(J, ff, shoulderR=(-170 if sw == 0 else -80, 0, 8), elbowR=(0 if sw == 0 else -30, 0, 0), shoulderL=(-170 if sw == 0 else -80, 0, -8),
                   elbowL=(0 if sw == 0 else -30, 0, 0), kneeR=(10, 0, 0), kneeL=(10, 0, 0))
        if i < 2:
            PIL = pillow_up(J, f"P_Pillow{i}", f0, col); show_only([PIL], [(f0, f1)])
        run_down(J, f0 + fz, droop=8); ring_state(J, f0 + fz, "off")
    stand(MOM, f0, MOMP, yaw_to(MOMP, ctr8), shoulderR=(-10, 8, 0), elbowR=(-20, 0, 0), shoulderL=(-10, -8, 0), elbowL=(-20, 0, 0))
    walk_w(MOM, f0 + 2, f0 + 26, MOMP, MOMP + (ctr8 - MOMP).normalized() * 2.4, period=18, arms=12)
    FLY = pillow("P_PillowFly", 1.15 * C["pjC"]["root"].scale.z, (190, 220, 255)); FLY.rotation_mode = "XYZ"
    sc.frame_set(f0 + 22); bpy.context.view_layer.update(); src = (hand_pt(C["pjC"], "R", f0 + 22) + hand_pt(C["pjC"], "L", f0 + 22)) / 2 + V((0, 0, 0.6))
    hit = head_at(MOM, f0 + 30) + fwd_of(MOM, f0 + 30) * 0.7
    FLY.location = FAR; FLY.keyframe_insert("location", frame=0)
    for ff, p, rz in ((f0, src, 0), (f0 + 22, src, 0), (f0 + 26, src.lerp(hit, 0.5) + V((0, 0, 1.4)), 200), (f0 + 30, hit, 380)):
        FLY.location = p; FLY.keyframe_insert("location", frame=ff); FLY.rotation_euler = (0, math.radians(rz * 0.3), math.radians(rz)); FLY.keyframe_insert("rotation_euler", frame=ff)
    sc.frame_set(f0 + 30); bpy.context.view_layer.update(); FLY.location = hit; keep_parent(FLY, MOM["head"]); FLY.keyframe_insert("location", frame=f0 + 30)
    key_interp(FLY, f0 + 30, "CONSTANT"); show_only([FLY], [(f0, SE(9))])
    react(MOM, f0 + 31, "shock"); run_down(MOM, f0 + 38, droop=4); ring_state(MOM, f0 + 38, "off")
    shot(k, rcam(V((-4.4, 2.4, 3.0)), 18, 15.0, 0.6, lens=26, push=0.08, slide=0.6, fstop=5.0))
    for J, p, col, fz in PJ: pop("st_z", head_at(J, f0 + fz) + V((0.9, 0, 1.2)), f0 + fz + 4, k, size=1.0, hold=40, toward=0.8)
    k = 9; f0 = SF(k); f1 = SE(k)
    freeze(MOM, f0, f1); DPJ = C["dadpj"]; sc.frame_set(f0); bpy.context.view_layer.update()
    DP9 = MOM["root"].location.copy() + V((2.6, 1.0, 0)); DP9.z = 0
    stand(DPJ, f0, DP9, A.yaw_to((0.2, -1)), shoulderR=(-62, 0, 30), elbowR=(-112, 0, 0), shoulderL=(-8, 0, -6), elbowL=(-20, 0, 0))
    BR9 = toothbrush("P_Brush9"); sc.frame_set(f0); bpy.context.view_layer.update(); grip1(BR9, DPJ, "R", f0, off=(0, 0, -0.1)); show_only([BR9], [(f0, f1)])
    run_down(DPJ, f0, droop=4); ring_state(DPJ, f0, "off", flash=False)
    for J in PJ: pass
    t9 = (head_at(MOM, f0) + head_at(DPJ, f0)) / 2 + V((0, 0, -1.4))
    shot(k, rcam(t9, -8, 11.5, 0.4, lens=28, push=0.12, slide=0.4, fstop=4.5))
    for J in (MOM, DPJ): pop("st_zz", head_at(J, f0) + V((1.2, 0, 1.4)), f0 + 3, k, size=1.2, hold=20, toward=1.0)

    # ================= 10 nobody can reach: spinner / back-scratcher / bear on a tree =================
    k = 10; f0 = SF(k); f1 = SE(k)
    SPN = C["spinner"]; SPP_ = ST + V((9.8, 28.6, 0.18)); r_ = SPN["root"]; tp(SPN, f0, SPP_, 0.0); hold_pose(SPN, f0 - 1)
    A.pose(SPN, f0, shoulderR=(-150, -20, -40), elbowR=(-100, 0, 0), shoulderL=(-30, 0, -20), elbowL=(-40, 0, 0), neck=(4, 0, -30))
    for i, ff in enumerate(range(f0, f1 + 1, 3)):
        r_.rotation_quaternion = A.q(0, 0, -i * 26.0); r_.keyframe_insert("rotation_quaternion", frame=ff); key_interp(r_, ff, "LINEAR")
    K10 = wkey("P_Key10", s=1.0); sc.frame_set(f0); bpy.context.view_layer.update(); grip1(K10, SPN, "R", f0, off=(0, 0, -0.1)); show_only([K10], [(f0, f1)])
    KR = C["karen"]; KRP = ST + V((10.4, 39.6, 0.18))
    stand(KR, f0, KRP, A.yaw_to((-0.4, -1)), shoulderR=(-175, 0, 24), elbowR=(-130, 0, 0), shoulderL=(-30, 0, -20), elbowL=(-60, 0, 0))
    for i, ff in enumerate(range(f0 + 2, f1, 5)): A.pose(KR, ff, shoulderR=(-175, 0, 24 + (10 if i % 2 else -6)), elbowR=(-130 + (12 if i % 2 else 0), 0, 0))
    SCR = scratcher("P_Scratch"); sc.frame_set(f0); bpy.context.view_layer.update(); grip1(SCR, KR, "R", f0, off=(0, 0, 0.0)); show_only([SCR], [(f0, f1)])
    OLD = C["oldman"]; OP_ = ST + V((12.9, 35.0 - 13.0 + 13.0 - 0.0, 0.18))
    TR_ = ST + V((14.0, 35.0, 0.0)); OP_ = TR_ + V((-1.15, -0.2, 0.18))
    LOWT = [o for o in bpy.data.objects if o.name.startswith("STR_TreeS3_")]
    show_only(LOWT, [(0, f0 - 1), (f1 + 1, E.NF)])
    before_ = set(bpy.data.objects); tree("P_BearTree", TR_, 1.7, rgb=(56, 128, 52), seed=77)
    show_only([o for o in bpy.data.objects if o not in before_], [(f0, f1)])
    stand(OLD, f0, OP_, A.yaw_to((-1, 0)) + 180.0 - 180.0, shoulderR=(-20, 30, 0), elbowR=(-30, 0, 0), shoulderL=(-20, -30, 0), elbowL=(-30, 0, 0))
    r_o = OLD["root"]
    for i, ff in enumerate(range(f0, f1 + 1, 6)):
        A.loc(r_o, ff, OP_ + V((0, 0, -0.35 if i % 2 else 0.0))); A.pose(OLD, ff, kneeR=(24 if i % 2 else 4, 0, 0), kneeL=(24 if i % 2 else 4, 0, 0),
                                                                    hipR=(-12 if i % 2 else -2, 0, 0), hipL=(-12 if i % 2 else -2, 0, 0), torso=(0, 0, 6 if i % 2 else -6))
    t10 = ST + V((11.4, 33.4, 3.2))
    shot(k, rcam(ST + V((11.4, 34.0, 3.0)), -78, 15.5, 1.2, lens=26, push=0.08, slide=0.6, fstop=6.0))

    # ================= 11-14 PIT STOP: the bus honks; moms crank like a pit crew; crank x3; the last kid shoots off =================
    BUS = school_bus("P_Bus", ST + V((4.0, 16.0, 0.0)), 180.0)
    BUSO = [BUS] + [o for o in bpy.data.objects if o.parent == BUS]
    BUS.scale = (1, 1, 1); show_only([BUS], [(SF(11), SE(11))])                 # the bus only in its own shot
    PORCH = []
    for j, (mo, kd) in zip((1, 2, 3), (("mom2", "kidA"), ("mom3", "kidB"), ("mom4", "kidC"))):
        y_ = (-56.0, -30.0, -4.0, 22.0)[j]; PORCH.append((C[mo], C[kd], ST + V((15.6, y_ + 0.6, 0.08))))
    PK = {}
    def porch_pair(Mo, Kd, kp, f, cranks=0, gap=8):
        stand(Kd, f, kp, A.yaw_to((0, -1)), shoulderR=(4, 8, 0), elbowR=(-16, 0, 0), shoulderL=(4, -8, 0), elbowL=(-16, 0, 0), neck=(6, 0, 0))
        KY = PK.get(Kd["root"].name) or wkey(f"P_KeyP{len(PK)}", s=0.9); PK[Kd["root"].name] = KY
        key_in(KY, Kd, SF(11), SE(14))
        wind_stance(Mo, Kd, f, spread=8, one="R", kneel=True)
        if cranks: crank(KY, Kd, f + 1, n=cranks, gap=gap, Wd=Mo, side="R", jolt=0.07)
        return KY
    SW_ = stopwatch("P_Watch")
    k = 11; f0 = SF(k); f1 = SE(k)
    for Mo, Kd, kp in PORCH: porch_pair(Mo, Kd, kp, f0, cranks=4, gap=18); ring_state(Kd, f0, "off", flash=False)
    sc.frame_set(f0); bpy.context.view_layer.update(); grip1(SW_, C["mom4"], "L", f0, off=(0, 0, 0.0)); show_only([SW_], [(f0, SE(14))])
    pB = PORCH[1][2]
    shot(k, fly(pB + cdir(-55) * 34.0 + V((0, 0, 22.0)), pB + cdir(-50) * 20.0 + V((0, 0, 4.4)), pB + V((-6.0, 2.0, 2.0)), pB + V((-2.0, 1.0, 2.6)), lens=(26, 28), e="inout", fstop=7.0))
    pop("st_honk", ST + V((4.0, 3.0, 8.0)), f0 + 6, k, size=2.2, hold=24, toward=2.0)
    for i, k in enumerate((12, 13, 14)):
        f0 = SF(k); f1 = SE(k); Mo, Kd, kp = PORCH[i]
        porch_pair(Mo, Kd, kp, f0, cranks=1, gap=10)
        ring_state(Kd, f0, "off", flash=False); ring_state(Kd, f0 + 6, "on")
        tm = (head_at(Kd, f0) + head_at(Mo, f0)) / 2 + V((0, 0, -1.2))
        shot(k, rcam(tm, -75, 10.5, 0.4, lens=28, push=0.05, fstop=5.0))
        sc.frame_set(f0 + 2); bpy.context.view_layer.update(); kq = PK[Kd["root"].name].matrix_world.translation.copy()
        pop("st_crank", kq + V((-1.0, -1.6, 1.4)), f0 + 2, k, size=1.2, hold=max(4, f1 - f0 - 6), toward=1.5)
    kc = PORCH[2][1]; f0 = SF(14) + 6
    leap(kc, f0, SE(14), PORCH[2][2], PORCH[2][2] + V((-9.0, -6.0, 0)), h=4.0)

    # ================= 15-16 ANY KEY: she winds the mailman (ZOOM!), then tries the gnome (?) =================
    NM = C["nmom"]; ML = C["mail"]
    k = 15; f0 = SF(k); f1 = SE(k)
    MLP = ST + V((10.2, -30.0, 0.18))
    stand(ML, f0, MLP, A.yaw_to((0, -1)), hipR=(-30, 0, 0), kneeR=(30, 0, 0), hipL=(16, 0, 0), shoulderR=(-60, 0, 10), elbowR=(-60, 0, 0))
    run_down(ML, f0, droop=6); ring_state(ML, f0, "off", flash=False)
    BAGM = put(grocery_bag("P_MailBag", 0.9), FAR); sc.frame_set(f0); bpy.context.view_layer.update(); BAGM.location = hand_pt(ML, "L", f0) + V((0, 0, -0.6)); keep_parent(BAGM, ML["elbowL"]); show_only([BAGM], [(f0, f1)])
    K15 = key_in(wkey("P_Key15m", s=0.95), ML, f0, f0 + 10)
    wind_stance(NM, ML, f0, spread=10)
    crank(K15, ML, f0 + 1, n=1, gap=8, Wd=NM, jolt=0.0)
    ring_state(ML, f0 + 8, "on")
    run_pose(ML, f0 + 10, f1, MLP, MLP + V((0, -12.0, 0)), period=8, arms=60, lean=-6, hop=0.3)
    for i, ff in enumerate(range(f0 + 10, f1, 3)):
        sc.frame_set(ff); bpy.context.view_layer.update(); vfx.debris(ML["root"].matrix_world.translation + V((0, 0.8, 0.3)), ff, n=5, color=(200, 190, 170), size=0.16, speed=2.0, up=1.5, ground=ST.z, life=10, seed=400 + i)
    t15 = (head_at(NM, f0) + head_at(ML, f0)) / 2 + V((0, 0, -1.2))
    shot(k, rcam(t15, -60, 12.5, 0.6, lens=28, push=0.08, slide=0.5, fstop=5.0))
    pop("st_zoom", head_at(ML, f0 + 14) + V((0, 0, 1.4)), f0 + 12, k, size=1.6, hold=8, toward=1.5)
    k = 16; f0 = SF(k); f1 = SE(k)
    GN = ST + V((13.6, -36.0, 0.18)); gnome("P_Gnome", GN, rz=180)
    for o in bpy.data.objects:
        if o.name.startswith("P_Gnome"): o.scale = (2.2, 2.2, 2.2) if o.name == "P_Gnome" else o.scale
    KN = wkey("P_Key16", s=0.95); show_only([KN], [(f0, f1)])
    kneel_at(NM, f0, GN + V((0, 2.6, 0)), A.yaw_to((0, -1)), shoulderR=(-80, 0, 6), elbowR=(-10, 0, 0), shoulderL=(-10, -8, 0), elbowL=(-20, 0, 0))
    sc.frame_set(f0); bpy.context.view_layer.update(); grip1(KN, NM, "R", f0, off=(0, 0, -0.1))
    react(NM, f0 + 10, "shrug")
    t16 = GN + V((0, 1.4, 2.0))
    shot(k, rcam(t16, -70, 8.5, 0.6, lens=28, push=0.12, slide=0.3, fstop=4.5))
    pop("st_q", head_at(NM, f0 + 6) + V((0.4, 0, 1.6)), f0 + 6, k, size=1.4, hold=12, toward=1.0)

    # ================= 17-18 THE TEAM: wound one by one while the other team plays cards; TWEET! half time, oranges =================
    PLP = [FD + V((-7.5 + i * 3.1, 0.0, 0.0)) for i in range(6)]; COACH = C["coach"]
    OPP = [FD + V((-3.0 + 2.4 * math.cos(a), 12.0 + 2.4 * math.sin(a), 0)) for a in (0.3, 1.9, 3.5, 5.1)]
    for i, (J, p) in enumerate(zip(OP, OPP)):
        sit_floor(J, SF(17), p, yaw_to(p, FD + V((-3.0, 12.0, 0))), shoulderR=(-60, 0, 10), elbowR=(-50, 0, 0), shoulderL=(-60, 0, -10), elbowL=(-50, 0, 0))
        CD = cards(f"P_Cards{i}"); sc.frame_set(SF(17)); bpy.context.view_layer.update(); grip1(CD, J, "R", SF(17), off=(0, 0, -0.1)); show_only([CD], [(SF(17), SE(17))])
        breathe(J, SF(17) + 1, SE(17))
    k = 17; f0 = SF(k); f1 = SE(k)
    for i, (J, p) in enumerate(zip(PL, PLP)):
        stand(J, f0, p, A.yaw_to((0, -1)) + (i % 3 - 1) * 6, **PZ.full_for(J, "relaxed")); ring_state(J, f0, "off", flash=False); run_down(J, f0, droop=10)
    K17 = key_in(wkey("P_Key17", s=1.6), PL[0], f0, f1)
    wind_stance(COACH, PL[0], f0, spread=10)
    crank(K17, PL[0], f0 + 2, n=2, gap=9, Wd=COACH, jolt=0.0)
    ring_state(PL[0], f0 + 20, "on"); switch_on(PL[0], f0 + 21, "fist_pump", hop=0.35)
    t17 = FD + V((-5.0, 3.0, 3.6))
    shot(k, fly(t17 + cdir(-34) * 17.0 + V((0, 0, 4.6)), t17 + cdir(-24) * 16.0 + V((2.0, 0, 4.6)), t17, t17 + V((3.0, 0, 0.2)), lens=(28, 28), e="linear", fstop=6.0))
    k = 18; f0 = SF(k); f1 = SE(k)
    for i, (J, p) in enumerate(zip(PL[:5], PLP[:5])):
        sit_floor(J, f0, p + V((0, 0.6, 0)), A.yaw_to((0, -1)), shoulderR=(-100, 0, 20), elbowR=(-100, 0, 0), shoulderL=(-10, -10, 0))
        OR = orange_slice(f"P_Orange{i}"); sc.frame_set(f0); bpy.context.view_layer.update(); grip1(OR, J, "R", f0, off=(0, 0, 0.0)); show_only([OR], [(f0, f1)])
        ring_state(J, f0, "on", flash=False)
    for i, (J, p) in enumerate(zip(OP, OPP)):
        sit_floor(J, f0, p, yaw_to(p, FD + V((-3.0, 12.0, 0))), shoulderR=(-100, 0, 20), elbowR=(-100, 0, 0), shoulderL=(-10, -10, 0))
        OR = orange_slice(f"P_OrangeO{i}"); sc.frame_set(f0); bpy.context.view_layer.update(); grip1(OR, J, "R", f0, off=(0, 0, 0.0)); show_only([OR], [(f0, f1)])
    stand(PL[5], f0, PLP[5], A.yaw_to((0, -1)), **PZ.full_for(PL[5], "relaxed")); ring_state(PL[5], f0, "off", flash=False); run_down(PL[5], f0, droop=10)
    K18 = key_in(wkey("P_Key18", s=1.6), PL[5], f0, f1)
    wind_stance(COACH, PL[5], f0, spread=10)
    crank(K18, PL[5], f0 + 2, n=1, gap=12, Wd=COACH, jolt=0.0)
    ring_state(PL[5], f0 + 14, "on"); switch_on(PL[5], f0 + 15, "cheer", hop=0.35)
    move(COACH, f0 + 18, 6, shoulderL=(-70, 0, -30), elbowL=(-125, 0, 0))
    t18 = FD + V((3.0, 2.0, 3.6))
    shot(k, rcam(t18, 26, 19.0, 2.0, lens=28, push=0.1, slide=-0.6, fstop=6.0, t1=t18 + V((0, 8, 3.4))))
    pop("st_tweet", head_at(COACH, f0 + 22) + V((1.2, 0, 1.4)), f0 + 22, k, size=1.6, hold=14, toward=1.5)

    # ---- day/night windows of the house: night pictures in shots 8-9
    NWIN = []
    for o in WVIEW:
        n_ = K.img_plane(o.name + "_N", IMG("window_night"), o.dimensions.x, o.dimensions.y, o.location.copy(), emit=1.0)[0]; NWIN.append(n_)
    show_only(WVIEW, [(0, SF(8) - 1), (SF(10), E.NF)]); show_only(NWIN, [(SF(8), SE(9))])
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.name.startswith("RH_DoorSun"): ROOM_NIGHT.append((o, 0.0))
        if o.type == "LIGHT" and o.name.startswith("RH_Rec"): ROOM_NIGHT.append((o, 0.45))
    tick("rf keys")
