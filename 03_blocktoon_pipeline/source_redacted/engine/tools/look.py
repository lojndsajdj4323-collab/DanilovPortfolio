# look.py: the "rich" picture, a layer over a finished scene. The default; LOOK=classic in my/.env turns it off (settings.LOOK).
# It only reads material names and scene lights, so it works on any location, including one the master built itself.
#   import look; look.apply(scene)              everything
#   look.apply(scene, haze=True)                plus air in the light, the slow part
# The colour pass over finished frames is in look_grade.py: it runs in ffmpeg outside Blender.
import math, re
import bpy
from mathutils import Vector as V

CLOTH = re.compile(r"^(top|jk|dk|ap\(|coat|sw[23]|crowd\d|cape|sash|bandana|hb\(|cap\(|ac\d|fabric)")
DENIM = re.compile(r"^pants")
HAIR = re.compile(r"^(hair|hairdk)")
SKIN = re.compile(r"^(skin|crowd_skin|face_)")
METAL = re.compile(r"^(gold|silver|bell_|pole|jetMetal|hat_gold|frame)")
GRAIN = re.compile(r"(sand|rock|dirt|gravel|asphalt|road|concrete|conc$|stone|found)", re.I)
LEAF = re.compile(r"^(leaf|pine|bush|hill|lawn|grass)", re.I)
SIDING = re.compile(r"^hwall")
ROOF = re.compile(r"^hroof")
BRICK = re.compile(r"(brick)", re.I)
PLANK = re.compile(r"(plank|wood|floor|trunk|picket)", re.I)
SKIP = re.compile(r"(glass|glow|beam|lens|cloud|puff|foam|sea|water|screen|sky|sun|lh_glow|emit|neon|bulb|fire)", re.I)


def _bsdf(m):
    if not m.use_nodes or not m.node_tree:
        return None
    return next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def _set(b, key, val):
    if key in b.inputs and not b.inputs[key].is_linked:
        b.inputs[key].default_value = val


def _coords(nt):
    tc = next((n for n in nt.nodes if n.type == "TEX_COORD"), None) or nt.nodes.new("ShaderNodeTexCoord")
    return tc.outputs["Object"]


def _noise(nt, co, scale, detail=2.0, stretch=None):
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
    if stretch:
        mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch; nt.links.new(co, mp.inputs["Vector"]); co = mp.outputs[0]
    nt.links.new(co, n.inputs["Vector"]); return n.outputs["Fac"]


def _bands(nt, co, axis, freq):
    """Rows of a fabric across one axis: 0..1 wave."""
    sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(co, sp.inputs[0])
    mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = freq * 2 * math.pi; nt.links.new(sp.outputs[axis], mu.inputs[0])
    si = nt.nodes.new("ShaderNodeMath"); si.operation = "SINE"; nt.links.new(mu.outputs[0], si.inputs[0])
    return si.outputs[0]


def _add(nt, a, ka, b=None, kb=0.0):
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; nt.links.new(a, m1.inputs[0]); m1.inputs[1].default_value = ka
    if b is None:
        return m1.outputs[0]
    m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY_ADD"; nt.links.new(b, m2.inputs[0]); m2.inputs[1].default_value = kb; nt.links.new(m1.outputs[0], m2.inputs[2])
    return m2.outputs[0]


def _bump(nt, b, height, dist=0.03, strength=1.0):
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = dist; bp.inputs["Strength"].default_value = strength
    nt.links.new(height, bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])


def _tint(nt, b, fac, amount):
    """Base colour * (1 - amount .. 1 + amount) by a 0..1 pattern."""
    sock = b.inputs["Base Color"]
    if sock.is_linked:
        return
    base = tuple(sock.default_value)
    rng = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(fac, rng.inputs[0]); rng.inputs[1].default_value = 0.3; rng.inputs[2].default_value = 0.7
    rng.inputs[3].default_value = 1 - amount; rng.inputs[4].default_value = 1 + amount
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
    mx.inputs["A"].default_value = base; nt.links.new(rng.outputs[0], mx.inputs["B"]); nt.links.new(mx.outputs["Result"], sock)


