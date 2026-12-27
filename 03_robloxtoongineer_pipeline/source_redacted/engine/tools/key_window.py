# key_window.py — local window for the ElevenLabs key. The key stays on this PC: it goes only to the encrypted file (keystore.py) and to ElevenLabs.
# It is never printed, logged or passed to the chat. my/.key_status.json holds the result without the key.
import json, os, sys, time, urllib.error, urllib.request, webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings, keystore

STATUS = os.path.join(settings.MY_DIR, ".key_status.json")
KEYS_URL = "https://elevenlabs.io/app/settings/api-keys"
FREE_NOTE = "This is the Free plan: no commercial licence. Monetized videos need a paid plan."


def verify(key):
    """(ok, message, info). Only the plan and balance are read, nothing is generated and no credits are spent. Messages never quote the server."""
    if not keystore.valid(key):
        return False, "That does not look like a key. Copy it again, without spaces.", {}
    req = urllib.request.Request(settings.EL_API + "/v1/user/subscription", headers={"xi-api-key": key})
    try:
        d = json.load(urllib.request.urlopen(req, timeout=20))
    except urllib.error.HTTPError as e:
        body = e.read()[:300].decode("utf8", "replace")
        if "missing_permissions" in body:
            return False, "The key works but lacks permissions. Create a key with access to Text to Speech, Sound Effects, Music, Voices and User.", {}
        if e.code >= 500:
            return False, "ElevenLabs is having trouble right now. Press Save again in a minute.", {}
        return False, "ElevenLabs did not accept this key. Copy it again.", {}
    except Exception:
        return False, "Could not reach ElevenLabs. Check your internet connection and press Save again.", {}
    info = dict(tier=d.get("tier"), left=d.get("character_limit", 0) - d.get("character_count", 0))
    return True, f"Key accepted. Plan: {info['tier']}, credits left: {info['left']}.", info


def write_status(**kw):
    with open(STATUS, "w", encoding="utf8") as fh:
        json.dump(dict(kw, time=time.time()), fh)


def build():
    import tkinter as tk
    root = tk.Tk(); root.title("RobloxToongineer: ElevenLabs key"); root.geometry("560x240"); root.resizable(False, False); root.attributes("-topmost", True)
    tk.Label(root, text="Paste your ElevenLabs API key", font=("Segoe UI", 13, "bold")).pack(pady=(16, 2))
    tk.Label(root, text="It is saved encrypted on this PC. Do not paste it into the chat.", font=("Segoe UI", 10)).pack()
    entry = tk.Entry(root, show="•", width=56, font=("Segoe UI", 11)); entry.pack(pady=10); entry.focus_force()
    msg = tk.Label(root, text="", font=("Segoe UI", 10), wraplength=520); msg.pack()
    row = tk.Frame(root); row.pack(pady=10)

    def paste(event=None):
        """Tk ties Ctrl+V to the Latin letter, so on a Russian or other non-Latin layout it does nothing. The key code works on every layout."""
        try:
            text = root.clipboard_get().strip()
        except tk.TclError:
            msg.config(text="The clipboard has no text. Copy your key again."); return "break"
        if entry.selection_present():
            entry.delete("sel.first", "sel.last")
        entry.insert("insert", text); entry.focus_set()
        return "break"

    entry.bind("<Control-KeyPress>", lambda e: paste() if e.keycode == 86 else None)
    entry.bind("<Shift-Insert>", paste)
    menu = tk.Menu(root, tearoff=0); menu.add_command(label="Paste", command=paste)
    entry.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))

    def on_save():
        key = entry.get().strip()
        if not key:
            msg.config(text="The field is empty."); return
        msg.config(text="Checking..."); root.update()
        ok, text, info = verify(key)
        if not ok:
            msg.config(text=text); return
        keystore.save(key); write_status(saved=True, **info)
        msg.config(text=text + (" " + FREE_NOTE if info.get("tier") == "free" else "") + " Saved.")
        root.after(2500 if info.get("tier") != "free" else 6000, root.destroy)

    def on_close():
        if not os.path.exists(STATUS):
            write_status(saved=False)
        root.destroy()

    tk.Button(row, text="Get my key", command=lambda: webbrowser.open(KEYS_URL), width=14).pack(side="left", padx=6)
    tk.Button(row, text="Paste", command=paste, width=14).pack(side="left", padx=6)
    tk.Button(row, text="Save", command=on_save, width=14).pack(side="left", padx=6)
    root.protocol("WM_DELETE_WINDOW", on_close); root.bind("<Return>", lambda e: on_save())
    return root, entry, on_save, msg


if __name__ == "__main__":
    keystore.install_scrub()
    build()[0].mainloop()
