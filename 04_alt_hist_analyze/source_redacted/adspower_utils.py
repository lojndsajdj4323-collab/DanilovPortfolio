"""
AdsPower connection utilities.
"""

import sys
import os
import time
import requests
import psutil
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from config import ADSPOWER_API, ADSPOWER_API_KEY, PAGE_LOAD_TIMEOUT


def _find_open_profiles():
    """Найти УЖЕ ОТКРЫТЫЕ профили AdsPower напрямую, без API.
    Сканирует запущенные процессы браузера (SunBrowser), достаёт папку профиля,
    читает порт отладки из файла DevToolsActivePort и путь к родному chromedriver.
    Возвращает: {profile_id: {"port", "udd", "driver", "name"}}.
    """
    out = {}
    for p in psutil.process_iter(["name", "cmdline", "exe"]):
        try:
            cmd = p.info.get("cmdline") or []
            udd = None
            for a in cmd:
                if a.startswith("--user-data-dir="):
                    udd = a.split("=", 1)[1]
                    break
            if not udd:
                continue
            portfile = os.path.join(udd, "DevToolsActivePort")
            if not os.path.exists(portfile):
                continue
            try:
                port = int(open(portfile).read().splitlines()[0].strip())
            except Exception:
                continue
            folder = os.path.basename(udd.rstrip("\\/"))   # напр. k1ao3t50_h27nj9w
            pid_ = folder.split("_")[0]                     # profile_id = k1ao3t50
            exe = p.info.get("exe") or ""
            drv = ""
            if exe:
                cand = os.path.join(os.path.dirname(exe), "chromedriver.exe")
                if os.path.exists(cand):
                    drv = cand
            out[pid_] = {"port": port, "udd": udd, "driver": drv, "name": folder}
        except Exception:
            continue
    return out


def list_profiles():
    """Список ОТКРЫТЫХ профилей (без API AdsPower — обход платной подписки).
    Профиль должен быть открыт в AdsPower вручную."""
    profs = _find_open_profiles()
    if not profs:
        raise RuntimeError(
            "Нет открытых профилей. Открой нужный профиль в AdsPower вручную "
            "(окно браузера должно быть открыто), затем обнови список.")
    return [{"user_id": pid, "name": f"{pid} (открыт)"} for pid in profs]


def connect_to_profile(profile_id):
    """Подключиться к УЖЕ ОТКРЫТОМУ профилю по порту отладки (без API). Возвращает driver."""
    profs = _find_open_profiles()
    if not profs:
        raise RuntimeError(
            "Профиль не открыт. Открой его в AdsPower вручную и повтори.")

    info = profs.get(profile_id)
    if info is None:
        if len(profs) == 1:
            info = next(iter(profs.values()))   # открыт ровно один — берём его
        else:
            raise RuntimeError(
                f"Профиль {profile_id} не найден среди открытых. "
                f"Сейчас открыты: {', '.join(profs)}. Открой нужный в AdsPower.")

    options = Options()
    options.debugger_address = f"127.0.0.1:{info['port']}"

    if info["driver"]:
        driver = webdriver.Chrome(service=Service(executable_path=info["driver"]), options=options)
    else:
        driver = webdriver.Chrome(options=options)

    driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT)
    return driver


def wait_for_youtube_page(driver, timeout=15):
    """Wait until YouTube page is loaded (videos grid visible)."""
    try:
        WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((
                By.CSS_SELECTOR,
                "ytd-rich-item-renderer, "
                "ytd-grid-video-renderer, "
                "ytd-video-renderer, "
                "#contents ytd-rich-grid-row"
            ))
        )
        return True
    except TimeoutException:
        try:
            driver.find_element(By.CSS_SELECTOR, "#channel-header, ytd-channel-name")
            return True
        except Exception:
            pass
        return False


def wait_for_page_idle(driver, max_wait=10):
    """Wait for DOM to settle."""
    for _ in range(max_wait):
        if driver.execute_script("return document.readyState") == "complete":
            break
        time.sleep(1)

    try:
        WebDriverWait(driver, 5).until_not(
            EC.presence_of_element_located((
                By.CSS_SELECTOR, "tp-yt-paper-spinner, yt-page-navigation-progress"
            ))
        )
    except TimeoutException:
        pass

    # Let SPA navigation finish initializing after DOM settles
    time.sleep(0.5)
