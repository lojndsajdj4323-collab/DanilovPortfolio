# V218 faces: per character a list of (shot k, frame offset from the shot start, emotion) -> faces_w.json "_frames".
# One emotion per line; "sleep" = ran down (eyes shut); talking = mouth only (_talk word ranges).
import json, os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(os.path.join(H, "voice", "words.json"))); PLAN = json.load(open(os.path.join(H, "plan.json")))
SF = lambda k: round(W[PLAN[k]["w"]]["t0"] * 30) + 1
F = {   # GAG PASS (2026-12-07): shots 0-18 (loc rf)
    "teacher": [(0, 0, "smile2"), (0, 14, "sleep")],
    "boy": [(0, 0, "smile2"), (2, 0, "smug"), (7, 0, "smug")],
    "sk1": [(0, 0, "bored"), (1, 0, "surprised2"), (2, 8, "excited2")], "sk2": [(0, 0, "sleepy"), (1, 0, "surprised2"), (2, 10, "happy2")],
    "sk3": [(0, 0, "bored"), (1, 0, "surprised2"), (2, 6, "laugh2")], "sk4": [(0, 0, "bored"), (1, 0, "surprised2"), (2, 12, "excited2")],
    "kidC": [(3, 0, "determined"), (12, 0, "sleepy"), (14, 0, "sleepy"), (14, 4, "excited2")],
    "gma": [(3, 0, "sleep"), (3, 20, "excited2"), (4, 0, "excited2")],
    "dad": [(5, 0, "happy2"), (5, 10, "sleep"), (6, 0, "sleep"), (7, 0, "sleep"), (7, 20, "confused")],
    "pjA": [(8, 0, "laugh2"), (8, 10, "sleep")], "pjB": [(8, 0, "excited2"), (8, 16, "sleep")], "pjC": [(8, 0, "happy2"), (8, 24, "sleep")],
    "mom": [(8, 0, "smile"), (8, 34, "shock2"), (9, 0, "sleep")], "dadpj": [(9, 0, "sleep")],
    "spinner": [(10, 0, "angry2")], "karen": [(10, 0, "determined")], "oldman": [(10, 0, "happy2")],
    "mom2": [(11, 0, "determined"), (12, 0, "determined")], "kidA": [(11, 0, "sleepy"), (12, 0, "sleepy"), (12, 6, "surprised2")],
    "mom3": [(11, 0, "determined"), (13, 0, "determined")], "kidB": [(11, 0, "sleepy"), (13, 0, "sleepy"), (13, 5, "surprised2")],
    "mom4": [(11, 0, "determined"), (14, 0, "happy")],
    "nmom": [(15, 0, "smile2"), (16, 0, "confused")], "mail": [(15, 0, "sleep"), (15, 9, "shock2")],
    "coach": [(17, 0, "determined"), (18, 0, "nervous_sweat")],
    "op1": [(17, 0, "smug")], "op2": [(17, 0, "bored")], "op3": [(17, 0, "happy2")], "op4": [(17, 0, "smug"), (18, 0, "happy2")],
}
# ---- acts 1 end .. 7, REF1 gag board (2026-12-07)
def add(who, *keys): F.setdefault(who, []).extend(keys)
add("pl3", (19, 0, "determined"), (20, 6, "sleep")); add("coach", (20, 0, "smile2"), (20, 22, "annoyed"))
add("dad", (21, 0, "happy2"), (22, 0, "happy2"), (22, 10, "sleep"), (23, 0, "sleep"), (25, 0, "sleep"), (33, 0, "determined"))
add("mom", (23, 0, "smile2"), (29, 0, "determined"), (30, 0, "nervous_sweat"), (31, 0, "dead_inside"), (31, 4, "sleep"), (32, 0, "sleep"),
    (33, 0, "sleep"), (33, 30, "excited2"), (34, 0, "determined"))
add("nurse", (24, 0, "think2"), (24, 20, "confused")); add("babyh", (24, 0, "happy2")); add("baby1", (24, 0, "sleep")); add("baby2", (24, 0, "smile2"))
add("hero", (24, 0, "happy2"), (25, 0, "excited2"), (25, 22, "smug"), (26, 0, "excited2"), (27, 0, "laugh2"), (28, 0, "excited2"), (29, 0, "laugh2"),
    (30, 0, "excited2"), (31, 0, "smug"), (34, 0, "laugh2"))
