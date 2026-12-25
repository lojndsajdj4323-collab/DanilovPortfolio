"""
YT Competitor Analyzer — FULL AUTO MODE
Автоматизация анализа YouTube каналов через AdsPower + ChatGPT/Gemini/Claude.
"""

import os
import sys
import time
from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from config import (
    ANALYSIS_PROMPT, FINAL_PROMPT,
    OUTPUT_DIR, SCREENSHOTS_DIR, AI_RESPONSE_TIMEOUT
)
from adspower_utils import (
    choose_profile, connect_to_profile, ensure_logged_in,
    wait_for_youtube_page, wait_for_page_idle
)


def take_youtube_screenshots(driver, channels, my_channel):
    """Take screenshots of Latest and Popular tabs for all channels."""
    os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
    screenshots = {}
    all_channels = [("my", my_channel)] + [(f"competitor_{i+1}", ch) for i, ch in enumerate(channels)]

    # Save original window size to restore later
    original_size = driver.get_window_size()

    # Set large viewport: wide enough for 4 columns, tall enough for 3+ rows
    driver.set_window_size(1920, 1800)
    time.sleep(1)

    for label, url in all_channels:
        print(f"\n[INFO] Обрабатываем канал: {label} — {url}")
        channel_shots = {}
        base_url = url.rstrip("/").split("/videos")[0]

        # First load the /videos page (defaults to "Latest")
        videos_url = base_url + "/videos"
        print(f"  [>] Открываем: {videos_url}")
        driver.get(videos_url)
        wait_for_page_idle(driver)
        wait_for_youtube_page(driver, timeout=15)

        for tab_name in ["latest", "popular"]:
            print(f"  [>] Вкладка: {tab_name}")

            if tab_name == "popular":
                # Click the "Popular" chip instead of URL navigation
                clicked = _click_yt_tab(driver, tab_name)
                if not clicked:
                    print(f"    [!] Не удалось кликнуть Popular, пробуем URL")
                    driver.get(base_url + "/videos?view=0&sort=p")
                wait_for_page_idle(driver)
                wait_for_youtube_page(driver, timeout=10)

            # Scroll to tab bar + load thumbnails
            _scroll_to_video_grid(driver)

            fname = f"{SCREENSHOTS_DIR}/{label}_{tab_name}.png"
            driver.save_screenshot(fname)
            channel_shots[tab_name] = fname
            print(f"    -> OK: {fname}")

        screenshots[label] = channel_shots

    # Restore original window size
    driver.set_window_size(original_size["width"], original_size["height"])

    return screenshots


def _click_yt_tab(driver, tab_name):
    """Click a YouTube channel tab chip (Latest/Popular/Oldest) by text."""
    # Map tab names to possible text labels (EN + RU YouTube)
    tab_labels = {
        "latest": ["Latest", "Недавние", "Новые", "latest", "недавние"],
        "popular": ["Popular", "Популярные", "popular", "популярные"],
    }
    labels = tab_labels.get(tab_name, [tab_name])

    try:
        # YouTube uses yt-chip-cloud-chip-renderer or yt-formatted-string inside chips
        chips = driver.find_elements(By.CSS_SELECTOR,
            "yt-chip-cloud-chip-renderer, "
            "iron-selector yt-formatted-string, "
            "#chips yt-formatted-string, "
            "yt-tab-shape"
        )

        for chip in chips:
            chip_text = chip.text.strip()
            if any(lbl.lower() == chip_text.lower() for lbl in labels):
                driver.execute_script("arguments[0].scrollIntoView({block:'center'}); arguments[0].click();", chip)
                print(f"    [OK] Кликнули: '{chip_text}'")
                time.sleep(3)
                return True

        # Fallback: search by any clickable element containing the text
        for lbl in labels:
            try:
                el = driver.find_element(By.XPATH,
                    f"//*[contains(@class,'chip') or contains(@class,'tab')]"
                    f"[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'{lbl.lower()}')]"
                )
                driver.execute_script("arguments[0].click();", el)
                print(f"    [OK] Кликнули (xpath): '{lbl}'")
                time.sleep(3)
                return True
            except Exception:
                continue

        print(f"    [!] Чип '{tab_name}' не найден. Видимые чипы: {[c.text for c in chips[:5]]}")
        return False

    except Exception as e:
        print(f"    [!] Ошибка клика по вкладке: {e}")
        return False


