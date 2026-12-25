"""
Manual mode — semi-automated version.
Screenshots are taken automatically, but AI interaction is manual.
Use this if the fully automated mode breaks (CSS selectors change often).
"""

import os
import sys
import time
from pathlib import Path
from datetime import datetime
from selenium.webdriver.common.by import By
from config import ANALYSIS_PROMPT, FINAL_PROMPT, OUTPUT_DIR, SCREENSHOTS_DIR
from adspower_utils import (
    choose_profile, connect_to_profile, ensure_logged_in,
    wait_for_youtube_page, wait_for_page_idle
)


def take_screenshots_auto(driver, my_channel, competitors):
    """Auto-take screenshots via Selenium with proper page load checks."""
    os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
    all_channels = [("my", my_channel)] + [(f"comp{i+1}", c) for i, c in enumerate(competitors)]
    paths = []

    # Save original size, set large viewport for 4-col grid + 3 rows
    original_size = driver.get_window_size()
    driver.set_window_size(1920, 1800)
    time.sleep(1)

    for label, url in all_channels:
        base = url.rstrip("/").split("/videos")[0]

        # Load /videos page first (defaults to Latest)
        videos_url = base + "/videos"
        print(f"  [{label}] Открываем: {videos_url}")
        driver.get(videos_url)
        wait_for_page_idle(driver)
        wait_for_youtube_page(driver, timeout=15)

        for tab in ["latest", "popular"]:
            print(f"  [{label}] {tab}")

            if tab == "popular":
                clicked = _click_yt_tab_manual(driver, tab)
                if not clicked:
                    print(f"    [!] Не удалось кликнуть Popular, пробуем URL")
                    driver.get(base + "/videos?view=0&sort=p")
                wait_for_page_idle(driver)
                wait_for_youtube_page(driver, timeout=10)

            _scroll_to_video_grid_manual(driver)

            fname = f"{SCREENSHOTS_DIR}/{label}_{tab}.png"
            driver.save_screenshot(fname)
            paths.append(fname)
            print(f"    -> OK: {fname}")

    # Restore
    driver.set_window_size(original_size["width"], original_size["height"])
    return paths


def _click_yt_tab_manual(driver, tab_name):
    """Click YouTube tab chip (Latest/Popular) by text."""
    tab_labels = {
        "latest": ["Latest", "Недавние", "Новые"],
        "popular": ["Popular", "Популярные"],
    }
    labels = tab_labels.get(tab_name, [tab_name])

    try:
        # Primary: exact YouTube chip structure
        chips = driver.find_elements(By.CSS_SELECTOR, "div.ytChipShapeChip")
        for chip in chips:
            txt = chip.text.strip()
            if any(lbl.lower() == txt.lower() for lbl in labels):
                driver.execute_script(
                    "arguments[0].scrollIntoView({block:'center'}); arguments[0].click();",
                    chip
                )
                print(f"    [OK] click: '{txt}'")
                time.sleep(3)
                return True

        # Fallback: older renderers
        chips2 = driver.find_elements(By.CSS_SELECTOR,
            "yt-chip-cloud-chip-renderer, yt-tab-shape"
        )
        for chip in chips2:
            txt = chip.text.strip()
            if any(lbl.lower() == txt.lower() for lbl in labels):
                driver.execute_script(
                    "arguments[0].scrollIntoView({block:'center'}); arguments[0].click();",
                    chip
                )
                print(f"    [OK] click: '{txt}'")
                time.sleep(3)
                return True

        all_chips = chips + chips2
        print(f"    [!] '{tab_name}' not found. Chips: {[c.text for c in all_chips[:8]]}")
        return False
    except Exception as e:
        print(f"    [!] {e}")
        return False


def _scroll_to_video_grid_manual(driver):
    """Scroll to show tab bar + trigger lazy-load."""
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
    driver.execute_script("window.scrollTo(0, window.scrollY + 1500);")
    time.sleep(1.5)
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


