# studio.py — the one command line the master uses. Always called as: engine/studio <command> ...
# Spending is guarded here, not in the chat: every command that costs credits or hours opens a local window (confirm_window.py) and does nothing without Yes.
# A credit ceiling per video is enforced here too, and voice-gen / final refuse to run when the approved text changed or the voice is a stub.
# The ElevenLabs key lives encrypted in keystore.py. No command prints it.
import datetime, glob, hashlib, json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import settings, keystore

keystore.install_scrub()
ENGINE, MY = settings.ROOT, settings.MY_DIR
CAPS_FILE = os.path.join(MY, "caps.json")
SFX_CREDITS, MUSIC_CREDITS_PER_MIN, CONFIRM_LIMIT_S = 20, 900, 300   # a sound measured about 14 credits on the Free plan; the paid plan is checked before release
MEDIA = {".png", ".jpg", ".jpeg", ".mp4", ".mov", ".webm", ".mp3", ".wav", ".ogg", ".m4a"}
AUDIO = {".mp3", ".wav", ".ogg", ".flac", ".m4a"}
PHASES = {
    "new": "Nothing has started. Run the setup check, then ask the two profile questions.",
    "setup_hero": "Profile is saved. Roll 6 heroes, let the buyer pick one and name it.",
    "idea": "The hero is set. Offer story ideas for the next video (/new-video).",
    "rule_brief": "An idea is picked. Write the one-paragraph rule brief and get a yes.",
    "script": "The brief is approved. Write the script and get it approved word by word.",
    "setup_key": "The script is approved and no key is saved yet. Open the local key window with `engine/studio key`.",
    "setup_voice": "The script is approved and the key is saved. Help the buyer pick a voice by ear.",
    "voice": "The script is approved, the key and voice are set. Run voice-gen: it shows its own confirmation window.",
    "staging": "The voice is done. Build the scene, run dry, then start the draft.",
    "draft_rendering": "A draft is rendering in the background.",
    "draft_review": "A draft is ready and has ALREADY passed your checks. Show it as it is: do not check, sheet or re-render it again. Collect changes in plain words (/revise).",
    "final_rendering": "The final render is running in the background.",
    "done": "The video is finished. Give the title and pinned comment, then offer the next video.",
}


def die(msg, code=2):
    print(msg); sys.exit(code)


def now():
    return datetime.datetime.now().isoformat(timespec="seconds")


def in_claude_app():
    """True when the master runs in the Claude desktop app: there a picture or video opens beside the chat, never in another program."""
    return os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "claude-desktop"


def open_file(path):
    """Opens a picture or video in Windows' own player, only for the text-window studio. Returns True if it opened something."""
    if os.environ.get("STUDIO_NO_OPEN") or in_claude_app():            # STUDIO_NO_OPEN: set only by automated tests
        return False
    os.startfile(path); return True


def show_hint(path):
    rel = os.path.relpath(path, settings.PRODUCT).replace("\\", "/")
    if in_claude_app():
        return f"In the Claude app: open {rel} beside the chat (file pane), and also give it as a link: [..]({rel})"
    return f"Opened {os.path.basename(path)} in the default app. Path: {rel}"


def timeline(event, **kw):
    """Times of the master's start, every phase and every background job, for measuring. One JSON line each, in the episode folder once there is one."""
    st = load_state(); ep = st.get("episode"); d = os.path.join(settings.EPISODES_DIR, ep) if ep else None
    p = os.path.join(d, "timeline.jsonl") if d and os.path.isdir(d) else os.path.join(MY, "timeline.jsonl")
    try:
        with open(p, "a", encoding="utf8") as fh:
            fh.write(json.dumps(dict(time=now(), event=event, phase=st.get("phase"), **kw), ensure_ascii=False) + "\n")
    except OSError:
        pass


# ------------------------------------------------------------------ my/ folder, settings, state
def init_my():
    for d in (MY, settings.HEROES_DIR, settings.VOICE_DIR, settings.SFX_DIR, settings.MUSIC_DIR, settings.EPISODES_DIR):
        os.makedirs(d, exist_ok=True)
    if not os.path.exists(settings.ENV_FILE):
        shutil.copyfile(os.path.join(ENGINE, "env.example"), settings.ENV_FILE)
    keystore.migrate_plain()
    if not os.path.exists(settings.STATE_FILE):
        save_state({"phase": "new", "profile": {}, "voice": None, "hero": None, "episode": None, "draft": 0})


def set_env(key, value):
    os.makedirs(MY, exist_ok=True)
    lines = open(settings.ENV_FILE, encoding="utf-8-sig").read().splitlines() if os.path.exists(settings.ENV_FILE) else []
    out, seen = [], False
    for ln in lines:
        if ln.strip().startswith(key + "="):
            out.append(f"{key}={value}"); seen = True
        else:
            out.append(ln)
    if not seen:
        out.append(f"{key}={value}")
    tmp = settings.ENV_FILE + ".tmp"
    with open(tmp, "w", encoding="utf8", newline="\n") as fh:
        fh.write("\n".join(out) + "\n")
    os.replace(tmp, settings.ENV_FILE)
    settings._ENV[key] = value


def load_state():
    if os.path.exists(settings.STATE_FILE):
        with open(settings.STATE_FILE, encoding="utf8") as fh:
            return json.load(fh)
    return {"phase": "new", "profile": {}, "voice": None, "hero": None, "episode": None, "draft": 0}


def save_state(st):
    old = load_state().get("phase") if os.path.exists(settings.STATE_FILE) else None
    st["updated"] = now(); os.makedirs(MY, exist_ok=True); tmp = settings.STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf8") as fh:
        json.dump(st, fh, indent=1, ensure_ascii=False)
    os.replace(tmp, settings.STATE_FILE)
    if st.get("phase") != old:
        timeline("phase", previous=old)


def set_path(st, dotted, value):
    node = st; parts = dotted.split(".")
    for p in parts[:-1]:
        node = node.setdefault(p, {})
    node[parts[-1]] = value


def child_env():
    env = dict(os.environ); env["STUDIO_ROOT"] = ENGINE; env["PYTHONUTF8"] = "1"
    ff = settings.get("FFMPEG_DIR")
    if ff:
        env["PATH"] = ff + os.pathsep + env.get("PATH", "")
    return env


def episode(name=None):
    name = name or load_state().get("episode")
    if not name or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", name):
        die("No episode. Start one with: engine/studio new <short-slug>")
    path = os.path.join(settings.EPISODES_DIR, name)
    if not os.path.isdir(path):
        die(f"No such episode: {name}")
    return name, path


