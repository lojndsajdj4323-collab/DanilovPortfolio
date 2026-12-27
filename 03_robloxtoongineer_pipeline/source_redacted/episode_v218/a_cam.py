# ================================================================== V214 camera + staging helpers (wide by default, close only on dialogue)
def cdir(az):
    """Horizontal unit vector: az 0 = from the south (-Y), 90 = from the east (+X)."""
    return rot_z(V((0, -1, 0)), az)


def wide(c, az, d, h, tz=0.0, lens=24, push=0.10, slide=0.0, e="inout", fstop=8.0, roll=(0, 0), look1=None):
    """Establishing/wide shot around point c: camera at c + cdir(az)*d + h, a slow push (push<0 = pull) and a sideways slide."""
    c = V(c); dv = cdir(az); sd = rot_z(dv, 90)
    p0 = c + dv * d + V((0, 0, h)); p1 = c + dv * d * (1 - push) + sd * slide + V((0, 0, h * (1 - push * 0.4)))
    return fly(p0, p1, c + V((0, 0, tz)), V(look1) if look1 is not None else c + V((0, 0, tz)), lens=(lens, lens), roll=roll, e=e, fstop=fstop)


def face_pt(J, f, az=20, d=4.6, h=0.4):
    """A point in front of J's face (az from J's facing, d in world units)."""
    return head_at(J, f) + rot_z(fwd_of(J, f), az) * d + V((0, 0, h))


def talk(J, f, az=22, d=5.2, h=0.5, push=0.8, lens=(30, 32), tz=-0.5, fstop=4.5, roll=(0, 0), hits=(), hit_amp=0.0):
    """Dialogue close-up on the speaker (the only place for close framings), slow push."""
    hd = head_at(J, f) + V((0, 0, tz)); fw = rot_z(fwd_of(J, f), az)
    return fly(hd + fw * d + V((0, 0, h)), hd + fw * (d - push) + V((0, 0, h * 0.9)), hd, hd, lens=lens, roll=roll, e="inout", fstop=fstop, hits=hits, hit_amp=hit_amp)


def wide_in(c, az, d, h, J, f, az1=22, d1=5.4, h1=0.5, lens=(22, 30), tz=0.0, e="inout", fstop=6.0):
    """Top directing: the scene opens wide on c and the camera travels in to J's face for his line."""
    c = V(c); p0 = c + cdir(az) * d + V((0, 0, h)); hd = head_at(J, f) + V((0, 0, -0.5))
    p1 = hd + rot_z(fwd_of(J, f), az1) * d1 + V((0, 0, h1))
    return fly(p0, p1, c + V((0, 0, tz)), hd, lens=lens, e=e, el="inout", fstop=fstop)


def at_(J, f, p, look_p=None, yaw=None, **pose):
    """Stand J at p facing look_p (or yaw)."""
    p = V(p); y = yaw if yaw is not None else (yaw_to(p, V(look_p)) if look_p is not None else 0.0)
    stand(J, f, p, y, **pose)


def dots(name, path_fn, f0, f1, col=(255, 200, 80), n=6, speed=1.0, size=0.34, strength=8.0):
    """Glowing light dots travelling along path_fn(u in 0..1) (cable light), looped, visible only in [f0, f1]."""
    m = S12.done(K.glow(f"dot{col}", col, strength)); out = []
    for i in range(n):
        o = SL._sphere(f"{name}{i}", V((0, 0, 0)), size, m, seg=10); o.visible_shadow = False
        for f in range(f0, f1 + 1, 2):
            u = ((f - f0) * 0.02 * speed + i / n) % 1.0
            o.location = path_fn(u); o.keyframe_insert("location", frame=f)
        out.append(o)
    show_only(out, [(f0, f1)])
    return out


def vline(a, b):
    a, b = V(a), V(b)
    return lambda u: a.lerp(b, u)


def rootf(J, off=(0, 0, 0)):
    """Moving point = the character's root + a world offset."""
    def g(f):
        sc.frame_set(f); bpy.context.view_layer.update()
        return J["root"].matrix_world.translation + V(off)
    return g


def walk_path(J, f0, f1, pts, fn=None, **kw):
    """Walk along a polyline (free aisles only — never a straight line through furniture); time split by segment length."""
    fn = fn or walk_w; pts = [V(p) for p in pts]
    L = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]; T = sum(L); f = f0
    for i, l in enumerate(L):
        fe = f1 if i == len(L) - 1 else f0 + int(round((f1 - f0) * sum(L[:i + 1]) / T))
        if fe > f: fn(J, f, fe, pts[i], pts[i + 1], **kw)
        f = fe


def offset_path(pts, d):
    """The same polyline shifted sideways by d (left of travel > 0), for people walking beside someone."""
    pts = [V(p) for p in pts]; out = []
    for i, p in enumerate(pts):
        a = (pts[i] - pts[i - 1]) if i else (pts[1] - pts[0]); b = (pts[i + 1] - pts[i]) if i + 1 < len(pts) else a
        n = rot_z((a.normalized() + b.normalized()).normalized(), 90); out.append(p + n * d)
    return out
