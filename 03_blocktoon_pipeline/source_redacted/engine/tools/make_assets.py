# make_assets.py — генерирует картинки, которые нужны движку: статичные лица и текстуры дома.
# В поставке картинок нет: всё рисует код на машине покупателя и кладёт в CACHE_DIR. Готовые файлы не перегенерируются.
#   python -X utf8 tools/make_assets.py
import os, runpy, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import settings, face2d

FACE_SIZE = 1024


def faces():
    os.makedirs(settings.FACES_DIR, exist_ok=True); made = 0
    for name in face2d.P:
        path = os.path.join(settings.FACES_DIR, name + ".png")
        if not os.path.exists(path):
            face2d.draw_face(face2d.params(name), FACE_SIZE).save(path); made += 1
    return made


def textures():
    os.makedirs(settings.TEX_DIR, exist_ok=True)
    if len(os.listdir(settings.TEX_DIR)) >= 9:
        return False
    runpy.run_path(os.path.join(settings.ROOT, "sets", "house_tex.py"), run_name="__main__")
    return True


if __name__ == "__main__":
    print(f"ASSETS faces new={faces()} textures_generated={textures()} cache={settings.CACHE_DIR}")
