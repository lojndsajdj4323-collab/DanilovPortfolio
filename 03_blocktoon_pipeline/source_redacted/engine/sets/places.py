# places.py: ready rich locations from the product's own kit. Every material is named so tools/look.py gives it its texture.
# Each function builds at `at`, returns a dict with marks you stand characters on, and takes about 10 seconds to build.
#   import places as PL
#   S = PL.street(V((0, 0, 0)))          marks: road, walkL, walkR, yardL, yardR
#   S = PL.park(V((0, 0, 0)))            marks: center, bench, path, pond
#   S = PL.beach(V((0, 0, 0)))           marks: sand, water, rock
#   PL.clouds(V((0, 900, 0)))            big clouds; put them far behind what the camera looks at
# The world opens along +Y: stand the action near y=0 and shoot from negative Y towards +Y.
import math, random
import bpy, bmesh
from mathutils import Vector as V
import cast, burbs as B, setkit as K
from rig import rbox

M = cast.matte


def _hide(*protos):
    for p in protos:
        p.hide_render = True; p.hide_viewport = True


def _trees(*kinds):
    t = [B.tree_proto(k) for k in kinds]; _hide(*t); return t


def clouds(at=(0, 900, 0), seed=2, n=5, spread=1400, height=(220, 380), scale=(0.9, 1.3)):
    r = random.Random(seed); c = V(at); cm = M("cloud", (255, 255, 255), 0.9); out = []
    for i in range(n):
        cx = c.x + (i - (n - 1) / 2) * spread / max(1, n - 1) + r.uniform(-80, 80); cz = c.z + r.uniform(*height); s = r.uniform(*scale)
        out.append(K.metacloud("Cloud", [((cx + dx * s, c.y, cz + dz * s), rad * s) for dx, dz, rad in ((0, 0, 60), (70, 8, 46), (-72, 4, 44), (28, 34, 38), (-30, 30, 34), (130, -6, 30), (-126, -8, 28))], cm))
    return out


def ground(at, size, name, rgb, bumps=0.0, seed=3, rough=0.9):
    """A big ground sheet. bumps > 0 makes low dunes or hills, flat within 60 units of its centre so characters there stand on height 0."""
    bm = bmesh.new(); n = 80 if bumps else 1; c = V(at); r = random.Random(seed); ph = [r.uniform(0, 6) for _ in range(4)]
    bmesh.ops.create_grid(bm, x_segments=n, y_segments=n, size=size / 2)
    if bumps:
        for v in bm.verts:
            d = min(1.0, max(0.0, math.hypot(v.co.x, v.co.y) - 60.0) / 60.0)
            v.co.z = d * bumps * (math.sin(v.co.x * 0.022 + ph[0]) * math.cos(v.co.y * 0.03 + ph[1]) + 0.5 * math.sin(v.co.x * 0.06 + ph[2] + v.co.y * 0.05 + ph[3]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); me.materials.append(M(name, rgb, rough)); o.location = c
    for p in me.polygons: p.use_smooth = True
    return o


def street(at=(0, 0, 0), houses=12, cars=True, seed=11):
    """A suburb street along Y: road, curbs, walks, houses both sides, trees, lamps, mailboxes, fences, cars, hills and trees to the horizon."""
    A = V(at); r = random.Random(seed); P = lambda x, y, z=0.0: A + V((x, y, z))
    rbox("Lawn", (2600, 2600, 1), P(0, 0, -0.5), M("lawn", (96, 178, 74), 0.9), r=0); rbox("Road", (22, 2600, 0.1), P(0, 0, 0.0), M("road_asphalt", (72, 74, 84), 0.85), r=0)
    for s in (-1, 1):
        rbox("Curb", (0.8, 2600, 0.5), P(s * 11.4, 0, 0.2), M("conc", (205, 202, 196), 0.85), r=0.06); rbox("Walk", (5, 2600, 0.3), P(s * 14.3, 0, 0.1), M("conc", (205, 202, 196), 0.85), r=0)
    for i in range(70):
        rbox("Dash", (0.5, 4.5, 0.03), P(0, -60 + i * 12, 0.06), M("road_line", (250, 226, 110), 0.6), r=0)
    protos = [B.house_proto(k, at=(0, 0, -300 - k * 40)) for k in range(5)]; trees = _trees("round", "pine"); lamp = B.lamp_proto(); mb = B.mailbox_proto(); pick = B.picket_proto()
    _hide(*[x[0] for x in protos], lamp, mb, pick); placed = []
    for s in (-1, 1):
        for i in range(houses):
            y = -30 + i * 34 + (s + 1) * 6; k = (i * 2 + (s + 1)) % 5
            placed.append(B.place(protos[k][0], P(s * 28, y), rz=math.radians(-90 * s)))
            B.place(trees[i % 2], P(s * 19.5, y + 16), rz=r.uniform(0, 6), s=1.25)
            if i % 2: B.place(lamp, P(s * 12.4, y + 9), rz=math.radians(90 * s))
            B.place(mb, P(s * 12.6, y - 7, 0.3), rz=math.radians(-90 * s)); B.place(pick, P(s * 17, y + 3), rz=math.radians(90))
    B.surroundings(P(0, 150), r0=340, r1=1300, n_trees=140, seed=5, protos=trees); clouds(P(0, 900))
    car_list = [B.car(P(6.5, 40), math.radians(90), (240, 80, 70), "CarA"), B.car(P(-6.5, 74), math.radians(270), (90, 170, 230), "CarB")] if cars else []
    return dict(houses=placed, cars=car_list, trees=trees, marks=dict(road=P(0, 0), walkL=P(-14.3, 0, 0.25), walkR=P(14.3, 0, 0.25), yardL=P(-20, 6), yardR=P(20, 6)))


def park(at=(0, 0, 0), seed=7):
    """A park: lawn with hills, paved paths, benches, lamps, bushes, a pond, trees all around."""
    A = V(at); r = random.Random(seed); P = lambda x, y, z=0.0: A + V((x, y, z))
    ground(P(0, 0, -0.02), 2600, "lawn_park", (98, 182, 76), bumps=12.0, seed=seed); rbox("Path", (9, 400, 0.12), P(0, 150, 0.0), M("conc_path", (214, 204, 182), 0.85), r=0)
    rbox("PathX", (120, 7, 0.12), P(0, 30, 0.0), M("conc_path", (214, 204, 182), 0.85), r=0)
    trees = _trees("round", "pine"); bush = B.bush_proto(); lamp = B.lamp_proto(); _hide(bush, lamp)
    wood = M("plank_bench", (176, 118, 70), 0.6); iron = M("pole_bench", (54, 58, 64), 0.4)
    for x, y in ((-9, 12), (9, 22), (-9, 52), (9, 66)):
        s = 1 if x < 0 else -1
        rbox("BenchSeat", (1.5, 5.4, 0.28), P(x, y, 1.5), wood, r=0.08); rbox("BenchBack", (0.24, 5.4, 1.3), P(x - s * 0.7, y, 2.5), wood, r=0.08)
        rbox("BenchLegA", (1.3, 0.3, 1.4), P(x, y - 2.0, 0.7), iron, r=0.05); rbox("BenchLegB", (1.3, 0.3, 1.4), P(x, y + 2.0, 0.7), iron, r=0.05)
    for s in (-1, 1):
        for i in range(9):
            y = -24 + i * 30 + r.uniform(-5, 5); B.place(trees[i % 2], P(s * r.uniform(24, 46), y), rz=r.uniform(0, 6), s=r.uniform(1.1, 1.6)); B.place(bush, P(s * r.uniform(12, 20), y + 12), rz=r.uniform(0, 6), s=r.uniform(0.9, 1.5))
            if i % 2: B.place(lamp, P(s * 6.5, y), rz=math.radians(90 * s))
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=32, depth=0.2, location=P(62, 62, 0.05)); pond = bpy.context.object; pond.name = "Pond"; pond.data.materials.append(M("water_pond", (86, 170, 220), 0.08))
    B.surroundings(P(0, 150), r0=260, r1=1300, n_trees=170, seed=seed, protos=trees); clouds(P(0, 900), seed=seed)
    return dict(trees=trees, pond=pond, marks=dict(center=P(0, 0), path=P(0, 30), bench=P(-9, 12, 1.65), pond=P(62, 62)))


