"""
Core automation engine.
YouTube screenshots -> ChatGPT + Claude analysis -> idea selection -> thumbnail prompts.
"""

import os
import re
import json
import time
import random
import base64
import requests as http_requests
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from PIL import Image
from config import (
    ANALYSIS_PROMPT, AGGREGATION_PROMPT, IDEAS_STEP1_PROMPT, IDEAS_STEP2_PROMPT,
    CONCEPTS_FORMAT_BLOCK, SCALE_MANDATE, THUMBNAIL_PROMPT, TITLE_PROMPT,
    EXAMPLE_PROMPTS_FILE, LANGUAGE_INSTRUCTION, LANGUAGE_ANCHORS
)
from project import save_state, load_state, get_past_selected_ideas
from human import (
    human_delay, human_click, human_scroll, human_scroll_to_element,
    human_navigate, human_move_random, random_delay
)

# FastGen API — v6 async (nano-banana-2, renders text)
FASTGEN_KEY = os.getenv("FASTGEN_KEY", "")
FASTGEN_BASE = os.getenv("FASTGEN_BASE", "https://image-provider.invalid")
FASTGEN_GENERATE_URL = f"{FASTGEN_BASE}/api/v6/generations"
FASTGEN_POLL_URL = f"{FASTGEN_BASE}/api/v6/generations"
FASTGEN_OPERATION = "nano_banana_2_image_generate"
from adspower_utils import wait_for_youtube_page, wait_for_page_idle


# ─── YouTube Screenshots ───────────────────────────────────────────

def take_youtube_screenshots(driver, my_channel, competitors, project_dir, log=print):
    ss_dir = os.path.join(project_dir, "screenshots")
    os.makedirs(ss_dir, exist_ok=True)
    all_channels = [("my", my_channel)] + [(f"comp{i+1}", c) for i, c in enumerate(competitors)]

    # Open a NEW tab for YouTube — never navigate existing LLM tabs
    driver.execute_script("window.open('about:blank');")
    yt_tab = driver.window_handles[-1]
    driver.switch_to.window(yt_tab)
    human_delay("between_actions")
    log("Открыта новая вкладка для YouTube", "info")

    original_size = driver.get_window_size()
    driver.set_window_size(1920, 1800)
    human_delay("page_load")

    all_paths = []
    my_popular_path = None

    for label, url in all_channels:
        log(f"[YT] {label}: {url}")
        base = url.rstrip("/").split("/videos")[0]

        human_navigate(driver, base + "/videos")
        wait_for_page_idle(driver)
        wait_for_youtube_page(driver, timeout=15)
        human_move_random(driver)

        for tab in ["latest", "popular"]:
            log(f"  [{tab}]")

            if tab == "popular":
                if not _click_yt_tab(driver, tab, log):
                    driver.get(base + "/videos?view=0&sort=p")
                wait_for_page_idle(driver)
                wait_for_youtube_page(driver, timeout=10)

            _scroll_to_video_grid(driver)

            fname = os.path.join(ss_dir, f"{label}_{tab}.png")
            driver.save_screenshot(fname)
            all_paths.append(fname)
            log(f"    -> {fname}")

            if label == "my" and tab == "popular":
                my_popular_path = fname

    driver.set_window_size(original_size["width"], original_size["height"])

    # Close the YouTube tab, don't leave it open
    try:
        driver.close()
        driver.switch_to.window(driver.window_handles[-1])
    except Exception:
        pass

    return all_paths, my_popular_path


def _click_yt_tab(driver, tab_name, log=print):
    labels_map = {
        "latest": ["Latest", "Недавние", "Новые"],
        "popular": ["Popular", "Популярные"],
    }
    labels = labels_map.get(tab_name, [tab_name])

    try:
        chips = driver.find_elements(By.CSS_SELECTOR, "div.ytChipShapeChip")
        for chip in chips:
            txt = chip.text.strip()
            if any(l.lower() == txt.lower() for l in labels):
                human_scroll_to_element(driver, chip)
                human_click(driver, chip)
                log(f"    click: '{txt}'")
                human_delay("page_load")
                return True

        chips2 = driver.find_elements(By.CSS_SELECTOR,
            "yt-chip-cloud-chip-renderer, yt-tab-shape"
        )
        for chip in chips2:
            txt = chip.text.strip()
            if any(l.lower() == txt.lower() for l in labels):
                human_scroll_to_element(driver, chip)
                human_click(driver, chip)
                human_delay("page_load")
                return True

        all_chips = chips + chips2
        log(f"    [!] '{tab_name}' not found. Chips: {[c.text for c in all_chips[:8]]}")
        return False
    except Exception as e:
        log(f"    [!] {e}")
        return False


def _scroll_to_video_grid(driver):
    driver.execute_script("""
        var t = document.querySelector('yt-chip-cloud-renderer, #chips-wrapper, #tabsContent');
        if (t) { window.scrollBy(0, t.getBoundingClientRect().top - 80); }
        else { window.scrollTo(0, 350); }
    """)
    human_delay("after_scroll")
    # Scroll down to trigger lazy-load, like a human browsing
    human_scroll(driver, 1500, steps=random.randint(4, 8))
    human_delay("reading")
    # Scroll back to tab bar
    driver.execute_script("""
        var t = document.querySelector('yt-chip-cloud-renderer, #chips-wrapper, #tabsContent');
        if (t) { window.scrollBy(0, t.getBoundingClientRect().top - 80); }
        else { window.scrollTo(0, 350); }
    """)
    human_delay("after_scroll")
    wait_for_page_idle(driver)


# ─── LLM Tab Management ────────────────────────────────────────────

SERVICE_URL_PATTERNS = {
    "chatgpt": ["chatgpt.com", "chat.openai.com"],
    "claude": ["claude.ai"],
}

INPUT_SELECTORS = {
    "chatgpt": "#prompt-textarea, div[contenteditable='true']",
    "claude": "div[contenteditable='true'].ProseMirror, div[contenteditable='true']",
}

SEND_SELECTORS = {
    "chatgpt": "button[data-testid='send-button'], button[aria-label='Send']",
    "claude": "button[aria-label='Send Message'], button[aria-label='Send']",
}

RESPONSE_SELECTORS = {
    "chatgpt": "div[data-message-author-role='assistant']",
    "claude": "div[data-is-streaming], div.font-claude-message, div.prose",
}

ATTACH_SELECTORS = {
    "chatgpt": "button[aria-label*='Attach'], button[data-testid='upload-button']",
    "claude": "button[aria-label*='Attach'], button[aria-label*='Upload']",
}


def find_existing_tabs(driver, log=print):
    found = {}
    all_handles = driver.window_handles
    log(f"[TABS] Вкладок: {len(all_handles)}, ищем LLM...")

    for handle in all_handles:
        try:
            driver.switch_to.window(handle)
            url = driver.current_url.lower()
            for service, patterns in SERVICE_URL_PATTERNS.items():
                if service not in found:
                    if any(p in url for p in patterns):
                        found[service] = handle
                        log(f"  [OK] {service} -> '{driver.title[:40]}'")
                        break
        except Exception:
            continue

    missing = [s for s in SERVICE_URL_PATTERNS if s not in found]
    if missing:
        log(f"  [SKIP] Не найдены: {', '.join(missing)}")
    return found


def send_to_tab(driver, handle, service, image_paths, prompt_text, log=print):
    driver.switch_to.window(handle)
    human_delay("between_actions")
    log(f"[{service}] Переключились")

    if image_paths:
        log(f"[{service}] Загрузка {len(image_paths)} файлов...")
        _upload_all_files(driver, image_paths, service, log)

    log(f"[{service}] Промпт...")
    _type_prompt(driver, prompt_text, service, log)
    _send_message(driver, service, log)
    log(f"[{service}] Отправлено")
    return handle


def _is_generating(driver, service):
    """Check if the LLM is still generating. Also clicks Continue if Claude hit tool-use limit."""
    try:
        if service == "chatgpt":
            # Broad match: ChatGPT renames Stop button (Stop generating / Stop streaming / Stop)
            # and uses data-testid variants. Catch all known forms.
            stops = driver.find_elements(By.CSS_SELECTOR,
                "button[aria-label^='Stop'], "
                "button[data-testid='stop-button'], "
                "button[data-testid='composer-stop-button']")
            return any(s.is_displayed() for s in stops)

        elif service == "claude":
            # 1. Check for "Continue" button (tool-use limit reached)
            if _click_claude_continue(driver):
                return True  # still working, we just resumed it

            # 2. Check for stop/streaming indicators
            stops = driver.find_elements(By.CSS_SELECTOR,
                "button[aria-label='Stop Response'], "
                "button[aria-label='Stop response'], "
                "div[data-is-streaming='true'], "
                "button.bg-accent-main-000"
            )
            return any(s.is_displayed() for s in stops)
    except Exception:
        pass
    return False


def _click_claude_continue(driver):
    """Check for Claude's 'Continue' button and click it if found. Returns True if clicked."""
    try:
        buttons = driver.find_elements(By.CSS_SELECTOR, "button")
        for btn in buttons:
            try:
                if btn.is_displayed() and btn.text.strip() == "Continue":
                    human_scroll_to_element(driver, btn)
                    human_click(driver, btn)
                    return True
            except Exception:
                continue
    except Exception:
        pass
    return False


def _check_claude_download(driver):
    """Check if Claude's 'Download' button appeared (script is complete)."""
    try:
        buttons = driver.find_elements(By.CSS_SELECTOR, "button[aria-label='Download']")
        for btn in buttons:
            if btn.is_displayed():
                return True
    except Exception:
        pass
    return False