def cloth(m, b, kind="twill"):
    nt = m.node_tree; co = _coords(nt)
    folds = _noise(nt, co, 1.7, 2.0)
    if kind == "knit":                                  # thick ribs, as on a hoodie
        rib = _bands(nt, co, "X", 5.5); weave = _bands(nt, co, "Z", 18.0)
        _bump(nt, b, _add(nt, _add(nt, rib, 0.042, weave, 0.006), 1.0, folds, 0.05), 0.05, 1.0); _tint(nt, b, _noise(nt, co, 18.0), 0.08)
        _set(b, "Roughness", 0.82); _set(b, "Sheen Weight", 0.7)
    elif kind == "denim":
        diag = nt.nodes.new("ShaderNodeVectorMath"); diag.operation = "DOT_PRODUCT"; diag.inputs[1].default_value = (0.7, 0.0, 0.7); nt.links.new(co, diag.inputs[0])
        mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = 240.0; nt.links.new(diag.outputs["Value"], mu.inputs[0])
        si = nt.nodes.new("ShaderNodeMath"); si.operation = "SINE"; nt.links.new(mu.outputs[0], si.inputs[0])
        _bump(nt, b, _add(nt, si.outputs[0], 0.004, folds, 0.06), 0.05, 1.0); _tint(nt, b, _noise(nt, co, 9.0, 4.0), 0.08)
        _set(b, "Roughness", 0.78); _set(b, "Sheen Weight", 0.25)
    else:                                               # plain cotton: fine weave, soft folds, a soft edge glow
        a = _bands(nt, co, "X", 34.0); c = _bands(nt, co, "Z", 34.0)
        _bump(nt, b, _add(nt, _add(nt, a, 0.003, c, 0.003), 1.0, folds, 0.07), 0.05, 1.0); _tint(nt, b, _noise(nt, co, 6.0, 3.0), 0.06)
        _set(b, "Roughness", 0.72); _set(b, "Sheen Weight", 0.45)
    _set(b, "Specular IOR Level", 0.28)


def hair(m, b):
    nt = m.node_tree; co = _coords(nt)
    strands = _noise(nt, co, 9.0, 3.0, stretch=(2.4, 2.4, 0.28))
    _bump(nt, b, strands, 0.012, 0.6); _tint(nt, b, strands, 0.22)
    _set(b, "Roughness", 0.4); _set(b, "Specular IOR Level", 0.5); _set(b, "Coat Weight", 0.2); _set(b, "Coat Roughness", 0.3)


def skin(m, b):
    _set(b, "Roughness", 0.4); _set(b, "Specular IOR Level", 0.42); _set(b, "Coat Weight", 0.18); _set(b, "Coat Roughness", 0.3)


def metal(m, b):
    _set(b, "Metallic", 1.0); _set(b, "Roughness", 0.24)


def grain(m, b):
    nt = m.node_tree; co = _coords(nt)
    big = _noise(nt, co, 0.35, 3.0); fine = _noise(nt, co, 16.0, 4.0)
    _tint(nt, b, _add(nt, big, 0.6, fine, 0.4), 0.16); _bump(nt, b, _add(nt, fine, 0.05, big, 0.2), 0.08, 0.8)


def leaf(m, b):
    """Foliage and grass: big clumps of light and dark, so a ball of leaves stops looking like a ball."""
    nt = m.node_tree; co = _coords(nt)
    big = _noise(nt, co, 1.1, 4.0); fine = _noise(nt, co, 7.0, 3.0); mix = _add(nt, big, 0.6, fine, 0.4)
    _tint(nt, b, mix, 0.38); _bump(nt, b, mix, 0.5, 1.0); _set(b, "Roughness", 0.7); _set(b, "Specular IOR Level", 0.25)


def siding(m, b):
    nt = m.node_tree; co = _coords(nt); rows = _bands(nt, co, "Z", 1.1)
    _bump(nt, b, _add(nt, rows, 0.05), 0.12, 1.0); _tint(nt, b, _noise(nt, co, 0.4, 3.0), 0.05)


def shingles(m, b):
    nt = m.node_tree; co = _coords(nt); rows = _bands(nt, co, "Z", 1.5); ch = _noise(nt, co, 3.0, 2.0, stretch=(1.0, 1.0, 0.2))
    _bump(nt, b, _add(nt, rows, 0.1, ch, 0.1), 0.12, 1.0); _tint(nt, b, ch, 0.2)


