# Per-frame geometry QA for a RobloxToongineer location scene (idea from the Kreelux pipeline, rewritten for our rigs).
# No render. Runs on the <EP>_<loc>.blend that every dry/shots/draft run saves (camera already keyed).
#   blender -b <ep>/<EP>_<loc>.blend -P my/qa/qa_geo.py -- <ep_dir> <loc> [step=3] [f0-f1]
# Writes <ep>/qa/geo_<loc>.json (raw per frame) and <ep>/qa/geo_<loc>.txt (problems grouped into frame ranges per shot).
# Per frame, for every character on stage (root not parked):
#   CONTACT the same with a seat/sofa/bed/mattress (expected when sitting/lying; check only on the sheet)
#   CLIP   char mesh intersects a set/prop mesh or another character (BVH overlap, >= MIN_TRIS triangle pairs)
#   FLOAT / SUNK  lowest body point vs the floor right under it (seated / jumping is fine -> judge on the sheet)
#   BACK   head turned away from the lens (facing < -0.1) while the head is in frame and big enough to matter
#   HIDDEN head in frame but the rays from the lens hit something else first (BLOCKER = what)
#   HEADCUT head partly outside the frame while the torso is inside
# Per frame for the camera:
#   CAM_IN     camera inside a mesh;  CAM_NEAR  a character mesh closer than NEAR to the lens (camera inside an arm)
#   CLUTTER    7x11 ray grid: a non-character object closer than the subjects covers > 4% of the frame (name = biggest)
import bpy, json, os, sys, math
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view as w2c

argv = sys.argv[sys.argv.index("--") + 1:]
EPD, LOC = argv[0], argv[1]
STEP = int(argv[2]) if len(argv) > 2 else 3
RANGE = tuple(int(x) for x in argv[3].split("-")) if len(argv) > 3 else None
MIN_TRIS, NEAR, CLUTTER = 3, 1.0, 0.04
FLOOR_TOL = 0.12
SEATS = ("seat", "sofa", "chair", "bench", "bed", "mattress", "bunk", "stool", "couch", "cushion", "pillow", "blanket", "quilt")
FLOORJUNK = ("toy", "cloth", "rug", "carpet", "mat", "book", "sock", "shoe", "block")   # small things lying on the floor -> MINOR   # contact expected -> CONTACT
TAG = os.environ.get("QA_TAG", "")              # seg.py: geo_seg<N>_<loc>.txt
sc = bpy.context.scene; cam = sc.camera
SHOTS = json.load(open(os.path.join(EPD, "shots.json")))
MY = [(k, a, b, lab) for k, (a, b, lab, loc) in enumerate(SHOTS) if loc == LOC]


def parked(r):
    p = r.matrix_world.translation
    return p.y > 1000 or p.z < -100


def desc_meshes(o):
    return [c for c in o.children_recursive if c.type == "MESH"]


CHARS = {}                                   # name -> dict(root, head, meshes, pts)
ROOTS = [o for o in bpy.data.objects if o.type == "EMPTY" and o.name.split(".")[0] == "Char" and o.parent is None]
SKINNED = [o for o in bpy.data.objects if o.type == "MESH" and o.parent is None and any(m.type == "ARMATURE" for m in o.modifiers)]


def ref(r, base):
    for c in r.children_recursive:
        if c.name.split(".")[0] == base: return c
    return None


def who_of(head, fallback):
    """faces/<who>/face_0001.png on the head material names the character."""
    for ms in head.material_slots:
        if not ms.material or not ms.material.node_tree: continue
        for nd in ms.material.node_tree.nodes:
            im = getattr(nd, "image", None)
            if im and im.filepath:
                p = im.filepath.replace("\\", "/").split("/")
                if "faces" in p and p.index("faces") + 1 < len(p) - 1: return p[p.index("faces") + 1]
                if "faces_pack" in p and p.index("faces_pack") + 1 < len(p) - 1: return p[p.index("faces_pack") + 1]
    return fallback


for r in ROOTS:
    head = next((c for c in r.children_recursive if c.type == "MESH" and c.name.split(".")[0] == "Head"), None)
    if not head: continue
    CHARS[who_of(head, r.name)] = dict(root=r, head=head, meshes=desc_meshes(r), skin=[],
                         pts=[x for x in (ref(r, n) for n in ("ArmL_lo_ref", "ArmR_lo_ref", "LegL_lo_ref", "LegR_lo_ref", "Torso")) if x])
CHAR_OBJ = {}


