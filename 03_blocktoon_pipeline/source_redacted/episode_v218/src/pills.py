# REF1 UI pills (top-centre capsules: LAP n, counters, timers) -> pills.json [[t0, t1, text], ...] in seconds; drawn by build.py (ASS style P).
import json, os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(os.path.join(H, "shots.json"))); FPS = 30.0
def t(f): return (f - 1) / FPS
def sf(k): return S[k][0]
def se(k): return S[k][1] - 1
P = []
def pill(k0, k1, text, off0=0, off1=0): P.append([t(sf(k0) + off0), t(se(k1) + 1 - off1), text])
def counter(k0, k1, a, b, fmt, step=2, off0=0):
    f0, f1 = sf(k0) + off0, se(k1); n = max(1, (f1 - f0) // step)
    for i in range(n):
        v = a + (b - a) * min(1.0, i / max(1, n - 3)); P.append([t(f0 + i * step), t(f0 + (i + 1) * step), fmt(v)])
counter(19, 19, 58, 60, lambda v: f"0:{int(v):02d}", step=6)
pill(20, 20, "-1 HOUR")
pill(28, 28, "NIGHTS AWAKE: 3,650")
pill(29, 29, "LAP 1"); pill(30, 32, "LAP 3")
pill(33, 33, "TWICE A DAY")
counter(41, 41, 0, 900, lambda v: f"KEYS SOLD: {int(v)}", step=2)
counter(43, 43, 0, 120, lambda v: f"{int(v) // 60}:{int(v) % 60:02d}:00", step=2)
pill(63, 64, "LAP 1"); pill(65, 65, "LAP 2"); pill(66, 66, "LAP 3"); pill(67, 67, "LAP 4"); pill(68, 68, "LAP 5"); pill(69, 69, "LAP 12"); pill(70, 72, "LAP 20")
counter(78, 78, 0, 900, lambda v: f"WOUND UP: {int(v)}", step=2)
pill(82, 82, "5 MINUTES A DAY")
json.dump(P, open(os.path.join(H, "pills.json"), "w"), indent=0); print("pills", len(P))
