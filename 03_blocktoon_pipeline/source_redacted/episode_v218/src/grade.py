# Prints the look-R ffmpeg grade from looks.py (without importing bpy).
import ast, os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
t = ast.parse(open(os.path.join(H, "looks.py")).read())
for n in t.body:
    if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "GRADES":
        d = n.value; k = [ast.literal_eval(x) for x in d.keys].index("R_roblox"); print(ast.literal_eval(d.values[k]))