def bind_skinned():
    """R6 limbs are root meshes driven by an armature: give each to the character whose torso is nearest (done per character
    at a frame where that character is on stage)."""
    dg = bpy.context.evaluated_depsgraph_get()
    for m in SKINNED:
        if m.name in CHAR_OBJ: continue
        bb = bbox(m, dg)
        if not bb: continue
        c = (bb[0] + bb[1]) / 2; best = None
        for n, C in CHARS.items():
            if parked(C["root"]): continue
            d = (C["head"].matrix_world.translation - c).length
            if best is None or d < best[0]: best = (d, n)
        if best and best[0] < 8:
            CHARS[best[1]]["skin"].append(m); CHAR_OBJ[m.name] = best[1]


def bbox(o, dg):
    oe = o.evaluated_get(dg); mw = oe.matrix_world
    pts = [mw @ V(c) for c in oe.bound_box]
    lo = V([min(p[i] for p in pts) for i in range(3)]); hi = V([max(p[i] for p in pts) for i in range(3)])
    if (hi - lo).length < 1e-3: return None   # hidden by scale 0
    return lo, hi


def bvh(o, dg):
    oe = o.evaluated_get(dg)
    try: me = oe.to_mesh()
    except Exception: return None
    if me is None or not me.polygons: oe.to_mesh_clear(); return None
    mw = oe.matrix_world; vs = [mw @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
    oe.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps)


def animated(o):
    x = o
    while x:
        if x.animation_data or any(m.type == "ARMATURE" for m in getattr(x, "modifiers", [])): return True
        x = x.parent
    return False


SET = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o not in SKINNED
       and not any(o in C["meshes"] for C in CHARS.values())]
SKIPN = ("Hill", "Sky", "Ground", "Grass", "Road", "FX_", "Puff", "Spark", "Light", "Glow", "Beam")
SET = [o for o in SET if not o.name.startswith(SKIPN)]
_static = {}


def set_bvh(o, dg):
    if o.name in _static: return _static[o.name]
    b = bvh(o, dg)
    if not animated(o): _static[o.name] = b
    return b


def overlap(lo1, hi1, lo2, hi2):
    return all(lo1[i] <= hi2[i] and lo2[i] <= hi1[i] for i in range(3))


def in_frame(p):
    c = w2c(sc, cam, p); return 0 <= c.x <= 1 and 0 <= c.y <= 1 and c.z > 0, c


def first_hit(dg, a, b, own):
    d = b - a; L = d.length
    o = a
    for _ in range(8):
        hit, loc, nrm, idx, ob, mm = sc.ray_cast(dg, o, d.normalized(), distance=max(0.0, L - (o - a).length - 0.05))
        if not hit: return None
        if ob.name in own: return None
        if ob.name.startswith(("FX_", "Puff", "Spark", "Glow", "Beam")) or bbox(ob, dg) is None:
            o = loc + d.normalized() * 0.01; continue
        return ob.name
    return None


