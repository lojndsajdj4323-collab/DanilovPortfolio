"""
Human-like browser interaction — random delays, mouse movements, realistic scrolling.
Wraps Selenium actions to look natural to bot detection.
"""

import time
import random
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By


def random_delay(min_s=0.3, max_s=1.5):
    """Random human-like pause."""
    time.sleep(random.uniform(min_s, max_s))


def human_delay(action="default"):
    """Context-aware delays mimicking human behavior."""
    delays = {
        "before_click": (0.2, 0.8),
        "after_click": (0.3, 1.0),
        "before_type": (0.5, 1.5),
        "after_type": (0.3, 0.8),
        "before_scroll": (0.2, 0.6),
        "after_scroll": (0.5, 1.5),
        "page_load": (1.5, 3.5),
        "between_actions": (0.5, 2.0),
        "reading": (1.0, 3.0),
        "before_send": (0.5, 1.5),
    }
    lo, hi = delays.get(action, (0.3, 1.0))
    time.sleep(random.uniform(lo, hi))


def human_click(driver, element):
    """Click with mouse movement to the element (not instant teleport)."""
    try:
        human_delay("before_click")
        # Move to element with slight random offset
        actions = ActionChains(driver)
        x_off = random.randint(-3, 3)
        y_off = random.randint(-3, 3)
        actions.move_to_element_with_offset(element, x_off, y_off)
        actions.pause(random.uniform(0.05, 0.15))
        actions.click()
        actions.perform()
        human_delay("after_click")
    except Exception:
        # Fallback to regular click
        element.click()
        human_delay("after_click")


def human_scroll(driver, pixels, steps=None):
    """Smooth scroll in small increments like a human."""
    if steps is None:
        steps = random.randint(3, 7)

    step_size = pixels // steps
    for i in range(steps):
        jitter = random.randint(-20, 20)
        driver.execute_script(f"window.scrollBy(0, {step_size + jitter});")
        time.sleep(random.uniform(0.05, 0.2))

    human_delay("after_scroll")


def human_scroll_to_element(driver, element):
    """Scroll to element smoothly."""
    human_delay("before_scroll")
    driver.execute_script("""
        arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});
    """, element)
    human_delay("after_scroll")


def human_navigate(driver, url):
    """Navigate to URL with realistic timing."""
    human_delay("between_actions")
    driver.get(url)
    human_delay("page_load")


def human_move_random(driver):
    """Move mouse to a random spot on the page (idle movement)."""
    try:
        x = random.randint(100, 800)
        y = random.randint(100, 500)
        body = driver.find_element(By.TAG_NAME, "body")
        actions = ActionChains(driver)
        actions.move_to_element_with_offset(body, x - 400, y - 250)
        actions.pause(random.uniform(0.1, 0.3))
        actions.perform()
    except Exception:
        pass