def wait_for_responses(driver, tab_handles, log=print, stop_check=None, long_mode=False,
                       require_marker=None):
    """
    Wait for LLM responses.
    long_mode=True: for scripts/long content — waits up to 20 min,
                    requires 60s of stable text + no streaming indicator.
    require_marker: if set (e.g. "---END_IDEA---"), a response is only accepted
                    once this marker appears in it. Prevents grabbing a half-written
                    answer during a model's thinking pause (empty-ideas bug).
    """
    results = {}
    stable_counts = {s: 0 for s in tab_handles}
    last_texts = {s: "" for s in tab_handles}
    done = {s: False for s in tab_handles}
    start_time = time.time()

    # Count existing Download buttons BEFORE waiting (to ignore old ones)
    download_count_before = {}
    if long_mode:
        for service, handle in tab_handles.items():
            if service == "claude":
                try:
                    driver.switch_to.window(handle)
                    btns = driver.find_elements(By.CSS_SELECTOR, "button[aria-label='Download']")
                    download_count_before[service] = sum(1 for b in btns if b.is_displayed())
                except Exception:
                    download_count_before[service] = 0

    # How many stable checks needed before considering "done"
    # ChatGPT thinking pauses can last 30-50s — require 60s of stability there
    def _threshold(service):
        if long_mode:
            return 10
        if service == "chatgpt":
            return 12  # 60s — survives GPT thinking pauses
        return 4  # 20s for others
    poll_interval = 5

    log("[WAIT] Ожидаем ответы..." + (" (длинный режим)" if long_mode else ""))

    while not all(done.values()):
        if stop_check and stop_check():
            log("[STOP] Прерывание ожидания", "err")
            for s in tab_handles:
                if not done[s] and last_texts[s]:
                    results[s] = last_texts[s]
            return results

        for service, handle in tab_handles.items():
            if done[service]:
                continue
            try:
                driver.switch_to.window(handle)
                time.sleep(0.5)
                msgs = driver.find_elements(By.CSS_SELECTOR, RESPONSE_SELECTORS[service])
                if not msgs:
                    continue
                current = msgs[-1].text
                if not current or len(current) < 30:
                    continue

                # In long_mode for Claude: check for NEW Download button
                if long_mode and service == "claude":
                    try:
                        btns = driver.find_elements(By.CSS_SELECTOR, "button[aria-label='Download']")
                        current_dl_count = sum(1 for b in btns if b.is_displayed())
                        prev_dl_count = download_count_before.get(service, 0)
                        if current_dl_count > prev_dl_count:
                            results[service] = current
                            done[service] = True
                            elapsed = int(time.time() - start_time)
                            log(f"[{service}] Новый Download найден — сценарий готов ({len(current)} ch, {elapsed//60}m{elapsed%60:02d}s)", "done")
                            continue
                    except Exception:
                        pass

                if current == last_texts[service]:
                    stable_counts[service] += 1

                    # Check if LLM is still actively generating (or needs Continue click)
                    still_generating = _is_generating(driver, service)
                    if still_generating:
                        stable_counts[service] = 0  # reset — still working
                        continue

                    # In long_mode for Claude: prefer Download button, but fallback on 3 min stability
                    if long_mode and service == "claude":
                        if stable_counts[service] >= 36:  # 36 * 5s = 180s = 3 min
                            results[service] = current
                            done[service] = True
                            elapsed = int(time.time() - start_time)
                            log(f"[{service}] Текст стабилен >3 мин без Download — забираем ({len(current)} ch, {elapsed//60}m{elapsed%60:02d}s)", "done")
                            continue
                        if stable_counts[service] % 12 == 0 and stable_counts[service] > 0:
                            elapsed = int(time.time() - start_time)
                            log(f"  [{service}] Текст стабилен {stable_counts[service]*5}с, ждём Download...", "wait")
                        continue

                    if stable_counts[service] >= _threshold(service):
                        # ChatGPT min-length safety: real reviews/analyses are 1000+ chars.
                        # Preambles like "о, сейчас разберём..." are <500ch — keep waiting.
                        if service == "chatgpt" and len(current) < 800:
                            if stable_counts[service] % 12 == 0:
                                log(f"  [{service}] {len(current)}ch — похоже на вступление, ждём дальше...", "wait")
                            continue
                        # Completeness guard: if a closing marker is required (e.g. ideas),
                        # the answer is done only once it appears. A thinking pause that
                        # freezes a half-written answer (markers but empty fields) won't pass.
                        # require_marker may be a tuple — ANY of the variants counts as done
                        # (модель регулярно забывает поставить финальную строку).
                        if require_marker:
                            markers = (require_marker,) if isinstance(require_marker, str) else tuple(require_marker)
                            if not any(m in current for m in markers):
                                # Страховка: ответ дописан, стабилен уже долго и явно длинный,
                                # но модель просто не поставила финальную строку. Раньше это
                                # вешало пайплайн до 30-минутного таймаута (2026-07-20).
                                if stable_counts[service] >= _threshold(service) + 20 and len(current) > 1500:
                                    log(f"  [{service}] метки нет, но ответ дописан и стабилен — принимаю", "wait")
                                else:
                                    if stable_counts[service] % 12 == 0:
                                        log(f"  [{service}] нет метки {markers[0]} — ответ ещё не дописан, ждём...", "wait")
                                    continue
                        results[service] = current
                        done[service] = True
                        elapsed = int(time.time() - start_time)
                        log(f"[{service}] Готово ({len(current)} ch, {elapsed//60}m{elapsed%60:02d}s)")
                else:
                    stable_counts[service] = 0
                    last_texts[service] = current
            except Exception as e:
                log(f"[{service}] poll error: {e}")

        pending = [s for s, d in done.items() if not d]
        if pending:
            elapsed = int(time.time() - start_time)
            sizes = {s: len(last_texts[s]) for s in pending}
            log(f"[WAIT] {elapsed//60}m{elapsed%60:02d}s | {', '.join(f'{s}({sizes[s]}ch)' for s in pending)}")

            # Safety timeout: 30 min (analysis can take 15-25 min with screenshots)
            max_time = 1800
            if elapsed > max_time:
                log(f"[TIMEOUT] {elapsed//60} мин — забираем что есть", "err")
                for s in pending:
                    if last_texts[s]:
                        results[s] = last_texts[s]
                        done[s] = True
                break

            if random.random() < 0.3:
                try: human_move_random(driver)
                except Exception: pass
            time.sleep(random.uniform(poll_interval - 1, poll_interval + 2))

    return results


# ─── File Upload Helpers ────────────────────────────────────────────

def _upload_all_files(driver, image_paths, service, log=print):
    abs_paths = [os.path.abspath(p).replace("/", "\\") for p in image_paths]

    file_input = _find_file_input(driver, service, log)
    if not file_input:
        log(f"  [{service}] [!] File input не найден")
        return

    all_paths = "\n".join(abs_paths)
    try:
        file_input.send_keys(all_paths)
        log(f"  [{service}] Отправлено {len(abs_paths)} файлов...")
    except Exception:
        log(f"  [{service}] Batch failed, по одному...")
        for i, p in enumerate(abs_paths):
            fi = _find_file_input(driver, service, log)
            if fi:
                fi.send_keys(p)
                log(f"  [+] {os.path.basename(p)} ({i+1}/{len(abs_paths)})")
                time.sleep(5)

    _wait_uploads_done(driver, service, log)


def _find_file_input(driver, service, log=print):
    file_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
    if file_inputs:
        return file_inputs[0]

    try:
        btn = driver.find_element(By.CSS_SELECTOR, ATTACH_SELECTORS[service])
        human_click(driver, btn)
        human_delay("after_click")
        file_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
        if file_inputs:
            return file_inputs[0]
    except Exception:
        pass

    driver.execute_script("""
        document.querySelectorAll('input[type="file"]').forEach(function(el) {
            el.style.display='block'; el.style.opacity='1';
            el.style.position='fixed'; el.style.top='0';
            el.removeAttribute('hidden');
        });
    """)
    time.sleep(1)
    file_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
    return file_inputs[0] if file_inputs else None


def _wait_uploads_done(driver, service, log=print, timeout=120):
    time.sleep(3)
    for i in range(timeout):
        try:
            spinners = driver.find_elements(By.CSS_SELECTOR,
                ".animate-spin, [class*='uploading'], "
                "[class*='progress']:not([class*='complete']):not(progress), "
                "[aria-label*='Uploading'], [aria-label*='Loading']"
            )
            if not [s for s in spinners if s.is_displayed()] and i > 5:
                break
        except Exception:
            break
        time.sleep(1)
    time.sleep(4)
    log(f"  [{service}] Файлы загружены")


NEW_CHAT_URLS = {
    "claude": "https://claude.ai/new",
    "chatgpt": "https://chatgpt.com/",
}

# Желаемая модель Claude. Подстрока без версии — чтобы не ломалось на Sonnet 4.6/5/…
WANT_CLAUDE_MODEL = "Sonnet"
MODEL_BTN_SELECTOR = "button[data-testid='model-selector-dropdown']"


def _claude_current_model(driver):
    """Вернуть (кнопка_или_None, текст_подписи) переключателя модели Claude."""
    try:
        btn = driver.find_element(By.CSS_SELECTOR, MODEL_BTN_SELECTOR)
    except Exception:
        return None, ""
    label = (btn.get_attribute("aria-label") or "") + " " + (btn.get_attribute("textContent") or "")
    return btn, label.strip()


def _click_claude_model_item(driver, want_l):
    """Меню модели открыто: найти и кликнуть пункт нужной модели.
    При необходимости раскрывает подменю 'More models'. True если кликнули."""
    def find_target():
        for it in driver.find_elements(By.CSS_SELECTOR, "div[role='menuitemradio']"):
            txt = (it.get_attribute("textContent") or "").strip().lower()
            if txt.startswith(want_l):
                return it
        return None

    target = find_target()
    if target is None:
        # Sonnet может прятаться в подменю 'More models' — раскрываем и ищем снова
        try:
            for mi in driver.find_elements(By.CSS_SELECTOR, "div[role='menuitem'][aria-haspopup='menu']"):
                if "more models" in (mi.get_attribute("textContent") or "").lower():
                    mi.click()
                    time.sleep(1.0)
                    break
        except Exception:
            pass
        target = find_target()

    if target is None:
        return False
    try:
        target.click()
    except Exception:
        try:
            driver.execute_script("arguments[0].click();", target)
        except Exception:
            return False
    return True


def _ensure_claude_model(driver, want="Sonnet", log=print, wait_human=600):
    """Убедиться, что в Claude выбрана модель `want` (по умолчанию Sonnet).

    Сначала пытается переключить автоматически (вкл. подменю 'More models').
    Если переключатель не поддаётся — просит переключить вручную, проигрывает
    звук и ждёт, пока нужная модель не станет активной. True когда активна."""
    want_l = want.lower()

    # 1) Дождаться появления переключателя и прочитать текущую модель
    btn = None
    for _ in range(10):
        btn, label = _claude_current_model(driver)
        if btn is not None:
            break
        time.sleep(1)
    if btn is not None and want_l in label.lower():
        return True  # уже стоит нужная модель

    # 2) Пытаемся переключить сами
    if btn is not None:
        try:
            btn.click()
            time.sleep(1.2)
            if _click_claude_model_item(driver, want_l):
                time.sleep(1.2)
                btn2, label2 = _claude_current_model(driver)
                if btn2 is not None and want_l in label2.lower():
                    log(f"  [claude] Модель переключена на {want}.")
                    return True
            # не нашли/не кликнули — закрываем меню перед ручным режимом
            try:
                driver.switch_to.active_element.send_keys(Keys.ESCAPE)
            except Exception:
                pass
        except Exception as e:
            log(f"  [claude] Авто-переключение модели не удалось: {e}")

    # 3) Ручной режим: оповестить и ждать, пока пользователь сам переключит
    log(f"  [claude] ⚠ Поставьте модель {want} вручную в окне Claude — жду переключения...")
    try:
        from sounds import play_sound
        play_sound("attention")
    except Exception:
        pass
    start = time.time()
    while time.time() - start < wait_human:
        time.sleep(3)
        btn, label = _claude_current_model(driver)
        if btn is not None and want_l in label.lower():
            log(f"  [claude] Модель {want} выбрана — продолжаю.")
            return True
    log(f"  [claude] Не дождались переключения на {want} за отведённое время.")
    return False


def _safe_navigate(driver, service, log=print, retries=3):
    """Navigate to a new chat page with retry on timeout."""
    url = NEW_CHAT_URLS.get(service)
    if not url:
        return

    # Increase page load timeout for heavy pages
    old_timeout = 30
    try:
        driver.set_page_load_timeout(120)
    except Exception:
        pass

    for attempt in range(retries):
        try:
            human_delay("between_actions")
            driver.get(url)
            _wait_page_ready(driver, service)
            human_move_random(driver)
            break
        except Exception as e:
            log(f"  [{service}] Таймаут загрузки (попытка {attempt+1}/{retries})")
            if attempt < retries - 1:
                # Try stopping the page load and refreshing
                try:
                    driver.execute_script("window.stop();")
                    time.sleep(3)
                except Exception:
                    pass
            else:
                log(f"  [{service}] Не удалось загрузить, пробуем продолжить")

    try:
        driver.set_page_load_timeout(old_timeout)
    except Exception:
        pass


def _type_prompt(driver, text, service, log=print):
    human_delay("before_type")
    human_move_random(driver)

    # Единая точка всех отправок в Claude: перед вставкой текста убеждаемся,
    # что выбрана нужная модель (Sonnet), иначе ответ уйдёт на Opus.
    if service == "claude":
        try:
            _ensure_claude_model(driver, WANT_CLAUDE_MODEL, log)
        except Exception as e:
            log(f"  [claude] Проверка модели пропущена: {e}")

    try:
        textarea = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, INPUT_SELECTORS[service]))
        )
    except TimeoutException:
        textarea = driver.find_element(By.CSS_SELECTOR, "div[contenteditable='true'], textarea")

    # Move to textarea like a human
    human_scroll_to_element(driver, textarea)
    human_delay("before_click")

    if service == "chatgpt":
        _type_chatgpt(driver, textarea, text, log)
    elif service == "claude":
        _type_claude(driver, textarea, text, log)
    else:
        _type_generic(driver, textarea, text, log)

    human_delay("after_type")
    log(f"  [{service}] Текст вставлен ({len(text)} ch)")


