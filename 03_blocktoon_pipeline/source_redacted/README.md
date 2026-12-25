# Blocktoon source snapshot

Это обезличенный пакет реального исходного кода из production snapshot эпизода `V218-wind-up-key`. Здесь сохранены исходные Python и shell-модули engine, episode assembly и QA. Это reviewable source pack, а не набор псевдокода.

## Состав

- `engine/` — общий engine. Здесь лежат CLI, scene helpers, camera/rig/face systems, voice tools, Blender setup, render server, captions, VFX и post-build.
- `episode_v218/` — episode-specific код V218, включая `animate.py`, scene modules, camera, cast, look, build, media helpers и shell-команды.
- `qa/` — motion, geometry, rig, segment и локальные QA-проверки.
- `episode_v218/plan.json`, `faces_w.json`, `pills.json`, `ASPECT` и `LOOK_CHOICE` — безопасные входные данные, которые позволяют понять, как код получает режиссёрскую конфигурацию.

## Ключевые файлы

- `engine/tools/ep.sh` — рабочий CLI с режимами `new`, `dry`, `mid`, `draft`, `final`, `shots` и `build`.
- `engine/tools/epbuild.py` — сборка кадров, речи, SFX, ambience, music, captions и grade.
- `engine/tools/keystore.py` и `engine/tools/key_window.py` — граница внешнего хранения ElevenLabs key без включения самого ключа.
- `episode_v218/animate.py` — полная episode-specific постановка V218, 5 546 строк.
- `episode_v218/a_head.py`, `a_cam.py`, `a_tail.py`, `a_home.py`, `a_town.py` — scene, character, camera и cleanup layers.
- `episode_v218/build.py` и `episode_v218/src/*` — media build, captions, voice prep, mixing, stills и final assembly.
- `qa/qa_motion.py`, `qa/qa_geo.py`, `qa/qa_rig.py`, `qa/seg.py` — автоматические quality gates.

## Обезличивание

Из пакета исключены `.env`, keystore-файл с секретом, токены, локальные пользовательские пути, Blender-файлы, MP4, voice files, image libraries и приватные ассеты. В коде сохранены вызовы внешних секретов и переменных окружения как архитектурная граница, но их значения отсутствуют. Путь установленного Blender заменён на `/path/to/Blender`. Roblox asset IDs в source pack не включены.

Пакет предназначен для code review работодателем. Для запуска нужны закрытые asset libraries, Blender environment и внешние credentials из исходного production окружения.

## Пример интерфейса запуска

```bash
export STUDIO_ROOT=/path/to/engine
export STUDIO_MY=/path/to/my
export BLENDER_EXE=/path/to/Blender

bash engine/tools/ep.sh dry V218-wind-up-key
bash engine/tools/ep.sh draft V218-wind-up-key 4
bash engine/tools/ep.sh shots V218-wind-up-key rf 73,74 draft 35 8
```

Команды показывают production interface. Source pack намеренно не включает тяжёлые бинарные и медиа-зависимости. Портфолио-версия `engine/tools/ep.sh` исправляет устаревший scale 2160x2880 на 2160x3840, чтобы финальный output соответствовал 9:16 и `src/make_4k.py`.
