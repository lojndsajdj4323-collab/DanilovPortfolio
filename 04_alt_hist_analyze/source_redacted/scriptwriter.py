"""
Script writing pipeline:
1. Open Claude Project → send research + prompt → user clicks Download → software picks up file
2. Send draft to ChatGPT → review prompt → get feedback
3. Send feedback back to Claude → user clicks Download → software picks up final
4. Save final script

User manually clicks: Continue, Retry, Download in Claude UI.
Software: watches Downloads folder, plays sound notifications, processes files.
"""

import os
import time
import shutil
from config import CLAUDE_PROJECT_URL, SCRIPT_CLAUDE_PROMPT_FILE, REVIEW_GPT_PROMPT_FILE, SCRIPT_LANGUAGE_INSTRUCTION
from core import (
    _safe_navigate, _type_prompt, _send_message, _upload_all_files,
    wait_for_responses, _wait_page_ready, find_existing_tabs,
    INPUT_SELECTORS, SEND_SELECTORS, RESPONSE_SELECTORS,
    human_delay, human_move_random
)
from sounds import play_sound
from selenium.webdriver.common.by import By


DOWNLOADS_DIR = os.path.join(os.path.expanduser("~"), "Downloads")
MIN_SCRIPT_WORDS = 3500


def _load_prompt_file(filename):
    if not os.path.exists(filename):
        return ""
    with open(filename, "r", encoding="utf-8") as f:
        return f.read().strip()


def _strip_claude_activity_lines(text):
    """Снимает служебные строки-статусы интерфейса Claude в начале ответа.

    Claude показывает над ответом краткое описание своих действий по-английски
    («Strategized Russian-language historical narrative using archival sources…»),
    иногда продублированное. Если у ответа потерялся маркер ===DESC_START===,
    такая строка уезжала прямо в description.txt (проверено 20.07.2026 на ролике
    «Пётр Приказал Уничтожить Все Карты Невы»).

    Признаки служебной строки: она идёт в самом начале, короткая, начинается с
    английского глагола на -ed/-ing и не содержит ни одного знака конца
    предложения — живой текст описания так не начинается.
    """
    import re
    lines = text.split("\n")
    activity = re.compile(r'^[A-Z][a-z]+(?:ed|ing)\s+\S', )
    while lines:
        first = lines[0].strip()
        if not first:
            lines.pop(0)
            continue
        looks_service = (
            len(first) < 140
            and activity.match(first)
            and not any(ch in first for ch in ".!?…")
        )
        # Дубль той же строки подряд — тоже характерная примета статуса
        dup = len(lines) > 1 and first and first == lines[1].strip()
        if looks_service or (dup and len(first) < 140):
            lines.pop(0)
            continue
        break
    return "\n".join(lines)


def build_description_prompt(base_prompt, seed_text=""):
    """Добавляет к промпту описания задание на подводку к источникам.

    Видео пишутся в РАЗНЫХ чатах, поэтому модель не может «не повторяться» сама —
    прошлых описаний она не видит. Ракурс подводки выбираем детерминированно по
    названию видео: разные ролики получают разные задания, а перезапуск одного и
    того же ролика — то же самое (чтобы описание не прыгало между прогонами).
    """
    import zlib
    try:
        from config import SOURCES_LEADIN_BRIEFS
    except ImportError:
        return base_prompt
    if not base_prompt or not SOURCES_LEADIN_BRIEFS:
        return base_prompt
    idx = zlib.crc32((seed_text or "").encode("utf-8")) % len(SOURCES_LEADIN_BRIEFS)
    return base_prompt + (
        "\n\n── РАКУРС ПОДВОДКИ К ИСТОЧНИКАМ (только для этого видео) ──\n"
        f"{SOURCES_LEADIN_BRIEFS[idx]}\n"
        "Это описание НАСТРОЕНИЯ, а не готовая фраза: сформулируй подводку своими словами, "
        "одной строкой, от первого лица, на языке видео. Не переводи это задание дословно "
        "и не заменяй его сухим ярлыком «Источники:» / «Sources:» / «Fuentes:»."
    )