def _type_chatgpt(driver, textarea, text, log):
    """ChatGPT: ClipboardEvent paste works for React #prompt-textarea."""
    driver.execute_script("""
        var el = arguments[0], text = arguments[1];
        el.scrollIntoView({block: 'center'});
        el.focus(); el.click();
        if (el.tagName === 'TEXTAREA') { el.value = ''; }
        else { el.innerHTML = ''; }

        var dt = new DataTransfer();
        dt.setData('text/plain', text);
        el.dispatchEvent(new ClipboardEvent('paste', {
            clipboardData: dt, bubbles: true, cancelable: true
        }));
    """, textarea, text)
    time.sleep(1)

    # Verify
    actual = driver.execute_script(
        "var e=arguments[0]; return e.tagName==='TEXTAREA'?e.value:e.textContent;", textarea
    ) or ""
    if len(actual.strip()) < 20:
        log("  [chatgpt] paste fallback → innerHTML")
        driver.execute_script("""
            var el=arguments[0],text=arguments[1];
            el.focus();
            if(el.tagName==='TEXTAREA'){el.value=text;}
            else{el.innerHTML='<p>'+text+'</p>';}
            el.dispatchEvent(new Event('input',{bubbles:true}));
            el.dispatchEvent(new KeyboardEvent('keyup',{bubbles:true}));
        """, textarea, text)
        time.sleep(1)

    # Wake React/ProseMirror so the Send button becomes ENABLED. The synthetic
    # paste above inserts visible text but ChatGPT's internal state often still
    # thinks the field is empty (→ Send stays greyed out → message not sent).
    # A neutral 'input' event makes it re-read the DOM. It carries no data, so it
    # cannot insert or duplicate text.
    driver.execute_script("""
        var el = arguments[0];
        el.focus();
        el.dispatchEvent(new Event('input', {bubbles: true}));
        el.dispatchEvent(new Event('change', {bubbles: true}));
    """, textarea)
    time.sleep(0.4)


def _type_claude(driver, textarea, text, log):
    """Claude: ProseMirror editor. Use ClipboardEvent paste for fast insertion of large texts."""
    # Increase script timeout for large texts (insertText is slow for 60K+ chars)
    old_timeouts = driver.timeouts
    if len(text) > 10000:
        driver.set_script_timeout(180)

    try:
        # Strategy 1: ClipboardEvent paste (fast, single event — works like ChatGPT)
        driver.execute_script("""
            var el = arguments[0], text = arguments[1];
            el.scrollIntoView({block: 'center'});
            el.focus();
            el.click();

            // Clear existing content
            document.execCommand('selectAll', false, null);
            document.execCommand('delete', false, null);

            // Paste via ClipboardEvent (ProseMirror handles paste as a single operation)
            var dt = new DataTransfer();
            dt.setData('text/plain', text);
            el.dispatchEvent(new ClipboardEvent('paste', {
                clipboardData: dt, bubbles: true, cancelable: true
            }));
        """, textarea, text)
        time.sleep(1)

        # Verify
        actual = driver.execute_script("return arguments[0].textContent;", textarea) or ""
        if len(actual.strip()) < 20:
            log("  [claude] paste fallback → insertText")
            driver.execute_script("""
                var el = arguments[0], text = arguments[1];
                el.focus();
                document.execCommand('selectAll', false, null);
                document.execCommand('delete', false, null);
                document.execCommand('insertText', false, text);
            """, textarea, text)
            time.sleep(1)

            # Verify again
            actual = driver.execute_script("return arguments[0].textContent;", textarea) or ""
            if len(actual.strip()) < 20:
                log("  [claude] insertText fallback → InputEvent")
                driver.execute_script("""
                    var el = arguments[0], text = arguments[1];
                    el.focus();
                    document.execCommand('selectAll', false, null);
                    document.execCommand('delete', false, null);
                    document.execCommand('insertText', false, text);
                    el.dispatchEvent(new InputEvent('input', {
                        inputType: 'insertText', data: text, bubbles: true
                    }));
                """, textarea, text)
                time.sleep(1)
    finally:
        # Restore original script timeout
        if len(text) > 10000:
            try:
                driver.set_script_timeout(old_timeouts.get("script", 30000) / 1000)
            except Exception:
                driver.set_script_timeout(30)


def _type_generic(driver, textarea, text, log):
    """Generic fallback."""
    driver.execute_script("""
        var el=arguments[0],text=arguments[1];
        el.scrollIntoView({block:'center'}); el.focus(); el.click();
        if(el.tagName==='TEXTAREA'){el.value=text;}
        else{el.innerHTML='<p>'+text+'</p>';}
        el.dispatchEvent(new Event('input',{bubbles:true}));
    """, textarea, text)
    time.sleep(1)


def _composer_text(driver, service):
    """Current text inside the input box (None if it can't be read)."""
    try:
        el = driver.find_element(By.CSS_SELECTOR, INPUT_SELECTORS[service])
        txt = driver.execute_script(
            "var e=arguments[0]; return (e.tagName==='TEXTAREA'?e.value:e.textContent)||'';", el)
        return (txt or "").strip()
    except Exception:
        return None


