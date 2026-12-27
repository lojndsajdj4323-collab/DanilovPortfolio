# Runs one Blender job for V211 with the studio env:  run.py <out_dir> <loc> <res> <spp> <mode> [log]
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "qa"))
import seg
E = seg.ep_dir("V218"); a = sys.argv[1:]
out = a[0] if os.path.isabs(a[0]) else os.path.join(E, a[0])
log = a[5] if len(a) > 5 else os.path.join(E, f"log_{a[1]}_{a[4].split(':')[0] or 'render'}.txt")
seg.blender(E, [out] + a[1:5], log); print("LOG", log)
