# - план 0,3–0,7 с, склейка на границе слова;
# - движение за план — кубическая Безье ease-in-out, у каждого плана свои ручки
# - сила: масштаб +12…28 % (медиана 17 %), ~10 % отъездов, ~10 % почти статики, на акцентах 40–80 %;
# - КАЖДЫЙ план — новый ракурс вокруг «героя кадра»: обход ±75°, высота от низкой (снизу вверх) до верхней,
#   объектив 18–55 мм, у ~35 % планов завал горизонта 6–18°; плюс облёт/подъём/сдвиг во время плана.
#   subjects = {"hero": Subject(target=Vector|fn(frame), face=(0,-1,0), size=1.4)}
#   shots = plan(words, beats, fps)   # ракурсы в битах — "hero:c", "edna:xc", "score:m", "wide:w" …
#   apply(cam, shots, subjects, scene, seed)
import math, random
from mathutils import Vector, Quaternion, Matrix

FRAMING = {"xc": 1.7, "c": 2.8, "m": 5.2, "w": 11.0}     # дистанция в «размерах героя» при объективе 35 мм

class Subject:
    def __init__(self, target, face=(0, -1, 0), size=1.4, az=(-75, 75), el=(-28, 40), lens=(18, 55), up=0.0):
        self.target = target; self.size = size
        self.face_fn = face if callable(face) else None
        self.face = Vector((0, -1, 0)) if callable(face) else Vector(face).normalized()
        self.az = az; self.el = el; self.lens = lens; self.up = up
    def facing(self, frame):
        return Vector(self.face_fn(frame)).normalized() if self.face_fn else self.face
    def at(self, frame):
        t = self.target(frame) if callable(self.target) else Vector(self.target)
        return t + Vector((0, 0, self.up))

def bezier_ease(u, x1, y1, x2, y2):
    """Кубическая Безье (0,0)-(x1,y1)-(x2,y2)-(1,1) как кривая времени (CSS cubic-bezier): по u находим t, отдаём y."""
    lo, hi = 0.0, 1.0
    for _ in range(30):
        t = (lo + hi) / 2
        x = 3 * (1 - t) ** 2 * t * x1 + 3 * (1 - t) * t * t * x2 + t ** 3
        if x < u: lo = t
        else: hi = t
    t = (lo + hi) / 2
    return 3 * (1 - t) ** 2 * t * y1 + 3 * (1 - t) * t * t * y2 + t ** 3

def plan(words, beats, fps=30, min_len=0.3, max_len=0.72, end_pad=0.12, seed=1, stable=False, anchor_stop=False):
    """beats: [(первое_слово, [ракурсы по кругу], {слово: ракурс}[, (min_len, max_len)])] → [(f0, f1, ракурс)].
    Длина плана случайна в [min_len, max_len] (обычно 0.3–0.7 с), режем на начале слова; паузы > 0.9 с дробим.
    stable — свой генератор у каждого блока: правка одного блока не перетасовывает склейки остальных."""
    rnd = random.Random(seed)
    starts = {b[0]: i for i, b in enumerate(beats)}
    shots = []; cur = 0; k = 0; i = 0; n = len(words)
    while i < n:
        if i in starts:
            cur = starts[i]; k = 0
            if stable: rnd = random.Random(seed * 7919 + beats[cur][0])
        _, cycle, anchors = beats[cur][:3]
        lo, hi = beats[cur][3] if len(beats[cur]) > 3 else (min_len, max_len)       # плотный блок: свои длины планов
        t0 = 0.0 if i == 0 else words[i]["t0"]
        want = rnd.uniform(lo, hi)
        j = i + 1
        while j < n and j not in starts and (j not in anchors or not anchor_stop) and words[j]["t0"] - t0 < want: j += 1
        name = next((anchors[w] for w in range(i, j) if w in anchors), None)
        anchored = name is not None
        if name is None: name = cycle[k % len(cycle)]; k += 1
        if name == "=": name = shots[-1][2] if shots else anchors.get(i, cycle[0])
        t1 = words[j]["t0"] if j < n else words[-1]["t1"] + end_pad
        parts = max(1, round((t1 - t0) / 0.5)) if t1 - t0 > 0.9 else 1
        for p_ in range(parts):
            a = t0 + (t1 - t0) * p_ / parts
            if p_ > 0 and not anchored:
                name = cycle[k % len(cycle)]; k += 1                          # якорный ракурс держим на все части (углы всё равно новые)
                if name == "=": name = shots[-1][2]
            shots.append([round(a * fps) + 1, round(t1 * fps), name])
        i = j
    for a in range(len(shots) - 1): shots[a][1] = shots[a + 1][0] - 1
    return [tuple(s) for s in shots]