def brick(m, b):
    nt = m.node_tree; co = _coords(nt); t = nt.nodes.new("ShaderNodeTexBrick"); t.inputs["Scale"].default_value = 2.6
    base = tuple(b.inputs["Base Color"].default_value); t.inputs["Color1"].default_value = base; t.inputs["Color2"].default_value = tuple(c * 0.72 for c in base[:3]) + (1,); t.inputs["Mortar"].default_value = (0.62, 0.6, 0.56, 1)
    nt.links.new(co, t.inputs["Vector"]); nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); _bump(nt, b, t.outputs["Fac"], 0.04, -0.8)


def plank(m, b):
    nt = m.node_tree; co = _coords(nt); g = _noise(nt, co, 3.0, 5.0, stretch=(1.0, 0.16, 5.0))
    _tint(nt, b, g, 0.2); _bump(nt, b, g, 0.05, 0.6)


def surface(m, b):
    """Any other object: faint unevenness, so nothing looks like clean plastic."""
    nt = m.node_tree; co = _coords(nt)
    big = _noise(nt, co, 1.2, 3.0); fine = _noise(nt, co, 24.0, 2.0)
    _tint(nt, b, big, 0.07); _bump(nt, b, _add(nt, fine, 0.006, big, 0.02), 0.04, 0.7)


def upgrade_materials():
    n = 0
    for m in bpy.data.materials:
        if m.get("look_done"):
            continue
        b = _bsdf(m)
        if b is None or SKIP.search(m.name) and not HAIR.match(m.name):
            continue
        kind = m.get("fabric")
        if kind or CLOTH.match(m.name): cloth(m, b, kind or "twill")
        elif DENIM.match(m.name): cloth(m, b, "denim")
        elif HAIR.match(m.name): hair(m, b)
        elif SKIN.match(m.name): skin(m, b)
        elif METAL.match(m.name): metal(m, b)
        elif LEAF.search(m.name): leaf(m, b)
        elif SIDING.match(m.name): siding(m, b)
        elif ROOF.match(m.name): shingles(m, b)
        elif BRICK.search(m.name): brick(m, b)
        elif PLANK.search(m.name): plank(m, b)
        elif GRAIN.search(m.name): grain(m, b)
        else: surface(m, b)
        m["look_done"] = True; n += 1
    # faceted balls of leaves read as low-poly: smooth them
    for o in bpy.data.objects:
        if o.type == "MESH" and any(ms and LEAF.search(ms.name) for ms in o.data.materials):
            idx = {i for i, ms in enumerate(o.data.materials) if ms and LEAF.search(ms.name)}
            for p in o.data.polygons:
                if p.material_index in idx: p.use_smooth = True
    return n


def _rewire(nt, old_path, new_path):
    """Sky keys move from the Background input to the new node, so sunsets in the story still work."""
    ad = nt.animation_data
    if not (ad and ad.action):
        return
    from rig import all_fcurves
    for fc in all_fcurves(nt):
        if fc.data_path == old_path:
            fc.data_path = new_path