def clean_description_text(raw):
    """Достаём чистый текст описания (живой текст + блок источников) из ответа Claude.

    Claude по промпту оборачивает описание в ===DESC_START===/===DESC_END===,
    поэтому берём строго между маркерами — это отсекает любую обёртку веб-интерфейса
    (подпись 'Claude … ответил:', авто-резюме хода, повторы строк).
    Если маркеров вдруг нет — запасная чистка: убираем ведущую строку-подпись и
    берём самый длинный связный блок.
    """
    import re
    if not raw:
        return ""
    text = raw.strip()
    m = re.search(r'===\s*DESC[_ ]?START\s*===(.*?)===\s*DESC[_ ]?END\s*===',
                  text, re.S | re.I)
    if m and m.group(1).strip():
        text = m.group(1)
    else:
        # Маркеры могли прийти НЕПОЛНОСТЬЮ (только START или только END) —
        # режем по тому, что есть, чтобы служебная метка не попала в описание.
        if re.search(r'===\s*DESC[_ ]?START\s*===', text, re.I):
            text = re.sub(r'(?is)^.*?===\s*DESC[_ ]?START\s*===', '', text, count=1)
        text = re.sub(r'(?is)===\s*DESC[_ ]?END\s*===.*$', '', text)
    # Подчищаем любые оставшиеся строки-метки и ведущую подпись интерфейса Claude
    text = re.sub(r'(?im)^\s*=+\s*DESC[_ ]?(?:START|END)\s*=+\s*$', '', text)
    text = re.sub(r'(?i)^\s*claude\b[^:\n]{0,40}:\s*', '', text.strip())
    text = _strip_claude_activity_lines(text)
    text = text.strip()
    if text:
        return text
    # Запасная чистка, если маркеров не было вовсе
    lines = [l.strip() for l in raw.strip().split("\n") if l.strip()]
    return max(lines, key=len) if lines else raw.strip()


def _snapshot_downloads():
    """Take a snapshot of .txt files in Downloads folder."""
    files = {}
    if os.path.exists(DOWNLOADS_DIR):
        for f in os.listdir(DOWNLOADS_DIR):
            if f.endswith(".txt"):
                fp = os.path.join(DOWNLOADS_DIR, f)
                try:
                    files[fp] = os.path.getmtime(fp)
                except OSError:
                    pass
    return files


def _wait_for_new_file(before_snapshot, log=print, stop_check=None, timeout=1800, label="файл"):
    """
    Passively wait for a NEW .txt file to appear in Downloads.
    User clicks Download manually — software just watches.
    Returns file content or None.
    """
    log(f"Ожидание {label} в папке Downloads... (нажми Download в Claude)", "wait")
    play_sound("attention")

    start = time.time()
    last_notify = start

    while True:
        if stop_check and stop_check():
            return None

        elapsed = time.time() - start
        if elapsed > timeout:
            log(f"Таймаут {timeout//60} мин — файл не появился", "err")
            play_sound("error")
            return None

        # Check for new files
        current = _snapshot_downloads()
        for fp, mtime in current.items():
            if fp not in before_snapshot or mtime > before_snapshot.get(fp, 0):
                # New or modified file — check size
                try:
                    size = os.path.getsize(fp)
                    if size < 500:  # too small, probably not a script
                        continue
                except OSError:
                    continue

                # Read content
                content = _read_file(fp)
                if not content:
                    continue

                words = len(content.split())
                log(f"Файл найден: {os.path.basename(fp)} ({words:,} слов)", "ok")
                play_sound("file_detected")
                return content

        # Periodic status
        if time.time() - last_notify > 30:
            mins = int(elapsed) // 60
            secs = int(elapsed) % 60
            log(f"  Ждём {label}... ({mins}m{secs:02d}s)", "wait")
            last_notify = time.time()

        time.sleep(2)


