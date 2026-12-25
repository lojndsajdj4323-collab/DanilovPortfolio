# Rig / staging QA that qa_geo.py does not cover (added 2026-12-04 after the V216 review). No render.
#   blender -b <ep>/<EP>_<loc>.blend -P my/qa/qa_rig.py -- <ep_dir> <loc>
# Writes <ep>/qa/rig_<loc>.txt. Checks:
#   ATTACH     a Hair*/Acc* mesh that reaches above the neck is parented to the torso (it will not turn with the head)
#   HAIR_HIGH  hair sits too high: rays at the top of the forehead hit bare head (bald band between face and hair)
#   HELD_FAR   a prop parented to a character's arm/torso is far from both palms while visible (floating "held" prop)
#   LOOK_AWAY  two characters in frame, B faces A, A turns its back to B (> 110 deg)  -> check who should face whom
#   LOOK_MISS  qa/look.txt says "<shot> <who> <target>" (target = character name or object-name prefix) and he does not face it
#   ZFIGHT     two static meshes share a plane and overlap there (flicker), with the object names and a world point
import bpy, os, sys, json, math
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view as w2c

argv = sys.argv[sys.argv.index("--") + 1:]
EPD, LOC = argv[0], argv[1]
sc = bpy.context.scene; cam = sc.camera
SHOTS = json.load(open(os.path.join(EPD, "shots.json")))
MY = [(k, a, b) for k, (a, b, lab, loc) in enumerate(SHOTS) if loc == LOC]
OUT = []


def parked(r):
    p = r.matrix_world.translation; return p.y > 1000 or p.z < -100


def who_of(head, fb):
    for ms in head.material_slots:
        nt = ms.material.node_tree if ms.material else None
        if not nt: continue
        for nd in nt.nodes:
            im = getattr(nd, "image", None)
            if im and im.filepath:
                p = im.filepath.replace("\\", "/").split("/")
                for key in ("faces", "faces_pack"):
                    if key in p and p.index(key) + 1 < len(p) - 1: return p[p.index(key) + 1]
    return fb


def jn(r, base):
    for c in r.children_recursive:
        if c.name.split(".")[0] == base: return c
    return None


CH = {}
for r in [o for o in bpy.data.objects if o.type == "EMPTY" and o.name.split(".")[0] == "Char" and o.parent is None]:
    head = next((c for c in r.children_recursive if c.type == "MESH" and c.name.split(".")[0] == "Head"), None)
    if not head: continue
    CH[who_of(head, r.name)] = dict(root=r, head=head, neck=jn(r, "Neck"), torso=jn(r, "TorsoPivot"),
                                    elR=jn(r, "ElbowR"), elL=jn(r, "ElbowL"), upR=jn(r, "ArmR_up_ref"),
                                    torso_m=next((c for c in r.children_recursive if c.type == "MESH" and c.name.split(".")[0] == "Torso"), None))


