# Суставы — пустышки с rotation_mode QUATERNION (J["shoulderR/L"], J["hipR/L"], J["neck"], J["torso"], J["root"]).
# Руки висят вдоль −Z; персонаж смотрит в −Y. Поворот плеча вокруг X на −110…−140° — рука вперёд-вверх (ко рту).
import bpy, math
from mathutils import Vector, Euler, Quaternion

def q(x=0, y=0, z=0): return Euler((math.radians(x), math.radians(y), math.radians(z))).to_quaternion()

def rot(o, f, x=0, y=0, z=0, interp=None):
    o.rotation_quaternion = q(x, y, z); o.keyframe_insert("rotation_quaternion", frame=f)
    if interp: _interp(o, "rotation_quaternion", f, interp)

def loc(o, f, v, interp=None):
    o.location = Vector(v); o.keyframe_insert("location", frame=f)
    if interp: _interp(o, "location", f, interp)

def scale(o, f, s, interp=None):
    o.scale = (s, s, s) if isinstance(s, (int, float)) else s; o.keyframe_insert("scale", frame=f)
    if interp: _interp(o, "scale", f, interp)

def _interp(o, path, f, mode):
    ad = o.animation_data
    if not ad or not ad.action: return
    for fc in _fcurves(ad.action):
        if fc.data_path == path:
            for kp in fc.keyframe_points:
                if abs(kp.co.x - f) < 0.5: kp.interpolation = mode

def _fcurves(action):
    if hasattr(action, "fcurves") and action.fcurves is not None:
        try: return list(action.fcurves)
        except TypeError: pass
    out = []                                         # Blender 5: слоистые экшены
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for cb in strip.channelbags: out.extend(cb.fcurves)
    return out

def hold(o, f, path="rotation_quaternion"):
    """Зафиксировать текущее значение ключом (перед новым движением)."""
    o.keyframe_insert(path, frame=f)

def pose(J, f, **joints):
    """pose(J, f, shoulderR=(x,y,z), neck=(…), torso=(…), …) — один ключ позы."""
    for k, v in joints.items(): rot(J[k], f, *v)

REST = dict(shoulderR=(0, 0, 0), shoulderL=(0, 0, 0), neck=(0, 0, 0), torso=(0, 0, 0), hipR=(0, 0, 0), hipL=(0, 0, 0))
def rest(J, f): pose(J, f, **REST)

# ---------------------------------------------------------------- действия
def idle(J, f0, f1, amp=2.0, period=36, phase=0):
    """Живое ожидание: лёгкое покачивание торса и головы (персонаж не замирает)."""
    f = f0
    while f <= f1:
        s = math.sin((f + phase) / period * 2 * math.pi)
        rot(J["torso"], f, s * amp * 0.5, 0, s * amp); rot(J["neck"], f, -s * amp * 0.6, 0, -s * amp * 0.8)
        f += period // 2