def _send_message(driver, service, log=print):
    """Send message, then VERIFY it actually went out before deciding to retry.

    The verification uses several independent signals — generation started, a new
    response appeared, OR the input box cleared. If ANY of them is positive we treat
    the message as sent and stop, so we never re-send a message that already went out
    (no duplicates). We only retry when EVERY signal says nothing happened.
    """
    human_delay("before_send")
    sent = False

    # Snapshot state BEFORE sending: response count + how much text sits in the box.
    try:
        pre_count = len(driver.find_elements(By.CSS_SELECTOR, RESPONSE_SELECTORS[service]))
    except Exception:
        pre_count = -1
    pre_text = _composer_text(driver, service)

    def _looks_sent():
        # Any single positive signal => message is on its way. Order: cheapest first.
        try:
            post = len(driver.find_elements(By.CSS_SELECTOR, RESPONSE_SELECTORS[service]))
            if pre_count >= 0 and post > pre_count:
                return True
        except Exception:
            pass
        try:
            if _is_generating(driver, service):
                return True
        except Exception:
            pass
        # Input box emptied out (had text before, ~empty now) — reliable "submitted" sign.
        cur = _composer_text(driver, service)
        if pre_text and cur is not None and len(cur) < max(5, len(pre_text) // 5):
            return True
        return False

    for attempt in range(5):
        # Guard: if a previous attempt already triggered a send, stop now (no dupes).
        if _looks_sent():
            sent = True
            break

        acted = False

        # Strategy 1: wait up to ~2s for an ENABLED Send button, then human-click it.
        try:
            target = None
            for _ in range(8):
                for btn in driver.find_elements(By.CSS_SELECTOR, SEND_SELECTORS[service]):
                    if btn.is_displayed() and btn.is_enabled():
                        target = btn
                        break
                if target:
                    break
                time.sleep(0.25)
            if target:
                human_click(driver, target)
                log(f"  [{service}] Send кликнут")
                acted = True
        except Exception:
            pass

        # Strategy 2: Enter — last resort, only once (attempt 1) to avoid stray newlines.
        if not acted and attempt == 1:
            try:
                el = driver.find_element(By.CSS_SELECTOR, INPUT_SELECTORS[service])
                if service == "chatgpt":
                    el.send_keys(Keys.ENTER)
                else:
                    el.send_keys(Keys.CONTROL, Keys.ENTER)
                log(f"  [{service}] Отправлено через Enter")
                acted = True
            except Exception:
                pass

        # Strategy 3: JS click on any send-like button.
        if not acted and attempt >= 2:
            try:
                driver.execute_script("""
                    var btns = document.querySelectorAll('button[type="submit"], button[aria-label*="Send"], button[data-testid="send-button"]');
                    for (var b of btns) { if (b.offsetParent !== null) { b.click(); break; } }
                """)
                log(f"  [{service}] Отправлено через JS")
                acted = True
            except Exception:
                pass

        # Verify THIS attempt before retrying (give the UI a moment to react).
        time.sleep(1.5)
        if _looks_sent():
            sent = True
            break

        log(f"  [{service}] Отправка не подтвердилась, попытка {attempt+1}/5...")
        time.sleep(1)

    if not sent:
        # Final grace window — the response/generation can lag a few seconds.
        time.sleep(3)
        if _looks_sent():
            sent = True

    if sent:
        log(f"  [{service}] Отправка подтверждена")
    else:
        log(f"  [{service}] [!] Не удалось подтвердить отправку — проверь вручную")
    return sent


# ─── Idea Parsing ──────────────────────────────────────────────────

def parse_ideas(final_text):
    """Parse structured ideas from the final analysis text.

    Supports new ---IDEA---/---END_IDEA--- format and falls back to legacy numbered format.
    Returns list of dicts with keys:
        number, title, title_ru, title_alt1, title_alt2, thumb_text,
        confidence, analysis, description, objects, raw
    """
    # Try new structured format first
    if "---IDEA---" in final_text:
        ideas = _parse_ideas_structured(final_text)
        if ideas:
            return ideas
    # Модель регулярно забывает служебные разделители ---IDEA---/---END_IDEA---,
    # хотя сами поля (TITLE:, THUMB_TEXT:, SCENE:) пишет правильно. Раньше это
    # означало 0 идей и зависший пайплайн (2026-07-20). Восстанавливаем границы
    # карточек по строкам TITLE: и парсим обычным путём.
    if re.search(r'^[\s#*•\->]*TITLE:', final_text, re.M):
        ideas = _parse_ideas_structured(_inject_idea_markers(final_text))
        if ideas:
            return ideas
    # Fallback to legacy
    return _parse_ideas_legacy(final_text)


def _inject_idea_markers(text):
    """Rebuild ---IDEA---/---END_IDEA--- boundaries from TITLE: lines.

    A new card starts at every line whose first meaningful token is 'TITLE:'
    (TITLE_RU:/TITLE_ALT1: не считаются — у них двоеточие в другом месте).
    Заодно снимаем markdown-жирность, которой модель любит обрамлять поля.
    """
    out = []
    started = False
    for line in text.split("\n"):
        clean = line.lstrip("#*•->\t ").replace("**", "")
        if clean.upper().startswith("TITLE:"):
            if started:
                out.append("---END_IDEA---")
            out.append("---IDEA---")
            out.append(clean)
            started = True
            continue
        out.append(clean if clean[:6].upper() in (
            "TITLE_", "THUMB_", "CONFID", "ANALYS", "SCENE:", "OBJECT") else line)
    if started:
        out.append("---END_IDEA---")
    return "\n".join(out)


def _cut_at_selfcheck(text):
    """Отрезает блок САМОПРОВЕРКИ, прилипший к последней сцене.

    Шаг 2 просит модель после всех карточек посчитать каркасы, вопросы, дубли и сцены.
    Если она не закрыла последнюю карточку маркером ---END_IDEA---, весь этот отчёт
    попадает в поле SCENE десятой идеи и уезжает в генератор превью вместо описания
    кадра (поймано вживую 22.07.2026 на французском проекте).
    """
    if not text:
        return text
    markers = ("САМОПРОВЕРКА", "═══", "ЯЗЫК:", "КАРКАСЫ", "ВОПРОСЫ:", "ДУБЛИ:",
               "СЦЕНЫ:", "ПРОПОРЦИЯ:", "ВЕКТОРЫ:", "ПОВТОРЫ:", "СНИМАЕМОСТЬ:")
    cut = len(text)
    for m in markers:
        i = text.find(m)
        if i != -1:
            cut = min(cut, i)
    return text[:cut].strip()


def _fix_collapsed_idea_block(block):
    """Pre-process a block where all fields are on one line (no newlines between them).

    Inserts newlines before known field markers so the line-based parser can work.
    """
    field_markers = [
        'TITLE:', 'TITLE_RU:', 'TITLE_ALT1:', 'TITLE_ALT2:',
        'THUMB_TEXT_REASONING:', 'THUMB_TEXT:', 'CONFIDENCE:',
        'ANALYSIS:', 'SCENE:', 'OBJECTS:',
    ]
    # Only fix if block looks collapsed (very few newlines relative to content)
    line_count = block.strip().count('\n')
    if line_count < 5 and len(block.strip()) > 200:
        result = block
        for marker in field_markers:
            # Insert newline before marker (but not if it's at the very start)
            result = result.replace(' ' + marker, '\n' + marker)
        return result
    return block


def _parse_ideas_structured(final_text):
    """Parse ---IDEA--- / ---END_IDEA--- blocks."""
    ideas = []
    blocks = final_text.split("---IDEA---")[1:]  # skip everything before first marker

    for i, block in enumerate(blocks):
        # Cut at ---END_IDEA--- if present
        if "---END_IDEA---" in block:
            block = block.split("---END_IDEA---")[0]

        # Fix collapsed blocks where all fields are on one line
        block = _fix_collapsed_idea_block(block)

        idea = {
            "number": i + 1,
            "title": "",
            "title_ru": "",
            "title_alt1": "",
            "title_alt2": "",
            "thumb_text": "",
            "thumb_text_reasoning": "",
            "confidence": "",
            "analysis": "",
            "description": "",
            "scene": "",
            "objects": [],
            "raw": block.strip(),
        }

        lines = block.strip().split("\n")
        in_objects = False
        analysis_lines = []
        thumb_reasoning_lines = []
        scene_lines = []
        in_analysis = False
        in_thumb_reasoning = False
        in_scene = False

        for line in lines:
            stripped = line.strip()
            upper = stripped.upper()

            # Field detection
            if upper.startswith("TITLE_RU:"):
                idea["title_ru"] = stripped.split(":", 1)[1].strip().strip("*\"«»")
                in_analysis = False; in_objects = False
            elif upper.startswith("TITLE_ALT1:"):
                idea["title_alt1"] = stripped.split(":", 1)[1].strip().strip("*\"«»")
                in_analysis = False; in_objects = False
            elif upper.startswith("TITLE_ALT2:"):
                idea["title_alt2"] = stripped.split(":", 1)[1].strip().strip("*\"«»")
                in_analysis = False; in_objects = False
            elif upper.startswith("TITLE:"):
                idea["title"] = stripped.split(":", 1)[1].strip().strip("*\"«»")
                in_analysis = False; in_objects = False
            elif upper.startswith("THUMB_TEXT_REASONING:"):
                rest = stripped.split(":", 1)[1].strip()
                thumb_reasoning_lines = [rest] if rest else []
                in_thumb_reasoning = True; in_analysis = False; in_objects = False
            elif upper.startswith("THUMB_TEXT:"):
                idea["thumb_text"] = stripped.split(":", 1)[1].strip().strip("*\"«»")
                in_analysis = False; in_objects = False; in_thumb_reasoning = False
            elif upper.startswith("CONFIDENCE:"):
                idea["confidence"] = stripped.split(":", 1)[1].strip().strip("*")
                in_analysis = False; in_objects = False; in_thumb_reasoning = False
            elif upper.startswith("ANALYSIS:"):
                rest = stripped.split(":", 1)[1].strip()
                analysis_lines = [rest] if rest else []
                in_analysis = True; in_objects = False; in_thumb_reasoning = False; in_scene = False
            elif upper.startswith("SCENE:"):
                rest = stripped.split(":", 1)[1].strip()
                scene_lines = [rest] if rest else []
                in_scene = True; in_analysis = False; in_objects = False; in_thumb_reasoning = False
            elif upper.startswith("OBJECTS:") or upper.startswith("**OBJECTS"):
                in_objects = True; in_analysis = False; in_thumb_reasoning = False; in_scene = False
            elif in_objects:
                # Match numbered: "1) text", "1. text", "**1)** text"
                m = re.match(r"^[\*]*\d{1,2}\s*[.)\]}\-]\s*[\*]*\s*(.+)", stripped)
                # Match bulleted: "- text", "* text"
                if not m:
                    m = re.match(r"^[-*]\s+(.+)", stripped)
                # Match plain line with em-dash or hyphen: "Name — desc" or "Name - desc"
                if not m and stripped and ("\u2014" in stripped or "\u2013" in stripped or " - " in stripped):
                    m = re.match(r"^(.+)", stripped)
                if m:
                    idea["objects"].append(m.group(1).strip().strip("*"))
                elif not stripped:
                    pass  # skip blank lines within objects
                elif stripped.startswith("---"):
                    in_objects = False  # hit end marker
                elif len(idea["objects"]) >= 10:
                    in_objects = False  # already have enough
            elif in_scene:
                if stripped:
                    scene_lines.append(stripped)
            elif in_thumb_reasoning:
                if stripped:
                    thumb_reasoning_lines.append(stripped)
            elif in_analysis:
                if stripped:
                    analysis_lines.append(stripped)

        idea["analysis"] = " ".join(analysis_lines)
        idea["thumb_text_reasoning"] = " ".join(thumb_reasoning_lines)
        idea["scene"] = _cut_at_selfcheck(" ".join(scene_lines))
        # If scene is present but no objects, use scene as the object list (for thumbnail pipeline compat)
        if idea["scene"] and not idea["objects"]:
            idea["objects"] = [idea["scene"]]
        # Build description from analysis for backwards compat
        idea["description"] = idea["analysis"] or idea["raw"][:200]

        if idea["title"]:
            ideas.append(idea)

    return ideas


def _parse_ideas_legacy(final_text):
    """Legacy parser for numbered idea lists (backwards compat)."""
    ideas = []
    lines = final_text.split("\n")
    current = None

    for line in lines:
        stripped = line.strip()

        for i in range(1, 20):
            markers = [f"{i}.", f"{i})", f"**{i}.", f"**{i})", f"**{i}**",
                        f"### {i}.", f"#{i}.", f"Идея {i}:"]
            if any(stripped.startswith(m) for m in markers):
                if current and current.get("title"):
                    ideas.append(current)
                current = {"number": i, "title": "", "title_ru": "", "title_alt1": "",
                           "title_alt2": "", "thumb_text": "", "confidence": "",
                           "analysis": "", "description": "", "objects": [], "raw": ""}
                for m in markers:
                    if stripped.startswith(m):
                        rest = stripped[len(m):].strip().strip("*").strip()
                        if rest:
                            current["title"] = rest
                        break
                break
        else:
            if current is not None:
                current["raw"] += line + "\n"
                low = stripped.lower()
                if any(low.startswith(k) for k in [
                    "название:", "название видео:", "**название", "title:"
                ]):
                    val = stripped.split(":", 1)[-1].strip().strip("*").strip("«»\"")
                    if val:
                        current["title"] = val
                elif any(low.startswith(k) for k in [
                    "описание:", "краткое описание:", "**описание", "суть:"
                ]):
                    val = stripped.split(":", 1)[-1].strip().strip("*")
                    if val:
                        current["description"] = val

    if current and current.get("title"):
        ideas.append(current)

    for idea in ideas:
        idea["objects"] = _parse_objects_from_raw(idea.get("raw", ""))
        raw_clean = idea.get("raw", "").strip()
        if raw_clean and not idea["description"]:
            idea["description"] = raw_clean

    return ideas


def _parse_objects_from_raw(raw_text):
    """Parse numbered objects list from idea raw text. Returns list[str]."""
    objects = []
    lines = raw_text.split("\n")
    in_objects = False
    for line in lines:
        stripped = line.strip()
        low = stripped.lower()
        if re.match(r"^(\*\*)?объект", low) or low.startswith("objects:"):
            in_objects = True
            continue
        if in_objects:
            m = re.match(r"^[\*]*\d{1,2}\s*[.)\]}\-]\s*[\*]*\s*(.+)", stripped)
            if not m:
                m = re.match(r"^[-*]\s+(.+)", stripped)
            if not m and stripped and ("\u2014" in stripped or "\u2013" in stripped or " - " in stripped):
                m = re.match(r"^(.+)", stripped)
            if m:
                objects.append(m.group(1).strip().strip("*"))
            elif not stripped:
                pass
            elif stripped.startswith("---"):
                break
            elif len(objects) >= 10:
                break
    return objects


# ─── Save to Project ───────────────────────────────────────────────

def save_results(project_dir, analyses, final_result):
    res_dir = os.path.join(project_dir, "results")
    os.makedirs(res_dir, exist_ok=True)

    for svc, text in analyses.items():
        with open(os.path.join(res_dir, f"{svc}.txt"), "w", encoding="utf-8") as f:
            f.write(text)

    final_path = os.path.join(res_dir, "final.md")
    with open(final_path, "w", encoding="utf-8") as f:
        f.write(f"# Финальный анализ\nДата: {datetime.now():%Y-%m-%d %H:%M}\n\n---\n\n")
        f.write(final_result)

    return final_path


def save_thumbnail_prompts(project_dir, prompts_data):
    res_dir = os.path.join(project_dir, "results")
    os.makedirs(res_dir, exist_ok=True)
    path = os.path.join(res_dir, "thumbnail_prompts.json")

    with open(path, "w", encoding="utf-8") as f:
        json.dump(prompts_data, f, ensure_ascii=False, indent=2)

    return path


def extract_json_prompts(text):
    """Extract JSON array of prompts from LLM response text."""

    # Step 1: find the JSON array in text
    raw = ""

    # Try ```json ... ``` block
    match = re.search(r'```(?:json)?\s*(\[[\s\S]+\])\s*```', text)
    if match:
        raw = match.group(1)
    else:
        # Find outermost [...] by bracket counting
        start = text.find('[')
        if start != -1:
            depth = 0
            for i in range(start, len(text)):
                if text[i] == '[': depth += 1
                elif text[i] == ']':
                    depth -= 1
                    if depth == 0:
                        raw = text[start:i+1]
                        break

    if not raw:
        return [{"prompt": text.strip()}]

    # Step 2: try clean json.loads first
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list) and len(parsed) > 0:
            return _unwrap_nested_prompts(parsed)
    except (json.JSONDecodeError, ValueError):
        pass

    # Step 3: _force_parse_prompt_array FIRST (split by },{ — most robust for LLM output)
    forced = _force_parse_prompt_array(raw)
    if forced and len(forced) > 1:
        return forced

    # Step 4: try try_parse_json as fallback
    parsed = try_parse_json(raw)
    if parsed and isinstance(parsed, list) and len(parsed) > 0:
        return _unwrap_nested_prompts(parsed)

    # Step 5: if force got 1, use it
    if forced and len(forced) == 1:
        return forced

    return [{"prompt": text.strip()}]


def _unwrap_nested_prompts(parsed):
    """
    Fix: sometimes LLM returns [{prompt: "[{...},{...},{...}]"}] —
    the entire JSON array stuffed inside a single prompt string value.
    The inner JSON often has unescaped quotes/newlines so json.loads fails.
    """
    if not parsed or not isinstance(parsed, list):
        return parsed

    result = []
    for item in parsed:
        prompt_val = item.get("prompt", "")
        if isinstance(prompt_val, str) and prompt_val.strip().startswith("["):
            inner = _force_parse_prompt_array(prompt_val.strip())
            if inner and len(inner) > 1:
                result.extend(inner)
                continue
        result.append(item)

    return result if result else parsed


def _force_parse_prompt_array(raw):
    """
    Parse a JSON array of prompt objects that may have broken escaping.
    Uses split-by-},{  approach as fallback since LLM output often has
    unescaped quotes inside string values.
    """
    # Attempt 1: standard parse
    parsed = try_parse_json(raw)
    if parsed and isinstance(parsed, list) and len(parsed) > 1:
        return parsed

    # Attempt 2: split by },{ and extract fields with regex
    parts = re.split(r'\},\s*\{', raw)
    if len(parts) < 2:
        return None

    results = []
    for part in parts:
        # Extract text_line1 and text_line2 (simple values, always clean)
        t1_m = re.search(r'"text_line1"\s*:\s*"((?:[^"\\]|\\.)*)"', part)
        t2_m = re.search(r'"text_line2"\s*:\s*"((?:[^"\\]|\\.)*)"', part)
        title_m = re.search(r'"title"\s*:\s*"((?:[^"\\]|\\.)*)"', part)

        t1 = t1_m.group(1) if t1_m else ""
        t2 = t2_m.group(1) if t2_m else ""
        title = title_m.group(1) if title_m else ""

        # Extract prompt: everything between "prompt": " and the next known field
        # The prompt value is the big messy part with unescaped quotes
        prompt_m = re.search(
            r'"prompt"\s*:\s*"(.*?)"\s*,\s*"(?:text_line|title)',
            part, re.DOTALL
        )
        if not prompt_m:
            # Try: prompt is everything from "prompt": " to the last "
            prompt_m = re.search(r'"prompt"\s*:\s*"(.+)', part, re.DOTALL)

        prompt_text = ""
        if prompt_m:
            prompt_text = prompt_m.group(1)
            # Clean: remove trailing ",\n"text_line... if captured
            prompt_text = re.sub(r'"\s*,?\s*$', '', prompt_text)
            # Unescape \\n back to actual newlines for the prompt
            prompt_text = prompt_text.replace('\\n', '\n')

        if prompt_text and len(prompt_text) > 10:
            results.append({
                "prompt": prompt_text,
                "text_line1": t1,
                "text_line2": t2,
                "title": title,
            })

    return results if results else None


