# V218 cast. Two kinds of entries:
#   look  = a dressed Studio dummy from the cast base (my/castlooks: textures with its skin + its own hair/hats/accessories via acclib)
#   lib   = an outfit from my/outfits_gpt/lib (skin baked by src/dress.py) + a hair-library hair + optional single accessories
#           taken from a Studio look ((look, item-id substring, tint or None)).
# Every entry: base = Studio body ("k1" kid / "teach" adult).
SKIN = dict(pale=(255, 226, 200), light=(241, 194, 160), peach=(255, 204, 153), tan=(214, 160, 112), brown=(160, 104, 68), dark=(104, 66, 44))
HAIRC = dict(black=(40, 34, 32), brown=(110, 70, 40), dkbrown=(70, 44, 28), blond=(235, 200, 120), grey=(180, 180, 186), white=(236, 236, 240),
             auburn=(140, 60, 40), gold=(250, 206, 90))
ORANGE = (255, 128, 24)
GOLD = (236, 178, 40)


def L(outfit, s=None, thick=None, skip=()): return dict(kind="look", look=outfit, s=s, thick=thick, skip=list(skip))


def B(outfit, base, skin, s, thick, hair=None, acc=(), parts=None, recolor=None):
    return dict(kind="lib", outfit=outfit, base=base, skin=skin, s=s, thick=thick, hair=hair, acc=list(acc), parts=parts, recolor=recolor)


CAST = {
    # ---- the family
    # the house hero FOREVER (since 2026-11-30): Dino Kid from Studio — white tee, jeans, white sneakers, spiky acid-orange hair (glow)
    "hero": dict(kind="studio", base="hero", s=0.80, thick=1.0),
    "hero_old": B("hero_football", "k1", "peach", 0.82, 1.0, hair=("003", "dkbrown"), acc=[("Kid", "YellowHoodie", ORANGE)],
              parts=dict(torso="hero_football", arms="hero_football", legs="hero_winter")),
    "mom": L("fam_mom2_1"),
    "dad": L("fam_dad2_1"),
    "dadpj": L("fam_dad2_2"),               # dad in his robe + pyjamas (bedtime)
    "gma": L("fam_gma2_lavender"),
    # ---- neighbours (act 1)
    "nmom": L("nb_mom_1"),                  # winds the neighbour kid in the hook
    "nkid": L("fam_bro_small_dino_a"),      # the hook kid
    "oldman": L("nb_oldman_2"),
    "karen": L("nb_karen_1"),               # the grocery bag, runs down mid-step
    "boy": L("nb_friend2_1"),               # winds her again
    "spinner": L("nb_dad_2"),               # cannot reach his own keyhole
    "mom2": L("nb_mom_2"), "mom3": L("nb_karen_2"), "mom4": L("fam_mom2_2"),
    "kidA": L("fam_sis_small_1"), "kidB": L("nb_friend_girl_1"), "kidC": L("fam_bro_small_2"), "kidD": L("fam_sis_small_2"),
    # ---- school / park
    "coach": L("sc_principal_2"),
    "pl1": B("sc_jock_1", "teach", "brown", 0.92, 1.0, hair=("001", "black")),
    "pl2": B("sc_jock_1", "teach", "pale", 0.9, 1.0, hair=("031", "blond")),
    "pl3": B("sc_jock_1", "teach", "dark", 0.93, 1.05, hair=("008", "black")),
    "pl4": B("sc_jock_1", "teach", "tan", 0.9, 1.0, hair=("003", "brown")),
    "pl5": B("sc_jock_1", "teach", "light", 0.91, 1.0, hair=("021", "auburn")),
    "pl6": B("sc_jock_1", "teach", "peach", 0.92, 1.0, hair=("002", "dkbrown")),
    "sk1": L("sc_nerd_1"), "sk2": L("sc_nerd_2"), "sk3": L("sc_nerd_3"), "sk4": L("sc_gamer_1"), "sk5": L("sc_gamer_2"),
    "sk6": L("sc_quiet_1"), "sk7": L("sc_quiet_2"), "sk8": L("nb_friend_girl_2"),
    # ---- the man in gold, the mayor, the town
    "gold": B("rc_boss_2", "teach", "tan", 1.12, 1.08, hair=("002", "black", "049"), recolor="gold"),
    "goldsh": B("rc_boss_2", "teach", "tan", 1.12, 1.08, hair=("002", "black", "049"), recolor="gold"),   # the same man, jacket off (lap 12)
    "mayor": L("sc_principal_1"),
    "chief": B("tw_cop2_1", "teach", "light", 1.08, 1.35, hair=("031", "brown", "047"), acc=[("police_officer", "PoliceSergeantCap", None)]),
    "cop": B("tw_cop2_2", "teach", "brown", 1.02, 1.05, hair=("001", "black"), acc=[("police_officer", "PoliceSergeantCap", None)]),
    "fire1": B("tw_firefighter_1", "teach", "tan", 1.04, 1.1, hair=("008", "brown")),
    "fire2": B("tw_firefighter_2", "teach", "dark", 1.02, 1.05, hair=("001", "black")),
    # ---- REF1 hook: three kids in pyjamas (pillow fight at bedtime); hue = pyjama colour shift
    "pjA": B("hero_pyjamas", "k1", "light", 0.8, 1.0, hair=("031", "blond")),
    "pjB": B("hero_pyjamas", "k1", "brown", 0.76, 1.0, hair=("008", "black"), recolor="hue:150"),
    "pjC": B("hero_pyjamas", "k1", "pale", 0.72, 1.0, hair=("021", "auburn"), recolor="hue:250"),
    "teacher": L("sc_teacher2_1", skip=["hat"]),        # the bowler hat's built-in moustache sat on the back of her head
    "mail": B("tw_delivery_1", "teach", "tan", 1.0, 1.05, hair=("001", "black")),
    "op1": B("sc_jock_1", "teach", "light", 0.9, 1.0, hair=("003", "blond"), recolor="hue:215"),
    "op2": B("sc_jock_1", "teach", "brown", 0.92, 1.0, hair=("001", "black"), recolor="hue:215"),
    "op3": B("sc_jock_1", "teach", "pale", 0.9, 1.0, hair=("021", "auburn"), recolor="hue:215"),
    "op4": B("sc_jock_1", "teach", "dark", 0.93, 1.05, hair=("008", "black"), recolor="hue:215"),
    "nurse": B("tw_nurse_1", "teach", "light", 1.0, 1.0, hair=("021", "auburn")),
    "baby1": L("fam_baby_1"), "baby2": L("fam_baby_1", s=0.56), "babyh": dict(kind="studio", base="hero", s=0.56, thick=1.1),   # baby hero = tiny Dino Kid (orange hair)
    "gpa": L("fam_gpa_2"), "nb1": L("nb_karen_2"), "nb2": L("nb_oldman_1"),
}