def bite(J, f, side="R", dur=10):
    """Рука ко рту и обратно (кусает)."""
    sh = J["shoulder" + side]; sy = 18 if side == "R" else -18
    rot(sh, f, 0, 0, 0); rot(sh, f + dur // 2, -125, sy, 0); rot(sh, f + dur, -20, 0, 0)
    rot(J["neck"], f + dur // 2, 8, 0, 0); rot(J["neck"], f + dur, 0, 0, 0)

def chomp(J, f, n=3, gap=5, amp=10):
    """Жевание: кивки головой."""
    for i in range(n):
        rot(J["neck"], f + i * gap, amp, 0, 0); rot(J["neck"], f + i * gap + gap // 2, -2, 0, 0)

def arms_up(J, f, dur=6, spread=150):
    rot(J["shoulderR"], f, 0, 0, 0); rot(J["shoulderL"], f, 0, 0, 0)
    rot(J["shoulderR"], f + dur, 0, spread, 0); rot(J["shoulderL"], f + dur, 0, -spread, 0)

def fall_forward(J, f, dur=12, angle=72):
    """Падает лицом вперёд (на стол): торс вперёд, руки разлетаются."""
    rot(J["torso"], f, 0, 0, 0); rot(J["torso"], f + dur, -angle, 0, 0)
    rot(J["shoulderR"], f + dur, -60, 30, 0); rot(J["shoulderL"], f + dur, -60, -30, 0); rot(J["neck"], f + dur, -15, 0, 0)

def throw(J, f, side="R", dur=8):
    sh = J["shoulder" + side]
    rot(sh, f, -40, 0, 0); rot(sh, f + dur // 2, -170, 0, 0); rot(sh, f + dur, -80, 0, 0)
    rot(J["torso"], f, 0, 0, 10 if side == "R" else -10); rot(J["torso"], f + dur, 0, 0, -12 if side == "R" else 12)

def knuckles(J, f, dur=12):
    """Хрустит пальцами: руки вперёд, сводит кисти, два толчка."""
    for k, s in (("shoulderR", 1), ("shoulderL", -1)):
        rot(J[k], f, 0, 0, 0); rot(J[k], f + 4, -85, s * 28, 0); rot(J[k], f + 7, -95, s * 22, 0); rot(J[k], f + dur, -85, s * 28, 0)

def pat(J, f, side="L", dur=10):
    sh = J["shoulder" + side]; sy = -50 if side == "L" else 50
    rot(sh, f, 0, 0, 0); rot(sh, f + dur // 2, -70, sy, 0); rot(sh, f + dur // 2 + 3, -60, sy, 0); rot(sh, f + dur, -70, sy, 0)

def point(J, f, side="R", dur=6, x=-90, y=0):
    rot(J["shoulder" + side], f, 0, 0, 0); rot(J["shoulder" + side], f + dur, x, y, 0)

def to_mouth(obj, f0, f1, mouth_world, shrink=True):
    """Предмет летит ко рту и исчезает (проглотил)."""
    loc(obj, f0, obj.location.copy()); scale(obj, f0, obj.scale.copy())
    loc(obj, f1, mouth_world); scale(obj, f1, 0.0 if shrink else obj.scale.copy())

def arc(obj, f0, f1, p0, p1, h=4.0, spin=720, steps=6):
    """Полёт по дуге (бросок), с вращением."""
    p0, p1 = Vector(p0), Vector(p1)
    for i in range(steps + 1):
        u = i / steps; p = p0.lerp(p1, u) + Vector((0, 0, 4 * h * u * (1 - u)))
        loc(obj, round(f0 + (f1 - f0) * u), p, "LINEAR")
        rot(obj, round(f0 + (f1 - f0) * u), spin * u * 0.3, 0, spin * u, "LINEAR")

def hide(obj, f, dur=2):
    scale(obj, f - dur, obj.scale.copy()); scale(obj, f, 0.0)

def show(obj, f, s=1.0, dur=3):
    scale(obj, f - dur, 0.0); scale(obj, f, s)

# ---------------------------------------------------------------- действия на сгибах (factory.build(..., joints=True))
# Знаки: плечо X− — рука вперёд/вверх; локоть X− — предплечье вперёд/вверх (сгиб); бедро X− — бедро вперёд; колено X+ — голень назад.
def has_joints(J): return "elbowR" in J

def yaw_to(d):
    """Поворот корня (вокруг Z, градусы), чтобы персонаж смотрел по направлению d (по умолчанию он смотрит в −Y)."""
    return math.degrees(math.atan2(d[0], -d[1]))

def locomote(J, f0, f1, p0, p1, run=False, face=True):
    """Ходьба/бег из p0 в p1 за [f0, f1]: корень едет по прямой, ноги и руки в противофазе, на беге наклон и высокие колени.
    Ключи корня (location, rotation) и суставов ног/рук/торса — на каждом полушаге."""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    period = 10 if run else 16; hip = 48 if run else 26; knee = 95 if run else 45; arm = 55 if run else 22; elb = -95 if run else -25
    lean = -14 if run else -3
    if face and d.length > 1e-3:
        J["root"].rotation_quaternion = q(0, 0, yaw_to(d)); J["root"].keyframe_insert("rotation_quaternion", frame=f0)
    loc(J["root"], f0, p0, "LINEAR"); loc(J["root"], f1, p1, "LINEAR")
    f = f0; ph = 0
    while f <= f1:
        s = 1 if ph % 2 == 0 else -1
        rot(J["hipR"], f, -hip * s, 0, 0); rot(J["hipL"], f, hip * s, 0, 0)
        if has_joints(J):
            rot(J["kneeR"], f, knee if s < 0 else 8, 0, 0); rot(J["kneeL"], f, knee if s > 0 else 8, 0, 0)
            rot(J["elbowR"], f, elb, 0, 0); rot(J["elbowL"], f, elb, 0, 0)
        rot(J["shoulderR"], f, arm * s, 0, 0); rot(J["shoulderL"], f, -arm * s, 0, 0)
        rot(J["torso"], f, lean, 0, 4 * s)
        # подскок на шаге: корень чуть выше на середине полушага
        mid = f + period // 4
        if mid < f1:
            u = (mid - f0) / max(1, f1 - f0); loc(J["root"], mid, p0.lerp(p1, u) + Vector((0, 0, 0.35 if run else 0.12)))
        f += period // 2; ph += 1
    rest_limbs(J, f1 + 1)

def rest_limbs(J, f):
    for k in ("hipR", "hipL", "shoulderR", "shoulderL", "torso"): rot(J[k], f, 0, 0, 0)
    if has_joints(J):
        for k in ("kneeR", "kneeL", "elbowR", "elbowL"): rot(J[k], f, 0, 0, 0)

def jump(J, f, h=3.0, dur=14):
    """Присел → прыжок вверх (руки вверх) → приземлился.
    База — позиция корня НА КАДРЕ f (не текущего кадра сцены: иначе персонаж «прыгал» к z=200 и улетал)."""
    bpy.context.scene.frame_set(f); base = J["root"].location.copy()
    loc(J["root"], f, base); loc(J["root"], f + 4, base - Vector((0, 0, 0.5)))
    if has_joints(J):
        for k in ("hipR", "hipL"): rot(J[k], f + 4, -50, 0, 0)
        for k in ("kneeR", "kneeL"): rot(J[k], f + 4, 90, 0, 0)
    loc(J["root"], f + 4 + dur // 2, base + Vector((0, 0, h))); rot(J["shoulderR"], f + 4 + dur // 2, 0, 160, 0); rot(J["shoulderL"], f + 4 + dur // 2, 0, -160, 0)
    if has_joints(J):
        for k in ("hipR", "hipL", "kneeR", "kneeL"): rot(J[k], f + 4 + dur // 2, 0, 0, 0)
    loc(J["root"], f + 4 + dur, base); rest_limbs(J, f + 8 + dur)

def fall_back(J, f, dur=12):
    """Падает на спину (обморок): корень заваливается назад (лицом вверх) и опускается.
    Поворот вокруг X на −85°: голова уходит в +Y (назад), лицо смотрит вверх (при +85 падает ничком)."""
    base = J["root"].location.copy(); r0 = J["root"].rotation_quaternion.copy()
    J["root"].keyframe_insert("rotation_quaternion", frame=f); loc(J["root"], f, base)
    J["root"].rotation_quaternion = r0 @ q(-85, 0, 0); J["root"].keyframe_insert("rotation_quaternion", frame=f + dur)
    loc(J["root"], f + dur, base + Vector((0, 0, 0.9)))
    rot(J["shoulderR"], f + dur, 0, 120, 0); rot(J["shoulderL"], f + dur, 0, -120, 0)

def hands_up(J, f, dur=5):
    rot(J["shoulderR"], f + dur, 0, 150, 0); rot(J["shoulderL"], f + dur, 0, -150, 0)
    if has_joints(J): rot(J["elbowR"], f + dur, 0, -30, 0); rot(J["elbowL"], f + dur, 0, 30, 0)

def phone_ear(J, f, side="R", dur=6):
    """Телефон у уха: плечо вперёд-вбок, локоть сильно согнут."""
    sy = 25 if side == "R" else -25
    rot(J["shoulder" + side], f + dur, -60, sy, 0)
    if has_joints(J): rot(J["elbow" + side], f + dur, -130, 0, 0)

def hold_front(J, f, dur=5, x=-65):
    """Держит что-то перед собой двумя руками (коробку, телефон, лопату)."""
    for s, sy in (("R", 12), ("L", -12)):
        rot(J["shoulder" + s], f + dur, x, sy, 0)
        if has_joints(J): rot(J["elbow" + s], f + dur, -35, 0, 0)

def dig(J, f0, f1, period=14):
    """Копает: наклон торса и руки вниз-вверх, колени чуть согнуты."""
    f = f0
    while f <= f1:
        rot(J["torso"], f, -30, 0, 0); hold_front(J, f, 0, -40)
        rot(J["torso"], f + period // 2, -5, 0, 0); hold_front(J, f + period // 2, 0, -95)
        f += period
    rest_limbs(J, f1 + 4)

def cheer(J, f0, f1, period=10):
    f = f0
    while f <= f1:
        hands_up(J, f, 0); rot(J["shoulderR"], f + period // 2, 0, 110, 0); rot(J["shoulderL"], f + period // 2, 0, -110, 0)
        f += period

def faint(J, f): fall_back(J, f, 10)


def sit(J, f, dur=4):
    """Сесть (трон, кровать, сиденье машины): бёдра вперёд, голени вниз. Корень ставит вызывающий (сиденье = низ таза)."""
    for k in ("hipR", "hipL"): rot(J[k], f + dur, -90, 0, 0)
    if has_joints(J):
        for k in ("kneeR", "kneeL"): rot(J[k], f + dur, 90, 0, 0)

def bow(J, f, deep=60, dur=6, hold=12):
    """Поклон: торс вперёд, руки вниз-вперёд, держит hold кадров, выпрямился."""
    rot(J["torso"], f, 0, 0, 0); rot(J["torso"], f + dur, -deep, 0, 0); rot(J["torso"], f + dur + hold, -deep, 0, 0); rot(J["torso"], f + dur * 2 + hold, 0, 0, 0)

def cuffed(J, f, dur=4):
    """Руки за спиной (наручники)."""
    for s, sy in (("R", -18), ("L", 18)): rot(J["shoulder" + s], f + dur, 35, sy, 0)
    if has_joints(J):
        for s in ("R", "L"): rot(J["elbow" + s], f + dur, -40, 0, 0)

def fly_pose(J, f, dur=4):
    """Полёт (джетпак): ноги назад, руки в стороны."""
    for k in ("hipR", "hipL"): rot(J[k], f + dur, 25, 0, 0)
    rot(J["shoulderR"], f + dur, 0, 70, 0); rot(J["shoulderL"], f + dur, 0, -70, 0)
