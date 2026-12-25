# hero_roll.py — renders 6 random heroes in a row: blender -b -P hero_roll.py (HERO_ROLL_OUT, HERO_ROLL_SEED in the environment).
# Each hero on the board shows another emotion and pose, so the buyer sees what the character can do.
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector as V
import cast, factory as F

OUT, SEED = os.environ["HERO_ROLL_OUT"], int(os.environ["HERO_ROLL_SEED"])
TOPS = [(60, 150, 120), (70, 120, 220), (240, 170, 50), (130, 90, 200), (40, 170, 190), (235, 120, 60), (90, 180, 90), (50, 60, 90)]
PANTS = [(70, 74, 90), (50, 56, 70), (120, 100, 80), (40, 44, 60), (90, 100, 120)]


def hero_spec(seed):
    r = random.Random(seed)
    return dict(body=r.choice(["normal", "normal", "tall", "skinny", "kid"]), skin=r.choice(list(F.SKINS)),
                hair=r.choice(["short", "spiky", "curly", "slick", "bob", "mohawk"]), hair_color=r.choice(["brown", "black", "blond", "ginger", "pink", "blue"]),
                outfit=r.choice(["tshirt", "tshirt", "polo"]), top=r.choice(TOPS), pants=r.choice(PANTS), acc=[a for a in ("glasses", "chain") if r.random() < 0.15],
                face="smile", seed=seed)


bpy.ops.wm.read_factory_settings(use_empty=True); cast.reset_caches()
sc = bpy.context.scene; wd = bpy.data.worlds.new("W"); sc.world = wd; wd.use_nodes = True
bg = next(n for n in wd.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = cast.srgb(150, 200, 250); bg.inputs[1].default_value = 0.9
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sc.collection.objects.link(sun); sun.data.energy = 4.0; sun.rotation_euler = (math.radians(50), 0, math.radians(-28))
import settings, hero_gen, look
RICH = settings.LOOK == "rich"
specs = hero_gen.roll(SEED) if RICH else [hero_spec(SEED + i * 17) for i in range(6)]; STEP = 5.0
BOARD = [("excited", "cheer"), ("shock", "scream"), ("laugh", "wave"), ("sly", "point"), ("scared", "panicL"), ("angry", "stand")]
for i, sp in enumerate(specs):
    J = F.build(sp, ((i - 2.5) * STEP, 0, 0), face=BOARD[(i + SEED) % 6][0] if RICH else "smile", joints=RICH)
    if RICH:
        import act as A, crowd
        for k, v in crowd.POSES[BOARD[(i + SEED) % 6][1]].items():
            if k in J: J[k].rotation_quaternion = A.q(*v)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0)); g = bpy.context.object; g.data.materials.append(cast.matte("ground", (120, 170, 110)))
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = STEP * 6.1; cam.location = V((0, -30, 3.2)); cam.rotation_euler = (math.radians(90), 0, 0)
try:
    sc.render.engine = "BLENDER_EEVEE_NEXT"
except TypeError:
    sc.render.engine = "BLENDER_EEVEE"
if RICH: look.apply(sc)
else: sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = 1800, 660; sc.render.image_settings.file_format = "PNG"
sc.render.filepath = os.path.join(OUT, "sheet_raw.png"); bpy.ops.render.render(write_still=True)
with open(os.path.join(OUT, "roll.json"), "w", encoding="utf8") as fh:
    json.dump(specs, fh, indent=1)
print("HERO_ROLL_DONE")