def _dir(face, az, el):
    """Направление от цели к камере: face повернуть на az вокруг Z и поднять на el.
    Если face смотрит вверх/вниз (экран телефона на кровати, лежащий герой) — камера сверху с наклоном 20°+el."""
    if abs(face.z) > 0.9:
        b = Vector((0, -math.sin(math.radians(20 + el)), math.cos(math.radians(20 + el)) * (1 if face.z > 0 else -1)))
        return (Matrix.Rotation(math.radians(az), 3, "Z") @ b).normalized()
    f = Vector((face.x, face.y, 0)).normalized()
    f = Matrix.Rotation(math.radians(az), 3, "Z") @ f
    return (f * math.cos(math.radians(el)) + Vector((0, 0, math.sin(math.radians(el))))).normalized()

STYLE = "clean"
# камера на уровне глаз, нормальный объектив, без завала; разнообразие — крупностью плана и чередованием сторон,
# а не дикими углами. Фон размыт глубиной резкости (apply, dof=True).
CLEAN = {   # крупность → (обход ±°, высота °, объектив мм, доля облёта)
    "xc": ((6, 18), (-3, 6), (45, 60)), "c": ((8, 24), (-2, 8), (38, 52)),
    "m": ((10, 30), (0, 12), (30, 42)), "w": ((10, 35), (8, 28), (22, 30)),
}
def roll_shot(prev, rnd, subj, framing, emphasis=False):
    """Параметры плана. clean: чередуем стороны (лево/право), держим героя анфас-¾ и по центру; wild — старое поведение."""
    if STYLE == "clean":
        (a0, a1), (e0, e1), (l0, l1) = CLEAN.get(framing, CLEAN["c"])
        side = -1 if (prev and prev.get("az", 0) > 0) else 1
        az = side * rnd.uniform(a0, a1); el = rnd.uniform(e0, e1); lens = rnd.uniform(l0, l1)
        az = max(subj.az[0], min(az, subj.az[1])); el = max(subj.el[0], min(el, subj.el[1]))
        lens = max(subj.lens[0], min(lens, subj.lens[1])) if subj.lens != (18, 55) else lens
        kind = rnd.choices(["push", "push_orbit", "pull", "hold", "slide"], [62, 12, 8, 10, 8])[0]
        zoom = min(0.32, math.exp(rnd.gauss(math.log(0.15), 0.35)))
        if emphasis: kind = "push"; zoom = rnd.uniform(0.45, 0.75); az *= 0.3; el = min(el, 4)    # акцент: строго в центр, резкий наезд
        if kind == "pull": zoom = -rnd.uniform(0.08, 0.18)
        if kind == "hold": zoom = rnd.uniform(0.03, 0.06)
        x1 = rnd.uniform(0.25, 0.55); x2 = rnd.uniform(0.5, 0.8); y1 = rnd.uniform(0.0, 0.2); y2 = rnd.uniform(0.9, 1.0)
        roll = rnd.choice([-1, 1]) * rnd.uniform(3, 6) if (framing in ("m", "w") and rnd.random() < 0.12) else 0.0
        return dict(az=az, el=el, lens=lens, roll=roll, kind=kind, zoom=zoom, orbit=rnd.uniform(5, 10) * rnd.choice([-1, 1]),
                    crane=rnd.uniform(-5, 5), slide=rnd.uniform(-0.12, 0.12), bez=(x1, y1, x2, y2), framing=framing)
    return _roll_wild(prev, rnd, subj, framing, emphasis)

