"""
Research module via Anthropic API (Haiku model).
Standalone script for testing cost/quality. Not connected to main GUI.

Usage:
    python research_api.py "Тема для исследования"
    python research_api.py "Подводные кабели 19 века" --titles "Название 1" "Название 2"
"""

import sys
import os
import io
import time
import argparse
from datetime import datetime

# Fix Windows console encoding for Cyrillic
if sys.platform == "win32":
    os.system("chcp 65001 >nul 2>&1")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    elif sys.stdout.encoding != "utf-8":
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# ── API Config ──
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
MODEL = "claude-haiku-4-5-20251001"
MAX_TOKENS = 16000

# ── Research prompt (imported from main module) ──
from research import RESEARCH_PROMPT


def run_research_api(topic, titles=None):
    """
    Run research via Anthropic API with Haiku model.
    Prints detailed log to console.
    """
    import anthropic

    if not ANTHROPIC_API_KEY:
        print("\n  ✗ передай ANTHROPIC_API_KEY через окружение")
        return None

    titles_list = "\n".join(f"- {t}" for t in (titles or []))
    prompt = RESEARCH_PROMPT.format(
        idea_title=topic,
        idea_description="",
        titles_list=titles_list,
    )

    # ── Header ──
    print()
    print("=" * 60)
    print("  RESEARCH VIA API (Haiku)")
    print("=" * 60)
    print(f"  Тема:      {topic}")
    print(f"  Модель:    {MODEL}")
    print(f"  Max tokens: {MAX_TOKENS:,}")
    print(f"  Промпт:    {len(prompt):,} символов / {len(prompt.split()):,} слов")
    if titles:
        print(f"  Названия:  {len(titles)}")
        for t in titles:
            print(f"    - {t}")
    print("=" * 60)
    print()

    # ── API Call with streaming ──
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    print("  ⏳ Отправляем запрос...")
    start_time = time.time()
    last_log = start_time

    full_text = ""
    input_tokens = 0
    output_tokens = 0

    try:
        with client.messages.stream(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            messages=[{"role": "user", "content": prompt}],
        ) as stream:
            for event in stream:
                if hasattr(event, 'type'):
                    if event.type == 'content_block_delta':
                        delta = event.delta
                        if hasattr(delta, 'text'):
                            full_text += delta.text

                            # Log progress every 5 seconds
                            now = time.time()
                            if now - last_log >= 5:
                                elapsed = int(now - start_time)
                                words = len(full_text.split())
                                chars = len(full_text)
                                snippet = full_text.split('\n')[-1][:50] if full_text else ""
                                print(f"  [{elapsed:>3}s] {words:>5} слов | {chars:>6} ch | {snippet}...")
                                last_log = now

            # Get final message for usage
            final = stream.get_final_message()
            if final and final.usage:
                input_tokens = final.usage.input_tokens
                output_tokens = final.usage.output_tokens

    except anthropic.APIError as e:
        print(f"\n  ✗ API ошибка: {e}")
        return None
    except Exception as e:
        print(f"\n  ✗ Ошибка: {e}")
        return None

    elapsed = time.time() - start_time
    words = len(full_text.split())
    chars = len(full_text)
    sections = full_text.count('\n## ')

    # ── Cost calculation ──
    # Haiku 4.5: $0.80/1M input, $4.00/1M output
    input_cost = (input_tokens / 1_000_000) * 0.80
    output_cost = (output_tokens / 1_000_000) * 4.00
    total_cost = input_cost + output_cost

    # ── Report ──
    print()
    print("=" * 60)
    print("  РЕЗУЛЬТАТ")
    print("=" * 60)
    print(f"  Время:         {int(elapsed)}с ({elapsed/60:.1f} мин)")
    print(f"  Слов:          {words:,}")
    print(f"  Символов:      {chars:,}")
    print(f"  Разделов (##): {sections}")
    print()
    print("  ── ТОКЕНЫ И СТОИМОСТЬ ──")
    print(f"  Input tokens:  {input_tokens:,}")
    print(f"  Output tokens: {output_tokens:,}")
    print(f"  Total tokens:  {input_tokens + output_tokens:,}")
    print(f"  Input cost:    ${input_cost:.4f}")
    print(f"  Output cost:   ${output_cost:.4f}")
    print(f"  ИТОГО:         ${total_cost:.4f}")
    print()

    # ── Validation ──
    print("  ── ВАЛИДАЦИЯ ──")
    issues = []
    if words < 2000:
        issues.append(f"Мало слов: {words} (нужно 2000+)")
    if sections < 5:
        issues.append(f"Мало разделов: {sections}")
    if words > 500 and not issues:
        print(f"  ✓ НОРМА ({words} слов, {sections} разделов)")
    for iss in issues:
        print(f"  ✗ {iss}")

    print("=" * 60)

    # ── Save to file ──
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_topic = "".join(c for c in topic if c.isalnum() or c in " _-")[:40].strip()
    filename = f"research_api_{timestamp}_{safe_topic}.md"

    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"# Исследование: {topic}\n\n")
        f.write(f"**Модель:** {MODEL}\n")
        f.write(f"**Дата:** {datetime.now():%Y-%m-%d %H:%M}\n")
        f.write(f"**Токены:** {input_tokens:,} in + {output_tokens:,} out = {input_tokens+output_tokens:,}\n")
        f.write(f"**Стоимость:** ${total_cost:.4f}\n")
        f.write(f"**Время:** {int(elapsed)}с\n\n---\n\n")
        f.write(full_text)

    print(f"\n  Сохранено: {filename}")
    print(f"  Первые 200 символов:\n")
    print(f"  {full_text[:200]}...")
    print()

    return {
        "text": full_text,
        "words": words,
        "chars": chars,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost": total_cost,
        "elapsed": elapsed,
        "filename": filename,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Research via Anthropic API (Haiku)")
    parser.add_argument("topic", help="Тема для исследования")
    parser.add_argument("--titles", nargs="*", help="Названия видео для контекста")
    args = parser.parse_args()

    result = run_research_api(args.topic, args.titles)

    if result:
        print(f"\n  Готово! ${result['cost']:.4f} за {result['words']:,} слов")
