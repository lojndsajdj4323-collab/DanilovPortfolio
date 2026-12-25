# Blocktoon — production pipeline for AI-assisted Roblox Shorts

## Роль проекта

**Статус проверки.** Это source snapshot реального локального production pipeline. В текущем окружении проверены структура, исходники, JSON-конфигурация и согласованность 9:16 output. Blender render, private assets и FFmpeg media run имеют статус `NOT TESTED`.

Blocktoon — локальный производственный контур для создания вертикальных анимационных Shorts. Проект принимает утверждённый текст и голос, собирает сцену из переиспользуемых R6-персонажей и локаций, ставит камеру и анимацию по таймингам речи, добавляет субтитры и звук, затем прогоняет серию автоматических проверок перед выдачей ролика.

Это оформленный обезличенный кейс по рабочему проекту. В портфолио показана архитектура и выборочные фрагменты кода. Ключи, локальные пути, пользовательские ассеты и служебные идентификаторы намеренно не включены.

## Бизнес-задача

Нужно выпускать короткие ролики в стабильном формате, сохраняя узнаваемый стиль и управляемое качество. Ручная сборка каждого эпизода с нуля даёт повторяющиеся ошибки.

- реплики и субтитры расходятся по времени;
- персонаж может исчезнуть на монтажном стыке или начать скользить;
- камера обрезает лицо или ключевой объект;
- свет и материалы меняются между сценами;
- исправление одной сцены заставляет пересобирать весь ролик;
- финальный рендер дорогой по времени и диску.

## Что было сделано

Я оформил эпизод как воспроизводимый пакет данных и кода. Сценарная логика, план кадров, персонажи, локации, голосовые тайминги, face tracks, look и QA лежат рядом с эпизодом. Общий движок отвечает за сборку, а episode-specific код описывает режиссуру конкретного ролика.

### Архитектура

```text
approved script + voice
          |
          v
voice/words.json  ------->  plan.json / shots.json
          |                         |
          v                         v
faces_w.json  +  cast_v218.py  +  animate.py
                                      |
             +------------------------+------------------------+
             |                        |                        |
             v                        v                        v
        camera helpers          character actions          props / FX
             |                        |                        |
             +------------------------+------------------------+
                                      v
                           Blender scene + blend artifact
                                      |
                 +----------------+--+----------------+
                 |                |                   |
                 v                v                   v
              dry/mid          draft              selective shots
                 |                |                   |
                 +----------------+-------------------+
                                  v
                            build.py / epbuild
                                  |
             voice + SFX + ambience + music + captions + grade
                                  |
                                  v
                        draft or final MP4 + QC reports
```

## Основной workflow

1. Текст фиксируется в episode folder и проходит проверку точного согласованного варианта.
2. Голос генерируется кусками. Для каждого слова сохраняются `t0` и `t1`.
3. `plan.json` связывает начало реплики с кадром, локацией, действием и камерой.
4. `faces_w.json` хранит события выражений для персонажей.
5. `animate.py` создаёт сцену и ключи Blender. Общие помощники отвечают за движение, камеру, пропы, свет и постановку.
6. `ep.sh dry` строит сцену и собирает проблемы постановки без дорогого рендера.
7. `ep.sh mid` и `ep.sh draft` дают быстрый просмотр. Для исправления можно перерендерить отдельные планы.
8. `build.py` объединяет кадры, речь, эффекты, фоны, музыку, субтитры и цветовой grade.
9. `qa_motion.py`, `qa_geo.py`, `qa_rig.py` и сегментный workflow проверяют движение, пересечения, позы и читаемость кадров.
10. `ep.sh final` собирает 1080×1920 и 4K-версию после проверки.

## Доказательства рабочего контура

В исходном проекте есть три последовательных эпизода `V218-wind-up-key`, `V219-million-words` и `V220-hiccup`. Для V218 сохранены режиссёрская документация, shot plan, voice timings, face tracks, generated scene code и draft video. Для V219 и V220 есть Blender artifacts, draft/part videos, staging logs и логи рендера.

### Что показывает работодатель

- Я умею разделять общий движок и логику отдельного эпизода.
- Я связываю медиа-тайминг с кадрами, а не выставляю субтитры вручную.
- Я закладываю воспроизводимые проверки до финального рендера.
- Я умею локализовать пересборку до отдельных shot или сегмента.
- Я рассматриваю финальный ролик как pipeline artifact с проверяемыми входами и выходами.

## Примеры кода

Подробные безопасные extracts находятся в [code_examples.md](code_examples.md). В них сохранена логика исходного проекта, а секреты и приватные значения заменены на placeholders.

Полный обезличенный source snapshot находится в [source_redacted/README.md](source_redacted/README.md). В нём лежат реальные файлы CLI, episode assembly, camera helpers, QA-модули и конфигурация V218, а не только короткие фрагменты.

### Синхронизация слова с кадром

