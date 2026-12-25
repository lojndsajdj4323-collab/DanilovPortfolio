# V218 9:16: the engine's final step makes final/<EP>_4k.mp4 at 2160x3840 (9:16) from the 1080x1920 film.
# Run after FINAL_DONE (from the episode folder):  python -X utf8 src/make_4k.py   -> overwrites final/V218_4k.mp4 at 2160x3840.
import os, sys, subprocess
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.environ.get("STUDIO_ROOT", os.path.join(H, "..", "..", "..", "engine")), "tools"))
import settings
ff = settings.ffmpeg(); src = os.path.join(H, "final", "V218.mp4"); out = os.path.join(H, "final", "V218_4k.mp4")
subprocess.run([ff, "-nostdin", "-v", "error", "-y", "-i", src, "-vf", "scale=2160:3840:flags=lanczos", "-c:v", "libx264", "-crf", "16",
                "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "copy", out], check=True)
print("4k 9:16 ->", out)
