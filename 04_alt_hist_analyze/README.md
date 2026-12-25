# AltHistAnalyze — YouTube research and content production pipeline

## Роль проекта

**Статус проверки.** Это source snapshot реального локального проекта. Проверены Python syntax, state/quality modules, prompt/config redaction и структура пакета. AdsPower, YouTube UI, внешние LLM и генерация thumbnails имеют статус `NOT TESTED` без credentials и browser profile.

AltHistAnalyze — desktop-приложение и Python pipeline для анализа YouTube-каналов, поиска контентных сигналов и подготовки следующего видео. Проект автоматизирует повторяющийся участок работы редактора.

Входом служат страницы собственного канала и конкурентов. Выходом становится сохранённое состояние проекта, сравнительный анализ, список структурированных идей, варианты заголовков, промпты и изображения превью, глубокое исследование выбранной темы, черновик сценария, редакторская рецензия и финальная версия сценария.

Это обезличенный кейс для работодателя. В reference-материалах сохранена логика реального проекта, а API keys, приватные URL, каналы и локальные профили заменены на placeholders.

Полный обезличенный source snapshot находится в [source_redacted/README.md](source_redacted/README.md). Там лежат active-модули проекта, а не только короткие code extracts.

## Бизнес-задача

Контентная команда тратит много времени на ручные операции.

- открыть несколько каналов и собрать одинаковые срезы;
- сравнить latest и popular публикации;
- свести результаты нескольких моделей;
- придумать новые идеи без повторов уже выпущенных тем;
- провести документированное исследование;
- подготовить сценарий, получить редакторскую проверку и сохранить версии;
- сделать несколько вариантов заголовков и thumbnail prompts.

Цель проекта — превратить этот процесс в возобновляемый pipeline с понятными артефактами и проверками качества.

## Архитектура

```text
YouTube channels
      |
      v
AdsPower debug profile + Selenium
      |
      v
latest/popular screenshots per channel
      |
      +----------------------+-------------------+
      |                      |                   |
      v                      v                   v
ChatGPT analysis       Claude analysis       manual fallback
      |                      |                   |
      +-----------> aggregation <-------------+
                         |
                         v
              structured ideas parser
                         |
          +--------------+--------------+
          |              |              |
          v              v              v
       titles       thumbnail prompts   project state
          |              |              |
          +--------------+--------------+
                         v
                 selected video idea
                         |
          +--------------+--------------+
          |              |              |
          v              v              v
       web research   script draft   thumbnail generation
                         |
                         v
             ChatGPT editorial review
                         |
                         v
                Claude final script
                         |
                         v
             research.md + script files + meta.json
```

## Как устроен рабочий процесс

### 1. Снимок конкурентного поля

`core.take_youtube_screenshots` открывает отдельную вкладку, проходит по собственному каналу и конкурентам, снимает вкладки `latest` и `popular`, сохраняет PNG в папку проекта и закрывает вкладку. Доступ к браузеру идёт через уже открытый AdsPower profile по debug port.

### 2. Независимые анализы и агрегация

Одинаковый набор изображений отправляется в доступные LLM-вкладки. Ответы сохраняются по сервисам, затем отдельный запрос формирует aggregation. Это уменьшает зависимость от одного ответа и оставляет исходные анализы для аудита.

### 3. Идеи с машинно-читаемым форматом

Генерация идей разделена на два шага. Сначала модель придумывает суть и улику. Затем оформляет идеи в карточки. `parse_ideas` сначала пытается прочитать `---IDEA---`, при отсутствии маркеров восстанавливает границы по `TITLE:` и оставляет legacy fallback для старых проектов.

### 4. Ресёрч выбранной идеи

`research.py` создаёт отдельную папку видео, копирует выбранные thumbnails, сохраняет названия и вызывает research model с web search. Результат сохраняется в `research.md`, а `meta.json` хранит идею, title set, thumbnails, модель и timestamp.

### 5. Контроль сценария

Скриптовый pipeline состоит из трёх шагов.

1. Claude Project делает draft из research.
2. ChatGPT получает draft и выдаёт review.
3. Claude получает review и формирует финальную версию.

Загруженный файл отслеживается через snapshot Downloads, поэтому повторный запуск не перетирает артефакты и можно понять, какой файл появился после конкретного шага.

### 6. Варианты упаковки

Для каждого промпта превью создаются варианты в пуле worker-ов. Готовые файлы не генерируются заново после сбоя. Результаты группируются по title и сохраняются в JSON.

