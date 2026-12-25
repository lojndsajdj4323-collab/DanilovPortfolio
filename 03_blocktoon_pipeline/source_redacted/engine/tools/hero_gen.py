# hero_gen.py: the hero generator. Any result is built from combinations that were picked to look good: colour sets, hair that contrasts
# with the clothes, no repeated hair style or main colour in one roll. Standard library only, so the master's commands can import it too.
import random

SKINS = ["pale", "light", "tan", "brown", "dark"]
# main colour, trouser colour, trim colour: chosen together
SETS = [
    ((236, 84, 72), (46, 58, 92), (255, 214, 70)),      # red, navy
    ((244, 166, 44), (58, 62, 84), (250, 248, 240)),    # mustard, charcoal
    ((58, 170, 120), (74, 62, 52), (255, 226, 140)),    # green, brown
    ((70, 128, 236), (40, 46, 70), (255, 150, 70)),     # blue, dark
    ((150, 90, 220), (48, 46, 78), (120, 230, 210)),    # purple, ink
    ((240, 110, 160), (64, 70, 108), (255, 240, 170)),  # pink, slate
    ((36, 176, 196), (70, 58, 84), (255, 196, 90)),     # teal, plum
    ((248, 130, 56), (44, 74, 92), (250, 248, 240)),    # orange, petrol
    ((246, 240, 228), (70, 100, 170), (232, 72, 72)),   # cream, blue jeans
    ((54, 62, 86), (150, 140, 120), (255, 196, 60)),    # navy, khaki
]
# the same hair colours work on any skin in the toy style, but never hair the same colour as the clothes
HAIR_COLORS = {"black": (34, 32, 42), "brown": (104, 66, 40), "chestnut": (150, 76, 36), "blond": (240, 196, 92), "ginger": (226, 104, 36),
               "pink": (250, 120, 180), "blue": (60, 130, 245), "silver": (206, 212, 226), "mint": (90, 214, 180), "violet": (140, 90, 230)}
OUTFITS = {
    "hoodie":   dict(outfit="hoodie", fabric="knit", wear=["hem", "hood", "pocket"]),
    "zip":      dict(outfit="hoodie", fabric="knit", wear=["hem", "zip"]),
    "tee_star": dict(outfit="tshirt", fabric="twill", wear=["star"]),
    "tee_band": dict(outfit="tshirt", fabric="twill", wear=["stripes"]),
    "sweater":  dict(outfit="sweater", fabric="knit", wear=["hem"]),
    "vest":     dict(outfit="tshirt", fabric="twill", wear=["vest"]),
    "overalls": dict(outfit="tshirt", fabric="twill", wear=["straps"]),
    "scarf":    dict(outfit="sweater", fabric="knit", wear=["scarf", "hem"]),
    "pack":     dict(outfit="tshirt", fabric="twill", wear=["bag", "star"]),
}
HAIR_STYLES = ["swoop", "spikes", "messy", "curtain", "afro", "curls", "bob2", "long2", "pony", "buns", "blade", "quiff"]
BODIES = ["normal", "normal", "normal", "tall", "kid"]


def spec(seed, avoid=None):
    """avoid: what this roll already used, so six heroes in a row differ in hair, colour and outfit."""
    r = random.Random(seed); avoid = avoid if avoid is not None else dict(hair=set(), color=set(), set=set(), outfit=set())
    pick = lambda items, used: r.choice([x for x in items if x not in used] or list(items))
    i = pick(range(len(SETS)), avoid["set"]); avoid["set"].add(i); top, pants, trim = SETS[i]
    hs = pick(HAIR_STYLES, avoid["hair"]); avoid["hair"].add(hs)
    near = lambda a, b: sum(abs(x - y) for x, y in zip(a, b)) < 170
    hc = pick([k for k, v in HAIR_COLORS.items() if not near(v, top)], avoid["color"]); avoid["color"].add(hc)
    oname = pick(OUTFITS, avoid["outfit"]); avoid["outfit"].add(oname); o = dict(OUTFITS[oname])
    s = dict(body=r.choice(BODIES), skin=r.choice(SKINS), hair=hs, hair_color=list(HAIR_COLORS[hc]), top=top, pants=pants, shoes=trim if sum(trim) < 700 else (246, 244, 238), face="smile", seed=seed, hero_outfit=oname, body_over=dict(head=(1.66, 1.46, 1.5)), **o)
    if "vest" in o["wear"]: s["vest_color"] = trim; s["top"] = (246, 240, 228) if sum(top) < 500 else top
    if "scarf" in o["wear"]: s["scarf_color"] = trim
    if "bag" in o["wear"]: s["bag_color"] = pants
    if "stripes" in o["wear"]: s["stripe_color"] = trim
    if "star" in o["wear"]: s["print"] = trim
    return s


def roll(seed, n=6):
    avoid = dict(hair=set(), color=set(), set=set(), outfit=set())
    return [spec(seed * 101 + i * 17, avoid) for i in range(n)]