def _roll_wild(prev, rnd, subj, framing, emphasis=False):
    for _ in range(40):
        az = rnd.uniform(*subj.az); el = rnd.uniform(*subj.el)
        lens = rnd.choice([rnd.uniform(18, 26), rnd.uniform(26, 40), rnd.uniform(40, subj.lens[1])])
        if prev is None or abs(az - prev["az"]) > 28 or abs(el - prev["el"]) > 22 or abs(lens - prev["lens"]) > 14: break
    kind = rnd.choices(["push", "push_orbit", "crane", "pull", "hold", "slide"], [40, 22, 10, 10, 8, 10])[0]
    zoom = math.exp(rnd.gauss(math.log(0.17), 0.45)); zoom = min(zoom, 0.45)
    if emphasis: kind = "push"; zoom = rnd.uniform(0.4, 0.8)
    if kind == "pull": zoom = -rnd.uniform(0.1, 0.25)
    if kind == "hold": zoom = rnd.uniform(0.02, 0.05)
    x1 = rnd.uniform(0.25, 0.6); x2 = rnd.uniform(0.45, 0.85); y1 = rnd.uniform(0.0, 0.25); y2 = rnd.uniform(0.85, 1.0)
    return dict(az=az, el=el, lens=lens, roll=(rnd.choice([-1, 1]) * rnd.uniform(6, 18) if rnd.random() < 0.35 else 0.0),
                kind=kind, zoom=zoom, orbit=rnd.uniform(10, 26) * rnd.choice([-1, 1]), crane=rnd.uniform(-14, 14),
                slide=rnd.uniform(-0.25, 0.25), bez=(x1, y1, x2, y2), framing=framing)

def _clamp(scene, t, d, dist, r0):
    """Камера не внутри предметов: луч от цели (начиная за пределами головы героя, r0) к камере;
    при попадании в стол/персонажа/стену — ставим камеру перед препятствием. Минимум r0 + 0.3."""
    import bpy
    dist = max(dist, r0 + 0.3)
    dg = bpy.context.evaluated_depsgraph_get()
    hit, loc, *_ = scene.ray_cast(dg, t + d * r0, d, distance=dist - r0)
    if hit: dist = max(r0 + 0.3, (loc - t).length - 0.3)
    return dist

def _cam(scene, subj, P, f, f0, L, base, r0):
    u = (f - f0) / L; e = bezier_ease(u, *P["bez"])
    scene.frame_set(f); t = subj.at(f)
    az = P["az"] + (P["orbit"] * e if P["kind"] == "push_orbit" else 0)
    el = P["el"] + (P["crane"] * e if P["kind"] == "crane" else 0)
    az = max(subj.az[0], min(az, subj.az[1])); el = max(subj.el[0], min(el, subj.el[1]))   # облёт не уводит за голову
    if P["framing"] == "xc": el = max(-25.0, min(el, 28.0)); az = max(-45.0, min(az, 45.0))   # сверхкрупный — лицо, не профиль
    d = _dir(subj.facing(f), az, el)
    if "clampf" in P: dist = max(r0 + 0.3, base / (1 + P["zoom"] * e) * P["clampf"])   # стабильная дистанция на весь план
    else: dist = _clamp(scene, t, d, base / (1 + P["zoom"] * e), r0)
    side = Vector((-d.y, d.x, 0)).normalized() if abs(d.z) < 0.99 else Vector((1, 0, 0))
    p = t + d * dist + (side * P["slide"] * subj.size * (e - 0.5) * 2 if P["kind"] == "slide" else Vector())
    q = (t - p).to_track_quat("-Z", "Y")
    if P["roll"]: q = q @ Quaternion((0, 0, 1), math.radians(P["roll"]))
    return p, q, t

def _visible(scene, p, t, r0):
    """Героя видно: луч от камеры к цели не упирается во что-то раньше, чем в самого героя (и камера не внутри меша)."""
    import bpy
    dg = bpy.context.evaluated_depsgraph_get(); v = t - p; L = v.length
    hit, loc, nrm, *_ = scene.ray_cast(dg, p, v.normalized(), distance=L)
    if not hit: return True
    if nrm.dot(v) > 0: return False                  # попали в изнанку грани — камера ВНУТРИ меша
    return (loc - p).length > max(0.2, L - 0.6 * r0 - 0.1)   # первое попадание — у самого героя, а не козырёк/кузов перед ним