def log_usage(ep, what, credits, measured=None):
    """credits counts toward the ceiling; measured is the balance change the API reported, kept to learn how it bills."""
    with open(settings.USAGE_FILE, "a", encoding="utf8") as fh:
        fh.write(json.dumps({"time": now(), "episode": ep, "what": what, "credits": credits, "measured": measured}) + "\n")


# ------------------------------------------------------------------ spending: the buyer's Yes in a local window, and a ceiling per video
def video_spent(ep):
    total = 0
    if os.path.exists(settings.USAGE_FILE):
        with open(settings.USAGE_FILE, encoding="utf8") as fh:
            for line in fh:
                r = json.loads(line)
                if r.get("episode") == ep:
                    total += r.get("credits") or 0
    return total


def video_cap(ep):
    caps = json.load(open(CAPS_FILE, encoding="utf8")) if os.path.exists(CAPS_FILE) else {}
    return max(settings.CREDIT_CAP_PER_VIDEO, caps.get(ep or "-", 0))


def ask_window(what, cost, note=""):
    """True only when the Yes button was pressed in the local window. No answer in time counts as No."""
    proc = subprocess.Popen([sys.executable, "-X", "utf8", os.path.join(HERE, "confirm_window.py"), json.dumps({"what": what, "cost": cost, "note": note})],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, text=True, env=child_env(), cwd=ENGINE)
    try:
        out, _ = proc.communicate(timeout=CONFIRM_LIMIT_S)
    except subprocess.TimeoutExpired:
        proc.kill(); proc.communicate(); return False
    return out.strip() == "YES"


def not_confirmed(what):
    print(f"NOT CONFIRMED: the buyer did not press Yes, so {what} did not happen. No credits or time were spent. Ask calmly what they want next.")


def spend_gate(ep, what, credits, left):
    """Stops on no money, shows the ceiling, and gets the buyer's Yes. Returns True when spending may go ahead."""
    if credits > left:
        print(f"NOT ENOUGH CREDITS: this needs about {credits} and {left} are left. Nothing was generated."); return False
    spent, cap = video_spent(ep), video_cap(ep); note = ""; over = spent + credits > cap
    if over:
        note = f"This goes over your limit of {cap:,} credits for one video ({spent:,} already used). Yes raises the limit for this video only."
    if not ask_window(what, f"Cost: about {credits:,} credits. You have {left:,} left.", note):
        not_confirmed(what.lower().rstrip(".")); return False
    if over:
        caps = json.load(open(CAPS_FILE, encoding="utf8")) if os.path.exists(CAPS_FILE) else {}
        caps[ep or "-"] = spent + credits
        with open(CAPS_FILE, "w", encoding="utf8") as fh:
            json.dump(caps, fh)
    return True


# ------------------------------------------------------------------ setup check
def find_blender():
    cand = [settings.get("BLENDER_EXE")] + sorted(glob.glob(os.path.join(settings.TOOLS_DIR, "blender-*", "blender.exe")), reverse=True)
    if os.environ.get("STUDIO_NO_SYSTEM_TOOLS"):                # set only by automated tests
        return next((c for c in cand if c and os.path.exists(c)), None)
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramW6432"), os.environ.get("LOCALAPPDATA")):
        if base:
            cand += sorted(glob.glob(os.path.join(base, "Blender Foundation", "Blender*", "blender.exe")), reverse=True)
    cand.append(shutil.which("blender"))
    return next((c for c in cand if c and os.path.exists(c)), None)


def find_bash():
    cand = [settings.get("BASH_EXE")]
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramW6432"), os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")):
        if base:
            cand.append(os.path.join(base, "Git", "bin", "bash.exe"))
    git = shutil.which("git")
    if git:
        cand.append(os.path.join(os.path.dirname(os.path.dirname(git)), "bin", "bash.exe"))
    by_path = shutil.which("bash")
    if by_path and "system32" not in by_path.lower():          # System32\bash.exe is WSL, it cannot run the pipeline
        cand.append(by_path)
    return next((c for c in cand if c and os.path.exists(c)), None)


