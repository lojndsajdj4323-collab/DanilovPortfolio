# AltHistAnalyze — code extracts

Эти extracts основаны на реальных модулях проекта. Секреты, приватные URL и названия каналов удалены. В примерах сохранены точки ответственности и обработка ошибок.

## 1. Проект с resume-состоянием

Источник: `project.py`.

```python
def create_project(my_channel="", competitors=None, project_name="", channels=None):
    if competitors is None:
        competitors = []
    if channels is None:
        channels = []
    os.makedirs(PROJECTS_DIR, exist_ok=True)

    if project_name:
        handle = "".join(c for c in project_name if c.isalnum() or c in " _-").strip()[:40]
    elif my_channel:
        handle = my_channel.rstrip("/").split("/")[-1].replace("@", "")
    else:
        handle = "project"

    ts = datetime.now().strftime("%Y-%m-%d_%H%M")
    project_dir = os.path.join(PROJECTS_DIR, f"{ts}_{handle}")
    os.makedirs(project_dir)
    os.makedirs(os.path.join(project_dir, "screenshots"))
    os.makedirs(os.path.join(project_dir, "results"))
    os.makedirs(os.path.join(project_dir, "thumbnails"))

    state = {
        "stage": "created",
        "created_at": datetime.now().isoformat(),
        "my_channel": my_channel,
        "competitors": competitors,
        "project_name": project_name,
        "channels": channels,
        "language": "English",
        "analyses": {},
        "final_result": "",
        "ideas": [],
        "selected_ideas": [],
        "title_variants": [],
        "chosen_title": "",
        "generated_thumbnails": [],
    }
    _save_state(project_dir, state)
    return project_dir
```

Проект является папкой артефактов. После падения можно продолжить с последней сохранённой стадии.

## 2. Безопасная атомарная запись state

Источник: `project.py`.

```python
def save_state(project_dir, updates):
    state = load_state(project_dir) or {}
    state.update(updates)

    target = os.path.join(project_dir, "project.json")
    temp = target + ".tmp"
    with open(temp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=2)
    os.replace(temp, target)
    return state
```

## 3. Сбор latest/popular с обработкой lazy-load

Источник: `core.py`.

```python
def take_youtube_screenshots(driver, my_channel, competitors, project_dir, log=print):
    ss_dir = os.path.join(project_dir, "screenshots")
    os.makedirs(ss_dir, exist_ok=True)
    channels = [("my", my_channel)] + [
        (f"comp{i + 1}", url) for i, url in enumerate(competitors)
    ]

    driver.execute_script("window.open('about:blank');")
    driver.switch_to.window(driver.window_handles[-1])

    for label, url in channels:
        base = url.rstrip("/").split("/videos")[0]
        human_navigate(driver, base + "/videos")
        wait_for_page_idle(driver)
        wait_for_youtube_page(driver, timeout=15)

        for tab in ("latest", "popular"):
            if tab == "popular" and not _click_yt_tab(driver, tab, log):
                driver.get(base + "/videos?view=0&sort=p")
            wait_for_page_idle(driver)
            _scroll_to_video_grid(driver)
            driver.save_screenshot(os.path.join(ss_dir, f"{label}_{tab}.png"))
```

Важная деталь — свой канал и конкуренты проходят один и тот же путь. Это делает набор сравнимым.

## 4. Возобновляемый analysis pipeline

Источник: `core.py`.

```python
state = load_state(project_dir) or {}
ss_dir = os.path.join(project_dir, "screenshots")
existing = sorted(
    [os.path.join(ss_dir, name) for name in os.listdir(ss_dir) if name.endswith(".png")]
) if os.path.exists(ss_dir) else []

if existing:
    log(f"[1/5] Скриншоты есть ({len(existing)}), пропуск")
    all_images = existing
else:
    all_images, my_popular_path = take_youtube_screenshots(
        driver, my_channel, competitors, project_dir, log
    )

analyses = state.get("analyses", {})
if not analyses:
    tab_handles = find_existing_tabs(driver, log)
    active = {}
    for svc, handle in tab_handles.items():
        try:
            send_to_tab(driver, handle, svc, all_images, analysis_prompt, log)
            active[svc] = handle
        except Exception as exc:
            log(f"[{svc}] ОШИБКА: {exc}")

    analyses = wait_for_responses(driver, active, log, stop_check=stop_check)
    save_results(project_dir, analyses, "(агрегация...)")
    save_state(project_dir, {"analyses": dict(analyses)})
```

Сначала используются уже существующие screenshots и analyses. Повторный запуск не оплачивает и не пересобирает готовые стадии.

## 5. Structured parser с fallback

Источник: `core.py`.

