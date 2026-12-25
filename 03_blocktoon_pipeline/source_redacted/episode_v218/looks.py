# looks.py — five picture looks for this episode, picked by env LOOKV (or the LOOK_CHOICE file next to this one).
#   Blender side: patch(look_module) wraps look.apply so the variant runs after the engine's own "rich" pass.
#   Build side:   GRADES[v] replaces look_grade.GRADE (ffmpeg colour pass over finished frames).
import os, math
HERE = os.path.dirname(os.path.abspath(__file__))

NAMES = {
    "A_base":   "A · Base (current rich look)",
    "B_toy":    "B · Glossy Collectible Toy",
    "C_golden": "C · Golden Hour Feature Film",
    "D_clay":   "D · Soft Clay / Pastel",
    "E_cine":   "E · Cinematic Teal & Orange",
    "F_silicone": "F · Silicone Skin + Studio Key (day)",
    "G_moody":    "G · Silicone + Moody Neon Practicals (evening)",
    "H_vinyl":    "H · Hard Glossy Vinyl Figure + Studio Key",
    "I_sunset":   "I · Silicone + Soft Sunset Key",
    "K_faces":    "K · F + thin-line Roblox faces",
    "J_premium":  "J · F + thin-line faces + premium set dressing",
    "L_gloss":    "L · J + glossy lacquered vinyl skin, crisp highlights",
    "M_sticker":  "M · L + dark outline + punchy colour (sticker)",
    "N_ink":      "N · Hand-inked: cel bands + calligraphic wobbly ink lines",
    "O_paint":    "O · Painted: soft cel + painterly brush filter + sketchy pencil lines",
    "R_roblox":   "R · Roblox Future-lighting: matte plastic skin, glossy hair, reflective floors, overhead light + deep AO, crisp",
    "S_sunny":    "S · R + RefBlox daylight: deep blue sky, no haze/bloom veil, Standard view, saturated grass and walls",
    "T_ref1":     "T · S + Ref1.mp4 (2026-12-07): warm textured interiors, deep blacks, soft bloom, saturated",
}

_BLOOM = "format=gbrp,split=2[a][b];[b]curves=all='0/0 {th}/0 1/1',gblur=sigma={sig}[g];[a][g]blend=all_mode=screen:all_opacity={op},"
GRADES = {
    "A_base":   _BLOOM.format(th=0.72, sig=26, op=0.55) + "eq=saturation=1.2:contrast=1.07,vignette=angle=PI/7,unsharp=5:5:0.35",
    "B_toy":    _BLOOM.format(th=0.62, sig=22, op=0.65) + "eq=saturation=1.32:contrast=1.12:gamma=1.02,vignette=angle=PI/8,unsharp=5:5:0.55",
    "C_golden": _BLOOM.format(th=0.55, sig=34, op=0.75) + "colorbalance=rs=0.05:bs=-0.06:rm=0.09:gm=0.02:bm=-0.09:rh=0.06:bh=-0.07,eq=saturation=1.28:contrast=1.08,vignette=angle=PI/6,unsharp=5:5:0.3",
    "D_clay":   _BLOOM.format(th=0.80, sig=30, op=0.35) + "eq=saturation=1.12:contrast=1.0:brightness=0.03,colorbalance=rs=0.03:gm=0.01:bs=0.03,noise=alls=4:allf=t,vignette=angle=PI/9,unsharp=5:5:0.25",
    "F_silicone": _BLOOM.format(th=0.70, sig=24, op=0.5) + "eq=saturation=1.14:contrast=1.08,vignette=angle=PI/6,unsharp=5:5:0.45",
    "G_moody":    _BLOOM.format(th=0.55, sig=30, op=0.7) + "colorbalance=rs=-0.03:bs=0.05:rh=0.03:bh=-0.02,eq=saturation=1.12:contrast=1.12,vignette=angle=PI/5,unsharp=5:5:0.45",
    "H_vinyl":    _BLOOM.format(th=0.62, sig=20, op=0.6) + "eq=saturation=1.2:contrast=1.12,vignette=angle=PI/6,unsharp=5:5:0.55",
    "I_sunset":   _BLOOM.format(th=0.6, sig=32, op=0.65) + "colorbalance=rm=0.03:bm=-0.03:rh=0.04:bh=-0.04,eq=saturation=1.15:contrast=1.08,vignette=angle=PI/6,unsharp=5:5:0.4",
    "K_faces":    _BLOOM.format(th=0.70, sig=24, op=0.5) + "eq=saturation=1.14:contrast=1.08,vignette=angle=PI/6,unsharp=5:5:0.45",
    "J_premium":  _BLOOM.format(th=0.66, sig=26, op=0.55) + "eq=saturation=1.2:contrast=1.06:brightness=0.03:gamma=1.06,vignette=angle=PI/9,hqdn3d=1.2:1.2:7:7",   # V004: no sharpening (it amplified shimmer) + temporal denoise against flicker,
    "L_gloss":    _BLOOM.format(th=0.6, sig=22, op=0.6) + "eq=saturation=1.16:contrast=1.12,vignette=angle=PI/5,unsharp=5:5:0.55",
    "M_sticker":  _BLOOM.format(th=0.64, sig=20, op=0.5) + "eq=saturation=1.3:contrast=1.14:gamma=1.03,vignette=angle=PI/6,unsharp=5:5:0.7",
    "N_ink":      "eq=saturation=1.28:contrast=1.06:gamma=1.02,unsharp=3:3:0.3",
    "O_paint":    "colorbalance=rm=0.02:bm=-0.02,eq=saturation=1.2:contrast=1.04:gamma=1.03,vignette=angle=PI/7",
    "R_roblox": "format=gbrp,split=2[a][b];[b]curves=all='0/0 0.78/0 1/1',gblur=sigma=18[g];[a][g]blend=all_mode=screen:all_opacity=0.45,"
                "curves=all='0/0 0.06/0.035 0.5/0.52 0.94/0.97 1/1',eq=saturation=1.22,colorbalance=rm=0.015:bm=-0.02:rh=0.01:bh=-0.015,vignette=angle=PI/10,unsharp=5:5:0.6:3:3:0.0",
    "T_ref1": "format=gbrp,split=2[a][b];[b]curves=all='0/0 0.78/0 1/1',gblur=sigma=16[g];[a][g]blend=all_mode=screen:all_opacity=0.32,"
              "curves=all='0/0 0.1/0.025 0.5/0.48 0.9/0.94 1/1',eq=saturation=1.34,vignette=angle=PI/9,unsharp=5:5:0.5:3:3:0.0",
    "S_sunny": "curves=all='0/0 0.1/0.07 0.45/0.45 0.8/0.88 1/1',eq=saturation=1.45,vignette=angle=PI/12,unsharp=5:5:0.45:3:3:0.0",
    "E_cine":   _BLOOM.format(th=0.66, sig=28, op=0.55) + "colorbalance=rs=-0.12:gs=0.02:bs=0.12:rm=0.03:bm=-0.03:rh=0.10:gh=0.03:bh=-0.09,eq=saturation=1.22:contrast=1.18,vignette=angle=PI/5,unsharp=5:5:0.4",
}