def _read_file(filepath):
    """Read a text file, trying utf-8 then cp1251."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        pass
    try:
        with open(filepath, "r", encoding="cp1251") as f:
            return f.read().strip()
    except Exception:
        return ""


def _count_download_buttons(driver):
    """Count visible Download buttons on the current Claude page."""
    try:
        btns = driver.find_elements(By.CSS_SELECTOR, "button[aria-label^='Download']")
        return sum(1 for b in btns if b.is_displayed())
    except Exception:
        return 0


def _detect_claude_state(driver, known_download_count=0):
    """Detect Claude UI state: 'generating', 'continue', 'retry', 'download', 'idle'.

    known_download_count: how many Download buttons existed BEFORE sending.
    Only reports 'download' if there are MORE than this number.
    """
    try:
        # Check for NEW Download button — try multiple selectors
        dl_selectors = [
            "button[aria-label^='Download']",
            "button[aria-label^='download']",
            "a[download]",
        ]
        current_dl = 0
        for sel in dl_selectors:
            btns = driver.find_elements(By.CSS_SELECTOR, sel)
            current_dl += sum(1 for b in btns if b.is_displayed())
        if current_dl > known_download_count:
            return "download"

        # Check if still generating (streaming indicator) — check BEFORE continue/retry
        stop_selectors = [
            "button[aria-label='Stop Response']",
            "button[aria-label='Stop response']",
            "button[aria-label='Stop']",
        ]
        for sel in stop_selectors:
            stops = driver.find_elements(By.CSS_SELECTOR, sel)
            for s in stops:
                if s.is_displayed():
                    return "generating"

        # Check for Continue / Retry buttons
        btns = driver.find_elements(By.CSS_SELECTOR, "button")
        for b in btns:
            try:
                if not b.is_displayed():
                    continue
                text = b.text.strip().lower()
                label = (b.get_attribute("aria-label") or "").lower()
                if "continue" in text or "continue" in label:
                    return "continue"
                if "retry" in text or "retry" in label or "try again" in text:
                    return "retry"
            except Exception:
                continue

    except Exception:
        pass
    return "idle"


def _watch_claude_until_done(driver, handle, log=print, stop_check=None, timeout=1800):
    """
    Watch Claude tab, play sounds on state changes.
    Does NOT click anything — user does that manually.
    Returns final state: 'download', 'timeout', 'stopped'.
    """
    # Count existing Download buttons BEFORE waiting
    try:
        driver.switch_to.window(handle)
        time.sleep(0.5)
    except Exception:
        pass
    known_dl = _count_download_buttons(driver)

    start = time.time()
    last_state = ""
    last_notify = start

    while True:
        if stop_check and stop_check():
            return "stopped"

        elapsed = time.time() - start
        if elapsed > timeout:
            log(f"Таймаут {timeout//60} мин", "err")
            play_sound("error")
            return "timeout"

        try:
            driver.switch_to.window(handle)
            time.sleep(1)
            state = _detect_claude_state(driver, known_dl)

            if state != last_state:
                if state == "download":
                    log("Claude готов — нажми Download (новая кнопка!)", "done")
                    play_sound("claude_done")
                    return "download"
                elif state == "continue":
                    log("Claude остановился — нажми Continue", "wait")
                    play_sound("claude_continue")
                elif state == "retry":
                    log("Ошибка Claude — нажми Retry", "err")
                    play_sound("claude_retry")
                elif state == "generating":
                    if last_state != "generating":
                        log("Claude генерирует...", "wait")
                last_state = state

            # Periodic status
            if time.time() - last_notify > 60:
                mins = int(elapsed) // 60
                secs = int(elapsed) % 60
                log(f"  Claude: {state} ({mins}m{secs:02d}s)", "info")
                last_notify = time.time()

        except Exception:
            pass

        time.sleep(3)


def open_claude_new_chat(driver, log=print):
    """Open a NEW regular Claude chat (no project) and return its handle."""
    before = set(driver.window_handles)
    driver.execute_script("window.open('about:blank');")
    time.sleep(1)
    after = set(driver.window_handles)
    new_handles = after - before
    if not new_handles:
        log("Не удалось открыть новую вкладку", "err")
        return None
    new_handle = new_handles.pop()
    driver.switch_to.window(new_handle)
    try:
        driver.set_page_load_timeout(120)
        driver.get("https://claude.ai/new")
        human_delay("page_load")
        _wait_page_ready(driver, "claude")
        human_move_random(driver)
        driver.set_page_load_timeout(30)
    except Exception as e:
        log(f"Ошибка загрузки Claude: {e}", "err")
        return None
    log(f"Новая вкладка Claude открыта", "ok")
    return new_handle


def open_claude_project_tab(driver, log=print):
    """Open a NEW Claude Project tab and return its handle."""
    before = set(driver.window_handles)
    driver.execute_script("window.open('about:blank');")
    time.sleep(1)
    after = set(driver.window_handles)
    new_handles = after - before
    if not new_handles:
        log("Не удалось открыть новую вкладку", "err")
        return None
    new_handle = new_handles.pop()
    driver.switch_to.window(new_handle)
    try:
        driver.set_page_load_timeout(120)
        driver.get(CLAUDE_PROJECT_URL)
        human_delay("page_load")
        _wait_page_ready(driver, "claude")
        human_move_random(driver)
        driver.set_page_load_timeout(30)
    except Exception as e:
        log(f"Ошибка загрузки Claude Project: {e}", "err")
        return None
    log(f"Новая вкладка Claude Project открыта", "ok")
    return new_handle


def send_draft_to_claude(driver, handle, idea, research_text, log=print, language="English"):
    """Send research + prompt to a Claude Project tab (step 1 only, non-blocking send)."""
    claude_prompt = _load_prompt_file(SCRIPT_CLAUDE_PROMPT_FILE)
    if not claude_prompt or len(claude_prompt) < 50:
        log(f"Заполни файл {SCRIPT_CLAUDE_PROMPT_FILE}!", "err")
        return False

    idea_title = idea.get("title", "")
    chosen_titles = idea.get("_chosen_titles", [])

    lang_instruction = SCRIPT_LANGUAGE_INSTRUCTION.format(lang_name=language)

    message = f"""{claude_prompt}