## Артефакты проекта

Каждый run живёт в собственной папке.

```text
projects/<timestamp>_<handle>/
├── project.json
├── screenshots/
│   ├── my_latest.png
│   ├── my_popular.png
│   └── comp*_*.png
├── results/
│   ├── chatgpt.txt
│   ├── claude.txt
│   ├── final.md
│   └── ideas.md
└── thumbnails/
```

`project.json` хранит текущую стадию и данные для resume. `detect_stage` и `rebuild_state_from_files` умеют восстановить состояние из файлов, если процесс был остановлен после записи результата, но до обновления state.

## Примеры кода

Безопасные extracts находятся в [code_examples.md](code_examples.md). Они основаны на `project.py`, `core.py`, `research.py`, `scriptwriter.py` и `stats.py`. Реальные ключи и идентификаторы удалены.

### Идемпотентное состояние проекта

```python
def save_state(project_dir, updates):
    state = load_state(project_dir) or {}
    state.update(updates)
    _save_state(project_dir, state)
    return state


def _save_state(project_dir, state):
    target = os.path.join(project_dir, "project.json")
    temp = target + ".tmp"
    with open(temp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=2)
    os.replace(temp, target)
```

Запись идёт через временный файл и атомарную замену. Это важно для long-running GUI pipeline.

### Проверки длины результата

```python
MIN_RESEARCH_WORDS = 2000
MIN_SCRIPT_WORDS = 3500
TARGET_SCRIPT_WORDS = (4000, 6000)

if count_words(research) < MIN_RESEARCH_WORDS:
    return False, {"issue": "research_too_short"}
```

Качество ответа определяется измеряемыми признаками. В отчёт попадают слова, символы, разделы, ссылки, главы, предложения и статус прохождения порогов.

## Метрики из исходного репозитория

Это технические показатели локального snapshot. Они не являются внешними KPI.

- 13 основных Python-модулей без backup-копий.
- 3 основных prompt-файла для сценария, рецензии и description.
- 6 состояний проекта от `created` до `thumbnails_done`.
- Для анализа канала собираются 2 вида среза на канал, `latest` и `popular`.
- Скрипт проходит порог от 3 500 до 7 000 слов, целевой диапазон составляет 4 000–6 000 слов.
- Исследование проверяется на минимум 2 000 слов.
- Для title применяется диапазон 15–100 символов.
- Thumbnail generation использует 2 варианта на prompt, пул до 6 workers, до 3 retry и общий timeout 300 секунд.
- Script review pipeline состоит из 3 шагов, Claude draft, ChatGPT review, Claude final.

Подробные значения находятся в [metrics.json](metrics.json). Безопасный шаблон конфигурации находится в [config.example.py](config.example.py).

## Что показывает работодатель

- Я умею собирать automation вокруг браузерного UI, если у сервиса нет подходящего API.
- Я оставляю manual mode для смены CSS-селекторов и проблем с внешним UI.
- Я разделяю raw results, aggregation и parsed business objects.
- Я проектирую pipeline так, чтобы его можно было продолжить после сбоя.
- Я добавляю quality gates до перехода к следующей дорогой операции.
- Я умею превратить свободный текст модели в проверяемую схему с fallback-парсером.

## Ограничения и инженерные решения

- Selenium-селекторы зависят от внешнего интерфейса YouTube и LLM-сервисов. Поэтому в проекте есть ручной режим и отдельные wait/idle проверки.
- Browser automation работает через локальный AdsPower profile. В reference-кейсе не показаны профили и credentials.
- LLM-ответ не считается готовым только по длине. Pipeline ждёт маркер окончания, проверяет структуру и сохраняет исходный текст.
- API-ключи в исходном архиве были зашиты в отдельных модулях. В портфолио они не воспроизводятся и заменены на внешний secret configuration.
- В части старых комментариев и backup-файлов встречаются параметры, отличающиеся от текущих констант. Для метрик взяты значения active modules, например текущий `VARIANTS_PER_PROMPT = 2`, а backup-копии исключены.

## Карта исходников

- `core.py` — browser capture, LLM orchestration and resume logic
- `project.py` — project state and atomic persistence
- `research.py` — web research artifact generation
- `scriptwriter.py` — draft, review and final script stages
- `stats.py` — measurable quality gates
- `manual_mode.py` — fallback path for browser UI changes
- `adspower_utils.py` — browser profile integration

Безопасные рабочие extracts находятся в [code_examples.md](code_examples.md).