def beach(at=(0, 0, 0), seed=5):
    """A beach: dunes, a sea with a foam line and a far horizon, rocks, grass on the dunes, a lifeguard hut. The sea lies ahead along +Y."""
    A = V(at); r = random.Random(seed); P = lambda x, y, z=0.0: A + V((x, y, z))
    ground(P(0, -300, -0.02), 1200, "sand_beach", (240, 214, 160), seed=seed)
    sea = rbox("Sea", (6000, 3000, 0.2), P(0, 1800, -1.0), M("sea_blue", (54, 150, 200), 0.12), r=0); foam = rbox("Foam", (6000, 14, 0.2), P(0, 300, -0.75), M("foam_line", (240, 248, 250), 0.6), r=0)
    rbox("WetSand", (6000, 40, 0.2), P(0, 276, -0.05), M("sand_wet", (184, 156, 112), 0.25), r=0); rocks = []
    rm = M("rock_beach", (132, 126, 120), 0.85)
    for x, y, s in ((-58, 72, 13), (-74, 94, 21), (66, 118, 17), (92, 92, 11), (-30, 170, 9)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=s, location=P(x, y, s * 0.28)); o = bpy.context.object; o.name = "Rock"; o.data.materials.append(rm); o.scale = (1, 0.8, 0.7); rocks.append(o)
        for v in o.data.vertices: v.co *= 1 + r.uniform(-0.14, 0.14)
    gm = M("grass_dune", (120, 170, 80), 0.9)
    for i in range(70):
        x = r.choice((-1, 1)) * r.uniform(34, 240); y = r.uniform(-120, 16); rbox("Grass", (0.5, 0.5, r.uniform(1.6, 3)), P(x, y, 1), gm, r=0.1).rotation_euler = (r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), 0)
    hut = rbox("Hut", (11, 9, 7), P(-48, 28, 12.5), M("hwall_hut", (240, 92, 78), 0.7), r=0.2); rbox("HutRoof", (14, 12, 1.2), P(-48, 28, 16.6), M("hroof_hut", (250, 244, 232), 0.7), r=0.3)
    pm = M("plank_post", (150, 110, 74), 0.7)
    for dx, dy in ((-4.5, -3.5), (4.5, -3.5), (-4.5, 3.5), (4.5, 3.5)):
        rbox("HutLeg", (0.8, 0.8, 9.5), P(-48 + dx, 28 + dy, 4.5), pm, r=0.1)
    clouds(P(0, 2400), seed=seed, spread=2600)
    return dict(sea=sea, foam=foam, rocks=rocks, hut=hut, marks=dict(sand=P(0, 0), water=P(0, 270, -0.05), rock=P(-58, 72, 8)))