def find_ffmpeg():
    saved = settings.get("FFMPEG_DIR")
    cand = [os.path.join(saved, "ffmpeg.exe")] if saved else []
    cand += sorted(glob.glob(os.path.join(settings.TOOLS_DIR, "*", "bin", "ffmpeg.exe")), reverse=True)
    if os.environ.get("STUDIO_NO_SYSTEM_TOOLS"):                # set only by automated tests
        return next((c for c in cand if c and os.path.exists(c)), None)
    cand += [shutil.which("ffmpeg"), os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Links", "ffmpeg.exe")]
    cand += glob.glob(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Packages", "*FFmpeg*", "*", "bin", "ffmpeg.exe"))
    return next((c for c in cand if c and os.path.exists(c)), None)


def run_text(args, timeout=30):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout, errors="replace").stdout.strip()
    except Exception:
        return ""


def cmd_check(args):
    init_my(); rows = []; fail = False

    def row(ok, what, fix=""):
        nonlocal fail
        fail = fail or ok == "FAIL"
        rows.append(f"{ok:4} {what}" + (f"\n     FIX: {fix}" if fix and ok != "OK" else ""))

    v = sys.version_info
    row("OK" if v[:2] >= (3, 10) else "FAIL", f"Python {v[0]}.{v[1]}.{v[2]}", "Install Python 3.12 from python.org.")
    set_env("PYTHON_EXE", sys.executable.replace("\\", "/"))
    for mod, pip in (("numpy", "numpy"), ("PIL", "Pillow")):
        try:
            __import__(mod); row("OK", f"Python package {pip}")
        except ImportError:
            row("FAIL", f"Python package {pip} is missing", "Run engine/studio setup.")
    try:
        import tkinter  # noqa: F401
        row("OK", "Key window support (tkinter)")
    except ImportError:
        row("FAIL", "Key window support (tkinter) is missing", "Reinstall Python from python.org with tcl/tk enabled.")
    b = find_blender()
    if b:
        set_env("BLENDER_EXE", b.replace("\\", "/")); ver = (run_text([b, "--version"], 60).splitlines() or ["?"])[0]
        row("OK" if "5.2" in ver else "WARN", ver, "The engine is tested on Blender 5.2. Other versions may render differently.")
    else:
        row("FAIL", "Blender not found", "Run engine/studio setup.")
    sh = find_bash()
    if sh:
        set_env("BASH_EXE", sh.replace("\\", "/")); row("OK", "Git Bash")
    else:
        row("FAIL", "Git Bash not found", "Run Install.bat again, or install Git from git-scm.com.")
    ff = find_ffmpeg()
    if ff:
        set_env("FFMPEG_DIR", os.path.dirname(ff).replace("\\", "/")); row("OK", (run_text([ff, "-version"]).splitlines() or ["ffmpeg"])[0][:40])
    else:
        row("FAIL", "FFmpeg not found", "Run engine/studio setup.")
    font = os.path.join(settings.FONTS_DIR, settings.FONT_FILE)
    row("OK" if os.path.exists(font) else "WARN", f"Font {settings.FONT_FILE}", "Captions will use a fallback font.")
    gpu = run_text(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"])
    if not gpu:
        gpu = run_text(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController).Name"]).replace("\n", ", ")
    row("OK" if "NVIDIA" in gpu.upper() or "RTX" in gpu.upper() else "WARN", f"Graphics card: {gpu or 'unknown'}",
        "Rendering on this card may be much slower than our measurements (RTX 2060 6 GB).")
    os.makedirs(settings.EPISODES_DIR, exist_ok=True); free = shutil.disk_usage(settings.EPISODES_DIR).free / 2 ** 30
    row("FAIL" if free < 5 else "WARN" if free < 20 else "OK", f"Free disk space: {free:.0f} GB", "One finished video takes 11–16 GB while you work on it. Free up space.")
    print("\n".join(rows))
    print("ElevenLabs key: " + {"ok": "saved", "none": "not set yet", "unreadable": "saved on another PC, enter it again"}[keystore.state()])
    print("RESULT: " + ("NOT READY" if fail else "READY"))
    sys.exit(1 if fail else 0)


# ------------------------------------------------------------------ first-time downloads
def setup_state():
    import setup_tools as T
    if not os.path.exists(T.STATE):
        return None
    with open(T.STATE, encoding="utf8") as fh:
        st = json.load(fh)
    if st.get("status") == "running" and not pid_alive(st.get("pid", 0)):
        st["status"] = "interrupted"
    return st


def cmd_setup(args):
    """Starts the background downloads. Safe to run again: it continues where it stopped and fetches only what is missing."""
    init_my(); import setup_tools as T
    st = setup_state()
    if st and st["status"] == "running":
        print("SETUP RUNNING: " + T.describe(st)); return
    todo = T.missing()
    if not todo:
        print("SETUP DONE: nothing to download."); return
    flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    kw = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, env=child_env(), cwd=ENGINE); a = [sys.executable, "-X", "utf8", os.path.join(HERE, "setup_tools.py")]
    with open(T.STATE, "w", encoding="utf8") as fh:
        json.dump(dict(status="running", step="Starting", done=0, total=0, pid=os.getpid()), fh)
    try:
        subprocess.Popen(a, creationflags=flags | subprocess.CREATE_BREAKAWAY_FROM_JOB, **kw)
    except OSError:                                                   # the host job forbids breakaway
        subprocess.Popen(a, creationflags=flags, **kw)
    print("SETUP STARTED: " + ", ".join(todo) + ". A small window on this PC shows the progress. It keeps going if this chat closes.")


def cmd_setup_wait(args):
    """Waits up to N seconds, then prints one progress line. Ends with SETUP DONE, SETUP FAILED or SETUP STOPPED."""
    import setup_tools as T
    end = time.time() + int(args[0] if args else 170)
    while True:
        st = setup_state()
        if not st:
            die("SETUP STOPPED: not started yet. Run engine/studio setup.", 0)
        if st["status"] == "done":
            print("SETUP DONE"); return
        if st["status"] == "failed":
            print(f"SETUP FAILED: {st.get('error', '')}\nWHAT THE BUYER CAN DO: {st.get('manual', '')}\nRunning engine/studio setup again continues the download."); return
        if st["status"] == "interrupted":
            print("SETUP STOPPED: the download was interrupted. Run engine/studio setup, it continues where it stopped."); return
        if time.time() >= end:
            print("PROGRESS: " + T.describe(st)); return
        time.sleep(2)


# ------------------------------------------------------------------ state
def cmd_state(args):
    init_my()
    if not args or args[0] == "show":
        print(json.dumps(load_state(), indent=1, ensure_ascii=False)); return
    if args[0] != "set":
        die("usage: engine/studio state show | set key=value [key=value ...]")
    st = load_state()
    for pair in args[1:]:
        k, _, v = pair.partition("=")
        try:
            v = json.loads(v)
        except ValueError:
            pass
        if k == "phase" and v not in PHASES:
            die(f"Unknown phase: {v}. Known: {', '.join(PHASES)}")
        set_path(st, k, v)
    save_state(st); print("state saved")


def status_lines():
    st = load_state(); phase = st.get("phase", "new"); out = [f"phase: {phase}"]
    if st.get("profile"):
        out.append("profile: " + json.dumps(st["profile"], ensure_ascii=False))
    if st.get("voice"):
        out.append(f"voice: {st['voice'].get('name')}")
    if st.get("hero"):
        out.append(f"hero: {st['hero']}")
    if st.get("episode"):
        out.append(f"episode: {st['episode']} (draft {st.get('draft', 0)})")
        path = os.path.join(settings.EPISODES_DIR, st["episode"])
        if os.path.isdir(path):
            job = job_status(path)
            if job:
                out.append("background job: " + job_line(job, path))
    if st.get("note"):
        out.append("note: " + str(st["note"]))
    nxt = PHASES.get(phase, ""); job = None
    if st.get("episode") and os.path.isdir(os.path.join(settings.EPISODES_DIR, st["episode"])):
        job = job_status(os.path.join(settings.EPISODES_DIR, st["episode"]))
    if phase in ("draft_rendering", "final_rendering") and job and job["status"] != "running":
        nxt = {"done": f"The {job['kind']} finished. Run the checks in engine/rules/QC.md, then show it to the buyer.",
               "failed": f"The {job['kind']} failed. Read the log with `engine/studio job {st['episode']} log`, fix it, and start again.",
               "interrupted": f"The {job['kind']} stopped, probably because the PC restarted. Offer to start it again."}[job["status"]]
    out.append("next: " + nxt)
    return out


def cmd_status(args):
    init_my(); print("\n".join(status_lines()))


def cmd_hook(args):
    try:
        info = json.load(sys.stdin)
    except Exception:
        info = {}
    text = "Blocktoon state, from my/state.json. This is the source of truth, not your memory.\n" + "\n".join(status_lines())
    text += f"\nSession source: {info.get('source', 'startup')}."
    timeline("master_start", source=info.get("source", "startup"), app="claude-app" if in_claude_app() else "terminal")
    text += "\nIf the buyer opened the chat without a command, greet them in one sentence and offer to continue from this point."
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}))


# ------------------------------------------------------------------ background jobs: they outlive the chat window
def pid_alive(pid):
    import ctypes
    k = ctypes.windll.kernel32; h = k.OpenProcess(0x1000, False, int(pid))
    if not h:
        return False
    code = ctypes.c_ulong(); k.GetExitCodeProcess(h, ctypes.byref(code)); k.CloseHandle(h)
    return code.value == 259


