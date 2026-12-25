# epkit.py — общий движок эпизода.
# Всё общее — здесь: аргументы, сцена, помощники персонажей/реквизита, план склеек, автокамера, ручные планы, хук,
# проверка «камера воткнулась» (JAM) и рендер только своих планов.
#   import epkit as E; E.init(__file__); from epkit import *
#   blender -b -P <ep>/animate.py -- <out_dir> <loc> [res%=50] [spp=16] [mode]
#   mode: ""      — автокамера + ручные планы → <EP>_<loc>.blend → рендер всех своих планов
#         dry     — то же без рендера + JAM-проверка (быстро ловит камеру в стене/персонаже ДО рендера)
#         hook    — хук по HOOK_SHOTS (кадры h0001…), слова из voice/hook_words.json
#         shots:k1,k2 — перерендер только глобальных планов k1,k2;  frames:a,b — отдельные кадры
import bpy, math, os, sys, json, time
from mathutils import Vector, Quaternion
ST = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ST, "tools")); sys.path.insert(0, os.path.join(ST, "sets"))
import cast, factory as F, act as A, autocam as AC, vfx
import setkit as K
V = Vector; T0 = time.time()
import settings
FPS = 30
HERE = OUT = LOC = MODE = EP = None; RES = 50; SPP = 16
W = []; END = NF = 0; sc = BG = sun = None
MANUAL = {}          # глобальный № плана → fn(i, u) -> (pos, quat, lens): планы, поставленные руками поверх автокамеры
STABLE = True
HOOK_SHOTS = {}      # слово хука → (кадр сцены, fn(i, u) -> (pos, quat, lens)); заполняют блоки локаций
SUB = {}             # имя Subject → autocam.Subject; заполняют блоки локаций
SHOTS = []; MY = []


def tick(msg): print(f"[{time.time() - T0:6.1f}s] {msg}", flush=True)


def FW(i): return round(W[i]["t0"] * FPS) + 1                  # кадр начала слова i (1-based)


def init(ep_file, sky=(140, 195, 255), sky_strength=0.9):
    """Аргументы командной строки, слова голоса, пустая сцена с небом и солнцем."""
    global HERE, OUT, LOC, RES, SPP, MODE, EP, W, END, NF, sc, BG, sun
    HERE = os.path.dirname(os.path.abspath(ep_file)); EP = os.path.basename(HERE).split("-")[0]
    argv = sys.argv[sys.argv.index("--") + 1:]
    OUT = os.path.abspath(argv[0]); os.makedirs(OUT, exist_ok=True); LOC = argv[1]
    RES = int(argv[2]) if len(argv) > 2 else 50; SPP = int(argv[3]) if len(argv) > 3 else 16
    MODE = argv[4] if len(argv) > 4 else ""
    W = json.load(open(os.path.join(HERE, "voice", "words.json"), encoding="utf8"))
    END = round(W[-1]["t1"] * FPS) + 1 + 4                    # обрыв через 4 кадра после последнего слова
    NF = END + 8
    bpy.ops.wm.read_factory_settings(use_empty=True); cast.reset_caches()
    sc = bpy.context.scene; sc.render.fps = FPS
    Wd = bpy.data.worlds.new("W"); sc.world = Wd; Wd.use_nodes = True
    BG = next(n for n in Wd.node_tree.nodes if n.type == "BACKGROUND"); BG.inputs[0].default_value = cast.srgb(*sky); BG.inputs[1].default_value = sky_strength
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sc.collection.objects.link(sun)
    sun.data.energy = 4.0; sun.data.angle = math.radians(3); sun.data.color = (1.0, 0.95, 0.86); sun.rotation_euler = (math.radians(50), 0, math.radians(-28))


# ------------------------------------------------------------------ помощники
def R_(x): return (x.get("root") or x.get("pivot")) if isinstance(x, dict) else x
def pt(x): return (x.matrix_world.translation.copy() if hasattr(x, "matrix_world") else V(x))


def norm(D_, keys):
    """Метки сета (объекты) → точки; объект остаётся в D_[k+'_obj']."""
    bpy.context.view_layer.update()
    for k_ in keys:
        if k_ in D_ and not isinstance(D_[k_], (dict, list)): D_[k_ + "_obj"] = D_[k_]; D_[k_] = pt(D_[k_])