def _scroll_to_video_grid(driver):
    """Scroll to show tab bar at top + trigger lazy-load of thumbnails."""
    # Scroll tab bar to top
    driver.execute_script("""
        var tabs = document.querySelector(
            'yt-chip-cloud-renderer, #chips-wrapper, #tabsContent'
        );
        if (tabs) {
            var rect = tabs.getBoundingClientRect();
            window.scrollBy(0, rect.top - 80);
        } else {
            window.scrollTo(0, 350);
        }
    """)
    time.sleep(2)

    # Trigger lazy-load: scroll down 1500px to load thumbnails
    driver.execute_script("window.scrollTo(0, window.scrollY + 1500);")
    time.sleep(1.5)

    # Scroll back to tab bar
    driver.execute_script("""
        var tabs = document.querySelector(
            'yt-chip-cloud-renderer, #chips-wrapper, #tabsContent'
        );
        if (tabs) {
            var rect = tabs.getBoundingClientRect();
            window.scrollBy(0, rect.top - 80);
        } else {
            window.scrollTo(0, 350);
        }
    """)
    time.sleep(1)
    wait_for_page_idle(driver)


def _interact_chatgpt(driver, image_paths, prompt_text):
    """Interact with ChatGPT web interface."""
    print("\n[ChatGPT] Открываем новый чат...")
    driver.get("https://chatgpt.com/")
    _wait_page_ready(driver, "chatgpt")

    # Upload images
    print("[ChatGPT] Загружаем скриншоты...")
    for img_path in image_paths:
        _upload_file(driver, img_path, "chatgpt")

    # Wait for all uploads to settle
    print("[ChatGPT] Ждём завершения загрузки всех файлов...")
    _wait_all_uploads_done(driver, "chatgpt")

    # Type prompt
    print("[ChatGPT] Вводим промпт...")
    _type_prompt(driver, prompt_text, "chatgpt")

    # Send
    _send_message(driver, "chatgpt")

    print("[ChatGPT] Ждём ответ...")
    return _wait_for_ai_response(driver, "chatgpt")


def _interact_gemini(driver, image_paths, prompt_text):
    """Interact with Gemini web interface."""
    print("\n[Gemini] Открываем Gemini...")
    driver.get("https://gemini.google.com/app")
    _wait_page_ready(driver, "gemini")

    print("[Gemini] Загружаем скриншоты...")
    for img_path in image_paths:
        _upload_file(driver, img_path, "gemini")

    print("[Gemini] Ждём завершения загрузки...")
    _wait_all_uploads_done(driver, "gemini")

    print("[Gemini] Вводим промпт...")
    _type_prompt(driver, prompt_text, "gemini")

    _send_message(driver, "gemini")

    print("[Gemini] Ждём ответ...")
    return _wait_for_ai_response(driver, "gemini")


def _interact_claude(driver, image_paths, prompt_text):
    """Interact with Claude web interface."""
    print("\n[Claude] Открываем Claude...")
    driver.get("https://claude.ai/new")
    _wait_page_ready(driver, "claude")

    print("[Claude] Загружаем скриншоты...")
    for img_path in image_paths:
        _upload_file(driver, img_path, "claude")

    print("[Claude] Ждём завершения загрузки...")
    _wait_all_uploads_done(driver, "claude")

    print("[Claude] Вводим промпт...")
    _type_prompt(driver, prompt_text, "claude")

    _send_message(driver, "claude")

    print("[Claude] Ждём ответ...")
    return _wait_for_ai_response(driver, "claude")


def _wait_page_ready(driver, service, timeout=15):
    """Wait for AI service page to fully load with input ready."""
    selectors = {
        "chatgpt": "#prompt-textarea, div[contenteditable='true']",
        "gemini": "div[contenteditable='true'], rich-textarea, .ql-editor",
        "claude": "div[contenteditable='true'], div.ProseMirror",
    }
    try:
        WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, selectors[service]))
        )
        print(f"  [{service}] Страница загружена")
    except TimeoutException:
        print(f"  [{service}] Таймаут загрузки — пробуем продолжить")