def job_status(path):
    p = os.path.join(path, "job.json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf8") as fh:
        job = json.load(fh)
    if job.get("status") == "running" and not pid_alive(job.get("pid", 0)):
        job["status"] = "interrupted"
    return job


def job_progress(job, path):
    frames = job.get("frames_dir"); shots = os.path.join(path, "shots.json")
    if not frames or not os.path.exists(shots) or not os.path.isdir(os.path.join(path, frames)):
        return ""
    with open(shots, encoding="utf8") as fh:
        total = max(s[1] for s in json.load(fh))
    done = len(glob.glob(os.path.join(path, frames, "f*.png")))
    return f"{done}/{total} frames"


def job_line(job, path):
    line = f"{job['kind']} {job['status']}, started {job['started']}"
    if job["status"] == "running":
        line += ", " + (job_progress(job, path) or "preparing")
    elif job.get("ended"):
        line += f", ended {job['ended']}"
    if job["status"] == "done" and job.get("out"):
        line += f", output {job['out']}"
    return line


def start_job(name, path, kind, argv, out=None, frames_dir=None):
    cur = job_status(path)
    if cur and cur["status"] == "running":
        die(f"A job is already running on this episode: {job_line(cur, path)}")
    log = os.path.join(path, f"job_{kind}.log")
    runner = [sys.executable, "-X", "utf8", os.path.abspath(__file__), "_runjob", path, log, "--"] + argv
    flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    kw = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, env=child_env(), cwd=ENGINE)
    with open(os.path.join(path, "job.json"), "w", encoding="utf8") as fh:
        json.dump({"kind": kind, "status": "running", "started": now(), "pid": 0, "out": out, "frames_dir": frames_dir, "log": log}, fh)
    try:
        proc = subprocess.Popen(runner, creationflags=flags | subprocess.CREATE_BREAKAWAY_FROM_JOB, **kw)
    except OSError:                                                   # the host job forbids breakaway
        proc = subprocess.Popen(runner, creationflags=flags, **kw)
    with open(os.path.join(path, "job.json"), encoding="utf8") as fh:
        job = json.load(fh)
    job["pid"] = proc.pid
    with open(os.path.join(path, "job.json"), "w", encoding="utf8") as fh:
        json.dump(job, fh)
    timeline("job_start", kind=kind); print(f"Started {kind} for {name} in the background. It keeps running if this window closes.")


def cmd__runjob(args):
    path, log = args[0], args[1]; argv = args[3:]
    with open(log, "w", encoding="utf8") as lf:
        code = subprocess.call(argv, stdout=lf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, cwd=path, env=child_env())
    p = os.path.join(path, "job.json")
    with open(p, encoding="utf8") as fh:
        job = json.load(fh)
    text = open(log, encoding="utf8", errors="replace").read()
    out = job.get("out")                                              # a pipe through tail can hide a crash, so the promised file must really exist
    good = code == 0 and not re.search(r"^Traceback|^Error:", text, re.M) and (not out or os.path.isfile(os.path.join(path, out)))
    job.update(status="done" if good else "failed", ended=now(), code=code)
    with open(p, "w", encoding="utf8") as fh:
        json.dump(job, fh)
    timeline("job_end", kind=job.get("kind"), status=job["status"])


def cmd_job(args):
    name, path = episode(args[0] if args else None); job = job_status(path)
    if not job:
        print("No background job on this episode."); return
    print(job_line(job, path))
    if job["status"] in ("failed", "interrupted") or (len(args) > 1 and args[1] == "log"):
        print("--- end of log ---"); print("\n".join(open(job["log"], encoding="utf8", errors="replace").read().splitlines()[-25:]))


def cmd_wait(args):
    """Waits until the job ends or the time is up. Run it with Bash run_in_background so the chat stays free."""
    name, path = episode(args[0] if args else None); limit = float(args[1]) if len(args) > 1 else 540; t0 = time.time()
    while time.time() - t0 < limit:
        job = job_status(path)
        if not job or job["status"] != "running":
            break
        time.sleep(5)
    cmd_job([name])


def ep_sh(*a):
    sh = settings.require("BASH_EXE")
    return [sh, os.path.join(ENGINE, "tools", "ep.sh").replace("\\", "/")] + list(a)


# ------------------------------------------------------------------ episodes
def cmd_new(args):
    init_my()
    if not args:
        die("usage: engine/studio new <short-slug>")
    slug = re.sub(r"[^a-z0-9]+", "-", args[0].lower()).strip("-")[:40] or "story"
    nums = [int(m.group(1)) for d in os.listdir(settings.EPISODES_DIR) if (m := re.match(r"V(\d+)-", d))]
    name = f"V{max(nums, default=0) + 1:03d}-{slug}"
    shutil.copytree(os.path.join(ENGINE, "episodes", "_template"), os.path.join(settings.EPISODES_DIR, name))
    pre = os.path.join(MY, "timeline.jsonl")                         # setup and idea times before the episode existed go with it
    if os.path.exists(pre):
        shutil.move(pre, os.path.join(settings.EPISODES_DIR, name, "timeline.jsonl"))
    st = load_state(); st.update(episode=name, draft=0, phase="rule_brief"); save_state(st)
    print(f"Episode {name}: my/episodes/{name}")


def _story_text(path):
    out = {}
    for fn in ("hook_tagged.txt", "narration_tagged.txt"):
        p = os.path.join(path, fn)
        if not os.path.exists(p):
            die(f"Missing {fn}. Write the script first.")
        raw = open(p, "rb").read()
        if raw.startswith(b"\xef\xbb\xbf"):
            die(f"{fn} starts with a byte order mark, which would shift every word number. Save it as plain UTF-8.")
        out[fn] = raw.decode("utf8").strip()
    return out


def _sha(text):
    return hashlib.sha256(json.dumps(text, sort_keys=True).encode()).hexdigest()


def _approved(path, text):
    p = os.path.join(path, "text_approved.json")
    return os.path.exists(p) and json.load(open(p, encoding="utf8")).get("sha") == _sha(text)


def _chars_to_generate(path, text):
    lines = [("hook", text["hook_tagged.txt"])] + [(f"p{i:02d}", l.strip()) for i, l in enumerate([x for x in text["narration_tagged.txt"].split("\n") if x.strip()], 1)]
    todo = [(n, t) for n, t in lines if not os.path.exists(os.path.join(path, "voice", "chunks", n + ".mp3"))]
    return lines, todo