def try_parse_json(s):
    """Standalone JSON parser with aggressive newline/tab fixing."""
    if not s or not s.strip():
        return None

    # Attempt 1: direct parse
    try:
        return json.loads(s)
    except (json.JSONDecodeError, ValueError):
        pass

    # Attempt 2: escape all control chars inside JSON string values
    fixed = ""
    in_str = False
    prev = ""
    for ch in s:
        if ch == '"' and prev != '\\':
            in_str = not in_str
        if in_str and ch == '\n':
            fixed += '\\n'
        elif in_str and ch == '\r':
            fixed += '\\r'
        elif in_str and ch == '\t':
            fixed += '\\t'
        else:
            fixed += ch
        prev = ch
    try:
        return json.loads(fixed)
    except (json.JSONDecodeError, ValueError):
        pass

    # Attempt 3: also handle \\n that are already escaped but broken
    try:
        return json.loads(fixed.replace('\\\\n', '\\n'))
    except (json.JSONDecodeError, ValueError):
        pass

    return None


# ─── Main Pipeline ─────────────────────────────────────────────────

def run_analysis_pipeline(driver, my_channel=None, competitors=None, project_dir="", log=print, stop_check=None, language="English", user_notes=""):
    """Full analysis pipeline. Skips steps where files already exist.

    my_channel and competitors are optional — if screenshots already exist
    in the project's screenshots/ folder, they are not needed.
    """

    state = load_state(project_dir) or {}
    ss_dir = os.path.join(project_dir, "screenshots")

    # ── 1. Screenshots ──
    existing = sorted(
        [os.path.join(ss_dir, f) for f in os.listdir(ss_dir) if f.endswith(".png")]
    ) if os.path.exists(ss_dir) else []

    if existing:
        log(f"[1/5] Скриншоты есть ({len(existing)}), пропуск")
        all_images = existing
        pop = os.path.join(ss_dir, "my_popular.png")
        my_popular_path = pop if os.path.exists(pop) else None
    elif my_channel and competitors:
        log("[1/5] Скриншоты YouTube...")
        all_images, my_popular_path = take_youtube_screenshots(
            driver, my_channel, competitors, project_dir, log
        )
    else:
        log("[1/5] Нет скриншотов и нет URL каналов!")
        return None, None, None
    save_state(project_dir, {"my_popular_path": my_popular_path})

    # ── 2. LLM tabs ──
    log("[2/5] Ищем вкладки LLM...")
    tab_handles = find_existing_tabs(driver, log)
    if not tab_handles:
        log("[ERROR] Нет вкладок ChatGPT / Claude!")
        return None, None, None

    # ── 3. Analyses ──
    # Подставляем название моего канала в промпт
    my_channel_name = state.get("project_name", "")
    if not my_channel_name:
        channels = state.get("channels", [])
        for ch in channels:
            if ch.get("type") == "my":
                my_channel_name = ch.get("name", "")
                break
    analysis_prompt = ANALYSIS_PROMPT.replace("{my_channel_name}", my_channel_name)
    if user_notes:
        analysis_prompt += f"\n\n--- ДОПОЛНИТЕЛЬНЫЕ ЗАМЕТКИ ОТ АВТОРА КАНАЛА ---\n{user_notes}\n--- КОНЕЦ ЗАМЕТОК ---"

    analyses = state.get("analyses", {})
    if analyses:
        log(f"[3/5] Анализы есть ({', '.join(analyses.keys())}), пропуск")
    else:
        log(f"[3/5] Отправляем в {', '.join(tab_handles.keys())}...")
        active = {}
        for svc, handle in tab_handles.items():
            try:
                send_to_tab(driver, handle, svc, all_images, analysis_prompt, log)
                active[svc] = handle
            except Exception as e:
                log(f"[{svc}] ОШИБКА: {e}")
        if not active:
            log("[ERROR] Не удалось отправить!")
            return None, None, None

        analyses = wait_for_responses(driver, active, log, stop_check=stop_check)
        save_results(project_dir, analyses, "(агрегация...)")
        save_state(project_dir, {"analyses": dict(analyses)})

    # ── 4. Aggregation analysis ──
    aggregation = state.get("aggregation", "")
    final_svc = "claude" if "claude" in tab_handles else list(tab_handles.keys())[0]

    if not aggregation:
        log("[4/5] Агрегация анализов...")
        driver.switch_to.window(tab_handles[final_svc])

        if final_svc == "claude" and "claude" in analyses:
            # Claude is in the same chat — its analysis is already in context
            other_analyses = {k: v for k, v in analyses.items() if k != "claude"}
            if other_analyses:
                other_block = "\n\n".join(
                    f"=== АНАЛИЗ {k.upper()} ===\n{v}" for k, v in other_analyses.items()
                )
                agg_prompt = AGGREGATION_PROMPT.format(
                    chatgpt_analysis=other_block,
                    claude_analysis="(Твой собственный анализ уже выше в этом чате — используй его.)",
                )
            else:
                agg_prompt = AGGREGATION_PROMPT.format(
                    chatgpt_analysis="(нет)",
                    claude_analysis="(Твой анализ уже выше в этом чате — используй его.)",
                )
        else:
            agg_prompt = AGGREGATION_PROMPT.format(
                chatgpt_analysis=analyses.get("chatgpt", "(нет)"),
                claude_analysis=analyses.get("claude", "(нет)"),
            )
            _safe_navigate(driver, final_svc, log)

        _type_prompt(driver, agg_prompt, final_svc, log)
        _send_message(driver, final_svc, log)

        aggregation = wait_for_responses(
            driver, {final_svc: tab_handles[final_svc]}, log, stop_check=stop_check
        ).get(final_svc, "")

        save_state(project_dir, {"aggregation": aggregation})
        save_results(project_dir, analyses, f"=== АГРЕГАЦИЯ ===\n{aggregation}")
        log("[4/5] Агрегация готова")
    else:
        log("[4/5] Агрегация есть, пропуск")

    if stop_check and stop_check():
        return None, None, None

    # ── 5. Ideas generation ──
    ideas = state.get("ideas", [])
    if ideas:
        log(f"[5/5] Идеи есть ({len(ideas)}), пропуск")
    else:
        log("[5/5] Генерация идей...")
        # Two messages in the SAME chat — all context is already there
        ideas_result, concepts = _generate_ideas_two_step(
            driver, final_svc, tab_handles[final_svc], project_dir, language,
            log, stop_check, IDEAS_STEP1_PROMPT
        )

        ideas = parse_ideas(ideas_result)
        save_state(project_dir, {"final_result": ideas_result})
        # Append ideas to results file
        res_dir = os.path.join(project_dir, "results")
        ideas_path = os.path.join(res_dir, "ideas.md")
        if os.path.exists(res_dir):
            with open(ideas_path, "w", encoding="utf-8") as f:
                f.write(ideas_result)
            # Концепты сохраняем отдельно — по ним видно, что модель задумывала
            # ДО упаковки в заголовки (и её самопроверку по пропорции/векторам).
            with open(os.path.join(res_dir, "concepts.md"), "w", encoding="utf-8") as f:
                f.write(concepts)

    save_state(project_dir, {"stage": "analysis_done", "ideas": ideas})
    obj_counts = [len(idea.get("objects", [])) for idea in ideas]
    log(f"[OK] {len(ideas)} идей (объектов: {', '.join(str(c) for c in obj_counts)})")
    return ideas, my_popular_path, tab_handles


# Заезженные нарративные шаблоны, которые модель раз за разом повторяет.
# Этот блок добавляется ВСЕГДА (не зависит от истории проектов) — чтобы выбить
# модель из колеи привычных формул и заставить искать свежие углы.
# Две формулы, выгоревшие НА РУССКОМ канале, но живые на других: у чужих каналов
# «Not Slaves. Not Aliens. Who Built the Great Pyramid» дал 494 тыс. просмотров, а
# «The Brooklyn Bridge Should Have Been Impossible in 1870» — 1,1 млн (данные живого
# сканирования Niche Hunter, 21.07.2026). Поэтому они не запрещены глухо, а разморожены
# для языков из THAWED_FORMULA_LANGUAGES — с квотой, чтобы не свалиться обратно
# в «все 10 идей одной формулой».
THAWABLE_FORMULAS = [
    "«X — это НЕ Y, а Z» (Лувр не дворец, Урал не горы)",
    "«ФИЗИЧЕСКИ невозможно построить за N лет» (Транссиб, Нойшванштайн)",
]

CORE_BANNED_FORMULAS = [
    "«Известный писатель/учёный ЗНАЛ правду и зашифровал её» (Гоголь, Тесла, Гримм).",
    "«Катастрофа 18хх года стёрла цивилизацию/память» (1812, 1816 «год без лета», Тунгуска).",
    "«Одинаковые X по всей стране — кто задал единый план/узор/клеймо» (печи, орнамент,\n"
    "   клейма на трубах). Это ПСЕВДО-масштаб: бытовой предмет, на который налеплено «по всей\n"
    "   стране». Печь остаётся печью, даже если она везде одинаковая.",
]
# ВНИМАНИЕ: сюда попадают только формулы, выгоревшие ОТ ПОВТОРЕНИЯ НА ЕЁ КАНАЛАХ —
# то есть свойство самих каналов, а не состояние рынка. Всё, что «сейчас не заходит
# зрителю», живёт в config.DEMAND_MAP: у карты есть дата, она заменяется целиком раз в
# 1-2 месяца, и такие запреты сами снимаются при обновлении. Вечных запретов по мотиву
# «рынку это надоело» быть не должно — рынок меняется, а запрет остаётся навсегда.
# Так 20.07 сюда по ошибке попали «парадокс карт» и «звёздные форты»; 21.07 перенесены
# в карту спроса.


def _demand_map():
    """Карта спроса — изменчивая часть промпта, живёт в config.DEMAND_MAP.
    Обновляется целиком раз в 1-2 месяца, правила отбора при этом не трогаются."""
    try:
        from config import DEMAND_MAP
        return DEMAND_MAP or ""
    except ImportError:
        return ""


def _build_anti_patterns_block(language=None):
    """Стоп-шаблоны + карта спроса + правила отбора.

    Три части с разным сроком жизни:
      • стоп-шаблоны — меняются редко, по решению владельца канала;
      • КАРТА СПРОСА (config.DEMAND_MAP) — расходник, обновлять раз в 1-2 месяца;
      • правила отбора (OBJECT_RULES_BLOCK) — стабильны, выведены из замеров.
    """
    try:
        from config import THAWED_FORMULA_LANGUAGES, THAWED_FORMULA_QUOTA
    except ImportError:
        THAWED_FORMULA_LANGUAGES, THAWED_FORMULA_QUOTA = [], 4
    thawed = language in (THAWED_FORMULA_LANGUAGES or [])

    banned = list(CORE_BANNED_FORMULAS) if thawed else (
        [f + "." for f in THAWABLE_FORMULAS] + list(CORE_BANNED_FORMULAS))
    lines = "\n".join(f"{i}. {t}" for i, t in enumerate(banned, 1))

    thaw = ""
    if thawed:
        allowed = "\n".join(f"  • {t}" for t in THAWABLE_FORMULAS)
        thaw = (
            "\nОГРАНИЧЕННО РАЗРЕШЕНО НА ЭТОМ КАНАЛЕ — эти две формулы здесь ещё работают:\n"
            f"{allowed}\n"
            f"КВОТА: суммарно НЕ БОЛЕЕ {THAWED_FORMULA_QUOTA} идей из 10 построены на них.\n"
            f"Остальные {10 - THAWED_FORMULA_QUOTA} обязаны быть построены принципиально иначе.\n"
            "Перед выдачей пересчитай и напиши, сколько идей на них ушло. Превысил — переделай.\n"
        )

    return f"""
═══════════════════════════════════════════
СТОП-ШАБЛОНЫ — ЗАПРЕЩЁННЫЕ НАРРАТИВНЫЕ ФОРМУЛЫ
═══════════════════════════════════════════
Эти формулы исчерпаны в прошлых видео — зритель перестал их замечать.
Ни одна из 10 идей не должна быть построена ни на одной из них:

{lines}
{thaw}
Запрет — на ФОРМУЛУ, не на перечисленные объекты. Смена объекта внутри той же формулы
(Лувр → Эрмитаж, Транссиб → БАМ) запрет не обходит.
""" + _demand_map() + OBJECT_RULES_BLOCK