def sky(sc, ambient=0.72):
    """Same sky colour, now deeper above and paler at the horizon. Less of it reaches objects, so the sun gives real shape."""
    w = sc.world; nt = w.node_tree; N = nt.nodes; L = nt.links
    bg = next(n for n in N if n.type == "BACKGROUND"); out = next(n for n in N if n.type == "OUTPUT_WORLD")
    col = N.new("ShaderNodeRGB"); col.name = "LookSky"; col.outputs[0].default_value = tuple(bg.inputs[0].default_value)
    stg = N.new("ShaderNodeValue"); stg.name = "LookStr"; stg.outputs[0].default_value = bg.inputs[1].default_value
    _rewire(nt, f'nodes["{bg.name}"].inputs[0].default_value', 'nodes["LookSky"].outputs[0].default_value')
    _rewire(nt, f'nodes["{bg.name}"].inputs[1].default_value', 'nodes["LookStr"].outputs[0].default_value')
    tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sp.inputs[0])
    rng = N.new("ShaderNodeMapRange"); L.new(sp.outputs["Z"], rng.inputs[0]); rng.inputs[1].default_value = 0.0; rng.inputs[2].default_value = 0.55; rng.inputs[3].default_value = 0.0; rng.inputs[4].default_value = 1.0
    hi = N.new("ShaderNodeHueSaturation"); hi.inputs["Saturation"].default_value = 1.35; hi.inputs["Value"].default_value = 0.72; L.new(col.outputs[0], hi.inputs["Color"])
    lo = N.new("ShaderNodeHueSaturation"); lo.inputs["Saturation"].default_value = 0.72; lo.inputs["Value"].default_value = 1.16; L.new(col.outputs[0], lo.inputs["Color"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(rng.outputs[0], mx.inputs["Factor"]); L.new(lo.outputs[0], mx.inputs["A"]); L.new(hi.outputs[0], mx.inputs["B"])
    L.new(mx.outputs["Result"], bg.inputs[0]); L.new(stg.outputs[0], bg.inputs[1])
    amb = N.new("ShaderNodeBackground"); L.new(mx.outputs["Result"], amb.inputs[0])
    k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; L.new(stg.outputs[0], k.inputs[0]); k.inputs[1].default_value = ambient; L.new(k.outputs[0], amb.inputs[1])
    lp = N.new("ShaderNodeLightPath"); ms = N.new("ShaderNodeMixShader"); L.new(lp.outputs["Is Camera Ray"], ms.inputs[0])
    L.new(amb.outputs[0], ms.inputs[1]); L.new(bg.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], out.inputs["Surface"])


def lights(sc, sun_gain=1.3, rim=1.8):
    """Warm key from the existing sun, a cooler light from behind for bright edges on hair and shoulders."""
    from rig import all_fcurves
    sun = next((o for o in sc.objects if o.type == "LIGHT" and o.data.type == "SUN" and o.name == "Sun"), None)
    if sun:
        sun.data.energy *= sun_gain; sun.data.color = (1.0, 0.91, 0.76); sun.data.angle = math.radians(2.0)
        for fc in all_fcurves(sun.data):
            if fc.data_path == "energy":
                for kp in fc.keyframe_points:
                    kp.co.y *= sun_gain; kp.handle_left.y *= sun_gain; kp.handle_right.y *= sun_gain
    if rim:
        r = bpy.data.objects.new("LookRim", bpy.data.lights.new("LookRim", "SUN")); sc.collection.objects.link(r)
        r.data.energy = rim; r.data.color = (0.82, 0.9, 1.0); r.data.angle = math.radians(6.0)
        r.rotation_mode = "QUATERNION"; r.rotation_quaternion = V((-0.25, -0.72, -0.62)).to_track_quat("-Z", "Y")


def tracing(sc, shadow_rays=2, shadow_steps=10, gi=0.5):
    ev = sc.eevee
    ev.use_raytracing = True; ev.use_fast_gi = True; ev.fast_gi_quality = gi; ev.fast_gi_ray_count = 3; ev.fast_gi_step_count = 10
    ev.shadow_ray_count = shadow_rays; ev.shadow_step_count = shadow_steps


def air(sc, density=0.0035):
    """Air in the light: real shafts and depth. The slowest part, see the numbers in rules/ENGINE.md."""
    w = sc.world; nt = w.node_tree; out = next(n for n in nt.nodes if n.type == "OUTPUT_WORLD")
    v = nt.nodes.new("ShaderNodeVolumeScatter"); v.inputs["Density"].default_value = density; v.inputs["Anisotropy"].default_value = 0.55
    nt.links.new(v.outputs[0], out.inputs["Volume"])
    ev = sc.eevee; ev.use_volumetric_shadows = True; ev.volumetric_tile_size = "4"; ev.volumetric_samples = 48; ev.volumetric_end = 300.0


def apply(sc, materials=True, light=True, shadows=True, haze=False):
    if materials: upgrade_materials()
    if light: sky(sc); lights(sc)
    if shadows: tracing(sc)
    if haze: air(sc)
    sc.view_settings.view_transform = "Khronos PBR Neutral"; sc.view_settings.look = "None"   # keeps colour saturated, rolls off only the brightest parts