def cmd_text_check(args):
    name, path = episode(args[0] if args else None); text = _story_text(path); lines, todo = _chars_to_generate(path, text)
    clean = re.sub(r"\[[^\]]*\]", " ", text["narration_tagged.txt"]); words = clean.split()
    syl = sum(max(1, len(re.findall(r"[aeiouy]+", w.lower()))) for w in words)
    total = sum(len(t) for _, t in lines); need = sum(len(t) for _, t in todo)
    print(f"words: {len(words)}, paragraphs: {len(lines) - 1}, characters with tags: {total}")
    print(f"estimated length at 6 syllables per second: {syl / 6:.0f} s")
    for n, t in lines:
        if len(t) > 4900:
            print(f"TOO LONG for one request: {n} has {len(t)} characters, split the paragraph")
    print(f"to generate now: {len(todo)} pieces, {need} characters, about {need} credits")
    print("approved by buyer: " + ("yes" if _approved(path, text) else "NO"))


def cmd_approve_text(args):
    name, path = episode(args[0] if args else None); text = _story_text(path)
    with open(os.path.join(path, "text_approved.json"), "w", encoding="utf8") as fh:
        json.dump({"sha": _sha(text), "time": now()}, fh)
    st = load_state(); has_key = keystore.state() == "ok"; st["phase"] = "setup_key" if not has_key else "setup_voice" if not st.get("voice") else "voice"; save_state(st)
    print(f"Script approved. Any later edit needs a new approval. Next: phase {st['phase']}.")


def _index_words(path):
    w = json.load(open(os.path.join(path, "voice", "words.json"), encoding="utf8"))
    with open(os.path.join(path, "voice", "words_index.txt"), "w", encoding="utf8") as fh:
        for i, x in enumerate(w):
            fh.write(f"{i}\t{x['t0']:.2f}\t{x['w']}\n")
    return w


def cmd_voice_gen(args):
    name, path = episode(args[0] if args else None); text = _story_text(path)
    if not _approved(path, text):
        die("Stopped: this exact script is not approved. Show it to the buyer, then run approve-text.")
    keystore.require(); settings.require("ELEVENLABS_VOICE_ID")
    _, todo = _chars_to_generate(path, text); need = sum(len(t) for _, t in todo)
    before = el_subscription(); left = before["character_limit"] - before["character_count"]
    if not todo:
        print("Credits spent: 0. All voice pieces are already done.")
    elif not spend_gate(name, f"Record the voice for {name}", need, left):
        return
    code = subprocess.call([sys.executable, "-X", "utf8", os.path.join(HERE, "voice_story.py"), "gen", path], env=child_env()) if todo else 0
    _, still = _chars_to_generate(path, text); done = need - sum(len(t) for _, t in still)
    after = el_sub_or_none(); measured = after["character_count"] - before["character_count"] if after else None
    if todo:
        log_usage(name, "voice", max(done, measured or 0), measured)
        print(f"Credits spent: {max(done, measured or 0)}." + (f" Left: {after['character_limit'] - after['character_count']}." if after else ""))
    if still:
        print(f"VOICE NOT FINISHED: {len(still)} pieces are missing. Pieces already done are kept and will not be paid for again.")
    if code or still:
        sys.exit(code or 3)
    stub = os.path.join(path, "voice", "STUB")
    if os.path.exists(stub):
        os.remove(stub)


def cmd_voice_redo(args):
    name, path = episode(args[0]); pieces = args[1:]
    if not pieces:
        die("usage: engine/studio voice-redo <episode> p05 [hook]")
    subprocess.check_call([sys.executable, "-X", "utf8", os.path.join(HERE, "voice_story.py"), "redo", path] + pieces, env=child_env())


def cmd_voice_build(args):
    name, path = episode(args[0] if args else None)
    code = subprocess.call([sys.executable, "-X", "utf8", os.path.join(HERE, "voice_story.py"), "build", path] + args[1:], env=child_env())
    sys.exit(code)


def cmd_voice_stub(args):
    """Silent placeholder voice, for pipeline tests only. final refuses to run on it."""
    name, path = episode(args[0] if args else None); text = _story_text(path)
    strip = lambda s: " ".join(re.sub(r"\[[^\]]*\]", " ", s).split())
    subprocess.check_call([sys.executable, "-X", "utf8", os.path.join(HERE, "voice_stub.py"), path, strip(text["narration_tagged.txt"]), strip(text["hook_tagged.txt"])], env=child_env())
    open(os.path.join(path, "voice", "STUB"), "w").close(); _index_words(path)


def cmd_faces(args):
    name, path = episode(args[0] if args else None)
    a = [sys.executable, "-X", "utf8", os.path.join(HERE, "faces_story.py"), path]
    if len(args) > 1:
        a += ["", args[1]]
    sys.exit(subprocess.call(a, env=child_env()))


def cmd_dry(args):
    name, path = episode(args[0] if args else None); start_job(name, path, "dry", ep_sh("dry", name))


def cmd_mid(args):
    name, path = episode(args[0] if args else None); start_job(name, path, "mid", ep_sh("mid", name), out="mid_qc.jpg", frames_dir="mid")


def cmd_draft(args):
    name, path = episode(args[0] if args else None); st = load_state(); n = int(st.get("draft", 0)) + 1; ep = name.split("-")[0]
    st.update(draft=n, phase="draft_rendering"); save_state(st)
    start_job(name, path, "draft", ep_sh("draft", name, str(n)), out=f"{ep}_draft{n}_720.mp4", frames_dir="draft")


def cmd_shots(args):
    if len(args) < 3:
        die("usage: engine/studio shots <episode> <location> <shot,shot>")
    name, path = episode(args[0]); start_job(name, path, "shots", ep_sh("shots", name, args[1], args[2], "draft", "35", "8"))


def cmd_rebuild(args):
    name, path = episode(args[0] if args else None); st = load_state(); n = int(st.get("draft", 0)) + 1; ep = name.split("-")[0]
    st["draft"] = n; save_state(st); hook = ["hook_frames"] if os.path.isdir(os.path.join(path, "hook_frames")) else []
    start_job(name, path, "rebuild", ep_sh("build", name, "draft", f"{ep}_draft{n}.mp4", *hook), out=f"{ep}_draft{n}.mp4")


def cmd_final(args):
    name, path = episode(args[0] if args else None)
    if os.path.exists(os.path.join(path, "voice", "STUB")):
        die("Stopped: this episode uses the silent test voice. Generate the real voice first.")
    free = shutil.disk_usage(path).free / 2 ** 30
    if free < 20:
        die(f"Stopped: only {free:.0f} GB free, the final render can need up to 16 GB. Free up space first.")
    if not ask_window(f"Render the final 4K video of {name}", f"Time: about 40 minutes per minute of video on an RTX 2060, up to 3 times longer for scenes inside the house or on a slower card. Disk: up to 16 GB, you have {free:.0f} GB free.", "No credits are spent. The PC stays usable but slower."):
        not_confirmed("the final render"); return
    st = load_state(); st["phase"] = "final_rendering"; save_state(st); ep = name.split("-")[0]
    start_job(name, path, "final", ep_sh("final", name), out=f"final/{ep}_4k.mp4", frames_dir="final_frames")


