# animate.py = a_head + a_help (V211 helpers) + a_home + a_town + a_tail
import os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = "".join(open(os.path.join(H, p)).read() + "\n" for p in ("a_head.py", "a_help.py", "a_cam.py", "a_fx.py", "a_defs.py", "a_town.py", "a_home.py", "a_park.py", "a_ref.py", "a_ref2.py", "a_ref3.py", "a_tail.py"))
open(os.path.join(H, "animate.py"), "w").write(out); print("animate.py", out.count("\n"), "lines")