{lang_instruction}

ИДЕЯ ВИДЕО: {idea_title}
НАЗВАНИЯ: {', '.join(chosen_titles)}

ВАЖНО: Весь сценарий ОБЯЗАТЕЛЬНО выведи как АРТЕФАКТ (текстовый файл), НЕ в чат. Назови файл ТОЧНО так: "{idea_title}"

РЕЗУЛЬТАТ ИССЛЕДОВАНИЯ:
{research_text}"""

    try:
        driver.switch_to.window(handle)
        human_delay("between_actions")
        _type_prompt(driver, message, "claude", log)
        _send_message(driver, "claude", log)
        log(f"Отправлено в Claude: {idea_title[:40]}...", "ok")
        return True
    except Exception as e:
        log(f"Ошибка отправки: {e}", "err")
        return False


def _download_claude_file(driver, video_dir, log=print):
    """
    PASSIVE: watch Downloads folder for new .txt file.
    Does NOT click Download — user does that manually.
    """
    before = _snapshot_downloads()
    content = _wait_for_new_file(before, log=log, label="сценарий", timeout=300)

    if not content:
        return ""

    # Copy to video_dir
    log(f"Прочитано: {len(content):,} ch / {len(content.split()):,} слов", "ok")
    return content


def run_script_pipeline(driver, idea, research_text, tab_handles, video_dir, log=print, stop_check=None, language="English"):
    """
    Full script writing pipeline:
    1. Claude Project: research + prompt → watch for draft (user clicks Download)
    2. ChatGPT: draft + review prompt → auto-wait for feedback
    3. Claude Project: feedback → watch for final (user clicks Download)
    """
    idea_title = idea.get("title", "")
    chosen_titles = idea.get("_chosen_titles", [])

    claude_prompt = _load_prompt_file(SCRIPT_CLAUDE_PROMPT_FILE)
    review_prompt = _load_prompt_file(REVIEW_GPT_PROMPT_FILE)

    if not claude_prompt or len(claude_prompt) < 50:
        log(f"Заполни файл {SCRIPT_CLAUDE_PROMPT_FILE}!", "err")
        return None
    if not review_prompt or len(review_prompt) < 50:
        log(f"Заполни файл {REVIEW_GPT_PROMPT_FILE}!", "err")
        return None

    claude_handle = tab_handles.get("claude")
    chatgpt_handle = tab_handles.get("chatgpt")

    if not claude_handle:
        log("Нет вкладки Claude!", "err")
        return None
    if not chatgpt_handle:
        log("Нет вкладки ChatGPT!", "err")
        return None

    # ═══════════════════════════════════════════════
    # STEP 1: Send to Claude Project → watch for draft
    # ═══════════════════════════════════════════════
    log("Шаг 1/3: Отправляем ресёрч в Claude Project...", "step")
    play_sound("attention")

    # Snapshot Downloads BEFORE sending — so any file downloaded after this point is detected
    before_snap = _snapshot_downloads()

    lang_instruction = SCRIPT_LANGUAGE_INSTRUCTION.format(lang_name=language)

    message_to_claude = f"""{claude_prompt}

