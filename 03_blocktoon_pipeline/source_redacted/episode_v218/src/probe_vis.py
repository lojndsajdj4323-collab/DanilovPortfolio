# which shots see an object group (name prefix) in the camera: frames a, mid, b
import bpy, sys, json, os
from bpy_extras.object_utils import world_to_camera_view as w2c
a_ = sys.argv[sys.argv.index("--") + 1:]; EPD, pref = a_[0], a_[1:]
sc = bpy.context.scene; S = json.load(open(os.path.join(EPD, "shots.json")))
objs = [o for o in bpy.data.objects if o.type == "MESH" and any(o.name.startswith(p) for p in pref)]
hit = []
for k, (a, b, lab, loc) in enumerate(S):
    vis = False
    for f in (a, (a + b) // 2, b):
        sc.frame_set(f); cam = sc.camera
        for o in objs:
            if o.hide_render or o.matrix_world.to_scale().length < 0.05: continue
            for c in [o.matrix_world @ __import__("mathutils").Vector(v) for v in o.bound_box]:
                p = w2c(sc, cam, c)
                if 0 <= p.x <= 1 and 0 <= p.y <= 1 and 0 < p.z < 150: vis = True; break
            if vis: break
        if vis: break
    if vis: hit.append(k)
print("VIS", ",".join(map(str, hit)))