DOF_FSTOP = {"xc": 1.4, "c": 1.6, "m": 1.8, "w": 6.0}     # персонаж ~6 ед. ростом: «метры» сцены крупные → малые числа
def apply(cam, shots, subjects, scene, seed=7, emphasis=(), dof=True, stable=False):
    """emphasis — номера планов (по порядку) с сильным наездом на акцент.
    На каждый план — до 14 попыток ракурса: принимаем первый, где героя видно в начале, середине и конце плана."""
    rnd = random.Random(seed); prev = None
    cam.rotation_mode = "QUATERNION"; bad = 0
    for si, (f0, f1, name) in enumerate(shots):
        if stable: rnd = random.Random(seed * 1000003 + f0)            # ракурс плана зависит только от его начала
        sname, _, framing = name.partition(":"); subj = subjects[sname]; framing = framing or "c"
        L = max(1, f1 - f0); r0 = subj.size * 0.95
        ok = False
        for fr in [framing] + [x for x in ("m", "w") if FRAMING[x] > FRAMING[framing]]:   # не вышло — план общее
            for attempt in range(14):
                P = roll_shot(prev, rnd, subj, fr, si in emphasis)
                if fr == "xc": P["el"] = max(-25.0, min(P["el"], 28.0))   # сверхкрупный: не из-под подбородка и не с макушки
                base = FRAMING[fr] * subj.size * (P["lens"] / 35.0)
                chk = [_cam(scene, subj, P, f, f0, L, base, r0) for f in (f0, (f0 + f1) // 2, f1)]
                squeezed = (chk[0][0] - chk[0][2]).length < 0.6 * base     # препятствие прижало камеру к герою
                if not squeezed and all(_visible(scene, c[0], c[2], r0) for c in chk):
                    ok = True; break
            if ok: break
        if not ok and STYLE == "clean":                   # запасной вариант: свободные ракурсы v2, только если чистый не нашёлся
            for attempt in range(20):
                P = _roll_wild(prev, rnd, subj, "m"); base = FRAMING["m"] * subj.size * (P["lens"] / 35.0)
                chk = [_cam(scene, subj, P, f, f0, L, base, r0) for f in (f0, (f0 + f1) // 2, f1)]
                if (chk[0][0] - chk[0][2]).length >= 0.6 * base and all(_visible(scene, c[0], c[2], r0) for c in chk): ok = True; break
        if not ok: bad += 1
        prev = P
        # защита от стен — ОДИН коэффициент на весь план (по самому тесному кадру): без скачков дистанции посреди плана
        fac = 1.0
        for f in range(f0, f1 + 1, 3):
            pp, _, tt0 = _cam(scene, subj, P, f, f0, L, base, r0)
            u = (f - f0) / L; want = base / (1 + P["zoom"] * bezier_ease(u, *P["bez"]))
            fac = min(fac, (pp - tt0).length / max(1e-3, want))
        P["clampf"] = max(0.35, fac)
        for f in range(f0, f1 + 1):
            p, q, tt = _cam(scene, subj, P, f, f0, L, base, r0)
            cam.location = p; cam.rotation_quaternion = q; cam.data.lens = P["lens"]
            cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f)
            cam.data.keyframe_insert("lens", frame=f)
            if dof:                                       # глубина резкости: фокус на герое, фон мягким пятном
                cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (tt - p).length
                cam.data.dof.aperture_fstop = DOF_FSTOP.get(P["framing"], 2.0)
                cam.data.dof.keyframe_insert("focus_distance", frame=f); cam.data.dof.keyframe_insert("aperture_fstop", frame=f)
    # ключи камеры — СТУПЕНЬКОЙ: иначе смаз в движении на первом кадре плана берёт камеру «на лету» из предыдущего
    import act as _A
    for idb in (cam, cam.data, getattr(cam.data, "dof", None)):
        ad = getattr(idb, "animation_data", None)
        if ad and ad.action:
            for fc in _A._fcurves(ad.action):
                for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
    print("AUTOCAM shots", len(shots), "without clear view:", bad)
    scene.frame_start = shots[0][0]; scene.frame_end = shots[-1][1]