def _upload_file(driver, img_path, service):
    """Upload a single file via the hidden file input and wait for it to finish."""
    abs_path = os.path.abspath(img_path).replace("/", "\\")
    try:
        # Count existing attachments before upload (to verify new one appeared)
        thumbs_before = _count_attachments(driver, service)

        file_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
        if not file_inputs:
            attach_selectors = {
                "chatgpt": "button[aria-label*='Attach'], button[data-testid='upload-button']",
                "gemini": "button[aria-label*='Upload'], button[aria-label*='Add image']",
                "claude": "button[aria-label*='Attach'], button[aria-label*='Upload']",
            }
            try:
                btn = driver.find_element(By.CSS_SELECTOR, attach_selectors[service])
                driver.execute_script("arguments[0].click();", btn)
                time.sleep(1)
                file_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
            except Exception:
                pass

        if file_inputs:
            file_inputs[0].send_keys(abs_path)
            # Wait for this specific upload to finish
            _wait_upload_complete(driver, service, thumbs_before)
            print(f"    [+] {os.path.basename(img_path)}")
        else:
            print(f"    [!] Не найден input для {os.path.basename(img_path)}")
    except Exception as e:
        print(f"    [!] Ошибка загрузки {os.path.basename(img_path)}: {e}")


def _count_attachments(driver, service):
    """Count currently visible attachment thumbnails/previews."""
    try:
        if service == "chatgpt":
            items = driver.find_elements(By.CSS_SELECTOR,
                "div[class*='attachment'], div[class*='file-thumbnail'], "
                "img[alt*='Uploaded'], div[data-testid*='file']"
            )
        elif service == "gemini":
            items = driver.find_elements(By.CSS_SELECTOR,
                "div[class*='attachment'], div[class*='chip'], img[class*='upload']"
            )
        elif service == "claude":
            items = driver.find_elements(By.CSS_SELECTOR,
                "div[class*='attachment'], div[class*='thumbnail'], img[class*='preview']"
            )
        else:
            items = []
        return len(items)
    except Exception:
        return 0


def _wait_upload_complete(driver, service, thumbs_before, timeout=45):
    """Wait until file upload is done: spinners gone + new thumbnail appeared."""
    # Give browser a moment to start the upload
    time.sleep(2)

    for i in range(timeout):
        try:
            # Check spinners / progress bars still active
            spinners = driver.find_elements(By.CSS_SELECTOR,
                ".animate-spin, "
                "[class*='uploading'], "
                "[class*='progress']:not([class*='complete']):not(progress), "
                "[aria-label*='Uploading']"
            )
            active = [s for s in spinners if s.is_displayed()]

            if not active:
                # Also verify new attachment appeared
                thumbs_now = _count_attachments(driver, service)
                if thumbs_now > thumbs_before:
                    break
                # Even if count didn't change, if no spinners for 3s we're good
                if i > 5:
                    break
        except Exception:
            break
        time.sleep(1)
    else:
        print(f"    [!] Таймаут загрузки файла ({timeout}с)")

    # Let the UI fully settle before uploading the next file
    time.sleep(3)


def _wait_all_uploads_done(driver, service, timeout=60):
    """Wait until ALL file uploads are finished (no spinners, no progress bars)."""
    print(f"  [{service}] Проверяем что все файлы загружены...")
    for i in range(timeout):
        try:
            # Check for any remaining upload indicators
            spinners = driver.find_elements(
                By.CSS_SELECTOR,
                ".animate-spin, [class*='uploading'], [class*='progress']:not([class*='complete']), "
                "[aria-label*='Uploading'], [aria-label*='Loading']"
            )
            active = [s for s in spinners if s.is_displayed()]
            if not active:
                # Also check there are no error states
                errors = driver.find_elements(
                    By.CSS_SELECTOR,
                    "[class*='error'], [class*='failed'], [aria-label*='error']"
                )
                visible_errors = [e for e in errors if e.is_displayed()]
                if visible_errors:
                    print(f"  [{service}] [!] Обнаружена ошибка загрузки, пробуем продолжить")
                break
        except Exception:
            break
        time.sleep(1)

    # Final settle time — let UI render all thumbnails
    time.sleep(3)
    print(f"  [{service}] Все файлы загружены")