def cmd_sheet(args):
    """Contact sheets from the finished video, with captions, exactly as a viewer sees it: one frame every half second."""
    name, path = episode(args[0]); src = os.path.join(path, args[1]); out = os.path.join(path, "sheets"); os.makedirs(out, exist_ok=True)
    for f in glob.glob(os.path.join(out, "sheet_*.jpg")):
        os.remove(f)
    subprocess.check_call([settings.ffmpeg(), "-nostdin", "-v", "error", "-y", "-i", src, "-vf", "fps=2,scale=240:320,tile=8x4", "-q:v", "4", os.path.join(out, "sheet_%02d.jpg")], env=child_env())
    print(f"{len(glob.glob(os.path.join(out, 'sheet_*.jpg')))} sheets in my/episodes/{name}/sheets. Each sheet covers 16 s, read left to right, one frame per 0.5 s.")


# ------------------------------------------------------------------ opening files for the buyer
def under_my(p):
    p = os.path.realpath(p); roots = [os.path.realpath(MY), os.path.realpath(settings.EPISODES_DIR), os.path.realpath(settings.SFX_DIR), os.path.realpath(settings.MUSIC_DIR)]
    return any(os.path.normcase(p).startswith(os.path.normcase(r) + os.sep) for r in roots)


def cmd_open(args):
    if not args:
        die("usage: engine/studio open <file>")
    p = args[0] if os.path.isabs(args[0]) else os.path.abspath(args[0])
    if not os.path.exists(p):
        die(f"No such file: {args[0]}")
    if not under_my(p) or os.path.splitext(p)[1].lower() not in MEDIA:
        die("Only pictures, videos and sounds inside the my folder can be opened.")
    open_file(p); print(show_hint(p))


# ------------------------------------------------------------------ ElevenLabs: reads and generations
def el_request(path, body=None, method=None, _try=0):
    key = keystore.require(); headers = {"xi-api-key": key}
    data = None
    if body is not None:
        data = json.dumps(body).encode(); headers["Content-Type"] = "application/json"
    req = urllib.request.Request(settings.EL_API + path, data=data, headers=headers, method=method)
    try:
        return urllib.request.urlopen(req, timeout=300).read()
    except urllib.error.HTTPError as e:
        detail = keystore.scrub(e.read()[:400].decode("utf8", "replace"))
        if e.code == 429 and _try < 3:                       # too many requests at once: nothing was generated or charged, so waiting is safe
            print(f"ElevenLabs asked to slow down, waiting {15 * (_try + 1)} seconds."); sys.stdout.flush(); time.sleep(15 * (_try + 1))
            return el_request(path, body, method, _try + 1)
        if e.code == 429:
            die("ELEVENLABS BUSY (429): too many requests right now. Nothing was generated by this request. Try again in a few minutes.")
        if e.code == 402:
            die("PLAN LIMIT (402): the buyer's ElevenLabs plan does not include this. Nothing was spent. Go on without it, or the buyer can upgrade.")
        if e.code in (401, 403):
            die(f"KEY REJECTED ({e.code}): ElevenLabs did not accept the saved key. Open the key window again. Nothing was spent.")
        if e.code >= 500:
            die(f"ELEVENLABS TROUBLE ({e.code}): their service failed. Try again in a few minutes. Nothing was generated by this request.")
        die(f"ElevenLabs refused the request ({e.code}): {detail}")
    except urllib.error.URLError as e:
        die(keystore.scrub(f"Could not reach ElevenLabs: {e.reason}"))
    except Exception as e:                                   # the HTTP library can quote a header value in its message
        die(keystore.scrub(f"Could not talk to ElevenLabs: {type(e).__name__}"))


def el_subscription():
    return json.loads(el_request("/v1/user/subscription"))


def el_sub_or_none():
    try:
        return el_subscription()
    except SystemExit:
        return None


def cmd_credits(args):
    d = el_subscription(); reset = d.get("next_character_count_reset_unix")
    print(f"plan: {d.get('tier')}; credits left: {d['character_limit'] - d['character_count']} of {d['character_limit']}" +
          (f"; resets {datetime.date.fromtimestamp(reset)}" if reset else ""))
    if d.get("tier") == "free":
        print("WARNING: the Free plan has no commercial licence and requires crediting ElevenLabs. A paid plan is needed for monetized videos.")


def cmd_key(args):
    """Opens the local key window as its own process. The key never passes through this command or the chat."""
    init_my(); status = os.path.join(MY, ".key_status.json")
    if os.path.exists(status):
        os.remove(status)
    subprocess.Popen([sys.executable, "-X", "utf8", os.path.join(HERE, "key_window.py")], env=child_env(), cwd=ENGINE,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW)
    print("The key window is open. It may be behind this one.")
    limit = float(args[0]) if args else 100; t0 = time.time()
    while time.time() - t0 < limit:
        if os.path.exists(status):
            break
        time.sleep(1)
    cmd_key_status([])


def cmd_key_status(args):
    p = os.path.join(MY, ".key_status.json")
    if os.path.exists(p):
        s = json.load(open(p, encoding="utf8"))
        if s.get("saved"):
            print(f"KEY SAVED. Plan: {s.get('tier', 'unknown')}. Credits left: {s.get('left', 'unknown')}.")
            if s.get("tier") == "free":
                print("WARNING: the Free plan has no commercial licence. A paid plan is needed for monetized videos.")
        else:
            print("KEY NOT SAVED: the window was closed without saving.")
    else:
        print("WAITING: the key window is still open.")


def cmd_voice_list(args):
    os.makedirs(settings.VOICE_DIR, exist_ok=True); rows = []
    if args and args[0] == "--library":
        q = "&search=" + urllib.request.quote(" ".join(args[1:])) if len(args) > 1 else ""
        d = json.loads(el_request(f"/v1/shared-voices?page_size=20&language=en&sort=trending{q}"))
        for v in d.get("voices", []):
            rows.append(dict(id=v["voice_id"], name=v.get("name"), preview=v.get("preview_url"), owner=v.get("public_owner_id"), library=True,
                             labels=", ".join(str(v.get(k)) for k in ("gender", "age", "accent", "use_case") if v.get(k))))
    else:
        d = json.loads(el_request("/v2/voices?page_size=100"))
        for v in d.get("voices", []):
            rows.append(dict(id=v["voice_id"], name=v.get("name"), preview=v.get("preview_url"), library=False, labels=", ".join(str(x) for x in (v.get("labels") or {}).values())))
    with open(os.path.join(settings.VOICE_DIR, "list.json"), "w", encoding="utf8") as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=1)
    for i, r in enumerate(rows, 1):
        print(f"{i}. {r['name']} [{r['labels']}] {r['id']}")