# ПРАВИЛА ОТБОРА — СТАБИЛЬНАЯ ЧАСТЬ. Не трогать при обновлении карты спроса.
# Изменчивое (какие жилы кормят, что выгорело) живёт в config.DEMAND_MAP.
OBJECT_RULES_BLOCK = """
═══════════════════════════════════════════
ПРАВИЛА ОТБОРА — ГЛАВНЫЙ ФИЛЬТР, ВАЖНЕЕ ВСЕГО ОСТАЛЬНОГО
═══════════════════════════════════════════

1. УЗНАВАЕМОСТЬ ОБЪЕКТА ДО КЛИКА. Зритель должен знать это место ДО того, как открыл видео.
   Это главный водораздел между живыми каналами и мёртвыми. Замер: ролики про паркет,
   краны, асфальт и почтамты дают 600-2 000 просмотров; ролики про Гранд-Каньон, Великую
   пирамиду, Бруклинский мост — от 500 тыс до 1,1 млн. Дело не в жанре, а в том, что на
   паркет никто не кликает, каким бы невозможным он ни был.
   ПРОВЕРКА: если объект надо объяснять в первой фразе — он не годится.

2. СНАЧАЛА ОБЪЕКТ, ПОТОМ УЛИКА. Не наоборот. Сперва выбирается место, которое знают все,
   и только затем к нему подбирается аномалия, документ или цифра. Идея, выросшая из улики
   к неизвестному объекту, обречена.

3. СЛОЙ «ЧТО У ТЕБЯ ОТНЯЛИ». Каждая идея заканчивается не музейным «смотрите, как странно»,
   а личным «у тебя это забрали». Не «древние рудники существовали», а «ресурс выкачали,
   а тебе сказали, что его не было». Не «затопленный город», а «землю, где жили люди,
   забрали и залили водой». Каналы, снимающие про прошлое, умирают; каналы, снимающие
   про отнятое, растут.

4. ФОРМУЛА ПОВТОРЯЕМА, ОБЪЕКТ — НЕТ. Один и тот же ход подачи можно эксплуатировать
   долго, но каждый раз на НОВОМ объекте. Замер: канал взял 1,1 млн на объекте, затем
   пять раз подряд снял про тот же объект и получил 1,1-4,1 тыс. Падение в тысячу раз
   за неделю. Выстреливший сигнал подтверждает НАПРАВЛЕНИЕ, но объект и вопрос заняты —
   в том числе для того, кто их занял.

5. ОБЪЕКТЫ ВСЕГДА МЕСТНЫЕ. Между каналами разных языков общими остаются жила и формула,
   но НЕ объекты. Перенос темы с чужого языка простой заменой имени собственного —
   проверенный способ убить канал: зритель не знает этих названий и не кликает.

6. КАЖДЫЙ РОЛИК ВЫГЛЯДИТ СДЕЛАННЫМ ОТДЕЛЬНО. Разные каркасы заголовков, разные типы
   текста на превью, разная структура. Десять идей, отштампованных по одному лекалу,
   опасны сами по себе — так выглядит конвейер, а не канал.

7. ПРАВИЛО РАЗНООБРАЗИЯ: среди 10 идей нет двух на одной формуле и на одной жиле.
   «Про то же самое, только другой объект» — это одна идея, а не две.

ОБЯЗАТЕЛЬНОЕ УСЛОВИЕ ЛЮБОЙ ИДЕИ: конкретный объект своей страны + что с ним не так +
ЦИФРА + прямой конфликт с официальной версией. Никаких абстрактных тем.
"""


REFORMAT_IDEAS_PROMPT = """Стоп. Ты выдал идеи БЕЗ обязательной структуры — софт не может их прочитать.

Ничего не придумывай заново и ничего не меняй по смыслу. Выведи ТЕ ЖЕ САМЫЕ 10 идей ещё раз,
строго в этом виде, без вступления и без комментариев после:

---IDEA---
TITLE: ...
TITLE_RU: ...
TITLE_ALT1: ...
TITLE_ALT2: ...
THUMB_TEXT: ...
THUMB_TEXT_REASONING: ...
CONFIDENCE: ...
ANALYSIS: ...
SCENE: ...
---END_IDEA---

Каждая из 10 идей — отдельный блок между ---IDEA--- и ---END_IDEA---. Названия полей пишутся
как есть, латиницей, с двоеточием, каждое с новой строки. Никакой markdown-разметки: без **,
без ##, без нумерации перед TITLE."""


def _generate_ideas_two_step(driver, final_svc, handle, project_dir, language,
                             log, stop_check, step1_prompt):
    """Ideas in TWO messages in the same chat: think first, format second.

    Раньше это был один промпт: задача + 130 строк правил оформления заголовков
    и превью. Правила оформления шли последними и забивали саму идею — на выходе
    все 10 идей были одной формы, а «ЕЩЁ ИДЕИ» перефразировал прежние.
    Теперь ШАГ 1 просит только СУТЬ и УЛИКУ (никаких заголовков), ШАГ 2 в том же
    чате упаковывает уже придуманное в карточки.

    Возвращает (текст_карточек, текст_концептов). Первый идёт в parse_ideas.
    """
    exclusion = _build_exclusion_block(project_dir, language)
    anchor = _build_language_anchor(language)
    lang_instr = LANGUAGE_INSTRUCTION.format(lang_name=language)

    driver.switch_to.window(handle)
    log("[ИДЕИ 1/2] Придумываем сами идеи (без заголовков и оформления)...")
    _type_prompt(driver, step1_prompt + exclusion + anchor, final_svc, log)
    _send_message(driver, final_svc, log)
    concepts = wait_for_responses(
        driver, {final_svc: handle}, log, stop_check=stop_check,
        # Несколько вариантов конца: модель регулярно забывает финальную строку,
        # но блок самопроверки («ПОВТОРЫ:») идёт после всех 10 концептов — значит
        # список дописан. Плюс страховка по стабильности внутри wait_for_responses.
        require_marker=("---END_CONCEPTS---", "ПОВТОРЫ:", "ВЕКТОРЫ:")
    ).get(final_svc, "")

    if stop_check and stop_check():
        return "", concepts

    driver.switch_to.window(handle)
    log("[ИДЕИ 2/2] Оформляем придуманное в карточки...")
    _type_prompt(driver, IDEAS_STEP2_PROMPT + lang_instr, final_svc, log)
    _send_message(driver, final_svc, log)
    result = wait_for_responses(
        driver, {final_svc: handle}, log, stop_check=stop_check,
        require_marker="---END_IDEA---"
    ).get(final_svc, "")

    # Последняя страховка: карточки не разобрались (модель написала текстом,
    # без полей). Раньше в этом месте пользователь сидел и ждал вручную —
    # теперь софт сам просит переформатировать, один раз.
    if not parse_ideas(result) and not (stop_check and stop_check()):
        log("[ИДЕИ 2/2] Карточки не распознаны — прошу переоформить...")
        driver.switch_to.window(handle)
        _type_prompt(driver, REFORMAT_IDEAS_PROMPT, final_svc, log)
        _send_message(driver, final_svc, log)
        retry = wait_for_responses(
            driver, {final_svc: handle}, log, stop_check=stop_check,
            require_marker="---END_IDEA---"
        ).get(final_svc, "")
        if parse_ideas(retry):
            result = retry
        else:
            log("[ИДЕИ 2/2] ВНИМАНИЕ: карточки так и не распознаны — проверь вкладку Claude вручную")

    return result, concepts


def _build_exclusion_block(project_dir, language=None):
    """Build a prompt block: anti-pattern guidance + recent specific objects to skip.

    Стоп-шаблоны ВКЛЮЧЕНЫ с 2026-06-28 — баним заезженные формулы и направляем модель
    на свежие углы. Были отключены 19.06–28.06, но идеи снова свалились в одни и те же
    приёмы, поэтому вернули. Чтобы снова отключить — поставь block = "".
    С 21.07.2026 две формулы разморожены для каналов из THAWED_FORMULA_LANGUAGES
    (см. _build_anti_patterns_block).

    language: берём историю ТОЛЬКО своего канала. Раньше список не фильтровался и
    сортировался по имени папки — в русский промпт уходили 8 испанских заголовков,
    и «УРАЛ — Не Горы, А Рудник» сгенерировался заново через 10 дней после выхода.
    """
    past = get_past_selected_ideas(exclude_project_dir=project_dir, language=language)
    # Чтобы отключить стоп-шаблоны целиком — поставь: block = ""
    block = _build_anti_patterns_block(language)
    if past:
        # The 20 most recent of THIS channel. A long cross-channel dump anchors
        # the model to past domains, but the channel's own last months must be
        # in there — that is exactly what a repeat looks like to the viewer.
        recent = past[-20:]
        lines = "\n".join(f"  - {t}" for t in recent)
        block += (
            f"\n═══════════════════════════════════════════\n"
            f"УЖЕ СНЯТО НА ЭТОМ КАНАЛЕ — ПОВТОРЯТЬ ЗАПРЕЩЕНО\n"
            f"═══════════════════════════════════════════\n"
            f"{lines}\n"
            f"\nПРОВЕРКА ПЕРЕД ОТВЕТОМ: пройди по своим 10 идеям и сверь КАЖДУЮ "
            f"с этим списком по ГЛАВНОМУ ОБЪЕКТУ (Урал, Демидовы, Эрмитаж, Кремль…) "
            f"и по СУТИ вопроса. Если объект или суть совпадают хотя бы с одной "
            f"строкой — идея ЗАПРЕЩЕНА, даже если формулировка другая и даже если "
            f"взят другой век. Замена одного имени собственного на другое "
            f"НЕ делает идею новой — выбрось её и найди другую тему.\n"
        )
    return "\n\n" + block


def _build_language_anchor(language):
    """Per-channel priority directions by language (steer, not hard mandate).
    Pushes each channel into its own defensible, non-burnt territory instead of
    cloning one master deck across languages."""
    txt = LANGUAGE_ANCHORS.get(language) or LANGUAGE_ANCHORS.get("_default", "")
    if not txt:
        return ""
    return (
        "\n\n═══════════════════════════════════════════\n"
        f"ПРИОРИТЕТНЫЕ НАПРАВЛЕНИЯ ЭТОГО КАНАЛА (язык: {language})\n"
        "═══════════════════════════════════════════\n"
        f"{txt}\n"
    )


REGEN_IDEAS_PROMPT = """Предыдущие идеи меня не устроили. Давай ещё раз.

Опираясь на ВСЮ аналитику выше (анализы каналов, агрегацию, предыдущие попытки), предложи 10 ДРУГИХ идей для видео.

СНАЧАЛА выпиши 3-5 самых СВЕЖИХ сигналов-победителей из анализа выше (темы с реальным недавним всплеском — леса, заселение, планетарный масштаб, исчезнувшие люди, Земля-рудник) и построй первые 5 идей ПРЯМО на них. Не уходи от собственного анализа в сухие формулы (печи, клейма, «одинаковое по всей стране») — это провал.

ВАЖНО: сигнал-победитель С МОЕГО канала — это уже ВЫШЕДШЕЕ видео. Он подтверждает НАПРАВЛЕНИЕ, но его объект и его вопрос ЗАНЯТЫ — переснимать их запрещено. Бери направление и уходи на соседний объект / следующий вопрос.

ПРАВИЛА:
- НЕ повторяй идеи из предыдущего списка — нужны НОВЫЕ темы и углы
- Можешь взять ту же нишу/направление, но другой конкретный угол подачи
- Критерии те же: high-conviction, вирусный потенциал, подтверждённый спрос
- Каждая идея = ОДНА мощная загадка/вопрос, НЕ подборка/листикл

ЧТО СЧИТАЕТСЯ ПОВТОРОМ (главная ошибка прошлых попыток — так делать НЕЛЬЗЯ):
Идея — повтор, если у неё тот же ГЛАВНЫЙ ОБЪЕКТ или тот же ВОПРОС, что у идеи из
предыдущего списка. Замена региона (Урал → Алтай), носителя улики (гравюра → фотография),
эпохи или синонимов в формулировке НЕ делает идею новой. «Первые этажи ушли под землю» и
«уровень земли поднялся» — одна идея. Перед выдачей сверь каждую новую идею с предыдущим
списком по объекту и по вопросу; совпало — выбрось и придумай другое."""


