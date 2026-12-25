
fallback_subjects()

def hold_across_cuts():
    """A limb key whose next key lies in a LATER shot holds its value to the cut (else the pose creeps all shot long toward the
    next shot's pose: legs sinking into a seat, arms drifting). V214 user review: the seated hero's legs slid into the mattress."""
    import bisect
    cuts = sorted({SF(k) for k in range(len(_m))}); n = 0
    for J in ALLC:
        for o in {id(v): v for v in J.values() if isinstance(v, bpy.types.Object)}.values():
            if not (o.animation_data and o.animation_data.action): continue
            for fc in A._fcurves(o.animation_data.action):
                if not fc.data_path.startswith("rotation"): continue
                pts = sorted(fc.keyframe_points, key=lambda kp: kp.co.x)
                for i2 in range(len(pts) - 1):
                    x, y = pts[i2].co.x, pts[i2 + 1].co.x
                    j = bisect.bisect_right(cuts, x)
                    if j < len(cuts) and cuts[j] <= y + 1:                  # the next key is the next shot's (incl. its f0-1 hold)
                        if round(y) == cuts[j] - 1:                           # an f0-1 hold key: it must carry THIS shot's last value
                            pts[i2 + 1].co.y = pts[i2].co.y; pts[i2 + 1].handle_left.y = pts[i2 + 1].handle_right.y = pts[i2].co.y
                        if pts[i2].interpolation != "CONSTANT": pts[i2].interpolation = "CONSTANT"; n += 1
    tick(f"hold_across_cuts: {n} keys")


hold_across_cuts()



def auto_away():
    """A body with no location key inside a shot [SF-1, SE] is a leftover from an earlier shot: park it far away for that shot
    (constant keys). Every staged body gets its own keys in the shots where it acts (stand/run/walk/gallop at f0)."""
    n = 0
    for i, J in enumerate(ALLC):
        r = J["root"]
        if not (r.animation_data and r.animation_data.action): continue
        fcs = [fc for fc in A._fcurves(r.animation_data.action) if fc.data_path == "location"]
        keys = sorted({round(kp.co.x) for fc in fcs for kp in fc.keyframe_points})
        rk = set()                                     # pose-only acting (move()/wiggle on the limbs, no root key)
        for o in {id(v): v for v in J.values() if isinstance(v, bpy.types.Object) and v is not r}.values():
            if o.animation_data and o.animation_data.action:
                for fc in A._fcurves(o.animation_data.action):
                    if fc.data_path.startswith("rotation"): rk.update(round(kp.co.x) for kp in fc.keyframe_points)
        for k, (a, b, lab) in E.MY:
            # own keys of shot k sit in [a-1, b-1]; a key AT b is the next shot's f0 (SF(k+1)-1), not acting here
            if any(a - 1 <= x <= b - 1 for x in keys): continue
            if any(a + 1 <= x <= b - 2 for x in rk) and any(x < a for x in keys):
                sc.frame_set(a - 1); bpy.context.view_layer.update()
                if (r.location - FAR).length > 1200: r.keyframe_insert("location", frame=a - 1); continue
            far = FAR + V((200 + i * 15, 0, 0))
            for f in (a, b - 1):                       # never on a frame that carries its own key (a stand at SF(k+1)-1 = b)
                if f in keys: continue
                r.location = far; r.keyframe_insert("location", frame=f)
            n += 1
        for fc in fcs:
            pts = sorted(fc.keyframe_points, key=lambda kp: kp.co.x)
            for i2, kp in enumerate(pts):
                if round(kp.co.x) in keys:
                    # an own key followed by a park key must HOLD (else the body glides off toward the park spot during its shot)
                    if i2 + 1 < len(pts) and round(pts[i2 + 1].co.x) not in keys: kp.interpolation = "CONSTANT"
                    continue
                kp.interpolation = "CONSTANT"
    tick(f"auto_away: {n} shot-parks")


auto_away()


def upright():
    """User 2026-12-07 (twice): "strange body tilts look crooked and cheap". Clamp every staged body's torso and neck tilts
    (forward/back = x, sideways = z) on every key: torso x -6..5, z -4..4; neck x -12..14, z -12..12 (turning the head = y stays)."""
    LIM = {"torso": ((-6, 5), (-4, 4)), "neck": ((-12, 14), (-12, 12))}; n = 0
    for J in ALLC:
        for jn, ((x0, x1), (z0, z1)) in LIM.items():
            o = J.get(jn)
            if o is None or not (o.animation_data and o.animation_data.action): continue
            fcs = {fc.array_index: fc for fc in A._fcurves(o.animation_data.action) if fc.data_path == "rotation_quaternion"}
            if len(fcs) < 4: continue
            frames = sorted({round(kp.co.x) for fc in fcs.values() for kp in fc.keyframe_points})
            for fr in frames:
                q = Quaternion([fcs[i].evaluate(fr) for i in range(4)]); e = q.to_euler("XYZ")
                ex, ez = math.degrees(e.x), math.degrees(e.z); cx, cz = min(max(ex, x0), x1), min(max(ez, z0), z1)
                if abs(cx - ex) < 0.01 and abs(cz - ez) < 0.01: continue
                e.x, e.z = math.radians(cx), math.radians(cz); q2 = e.to_quaternion(); n += 1
                for i in range(4):
                    for kp in fcs[i].keyframe_points:
                        if round(kp.co.x) == fr: d = q2[i] - kp.co.y; kp.co.y = q2[i]; kp.handle_left.y += d; kp.handle_right.y += d
            for fc in fcs.values(): fc.update()
    tick(f"upright: {n} tilted keys straightened")