def audition(items, out):
    """Numbered preview: card + sound for each candidate, one file the buyer can play once. items: [(label, audio_path, speedup)]"""
    from PIL import Image, ImageDraw, ImageFont
    d = os.path.dirname(out); os.makedirs(d, exist_ok=True); parts = []
    try:
        font = ImageFont.truetype(os.path.join(settings.FONTS_DIR, settings.FONT_FILE), 64)
    except OSError:
        font = ImageFont.load_default()
    for i, (label, audio, tape) in enumerate(items, 1):
        card = os.path.join(d, f"_card{i}.png"); im = Image.new("RGB", (1280, 720), (20, 22, 30)); dr = ImageDraw.Draw(im)
        dr.text((640, 300), str(i), font=font, fill=(255, 210, 74), anchor="mm"); dr.text((640, 400), str(label)[:36], font=font, fill=(255, 255, 255), anchor="mm"); im.save(card)
        part = os.path.join(d, f"_part{i}.mp4"); af = f"asetrate=44100*{tape},aresample=44100" if tape != 1 else "anull"
        subprocess.check_call([settings.ffmpeg(), "-nostdin", "-v", "error", "-y", "-loop", "1", "-i", card, "-i", audio, "-af", af + ",apad=pad_dur=0.6", "-shortest",
                               "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p", "-r", "10", "-c:a", "aac", "-ar", "44100", "-ac", "2", part], env=child_env())
        parts.append(part)
    lst = os.path.join(d, "_list.txt")
    with open(lst, "w", encoding="utf8") as fh:
        fh.write("".join(f"file '{os.path.basename(p)}'\n" for p in parts))
    subprocess.check_call([settings.ffmpeg(), "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], env=child_env())
    for f in parts + [lst] + glob.glob(os.path.join(d, "_card*.png")):
        os.remove(f)
    open_file(out)


def cmd_voice_audition(args):
    """Plays free demo clips of the voices. Nothing is generated, no credits are spent. No key is sent to the file host."""
    rows = {r["id"]: r for r in json.load(open(os.path.join(settings.VOICE_DIR, "list.json"), encoding="utf8"))}; items = []
    au = os.path.join(settings.VOICE_DIR, "auditions"); os.makedirs(au, exist_ok=True)
    for vid in args:
        r = rows.get(vid)
        if not r or not r.get("preview"):
            die(f"No demo clip for {vid}. Run voice-list first.")
        p = os.path.join(au, vid + ".mp3")
        if not os.path.exists(p):
            with urllib.request.urlopen(r["preview"], timeout=60) as resp, open(p, "wb") as fh:
                fh.write(resp.read())
        items.append((r["name"], p, 1.3))
    out = os.path.join(au, "voices.mp4"); audition(items, out); print("Numbered voice demos, played sped up the way the finished video will sound. " + show_hint(out))


def cmd_voice_pick(args):
    rows = {r["id"]: r for r in json.load(open(os.path.join(settings.VOICE_DIR, "list.json"), encoding="utf8"))}; r = rows.get(args[0])
    if not r:
        die("Unknown voice id. Run voice-list first.")
    if r.get("library"):
        el_request(f"/v1/voices/add/{r['owner']}/{r['id']}", {"new_name": r["name"]})
    set_env("ELEVENLABS_VOICE_ID", r["id"]); st = load_state(); st["voice"] = {"id": r["id"], "name": r["name"]}; save_state(st)
    print(f"Voice set: {r['name']}")


# ------------------------------------------------------------------ hero
def cmd_hero_roll(args):
    init_my(); seed = int(args[0]) if args else int(time.time()) % 100000; out = os.path.join(settings.HEROES_DIR, "roll"); os.makedirs(out, exist_ok=True)
    env = child_env(); env["HERO_ROLL_OUT"] = out; env["HERO_ROLL_SEED"] = str(seed)
    subprocess.check_call([sys.executable, "-X", "utf8", os.path.join(HERE, "make_assets.py")], env=env, stdout=subprocess.DEVNULL)
    r = subprocess.run([settings.require("BLENDER_EXE"), "-b", "-P", os.path.join(HERE, "hero_roll.py")], env=env, capture_output=True, text=True, errors="replace")
    if "HERO_ROLL_DONE" not in r.stdout:
        die("Hero render failed:\n" + "\n".join((r.stdout + r.stderr).splitlines()[-15:]))
    from PIL import Image, ImageDraw, ImageFont
    im = Image.open(os.path.join(out, "sheet_raw.png")).convert("RGB"); dr = ImageDraw.Draw(im); w, h = im.size
    try:
        font = ImageFont.truetype(os.path.join(settings.FONTS_DIR, settings.FONT_FILE), 48)
    except OSError:
        font = ImageFont.load_default()
    for i in range(6):
        dr.text(((i + 0.5) * w / 6, 40), str(i + 1), font=font, fill=(255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0), anchor="mm")
    sheet = os.path.join(out, "heroes.png"); im.save(sheet); open_file(sheet); print("6 heroes, numbered 1 to 6 from the left. " + show_hint(sheet))


def cmd_hero_pick(args):
    if len(args) < 2:
        die("usage: engine/studio hero-pick <1-6> <name>")
    roll = json.load(open(os.path.join(settings.HEROES_DIR, "roll", "roll.json"), encoding="utf8")); spec = roll[int(args[0]) - 1]; name = args[1]
    for p in (settings.CURRENT_HERO, os.path.join(settings.HEROES_DIR, re.sub(r"[^A-Za-z0-9_-]", "_", name) + ".json")):
        with open(p, "w", encoding="utf8") as fh:
            json.dump({"name": name, "spec": spec}, fh, indent=1)
    st = load_state(); st["hero"] = name; save_state(st); print(f"Hero set: {name}")


# ------------------------------------------------------------------ sounds
def cmd_sounds(args):
    word = " ".join(args).lower(); hits = []
    for root, kind in ((settings.SFX_DIR, "sound"), (settings.MUSIC_DIR, "music")):
        for d, _, files in os.walk(root):
            for f in files:
                if os.path.splitext(f)[1].lower() in AUDIO and word in os.path.join(d, f)[len(root):].lower():
                    hits.append((kind, os.path.relpath(os.path.join(d, f), root).replace("\\", "/")))
    print(f"{len(hits)} files" + (f" matching '{word}'" if word else ""))
    for kind, rel in hits[:60]:
        print(f"{kind}\t{rel}")
    if len(hits) > 60:
        print("Showing the first 60. Search with a narrower word.")


def cmd_audition(args):
    """Numbered preview of sounds from my folder. Claude cannot hear, so the buyer picks by ear."""
    items = []
    for a in args:
        p = next((os.path.join(r, a) for r in (settings.SFX_DIR, settings.MUSIC_DIR) if os.path.exists(os.path.join(r, a))), None)
        if not p:
            die(f"Not found in your sounds or music: {a}")
        items.append((os.path.basename(a), p, 1))
    out = os.path.join(MY, "auditions", "sounds.mp4"); audition(items, out); print("Numbered sound preview. " + show_hint(out))


def cmd_sfx_gen(args):
    """engine/studio sfx-gen <slug> "<english description>" [seconds] [loop]. An existing file costs nothing."""
    slug, prompt = args[0], args[1]; out = os.path.join(settings.SFX_DIR, "generated", slug + ".mp3")
    if os.path.exists(out):
        print(f"Already have generated/{slug}.mp3, no credits spent."); return
    body = dict(text=prompt, prompt_influence=0.5, model_id=settings.SFX_MODEL)
    if len(args) > 2:
        body["duration_seconds"] = float(args[2])
    if len(args) > 3 and args[3] == "loop":
        body["loop"] = True
    ep = load_state().get("episode"); before = el_subscription(); left = before["character_limit"] - before["character_count"]
    if not spend_gate(ep, f"Generate the sound \"{slug}\"", SFX_CREDITS, left):
        return
    _gen_sound(ep, slug, body, out, before)


def _gen_sound(ep, slug, body, out, before):
    data = el_request("/v1/sound-generation?output_format=mp3_44100_128", body); after = el_sub_or_none()
    os.makedirs(os.path.dirname(out), exist_ok=True); open(out, "wb").write(data); measured = after["character_count"] - before["character_count"] if after else None
    log_usage(ep, "sound", measured or SFX_CREDITS, measured); print(f"Saved generated/{slug}.mp3. Credits spent: {measured or SFX_CREDITS}.")


def cmd_sfx_list(args):
    """engine/studio sfx-list <file.json>: one window for a whole list. The file holds [{"slug", "prompt", "seconds", "loop"}], inside my/episodes."""
    rows = json.load(open(args[0], encoding="utf8")); todo = [r for r in rows if not os.path.exists(os.path.join(settings.SFX_DIR, "generated", r["slug"] + ".mp3"))]
    if not todo:
        print("All these sounds already exist, no credits spent."); return
    ep = load_state().get("episode"); before = el_subscription(); left = before["character_limit"] - before["character_count"]; names = ", ".join(r["slug"] for r in todo)
    if not spend_gate(ep, f"Generate {len(todo)} sounds: {names}", SFX_CREDITS * len(todo), left):
        return
    for r in todo:
        body = dict(text=r["prompt"], prompt_influence=0.5, model_id=settings.SFX_MODEL)
        if r.get("seconds"):
            body["duration_seconds"] = float(r["seconds"])
        if r.get("loop"):
            body["loop"] = True
        _gen_sound(ep, r["slug"], body, os.path.join(settings.SFX_DIR, "generated", r["slug"] + ".mp3"), el_subscription())
        time.sleep(2)


def cmd_music_gen(args):
    """engine/studio music-gen <slug> <seconds> "<english description>". Instrumental only."""
    slug, sec, prompt = args[0], float(args[1]), args[2]; out = os.path.join(settings.MUSIC_DIR, "generated", slug + ".mp3")
    if os.path.exists(out):
        print(f"Already have generated/{slug}.mp3, no credits spent."); return
    ep = load_state().get("episode"); before = el_subscription(); left = before["character_limit"] - before["character_count"]; est = int(round(sec / 60 * MUSIC_CREDITS_PER_MIN))
    if not spend_gate(ep, f"Generate the music \"{slug}\", {sec:.0f} seconds", est, left):
        return
    data = el_request("/v1/music?output_format=mp3_44100_128", {"prompt": prompt, "music_length_ms": int(sec * 1000), "force_instrumental": True, "model_id": settings.MUSIC_MODEL})
    after = el_sub_or_none(); os.makedirs(os.path.dirname(out), exist_ok=True); open(out, "wb").write(data); measured = after["character_count"] - before["character_count"] if after else None
    log_usage(ep, "music", max(est, measured or 0), measured); print(f"Saved generated/{slug}.mp3. Credits spent: {max(est, measured or 0)}.")


# ------------------------------------------------------------------ usage
def session_tokens():
    """Token totals from Claude Code's own session logs for this folder. Read only."""
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    slug = re.sub(r"[^A-Za-z0-9]", "-", settings.PRODUCT); total = dict(input=0, output=0, cache_read=0, cache_write=0); sessions = 0
    for f in glob.glob(os.path.join(base, "projects", slug, "*.jsonl")):
        sessions += 1
        with open(f, encoding="utf8", errors="replace") as fh:
            for line in fh:
                if '"usage"' not in line:
                    continue
                try:
                    u = json.loads(line).get("message", {}).get("usage") or {}
                except ValueError:
                    continue
                total["input"] += u.get("input_tokens", 0); total["output"] += u.get("output_tokens", 0)
                total["cache_read"] += u.get("cache_read_input_tokens", 0); total["cache_write"] += u.get("cache_creation_input_tokens", 0)
    return sessions, total


def cmd_usage(args):
    st = load_state()
    if st.get("episode"):
        print(f"Credit ceiling for {st['episode']}: {video_spent(st['episode'])} used of {video_cap(st['episode'])}")
    by = {}
    if os.path.exists(settings.USAGE_FILE):
        for line in open(settings.USAGE_FILE, encoding="utf8"):
            r = json.loads(line); key = r.get("episode") or "-"; by.setdefault(key, {}); by[key][r["what"]] = by[key].get(r["what"], 0) + (r.get("credits") or 0)
    for ep, parts in by.items():
        print(f"{ep}: {sum(parts.values())} credits ({', '.join(f'{k} {v}' for k, v in parts.items())})")
    if not by:
        print("No ElevenLabs credits spent yet.")
    n, t = session_tokens()
    print(f"Claude tokens in this folder, {n} sessions: input {t['input']}, output {t['output']}, cache read {t['cache_read']}, cache write {t['cache_write']}")


def cmd_version(args):
    print(open(os.path.join(ENGINE, "VERSION"), encoding="utf8").read().strip())


def main():
    if len(sys.argv) < 2:
        die("usage: engine/studio <command>. See engine/rules/ENGINE.md.")
    name = "cmd_" + sys.argv[1].replace("-", "_"); fn = globals().get(name)
    if not fn:
        die(f"Unknown command: {sys.argv[1]}")
    fn(sys.argv[2:])


if __name__ == "__main__":
    main()