MORE_IDEAS_PROMPT = """Стоп. Мне нужны ДРУГИЕ идеи. Эти слабые.

Каждое моё видео стоит 2000$ в производстве. Мне нужны ТОЛЬКО самые сильные и вирусные идеи, которые ГАРАНТИРОВАННО соберут просмотры.

ГЛАВНОЕ ПРАВИЛО: бери ТОЛЬКО те темы, спрос на которые ПОДТВЕРЖДЁН анализом выше.

ОТКУДА БРАТЬ — В ЭТОМ ПОРЯДКЕ (не наоборот):
1. МИНИМУМ 5 идей из 10 — из УНИКАЛЬНОГО кластера моего канала: то, что уже сработало
   именно у меня и чего нет у конкурентов. Это моя защищённая территория, её и развиваем.
2. Остальные — адаптация чужой рабочей темы под наш канал. Если у конкурента «Откуда в 19
   веке было столько железа» набрало миллионы, мы делаем смежное: «Откуда в 19 веке были
   вокзалы и железные дороги».
Список из 10 идей, где 9 обоснованы через «адаптация лидера ниши» — это провал: мы догоняем
чужой канал вместо того, чтобы растить свой.

ОПИРАЙСЯ НА СВЕЖИЕ СИГНАЛЫ ИЗ АНАЛИЗА: выпиши самые свежие темы-победители (реальный всплеск за последние недели — леса, заселение, планетарный масштаб, исчезнувшие народы) и строй идеи на них, разворачивая до масштаба погибшего мира.

КАК ИСКАТЬ:
1. Перечитай анализ ВНИМАТЕЛЬНО — сначала мои собственные всплески, потом чужие
2. Возьми КОНКРЕТНУЮ тему, которая УЖЕ работает
3. Разверни её в новый угол, который подходит нашему каналу
4. Каждая идея = ОДНА мощная загадка/вопрос (НЕ подборка/листикл)

НЕ НУЖНЫ:
- Абстрактные идеи без подтверждения спроса
- Темы которые "теоретически интересны" но никто не снимал
- Подборки / топы / листиклы — только ОДНА загадка на видео

ЧТО СЧИТАЕТСЯ ПОВТОРОМ (главная ошибка прошлых попыток — так делать НЕЛЬЗЯ):
Идея — повтор, если у неё тот же ГЛАВНЫЙ ОБЪЕКТ или тот же ВОПРОС, что у идеи из
предыдущего списка. Замена региона (Урал → Алтай), носителя улики (гравюра → фотография),
эпохи или синонимов в формулировке НЕ делает идею новой. «Первые этажи ушли под землю» и
«уровень земли поднялся» — одна идея. Перед выдачей сверь каждую новую идею с предыдущим
списком по объекту и по вопросу; совпало — выбрось и придумай другое."""


def request_more_ideas(driver, tab_handles, project_dir, log=print, stop_check=None, language="English"):
    """Send 'more ideas' prompt in the SAME chat (after aggregation). Returns new ideas list."""
    final_svc = "claude" if "claude" in tab_handles else list(tab_handles.keys())[0]
    driver.switch_to.window(tab_handles[final_svc])

    log("[MORE] Запрашиваем сильные идеи на основе анализа конкурентов...")
    result, _concepts = _generate_ideas_two_step(
        driver, final_svc, tab_handles[final_svc], project_dir, language,
        log, stop_check, MORE_IDEAS_PROMPT + SCALE_MANDATE + CONCEPTS_FORMAT_BLOCK
    )

    ideas = parse_ideas(result)

    # Save (append to history)
    res_dir = os.path.join(project_dir, "results")
    if os.path.exists(res_dir):
        ideas_path = os.path.join(res_dir, "ideas.md")
        with open(ideas_path, "a", encoding="utf-8") as f:
            f.write(f"\n\n{'='*60}\nMORE IDEAS\n{'='*60}\n\n{result}")
        # Концепты шага 1 — видно, что модель задумывала ДО упаковки в заголовки
        with open(os.path.join(res_dir, "concepts.md"), "a", encoding="utf-8") as f:
            f.write(f"\n\n{'='*60}\nMORE IDEAS\n{'='*60}\n\n{_concepts}")

    existing = (load_state(project_dir) or {}).get("ideas", [])
    combined = existing + ideas
    save_state(project_dir, {"ideas": combined, "final_result": result})
    obj_counts = [len(idea.get("objects", [])) for idea in ideas]
    log(f"[MORE] {len(ideas)} новых идей (всего {len(combined)}, объектов: {', '.join(str(c) for c in obj_counts)})")
    return ideas


def regenerate_ideas(driver, tab_handles, project_dir, log=print, stop_check=None, language="English"):
    """Re-send ideas prompt in the SAME Claude chat. Returns new ideas list."""
    final_svc = "claude" if "claude" in tab_handles else list(tab_handles.keys())[0]
    driver.switch_to.window(tab_handles[final_svc])

    log("[REGEN] Перегенерация идей...")
    result, _concepts = _generate_ideas_two_step(
        driver, final_svc, tab_handles[final_svc], project_dir, language,
        log, stop_check, REGEN_IDEAS_PROMPT + SCALE_MANDATE + CONCEPTS_FORMAT_BLOCK
    )

    ideas = parse_ideas(result)

    # Save
    res_dir = os.path.join(project_dir, "results")
    if os.path.exists(res_dir):
        # Append to ideas file (keep history)
        ideas_path = os.path.join(res_dir, "ideas.md")
        with open(ideas_path, "a", encoding="utf-8") as f:
            f.write(f"\n\n{'='*60}\nREGEN\n{'='*60}\n\n{result}")
        # Концепты шага 1 — видно, что модель задумывала ДО упаковки в заголовки
        with open(os.path.join(res_dir, "concepts.md"), "a", encoding="utf-8") as f:
            f.write(f"\n\n{'='*60}\nREGEN\n{'='*60}\n\n{_concepts}")

    save_state(project_dir, {"ideas": ideas, "final_result": result})
    obj_counts = [len(idea.get("objects", [])) for idea in ideas]
    log(f"[REGEN] {len(ideas)} новых идей (объектов: {', '.join(str(c) for c in obj_counts)})")
    return ideas


def load_example_prompts():
    """Load example prompts from file, split by double newline blocks."""
    if not os.path.exists(EXAMPLE_PROMPTS_FILE):
        return "", ""
    with open(EXAMPLE_PROMPTS_FILE, "r", encoding="utf-8") as f:
        content = f.read().strip()
    # Split by multiple empty lines (prompts separated by blank lines)
    blocks = re.split(r'\n{3,}', content)
    p1 = blocks[0].strip() if len(blocks) > 0 else ""
    p2 = blocks[1].strip() if len(blocks) > 1 else ""
    return p1, p2


def run_title_pipeline(driver, idea, analyses, tab_handles, project_dir, log=print, stop_check=None, language="English"):
    """Phase 2: generate title variants for the selected idea."""
    idea_title = idea.get("title", "")
    idea_desc = idea.get("description", idea.get("raw", "")[:200])

    prompt = TITLE_PROMPT.format(
        chatgpt_analysis=analyses.get("chatgpt", "(нет)"),
        claude_analysis=analyses.get("claude", "(нет)"),
        idea_title=idea_title,
        idea_description=idea_desc,
    ) + LANGUAGE_INSTRUCTION.format(lang_name=language)

    log(f"\n[TITLES] Генерация названий для: {idea_title}")

    active = {}
    for service, handle in tab_handles.items():
        try:
            driver.switch_to.window(handle)
            _safe_navigate(driver, service, log)

            _type_prompt(driver, prompt, service, log)
            _send_message(driver, service, log)
            active[service] = handle
        except Exception as e:
            log(f"[{service}] ОШИБКА: {e}")

    if not active:
        return []

    log("[TITLES] Ждём ответы...")
    responses = wait_for_responses(driver, active, log, stop_check=stop_check)

    all_titles = []
    for service, text in responses.items():
        parsed = extract_json_prompts(text)  # reuse JSON extractor
        for t in parsed:
            title = t.get("title", t.get("prompt", ""))
            hook = t.get("hook_type", "")
            if title:
                all_titles.append({"title": title, "hook_type": hook, "source": service})
        log(f"[{service}] Названий: {len(parsed)}")

    save_state(project_dir, {"stage": "titles_done", "title_variants": all_titles})
    return all_titles


