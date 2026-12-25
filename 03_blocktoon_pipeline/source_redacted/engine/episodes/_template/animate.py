# animate.py — шаблон эпизода на tools/epkit.py. Новый эпизод: tools/ep.sh new <имя>.
# Один запуск = одна локация (свой сет + только нужные персонажи/реквизит); общий план склеек по словам голоса.
#   blender -b -P animate.py -- <out_dir> <loc> [res%=50] [spp=16] [mode: ""|dry|hook|shots:k,k|frames:a,b]
#   или целиком: tools/ep.sh dry|draft|final <папка эпизода>
import os, sys, math, random
sys.path.insert(0, os.path.join(os.environ["STUDIO_ROOT"], "tools"))
import epkit as E; E.init(__file__)
from epkit import *                                     # FW, char, tp, hold_obj, swap, show_from, vis, look, push, nudge, face_cam, …
import factory as F, act as A, autocam as AC, vfx, setkit as K, cast
from autocam import Subject
from mathutils import Vector as V, Quaternion

# ------------------------------------------------------------------ план склеек (одинаковый во всех локациях)
# BEATS: (первое слово бита, [чередование планов «subject:крупность»], {слово: план — якорь на конкретном слове})
#   крупность: w — общий, m — средний, c — крупный, xc — сверхкрупный/вставка. На каждую реплику — лицо говорящего (c/xc).
BEATS = [
    (0, ["hero:m", "heroface:c"], {}),
]
SUBJ_LOC = {"hero_room": "house"}                     # subject → локация (всё «hero*» и прочее — по HERO_LOC)
HERO_LOC = [(1, "house")]                             # (кадр, где герой) — с какого кадра герой в какой локации
PUNCH = []                                            # слова-акценты: план с ударным наездом
HOOK_ORDER = [0]                                      # слова хука, с которых начинаются планы хука (по всем локациям)
HOOK_LOCS = ["house"]                                 # какие локации рендерят хук (tools/ep.sh читает эту строку)
E.plan(BEATS, SUBJ_LOC, HERO_LOC, seed=3)

# ================================================================== ДОМ
if LOC == "house":
    import house as HS
    HOUSE = HS.build(V((0, 0, 0))); norm(HOUSE, ("bed_head", "bed_foot", "tv_screen")); M = HOUSE["marks"]
    hero = char("hero", "hero", M["living"])
    tick("house built")
    # … ключи действий по словам: A.hands_up(hero, FW(12), 4); tp(hero, FW(30), M["kitchen"], 90); …
    # ручные планы поверх автокамеры (номер — глобальный, из shots.json): MANUAL[k] = push(p0, t0, lens) / face_cam(hero)
    HOOK_SHOTS.update({
        0: (FW(0), lambda i, u: look(hp(hero) + V((0, -4.0 + 0.8 * ease(u), 0.6)), hp(hero), 35)),
    })
    SUB.update({
        "hero": Subject(follow(hero), (0, -1, 0), 1.4, az=(-60, 60)),
        "heroface": Subject(follow(hero), (0, -1, 0), 1.4, az=(-22, 22), el=(-8, 12)),
    })
    # самая сильная эмоция — большим крупным планом: MANUAL[shot_at(12)] = emo_cam(hero)

tick("story keys")
E.run(punch=PUNCH, hook_order=HOOK_ORDER)
