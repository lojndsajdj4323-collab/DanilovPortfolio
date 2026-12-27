# setup_tools.py: downloads what Install.bat leaves to the studio: Python packages, Blender, FFmpeg. Runs in the background, started by `engine/studio setup`.
# Every download continues from where it stopped: after a dropped connection, a closed window or a reboot, `engine/studio setup` picks up the same file.
# Progress goes to my/setup_state.json for the master and to a small window for the buyer. Standard library only.
import hashlib, json, os, shutil, socket, subprocess, sys, threading, time, urllib.error, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import settings

STATE = os.path.join(settings.MY_DIR, "setup_state.json")
TOOLS = settings.TOOLS_DIR
AGENT = {"User-Agent": "RobloxToongineer-setup"}
BLENDER = dict(what="the animation program", name="blender-5.2.2-windows-x64", size=404453484, sha256="3849d17a682cba006075aaa3f3597ecb5c9c30ec31035b2e092c53e40679b535",
               urls=["https://download.blender.org/release/Blender5.2/blender-5.2.2-windows-x64.zip"],
               manual="Download Blender 5.2 from https://www.blender.org/download/ , run the installer with its default options, then tell me you are done.")
FFMPEG = dict(what="the video tool", name="ffmpeg", size=114768076, sha256_url="https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip.sha256",
              urls=["https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"],
              manual=f"Download ffmpeg-release-essentials.zip from https://www.gyan.dev/ffmpeg/builds/ , open it and copy the folder inside it to {TOOLS}, then tell me you are done.")
PACKAGES_MANUAL = "Press the Windows key, type cmd and press Enter. In the black window type: python -m pip install numpy pillow  and press Enter. When it finishes, tell me you are done."
state = dict(status="running", step="", done=0, total=0, speed=0.0, error="", manual="", started=time.time())


def save(**kw):
    state.update(kw, updated=time.time(), pid=os.getpid()); tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf8") as fh:
        json.dump(state, fh)
    os.replace(tmp, STATE)


def missing():
    """What still has to be fetched. An existing Blender or FFmpeg anywhere on this PC counts, nothing is downloaded twice."""
    import studio as S
    out = []
    if subprocess.run([sys.executable, "-c", "import numpy, PIL"], capture_output=True).returncode: out.append("packages")
    if not S.find_blender(): out.append("blender")
    if not S.find_ffmpeg(): out.append("ffmpeg")
    return out


def fetch(item, dest):
    """Resumes dest + '.part' with a Range request; a server that ignores Range starts over. Raises after 8 failures in a row without progress."""
    part = dest + ".part"; fails = 0; sha = item.get("sha256"); last_t = time.time(); last_n = 0
    if os.path.exists(dest): return
    total = item.get("size", 0)
    while True:
        have = os.path.getsize(part) if os.path.exists(part) else 0; before = have
        try:
            req = urllib.request.Request(item["urls"][fails % len(item["urls"])], headers=dict(AGENT, Range=f"bytes={have}-"))
            with urllib.request.urlopen(req, timeout=30) as r:
                if r.status == 200 and have:                       # no resume on this server
                    have = 0
                length = int(r.headers.get("Content-Length") or 0)
                if length: total = have + length
                with open(part, "ab" if have else "wb") as fh:
                    while True:
                        chunk = r.read(1 << 20)
                        if not chunk: break
                        fh.write(chunk); have += len(chunk)
                        if time.time() - last_t >= 1:
                            save(step=f"Downloading {item['what']}", done=have, total=total, speed=(have - last_n) / (time.time() - last_t)); last_t, last_n = time.time(), have
            if not total or have >= total: break
            raise OSError("connection closed early")
        except urllib.error.HTTPError as e:
            if e.code == 416: break                                # already have the whole file
            err = e
        except (OSError, socket.timeout) as e:
            err = e
        fails = 0 if os.path.exists(part) and os.path.getsize(part) > before else fails + 1
        if fails >= 8: raise RuntimeError(f"download kept failing: {err}")
        save(step=f"Connection lost, retrying {item['what']}", done=have, total=total, speed=0.0); time.sleep(min(30, 3 * max(1, fails)))
    if item.get("sha256_url") and not sha:
        try:
            with urllib.request.urlopen(urllib.request.Request(item["sha256_url"], headers=AGENT), timeout=30) as r: sha = r.read().decode("ascii", "replace").split()[0]
        except OSError:
            sha = None                                             # the program itself is checked after unpacking
    if sha:
        save(step=f"Checking {item['what']}", done=0, total=0, speed=0.0); h = hashlib.sha256()
        with open(part, "rb") as fh:
            for block in iter(lambda: fh.read(1 << 20), b""): h.update(block)
        if h.hexdigest().lower() != sha.lower():
            os.remove(part); raise RuntimeError("the downloaded file was damaged, it was removed")
    os.replace(part, dest)


