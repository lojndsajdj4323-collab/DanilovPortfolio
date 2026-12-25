# V218 Wind-Up Key — the shot plan (STORYBOARD.md = the approved directing, in Russian). One anchor word per shot.
# tod: 0 day, 1 night, 2 dusk, 3 morning.  loc: tw town, pk school field + park, hm home.
# python3 src/board.py -> plan.json (read by a_head.py) + SHOTLIST.md (words per shot)
import json, os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(os.path.join(H, "voice", "words.json")))
D, N, DK, MO, IN, SD = 0, 1, 2, 3, 4, 5
P = [
 # ---- act 1: the rules of the world
 # ---- REF1 grammar (2026-12-07): ~1.2 s shots, close push-in camera, warm textured house (loc rf)
 # ---- GAG PASS (2026-12-07, user: "no humour — show each rule through a funny situation, like the ref's teacher switched off")
 (0, "rf", IN, "class: the teacher writes HOMEWO... on the board and freezes mid-word (ran down), ring RED", "3/4 wide from the back of the class"),
 (3, "rf", IN, "close on her back: the key turns slower... and stops", "OTS over the kids, push to the key"),
 (7, "rf", IN, "the prankster boy pulls the key out of her back and pockets it; the class cheers without a sound", "3/4 wide"),
 (11, "rf", IN, "living room: the grandson gives grandma ONE big crank", "3/4 two-shot"),
 (18, "rf", N, "night: grandma still mowing the lawn at full speed with a headlamp", "3/4 wide, push"),
 (21, "rf", SD, "front-yard BBQ: dad flips a burger high with the spatula and freezes mid-flip", "3/4 medium, push"),
 (25, "rf", SD, "the burger lands on his frozen head, SPLAT!", "same framing, push"),
 (31, "rf", SD, "the neighbour boy winds him; dad finishes the flip, looks into the empty spatula, burger on his head", "3/4 two-shot"),
 (36, "rf", N, "pillow fight: the kids freeze mid-swing one by one; the last pillow flies on and smacks mom in the face", "3/4 wide from the floor"),
 (43, "rf", N, "mom asleep standing with the pillow on her face; dad asleep with the toothbrush in his mouth; Z z", "3/4 medium, push"),
 (48, "rf", SD, "three neighbours can't reach their keyholes: one spins like a dog, one with a back-scratcher, one rubs on a tree like a bear", "3/4 wide"),
 (55, "rf", SD, "the school bus honks (HONK!); moms on three porches wind their kids like a pit crew, one with a stopwatch", "crane down from the bus roof"),
 (65, "rf", SD, "CRANK 1: porch A", "3/4 medium, same framing x3"),
 (66, "rf", SD, "CRANK 2: porch B", "same"),
 (67, "rf", SD, "CRANK 3: porch C: the kid shoots off toward the bus", "same"),
 (68, "rf", SD, "a mom winds the mailman instead of her kid: he zooms off (ZOOM!)", "3/4 medium"),
 (71, "rf", SD, "she tries the garden gnome: no keyhole, ?", "3/4 medium, push"),
 (73, "rf", SD, "the coach winds his team one by one with one key; the other team plays cards on the grass", "3/4, slide along the line"),
 (81, "rf", SD, "the last one is wound: TWEET! HALF TIME — both teams already sit eating orange slices", "3/4 wide, push to the board"),
 # ---- acts 1 end .. 7 in the REF1 gag format (2026-12-07)
 (87, "rf", SD, 'FIELD: the striker sprints with the ball at the goal; pill 0:58 -> 1:00', '3/4 tracking'),
 (92, "rf", SD, 'he freezes mid-kick at the goal line; the ball rolls on and stops an inch before the line; the coach facepalms', '3/4 wide, push'),
 (96, "rf", DK, 'STREET at sunset: dad in a headband jogs past the houses, waving to neighbours', '3/4 tracking'),
 (103, "rf", DK, 'he freezes mid-stride under the corner street lamp (ring RED)', '3/4 wide, push'),
 (109, "rf", MO, 'next morning, same corner: a bird on his head, the newspaper stuck under his arm; mom comes with coffee and the key', '3/4 medium, push'),
 (114, "rf", IN, "NURSERY: a nurse with a magnifying glass searches the newborn hero's back: nothing — ?", '3/4 medium, push'),
 (121, "rf", SD, 'the hero (now 9) cartwheels around frozen dad at the corner and shows his clean back, thumb over the shoulder', '3/4 wide'),
 (126, "rf", SD, 'SCHOOL FIELD: tag — every kid frozen mid-run in silly poses (rings RED)', '3/4 wide, slide'),
 (133, "rf", SD, 'the hero taps them one by one: TAG! TAG! TAG!; one frozen kid tips over', '3/4 tracking'),
 (138, "rf", N, 'BEDROOM 2:00 a.m.: the hero wide awake, his block tower reaches the ceiling; pill NIGHTS AWAKE 3,650', '3/4 wide, push'),
 (145, "rf", SD, 'PARK: mom jogs, determined; the hero runs backwards in front of her, waving; pill LAP 1', '3/4 tracking'),
 (156, "rf", SD, 'LAP 3: mom drags herself up the slide ladder after him', '3/4 medium'),
 (159, "rf", SD, 'mom frozen halfway down the slide (ring RED); the hero at the bottom shrugs', '3/4 wide, push'),
 (165, "rf", SD, 'mom asleep on the slide with a blissful smile; a queue of kids waits at the top, a bird on her head', '3/4 medium, push'),
 (176, "rf", IN, "HOUSE: dad cranks mom's key with both hands like starting a lawnmower; pill x2", '3/4 two-shot'),
 (183, "rf", SD, 'STREET: mom in running gear sprints after the laughing hero', '3/4 tracking'),
 (191, "rf", SD, 'SQUARE: the gold truck rolls in; the man in the gold suit steps out, arms wide, sparkles', '3/4 low, push'),
 (200, "rf", SD, 'the truck side opens like a shop window: rows of glowing golden keys; the crowd: WOW', '3/4 slide along the display'),
 (207, "rf", SD, 'he holds a golden key by his face and winks', 'medium close, push'),
 (215, "rf", SD, 'price card $50 + YOUR OLD KEY; a neighbour drops her brass key and a bill into his bucket', '3/4 two-shot'),
 (221, "rf", SD, 'the frail 81-year-old mayor on a cane; the man winds him with a golden key', '3/4 medium'),
 (228, "rf", SD, 'the mayor does a backflip, the cane flies, the crowd cheers', '3/4 wide'),
 (234, "rf", SD, 'a long queue; the bucket overflows with brass keys; pill KEYS 0 -> 900; the man counts cash', '3/4 wide, push to the bucket'),
 (244, "rf", SD, "mom with two golden keys lifts the hero's hood and peers at his back with a magnifier; he rolls his eyes", '3/4 two-shot'),
 (252, "rf", SD, 'STREET: grandma sprints past the neighbours like an athlete; pill 0:00 -> 2:00, LAP 7', '3/4 tracking'),
 (261, "rf", SD, 'SQUARE: people freeze one by one like dominoes (rings flip RED in a row)', '3/4 wide, slide'),
 (265, "rf", SD, 'the whole square frozen; a pigeon walks between them', 'high wide, crane'),
 (267, "rf", SD, 'STREET: dad freezes behind his mower; the mower rolls on alone into the hedge', '3/4 medium'),
 (272, "rf", SD, 'PORCH: mom frozen mid-yawn, arms stretched', '3/4 medium, push'),
 (280, "rf", SD, "close: the golden key in grandma's back turns BACKWARDS by itself, sparks, CREAK", 'close detail -> pull back'),
 (286, "rf", SD, 'sparks stream up from the backs of all the frozen people; the clock tower hands spin', 'high wide'),
 (295, "rf", SD, 'RIVER: the man tips the bucket off the bridge: a waterfall of brass keys, SPLASH', '3/4 wide'),
 (306, "rf", SD, 'close: the one real brass key on a chain on his chest; he pats it', 'detail, push'),
 (313, "rf", SD, 'rise to his smug grin', 'medium close'),
 (319, "rf", SD, 'STREET: he carries a TV past frozen dad; the truck full of TVs; the hero behind a hedge clenches his fists', '3/4 wide, hero in the foreground'),
 (328, "rf", SD, 'POLICE STATION: the hero bursts in, hopeful', '3/4 medium'),
 (332, "rf", SD, 'the chief frozen with a donut halfway to his mouth; a cop frozen mid-sip; the hero pokes him', '3/4 medium, push'),
 (343, "rf", SD, "PORCH: the hero cranks the golden key in frozen mom's back with all his strength", '3/4 two-shot'),
 (351, "rf", SD, "the key spins backwards and sparks blow the hero's hair back", 'close, push'),
 (355, "rf", SD, "SQUARE: the hero leaps for the key on the man's chest", '3/4 low'),
 (360, "rf", SD, "the man holds him up by the hood at arm's length, grinning; the hero kicks the air", '3/4 two-shot low'),
 (368, "rf", SD, "the dangling hero's hand reaches the money bag in the man's other hand", 'close, push'),
 (379, "rf", SD, "he grabs it, drops and runs off with the bag; the man's jaw drops", '3/4 wide'),
 (385, "rf", SD, 'the man chases him, furious', '3/4 tracking'),
 (395, "rf", SD, 'FOUNTAIN: the chase around the fountain; pill LAP 1', 'high wide'),
 (400, "rf", SD, 'the clock tower minute hand jumps a whole hour each lap; pill -1 HOUR', '3/4 low on the tower'),
 (409, "rf", SD, "the hero glances at the man's chest key and gets an idea", 'medium, push'),
 (421, "rf", SD, 'they circle on opposite sides of the fountain', 'high wide'),
 (428, "rf", SD, "the man's fingertips almost touch the hood every time", '3/4 medium'),
 (437, "rf", SD, 'LAP 5: the man sweating', '3/4 tracking'),
 (442, "rf", SD, 'LAP 12: he flings off the gold jacket, it flies into the fountain', '3/4 medium'),
 (450, "rf", SD, 'LAP 20: slower', '3/4 side'),
 (454, "rf", SD, 'and slower: legs barely lift', '3/4 closer'),
 (456, "rf", SD, 'and slower: almost stopped; the hero jogs backwards, waving', '3/4'),
 (459, "rf", SD, 'CLIMAX: the last lunge — frozen in mid-air, one foot on the rim (ring RED)', '3/4 low, slow push'),
 (467, "rf", SD, 'close: his fingertips an inch from the hood; the hero peeks back', 'close'),
 (472, "rf", SD, 'the hero climbs the fountain and lifts the chain key off his neck', '3/4 medium'),
 (483, "rf", SD, 'POLICE: the hero winds the chief; the donut finally reaches his mouth', '3/4 medium'),
 (488, "rf", SD, 'PORCH: mom finishes her yawn, dad beside her, both hug the hero', '3/4 two-shot'),
 (492, "rf", SD, 'SQUARE: the hero zips from person to person; pill WOUND 0 -> 900', 'high wide'),
 (496, "rf", SD, "the hero's winding arm hangs like a noodle", '3/4 medium'),
 (500, "rf", SD, 'the rest of him sprints off to the next person, fresh', '3/4 tracking'),
 (505, "rf", SD, 'RIVER: a fire-truck crane lifts a giant magnet with a cluster of brass keys', '3/4 wide'),
 (515, "rf", SD, 'INTERROGATION: a cop cranks the frozen man for five minutes; pill 0:05:00', '3/4 medium'),
 (528, "rf", SD, "the man raises a finger 'one wind lasts a mon...' and freezes mid-word; the cop facepalms", '3/4 two-shot'),
 (535, "rf", N, 'BEDROOM 2:00 a.m.: the hero wide awake on his bed; mom sits down beside him', '3/4 wide, push'),
 (545, "rf", N, 'mom strokes his hair, looks at him tenderly', '3/4 medium'),
 (558, "rf", N, 'close mom: proud smile, a tear', 'close, slow push'),
 (561, "rf", N, 'the hero bounces on the bed, taps her shoulder: tag?', '3/4 medium'),
 (570, "rf", N, 'mom sighs, turns her back: her keyhole; the hero picks up the key', '3/4 medium'),
 (575, "rf", N, "'Wind me up.' — she smiles over her shoulder; he cranks; camera pulls out of the window; music up", '3/4 -> pull out'),
]
plan = []
for k, (w, loc, tod, what, cam) in enumerate(P):
    plan.append(dict(k=k, w=w, loc=loc, night=int(tod == N), tod=tod, what=what, cam=cam, t=W[w]["t0"]))
json.dump(plan, open(os.path.join(H, "plan.json"), "w"), indent=0)
with open(os.path.join(H, "SHOTLIST.md"), "w") as fh:
    fh.write("# V218 Wind-Up Key — shot list (generated by src/board.py; the directing is STORYBOARD.md)\n\n"
             "| # | t | words | loc | tod | what | camera |\n|---|---|---|---|---|---|---|\n")
    for i, p in enumerate(plan):
        w1 = plan[i + 1]["w"] if i + 1 < len(plan) else len(W)
        t1 = W[w1]["t0"] if w1 < len(W) else W[-1]["t1"]
        fh.write(f"| {i} | {p['t']:.1f} ({t1 - p['t']:.1f}) | {' '.join(x['w'] for x in W[p['w']:w1])} | {p['loc']} | {p['tod']} | {p['what']} | {p['cam']} |\n")
print(len(plan), "shots")