def choice():
    v = os.environ.get("LOOKV")
    if not v and os.path.exists(os.path.join(HERE, "LOOK_CHOICE")):
        v = open(os.path.join(HERE, "LOOK_CHOICE")).read().strip()
    return v if v in NAMES else "A_base"


# ------------------------------------------------------------------ Blender side
GROUND = ("asphalt", "road", "lawn", "grass", "conc", "walk", "lot", "found", "leaf", "pine", "bush", "hill", "tile_", "plank", "floor")
SKIPM = ("glass", "glow", "neon", "screen", "cloud", "lampglow", "st_panel", "cooler_in", "reg_screen", "_mat", "_sw")


def _bsdf(m):
    if not m.use_nodes or not m.node_tree: return None
    return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _set(b, k, v):
    if k in b.inputs and not b.inputs[k].is_linked: b.inputs[k].default_value = v


def _get(b, k, d=0.5):
    return b.inputs[k].default_value if k in b.inputs else d


def _base_mix(b, to, amt):
    s = b.inputs["Base Color"]
    if s.is_linked: return
    c = s.default_value; s.default_value = tuple(c[i] * (1 - amt) + to[i] * amt for i in range(3)) + (1.0,)


def _view(sc, look_names):
    vs = sc.view_settings
    try: vs.view_transform = "AgX"
    except TypeError: return
    for n in look_names:
        try: vs.look = n; return
        except TypeError: pass


def _sun(sc):
    import bpy
    return bpy.data.objects.get("Sun"), bpy.data.objects.get("LookRim")


def _areas(fn):
    import bpy
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.data.type in ("AREA", "POINT"): fn(o.data)


def _sky(sc, rgb=None, mult=None):
    nt = sc.world.node_tree; n = nt.nodes.get("LookSky")
    if n and rgb: n.outputs[0].default_value = rgb + (1.0,)
    s = nt.nodes.get("LookStr")
    if s and mult: s.outputs[0].default_value *= mult


def _kind(n):
    n = n.lower()
    if n.startswith(("skin", "face_")): return "skin"
    if n.startswith(("hair",)): return "hair"
    if n.startswith(("top", "dk", "pants", "fabric", "ap(", "jk", "coat")): return "cloth"
    return None


