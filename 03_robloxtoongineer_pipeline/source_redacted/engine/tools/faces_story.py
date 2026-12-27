# faces_story.py — кадры мимики эпизода по <ep>/faces_w.json (номера слов → кадры по voice/words.json), 30 fps.
# faces_w.json: {"hero": [[слово, "эмоция face2d", кадров_перехода], …], …,
#   "_talk": {"hero": [[слово_от, слово_до], …]}} — на репликах из "_talk" рот открывается по громкости голоса (липсинк).
#   python -X utf8 faces_story.py <ep_dir> [кадров] [персонажи,через,запятую]   — персонажей можно гнать параллельно
import json, os, sys, wave
import numpy as np
HERE = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import face2d as F
FPS = 30
W = json.load(open(os.path.join(HERE, "voice", "words.json"), encoding="utf8"))
N = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] else round(W[-1]["t1"] * FPS) + 1 + 12; ONLY = sys.argv[3].split(",") if len(sys.argv) > 3 else None
spec = json.load(open(os.path.join(HERE, "faces_w.json"), encoding="utf8")); TALK = spec.get("_talk", {})
wv = wave.open(os.path.join(HERE, "voice", "narration.wav")); sr = wv.getframerate()
x = np.frombuffer(wv.readframes(wv.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
hop = sr // FPS; env = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2) + 1e-9) for i in range(len(x) // hop)])
env = np.clip(env / (np.percentile(env, 95) + 1e-6), 0, 1)
def talking(who, f):
    t = (f - 1) / FPS
    return any(W[a]["t0"] - 0.05 <= t <= W[b]["t1"] + 0.05 for a, b in TALK.get(who, []))
for who, keys in spec.items():
    if who.startswith("_") or (ONLY and who not in ONLY): continue
    ks = sorted([[max(1, round(W[w]["t0"] * FPS) + 1), e, d] for w, e, d in keys])
    out = os.path.join(HERE, "faces", who); os.makedirs(out, exist_ok=True)
    cur = F.params(ks[0][1]); prev = cur; ki = 0; start = ks[0][0]; dur = 1; target = cur; seed = sum(map(ord, who)) % 97
    for f in range(1, N + 1):
        while ki < len(ks) and ks[ki][0] <= f:
            prev = cur; target = F.params(ks[ki][1]); start = ks[ki][0]; dur = max(1, ks[ki][2]); ki += 1
        u = min(1.0, (f - start) / dur); u = u * u * (3 - 2 * u); cur = F.blend(prev, target, u)
        p = dict(cur)
        if talking(who, f):                                   # липсинк: открытие рта по громкости, «жевание» слогов
            e = float(env[min(len(env) - 1, f - 1)]) if f - 1 < len(env) else 0.0
            p["mo"] = max(p.get("mo", 0), 0.06 + 0.42 * e); p["mw"] = max(p.get("mw", 0.26), 0.26 + 0.16 * e)
            p["teeth_t"] = max(p.get("teeth_t", 0), 1.0 if e > 0.35 else 0.0); p["tongue"] = max(p.get("tongue", 0), 0.4 * e)
        F.draw_face(p, (768 if F.RICH else 512) if who == "hero" else 384, seed=seed * 1000 + f // 2).save(os.path.join(out, f"face_{f:04d}.png"))
    print("faces", who)