for w in ("sk1", "sk2", "sk3", "sk4", "kidA", "kidB", "kidD"): add(w, (26, 0, "sleep"))
add("kidA", (32, 0, "annoyed")); add("kidB", (32, 0, "bored")); add("nkid", (32, 0, "annoyed"))
# ---- acts 3-7 (35-89)
add("gold", (35, 0, "smug"), (36, 0, "smile2"), (37, 0, "wink"), (38, 0, "smug"), (39, 0, "evil_grin"), (40, 0, "smug"), (41, 0, "evil_grin"),
    (50, 0, "evil_grin"), (51, 0, "smug"), (52, 0, "evil_grin"), (53, 0, "smug"), (58, 0, "smug"), (59, 0, "evil_grin"), (60, 0, "smug"), (61, 6, "shock2"),
    (62, 0, "rage"), (63, 0, "angry2"), (64, 0, "angry2"), (65, 0, "rage"), (66, 0, "rage"), (67, 0, "angry2"), (68, 0, "nervous_sweat"), (69, 0, "nervous_sweat"))
add("goldsh", (69, 0, "nervous_sweat"), (70, 0, "dizzy"), (71, 0, "dead_inside"), (72, 0, "sleepy"), (73, 0, "rage"), (73, 10, "sleep"), (74, 0, "sleep"),
    (75, 0, "sleep"), (82, 0, "sleep"), (82, 30, "sleepy"), (83, 0, "smug"), (83, 30, "sleep"))
add("mayor", (39, 0, "sleep"), (39, 34, "surprised2"), (40, 0, "excited2"))
add("karen", (38, 0, "starstruck"), (79, 0, "sleep"))
for w in ("karen", "oldman", "spinner", "mom2", "mom3", "mom4", "nmom", "boy", "kidA", "kidB", "kidD", "nkid"):
    add(w, (36, 0, "starstruck"), (37, 0, "jaw_drop"), (39, 0, "think2"), (40, 18, "excited2"), (41, 0, "happy"), (44, 0, "smile2"), (44, 30, "sleep"), (45, 0, "sleep"),
        (49, 0, "sleep"), (78, 0, "sleep"), (78, 10, "excited2"))
add("oldman", (43, 0, "jaw_drop")); add("spinner", (43, 0, "jaw_drop"))
add("gma", (43, 0, "excited2"), (44, 0, "sleep"), (48, 0, "sleep"))
add("mom", (42, 0, "skeptical"), (47, 0, "sleep"), (56, 0, "sleep"), (77, 0, "laugh2"), (84, 0, "smile2"), (85, 0, "in_love"), (86, 0, "cry_laugh"),
    (87, 0, "surprised2"), (88, 0, "sleepy"), (89, 0, "smile2"))
add("dad", (46, 0, "happy2"), (46, 2, "sleep"), (53, 0, "sleep"), (77, 0, "happy2"))
add("hero", (42, 0, "side_eye"), (53, 0, "angry2"), (54, 0, "determined"), (55, 0, "confused"), (56, 0, "determined"), (57, 0, "panic"), (58, 0, "angry2"),
    (59, 0, "scared2"), (60, 0, "determined"), (61, 0, "excited2"), (62, 0, "scared2"), (63, 0, "determined"), (65, 20, "smug"), (66, 0, "wink"), (67, 0, "excited2"),
    (70, 0, "smug"), (72, 0, "laugh2"), (73, 0, "scared2"), (74, 0, "shock2"), (75, 0, "excited2"), (76, 0, "determined"), (77, 0, "happy2"), (78, 0, "excited2"),
    (79, 0, "dead_inside"), (80, 0, "excited2"), (84, 0, "happy2"), (85, 0, "smile2"), (86, 0, "smile2"), (87, 0, "excited2"), (88, 0, "smile2"), (89, 0, "happy2"), (89, 50, "laugh2"))
add("chief", (54, 0, "sleep"), (55, 0, "sleep"), (76, 0, "sleep"), (76, 14, "happy2"), (82, 0, "skeptical"), (83, 34, "annoyed"))
add("cop", (54, 0, "sleep"), (82, 0, "skeptical"), (83, 0, "annoyed")); add("fire1", (81, 0, "excited2")); add("fire2", (81, 0, "excited2"))
for w in F: F[w] = sorted(F[w])
import sys; sys.path.insert(0, H); from cast_v218 import CAST
for who in CAST: F.setdefault(who, [(0, 0, "smile")])
frames = {who: [[SF(k) + off, e] for k, off, e in v] for who, v in F.items()}
out = {who: [] for who in F}
out["_frames"] = frames
out["_talk"] = {}
json.dump(out, open(os.path.join(H, "faces_w.json"), "w"), indent=0); print("faces_w.json", len(F))