def seq(who): return (os.path.join(HERE, "faces", who, "face_0001.png"), NF)


def char(who, role, at, yaw=0.0, spec=None):
    """Персонаж фабрики с мимикой faces/<who>/ (tools/faces_story.py). spec — свой словарь вместо F.ROLES[role]."""
    sp = spec or F.ROLES[role]; fs = seq(who)
    if os.path.exists(fs[0]): J = F.build(sp, pt(at), face_seq=fs, joints=True)
    else:                                                                         # массовка без дорожки мимики — статичное лицо
        fc = sp.get("face", "smile"); fc = fc if os.path.exists(os.path.join(F.FACES, fc + ".png")) else "smile"
        J = F.build(sp, pt(at), face=fc, joints=True)
    if yaw: J["root"].rotation_quaternion = A.q(0, 0, yaw)
    for path in ("location", "rotation_quaternion"):
        J["root"].keyframe_insert(path, frame=0); A._interp(J["root"], path, 0, "CONSTANT")
    return J


def _fc_eval(o, path, idx, f, default):
    ad = o.animation_data
    if ad and ad.action:
        for fc in A._fcurves(ad.action):
            if fc.data_path == path and fc.array_index == idx: return fc.evaluate(f)
    return default


def tp(J, f, loc, yaw=0.0, extra=None):
    """Переставить персонажа (новая точка/поза корня) без проезда: удержание до f−1, на f — новое."""
    r = J["root"]
    for path, n in (("location", 3), ("rotation_quaternion", 4)):
        cur = [_fc_eval(r, path, i, f - 1, getattr(r, path)[i]) for i in range(n)]
        setattr(r, path, cur); r.keyframe_insert(path, frame=max(0, f - 1)); A._interp(r, path, max(0, f - 1), "CONSTANT")
    r.location = pt(loc); r.rotation_quaternion = A.q(0, 0, yaw) @ (extra or Quaternion()); r.keyframe_insert("location", frame=f)
    r.keyframe_insert("rotation_quaternion", frame=f); A._interp(r, "location", f, "CONSTANT"); A._interp(r, "rotation_quaternion", f, "CONSTANT")


def hp(J): return J["head"].matrix_world.translation.copy()


def hold_obj(obj, J, f0, f1, side="R", off=V((0, -0.4, -0.9))):
    """Предмет в руке: прикреплён к локтю (низ руки) в позе покоя; вне [f0, f1] скрыт (масштаб 0)."""
    o = R_(obj); jt = J.get("elbow" + side) or J["shoulder" + side]
    if o.get("held_by") != jt.name:
        bpy.context.view_layer.update(); o.parent = None
        o.location = jt.matrix_world.translation + V(off); bpy.context.view_layer.update()
        cast.keep_parent(o, jt); o["held_by"] = jt.name; o["base_scale"] = list(o.scale)
    s = tuple(o.get("base_scale", (1, 1, 1)))
    if f0 > 1 and not o.get("_hid0"): A.scale(o, 1, (0, 0, 0), "CONSTANT"); o["_hid0"] = 1
    A.scale(o, f0, s, "CONSTANT"); A.scale(o, f1 + 1, (0, 0, 0), "CONSTANT")


def vis(obj, f, on):
    o = R_(obj); s = tuple(o.get("base_scale", o.scale)) if on else (0, 0, 0); A.scale(o, f, s, "CONSTANT")


def show_from(obj, f):
    o = R_(obj); o["base_scale"] = list(o.scale); A.scale(o, 1, (0, 0, 0), "CONSTANT"); A.scale(o, f, tuple(o["base_scale"]), "CONSTANT")


