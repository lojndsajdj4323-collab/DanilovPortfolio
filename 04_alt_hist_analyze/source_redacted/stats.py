"""
Statistics & validation module.
Tracks metrics at every pipeline stage, validates quality, generates reports.
"""

import os
import re

# ── Thresholds ──
MIN_RESEARCH_WORDS = 2000
MIN_SCRIPT_WORDS = 3500
MAX_SCRIPT_WORDS = 7000
TARGET_SCRIPT_WORDS = (4000, 6000)
MIN_TITLE_LENGTH = 15
MAX_TITLE_LENGTH = 100


def count_words(text):
    return len(text.split()) if text else 0


def count_chars(text):
    return len(text) if text else 0


def validate_research(text, log=print):
    """Validate research quality. Returns (ok, report_dict)."""
    words = count_words(text)
    chars = count_chars(text)
    sections = len(re.findall(r'^#{1,3}\s', text, re.MULTILINE))
    sources = len(re.findall(r'http[s]?://', text))

    report = {
        "words": words,
        "chars": chars,
        "sections": sections,
        "sources": sources,
    }

    ok = True
    issues = []

    if words < MIN_RESEARCH_WORDS:
        issues.append(f"Слишком короткий: {words} слов (мин. {MIN_RESEARCH_WORDS})")
        ok = False

    if sections < 3:
        issues.append(f"Мало разделов: {sections} (ожидается 5+)")

    report["ok"] = ok
    report["issues"] = issues
    return ok, report


def validate_script(text, log=print):
    """Validate script quality. Returns (ok, report_dict)."""
    words = count_words(text)
    chars = count_chars(text)
    # Count chapters by --- separators (flexible: ---, ----, with/without spaces, \r\n)
    separators = re.findall(r'(?:^|\n)\s*-{3,}\s*(?:\n|$)', text)
    chapters = len(separators) + 1  # N separators = N+1 chapters
    sentences = len(re.findall(r'[.!?]+', text))

    report = {
        "words": words,
        "chars": chars,
        "chapters": chapters,
        "sentences": sentences,
        "words_per_chapter": words // max(1, chapters),
    }

    ok = True
    issues = []

    if words < MIN_SCRIPT_WORDS:
        issues.append(f"Слишком короткий: {words} слов (мин. {MIN_SCRIPT_WORDS})")
        ok = False
    elif words > MAX_SCRIPT_WORDS:
        issues.append(f"Слишком длинный: {words} слов (макс. {MAX_SCRIPT_WORDS})")

    if not (TARGET_SCRIPT_WORDS[0] <= words <= TARGET_SCRIPT_WORDS[1]):
        issues.append(f"Вне целевого диапазона: {words} (цель: {TARGET_SCRIPT_WORDS[0]}-{TARGET_SCRIPT_WORDS[1]})")

    if chapters < 3:
        issues.append(f"Мало глав: {chapters} (нужно 5+)")

    report["ok"] = ok
    report["issues"] = issues
    report["in_target"] = TARGET_SCRIPT_WORDS[0] <= words <= TARGET_SCRIPT_WORDS[1]
    return ok, report


def validate_titles(titles):
    """Validate title quality. Returns (ok, report_dict)."""
    report = {"titles": []}
    ok = True

    for t in titles:
        tlen = len(t)
        issues = []
        if tlen < MIN_TITLE_LENGTH:
            issues.append("слишком короткое")
        if tlen > MAX_TITLE_LENGTH:
            issues.append("слишком длинное")
        tok = len(issues) == 0
        if not tok:
            ok = False
        report["titles"].append({"title": t, "chars": tlen, "ok": tok, "issues": issues})

    report["ok"] = ok
    report["count"] = len(titles)
    return ok, report


def format_report_titles(chosen_titles, log=print):
    """Log a beautiful report for titles stage."""
    ok, report = validate_titles(chosen_titles)
    log("", None)
    log("╔══════════════════════════════════════════════╗", None)
    log("║           ОТЧЁТ: НАЗВАНИЯ                   ║", None)
    log("╠══════════════════════════════════════════════╣", None)
    log(f"║  Количество:  {report['count']}", None)
    for tr in report["titles"]:
        status = "✓" if tr["ok"] else "✗"
        log(f"║  {status} [{tr['chars']} ch] {tr['title'][:45]}", None)
        for iss in tr["issues"]:
            log(f"║     ⚠ {iss}", None)
    log("╚══════════════════════════════════════════════╝", None)
    return ok, report


def format_report_research(text, log=print):
    """Log a beautiful report for research stage."""
    ok, report = validate_research(text)
    log("", None)
    log("╔══════════════════════════════════════════════╗", None)
    log("║           ОТЧЁТ: ИССЛЕДОВАНИЕ               ║", None)
    log("╠══════════════════════════════════════════════╣", None)
    log(f"║  Слов:       {report['words']:,}", None)
    log(f"║  Символов:   {report['chars']:,}", None)
    log(f"║  Разделов:   {report['sections']}", None)
    log(f"║  Ссылок:     {report['sources']}", None)
    status = "✓ НОРМА" if ok else "✗ ПРОБЛЕМА"
    log(f"║  Статус:     {status}", None)
    for iss in report["issues"]:
        log(f"║  ⚠ {iss}", None)
    log("╚══════════════════════════════════════════════╝", None)
    return ok, report