upright()


def unstep():
    """MOTION FIX (user 2026-12-07: "every move looks jerky/buggy"). Blender 5 gives a NEW key the interpolation of the key before it:
    after any tp()/hold_root()/freeze() CONSTANT key, every later key on that curve (walks, hops, cranks, reactions, key spins) was
    CONSTANT too = stepped motion. Rule: a CONSTANT key followed by a different value inside the SAME shot, more than 1 frame later,
    becomes BEZIER (auto-clamped: eases in/out). Kept CONSTANT: holds into the next shot (cuts), 1-frame teleports, equal values."""
    import bisect
    cuts = sorted({SF(k) for k in range(len(_m))}); n = 0
    def shot_of(x): return bisect.bisect_right(cuts, x + 0.5) - 1
    for o in bpy.data.objects:
        ad = o.animation_data
        if not (ad and ad.action): continue
        for fc in A._fcurves(ad.action):
            if not fc.data_path.startswith(("rotation", "location")): continue
            pts = sorted(fc.keyframe_points, key=lambda kp: kp.co.x)
            for i in range(len(pts) - 1):
                k_, nx = pts[i], pts[i + 1]
                if k_.interpolation != "CONSTANT": continue
                if nx.co.x - k_.co.x <= 1.01 or abs(nx.co.y - k_.co.y) < 1e-4: continue
                if shot_of(nx.co.x) != shot_of(k_.co.x): continue
                k_.interpolation = "BEZIER"; k_.handle_left_type = k_.handle_right_type = "AUTO_CLAMPED"; n += 1
            fc.update()
    tick(f"unstep: {n} stepped keys -> smooth")


unstep()