_SWAP = {}
def swap(obj, frame, path):
    """Смена картинки экрана по кадру: копия плоскости на каждое состояние. Невидимые копии спрятаны на 5 см ЗА
    плоскостью (в корпус телефона/табло), а не масштабом 0: скачок масштаба + смаз в движении давал белые вспышки.
    НЕ менять картинки из frame_change-хендлера во время рендера — падение Blender."""
    o = obj if hasattr(obj, "data") else R_(obj)
    lst = _SWAP.setdefault(o.name, [(1, o)])
    c = o.copy(); c.data = o.data.copy(); sc.collection.objects.link(c)
    mm = K.img_mat(f"{o.name}_sw{len(lst)}", path, emit=0.6); mm = mm[0] if isinstance(mm, tuple) else mm
    c.data.materials.clear(); c.data.materials.append(mm)
    lst.append((frame, c)); lst.sort(key=lambda x: x[0])
    base = o.get("swap_base"); base = V(base) if base else o.location.copy(); o["swap_base"] = list(base)
    n = (o.matrix_basis.to_3x3() @ V((0, 0, 1))).normalized()          # лицевая сторона плоскости (к зрителю)
    back = base - n * 0.05
    for i, (f0, ob) in enumerate(lst):
        f1 = lst[i + 1][0] if i + 1 < len(lst) else None
        if ob.animation_data: ob.animation_data_clear()
        ob.scale = o.scale
        ob.location = back; ob.keyframe_insert("location", frame=0)
        ob.location = base; ob.keyframe_insert("location", frame=f0)
        if f1: ob.location = back; ob.keyframe_insert("location", frame=f1)
        for fc in A._fcurves(ob.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"


def follow(J, off=V((0, 0, 0))):
    def f_(fr):
        sc.frame_set(int(fr)); return hp(J) + off
    return f_


def facing(J):
    """Куда смотрит голова (ось −Y головы) — для Subject(face=facing(J)): автокамера всегда спереди, не в затылок."""
    def f_(fr):
        sc.frame_set(int(fr)); return J["head"].matrix_world.to_3x3() @ V((0, -1, 0))
    return f_


def obj_t(o, off=V((0, 0, 0))):
    def f_(fr):
        sc.frame_set(int(fr)); return R_(o).matrix_world.translation + off
    return f_


def world_col(f, rgb, s):
    """Ключ цвета/силы неба на кадре f (ночь, космос, другая планета)."""
    BG.inputs[0].default_value = cast.srgb(*rgb); BG.inputs[1].default_value = s
    BG.inputs[0].keyframe_insert("default_value", frame=f); BG.inputs[1].keyframe_insert("default_value", frame=f)


# ------------------------------------------------------------------ ручные камеры (для MANUAL и HOOK_SHOTS)
def ease(u): return u * u * (3 - 2 * u)


def look(p, t_, lens, roll=0.0):
    q = (V(t_) - V(p)).to_track_quat("-Z", "Y")
    if roll: q = q @ Quaternion((0, 0, 1), math.radians(roll))
    return V(p), q, lens


def push(p0, t0, lens, d=1.2):
    """Статичный план с лёгким наездом на d ед. к цели (разгон/торможение)."""
    p0, t0 = V(p0), V(t0)
    return lambda i, u: look(p0 + (t0 - p0).normalized() * d * ease(u), t0, lens)


def nudge(d):
    """Тот же ракурс автокамеры, сдвинутый вперёд по оси взгляда на d (мимо дерева/косяка у объектива)."""
    def fn(i, u):
        M = sc.camera.matrix_world
        return M.translation + (M.to_3x3() @ V((0, 0, -1))).normalized() * d, sc.camera.rotation_quaternion.copy(), sc.camera.data.lens
    return fn


def face_cam(J, dist=3.4, lens=35, dz=0.0, side=0.0, d=0.5, at=None):
    """Крупно лицо ПО НАПРАВЛЕНИЮ ВЗГЛЯДА головы (ось −Y головы), с наездом на d: лекарство от JAM на крупных лицах,
    когда автокамера стоит в торсе/руке соседа. at — кадр позы (иначе текущий кадр плана)."""
    def fn(i, u):
        if at is not None: sc.frame_set(at)
        M = J["head"].matrix_world; h = M.translation.copy()
        fwd = (M.to_3x3() @ V((0, -1, 0))).normalized(); rt = (M.to_3x3() @ V((1, 0, 0))).normalized()
        p = h + fwd * (dist - d * ease(u)) + rt * side + V((0, 0, dz))
        return look(p, h + V((0, 0, 0.1)), lens)
    return fn


def emo_cam(J, dist=6.2, lens=50, fstop=1.2, d=0.7, side=0.6, dz=-0.7, at=None):
    """The big emotion close-up: long lens, slightly below the eyes, the face fills the top half of the frame, the background melts.
    MANUAL[shot_at(w)] = emo_cam(hero). Label such a shot :c in the plan."""
    s = J["B"]["s"]
    def fn(i, u):
        if at is not None: sc.frame_set(at)
        M = J["head"].matrix_world; h = M.translation.copy()
        fwd = (M.to_3x3() @ V((0, -1, 0))).normalized(); rt = (M.to_3x3() @ V((1, 0, 0))).normalized()
        return look(h + fwd * (dist - d * ease(u)) * s + rt * side * s + V((0, 0, dz * s)), h + V((0, 0, -0.05 * s)), lens)
    fn.fstop = fstop
    return fn


# ------------------------------------------------------------------ план склеек (одинаковый во всех локациях)
PEAK = {"scream", "shock", "scared", "cry", "laugh", "angry", "surprised", "excited", "disgust"}


def staging_check():
    """Writes staging_check.txt: is every strong emotion seen in a close shot, and how much of the video is close. The rules in DIRECTING.md read it."""
    path = os.path.join(HERE, "faces_w.json"); miss = []; n = 0
    if not os.path.exists(path): return
    tracks = json.load(open(path, encoding="utf8"))
    for who, tr in tracks.items():
        if who.startswith(("_", "hook")) or not isinstance(tr, list): continue
        for row in tr:
            if row[1] not in PEAK or row[0] >= len(W): continue
            n += 1; f = FW(row[0]); labs = [lab for a, b, lab in SHOTS if a <= f + 6 and f <= b]
            if not any(lab.endswith((":c", ":xc")) for lab in labs): miss.append(f"word {row[0]} {who} {row[1]} in {labs[0] if labs else '?'}")
    frames = sum(b - a + 1 for a, b, _ in SHOTS) or 1; close = sum(b - a + 1 for a, b, lab in SHOTS if lab.endswith((":c", ":xc"))); wide = sum(b - a + 1 for a, b, lab in SHOTS if lab.endswith(":w"))
    text = f"STAGING strong_emotions={n} not_in_close={len(miss)} close={100 * close // frames}% wide={100 * wide // frames}%\n" + "".join(f"NOT_CLOSE {m}\n" for m in miss)
    open(os.path.join(HERE, "staging_check.txt"), "w", encoding="utf8").write(text); print(text.splitlines()[0], flush=True)


def plan(beats, subj_loc, hero_loc, seed=3, anchor_stop=False):
    """beats → глобальный список планов; shots.json = [[f0, f1, subj:framing, loc], …]; MY = свои планы локации.
    hero_loc: [(кадр, loc), …] — где герой, для всего, чего нет в subj_loc."""
    global SHOTS, MY
    SHOTS = AC.plan(W, beats, FPS, seed=seed, stable=STABLE, anchor_stop=anchor_stop); SHOTS[-1] = (SHOTS[-1][0], END, SHOTS[-1][2])
    def k_loc(f): return [l for f0, l in hero_loc if f0 <= f][-1]
    def s_loc(f0, name): return subj_loc.get(name.split(":")[0]) or k_loc(f0)
    json.dump([[a, b, n, s_loc(a, n)] for a, b, n in SHOTS], open(os.path.join(HERE, "shots.json"), "w"))
    MY = [(k, s) for k, s in enumerate(SHOTS) if s_loc(s[0], s[2]) == LOC]
    tick(f"{LOC}: {len(MY)} of {len(SHOTS)} shots"); staging_check()
    return SHOTS


def shot_at(w, off=0):
    """Глобальный № плана, в который попадает слово w (кадр FW(w)+off) — для MANUAL[...] без ручного счёта."""
    f = FW(w) + off
    return next(k for k, (a, b, _) in enumerate(SHOTS) if a <= f <= b)


# ------------------------------------------------------------------ JAM: камера воткнулась (луч по оси + 4 угла < 0.6 ед.)
def refocus(cam, shots_k):
    """Фокус по лучу из центра кадра. Ручные планы сами не ставят focus_distance, а у автокамеры фокус на центре головы,
    а лицо ближе на ~0.7 → при f/0.8 мыло.
    Ручные и крупные (:c, :xc) планы: фокус = первое видимое попадание луча (скрытые/нулевые объекты пропускаются)."""
    cam.data.dof.use_dof = True; n = 0
    for k, (a, b, lab) in shots_k:
        man = bool(MANUAL.get(k))
        if not (man or lab.endswith((":c", ":xc"))): continue
        for f in range(a, b + 1):
            sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
            o = cam.matrix_world.translation.copy(); d = (cam.matrix_world.to_3x3() @ V((0, 0, -1))).normalized(); dist = None; p0 = o
            for _ in range(6):
                hit, loc, _n, _i, ob, _m = sc.ray_cast(dg, p0, d, distance=800)
                if not hit: break
                if ob.hide_render or min(abs(x) for x in ob.matrix_world.to_scale()) < 1e-4: p0 = loc + d * 0.02; continue
                dist = (loc - o).length; break
            old = cam.data.dof.focus_distance
            if dist is None: continue
            if not man and dist < 0.3 * old: continue                # луч упёрся в что-то у камеры — оставить фокус автокамеры
            cam.data.dof.focus_distance = dist if man else min(old, dist)
            cam.data.dof.keyframe_insert("focus_distance", frame=f); n += 1
    for fc in A._fcurves(cam.data.animation_data.action):     # только dof.*: в Blender 5 action общий с объектом камеры —
        if not fc.data_path.startswith("dof."): continue
        for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
    print("REFOCUS keys", n)


def jam_check(shots_k, min_dist=0.6, ignore=()):
    out = []
    for k, (a, b, lab) in shots_k:
        worst = None
        for f in (a, (a + b) // 2, b):
            sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); M = sc.camera.matrix_world; p = M.translation.copy()
            for dd in ((0, 0, -1), (0.3, 0.4, -1), (-0.3, 0.4, -1), (0.3, -0.4, -1), (-0.3, -0.4, -1)):
                v = (M.to_3x3() @ V(dd)).normalized(); r = sc.ray_cast(dg, p, v, distance=50)
                if r[0] and not any(s in r[4].name for s in ignore):
                    dist = (r[1] - p).length
                    if worst is None or dist < worst[0]: worst = (dist, f, r[4].name, dd == (0, 0, -1))
        if worst and worst[0] < min_dist:
            out.append(k); print("JAM", k, a, b, lab, f"{worst[0]:.2f}", worst[2], "frame", worst[1], "center" if worst[3] else "corner", flush=True)
    print("JAM_TOTAL", LOC, len(out), ",".join(map(str, out)))
    return out


# ------------------------------------------------------------------ камера, рендер, режимы
def run(punch=(), hook_order=None, motion_blur=0.4):
    """Всё после блоков локаций: камера (хук/автокамера/ручные), JAM-проверка, .blend, рендер своих планов."""
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.clip_start = 0.1; cam.data.clip_end = 8000
    try: sc.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError: sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1440; sc.render.resolution_percentage = RES
    for attr, val in (("taa_render_samples", SPP), ("use_shadows", True), ("use_raytracing", True)):
        if hasattr(sc.eevee, attr):
            try: setattr(sc.eevee, attr, val)
            except Exception: pass
    sc.view_settings.view_transform = "Standard"; sc.render.image_settings.file_format = "PNG"
    vfx.motion_blur(sc, motion_blur)
    if settings.LOOK == "rich":                            # the rich picture, the default; my/.env can say LOOK=classic
        import look; look.apply(sc)

    if MODE == "hook":
        HW = json.load(open(os.path.join(HERE, "voice", "hook_words.json"), encoding="utf8"))
        HEND = round((HW[-1]["t1"] + 0.16) * FPS)
        order = hook_order or sorted(HOOK_SHOTS)
        starts = [round(HW[w]["t0"] * FPS) for w in order] + [HEND]
        cam.rotation_mode = "QUATERNION"
        for k, w in enumerate(order):
            if w not in HOOK_SHOTS or (os.environ.get("HOOK_W") and str(w) not in os.environ["HOOK_W"].split(",")): continue   # HOOK_W=0,7 — только эти планы хука
            s0, fn = HOOK_SHOTS[w]; n_fr = starts[k + 1] - starts[k]
            for i in range(n_fr):
                u = i / max(1, n_fr - 1); sc.frame_set(s0 + i); p_, q_, lens = fn(i, u)
                cam.location = p_; cam.rotation_quaternion = q_; cam.data.lens = lens
                sc.frame_set(s0 + i); sc.render.filepath = os.path.join(OUT, f"h{starts[k] + 1 + i:04d}"); bpy.ops.render.render(write_still=True)
        print("HOOK_DONE", HEND); return

    myshots = [s for _, s in MY]
    emph = {k for k, (a, b, _) in enumerate(myshots) for w in punch if a <= FW(w) <= b}
    if settings.LOOK == "rich": AC.DOF_FSTOP.update(xc=1.1, c=1.2)    # close shots: the background melts, the face stands out
    AC.apply(cam, myshots, SUB, sc, seed=5 + len(LOC), emphasis=emph, stable=STABLE)
    def key_shot(a, b, fn, fstop=None):
        if fstop is None: fstop = getattr(fn, "fstop", 2.2 if settings.LOOK == "rich" else 8.0)    # hand-placed shots keep the blurred background too
        vals = []
        for f in range(a, b + 1):                          # сначала посчитать (nudge читает текущую камеру), потом ключевать
            sc.frame_set(f); vals.append((f, fn(f - a, (f - a) / max(1, b - a))))
        for f, (p_, q_, lens) in vals:
            cam.location = p_; cam.rotation_quaternion = q_; cam.data.lens = lens; cam.data.dof.aperture_fstop = fstop
            cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_quaternion", frame=f)
            cam.data.keyframe_insert("lens", frame=f); cam.data.dof.keyframe_insert("aperture_fstop", frame=f)
        for idb in (cam, cam.data):                        # dof.* — ключи в action камеры-данных; CONSTANT — без смаза склейки
            for fc in A._fcurves(idb.animation_data.action):
                for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
    def _same(f1, f2):                                     # та же ручная камера (тот же код и те же параметры)?
        if f1 is f2: return True
        if getattr(f1, "__code__", None) is None or f1.__code__ is not getattr(f2, "__code__", None): return False
        try: return [c.cell_contents for c in (f1.__closure__ or ())] == [c.cell_contents for c in (f2.__closure__ or ())]
        except Exception: return False
    groups = []
    for k, (a, b, lab) in MY:
        fn = MANUAL.get(k)
        if not fn: continue
        if groups and groups[-1][2] == lab and groups[-1][1] + 1 == a and _same(groups[-1][3], fn): groups[-1][1] = b
        else: groups.append([a, b, lab, fn])
    for a, b, lab, fn in groups: key_shot(a, b, fn)
    print("MANUAL groups", len(groups), "merged", sum(1 for k, _ in MY if MANUAL.get(k)) - len(groups))
    tick("camera keyed")
    if MODE in ("", "dry") or MODE.startswith("shots:"):  # автолечение JAM у планов автокамеры: шаг вперёд по оси взгляда ×3
        for k in [k for k in jam_check(MY) if k not in MANUAL]:
            a, b, lab = SHOTS[k]
            for step in range(3):
                key_shot(a, b, nudge(0.8), fstop=cam.data.dof.aperture_fstop)
                if not jam_check([(k, (a, b, lab))]): print("JAM_FIXED", k, "nudge", 0.8 * (step + 1)); break
    for k, (a, b, _) in MY:                                # fn.smooth = True: камера едет за быстрым героем — LINEAR внутри плана,
        if getattr(MANUAL.get(k), "smooth", False):        # иначе при motion blur герой смазан (камера стоит между кадрами)
            for idb in (cam, cam.data):
                for fc in A._fcurves(idb.animation_data.action):
                    for kp in fc.keyframe_points:
                        if a <= kp.co.x < b: kp.interpolation = "LINEAR"
    refocus(cam, MY)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, f"{EP}_{LOC}.blend"))
    if MODE == "dry":
        jam_check(MY); print("DRY_DONE"); return
    ranges = []
    for a, b, _ in myshots:
        if ranges and a == ranges[-1][1] + 1: ranges[-1][1] = b
        else: ranges.append([a, b])
    if MODE.startswith("shots:"):
        want = {int(x) for x in MODE[6:].split(",")}; ranges = [[a, b] for k, (a, b, _) in MY if k in want]
    if MODE == "mid":
        ranges = [[(a + b) // 2, (a + b) // 2] for a, b, _ in myshots]
    if MODE.startswith("frames:"):
        want = [int(x) for x in MODE[7:].split(",")]; ranges = [[f, f] for f in want if any(a <= f <= b for a, b in ranges)]
    sc.render.filepath = os.path.join(OUT, "f")
    for a, b in ranges:
        sc.frame_start, sc.frame_end = a, b; bpy.ops.render.render(animation=True)
    tick(f"rendered {sum(b - a + 1 for a, b in ranges)} frames"); print("RENDER_DONE")