def _type_prompt(driver, text, service):
    """Type prompt into the chat input. Uses JS to avoid click-intercepted errors."""
    selectors = {
        "chatgpt": "#prompt-textarea, div[contenteditable='true']",
        "gemini": "div.ql-editor, rich-textarea .textarea, div[contenteditable='true']",
        "claude": "div[contenteditable='true'].ProseMirror, div[contenteditable='true']",
    }

    # Wait for any upload overlays to clear before typing
    time.sleep(2)

    try:
        textarea = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, selectors[service]))
        )
    except TimeoutException:
        textarea = driver.find_element(By.CSS_SELECTOR, "div[contenteditable='true'], textarea")

    # Wait until the element is actually clickable (no overlay)
    try:
        WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, selectors[service]))
        )
    except TimeoutException:
        print(f"  [{service}] Поле ввода перекрыто — пробуем через JS")

    # Use JS for everything — click, focus, type — to bypass overlays
    driver.execute_script("""
        var el = arguments[0];
        var text = arguments[1];
        // Scroll element into view
        el.scrollIntoView({block: 'center'});
        // Force click and focus via JS (bypasses overlays)
        el.click();
        el.focus();
        if (el.tagName === 'TEXTAREA') {
            el.value = text;
        } else {
            // For contenteditable divs (ChatGPT, Claude)
            // Use innerHTML with <p> to properly trigger the editor
            el.innerHTML = '<p>' + text + '</p>';
        }
        // Dispatch events so the app picks up the change
        el.dispatchEvent(new Event('input', { bubbles: true }));
        el.dispatchEvent(new Event('change', { bubbles: true }));
    """, textarea, text)
    time.sleep(1)


def _send_message(driver, service):
    """Click send button or press Enter."""
    send_selectors = {
        "chatgpt": "button[data-testid='send-button'], button[aria-label='Send']",
        "gemini": "button[aria-label*='Send'], button.send-button",
        "claude": "button[aria-label='Send Message'], button[aria-label='Send']",
    }
    try:
        send_btn = driver.find_element(By.CSS_SELECTOR, send_selectors[service])
        send_btn.click()
    except Exception:
        # Fallback: Enter key on the input
        try:
            el = driver.find_element(By.CSS_SELECTOR, "div[contenteditable='true'], textarea")
            el.send_keys(Keys.ENTER)
        except Exception:
            print(f"  [{service}] Не удалось отправить — попробуй вручную нажать Send")
            input(f"  [{service}] Нажми Enter здесь после отправки в браузере...")


def _wait_for_ai_response(driver, service, timeout=AI_RESPONSE_TIMEOUT):
    """Wait for AI to finish generating and extract the response text."""
    print(f"  [{service}] Ожидание (до {timeout}с)...")

    response_selectors = {
        "chatgpt": "div[data-message-author-role='assistant']",
        "gemini": "model-response, .model-response-text, div.response-content",
        "claude": "div[data-is-streaming], div.font-claude-message, div.prose",
    }

    start = time.time()
    last_text = ""
    stable_count = 0

    # ChatGPT preambles ("ща разберём...") are <500ch; real analyses are 1000+ch.
    # Require longer text and longer stability window to ride out thinking pauses.
    min_len = 800 if service == "chatgpt" else 50
    stable_required = 12 if service == "chatgpt" else 3  # 12*3s=36s vs 3*3s=9s

    while time.time() - start < timeout:
        time.sleep(3)
        try:
            msgs = driver.find_elements(By.CSS_SELECTOR, response_selectors[service])
            if not msgs:
                continue

            current_text = msgs[-1].text

            if current_text and current_text == last_text and len(current_text) > min_len:
                stable_count += 1
                if stable_count >= stable_required:
                    print(f"  [{service}] Ответ получен ({len(current_text)} символов)")
                    return current_text
            else:
                stable_count = 0
                last_text = current_text

            # ChatGPT: check if stop button is gone (broad match — Stop generating / streaming / Stop)
            if service == "chatgpt":
                stop_btns = driver.find_elements(By.CSS_SELECTOR,
                    "button[aria-label^='Stop'], "
                    "button[data-testid='stop-button'], "
                    "button[data-testid='composer-stop-button']")
                visible_stops = [b for b in stop_btns if b.is_displayed()]
                if not visible_stops and last_text and len(last_text) > min_len:
                    time.sleep(3)
                    msgs = driver.find_elements(By.CSS_SELECTOR, response_selectors[service])
                    if msgs:
                        final = msgs[-1].text
                        if len(final) > min_len:
                            print(f"  [{service}] Генерация завершена ({len(final)} символов)")
                            return final

        except Exception as e:
            print(f"  [{service}] Ошибка: {e}")
            continue

    print(f"  [{service}] Таймаут! Берём что есть ({len(last_text)} символов)")
    return last_text if last_text else f"[ОШИБКА: {service} не ответил за {timeout}с]"


