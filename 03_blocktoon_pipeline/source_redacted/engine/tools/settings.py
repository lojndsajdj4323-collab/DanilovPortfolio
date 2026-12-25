# settings.py — all product paths and keys. The buyer's settings live in my/.env (template: engine/env.example).
# engine/ is replaced whole by an update, my/ is never touched. Nothing here may write into engine/ except the regenerable cache.
# An environment variable beats a line in my/.env. Standard library only: runs in system Python and inside Blender.
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # engine/
PRODUCT = os.path.dirname(ROOT)                                         # folder with engine/ and my/
MY_DIR = os.environ.get("STUDIO_MY") or os.path.join(PRODUCT, "my")
ENV_FILE = os.path.join(MY_DIR, ".env")


def _read_env():
    values = {}
    if not os.path.exists(ENV_FILE):
        return values
    with open(ENV_FILE, encoding="utf-8-sig") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            values[key.strip()] = val.strip().strip('"').strip("'")
    return values


_ENV = _read_env()


def get(name, default=None):
    """Setting value; an empty string counts as not set."""
    return os.environ.get(name) or _ENV.get(name) or default


def require(name):
    """Value of a required setting or a clear error. The value itself never reaches the message."""
    val = get(name)
    if not val:
        raise SystemExit(f"Setting {name} is missing. Run /start to finish setup (it is stored in {ENV_FILE}).")
    return val


def ffmpeg(name="ffmpeg"):
    """Full path of ffmpeg (or ffprobe). Always pass this to subprocess, never the bare name: Windows looks a bare name up in the
    PATH of the calling process, not in the env= given to the child, so on a PC where ffmpeg lives only in FFMPEG_DIR it is not found."""
    d = get("FFMPEG_DIR")
    if d and os.path.isfile(os.path.join(d, name + ".exe")):
        return os.path.join(d, name + ".exe")
    import shutil
    return shutil.which(name) or name


# regenerated faces and textures: belong to the engine version, so they stay in engine/ and go away with an update
CACHE_DIR = get("CACHE_DIR", os.path.join(ROOT, ".cache"))
TEX_DIR = os.path.join(CACHE_DIR, "tex")
_LA = os.environ.get("LOCALAPPDATA", ROOT)                             # the studio was called Talerig before 0.1.2: reuse programs it already downloaded
TOOLS_DIR = get("TOOLS_DIR", os.path.join(_LA, "Talerig", "tools") if os.path.isdir(os.path.join(_LA, "Talerig", "tools")) and not os.path.isdir(os.path.join(_LA, "Blocktoon", "tools")) else os.path.join(_LA, "Blocktoon", "tools"))
# the picture: "rich" (the default) has materials, light and bold faces (tools/look.py); LOOK=classic in my/.env brings back the old plain picture.
LOOK = get("LOOK", "rich")
FACES_DIR = os.path.join(CACHE_DIR, "faces_rich" if LOOK == "rich" else "faces")

# everything that belongs to the buyer
EPISODES_DIR = get("EPISODES_DIR", os.path.join(MY_DIR, "episodes"))   # one video takes 11–16 GB at final quality
HEROES_DIR = os.path.join(MY_DIR, "heroes")
CURRENT_HERO = os.path.join(HEROES_DIR, "current.json")
VOICE_DIR = os.path.join(MY_DIR, "voice")
SFX_DIR = get("SFX_DIR", os.path.join(MY_DIR, "sounds"))
MUSIC_DIR = get("MUSIC_DIR", os.path.join(MY_DIR, "music"))
STATE_FILE = os.path.join(MY_DIR, "state.json")
USAGE_FILE = os.path.join(MY_DIR, "usage.jsonl")

FONTS_DIR = get("FONTS_DIR", os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts"))
FONT_FILE = get("FONT_FILE", "ariblk.ttf")                   # file in FONTS_DIR, the font itself is not shipped
CAPTION_FONT = get("CAPTION_FONT", "Arial Black")            # system font name for captions

# Credits one video may use before the buyer has to raise the limit in the local window. Read only from my/.env, never from the environment,
# so a command line cannot lift it. Worst ordinary first video: voice 3,700, 16 new sounds 320, 2 one-minute themes 1,800 = about 5,800.
CREDIT_CAP_PER_VIDEO = int(_ENV.get("CREDIT_CAP_PER_VIDEO") or 10000)

# ElevenLabs. Models are settings so a provider change needs one line, not a code change
EL_API = get("ELEVENLABS_API_BASE", "https://api.elevenlabs.io").rstrip("/")
VOICE_MODEL = get("ELEVENLABS_MODEL", "eleven_v3")
SFX_MODEL = get("ELEVENLABS_SFX_MODEL", "eleven_text_to_sound_v3")
MUSIC_MODEL = get("ELEVENLABS_MUSIC_MODEL", "music_v2_5")