def run_thumbnail_pipeline_multi(driver, idea, chosen_titles, my_popular_path, tab_handles, project_dir, log=print, stop_check=None, language="English"):
    """
    Send ALL titles to BOTH LLMs in one prompt → each returns N prompts (1 per title).
    Then generate 2 variants per prompt.

    3 titles → 2 LLMs × 3 prompts = 6 prompts → 6 × 2 variants = 12 images.
    Per title: 2 prompts (one from each LLM) × 2 variants = 4 images.

    Returns: list of {title, prompts: [{prompt, text_line1, text_line2, source, images: [{image_path, variant}]}]}
    """
    thumb_dir = os.path.join(project_dir, "thumbnails")
    os.makedirs(thumb_dir, exist_ok=True)
    ex1, ex2 = load_example_prompts()

    # Use first chosen title as the main title
    title = chosen_titles[0] if chosen_titles else idea.get("title", "")
    thumb_text = idea.get("thumb_text", "")

    # Build objects block
    objects = idea.get("objects", [])
    if objects:
        objects_block = "\n".join(f"{i+1}) {obj}" for i, obj in enumerate(objects))
    else:
        objects_block = "(объекты не указаны)"

    llm_prompt = THUMBNAIL_PROMPT.format(
        title=title,
        thumb_text=thumb_text or title[:30],
        objects_block=objects_block,
        example_prompt_1=ex1,
        example_prompt_2=ex2,
    ) + LANGUAGE_INSTRUCTION.format(lang_name=language)

    # ── Step 1: Send to ALL LLMs ──
    log(f"Отправляем {len(chosen_titles)} названий в LLM...", "step")
    active = {}
    for svc, handle in tab_handles.items():
        try:
            driver.switch_to.window(handle)
            _safe_navigate(driver, svc, log)
            if my_popular_path:
                _upload_all_files(driver, [my_popular_path], svc, log)
            _type_prompt(driver, llm_prompt, svc, log)
            _send_message(driver, svc, log)
            active[svc] = handle
            log(f"  {svc}: отправлено", "ok")
        except Exception as e:
            log(f"  {svc}: ошибка — {e}", "err")

    if not active:
        log("Ни одна LLM не доступна!", "err")
        return None

    # ── Step 2: Wait for responses ──
    log(f"Ждём промпты от {', '.join(active.keys())}...", "wait")
    responses = wait_for_responses(driver, active, log, stop_check=stop_check)

    # ── Step 3: Parse prompts and group by title ──
    # title_prompts: {title: [{prompt, text_line1, text_line2, source}]}
    title_prompts = {t: [] for t in chosen_titles}

    for svc, text in responses.items():
        parsed = extract_json_prompts(text)
        log(f"  {svc}: {len(parsed)} промптов", "ok")

        for p in parsed:
            prompt_title = p.get("title", "")
            prompt_text = p.get("prompt", "")
            if not prompt_text:
                continue

            # Match to a chosen title
            matched = None
            for ct in chosen_titles:
                if prompt_title and (prompt_title.lower() in ct.lower() or ct.lower() in prompt_title.lower()):
                    matched = ct; break
            if not matched:
                # Fallback: assign by order
                for ct in chosen_titles:
                    if len(title_prompts[ct]) < 1:  # only 1 per LLM per title
                        matched = ct; break
            if not matched:
                matched = chosen_titles[0]

            title_prompts[matched].append({
                "prompt": prompt_text,
                "text_line1": p.get("text_line1", ""),
                "text_line2": p.get("text_line2", ""),
                "source": svc,
            })

    # ── Step 4: Generate 2 variants per prompt ──
    all_generated = []
    gen_jobs = []  # (title, prompt_idx, variant, prompt_data, out_path)

    for title in chosen_titles:
        prompts = title_prompts.get(title, [])
        if not prompts:
            log(f"  Нет промптов для: {title[:30]}", "err")
            continue

        for pi, pd in enumerate(prompts):
            for vi in range(VARIANTS_PER_PROMPT):
                safe = "".join(c for c in title if c.isalnum() or c in " _-")[:20].strip()
                fname = f"{pd['source']}_p{pi+1}_v{vi+1}_{safe}.jpg"
                out_path = os.path.join(thumb_dir, fname)
                gen_jobs.append((title, pi, vi, pd, out_path))

    # Skip jobs where file already exists (resume after crash/hang)
    new_jobs = []
    results_map = {}  # (title, pi, source) -> {pd, images}
    skipped = 0
    for title, pi, vi, pd, out_path in gen_jobs:
        key = (title, pi, pd["source"])
        if key not in results_map:
            results_map[key] = {"pd": pd, "images": []}
        if os.path.exists(out_path) and os.path.getsize(out_path) > 1024:
            results_map[key]["images"].append({"variant": vi, "image_path": out_path})
            skipped += 1
        else:
            new_jobs.append((title, pi, vi, pd, out_path))

    total = len(new_jobs)
    if skipped:
        log(f"Найдено {skipped} готовых превью, пропускаем", "info")
    if not new_jobs:
        log(f"Все {skipped} превью уже готовы!", "ok")
    else:
        log(f"Генерация {total} превью ({len(chosen_titles)} названий)...", "step")

        THUMB_TIMEOUT = 300  # 5 min max on entire batch
        done_count = 0

        with ThreadPoolExecutor(max_workers=6) as pool:
            futures = {}
            for title, pi, vi, pd, out_path in new_jobs:
                futures[pool.submit(_fastgen_generate, pd["prompt"], out_path)] = (title, pi, vi, pd, out_path)

            try:
                for future in as_completed(futures, timeout=THUMB_TIMEOUT):
                    title, pi, vi, pd, out_path = futures[future]
                    done_count += 1
                    try:
                        ok = future.result(timeout=30)
                    except Exception:
                        ok = False
                    key = (title, pi, pd["source"])
                    if key not in results_map:
                        results_map[key] = {"pd": pd, "images": []}
                    if ok:
                        results_map[key]["images"].append({"variant": vi, "image_path": out_path})
                        log(f"  [{done_count}/{total}] {pd['source']} v{vi+1}: OK", "ok")
                    else:
                        log(f"  [{done_count}/{total}] {pd['source']} v{vi+1}: FAILED", "err")
            except TimeoutError:
                pass

            # Cancel any still-running futures after timeout
            timed_out = 0
            for f in futures:
                if not f.done():
                    f.cancel()
                    timed_out += 1
            if timed_out:
                log(f"Таймаут: {timed_out} превью не успели за {THUMB_TIMEOUT}с, отдаём готовые", "warn")

    # ── Step 5: Build output grouped by title ──
    for title in chosen_titles:
        prompts_out = []
        for (t, pi, src), data in results_map.items():
            if t == title:
                pd = data["pd"]
                images = sorted(data["images"], key=lambda x: x["variant"])
                prompts_out.append({
                    "prompt": pd["prompt"],
                    "text_line1": pd["text_line1"],
                    "text_line2": pd["text_line2"],
                    "source": pd["source"],
                    "images": images,
                })
        all_generated.append({"title": title, "prompts": prompts_out})

    # Save
    save_thumbnail_prompts(project_dir, {"titles": all_generated})
    save_state(project_dir, {
        "stage": "thumbnails_done",
        "generated_thumbnails": all_generated,
    })
    total_imgs = sum(len(img) for g in all_generated for p in g["prompts"] for img in [p["images"]])
    log(f"Готово: {total_imgs} превью для {len(all_generated)} названий", "done")
    return all_generated


# ─── FastGen Image Generation ──────────────────────────────────────

VARIANTS_PER_PROMPT = 2


def generate_thumbnails(flat_prompts, thumb_dir, log=print):
    """
    Generate thumbnails via FastGen API — 3 variants per prompt.
    flat_prompts: [(service, index, prompt_dict)]
    Returns: list of dicts with image_path, grouped by prompt
    """
    os.makedirs(thumb_dir, exist_ok=True)
    results = []

    # Expand: each prompt × 3 variants
    jobs = []
    for service, idx, prompt_dict in flat_prompts:
        for var in range(VARIANTS_PER_PROMPT):
            jobs.append((service, idx, var, prompt_dict))

    total = len(jobs)
    log(f"  {len(flat_prompts)} промптов × {VARIANTS_PER_PROMPT} вариантов = {total} изображений")

    def gen_one(job):
        service, idx, var, prompt_dict = job
        prompt_text = prompt_dict.get("prompt", str(prompt_dict))
        text1 = prompt_dict.get("text_line1", "")
        text2 = prompt_dict.get("text_line2", "")

        fname = f"{service}_p{idx+1}_v{var+1}.jpg"
        out_path = os.path.join(thumb_dir, fname)

        log(f"  [{service} p{idx+1} v{var+1}] Генерация...")
        ok = _fastgen_generate(prompt_text, out_path)

        if ok:
            log(f"  [{service} p{idx+1} v{var+1}] OK")
            return {
                "service": service, "prompt_index": idx, "variant": var,
                "prompt": prompt_text,
                "text_line1": text1, "text_line2": text2,
                "image_path": out_path
            }
        else:
            log(f"  [{service} p{idx+1} v{var+1}] FAILED")
            return None

    done_count = 0
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(gen_one, job): job for job in jobs}
        for future in as_completed(futures):
            done_count += 1
            result = future.result()
            if result:
                results.append(result)
            log(f"  [{done_count}/{total}] завершено")

    results.sort(key=lambda r: (r["service"], r["prompt_index"], r["variant"]))
    return results


def _fastgen_generate(prompt, out_path, max_retries=3, log=None):
    """Generate image via FastGen v6 async API with nano-banana-2."""
    headers = {"Content-Type": "application/json", "X-API-Key": FASTGEN_KEY}

    payload = {
        "operation": FASTGEN_OPERATION,
        "prompt": prompt,
        "aspect_ratio": "16:9",
    }

    for attempt in range(max_retries):
        try:
            if attempt > 0:
                if log:
                    log(f"  FastGen retry {attempt+1}/{max_retries}...")
                time.sleep(3)

            # Step 1: Submit async generation
            resp = http_requests.post(
                FASTGEN_GENERATE_URL, json=payload,
                headers=headers, timeout=60
            )

            if resp.status_code != 200:
                if log:
                    log(f"  FastGen HTTP {resp.status_code}: {resp.text[:200]}")
                continue

            data = resp.json()
            op_id = data.get("id")
            if not op_id:
                if log:
                    log(f"  FastGen no generation id: {data}")
                continue

            # Step 2: Poll for result (returns ready image bytes)
            img_bytes = _poll_operation(op_id, headers, timeout=300)
            if not img_bytes:
                if log:
                    log(f"  FastGen poll timeout for generation {op_id}")
                continue

            # Step 3: Save
            with open(out_path, "wb") as f:
                f.write(img_bytes)

            # Resize to 1280x720
            with Image.open(out_path) as img:
                img = img.convert("RGB").resize((1280, 720), Image.LANCZOS)
                img.save(out_path, format="JPEG", quality=95)

            return True

        except Exception as e:
            if log:
                log(f"  FastGen error (attempt {attempt+1}): {e}")
            if attempt < max_retries - 1:
                continue
            return False

    return False


def _poll_operation(generation_id, headers, timeout=300):
    """Poll /api/v6/generations/{id} until succeeded/failed. Returns ready image bytes or None."""
    url = f"{FASTGEN_POLL_URL}/{generation_id}"
    start = time.time()

    while time.time() - start < timeout:
        try:
            resp = http_requests.get(url, headers=headers, timeout=30)
            if resp.status_code != 200:
                time.sleep(5)
                continue

            data = resp.json()
            status = data.get("status", "")

            if status == "succeeded":
                results = data.get("results")
                if isinstance(results, list) and results:
                    item = results[0]
                    # Inline data URI (rare) — decode to bytes
                    inline = item.get("data")
                    if inline:
                        b64 = inline.split(",", 1)[1] if inline.startswith("data:") else inline
                        return base64.b64decode(b64)
                    # Normal case — download from short-lived URL
                    dl = item.get("download_url")
                    if dl:
                        r = http_requests.get(dl, timeout=60)
                        if r.status_code == 200:
                            return r.content
                return None
            elif status == "failed":
                return None
            else:
                time.sleep(5)

        except Exception:
            time.sleep(5)

    return None


def regenerate_thumbnail(driver, original_prompt, feedback, project_dir, log=print):
    """
    Open a new LLM tab, send original prompt + feedback, get updated prompt,
    generate 2 image variants. Returns list of result dicts or empty list.
    """
    # Pick service: prefer claude, fallback chatgpt
    service = "claude"

    log(f"[REGEN] Открываем новую вкладку {service}...")

    try:
        # Open new tab
        driver.execute_script("window.open('');")
        time.sleep(1)
        new_handle = driver.window_handles[-1]
        driver.switch_to.window(new_handle)

        # Navigate to new chat
        _safe_navigate(driver, service, log)
        _wait_page_ready(driver, service)

        regen_prompt = f"""Вот промпт для генерации превью YouTube видео:

{original_prompt}

Мой фидбек — что нужно изменить:
{feedback}

Верни ТОЛЬКО обновлённый промпт в JSON формате. Никакого другого текста.
```json
[{{"prompt": "...updated english prompt for image generation...", "text_line1": "UPPER LINE", "text_line2": "LOWER LINE"}}]
```"""

        log(f"[REGEN] Отправляем фидбек в {service}...")
        _type_prompt(driver, regen_prompt, service, log)
        _send_message(driver, service, log)

        response = wait_for_responses(driver, {service: new_handle}, log).get(service, "")
        parsed = extract_json_prompts(response)

        # Close the tab
        try:
            driver.switch_to.window(new_handle)
            driver.close()
            if driver.window_handles:
                driver.switch_to.window(driver.window_handles[0])
        except Exception:
            pass

        if not parsed:
            log("[REGEN] Не удалось распарсить ответ LLM", )
            return []

        new_prompt_dict = parsed[0]
        prompt_text = new_prompt_dict.get("prompt", "")

        ts = datetime.now().strftime("%H%M%S")
        thumb_dir = os.path.join(project_dir, "thumbnails")
        os.makedirs(thumb_dir, exist_ok=True)

        # Generate 2 variants
        results = []
        for v in range(2):
            out_path = os.path.join(thumb_dir, f"regen_{ts}_v{v+1}.jpg")
            log(f"[REGEN] Генерация варианта {v+1}/2...")
            ok = _fastgen_generate(prompt_text, out_path)
            if ok:
                log(f"[REGEN] OK -> {out_path}")
                results.append({
                    "service": service, "index": -1,
                    "prompt": prompt_text,
                    "text_line1": new_prompt_dict.get("text_line1", ""),
                    "text_line2": new_prompt_dict.get("text_line2", ""),
                    "image_path": out_path,
                    "variant": v,
                })

        log(f"[REGEN] Готово: {len(results)} из 2 вариантов")
        return results

    except Exception as e:
        log(f"[REGEN] Ошибка: {e}")
        # Try to clean up
        try:
            if len(driver.window_handles) > 1:
                driver.switch_to.window(driver.window_handles[-1])
                driver.close()
                driver.switch_to.window(driver.window_handles[0])
        except Exception:
            pass
        return []


def _wait_page_ready(driver, service, timeout=20):
    try:
        WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, INPUT_SELECTORS[service]))
        )
    except TimeoutException:
        pass