def sun_per_shot(az=38.0, el=52.0):
    """Ref look: every shot is lit from the camera side (front-left, high), so faces and facades are never in shade.
    The sun is re-aimed at each of our manual shots (constant keys at the shot start)."""
    sun = E.sun
    sun.rotation_mode = "XYZ"
    for k, (a, b, lab) in E.MY:
        fn = MANUAL.get(k)
        if fn is None or not callable(fn):
            if fn is not None: print("BAD_MANUAL", k, fn)
            continue
        m = (a + b) // 2; sc.frame_set(m); bpy.context.view_layer.update()
        p, q, _ = fn(0, 0.5)
        fw = q @ V((0, 0, -1)); fw.z = 0
        if fw.length < 1e-3: continue
        fw.normalize(); d = rot_z(fw, az); d = V((d.x * math.cos(math.radians(el)), d.y * math.cos(math.radians(el)), -math.sin(math.radians(el))))
        sun.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        sun.keyframe_insert("rotation_euler", frame=a)
    if sun.animation_data and sun.animation_data.action:
        for fc in A._fcurves(sun.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"


sun_per_shot()

# ---- V216: night per shot (plan.json "night"). look.apply() builds LookSky/LookStr and sets the sun inside E.run(), right before
# AC.apply(): hook there and key sky colour, sky strength and the sun (-> a cool moon) per shot, constant.
NIGHT_SKY = (0.035, 0.06, 0.2, 1.0); NIGHT_STR = 0.42; MOON_E = 1.9; MOON_C = (0.72, 0.82, 1.0)


def night_keys():
    nt = sc.world.node_tree; sky = nt.nodes.get("LookSky"); st = nt.nodes.get("LookStr"); sun = E.sun
    if sky is None or st is None: print("NIGHT: no LookSky"); return
    day = (tuple(sky.outputs[0].default_value), st.outputs[0].default_value, sun.data.energy, tuple(sun.data.color))
    for o, fac in ROOM_NIGHT: o["e_day"] = o.data.energy
    night = (NIGHT_SKY, day[1] * NIGHT_STR, MOON_E, MOON_C); n = 0
    dusk = ((0.95, 0.52, 0.34, 1.0), day[1] * 0.85, day[2] * 0.8, (1.0, 0.66, 0.42))           # V218 tod 2: sunset (dad's jog)
    morn = (day[0], day[1] * 1.0, day[2] * 0.95, (1.0, 0.92, 0.8))              # V218 tod 3: fresh morning
    inner = (day[0], day[1] * 0.38, day[2] * 0.25, (1.0, 0.85, 0.66))           # REF1 tod 4: interior by day, lit by the warm lamps
    street = (day[0], day[1] * 0.62, day[2] * 1.05, (1.0, 0.95, 0.86))         # REF1 tod 5: street by day, less ambient = real shadows
    for k, (a, b, lab) in E.MY:
        tod = PLAN[int(lab[1:4])].get("tod", 1 if PLAN[int(lab[1:4])].get("night") else 0)
        v = {1: night, 2: dusk, 3: morn, 4: inner, 5: street}.get(tod, day); n += v is night
        sky.outputs[0].default_value = v[0]; sky.outputs[0].keyframe_insert("default_value", frame=a)
        st.outputs[0].default_value = v[1]; st.outputs[0].keyframe_insert("default_value", frame=a)
        sun.data.energy = v[2]; sun.data.keyframe_insert("energy", frame=a)
        sun.data.color = v[3]; sun.data.keyframe_insert("color", frame=a)
        for o, fac in ROOM_NIGHT:
            o.data.energy = o["e_day"] * (fac if v is night else 1.0); o.data.keyframe_insert("energy", frame=a)
    for idb in (sc.world.node_tree, sun.data) + tuple(o.data for o, _ in ROOM_NIGHT):
        if idb.animation_data and idb.animation_data.action:
            for fc in A._fcurves(idb.animation_data.action):
                for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
    for fn in POST_LOOK: fn()
    cull_lights(); quat_cont()
    tick(f"night_keys: {n} night shots")


def quat_cont():
    """Every quaternion key in the same hemisphere as the key before it: no 300-degree spins between two close yaws (V218 qa_motion SPIN)."""
    n = 0
    for o in bpy.data.objects:
        ad = o.animation_data
        if o.rotation_mode != "QUATERNION" or not ad or not ad.action: continue
        fcs = {fc.array_index: fc for fc in A._fcurves(ad.action) if fc.data_path == "rotation_quaternion"}
        if len(fcs) != 4 or len({len(fc.keyframe_points) for fc in fcs.values()}) != 1: continue
        kps = [fcs[i].keyframe_points for i in range(4)]
        for j in range(1, len(kps[0])):
            if sum(kps[i][j].co.y * kps[i][j - 1].co.y for i in range(4)) < 0:
                for i in range(4):
                    kp = kps[i][j]; kp.co.y = -kp.co.y; kp.handle_left.y = -kp.handle_left.y; kp.handle_right.y = -kp.handle_right.y
                n += 1
    for o in bpy.data.objects:
        ad = o.animation_data
        if ad and ad.action:
            for fc in A._fcurves(ad.action):
                if fc.data_path == "rotation_quaternion": fc.update()
    print("QUAT_CONT flipped", n)


def cull_lights(R=110.0):
    """FLICKER FIX (user 2026-12-07, shadows/light blinking on walls): all sets share one scene, ~all their lamps cast shadows and EEVEE's
    shadow buffer overflowed ("Shadow buffer full") -> random missing shadows per frame. Per shot only the lamps within R of the camera
    render (hide_render keys, constant); a bigger shadow pool on top."""
    try: sc.eevee.shadow_pool_size = "1024"
    except Exception as e: print("POOL", e)
    L = [o for o in bpy.data.objects if o.type == "LIGHT" and o.data.type != "SUN"
         and not (o.animation_data and o.animation_data.action and any(fc.data_path == "hide_render" for fc in A._fcurves(o.animation_data.action)))]
    for o in L: o["_hr"] = bool(o.hide_render)
    on_tot = 0
    for k, (a, b, lab) in E.MY:
        fn = MANUAL.get(k)
        if fn is None or not callable(fn): continue
        m = (a + b) // 2; sc.frame_set(m); bpy.context.view_layer.update(); p = fn(0, 0.5)[0]
        for o in L:
            o.hide_render = o["_hr"] or (o.matrix_world.translation - V(p)).length > R; o.keyframe_insert("hide_render", frame=a); on_tot += not o.hide_render
    for o in L:
        if o.animation_data and o.animation_data.action:
            for fc in A._fcurves(o.animation_data.action):
                for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
    print("CULL_LIGHTS", len(L), "lamps, avg on per shot", round(on_tot / max(1, len(E.MY)), 1))


_ac_apply = AC.apply
def _ac_night(*a, **k):
    night_keys(); return _ac_apply(*a, **k)
AC.apply = _ac_night

tick("story keys")
sc.render.filter_size = 2.2
try:
    sc.eevee.ray_tracing_options.denoise_temporal = True; sc.eevee.ray_tracing_options.denoise_spatial = True
except Exception: pass
E.run(punch=PUNCH, hook_order=HOOK_ORDER, motion_blur=0.22)
