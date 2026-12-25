# клубы пыли/дыма, разлетающиеся обломки, тряска камеры на ударах. Время — в КАДРАХ сцены.
#   import vfx; vfx.puff(loc, f, n=10); vfx.debris(loc, f, objs_or_n=12); vfx.shake(cam, f, dur=8, amp=0.25)
import bpy, math, random
from mathutils import Vector, Euler
import cast
from rig import rbox, empty, keep_parent

V = Vector

def _key_scale(o, f, s, interp=None):
    o.scale = (s, s, s) if isinstance(s, (int, float)) else s; o.keyframe_insert("scale", frame=f)

def puff(loc, f, n=10, size=1.2, color=(236, 232, 226), spread=2.0, rise=1.6, life=18, seed=1):
    """Мультяшный клуб пыли/дыма: шары растут, всплывают и сжимаются в ноль (без прозрачности — как в игрушечном стиле)."""
    rnd = random.Random(seed); m = cast.matte(f"puff{color}", color, 0.95); out = []
    for i in range(n):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(0.2, 1.0) * spread
        p0 = V(loc) + V((math.cos(a) * r * 0.3, math.sin(a) * r * 0.3, rnd.uniform(0, 0.4)))
        p1 = V(loc) + V((math.cos(a) * r, math.sin(a) * r, rise * rnd.uniform(0.5, 1.2)))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=size * rnd.uniform(0.5, 1.0), location=p0)
        o = bpy.context.object; o.name = f"Puff{seed}_{i}"; o.data.materials.append(m)
        for p_ in o.data.polygons: p_.use_smooth = True
        d = rnd.randint(0, 3); L = life + rnd.randint(-4, 4)
        _key_scale(o, f + d - 1, 0.0); _key_scale(o, f + d + 3, 1.0); _key_scale(o, f + d + L, 0.0)
        o.location = p0; o.keyframe_insert("location", frame=f + d); o.location = p1; o.keyframe_insert("location", frame=f + d + L)
        out.append(o)
    return out

def debris(loc, f, n=12, color=(176, 120, 72), size=0.35, speed=9.0, up=7.0, ground=0.0, life=26, seed=2, objs=None):
    """Обломки/предметы разлетаются по баллистике (g = 30 ед/с²), вращаются, падают на землю и лежат.
    objs — свои объекты (коробки и т. п.) вместо кубиков."""
    rnd = random.Random(seed); g = 30.0; fps = bpy.context.scene.render.fps
    m = cast.matte(f"debris{color}", color, 0.7)
    objs = objs or [rbox(f"Debris{seed}_{i}", (size * rnd.uniform(0.6, 1.4),) * 3, V(loc), m, r=0.04) for i in range(n)]
    for i, o in enumerate(objs):
        o.rotation_mode = "XYZ"
        a = rnd.uniform(0, 2 * math.pi); v = V((math.cos(a) * speed * rnd.uniform(0.4, 1), math.sin(a) * speed * rnd.uniform(0.4, 1), up * rnd.uniform(0.6, 1.3)))
        p0 = V(loc); spin = V((rnd.uniform(-12, 12), rnd.uniform(-12, 12), rnd.uniform(-12, 12)))
        _key_scale(o, f - 1, 0.0); _key_scale(o, f, o.scale.copy() if max(o.scale) > 0 else 1.0)
        for k in range(life + 1):
            t = k / fps; p = p0 + v * t + V((0, 0, -0.5 * g * t * t))
            if p.z < ground: p.z = ground; o.location = p; o.keyframe_insert("location", frame=f + k); break
            o.location = p; o.keyframe_insert("location", frame=f + k)
            o.rotation_euler = Euler(tuple(s * t for s in spin)); o.keyframe_insert("rotation_euler", frame=f + k)
    return objs

def shake(cam, f, dur=8, amp=0.25, seed=3):
    """Тряска камеры на ударе: добавить затухающий шум к уже поставленным покадровым ключам положения камеры."""
    rnd = random.Random(seed); ad = cam.animation_data
    if not ad or not ad.action: return
    import act
    fcs = [fc for fc in act._fcurves(ad.action) if fc.data_path == "location"]
    for fc in fcs:
        for kp in fc.keyframe_points:
            k = kp.co.x - f
            if 0 <= k < dur: kp.co.y += amp * (1 - k / dur) * rnd.uniform(-1, 1); kp.handle_left.y = kp.handle_right.y = kp.co.y

def motion_blur(scene, shutter=0.5):
    """Смаз в движении (Eevee): на быстрых наездах и бросках."""
    scene.render.use_motion_blur = True
    # затвор открывается НА кадре и смотрит только вперёд: иначе первый кадр плана смазан камерой предыдущего плана
    try: scene.render.motion_blur_position = "START"
    except (AttributeError, TypeError): pass
    try: scene.render.motion_blur_shutter = shutter
    except AttributeError: pass
