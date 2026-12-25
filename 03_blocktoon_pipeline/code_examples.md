# Blocktoon — code extracts

Ниже приведены короткие фрагменты из рабочего контура. Они сохранены как reference extracts. Секреты, пользовательские пути и конкретные имена приватных ассетов заменены на placeholders.

## 1. Сборка кадра, аудио и субтитров

Источник: `engine/tools/epbuild.py` и episode `build.py`.

```python
# episode build.py
HERE = os.path.dirname(os.path.abspath(__file__))
MIX = os.path.join(HERE, "audio_in", "mix.wav")

import epbuild as B

# words.json используется и для планирования captions, и для привязки событий
frame_of_word = B.words(HERE)

# episode-specific sound plan remains small and reviewable
B.run(
    HERE,
    music=MUSIC_PLAN,
    ev=SFX_EVENTS,
    beds=AMBIENCE_BY_LOCATION,
    inserts=INSERTS,
    argv=sys.argv,
)
```

Внутри `epbuild.run` речь нормализуется к целевому уровню, звуковые события размещаются по word timing, фоновые дорожки собираются по локациям, затем captions накладываются последним слоем.

## 2. Камера и движение

Источник: `my/episodes/V218-wind-up-key/animate.py`.

```python
def wide(c, az, d, h, tz=0.0, lens=24, push=0.10, slide=0.0,
         e="inout", fstop=8.0, roll=(0, 0), look1=None):
    c = V(c)
    dv = cdir(az)
    sd = rot_z(dv, 90)
    p0 = c + dv * d + V((0, 0, h))
    p1 = c + dv * d * (1 - push) + sd * slide + V((0, 0, h * (1 - push * 0.4)))
    return fly(
        p0,
        p1,
        c + V((0, 0, tz)),
        V(look1) if look1 is not None else c + V((0, 0, tz)),
        lens=(lens, lens),
        roll=roll,
        e=e,
        fstop=fstop,
    )


def talk(J, f, az=22, d=5.2, h=0.5, push=0.8,
         lens=(30, 32), tz=-0.5, fstop=4.5):
    hd = head_at(J, f) + V((0, 0, tz))
    fw = rot_z(fwd_of(J, f), az)
    return fly(
        hd + fw * d + V((0, 0, h)),
        hd + fw * (d - push) + V((0, 0, h * 0.9)),
        hd,
        hd,
        lens=lens,
        e="inout",
        fstop=fstop,
    )
```

Общий план и диалоговый close-up оформлены разными helper-ами. Это делает режиссёрские решения читаемыми и позволяет менять стиль без ручного редактирования десятков ключей.

## 3. Синхронное действие пропа и персонажа

Источник: `my/episodes/V218-wind-up-key/animate.py`.

```python
def crank(KY, J, f, n=1, gap=6, half=True, jolt=0.10, Wd=None, side=None):
    for i in range(n):
        ff = f + i * gap
        key_spin(KY, ff, 180 if half else 360, dur=max(3, gap - 2))
        if J is not None and jolt:
            sc.frame_set(ff)
            bpy.context.view_layer.update()
            cur = {
                k_: tuple(math.degrees(x) for x in J[k_].rotation_quaternion.to_euler("XYZ"))
                for k_ in ("torso", "kneeR", "kneeL", "neck", "shoulderR", "shoulderL")
            }
            k_ = jolt * 100
            A.pose(J, ff, **cur)
            A.pose(
                J,
                ff + 3,
                torso=(cur["torso"][0] + k_ * 0.6, cur["torso"][1], cur["torso"][2]),
                kneeR=(cur["kneeR"][0] + k_, 0, 0),
                kneeL=(cur["kneeL"][0] + k_, 0, 0),
                neck=(cur["neck"][0] - k_ * 0.5, cur["neck"][1], cur["neck"][2]),
            )
            A.pose(J, ff + gap - 1, **cur)
```

## 4. Проверка движения без рендера

Источник: `my/qa/qa_motion.py`.

```python
JUMP_U, SPIN_D, SLIDE_U = 1.2, 45.0, 0.25

if st and st0:
    d = (p - p0).length
    if d > JUMP_U:
        probs.setdefault((key, "JUMP"), []).append((f, round(d, 2)))

    ang = math.degrees(q0.rotation_difference(q).angle)
    if ang > SPIN_D:
        probs.setdefault((key, "SPIN"), []).append((f, round(ang)))

    if fp and fp0 and d > SLIDE_U:
        rel = max(
            ((fp[i] - p) - (fp0[i] - p0)).length
            for i in range(min(len(fp), len(fp0)))
        )
        if rel < 0.02:
            probs.setdefault((key, "SLIDE"), []).append((f, round(d, 2)))
```

Проверка работает по сохранённому `.blend`, поэтому её можно запускать до сборки MP4 и быстро возвращать ошибку в конкретный shot.

## 5. Сегментная проверка

Источник: `my/qa/seg.py`.

```python
MIN_SEGMENT_SECONDS = 9.0
MAX_SEGMENT_SECONDS = 12.0
STILLS_PER_SHOT = 3

# для каждого shot берём начало, середину и конец
frames = [shot_start + 2, (shot_start + shot_end) // 2, shot_end - 2]
```

Так проверяется читаемость действия и геометрия до дорогого полного рендера. После approval сегменты собираются в общий ролик.

## 6. Безопасное управление секретами

В исходном контуре ключ хранится во внешнем локальном хранилище и не печатается командой запуска. В reference-коде секреты должны выглядеть так.

```python
from os import environ

ELEVENLABS_VOICE_ID = environ["ELEVENLABS_VOICE_ID"]
# API key is loaded by the local keystore layer and never written to logs.
```

В этот портфолио-кейс не попали `.env`, keystore, локальные пользовательские ассеты и реальные ключи.
