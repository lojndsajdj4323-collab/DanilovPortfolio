# cut the fixed shots out of the rebuilt draft: one clip per shot (with sound) + one reel of all of them
import json, subprocess, sys, os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = os.path.join(H, sys.argv[1]); S = [int(x) for x in sys.argv[2].split(",")]
P = json.load(open(os.path.join(H, "plan.json"))); T = [p["t"] for p in P] + [121.07]
out = os.path.join(H, "fix_clips"); os.makedirs(out, exist_ok=True); lst = []
for k in S:
    a, b = max(0, T[k] - 0.3), T[k + 1] + 0.3
    f = os.path.join(out, f"shot{k:02d}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.2f}", "-i", src, "-t", f"{b - a:.2f}", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", f], check=True)
    lst.append(f)
open(os.path.join(out, "list.txt"), "w").write("".join(f"file '{f}'\n" for f in lst))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(out, "list.txt"), "-c", "copy", os.path.join(H, "V218_fixes_reel.mp4")], check=True)
print("clips", len(lst))