{lang_instruction}

ИДЕЯ ВИДЕО: {idea_title}
НАЗВАНИЯ: {', '.join(chosen_titles)}

РЕЗУЛЬТАТ ИССЛЕДОВАНИЯ:
{research_text}"""

    try:
        driver.switch_to.window(claude_handle)
        human_delay("between_actions")

        log("Открываем Claude Project...", "wait")
        old_timeout = 30
        try:
            driver.set_page_load_timeout(120)
        except Exception:
            pass
        driver.get(CLAUDE_PROJECT_URL)
        human_delay("page_load")
        _wait_page_ready(driver, "claude")
        human_move_random(driver)
        try:
            driver.set_page_load_timeout(old_timeout)
        except Exception:
            pass

        _type_prompt(driver, message_to_claude, "claude", log)
        _send_message(driver, "claude", log)
        log("Отправлено в Claude, ждём сценарий...", "wait")

    except Exception as e:
        log(f"Ошибка отправки в Claude: {e}", "err")
        play_sound("error")
        return None

    if stop_check and stop_check():
        return None

    # Watch Claude until done + wait for user to click Download
    _watch_claude_until_done(driver, claude_handle, log, stop_check)

    log("Нажми Download в Claude — софт подхватит файл автоматически", "wait")
    play_sound("claude_done")

    # Wait for file in Downloads
    draft_response = _wait_for_new_file(before_snap, log, stop_check, timeout=600, label="черновик")

    if not draft_response or len(draft_response) < 200:
        log(f"Файл пустой или не скачался", "err")
        play_sound("error")
        return None

    draft_words = len(draft_response.split())
    log(f"Черновик сценария: {len(draft_response):,} ch / {draft_words:,} слов", "ok")
    play_sound("draft_ready")

    if draft_words < MIN_SCRIPT_WORDS:
        log(f"ОШИБКА: черновик слишком короткий ({draft_words} слов, минимум {MIN_SCRIPT_WORDS})", "err")
        play_sound("error")
        return None

    # Save draft
    draft_path = os.path.join(video_dir, "script_draft.md")
    with open(draft_path, "w", encoding="utf-8") as f:
        f.write(draft_response)
    log(f"Черновик сохранён: {draft_path}", "info")

    if stop_check and stop_check():
        return {"draft": draft_response, "draft_path": draft_path}

    # ═══════════════════════════════════════════════
    # STEP 2: Send draft to ChatGPT for review (auto)
    # ═══════════════════════════════════════════════
    log("Шаг 2/3: Отправляем в ChatGPT на проверку...", "step")
    play_sound("attention")

    message_to_gpt = f"""{review_prompt}

