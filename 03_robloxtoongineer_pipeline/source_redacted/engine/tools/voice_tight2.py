# voice_tight2.py — ужатие пауз: режем ТОЛЬКО внутри настоящей тишины, найденной по звуку.
# v1 (voice_tight.py) резал по таймингам слов ElevenLabs (±50 мс): срезал хвосты/вдохи, щёлкал, резал слово по слогу.
#   python -X utf8 voice_tight2.py <raw.wav> <align.json> <out_dir> <xF> [name] [tape=1.4] [para=0.6] [beats=pauses.json]
# 1) тишина = кадры 10 мс тише 3 % медианной громкости слов, отрезки ≥ 60 мс; с краёв оставляем по 30 мс (хвост/вдох целы);
# 2) каждой паузе — цель по месту в тексте: «…»/«...» 0.36 с, . ! ? : 0.24, , ; 0.09, конец абзаца (¶) para, бит из beats,
#    иначе 0.04 (дыхание внутри фразы не растягиваем); пауза короче цели → тишина добавляется В СЕРЕДИНУ паузы;
# 3) ускорение целиком: tape× «плёнкой» + atempo (как v1); words.json — тайминги слов через карту вырезов.
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import settings
import numpy as np
RAW, ALIGN, OUT, TARGET = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
OPT = {x.split("=", 1)[0]: x.split("=", 1)[1] for x in sys.argv[5:] if "=" in x}
POS = [x for x in sys.argv[5:] if "=" not in x]; NAME = POS[0] if POS else "narration"
TAPE = float(OPT.get("tape", 1.0)); PARA_GAP = float(OPT.get("para", 0.24))
BEATS = {int(k): float(v) for k, v in json.load(open(OPT["beats"], encoding="utf8")).items()} if os.path.exists(OPT.get("beats", "")) else {}
os.makedirs(OUT, exist_ok=True); SR = 48000; EDGE = 0.03; MIN_GAP = 0.06
x = np.frombuffer(subprocess.run([settings.ffmpeg(), "-nostdin", "-v", "error", "-i", RAW, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                 capture_output=True).stdout, np.float32)
a = json.load(open(ALIGN))
words = []; cur = ""; t0 = t1 = None; inside = False; PARA = set()
for c, cs, ce in zip(a["characters"], a["character_start_times_seconds"], a["character_end_times_seconds"]):
    if c == "¶":
        if cur: PARA.add(len(words))
        continue
    if c == "[": inside = True; continue
    if c == "]": inside = False; c = " "
    if inside: continue
    if c.isspace():
        if cur: words.append([cur, t0, t1]); cur = ""
        continue
    if not cur: t0 = cs
    cur += c; t1 = ce
if cur: words.append([cur, t0, t1])

def want(k):
    w = words[k][0].rstrip('"”\''); nw = words[k + 1][0].lstrip('"“\'') if k + 1 < len(words) else ""
    g = 0.04
    if w.endswith(("...", "…")): g = 0.36
    elif w[-1:] in ".!?:" and nw[:1].isupper(): g = 0.22
    elif w[-1:] in ",;": g = 0.09
    if k in PARA: g = max(g, PARA_GAP)
    return max(g, BEATS.get(k, 0.0))

F10 = int(0.01 * SR); n = len(x) // F10
r = np.sqrt((x[:n * F10].reshape(n, F10) ** 2).mean(1))
spoken = [r[int(w[1] * 100):max(int(w[1] * 100) + 1, int(w[2] * 100))] for w in words]
WR = float(np.median([s.mean() for s in spoken if len(s)])); quiet = r < 0.06 * WR
gaps = []; i = 0
while i < n:
    if quiet[i]:
        j = i
        while j < n and quiet[j]: j += 1
        if (j - i) * 0.01 >= MIN_GAP: gaps.append([i * 0.01, j * 0.01])
        i = j
    else: i += 1
# их не продлеваем, а режем из середины (по краям остаётся по L/2, стык — затухание 12 мс)
SOFT = set(); soft = r < 0.10 * WR; i = 0
while i < n:
    if soft[i]:
        j = i
        while j < n and soft[j]: j += 1
        ov = sum(max(0.0, min(j * 0.01, w_[2] - 0.03) - max(i * 0.01, w_[1] + 0.03)) for w_ in words)   # шёпот = слова, не пауза
        if (j - i) * 0.01 >= 0.30 and ov < 0.08 and not any(g0 <= i * 0.01 + 0.02 and g1 >= j * 0.01 - 0.02 for g0, g1 in gaps):
            gaps = [g for g in gaps if not (g[0] >= i * 0.01 and g[1] <= j * 0.01)]   # тишина внутри тихого участка — часть его
            gaps.append([i * 0.01, j * 0.01]); SOFT.add(round(i * 0.01, 2))
        i = j
    else: i += 1
gaps.sort()
# паузе — граница слов k|k+1, если пауза лежит между концом слова k и началом k+1 (±0.15 с на неточность выравнивания)
plan = []                                                   # (g0, g1, new_len)
for g0, g1 in gaps:
    mid = (g0 + g1) / 2
    k = max((k for k in range(len(words) - 1) if words[k][1] < mid), default=None, key=lambda k: words[k][1])
    if k is not None and words[k + 1][1] + 0.15 >= g0 and words[k][2] - 0.15 <= g1: L = want(k)
    else: L = 0.04 if g0 > 0.05 else 0.0                    # тишина внутри фразы / в начале
    plan.append((g0, g1, L))
# сборка: речь целиком, тишина → цель (EDGE с каждого края сохраняется, середина режется или дополняется нулями)
segs = []; warp = []; src = 0.0; dst = 0.0
for g0, g1, L in plan:
    if g0 > src: segs.append(x[int(src * SR):int(g0 * SR)]); warp.append((src, g0, dst)); dst += g0 - src
    have = g1 - g0
    if round(g0, 2) in SOFT:                                # тихий участок: края по L/2 (≥ 60 мс) склеить, середину выкинуть
        if have > L + 0.05:
            h = max(0.06, L / 2); A_ = x[int(g0 * SR):int((g0 + h) * SR)].copy(); B_ = x[int((g1 - h) * SR):int(g1 * SR)].copy()
            fd = int(0.012 * SR); A_[-fd:] *= np.linspace(1, 0, fd); B_[:fd] *= np.linspace(0, 1, fd)
            segs.append(A_); warp.append((g0, g0 + h, dst)); dst += h
            segs.append(B_); warp.append((g1 - h, g1, dst)); dst += h
        else:
            segs.append(x[int(g0 * SR):int(g1 * SR)]); warp.append((g0, g1, dst)); dst += have
        src = g1; continue
    if g0 < 0.05: keep_a, keep_b = 0.0, min(EDGE, have)     # тишина в самом начале — почти вся прочь
    else: keep_a = keep_b = min(EDGE, have / 2)
    if have < 2 * EDGE: keep_a = keep_b = have / 2          # провал (не тишина): ничего не вырезаем, только вставка в середину
    mid_len = max(0.0, L - keep_a - keep_b) if L > keep_a + keep_b else 0.0
    segs.append(x[int(g0 * SR):int((g0 + keep_a) * SR)]); warp.append((g0, g0 + keep_a, dst)); dst += keep_a
    if L >= have:                                           # короче цели — дополнить серединой из нулей
        segs.append(x[int((g0 + keep_a) * SR):int((g1 - keep_b) * SR)]); warp.append((g0 + keep_a, g1 - keep_b, dst)); dst += have - keep_a - keep_b
        add = L - have; segs.append(np.zeros(int(add * SR), np.float32)); dst += int(add * SR) / SR
    else:
        segs.append(np.zeros(int(mid_len * SR), np.float32)); dst += int(mid_len * SR) / SR
    segs.append(x[int((g1 - keep_b) * SR):int(g1 * SR)]); warp.append((g1 - keep_b, g1, dst)); dst += keep_b
    src = g1
segs.append(x[int(src * SR):]); warp.append((src, len(x) / SR, dst))
y = np.concatenate(segs).astype(np.float32)
def mp(t):
    for s0, s1, d0 in warp:
        if t <= s1: return d0 + max(0.0, t - s0)
    s0, s1, d0 = warp[-1]; return d0 + (s1 - s0)
tight = len(y) / SR; F = float(TARGET[1:]) if TARGET.startswith("x") else tight / float(TARGET)
tmp = os.path.join(OUT, "_tight.f32"); y.tofile(tmp)
T = min(TAPE, F); af = [f"asetrate={SR}*{T:.4f}", f"aresample={SR}"] if T > 1.0001 else []; f = F / max(T, 1.0)
while f > 2.0: af.append("atempo=2.0"); f /= 2.0
af.append(f"atempo={f:.4f}")
subprocess.run([settings.ffmpeg(), "-nostdin", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", tmp, "-af", ",".join(af),
                "-ar", str(SR), os.path.join(OUT, NAME + ".wav")], check=True)
os.remove(tmp)
W = [dict(w=w, t0=round(mp(b) / F, 3), t1=round(mp(c) / F, 3)) for w, b, c in words]
json.dump(W, open(os.path.join(OUT, ("words" if NAME == "narration" else NAME + "_words") + ".json"), "w", encoding="utf8"), ensure_ascii=False, indent=0)
dur = len(y) / SR / F
print(f"v2 gaps {len(gaps)}; raw {len(x) / SR:.1f}s → tight {tight:.1f}s → x{F:.3f} → {dur:.1f}s, {len(W) / dur * 60:.0f} wpm")