def frame(f):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); bind_skinned()
    M = cam.matrix_world; cp = M.translation.copy(); out = {"f": f, "probs": []}
    P = out["probs"]
    # camera inside / near
    inside = 0
    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        hit, loc, nrm, *_ = sc.ray_cast(dg, cp, V(d), distance=60)
        if hit and nrm.dot(V(d)) > 0: inside += 1
    if inside >= 4: P.append(("CAM_IN", "-", ""))
    on = {n: C for n, C in CHARS.items() if not parked(C["root"])}
    parts = {}
    for n, C in on.items():
        ms = [m for m in C["meshes"] + C["skin"] if bbox(m, dg)]
        bb = [bbox(m, dg) for m in ms]
        if not bb: continue                     # vanished (scale 0) this frame
        lo = V([min(b[0][i] for b in bb) for i in range(3)]); hi = V([max(b[1][i] for b in bb) for i in range(3)])
        parts[n] = (ms, lo, hi)
    on = {n: C for n, C in on.items() if n in parts}
    own_all = {m.name for n in on for m in parts[n][0]}
    near_char = 99; seated = set()
    for n, C in on.items():
        ms, lo, hi = parts[n]; own = {m.name for m in ms}
        hd = C["head"]; hc = hd.matrix_world.translation.copy()
        # head / torso in frame
        hb = bbox(hd, dg); he = hd.evaluated_get(dg); hcorn = [he.matrix_world @ V(c) for c in he.bound_box]
        hin = [in_frame(p)[0] for p in hcorn]; tin = in_frame((lo + hi) / 2)[0]
        cc = w2c(sc, cam, hc); hpx = abs(w2c(sc, cam, hb[1]).y - w2c(sc, cam, hb[0]).y)
        if not any(hin) and not tin: continue                    # off screen: nothing to judge
        body = [hc] + [x.matrix_world.translation.copy() for x in C["pts"]]
        if all(first_hit(dg, cp, p, own) for p in body if in_frame(p)[0]): continue   # fully behind a wall: not in this shot
        if tin and any(hin) and sum(1 for x in hin if not x) >= 2: P.append(("HEADCUT", n, ""))
        # facing: head front is local -Y
        fwd = (hd.matrix_world.to_3x3() @ V((0, -1, 0))).normalized(); tc = (cp - hc).normalized(); fac = fwd.dot(tc)
        if any(hin) and fac < -0.1 and hpx > 0.04: P.append(("BACK", n, f"{fac:.2f}"))
        # head visibility: centre + 4 points
        if any(hin):
            blk = [first_hit(dg, cp, hc + V(o) * 0.35, own) for o in ((0, 0, 0), (0.6, 0, 0.3), (-0.6, 0, 0.3), (0, 0, -0.5), (0, 0, 0.6))]
            blk = [b for b in blk if b]
            if len(blk) >= 3: P.append(("HIDDEN", n, max(set(blk), key=blk.count)))
        # nearest char surface to the lens
        for m in ms:
            b = bvh(m, dg)
            if b:
                r = b.find_nearest(cp)
                if r[0] is not None: near_char = min(near_char, r[3])
        # feet vs floor under the lowest point
        legs = [(m, bbox(m, dg)) for m in C["skin"] if m.name.startswith("Leg")]
        legs = [(m, b) for m, b in legs if b]
        flo = min(legs, key=lambda x: x[1][0].z)[1] if legs else (lo, hi)
        lowz = flo[0].z
        fz = None; ox = V(((flo[0].x + flo[1].x) / 2, (flo[0].y + flo[1].y) / 2, lowz + 0.6))
        for _ in range(8):
            hit, loc, nrm, idx, ob, mm = sc.ray_cast(dg, ox, V((0, 0, -1)), distance=4)
            if not hit: break
            if ob.name in own_all or bbox(ob, dg) is None: ox = loc - V((0, 0, 0.01)); continue
            fz = loc.z; break
        if fz is not None:
            dz = lowz - fz
            if dz > FLOOR_TOL: P.append(("FLOAT", n, f"{dz:.2f}"))
            if dz < -FLOOR_TOL: P.append(("SUNK", n, f"{dz:.2f}"))
        # clipping vs set and other characters
        mb = [(m, bbox(m, dg)) for m in ms]
        for o in SET:
            if o.name in own_all: continue
            ob_ = bbox(o, dg)
            if not ob_ or not overlap(lo, hi, *ob_): continue
            if fz is not None and ob_[1].z <= fz + 0.03: continue     # the floor itself
            tb = None; cnt = 0
            for m, b in mb:
                if not overlap(b[0], b[1], *ob_): continue
                tb = tb or set_bvh(o, dg)
                if not tb: break
                mbv = bvh(m, dg)
                if mbv: cnt += len(mbv.overlap(tb))
            if cnt >= MIN_TRIS:
                seat = any(x in o.name.lower() for x in SEATS)
                small = fz is not None and ob_[1].z < fz + 0.6 and max(ob_[1].x - ob_[0].x, ob_[1].y - ob_[0].y) < 1.5 \
                    or any(x in o.name.lower() for x in FLOORJUNK)
                P.append(("CONTACT" if seat else "MINOR" if small else "CLIP", n, f"{o.name}:{cnt}"))
                if seat: seated.add(n)
        for n2 in on:
            if n2 <= n: continue
            ms2, lo2, hi2 = parts[n2]
            if not overlap(lo, hi, lo2, hi2): continue
            cnt = 0
            for m, b in mb:
                mbv = None
                for m2 in ms2:
                    b2 = bbox(m2, dg)
                    if not overlap(b[0], b[1], *b2): continue
                    mbv = mbv or bvh(m, dg); m2v = bvh(m2, dg)
                    if mbv and m2v: cnt += len(mbv.overlap(m2v))
            if cnt >= MIN_TRIS: P.append(("CLIP", n, f"{n2}:{cnt}"))
    P[:] = [p for p in P if not (p[0] in ("FLOAT", "SUNK") and p[1] in seated)]   # sitting / lying on something
    if near_char < NEAR: P.append(("CAM_NEAR", "-", f"{near_char:.2f}"))
    # foreground clutter: anything not a character, closer than the nearest on-screen character
    vis = [C["head"].matrix_world.translation for n, C in on.items() if in_frame(C["head"].matrix_world.translation)[0]]
    if vis:
        subj = min((p - cp).length for p in vis) - 0.8
        fr = cam.data.view_frame(scene=sc); fr = [M @ p for p in fr]          # tr, br, bl, tl
        tr, br, bl, tl = fr; cnt = {}; tot = 0
        for i in range(7):
            for j in range(11):
                u = (i + 0.5) / 7; v = (j + 0.5) / 11
                p = tl + (tr - tl) * u + (bl - tl) * v; d = (p - cp).normalized(); tot += 1
                hit, loc, nrm, idx, ob, mm = sc.ray_cast(dg, cp, d, distance=subj)
                if not hit or ob.name in own_all: continue
                if nrm.z > 0.8 and v > 0.6: continue                         # floor/table top at the bottom edge
                cnt[ob.name] = cnt.get(ob.name, 0) + 1
        if cnt and sum(cnt.values()) / tot > CLUTTER:
            P.append(("CLUTTER", "-", f"{max(cnt, key=cnt.get)} {100 * sum(cnt.values()) // tot}%"))
    return out