СЦЕНАРИЙ ДЛЯ ПРОВЕРКИ:
{draft_response}"""

    try:
        driver.switch_to.window(chatgpt_handle)
        _safe_navigate(driver, "chatgpt", log)
        _type_prompt(driver, message_to_gpt, "chatgpt", log)
        _send_message(driver, "chatgpt", log)
        log("Отправлено в ChatGPT, ждём рецензию...", "wait")
    except Exception as e:
        log(f"Ошибка отправки в ChatGPT: {e}", "err")
        play_sound("error")
        return {"draft": draft_response, "draft_path": draft_path}

    if stop_check and stop_check():
        return {"draft": draft_response, "draft_path": draft_path}

    review_response = wait_for_responses(
        driver, {"chatgpt": chatgpt_handle}, log, stop_check=stop_check
    ).get("chatgpt", "")

    if not review_response:
        log("ChatGPT не вернул рецензию", "err")
        play_sound("error")
        return {"draft": draft_response, "draft_path": draft_path}

    log(f"Рецензия: {len(review_response):,} ch", "ok")
    play_sound("review_ready")

    # Save review
    review_path = os.path.join(video_dir, "script_review.md")
    with open(review_path, "w", encoding="utf-8") as f:
        f.write(review_response)

    if stop_check and stop_check():
        return {"draft": draft_response, "review": review_response, "draft_path": draft_path}

    # ═══════════════════════════════════════════════
    # STEP 3: Send feedback to Claude → watch for final
    # ═══════════════════════════════════════════════
    log("Шаг 3/3: Отправляем правки обратно в Claude...", "step")
    play_sound("attention")

    # Snapshot Downloads BEFORE sending — so any file downloaded after this point is detected
    before_snap2 = _snapshot_downloads()

    message_fixes = f"""Вот рецензия и замечания от редактора по твоему сценарию:

{review_response}

Внеси все необходимые правки в сценарий и верни ФИНАЛЬНУЮ версию целиком."""

    try:
        driver.switch_to.window(claude_handle)
        human_delay("between_actions")
        _type_prompt(driver, message_fixes, "claude", log)
        _send_message(driver, "claude", log)
        log("Отправлено, ждём финальный сценарий...", "wait")
    except Exception as e:
        log(f"Ошибка: {e}", "err")
        play_sound("error")
        return {"draft": draft_response, "review": review_response, "draft_path": draft_path}

    # Watch Claude until done
    _watch_claude_until_done(driver, claude_handle, log, stop_check)

    log("Нажми Download в Claude — софт подхватит финальный сценарий", "wait")
    play_sound("claude_done")

    final_response = _wait_for_new_file(before_snap2, log, stop_check, timeout=600, label="финальный сценарий")

    if not final_response or len(final_response) < 200:
        log("Финальный сценарий не скачался", "err")
        play_sound("error")
        return {"draft": draft_response, "review": review_response, "draft_path": draft_path}

    final_words = len(final_response.split())
    log(f"Финальный сценарий: {len(final_response):,} ch / {final_words:,} слов", "done")

    if final_words < MIN_SCRIPT_WORDS:
        log(f"ОШИБКА: финальный сценарий слишком короткий ({final_words} слов, минимум {MIN_SCRIPT_WORDS})", "err")
        play_sound("error")
        return {"draft": draft_response, "review": review_response, "draft_path": draft_path}

    play_sound("script_done")

    # Save final script
    final_path = os.path.join(video_dir, "script_final.md")
    with open(final_path, "w", encoding="utf-8") as f:
        f.write(f"# Сценарий: {idea_title}\n\n")
        f.write(final_response)

    log(f"Сохранён: {final_path}", "ok")

    return {
        "draft": draft_response,
        "review": review_response,
        "final": final_response,
        "draft_path": draft_path,
        "review_path": review_path,
        "final_path": final_path,
    }


def wait_and_download_draft(driver, handle, video_dir, log=print, stop_check=None):
    """Watch Claude tab + wait for user to Download. Returns draft text or None."""
    # Snapshot Downloads BEFORE watching — so any file downloaded during generation is detected
    before_snap = _snapshot_downloads()

    _watch_claude_until_done(driver, handle, log, stop_check)

    log("Нажми Download — софт подхватит файл", "wait")
    play_sound("claude_done")

    draft = _wait_for_new_file(before_snap, log, stop_check, timeout=600, label="черновик")
    if not draft or len(draft) < 200:
        log(f"Файл пустой или не скачался", "err")
        play_sound("error")
        return None

    draft_words = len(draft.split())
    log(f"Черновик: {len(draft):,} ch / {draft_words:,} слов", "ok")
    play_sound("draft_ready")

    if draft_words < MIN_SCRIPT_WORDS:
        log(f"ОШИБКА: черновик слишком короткий ({draft_words} слов, минимум {MIN_SCRIPT_WORDS})", "err")
        play_sound("error")
        return None

    # Save
    draft_path = os.path.join(video_dir, "script_draft.md")
    with open(draft_path, "w", encoding="utf-8") as f:
        f.write(draft)
    return draft