def unpack(item, zip_path):
    tmp = os.path.join(TOOLS, "_unpack"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    with zipfile.ZipFile(zip_path) as z:
        names = z.infolist()
        for i, m in enumerate(names):
            z.extract(m, tmp)
            if i % 200 == 0: save(step=f"Unpacking {item['what']}", done=i, total=len(names), speed=0.0)
    for name in os.listdir(tmp):
        target = os.path.join(TOOLS, name); shutil.rmtree(target, ignore_errors=True); shutil.move(os.path.join(tmp, name), target)
    shutil.rmtree(tmp, ignore_errors=True); os.remove(zip_path)


def get_tool(item, test):
    save(manual=item["manual"]); dl = os.path.join(TOOLS, "_download"); os.makedirs(dl, exist_ok=True); z = os.path.join(dl, item["name"] + ".zip")
    fetch(item, z); unpack(item, z)
    if not test(): raise RuntimeError(f"{item['what']} does not start after unpacking")


def work():
    import studio as S
    todo = missing()
    if shutil.disk_usage(os.path.dirname(TOOLS) if not os.path.exists(TOOLS) else TOOLS).free < 3 * 2 ** 30 and ("blender" in todo or "ffmpeg" in todo):
        raise RuntimeError("less than 3 GB of free disk space")
    if "packages" in todo:
        save(step="Installing small helper packages", manual=PACKAGES_MANUAL, done=0, total=0)
        where = ["--user"] if sys.prefix == sys.base_prefix else []     # a virtual environment refuses --user
        r = subprocess.run([sys.executable, "-m", "pip", "install", *where, "--disable-pip-version-check", "numpy", "pillow"], capture_output=True, text=True, errors="replace")
        if r.returncode: raise RuntimeError("the helper packages did not install: " + (r.stderr or r.stdout).strip()[-300:])
    if "blender" in todo:
        get_tool(BLENDER, lambda: "5.2" in S.run_text([S.find_blender() or "blender", "--version"], 120))
    if "ffmpeg" in todo:
        get_tool(FFMPEG, lambda: " ass " in S.run_text([S.find_ffmpeg() or "ffmpeg", "-hide_banner", "-filters"], 60))
    shutil.rmtree(os.path.join(TOOLS, "_download"), ignore_errors=True)


def worker():
    try:
        os.makedirs(TOOLS, exist_ok=True); work(); save(status="done", step="Ready", done=0, total=0, speed=0.0, manual="")
    except Exception as e:
        save(status="failed", error=str(e)[:400], speed=0.0)


def describe(st):
    """One line for the buyer. Also used by `engine/studio setup-wait`."""
    line = st.get("step") or "Starting"; done, total = st.get("done", 0), st.get("total", 0)
    if total > 100000:
        line += f": {done / 2 ** 20:.0f} of {total / 2 ** 20:.0f} MB ({100 * done // total}%)"
        if st.get("speed", 0) > 1000: line += f", about {max(1, int((total - done) / st['speed'] / 60))} min left"
    elif total:
        line += f": {100 * done // total}%"
    return line


def window():
    """The buyer's own progress bar. Closing it does not stop the download."""
    if os.environ.get("STUDIO_NO_OPEN"): return False
    try:
        import tkinter as tk
        from tkinter import ttk
        root = tk.Tk()
    except Exception:
        return False
    root.title("RobloxToongineer: getting ready"); root.geometry("520x120"); root.resizable(False, False)
    txt = tk.Label(root, text="Starting", font=("Segoe UI", 11), wraplength=490); txt.pack(pady=(16, 8))
    bar = ttk.Progressbar(root, length=480, mode="determinate", maximum=1000); bar.pack()

    def tick():
        txt.config(text=describe(state)); bar["value"] = 1000 * state["done"] / state["total"] if state.get("total") else 0
        if state["status"] == "running": root.after(500, tick)
        elif state["status"] == "done": txt.config(text="Ready. You can go back to the chat."); root.after(2500, root.destroy)
        else: txt.config(text="This did not finish. Go back to the chat for what to do next."); root.after(6000, root.destroy)
    tick(); root.mainloop(); return True


if __name__ == "__main__":
    save(); t = threading.Thread(target=worker); t.start(); window(); t.join()