frames = []
for k, a, b, lab in MY:
    for f in range(a, b + 1, STEP):
        if RANGE and not (RANGE[0] <= f <= RANGE[1]): continue
        frames.append((k, lab, f))
    if not RANGE or RANGE[0] <= b <= RANGE[1]: frames.append((k, lab, b))
os.makedirs(os.path.join(EPD, "qa"), exist_ok=True)
recs = []
for k, lab, f in frames:
    r = frame(f); r["k"] = k; r["lab"] = lab; recs.append(r)
json.dump(recs, open(os.path.join(EPD, "qa", f"geo_{TAG}{LOC}.json"), "w"), indent=0)
# group: (shot, kind, who, what) -> frames
groups = {}
for r in recs:
    for kind, who, what in r["probs"]:
        key_what = what.split(":")[0] if kind in ("CLIP", "CONTACT") else (what.split(" ")[0] if kind in ("CLUTTER", "HIDDEN") else "")
        groups.setdefault((r["k"], kind, who, key_what), []).append((r["f"], what))
SEV = ["CAM_IN", "CAM_NEAR", "HIDDEN", "HEADCUT", "CLIP", "CLUTTER", "BACK", "FLOAT", "SUNK", "MINOR", "CONTACT"]
# <ep>/qa/geo_ok.txt: accepted (intended) items, one per line: "<shot> <KIND> <who|-> [what]" e.g. "169 BACK hero" or "* CLUTTER - CE_Bar"
OK = []
okp = os.path.join(EPD, "qa", "geo_ok.txt")
if os.path.exists(okp):
    for ln in open(okp):
        ln = ln.split("#")[0].split()
        if len(ln) >= 3: OK.append(ln)
def accepted(k, kind, who, what):
    for o in OK:
        if (o[0] in ("*", str(k))) and o[1] == kind and o[2] in ("*", who) and (len(o) < 4 or what.startswith(o[3])): return True
    return False
lines = []; acc = 0
nshot = {k: sum(1 for r in recs if r["k"] == k) for k, *_ in MY}
for (k, kind, who, what), fs in sorted(groups.items(), key=lambda kv: (SEV.index(kv[0][1]) if kv[0][1] in SEV else 99, kv[0][0])):
    if accepted(k, kind, who, what): acc += 1; continue
    share = len(fs) / max(1, nshot[k])
    lab = next(l for kk, a, b, l in MY if kk == k)
    lines.append(f"{kind:8s} shot {k:3d} {lab:14s} {who:10s} {what:28s} frames {fs[0][0]}-{fs[-1][0]} ({len(fs)}/{nshot[k]}, {100 * share:.0f}%) e.g. {fs[0][1]}")
main = sum(1 for l in lines if not l.startswith(("MINOR", "CONTACT")))
txt = (f"QA_GEO {LOC}: {len(recs)} frames checked (every {STEP}), {main} problem groups to look at "
       f"(+{len(lines) - main} MINOR/CONTACT, {acc} accepted in geo_ok.txt)\n" + "\n".join(lines) + "\n")
open(os.path.join(EPD, "qa", f"geo_{TAG}{LOC}.txt"), "w").write(txt); print(txt); print("QA_GEO_DONE")