```python
FPS = 30
words = json.load(open(os.path.join(HERE, "voice", "words.json"), encoding="utf8"))
frame_of_word = lambda index: round(words[index]["t0"] * FPS) + 1
```

Один источник тайминга используется для плана кадра, озвучки, звуковых событий и субтитров. Это уменьшает рассинхрон при повторной сборке.

### Движение по свободной траектории

```python
def walk_path(J, f0, f1, pts, fn=None, **kw):
    fn = fn or walk_w
    pts = [V(p) for p in pts]
    lengths = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    total = sum(lengths)
    frame = f0

    for i, length in enumerate(lengths):
        end = f1 if i == len(lengths) - 1 else f0 + int(
            round((f1 - f0) * sum(lengths[:i + 1]) / total)
        )
        if end > frame:
            fn(J, frame, end, pts[i], pts[i + 1], **kw)
        frame = end
```

Камера и персонаж получают одну и ту же сценическую геометрию. Для проходов рядом с мебелью используются полилинии, поэтому персонаж не пересекает декорации прямой траекторией.

### Событие, которое видно и слышно

```python
def crank(KY, J, f, n=1, gap=6, half=True, jolt=0.10):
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
            A.pose(J, ff, **cur)
            A.pose(J, ff + gap - 1, **cur)
```

Действие ключа меняет сразу несколько слоёв. Проп вращается, персонаж получает короткую реакцию, а sound event привязывается к тому же слову или кадру.

### Отдельный рендер только изменённых планов

```bash
# быстрый прогон постановки
engine/tools/ep.sh dry V218-wind-up-key

# черновик с автоматическими QC-проверками
engine/tools/ep.sh draft V218-wind-up-key 4

# выборочный перерендер планов
engine/tools/ep.sh shots V218-wind-up-key rf 73,74 draft 35 8
```

## Контроль качества

Проверки разделены по типу ошибки.

| Проверка | Что ловит | Порог или правило |
|---|---|---|
| Motion QA | телепорт, резкий spin, скольжение, исчезновение, потерю персонажа после cut | `JUMP > 1.2`, `SPIN > 45°`, `SLIDE > 0.25` на кадр |
| Geometry QA | пересечения персонажей и объектов, выходы из кадра, контактные ошибки | анализ BVH по выбранному диапазону кадров |
| Rig QA | неправильный взгляд, плохой контакт рук и пропов, проблемы staging | проверка по shot и actor metadata |
| Segment QA | читаемость начала, середины и конца каждого плана | 3 stills на shot, целевые сегменты 9–12 секунд |
| Render QA | пропущенные кадры, flash frames, звук, captions | проверка `MISSING`, автоматическая flash защита и итоговый QC log |

## Метрики из исходного репозитория

Это технические показатели snapshot проекта. Они не выдаются за коммерческие KPI.

- 3 последовательных активных episode folders.
- V218 содержит 5 546 строк episode-specific `animate.py`.
- V218 содержит 90 planned shots и 578 word timing entries.
- V218 рассчитан на вертикальный формат 9:16 и выбранный look `T_ref1`.
- Для сегментной проверки используется диапазон 9–12 секунд и 3 stills на shot.
- CLI контура содержит 7 рабочих операций `new`, `dry`, `mid`, `draft`, `final`, `shots`, `build`.
- Финальная команда собирает базовый вертикальный файл и 4K-версию 2160×3840.

Подробные значения находятся в [metrics.json](metrics.json). Конфигурация запуска описана в [config.example.env](config.example.env).

## Ограничения и решения

- Финальный Blender render зависит от локальной версии Blender, GPU и ассетов. Поэтому в кейсе отдельно показаны artifact logs и быстрые этапы проверки.
- В репозитории есть legacy-участки и episode-specific patches. В кейсе они представлены как часть production hardening, а общая архитектура отделена от конкретной истории V218.
- В snapshot V218 человекочитаемый `STORYBOARD.md` и сгенерированные `SHOTLIST.md`/`plan.json` содержат следы разных итераций режиссуры. Для воспроизводимой сборки источником истины служат `plan.json`, `shots.json` и `animate.py`, а storyboard используется как режиссёрская спецификация.
- В отдельных episode files сохранились исторические комментарии с номерами V216/V217. Это технический долг snapshot, а не отдельные версии общего engine.
- Секреты ElevenLabs и локальные пользовательские пути не входят в reference extracts.

## Карта исходников

- [engine/tools/ep.sh](source_redacted/engine/tools/ep.sh)
- [engine/tools/epbuild.py](source_redacted/engine/tools/epbuild.py)
- [my/qa/qa_motion.py](source_redacted/qa/qa_motion.py)
- [my/qa/seg.py](source_redacted/qa/seg.py)
- [V218 animate.py](source_redacted/episode_v218/animate.py)
- [V218 build.py](source_redacted/episode_v218/build.py)
- [source snapshot index](source_redacted/README.md)