def main():
    print("=" * 60)
    print("  YT Competitor Analyzer — MANUAL MODE")
    print("  (скриншоты авто, AI вручную)")
    print("=" * 60)

    # Step 0: Choose AdsPower profile
    print("\n[STEP 0] Выбор профиля AdsPower")
    profile_id = choose_profile()
    driver = connect_to_profile(profile_id)

    # Step 0.5: Check AI logins
    print("\n[STEP 0.5] Проверка входа в AI-сервисы")
    login_status = ensure_logged_in(driver)

    # Get channel URLs
    my_channel = input("\nСсылка на ТВОЙ канал: ").strip()
    competitors = []
    print("Конкуренты (пустая строка — конец):")
    while True:
        ch = input(f"  Конкурент {len(competitors)+1}: ").strip()
        if not ch:
            break
        competitors.append(ch)

    if not my_channel or not competitors:
        print("[ERROR] Нужен свой канал и хотя бы 1 конкурент")
        sys.exit(1)

    # Step 1: Screenshots
    print("\n[STEP 1] Делаем скриншоты YouTube каналов...")
    paths = take_screenshots_auto(driver, my_channel, competitors)

    print(f"\n[INFO] Скриншоты ({len(paths)} шт):")
    abs_paths = [os.path.abspath(p) for p in paths]
    for p in abs_paths:
        print(f"  {p}")

    # Step 2: Show prompt and instructions
    print(f"\n{'='*60}")
    print("  ПРОМПТ ДЛЯ AI (скопируй и вставь вместе со скриншотами)")
    print(f"{'='*60}")
    print(ANALYSIS_PROMPT)

    # Copy prompt to clipboard
    try:
        import subprocess
        process = subprocess.Popen(['clip'], stdin=subprocess.PIPE)
        process.communicate(ANALYSIS_PROMPT.encode('utf-16-le'))
        print("\n[OK] Промпт скопирован в буфер обмена!")
    except Exception:
        pass

    # Show which services are available
    available = [name for name, ok in login_status.items() if ok]
    unavailable = [name for name, ok in login_status.items() if not ok]

    print(f"\n{'='*60}")
    print("  Теперь вручную отправь промпт + скриншоты в:")
    for s in available:
        print(f"    ✓ {s}")
    for s in unavailable:
        print(f"    ✗ {s} (не залогинен — пропускаем или залогинься)")
    print(f"{'='*60}")

    # Step 3: Collect analyses
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    analyses = {}

    for service in ["ChatGPT", "Gemini", "Claude"]:
        skip = input(f"\n[{service}] Вставить ответ? (Enter=да, s=пропустить): ").strip().lower()
        if skip == "s":
            print(f"  [{service}] Пропущен")
            continue

        print(f"  Вставь ответ от {service} (введи END на отдельной строке):")
        lines = []
        while True:
            line = input()
            if line.strip() == "END":
                break
            lines.append(line)
        text = "\n".join(lines)
        if text.strip():
            analyses[service.lower()] = text
            print(f"  [OK] {service}: {len(text)} символов")

    if len(analyses) < 2:
        print("[WARNING] Меньше 2 анализов — финальное сравнение будет менее полезным")

    # Step 4: Final aggregation prompt
    final_prompt = FINAL_PROMPT.format(
        chatgpt_analysis=analyses.get("chatgpt", "(не предоставлен)"),
        gemini_analysis=analyses.get("gemini", "(не предоставлен)"),
        claude_analysis=analyses.get("claude", "(не предоставлен)")
    )

    # Save final prompt to file
    final_prompt_path = f"{OUTPUT_DIR}/final_prompt.txt"
    with open(final_prompt_path, "w", encoding="utf-8") as f:
        f.write(final_prompt)

    # Copy to clipboard
    try:
        import subprocess
        process = subprocess.Popen(['clip'], stdin=subprocess.PIPE)
        process.communicate(final_prompt.encode('utf-16-le'))
        print(f"\n[OK] Финальный промпт скопирован в буфер! ({final_prompt_path})")
    except Exception:
        print(f"\n[SAVE] Финальный промпт: {final_prompt_path}")

    print("\n  Отправь этот промпт в Claude и вставь ответ:")
    print("  (введи END на отдельной строке)")
    lines = []
    while True:
        line = input()
        if line.strip() == "END":
            break
        lines.append(line)
    final_result = "\n".join(lines)

    # Save everything
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    for service, text in analyses.items():
        fpath = f"{OUTPUT_DIR}/{timestamp}_{service}.txt"
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(text)

    final_path = f"{OUTPUT_DIR}/{timestamp}_FINAL.md"
    with open(final_path, "w", encoding="utf-8") as f:
        f.write("# Финальный анализ\n\n")
        f.write(f"Дата: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n---\n\n")
        f.write(final_result)

    print(f"\n{'='*60}")
    print("  ФИНАЛЬНЫЙ РЕЗУЛЬТАТ")
    print(f"{'='*60}")
    print(final_result)
    print(f"\n[DONE] Всё сохранено в {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