def on_stage_frame(C):
    for k, a, b in MY:
        sc.frame_set((a + b) // 2)
        if not parked(C["root"]): return (a + b) // 2
    return None


def wbb(o):
    pts = [o.matrix_world @ V(c) for c in o.bound_box]
    return V([min(p[i] for p in pts) for i in range(3)]), V([max(p[i] for p in pts) for i in range(3)])


def ancestors(o):
    x = o.parent
    while x: yield x; x = x.parent


# ---------------------------------------------------------------- ATTACH + HAIR_HIGH
TEST_LIFT = float(os.environ.get("QA_HAIR_LIFT", "0"))         # self-test: lift every hairdo by this much -> HAIR_HIGH must fire
dg = None
for who, C in CH.items():
    f = on_stage_frame(C)
    if f is None or not C["neck"]: continue
    sc.frame_set(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    nz = C["neck"].matrix_world.translation.z
    hairs = [o for o in C["root"].children_recursive if o.type == "MESH" and o.name.startswith(("Hair", "Acc")) and not o.hide_render]
    if TEST_LIFT:
        for o in hairs:
            m_ = o.matrix_world.copy(); m_.translation.z += TEST_LIFT; o.matrix_world = m_
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    for o in hairs:
        lo, hi = wbb(o)
        if hi.z > nz + 0.5 and C["neck"] not in set(ancestors(o)):
            OUT.append(("ATTACH", "*", who, f"{o.name} rides on {o.parent.name if o.parent else '-'} (reaches {hi.z - nz:.1f} above the neck) -> parent to the neck"))
    hm = C["head"].matrix_world; hl, hh = [V(c) for c in (C["head"].bound_box[0], C["head"].bound_box[6])]
    half = (hh - hl) / 2; ctr = (hh + hl) / 2
    hc_z = (hm @ ctr).z; htop = (hm @ (ctr + V((0, 0, half.z)))).z
    if any(o.name.startswith("Hair") and wbb(o)[1].z > htop for o in hairs):          # a real hairdo (beards / moustaches end lower)
        names = {o.name for o in hairs}; bare = 0; n = 0
        for x in (-0.3, 0.0, 0.3):
            p = hm @ (ctr + V((x * half.x, -3.0 * half.y, 0.8 * half.z))); q = hm @ (ctr + V((x * half.x, 0.0, 0.8 * half.z)))
            d = (q - p); hit, loc, nrm, idx, ob, mm = sc.ray_cast(dg, p, d.normalized(), distance=d.length + 0.5)
            n += 1
            if hit and ob == C["head"]: bare += 1
        if bare >= 2:
            OUT.append(("HAIR_HIGH", "*", who, f"forehead top is bare at frame {f}: the hair sits above the head -> lower it"))

# ---------------------------------------------------------------- per shot: HELD_FAR, LOOK_AWAY, LOOK_MISS
LOOK = []
lp = os.path.join(EPD, "qa", "look.txt")
if os.path.exists(lp):
    for ln in open(lp):
        t = ln.split("#")[0].split()
        if len(t) >= 3: LOOK.append((int(t[0]), t[1], t[2]))
BODYN = ("Hair", "Acc", "Head", "Torso", "Arm", "Leg", "Collar", "Face")


def fwd(C):
    m = C["head"].matrix_world.to_3x3().normalized(); v = m @ V((0, -1, 0)); v.z = 0
    return v.normalized() if v.length > 1e-4 else V((0, -1, 0))


def inframe(p):
    c = w2c(sc, cam, p); return 0 <= c.x <= 1 and 0 <= c.y <= 1 and c.z > 0


def ang(a, b):
    return math.degrees(a.angle(b)) if a.length > 1e-4 and b.length > 1e-4 else 0.0


HF = {}
for k, a, b in MY:
    for f in sorted({a + 2, (a + b) // 2, b - 2}):
        sc.frame_set(f); bpy.context.view_layer.update()
        vis = {w: C for w, C in CH.items() if not parked(C["root"]) and inframe(C["head"].matrix_world.translation)}
        # held props
        for w, C in vis.items():
            if not C["elR"]: continue
            L = 2.0 * max(0.2, (C["upR"].matrix_world.translation - C["elR"].matrix_world.translation).length) if C["upR"] else 1.8
            palms = [e.matrix_world @ V((0, 0, -0.4 * L / max(1e-6, e.matrix_world.to_scale().z))) for e in (C["elR"], C["elL"]) if e]
            for o in C["root"].children_recursive:
                if o.type != "MESH" or o.hide_render or o.name.split(".")[0].startswith(BODYN) or o.name.startswith(BODYN): continue
                par = [x.name.split(".")[0] for x in ancestors(o)]
                if "Neck" in par: continue                                 # worn on the head (helmets, hats)
                if not ({"ElbowR", "ElbowL"} & set(par) or (o.parent and o.parent.name.split(".")[0] == "TorsoPivot")
                        or any(x.parent and x.parent.name.split(".")[0] == "TorsoPivot" and x.type == "EMPTY" and not x.name.split(".")[0].startswith(("Hip", "Neck", "Shoulder", "Leg", "Arm")) for x in ancestors(o))):
                    continue
                lo, hi = wbb(o)
                if (hi - lo).length < 1e-3: continue                      # hidden (scale 0)
                tl, th = wbb(C["torso_m"]) if C.get("torso_m") else (None, None)
                if tl is not None and all(lo[i] <= th[i] + 0.3 and tl[i] - 0.3 <= hi[i] for i in range(3)): continue   # body-mounted (belly, abs, badge)
                if not inframe((lo + hi) / 2): continue
                dmin = min(V([min(max(p[i], lo[i]), hi[i]) for i in range(3)]).__sub__(p).length for p in palms)
                grp = o.parent.name if o.parent else o.name                # a prop = all meshes under one parent: its nearest part counts
                HF.setdefault((k, w, grp, f), []).append((dmin, o.name))
        for (kk_, w, grp, ff), lst in list(HF.items()):
            if kk_ != k or ff != f: continue
            dmin, nm = min(lst); sc_ = CH[w]["root"].matrix_world.to_scale().z
            if dmin > 0.7 * sc_: OUT.append(("HELD_FAR", k, w, f"{grp} ({nm}) is {dmin:.1f} from the palms at f{f}"))
        # look away: both standing still, close, B clearly addresses A (chases / crowds turning are not flagged)
        if f == a + 2: continue
        moving = set()
        for w, C in vis.items():
            p0 = C["root"].matrix_world.translation.copy(); sc.frame_set(f + 4); p1 = C["root"].matrix_world.translation.copy(); sc.frame_set(f)
            if (p1 - p0).length > 0.4: moving.add(w)
        bpy.context.view_layer.update()
        ws = [w for w in vis if w not in moving]
        for A_ in ws:
            for B_ in ws:
                if A_ == B_: continue
                pa = CH[A_]["head"].matrix_world.translation; pb = CH[B_]["head"].matrix_world.translation
                dab = pb - pa; dab.z = 0
                if dab.length > 12 or dab.length < 0.5: continue
                if len(ws) > 3: continue                                   # crowds: judge on the sheet
                if ang(fwd(CH[B_]), -dab) < 35 and ang(fwd(CH[A_]), dab) > 120:
                    OUT.append(("LOOK_AWAY", k, A_, f"turns his back to {B_} who faces him (f{f})"))
    for (kk, w, tgt) in LOOK:
        if kk != k or w not in CH: continue
        f = (a + b) // 2; sc.frame_set(f); bpy.context.view_layer.update()
        pa = CH[w]["head"].matrix_world.translation
        if tgt in CH: pt = CH[tgt]["head"].matrix_world.translation
        else:
            obs = [o for o in bpy.data.objects if o.name.startswith(tgt)]
            if not obs: OUT.append(("LOOK_MISS", k, w, f"target {tgt} not found")); continue
            lo, hi = wbb(obs[0]); pt = (lo + hi) / 2
        d = pt - pa; d.z = 0
        if ang(fwd(CH[w]), d) > 60: OUT.append(("LOOK_MISS", k, w, f"does not face {tgt} ({ang(fwd(CH[w]), d):.0f} deg off)"))

# ---------------------------------------------------------------- ZFIGHT (static set meshes)
def animated(o):
    x = o
    while x:
        if x.animation_data: return True
        x = x.parent
    return False


SKIP = ("FX_", "Puff", "Spark", "Glow", "Beam", "Sky", "Dot", "Collar")
charset = set()
for C in CH.values(): charset |= set(o.name for o in C["root"].children_recursive)
planes = {}
for o in bpy.data.objects:
    if o.type != "MESH" or o.hide_render or o.name in charset or o.name.startswith(SKIP) or animated(o): continue
    if any(m.type == "ARMATURE" for m in o.modifiers): continue
    mw = o.matrix_world; nm3 = mw.to_3x3().inverted().transposed()
    me = o.data
    for p in me.polygons:
        if p.area * mw.to_scale().length_squared / 3 < 0.02: continue
        n = (nm3 @ p.normal).normalized(); c = mw @ p.center
        ax = max(range(3), key=lambda i: abs(n[i]))
        if abs(n[ax]) < 0.999: continue                               # axis-aligned faces only (walls, frames, trims)
        dval = c[ax]
        vs = [mw @ me.vertices[i].co for i in p.vertices]
        o1, o2 = [i for i in range(3) if i != ax]
        box = (min(v[o1] for v in vs), max(v[o1] for v in vs), min(v[o2] for v in vs), max(v[o2] for v in vs))
        planes.setdefault((ax, round(dval / 0.004)), []).append((o.name, box, dval, n[ax]))
seen = set(); ZC = []
for key, fs in planes.items():
    ax, q = key
    nb = fs + planes.get((ax, q + 1), [])
    for i in range(len(fs)):
        for j in range(len(nb)):
            n1, b1, d1, s1 = fs[i]; n2, b2, d2, s2 = nb[j]
            if n1 == n2 or abs(d1 - d2) > 0.004 or s1 * s2 < 0: continue      # back-to-back contact faces never flicker
            ox = min(b1[1], b2[1]) - max(b1[0], b2[0]); oy = min(b1[3], b2[3]) - max(b1[2], b2[2])
            if ox <= 0.02 or oy <= 0.02 or ox * oy < 0.01: continue
            pr = tuple(sorted((n1.split(".")[0], n2.split(".")[0]))) + (ax, round(d1, 1))
            if pr in seen: continue
            seen.add(pr)
            pt = [0, 0, 0]; pt[ax] = d1; o1, o2 = [i for i in range(3) if i != ax]
            pt[o1] = (max(b1[0], b2[0]) + min(b1[1], b2[1])) / 2; pt[o2] = (max(b1[2], b2[2]) + min(b1[3], b2[3])) / 2
            ZC.append((n1, n2, ax, s1, V(pt), f"{n1} / {n2} share plane {'xyz'[ax]}={d1:.2f}, overlap {ox:.2f}x{oy:.2f}"))
            continue
            OUT.append(("ZFIGHT", "*", "-", f"{n1} / {n2} share plane {'xyz'[ax]}={d1:.2f}, overlap {ox:.2f}x{oy:.2f} at ({pt[0]:.1f}, {pt[1]:.1f}, {pt[2]:.1f})"))

# visible flicker only: the shared patch is in some shot's frame, seen from its front side, not hidden behind something else
for n1, n2, ax, sgn, pt, msg in ZC:
    for k, a, b in MY:
        f = (a + b) // 2; sc.frame_set(f); bpy.context.view_layer.update()
        cp = cam.matrix_world.translation
        if not inframe(pt) or (cp[ax] - pt[ax]) * sgn <= 0: continue
        dg = bpy.context.evaluated_depsgraph_get(); d = pt - cp
        hit, loc, nrm, idx, ob, mm = sc.ray_cast(dg, cp, d.normalized(), distance=d.length + 0.05)
        if hit and ob.name in (n1, n2) and (loc - pt).length < 0.3 + d.length * 0.01:
            OUT.append(("ZFIGHT", k, "-", f"{msg} at ({pt.x:.1f}, {pt.y:.1f}, {pt.z:.1f}) seen {d.length:.0f} away")); break

# ---------------------------------------------------------------- report (dedupe per shot)
ok = []
okp = os.path.join(EPD, "qa", "rig_ok.txt")
if os.path.exists(okp): ok = [l.split() for l in open(okp) if l.strip() and not l.startswith("#")]
def accepted(kind, k, who, msg):
    for t in ok:
        if t[0] == kind and t[1] in ("*", str(k)) and (len(t) < 3 or t[2] in ("*", who)) and (len(t) < 4 or t[3] in msg): return True
    return False
uniq = []; s2 = set()
for kind, k, who, msg in OUT:
    key = (kind, k, who, msg.split(" (f")[0].split(" at f")[0])
    if key in s2 or accepted(kind, k, who, msg): continue
    s2.add(key); uniq.append((kind, k, who, msg))
ORDER = ["ATTACH", "HAIR_HIGH", "LOOK_MISS", "LOOK_AWAY", "HELD_FAR", "ZFIGHT"]
uniq.sort(key=lambda t: (ORDER.index(t[0]), str(t[1])))
os.makedirs(os.path.join(EPD, "qa"), exist_ok=True)
with open(os.path.join(EPD, "qa", f"rig_{LOC}.txt"), "w") as fh:
    for kind, k, who, msg in uniq: fh.write(f"{kind:9s} shot {k!s:>3} {who:8s} {msg}\n")
from collections import Counter
print("RIG_QA", LOC, dict(Counter(t[0] for t in uniq)))
