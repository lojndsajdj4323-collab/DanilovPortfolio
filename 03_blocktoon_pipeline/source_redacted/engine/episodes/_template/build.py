# build.py — сборка эпизода на tools/epbuild.py: здесь только звук и вставки.
#   python -X utf8 build.py <story_frames_dir> <out.mp4> [hook_frames_dir] [--nocaps]
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.environ["STUDIO_ROOT"], "tools"))
import epbuild as B
from epbuild import EL
FW = B.words(HERE)

# музыка: путь от MUSIC_DIR без расширения; одна тема на крупный блок, смена только на повороте; около −34 LUFS под голосом −15
#   (слово | None = с начала, "папка/трек" | None = тишина, сдвиг трека с, LUFS)
MUSIC_PLAN = []
# звуки по словам: (кадр истории, файл от SFX_DIR | EL("имя"), dB пика[, сек звука])
EV = []
HOOK_SFX = []                                                  # (слово хука, звук, dB)
INSERTS = []                                                   # (слово0, слово1, "inserts/x.png") — стоп-кадр + 2D-наезд
B.run(HERE, music=MUSIC_PLAN, ev=EV, hook_sfx=HOOK_SFX, inserts=INSERTS)
