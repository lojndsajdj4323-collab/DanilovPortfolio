# Run one location of an episode: my/.venv/bin/python my/qa/run_loc.py <EP> <loc> <mode> [res] [spp] [outdir]  (uses seg.py's env)
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seg
E = seg.ep_dir(sys.argv[1]); loc, mode = sys.argv[2], sys.argv[3]
res = sys.argv[4] if len(sys.argv) > 4 else "35"; spp = sys.argv[5] if len(sys.argv) > 5 else "8"
out = sys.argv[6] if len(sys.argv) > 6 else os.path.join(E, "draft")
t = seg.blender(E, [out, loc, res, spp, mode], os.path.join(E, f"logR_{loc}_{mode.split(':')[0]}.txt"))
print("\n".join(l for l in t.splitlines() if l.startswith(("[", "JAM", "MANUAL", "HOOK_DONE")))[-3000:])