def save_results(analyses, final_result):
    """Save all results to files."""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    for service, text in analyses.items():
        fpath = f"{OUTPUT_DIR}/{timestamp}_{service}_analysis.txt"
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"  [SAVE] {fpath}")

    final_path = f"{OUTPUT_DIR}/{timestamp}_FINAL_RESULT.md"
    with open(final_path, "w", encoding="utf-8") as f:
        f.write("# Финальный анализ YouTube каналов\n\n")
        f.write(f"Дата: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n---\n\n")
        f.write(final_result)

    print(f"  [SAVE] {final_path}")
    return final_path


def main():
    print("=" * 60)
    print("  YT Competitor Analyzer — FULL AUTO")
    print("=" * 60)

    # Step 0: Choose profile
    print("\n[STEP 0] Выбор профиля AdsPower")
    profile_id = choose_profile()
    driver = connect_to_profile(profile_id)

    # Step 0.5: Verify AI logins
    print("\n[STEP 0.5] Проверка входа в AI-сервисы")
    login_status = ensure_logged_in(driver)

    not_logged = [s for s, ok in login_status.items() if not ok]
    if not_logged:
        print(f"\n[WARNING] Не залогинен в: {', '.join(not_logged)}")
        print("  Эти сервисы будут пропущены при анализе.")

    # Get input
    my_channel = input("\nСсылка на ТВОЙ канал: ").strip()
    if not my_channel:
        print("[ERROR] Нужна ссылка!")
        sys.exit(1)

    competitors = []
    print("Конкуренты (пустая строка — конец):")
    while True:
        ch = input(f"  Конкурент {len(competitors)+1}: ").strip()
        if not ch:
            break
        competitors.append(ch)

    if not competitors:
        print("[ERROR] Нужен хотя бы один конкурент!")
        sys.exit(1)

    try:
        # Step 1: YouTube screenshots
        print("\n[STEP 1] Скриншоты YouTube каналов...")
        screenshots = take_youtube_screenshots(driver, competitors, my_channel)

        all_images = []
        for label, shots in screenshots.items():
            all_images.extend(shots.values())
        print(f"\n[INFO] Скриншотов: {len(all_images)}")

        # Step 2: Send to AI services
        analyses = {}
        services = {
            "ChatGPT": ("chatgpt", _interact_chatgpt),
            "Gemini": ("gemini", _interact_gemini),
            "Claude": ("claude", _interact_claude),
        }

        step = 2
        for display_name, (key, func) in services.items():
            step += 1
            if login_status.get(display_name, False):
                print(f"\n[STEP {step}] Анализ через {display_name}...")
                analyses[key] = func(driver, all_images, ANALYSIS_PROMPT)
            else:
                print(f"\n[STEP {step}] {display_name} — пропущен (не залогинен)")

        # Print summaries
        for service, text in analyses.items():
            print(f"\n{'='*40}")
            print(f"  {service.upper()}")
            print(f"{'='*40}")
            print(text[:300] + "..." if len(text) > 300 else text)

        # Step 6: Final aggregation
        print(f"\n[STEP {step+1}] Финальная агрегация через Claude...")
        final_prompt = FINAL_PROMPT.format(
            chatgpt_analysis=analyses.get("chatgpt", "(не доступен)"),
            gemini_analysis=analyses.get("gemini", "(не доступен)"),
            claude_analysis=analyses.get("claude", "(не доступен)")
        )

        if login_status.get("Claude", False):
            final_result = _interact_claude(driver, [], final_prompt)
        else:
            # Fallback to any available service
            for key, func in [("chatgpt", _interact_chatgpt), ("gemini", _interact_gemini)]:
                if key in analyses:
                    final_result = func(driver, [], final_prompt)
                    break
            else:
                final_result = "Не удалось получить финальный анализ — нет доступных AI."

        # Save
        print(f"\n[STEP {step+2}] Сохранение...")
        final_path = save_results(analyses, final_result)

        print(f"\n{'='*60}")
        print("  ФИНАЛЬНЫЙ РЕЗУЛЬТАТ")
        print(f"{'='*60}")
        print(final_result)
        print(f"\n[DONE] Результаты: {final_path}")

    finally:
        print("\n[INFO] Готово. Браузер остаётся открытым.")


if __name__ == "__main__":
    main()