def silicone(mats, vinyl=False):
    for m, b in mats:
        k = _kind(m.name)
        if k == "skin" and m.name.startswith("face_"):     # the drawn face stays crisp: no coat glare, little scatter
            _set(b, "Roughness", 0.45 if not vinyl else 0.32); _set(b, "Coat Weight", 0.0); _set(b, "Specular IOR Level", 0.3)
            if "Subsurface Weight" in b.inputs: _set(b, "Subsurface Weight", 0.12 if not vinyl else 0.0); _set(b, "Subsurface Scale", 0.05)
            continue
        if k == "skin":
            if vinyl:
                _set(b, "Roughness", 0.18); _set(b, "Coat Weight", 0.9); _set(b, "Coat Roughness", 0.04); _set(b, "Specular IOR Level", 0.6)
                if "Subsurface Weight" in b.inputs: _set(b, "Subsurface Weight", 0.06)
            else:                                           # rubbery silicone: light glows through the edges, soft satin sheen
                _set(b, "Roughness", 0.36); _set(b, "Coat Weight", 0.35); _set(b, "Coat Roughness", 0.22); _set(b, "Specular IOR Level", 0.5)
                if "Subsurface Weight" in b.inputs:
                    _set(b, "Subsurface Weight", 0.45); _set(b, "Subsurface Radius", (1.0, 0.42, 0.25)); _set(b, "Subsurface Scale", 0.12)
        elif k == "hair":                                   # glossy sculpted clumps with a bright highlight
            _set(b, "Roughness", 0.22 if vinyl else 0.3); _set(b, "Coat Weight", 0.7); _set(b, "Coat Roughness", 0.08); _set(b, "Specular IOR Level", 0.65)
            if "Anisotropic" in b.inputs: _set(b, "Anisotropic", 0.5)
        elif k == "cloth":
            if vinyl: _set(b, "Roughness", 0.45); _set(b, "Sheen Weight", 0.2); _set(b, "Coat Weight", 0.25); _set(b, "Coat Roughness", 0.2)
            else: _set(b, "Sheen Weight", 0.8); _set(b, "Sheen Roughness", 0.35)


def lacquer(mats):
    """Glossier than vinyl: wet clear-coat on skin, hair and clothes; props get a light coat too (the ground stays matte)."""
    for m, b in mats:
        k = _kind(m.name)
        if m.name.startswith("face_"):             # the face IS the visible skin: wet lacquer on it too
            _set(b, "Roughness", 0.2); _set(b, "Coat Weight", 1.0); _set(b, "Coat Roughness", 0.025); _set(b, "Specular IOR Level", 0.65); continue
        if k == "skin": _set(b, "Roughness", 0.12); _set(b, "Coat Weight", 1.0); _set(b, "Coat Roughness", 0.02); _set(b, "Specular IOR Level", 0.75)
        elif k == "hair": _set(b, "Roughness", 0.15); _set(b, "Coat Weight", 1.0); _set(b, "Coat Roughness", 0.03)
        elif k == "cloth": _set(b, "Roughness", 0.32); _set(b, "Coat Weight", 0.45); _set(b, "Coat Roughness", 0.08); _set(b, "Sheen Weight", 0.25)


def outline(thick=0.045, rgb=(0.035, 0.03, 0.045)):
    """Sticker contour: an inverted hull (solidify, flipped normals, back faces only) on every character mesh."""
    import bpy
    om = bpy.data.materials.get("OUTLINE_ink") or bpy.data.materials.new("OUTLINE_ink")
    om.use_nodes = True; nt = om.node_tree; nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rgb, 1); em.inputs["Strength"].default_value = 1.0
    out = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(em.outputs[0], out.inputs[0])
    om.use_backface_culling = True; om["look_done"] = True
    for attr in ("use_backface_culling_shadow",):
        if hasattr(om, attr): setattr(om, attr, True)
    for attr, val in (("use_transparent_shadow", False),):
        if hasattr(om, attr): setattr(om, attr, val)
    n = 0
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.data.materials or o.hide_render: continue
        names = [m.name for m in o.data.materials if m]
        if not any(_kind(x) for x in names) or all(x.startswith("face_") for x in names): continue
        if any(md.type == "SOLIDIFY" and md.name == "Outline" for md in o.modifiers): continue
        if om.name not in [m.name for m in o.data.materials if m]: o.data.materials.append(om)
        md = o.modifiers.new("Outline", "SOLIDIFY"); md.thickness = thick * max(0.6, min(1.6, max(o.dimensions) / 2.0 if max(o.dimensions) < 8 else 1.0))
        md.offset = 1.0; md.use_flip_normals = True; md.use_rim = False; md.material_offset = 99; n += 1   # index clamps to the last slot = ink
    print("OUTLINE meshes", n, flush=True)


