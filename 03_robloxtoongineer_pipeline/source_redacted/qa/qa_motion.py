# Motion QA (V218 review 2026-12-07: teleports for a frame, gliding, people vanishing mid-shot, elevator lifts).
# No render. Runs on the <EP>_<loc>.blend saved by every run:
#   blender -b <ep>/<EP>_<loc>.blend -P my/qa/qa_motion.py -- <ep_dir> <loc> [k,k,...]
# Per shot, per character on stage, frame by frame:
#   JUMP   root moves > JUMP_U units between two consecutive frames (a teleport / a 1-frame pop)
#   SPIN   root turns > SPIN_D degrees between two frames
#   GONE   on stage at the shot start, parked (scale ~0 / far) for a few frames, then back (vanishes for a moment)
#   SLIDE  root moves > SLIDE_U per frame while both feet stay still relative to the root (gliding: no walk cycle)
#   LEFT   on stage at the end of the previous shot, near this shot's camera, but parked for the whole shot (vanished across the cut;
#          V218 review 2: the cop, the chief and the diving villain disappeared on a cut — a frozen body got no key in the next shot)
# Writes <ep>/qa/motion_<loc>.txt
import bpy, json, os, sys, math
from mathutils import Vector as V

argv = sys.argv[sys.argv.index("--") + 1:]
EPD, LOC = argv[0], argv[1]
ONLY = {int(x) for x in argv[2].split(",")} if len(argv) > 2 and argv[2] else None
JUMP_U, SPIN_D, SLIDE_U = 1.2, 45.0, 0.25
sc = bpy.context.scene
SHOTS = json.load(open(os.path.join(EPD, "shots.json")))


def who_of(r):
    head = next((c for c in r.children_recursive if c.type == "MESH" and c.name.split(".")[0] == "Head"), None)
    if head:
        for ms in head.material_slots:
            if not ms.material or not ms.material.node_tree: continue
            for nd in ms.material.node_tree.nodes:
                im = getattr(nd, "image", None)
                if im and im.filepath:
                    p = im.filepath.replace("\\", "/").split("/")
                    for key in ("faces", "faces_pack"):
                        if key in p and p.index(key) + 1 < len(p) - 1: return p[p.index(key) + 1]
    return r.name


ROOTS = [o for o in bpy.data.objects if o.type == "EMPTY" and o.name.split(".")[0] == "Char" and o.parent is None]
NAMES = {r.name: who_of(r) for r in ROOTS}


def staged(r):
    p = r.matrix_world.translation; s = r.matrix_world.to_scale()
    return not (p.y > 1000 or p.z < -100 or s.z < 0.05)


def feet(r):
    out = []
    for c in r.children_recursive:
        if c.name.split(".")[0] in ("LegL_lo_ref", "LegR_lo_ref", "KneeL", "KneeR"): out.append(c)
    return out[:2]


lines = []; last_on = {}
for k, (a, b, lab, loc) in enumerate(SHOTS):
    if loc != LOC or (ONLY and k not in ONLY): continue
    if k > 0 and SHOTS[k - 1][3] == LOC and not (ONLY and k - 1 not in ONLY or ONLY is None and False):
        pa = SHOTS[k - 1][1]; sc.frame_set(pa); endpos = {r.name: r.matrix_world.translation.copy() for r in ROOTS if staged(r)}
        seen = {r.name: False for r in ROOTS}
        for f in range(a, b + 1, 3):
            sc.frame_set(f)
            for r in ROOTS:
                if staged(r): seen[r.name] = True
        sc.frame_set(a); cam = sc.camera.matrix_world.translation.copy() if sc.camera else None
        for rn, p0 in endpos.items():
            if not seen[rn] and cam is not None and (p0 - cam).length < 45:
                lines.append(f"shot {k:2d} [{a}-{b}] LEFT  {NAMES[rn]:12s} was on stage at the cut ({round((p0 - cam).length)} from the camera), parked all shot")
    prev = {}; on0 = {}; probs = {}
    for f in range(a, b + 1):
        sc.frame_set(f)
        for r in ROOTS:
            st = staged(r); p = r.matrix_world.translation.copy(); q = r.matrix_world.to_quaternion()
            if f == a: on0[r.name] = st
            if r.name in prev:
                st0, p0, q0, fp0 = prev[r.name]
                key = NAMES[r.name]
                if st and st0:
                    d = (p - p0).length
                    if d > JUMP_U: probs.setdefault((key, "JUMP"), []).append((f, round(d, 2)))
                    ang = math.degrees(q0.rotation_difference(q).angle)
                    if ang > SPIN_D: probs.setdefault((key, "SPIN"), []).append((f, round(ang)))
                    fp = [x.matrix_world.translation.copy() for x in feet(r)]
                    if fp and fp0 and d > SLIDE_U:
                        rel = max(((fp[i] - p) - (fp0[i] - p0)).length for i in range(min(len(fp), len(fp0))))
                        if rel < 0.02: probs.setdefault((key, "SLIDE"), []).append((f, round(d, 2)))
                if on0.get(r.name) and st0 and not st and f < b - 2: probs.setdefault((key, "GONE"), []).append((f, 0))
            prev[r.name] = (st, p, q, [x.matrix_world.translation.copy() for x in feet(r)])
    for (who, kind), ev in sorted(probs.items()):
        if kind == "SLIDE" and len(ev) < 4: continue
        lines.append(f"shot {k:2d} [{a}-{b}] {kind:5s} {who:12s} n={len(ev):3d} first={ev[:4]}")
os.makedirs(os.path.join(EPD, "qa"), exist_ok=True)
txt = "\n".join(lines) or "no motion problems"
open(os.path.join(EPD, "qa", f"motion_{LOC}.txt"), "w").write(txt); print(txt); print("QA_MOTION_DONE")
