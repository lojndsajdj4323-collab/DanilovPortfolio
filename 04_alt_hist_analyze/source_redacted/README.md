# AltHistAnalyze source snapshot

Это обезличенный пакет реального active-кода из проекта AltHistAnalyze. В исходный пакет включены рабочие модули анализа, browser automation, resume-state, research, script pipeline, thumbnail generation и quality gates. Код сохранён целиком в пределах выбранных active-модулей, а credentials и личные настройки заменены внешней конфигурацией.

## Состав

- `core.py` — основной orchestration pipeline от screenshots до идей и thumbnail generation.
- `analyzer.py` — сбор latest/popular срезов по каналам и отправка analysis-задач.
- `adspower_utils.py` — подключение к уже открытому AdsPower browser profile.
- `project.py` — создание папки проекта, resume-state и атомарная запись `project.json`.
- `research.py` и `research_api.py` — web research и отдельный Anthropic API runner.
- `scriptwriter.py` — draft, review и final script stages.
- `manual_mode.py` — fallback workflow при изменениях внешнего UI.
- `stats.py` — quality gates для research, script и title.
- `gui.py` — desktop UI для управления pipeline.
- `human.py`, `sounds.py` — browser pacing и sound helpers.
- `config.py` — полный active config с credentials через environment variables.
- `prompt_*.txt` и `example_prompts.txt` — prompt layer проекта.
- `settings.example.json` — безопасный пример входных каналов и AdsPower profile.

## Архитектурные точки, которые видны в коде

1. Повторный запуск использует сохранённые screenshots, analyses и state, поэтому готовые стадии не пересобираются.
2. Результаты LLM сохраняются до агрегации и проходят structured parser с fallback для ответа без служебных маркеров.
3. Research, draft, review и final script записываются отдельными артефактами.
4. `stats.py` блокирует переход дальше, если длина исследования, сценария или title не проходит threshold.
5. Manual mode сохраняет рабочий путь при изменении CSS-селекторов или внешнего интерфейса.

## Обезличивание

Удалены API keys AdsPower, OpenAI, Anthropic и image provider, приватный Claude project URL, реальные YouTube channel URLs, AdsPower profile id и имена delivery-папок. Значения читаются из environment variables или заменены на placeholders. Backup-файлы, `.bat`-скрипты, screenshots, профили браузера и пользовательские результаты в пакет не включены.

Пакет предназначен для code review. Для запуска нужны зависимости из `requirements.txt`, открытый AdsPower profile, внешние credentials и рабочие prompt/browser settings.

## Пример конфигурации

```bash
export ADSPOWER_API=http://127.0.0.1:50325
export ADSPOWER_API_KEY=REDACTED
export OPENAI_API_KEY=REDACTED
export ANTHROPIC_API_KEY=REDACTED
export FASTGEN_KEY=REDACTED
export CLAUDE_PROJECT_URL=https://claude.ai/project/REDACTED_PROJECT_ID
```

```bash
python core.py
python research_api.py "topic for research"
```