def toon(mats, bands, shadow_tint=(0.62, 0.54, 0.70), mid_tint=(0.86, 0.82, 0.88)):
    """Illustration shading: light -> Shader to RGB -> colour ramp bands, multiplied by the material's own colour, emitted flat."""
    import bpy
    for m, b in mats:
        nt = m.node_tree; out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
        if out is None: continue
        bc = b.inputs["Base Color"]; src = bc.links[0].from_socket if bc.is_linked else None
        dif = nt.nodes.new("ShaderNodeBsdfDiffuse"); dif.inputs["Color"].default_value = (1, 1, 1, 1)
        if b.inputs.get("Normal") is not None and b.inputs["Normal"].is_linked: nt.links.new(b.inputs["Normal"].links[0].from_socket, dif.inputs["Normal"])
        s2r = nt.nodes.new("ShaderNodeShaderToRGB"); nt.links.new(dif.outputs[0], s2r.inputs[0])
        bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(s2r.outputs["Color"], bw.inputs[0])
        rp = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(bw.outputs[0], rp.inputs[0])
        cr = rp.color_ramp; cr.interpolation = bands["interp"]; el = cr.elements
        el[0].position = 0.0; el[0].color = (*shadow_tint, 1); el[1].position = bands["p_mid"]; el[1].color = (*mid_tint, 1)
        e2 = el.new(bands["p_lit"]); e2.color = (1, 1, 1, 1)
        if bands.get("p_hot"): e3 = el.new(bands["p_hot"]); e3.color = (1.12, 1.1, 1.06, 1)
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1.0
        ca, cb = [x for x in mix.inputs if x.type == "RGBA"][:2]
        if src is not None: nt.links.new(src, ca)
        else: ca.default_value = bc.default_value
        nt.links.new(rp.outputs["Color"], cb)
        em = nt.nodes.new("ShaderNodeEmission"); nt.links.new([x for x in mix.outputs if x.type == "RGBA"][0], em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
        al = b.inputs["Alpha"]
        if al.is_linked or al.default_value < 0.999:
            tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ms = nt.nodes.new("ShaderNodeMixShader")
            if al.is_linked: nt.links.new(al.links[0].from_socket, ms.inputs[0])
            else: ms.inputs[0].default_value = al.default_value
            nt.links.new(tr.outputs[0], ms.inputs[1]); nt.links.new(em.outputs[0], ms.inputs[2]); nt.links.new(ms.outputs[0], out.inputs["Surface"])
        else: nt.links.new(em.outputs[0], out.inputs["Surface"])


def ink_lines(sc, thick=2.4, sketchy=False, col=(0.075, 0.04, 0.03), nib=(0.75, 1.6), noise=0.3, far=0.5):
    """Freestyle strokes that look drawn: calligraphic width, noisy thickness, a slight wobble; sketchy = several overlapping passes."""
    import bpy
    sc.render.use_freestyle = True; sc.render.line_thickness_mode = "RELATIVE"
    vl = sc.view_layers[0]; vl.use_freestyle = True; fs = vl.freestyle_settings; fs.crease_angle = math.radians(138)
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("Ink")
    ls.select_by_visibility = True; ls.visibility = "VISIBLE"; ls.select_by_edge_types = True
    ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True; ls.select_external_contour = True
    st = ls.linestyle or bpy.data.linestyles.new("InkStyle"); ls.linestyle = st; st.color = col; st.thickness = thick; st.thickness_position = "CENTER"; st.caps = "ROUND"
    if sketchy: st.chaining = "SKETCHY"; st.rounds = 2; st.caps = "BUTT"
    cal = st.thickness_modifiers.new("Nib", "CALLIGRAPHY"); cal.orientation = 40; cal.thickness_min = thick * nib[0]; cal.thickness_max = thick * nib[1]
    nz = st.thickness_modifiers.new("Hand", "NOISE"); nz.amplitude = thick * noise; nz.period = 22 if noise < 0.5 else 18; nz.seed = 3
    dist = st.thickness_modifiers.new("Far", "DISTANCE_FROM_CAMERA"); dist.range_min = 10 if far > 0.3 else 8; dist.range_max = 100 if far > 0.3 else 90; dist.value_min = 1.0; dist.value_max = far; dist.blend = "MULTIPLY"
    wob = st.geometry_modifiers.new("Wobble", "PERLIN_NOISE_1D"); wob.frequency = 9; wob.amplitude = 1.6 if sketchy else 0.9; wob.octaves = 2
    if sketchy:
        st.alpha_modifiers.new("Fade", "NOISE").amplitude = 0.35
    print("INK LINES", thick, "sketchy" if sketchy else "", flush=True)


def paint_filter(sc, size=7):
    """Kuwahara brush filter over the whole frame (compositor)."""
    import bpy
    try:
        res = sc.render.resolution_percentage / 100.0
        ng = bpy.data.node_groups.new("PaintComp", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers"); kw = ng.nodes.new("CompositorNodeKuwahara"); go = ng.nodes.new("NodeGroupOutput")
        try: kw.variation = "ANISOTROPIC"
        except Exception: pass
        sz = max(2, int(round(size * res)))
        if "Size" in kw.inputs: kw.inputs["Size"].default_value = sz
        elif hasattr(kw, "size"): kw.size = sz
        ng.links.new(rl.outputs["Image"], kw.inputs["Image"]); ng.links.new(kw.outputs["Image"], go.inputs[0])
        sc.compositing_node_group = ng; sc.render.use_compositing = True; print("PAINT FILTER", sz, flush=True)
    except Exception as e: print("PAINT FILTER FAILED", e, flush=True)


def key_light(sc, energy=520, size=2.6, col=(1.0, 0.93, 0.85), off=(-3.2, 2.2, 0.6), fill=0.0):
    """A soft studio key that rides with the camera, up-left, aimed into the frame centre; optional fill from the right."""
    import bpy
    from mathutils import Vector as V
    cam = sc.camera
    if not cam: return
    for nm, o_, e_, c_ in (("LookKey", off, energy, col), ("LookFill", (3.4, 0.4, 0.4), fill, (0.8, 0.88, 1.0))):
        if e_ <= 0: continue
        L = bpy.data.lights.new(nm, "AREA"); L.shape = "DISK"; L.size = size; L.energy = e_; L.color = c_
        o = bpy.data.objects.new(nm, L); sc.collection.objects.link(o); o.parent = cam
        o.location = V(o_); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = (V((0, 0, -6)) - V(o_)).to_track_quat("-Z", "Y")


def neon(sc):
    """Coloured practical strips in the store: under shelf tops, along the counter, around the cooler."""
    import bpy, cast, setkit as K
    from rig import rbox
    if not bpy.data.objects.get("ST_Counter"): return
    lime = K.glow("neon_lime", (150, 255, 60), 14.0); teal = K.glow("neon_teal", (40, 220, 255), 12.0); warm = K.glow("neon_warm", (255, 170, 80), 10.0)
    for x in (-6.0, 2.0):
        for sx in (-1, 1): rbox("NeonShelf", (0.12, 12, 0.12), (x + sx * 1.42, 26, 6.25), lime, r=0.03)
    rbox("NeonCounter", (0.12, 7.0, 0.14), (-11.65, 9, 2.9), teal, r=0.03)
    rbox("NeonCooler", (0.14, 11.6, 0.14), (16.8, 25, 7.8), teal, r=0.03)
    rbox("NeonBack", (26, 0.12, 0.14), (-4, 34.2, 6.1), warm, r=0.03)
    for x in (-10, 8):                                      # warm pendant lamps over the floor
        rbox("NeonPend", (5.0, 0.25, 0.25), (x, 14, 9.2), warm, r=0.08)
    rbox("NeonWin", (40, 0.12, 0.16), (0, 0.4, 8.6), lime, r=0.03)


def variant(sc, v):
    import bpy
    sun, rim = _sun(sc)
    mats = [(m, _bsdf(m)) for m in bpy.data.materials]
    mats = [(m, b) for m, b in mats if b is not None and not any(k in m.name.lower() for k in SKIPM)]
    ev = sc.eevee
    if v == "B_toy":            # premium vinyl: glossy clearcoat everywhere, crisp sun, bright rim, punchy contrast
        for m, b in mats:
            if m.name.startswith("face_"): _set(b, "Coat Weight", 0.35); _set(b, "Coat Roughness", 0.05); continue
            if any(k in m.name.lower() for k in GROUND): continue
            _set(b, "Roughness", max(0.14, _get(b, "Roughness") * 0.45)); _set(b, "Coat Weight", 0.55); _set(b, "Coat Roughness", 0.06)
            _set(b, "Specular IOR Level", 0.55); _set(b, "Sheen Weight", 0.0)
        if sun: sun.data.energy *= 1.15; sun.data.angle = math.radians(1.0); sun.data.color = (1.0, 0.95, 0.88)
        if rim: rim.data.energy *= 1.8
        _areas(lambda L: setattr(L, "energy", L.energy * 1.15))
    elif v == "C_golden":       # late-afternoon feature-film light: low warm sun, long shadows, warm bounce, cool sky
        for m, b in mats:
            if m.name.startswith("face_"): continue
            _set(b, "Sheen Weight", max(_get(b, "Sheen Weight", 0), 0.3))
        if sun:
            sun.rotation_mode = "XYZ"; sun.rotation_euler = (math.radians(66), 0, math.radians(-48))
            sun.data.color = (1.0, 0.62, 0.34); sun.data.energy *= 1.7; sun.data.angle = math.radians(3.0)
        if rim: rim.data.color = (0.62, 0.78, 1.0); rim.data.energy *= 1.4
        _sky(sc, (0.95, 0.66, 0.48), 0.8)
        _areas(lambda L: setattr(L, "color", (1.0, 0.8, 0.6)))
        ev.fast_gi_quality = 0.75
    elif v == "D_clay":         # handmade stop-motion: matte clay, pastel palette, big soft shadows, gentle light
        for m, b in mats:
            if m.name.startswith("face_"): _set(b, "Roughness", 0.75); _set(b, "Coat Weight", 0.0); continue
            _set(b, "Roughness", max(0.82, _get(b, "Roughness"))); _set(b, "Coat Weight", 0.0); _set(b, "Specular IOR Level", 0.2)
            _set(b, "Sheen Weight", 0.35); _base_mix(b, (0.98, 0.9, 0.92), 0.08)
            if "Subsurface Weight" in b.inputs: _set(b, "Subsurface Weight", 0.08)
        if sun: sun.data.angle = math.radians(14.0); sun.data.energy *= 0.95; sun.data.color = (1.0, 0.94, 0.86)
        if rim: rim.data.energy *= 0.6
    elif v == "E_cine":         # cinematic: harder key, deep contrast, cool fill, warm skin, stronger lens blur
        for m, b in mats:
            if m.name.startswith("face_"): continue
            _set(b, "Roughness", max(0.2, _get(b, "Roughness") * 0.8))
        if sun: sun.rotation_mode = "XYZ"; sun.rotation_euler = (math.radians(58), 0, math.radians(-62)); sun.data.energy *= 1.3; sun.data.color = (1.0, 0.86, 0.68); sun.data.angle = math.radians(1.5)
        if rim: rim.data.color = (0.55, 0.75, 1.0); rim.data.energy *= 2.2
        _sky(sc, (0.30, 0.52, 0.72), 0.7)
    elif v in ("N_ink", "O_paint"):
        if v == "N_ink":                                   # approved 2026-11-23: side key, bold dark-brown calligraphic ink
            key_light(sc, 480, size=2.5, off=(-7.5, 3.0, 1.2)); _sky(sc, None, 0.45)
            if rim: rim.data.energy *= 1.4
            if sun: sun.data.energy *= 0.8
            _areas(lambda L: (setattr(L, "energy", L.energy * 0.45), setattr(L, "color", (1.0, 0.88, 0.74))))
            toon(mats, dict(interp="CONSTANT", p_mid=0.18, p_lit=0.42, p_hot=0.97), shadow_tint=(0.58, 0.5, 0.68), mid_tint=(0.82, 0.77, 0.86))
            ink_lines(sc, 2.4)
        else:
            key_light(sc, 480, size=2.5, off=(-7.5, 3.0, 1.2))  # side key: gives the cel shadow a side to fall on
            _sky(sc, None, 0.45)
            if rim: rim.data.energy *= 1.4
            if sun: sun.data.energy *= 0.8
            _areas(lambda L: (setattr(L, "energy", L.energy * 0.45), setattr(L, "color", (1.0, 0.88, 0.74))))
            toon(mats, dict(interp="EASE", p_mid=0.16, p_lit=0.6), shadow_tint=(0.66, 0.58, 0.74), mid_tint=(0.88, 0.84, 0.9)); ink_lines(sc, 1.6, sketchy=True); paint_filter(sc, 16)
        try: sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
        except Exception: pass
    elif v in ("F_silicone", "G_moody", "H_vinyl", "I_sunset", "K_faces", "J_premium", "L_gloss", "M_sticker"):
        silicone(mats, vinyl=(v in ("H_vinyl", "L_gloss", "M_sticker")))
        if v in ("L_gloss", "M_sticker"): lacquer(mats)
        if v == "M_sticker": outline()
        ev.shadow_ray_count = 3; ev.shadow_step_count = 12; ev.fast_gi_quality = 0.8
        if v in ("F_silicone", "K_faces"):
            key_light(sc, 260, size=3.4); _sky(sc, None, 0.75); _areas(lambda L: setattr(L, "energy", L.energy * 0.75))
            if rim: rim.data.energy *= 1.6
        elif v in ("J_premium", "L_gloss", "M_sticker"):  # dim warm interior + neon, the character carried by the key light
            if v == "J_premium": key_light(sc, 460, size=3.4)   # V004: brighter kids' look (user 2026-11-24)
            else: key_light(sc, 340, size=1.6, fill=70)     # smaller source = a crisp specular dot on the vinyl
            _sky(sc, None, 0.9)
            store = bpy.data.objects.get("ST_Counter") is not None
            _areas(lambda L: (setattr(L, "energy", L.energy * (0.42 if store else 1.0)), setattr(L, "color", (1.0, 0.84, 0.66))))
            if rim: rim.data.energy *= 2.0
            if store: neon(sc)
        elif v == "H_vinyl":
            key_light(sc, 300, size=3.0, fill=90); _sky(sc, None, 0.7); _areas(lambda L: setattr(L, "energy", L.energy * 0.7))
            if rim: rim.data.energy *= 2.2
        elif v == "G_moody":                                # evening: deep blue sky, low ambient, warm interiors, neon accents
            _sky(sc, (0.10, 0.16, 0.42), 0.35)
            if sun: sun.data.energy *= 0.35; sun.data.color = (1.0, 0.7, 0.5); sun.rotation_mode = "XYZ"; sun.rotation_euler = (math.radians(74), 0, math.radians(-40))
            if rim: rim.data.color = (0.45, 0.65, 1.0); rim.data.energy *= 2.6
            _areas(lambda L: (setattr(L, "energy", L.energy * 0.55), setattr(L, "color", (1.0, 0.82, 0.62))))
            key_light(sc, 320, size=3.4, col=(1.0, 0.88, 0.75)); neon(sc)
        elif v == "I_sunset":                               # warm low sun on faces, sky stays blue on top and peach at the horizon
            if sun: sun.rotation_mode = "XYZ"; sun.rotation_euler = (math.radians(68), 0, math.radians(-50)); sun.data.color = (1.0, 0.74, 0.5); sun.data.energy *= 1.3; sun.data.angle = math.radians(3)
            if rim: rim.data.color = (0.6, 0.75, 1.0); rim.data.energy *= 1.8
            _sky(sc, (0.48, 0.62, 0.92), 0.7); _areas(lambda L: setattr(L, "color", (1.0, 0.84, 0.66)))
            key_light(sc, 240, size=3.4, col=(1.0, 0.85, 0.7))
    if v == "R_roblox": roblox(sc, mats, sun, rim)
    if v == "S_sunny": roblox(sc, mats, sun, rim); sunny(sc, sun, rim)
    if v == "T_ref1": roblox(sc, mats, sun, rim); sunny(sc, sun, rim); sc.view_settings.exposure = -0.2
    print("LOOK VARIANT", v, "materials", len(mats), flush=True)


FLOORS = ("plank", "floor", "tile", "wood_")                   # indoor floors only: streets stay dry


def roblox(sc, mats, sun, rim):
    """Roblox 'Future' lighting look (user's reference, 2026-11-26):
    matte-plastic skin and clothes (no silicone glow), glossier hair, floors with visible reflections,
    light from the sun and the ceiling lamps instead of a key riding with the camera, deep contact shadows, crisp image."""
    import bpy
    ev = sc.eevee
    for m, b in mats:
        n = m.name.lower(); k = _kind(m.name)
        if n.startswith("face_"):
            _set(b, "Roughness", 0.5); _set(b, "Coat Weight", 0.0); _set(b, "Specular IOR Level", 0.32)
            if "Subsurface Weight" in b.inputs: _set(b, "Subsurface Weight", 0.0)
            continue
        if k == "skin":                                     # SmoothPlastic: broad soft highlight, no scatter
            _set(b, "Roughness", 0.42); _set(b, "Coat Weight", 0.0); _set(b, "Specular IOR Level", 0.38)
            if "Subsurface Weight" in b.inputs: _set(b, "Subsurface Weight", 0.0)
        elif k == "cloth":                                  # plastic, not felt: no sheen, a faint clear coat
            _set(b, "Sheen Weight", 0.0); _set(b, "Roughness", 0.5); _set(b, "Coat Weight", 0.12); _set(b, "Coat Roughness", 0.3)
        elif any(f in n for f in FLOORS):                   # floors carry reflections of people and lamps
            _set(b, "Roughness", 0.24); _set(b, "Coat Weight", 0.35); _set(b, "Coat Roughness", 0.08); _set(b, "Specular IOR Level", 0.5)
        else:                                               # walls, props: smooth plastic
            _set(b, "Roughness", max(0.38, min(_get(b, "Roughness"), 0.6))); _set(b, "Coat Weight", 0.0)
    for m in bpy.data.materials:                            # Roblox hair models: glossy
        if m.name.startswith("H0") or "Mtl" in m.name:
            b = _bsdf(m)
            if b is not None: _set(b, "Roughness", 0.34); _set(b, "Specular IOR Level", 0.62); _set(b, "Coat Weight", 0.25); _set(b, "Coat Roughness", 0.15)
    if sun: sun.data.energy *= 1.1; sun.data.angle = math.radians(1.6); sun.data.color = (1.0, 0.94, 0.84)
    if rim: rim.data.energy *= 0.8
    _sky(sc, None, 0.85)
    store = bpy.data.objects.get("ST_Counter") is not None
    _areas(lambda L: (setattr(L, "energy", L.energy * 1.25), setattr(L, "color", (1.0, 0.93, 0.84))))
    ev.use_raytracing = True; ev.ray_tracing_method = "SCREEN"
    try:
        ev.ray_tracing_options.resolution_scale = "1"; ev.ray_tracing_options.screen_trace_quality = 0.5
    except Exception: pass
    ev.use_fast_gi = True; ev.fast_gi_quality = 0.85; ev.fast_gi_ray_count = 4; ev.fast_gi_step_count = 12
    try: ev.fast_gi_distance = 3.0
    except Exception: pass
    ev.shadow_ray_count = 3; ev.shadow_step_count = 12
    sc.render.filter_size = 1.5
    try: sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
    except Exception: sc.view_settings.view_transform = "Standard"


def sunny(sc, sun, rim):
    """V212 (RefBlox match): the sky stays deep blue down to the horizon (no white veil), Standard view keeps saturated
    colours (AgX Punchy greyed them), a strong warm sun with soft shadows, bluish ambient fill."""
    import bpy
    nt = sc.world.node_tree
    for n in nt.nodes:
        if n.type == "HUE_SAT":
            if n.inputs["Value"].default_value > 1.0: n.inputs["Value"].default_value = 1.0; n.inputs["Saturation"].default_value = 1.05
            else: n.inputs["Value"].default_value = 0.85; n.inputs["Saturation"].default_value = 1.25
    _sky(sc, (0.16, 0.42, 1.0), None)
    for n in nt.nodes:                                         # more sky light on objects (ambient), the visible sky stays as is
        if n.type == "MATH" and n.operation == "MULTIPLY": n.inputs[1].default_value = 1.6
    mix = next((n for n in nt.nodes if n.type == "MIX_SHADER"), None)  # ambient colour: near-neutral (a blue one tinted every shadow blue)
    if mix and mix.inputs[1].is_linked:
        amb = mix.inputs[1].links[0].from_node
        for l in list(amb.inputs["Color"].links): nt.links.remove(l)
        amb.inputs["Color"].default_value = (0.86, 0.9, 1.0, 1.0)
    if sun: sun.data.energy = 4.6; sun.data.angle = math.radians(4.0); sun.data.color = (1.0, 0.97, 0.92)
    if rim: rim.data.energy *= 0.5
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
    sc.view_settings.exposure = -0.5                         # 12-01: the ref is ~0.45 EV darker with deep shadows (we were washed out)


PREMIUM = {   # material -> (new name that picks the engine texture, colour): a curated, less toy-like palette
    "tile_store": ("plank_floor_store", (128, 84, 54)), "st_paint": ("st_paint_slate", (46, 60, 68)), "st_ceil": ("st_ceil_dark", (34, 38, 44)),
    "shelf_white": ("wood_shelf_dark", (96, 64, 44)), "wood_counter": ("wood_counter", (84, 56, 40)), "counter_top": ("counter_top", (28, 30, 34)),
    "cooler_white": ("cooler_white", (60, 66, 72)), "brick_store": ("brick_store", (150, 74, 58)),
    "khw_living": ("khw_living", (214, 200, 182)), "khw_kitchen": ("khw_kitchen", (206, 196, 164)), "khw_bed": ("khw_bed", (170, 186, 206)),
    "lawn": ("lawn", (84, 150, 66)), "grass": ("grass", (92, 156, 72)),
    # V003 house: dark wood furniture, muted sofa and kitchen
    "ktable": ("wood_ktable", (92, 62, 44)), "chair": ("wood_chair", (70, 48, 36)), "cabinet": ("cabinet", (62, 80, 80)),
    "counter": ("counter", (38, 40, 44)), "sofa": ("fabric_sofa", (72, 78, 96)), "sofa_dk": ("fabric_sofa_dk", (52, 56, 70)),
    "tvstand": ("wood_tvstand", (70, 48, 36)), "fridge": ("fridge", (150, 160, 166)), "desk": ("wood_desk", (84, 58, 42)),
}


def premium_pre():
    import bpy
    for m in list(bpy.data.materials):
        if m.name in PREMIUM:
            nm, rgb = PREMIUM[m.name]; b = _bsdf(m)
            if b is not None and not b.inputs["Base Color"].is_linked:
                import cast; b.inputs["Base Color"].default_value = cast.srgb(*rgb)
            m.name = nm
        elif m.name.startswith("hwall"):                    # houses: softer, less candy colours
            b = _bsdf(m)
            if b is not None and not b.inputs["Base Color"].is_linked:
                c = b.inputs["Base Color"].default_value; g = (c[0] + c[1] + c[2]) / 3
                b.inputs["Base Color"].default_value = tuple(c[i] * 0.6 + g * 0.4 for i in range(3)) + (1,)


def patch():
    v = choice()
    if v == "A_base": return
    import look as L
    orig = L.apply
    def apply(sc, **kw):
        if v in ("J_premium", "N_ink", "O_paint"): premium_pre()
        orig(sc, **kw); variant(sc, v)
    L.apply = apply