```python
def parse_ideas(final_text):
    if "---IDEA---" in final_text:
        ideas = _parse_ideas_structured(final_text)
        if ideas:
            return ideas

    # модель могла забыть служебные маркеры
    if re.search(r"^[\\s#*•\\->]*TITLE:", final_text, re.M):
        ideas = _parse_ideas_structured(_inject_idea_markers(final_text))
        if ideas:
            return ideas

    return _parse_ideas_legacy(final_text)
```

Парсер не привязан к одному идеальному ответу модели. Сначала используется строгий формат, затем восстанавливаются границы карточек по `TITLE:`, после этого остаётся backward-compatible parser.

## 6. Research с отдельными артефактами

Источник: `research.py`. В reference-версии credentials читаются из окружения.

```python
client = OpenAI(api_key=OPENAI_API_KEY)
response = client.responses.create(
    model=OPENAI_RESEARCH_MODEL,
    tools=[{"type": "web_search_preview"}],
    input=[{"role": "user", "content": prompt}],
)

research_text = ""
for item in response.output:
    if hasattr(item, "content"):
        for block in item.content:
            if hasattr(block, "text"):
                research_text += block.text

if not research_text or len(research_text) < 500:
    log(f"Ответ слишком короткий ({len(research_text)} ch)", "err")
    return None

with open(research_path, "w", encoding="utf-8") as f:
    f.write(research_text)
```

Файлы `research.md` и `meta.json` позволяют отдельно проверить источники, выбранные titles и модель, которая выполняла исследование.

## 7. Три шага редакторского pipeline

Источник: `scriptwriter.py`.

```python
# 1. Claude Project creates draft from research
_watch_claude_until_done(driver, claude_handle, log, stop_check)
draft_response = _wait_for_new_file(
    before_snap, log, stop_check, timeout=600, label="черновик"
)
if not draft_response or len(draft_response) < 200:
    return None

draft_words = len(draft_response.split())
if draft_words < MIN_SCRIPT_WORDS:
    return None

with open(os.path.join(video_dir, "script_draft.md"), "w", encoding="utf-8") as f:
    f.write(draft_response)

# 2. ChatGPT reviews the saved draft
review_response = wait_for_responses(
    driver, {"chatgpt": chatgpt_handle}, log, stop_check=stop_check
).get("chatgpt", "")
with open(os.path.join(video_dir, "script_review.md"), "w", encoding="utf-8") as f:
    f.write(review_response)

# 3. Feedback returns to Claude for final version
_watch_claude_until_done(driver, claude_handle, log, stop_check)
final_response = _wait_for_new_file(
    before_snap2, log, stop_check, timeout=600, label="финальный сценарий"
)
if not final_response or len(final_response) < 200:
    return None

with open(os.path.join(video_dir, "script_final.md"), "w", encoding="utf-8") as f:
    f.write(f"# Сценарий: {idea_title}\n\n")
    f.write(final_response)
```

Граница между draft, review и final остаётся на диске. Это удобно для аудита и ручного возврата к предыдущей версии.

## 8. Quality gates

Источник: `stats.py`.

```python
MIN_RESEARCH_WORDS = 2000
MIN_SCRIPT_WORDS = 3500
MAX_SCRIPT_WORDS = 7000
TARGET_SCRIPT_WORDS = (4000, 6000)
MIN_TITLE_LENGTH = 15
MAX_TITLE_LENGTH = 100

research_ok = count_words(research) >= MIN_RESEARCH_WORDS
script_ok = MIN_SCRIPT_WORDS <= count_words(script) <= MAX_SCRIPT_WORDS
title_ok = all(MIN_TITLE_LENGTH <= len(title) <= MAX_TITLE_LENGTH for title in titles)
```

Отчёты включают слова, символы, разделы, ссылки, главы и предложения. Переход к следующему шагу происходит после проверки результата.

## 9. Параллельная генерация thumbnails с resume

Источник: `core.py`.

```python
VARIANTS_PER_PROMPT = 2

jobs = []
for service, idx, prompt_dict in flat_prompts:
    for var in range(VARIANTS_PER_PROMPT):
        jobs.append((service, idx, var, prompt_dict))

with ThreadPoolExecutor(max_workers=6) as pool:
    futures = {pool.submit(gen_one, job): job for job in jobs}
    for future in as_completed(futures):
        result = future.result()
        if result:
            results.append(result)
```

Уже готовые изображения не пересоздаются. Это снижает стоимость и делает повторный запуск после сбоя предсказуемым.

## 10. Secret redaction

В исходном архиве были hardcoded credentials в `config.py`, `research_api.py` и `core.py`. В портфолио такие значения удалены. Рабочий reference-вариант должен использовать `.env` или secret manager.

```python
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
FASTGEN_API_KEY = os.environ.get("FASTGEN_API_KEY")
```
