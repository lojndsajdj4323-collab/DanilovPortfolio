# keystore.py — the ElevenLabs key, encrypted for this Windows user with DPAPI. Standard library only.
# The file my/.elevenlabs.key is unreadable as text, and on another PC or Windows user it cannot be decrypted at all.
# There is deliberately no command that prints the key: load() is for the code that talks to ElevenLabs, and no engine/studio command returns its value.
# This stops accidental exposure (cat, grep, logs, the chat). It is not a wall against code already running as this user: that code can call load() too.
import ctypes, ctypes.wintypes as wt, os, re, sys, traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings

KEY_FILE = os.path.join(settings.MY_DIR, ".elevenlabs.key")
_ENTROPY = b"story-studio/elevenlabs/1"
_NO_UI = 0x1
_PLAIN = "ELEVENLABS_API_KEY"


class _Blob(ctypes.Structure):
    _fields_ = [("cbData", wt.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _blob(data):
    buf = ctypes.create_string_buffer(data, len(data))
    return _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf


def _call(fn, data):
    src, keep1 = _blob(data); ent, keep2 = _blob(_ENTROPY); out = _Blob()
    if not fn(ctypes.byref(src), None, ctypes.byref(ent), None, None, _NO_UI, ctypes.byref(out)):
        raise OSError("Windows could not process the saved key")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(out.pbData)


def _protect(data):
    fn = ctypes.windll.crypt32.CryptProtectData
    fn.argtypes = [ctypes.c_void_p, wt.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, ctypes.c_void_p]; fn.restype = wt.BOOL
    return _call(fn, data)


def _unprotect(data):
    fn = ctypes.windll.crypt32.CryptUnprotectData
    fn.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, wt.DWORD, ctypes.c_void_p]; fn.restype = wt.BOOL
    return _call(fn, data)


def valid(key):
    """A key is one word of plain characters. Anything else would make the HTTP library quote it in an error."""
    return bool(re.fullmatch(r"[\x21-\x7e]{8,512}", key or ""))


def save(key):
    os.makedirs(settings.MY_DIR, exist_ok=True); tmp = KEY_FILE + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(_protect(key.encode("utf8")))
    os.replace(tmp, KEY_FILE)
    strip_plain()


def state():
    """'none', 'ok' or 'unreadable' (the folder came from another PC or Windows user). Never returns the key."""
    if not os.path.exists(KEY_FILE):
        return "none"
    return "ok" if load() else "unreadable"


def load():
    """The key, or None. Only for code that sends it to ElevenLabs. Never print, log or return this from a command."""
    try:
        with open(KEY_FILE, "rb") as fh:
            return _unprotect(fh.read()).decode("utf8")
    except (OSError, UnicodeError):
        return None


def require():
    key = load()
    if key:
        return key
    if os.path.exists(KEY_FILE):
        raise SystemExit("KEY UNREADABLE: the saved ElevenLabs key was made on another PC or Windows user. Enter it again in the key window.")
    raise SystemExit("NO KEY: no ElevenLabs key saved yet. Open the key window first.")


def strip_plain():
    """Removes a plain-text key line from my/.env, wherever an older version left it."""
    if not os.path.exists(settings.ENV_FILE):
        return
    with open(settings.ENV_FILE, encoding="utf-8-sig") as fh:
        lines = fh.read().splitlines()
    keep = [l for l in lines if not l.strip().startswith(_PLAIN + "=")]
    if len(keep) != len(lines):
        tmp = settings.ENV_FILE + ".tmp"
        with open(tmp, "w", encoding="utf8", newline="\n") as fh:
            fh.write("\n".join(keep) + "\n")
        os.replace(tmp, settings.ENV_FILE)


def migrate_plain():
    """An older version kept the key as plain text in my/.env. Encrypt it once and remove the line."""
    old = settings._ENV.pop(_PLAIN, None)
    if old and not os.path.exists(KEY_FILE) and valid(old):
        save(old)
    strip_plain()


def scrub(text):
    """Text that is safe to show: the key is replaced wherever it appears, whole or as bytes repr."""
    text = str(text); key = load()
    if key:
        for form in (key, repr(key)[1:-1], repr(key.encode("utf8"))[2:-1]):   # libraries quote values with escapes in their errors
            text = text.replace(form, "[hidden]")
    return text


def install_scrub():
    """A crash report must not carry the key, even if a library quotes it in its message."""
    def hook(tp, val, tb):
        sys.__stderr__.write(scrub("".join(traceback.format_exception(tp, val, tb))))
    sys.excepthook = hook