def format_report_script(draft, review, final, log=print):
    """Log a beautiful report for script stage."""
    log("", None)
    log("╔══════════════════════════════════════════════╗", None)
    log("║           ОТЧЁТ: СЦЕНАРИЙ                   ║", None)
    log("╠══════════════════════════════════════════════╣", None)

    if draft:
        dw = count_words(draft)
        log(f"║  Черновик:   {dw:,} слов / {count_chars(draft):,} ch", None)

    if review:
        rw = count_words(review)
        log(f"║  Рецензия:   {rw:,} слов / {count_chars(review):,} ch", None)

    ok = True
    if final:
        ok, report = validate_script(final)
        fw = report["words"]
        bar_len = 30
        bar_pos = min(bar_len, max(0, int((fw - 2000) / (8000 - 2000) * bar_len)))
        bar = "█" * bar_pos + "░" * (bar_len - bar_pos)
        target_mark = "  ← В ЦЕЛИ" if report["in_target"] else ""

        log(f"║  ┌────────────────────────────────┐", None)
        log(f"║  │ ФИНАЛ: {fw:,} слов{target_mark}", None)
        log(f"║  │ [{bar}]", None)
        log(f"║  │ 2K        4K    6K        8K", None)
        log(f"║  └────────────────────────────────┘", None)
        log(f"║  Символов:   {report['chars']:,}", None)
        log(f"║  Глав:       {report['chapters']}", None)
        log(f"║  Предложений:{report['sentences']}", None)
        log(f"║  Слов/глава: ~{report['words_per_chapter']}", None)

        status = "✓ НОРМА" if ok else "✗ ПРОБЛЕМА"
        log(f"║  Статус:     {status}", None)
        for iss in report["issues"]:
            log(f"║  ⚠ {iss}", None)

    log("╚══════════════════════════════════════════════╝", None)
    return ok


def format_report_video(chapters_data, log=print):
    """Log a beautiful report for video production stage."""
    total_audio = 0
    total_bits = 0
    total_images = 0
    total_words = 0

    log("", None)
    log("╔══════════════════════════════════════════════╗", None)
    log("║           ОТЧЁТ: ВИДЕО                      ║", None)
    log("╠══════════════════════════════════════════════╣", None)

    for i, ch in enumerate(chapters_data):
        name = ch.get("name", f"Глава {i+1}")
        audio = ch.get("audio_dur", 0)
        bits = len(ch.get("bits", []))
        words = ch.get("word_count", 0)
        images = ch.get("images_done", 0)

        total_audio += audio
        total_bits += bits
        total_images += images
        total_words += words

        status = "✓" if images == bits and bits > 0 else "✗"
        log(f"║  {status} Гл.{i+1}: {audio:.0f}с | {bits} битов | {images} img | {words} слов", None)

    mins = total_audio / 60
    log(f"║  ──────────────────────────────────────", None)
    log(f"║  Аудио:      {total_audio:.0f}с ({mins:.1f} мин)", None)
    log(f"║  Битов:      {total_bits}", None)
    log(f"║  Картинок:   {total_images}", None)
    log(f"║  Слов:       {total_words:,}", None)

    all_ok = total_images == total_bits and total_bits > 0
    status = "✓ ВСЁ СОЗДАНО" if all_ok else f"✗ НЕ ХВАТАЕТ {total_bits - total_images} КАРТИНОК"
    log(f"║  Статус:     {status}", None)
    log("╚══════════════════════════════════════════════╝", None)
    return all_ok


def format_report_idea_summary(idea, log=print):
    """Full summary report for an idea across all stages."""
    title = idea.get("title", "?")
    desc = idea.get("description", "")
    chosen_titles = idea.get("_chosen_titles", [])
    research = idea.get("_research_text", "")
    script_final = idea.get("_script_final", "")

    log("", None)
    log("╔══════════════════════════════════════════════════════╗", None)
    log(f"║  СВОДКА: {title[:45]}", None)
    log("╠══════════════════════════════════════════════════════╣", None)

    # Idea
    log(f"║  Идея:       {count_chars(title)} ch / {count_words(title)} слов", None)
    log(f"║  Описание:   {count_chars(desc)} ch", None)

    # Titles
    if chosen_titles:
        log(f"║  Названия:   {len(chosen_titles)} шт", None)
        for t in chosen_titles:
            log(f"║    [{len(t)} ch] {t[:50]}", None)

    # Research
    if research:
        rw = count_words(research)
        log(f"║  Ресёрч:     {rw:,} слов / {count_chars(research):,} ch", None)

    # Script
    if script_final:
        sw = count_words(script_final)
        in_target = TARGET_SCRIPT_WORDS[0] <= sw <= TARGET_SCRIPT_WORDS[1]
        mark = "✓" if in_target else "⚠"
        log(f"║  Сценарий:   {sw:,} слов {mark}", None)

    # Steps done
    steps_done = []
    for key in ["_step_done_titles", "_step_done_thumbs", "_step_done_research", "_step_done_script", "_step_done_video"]:
        if idea.get(key):
            steps_done.append(key.replace("_step_done_", ""))
    log(f"║  Этапы:      {' → '.join(steps_done) if steps_done else 'нет'}", None)

    log("╚══════════════════════════════════════════════════════╝", None)
