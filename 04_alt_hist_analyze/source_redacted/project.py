"""
Project management — each analysis run lives in its own folder.

Folder structure:
  projects/
    2026-03-16_MyChannel/
      project.json          <- main state file
      screenshots/
        my_latest.png
        my_popular.png
        comp1_latest.png
        ...
      results/
        chatgpt.txt
        claude.txt
        final.md
        thumbnail_prompts.json
      thumbnails/
        claude_1.jpg
        chatgpt_2.jpg
        ...

project.json stores the current stage and all data needed to resume.
"""

import os
import sys
import json
import shutil
import logging
from datetime import datetime

log = logging.getLogger(__name__)


def _long_path(p):
    """Return a Windows \\\\?\\ long-path version of *p* to avoid the 260-char limit."""
    if sys.platform == "win32":
        ap = os.path.abspath(p)
        if not ap.startswith("\\\\?\\"):
            ap = "\\\\?\\" + ap
        return ap
    return p

PROJECTS_DIR = "projects"

# Stages in order
STAGES = [
    "created",          # project created, nothing done yet
    "analysis_done",    # screenshots taken, LLM analyses done, ideas parsed
    "ideas_selected",   # user picked 1-3 ideas
    "titles_done",      # titles generated for current idea
    "title_selected",   # user picked a title for current idea
    "thumbnails_done",  # thumbnails generated for current idea
]


def create_project(my_channel="", competitors=None, project_name="", channels=None):
    """Create a new project folder. Returns project_dir path.

    Args:
        my_channel: YouTube channel URL (legacy) or channel name.
        competitors: list of competitor URLs/names.
        project_name: optional explicit project name (used instead of URL handle).
        channels: list of dicts [{type: "my"/"competitor", name: "...", index: N}]
    """
    if competitors is None:
        competitors = []
    if channels is None:
        channels = []
    os.makedirs(PROJECTS_DIR, exist_ok=True)

    # Name: date + handle/project_name
    if project_name:
        handle = "".join(c for c in project_name if c.isalnum() or c in " _-").strip()[:40]
    elif my_channel:
        handle = my_channel.rstrip("/").split("/")[-1].replace("@", "")
    else:
        handle = "project"
    ts = datetime.now().strftime("%Y-%m-%d_%H%M")
    name = f"{ts}_{handle}"
    project_dir = os.path.join(PROJECTS_DIR, name)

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
        # filled later:
        "analyses": {},
        "final_result": "",
        "ideas": [],
        "my_popular_path": "",
        "selected_ideas": [],
        "current_idea_index": 0,
        "title_variants": [],
        "chosen_title": "",
        "generated_thumbnails": [],
    }
    _save_state(project_dir, state)
    return project_dir


def list_projects():
    """List all projects sorted by newest first. Returns [(handle, path, stage, created_at)]."""
    if not os.path.exists(PROJECTS_DIR):
        return []
    result = []
    for name in sorted(os.listdir(PROJECTS_DIR), reverse=True):
        path = os.path.join(PROJECTS_DIR, name)
        if os.path.isdir(path):
            state = load_state(path)
            if state:
                stage = state.get("stage", "?")
                pname = state.get("project_name", "")
                channel = state.get("my_channel", "")
                handle = pname if pname else (channel.rstrip("/").split("/")[-1] if channel else name)
                created = state.get("created_at", "")[:16].replace("T", " ")
                result.append((handle, path, stage, created))
    return result


def delete_project(project_dir):
    """Delete a project folder completely."""
    import shutil
    if os.path.exists(project_dir):
        shutil.rmtree(project_dir, ignore_errors=True)


def load_state(project_dir):
    """Load project.json. Returns dict or None."""
    fp = os.path.join(project_dir, "project.json")
    if not os.path.exists(fp):
        return None
    try:
        with open(fp, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def save_state(project_dir, updates):
    """Merge updates into project.json."""
    state = load_state(project_dir) or {}
    state.update(updates)
    _save_state(project_dir, state)
    return state


def _save_state(project_dir, state):
    fp = os.path.join(project_dir, "project.json")
    tmp = fp + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, fp)


def detect_stage(project_dir):
    """Detect the actual stage by checking both project.json AND files on disk."""
    state = load_state(project_dir) or {}

    # Check from latest stage backward — trust state first
    if state.get("generated_thumbnails"):
        return "thumbnails_done"
    if state.get("chosen_title"):
        return "title_selected"
    if state.get("title_variants"):
        return "titles_done"
    if state.get("selected_ideas"):
        return "ideas_selected"
    if state.get("ideas"):
        return "analysis_done"

    # State might be stale — check files on disk
    res_dir = os.path.join(project_dir, "results")
    if os.path.exists(res_dir):
        # If final.md exists, analysis was done but state wasn't saved
        if os.path.exists(os.path.join(res_dir, "final.md")):
            return "analysis_done"

    thumb_dir = os.path.join(project_dir, "thumbnails")
    if os.path.exists(thumb_dir) and any(f.endswith(".jpg") for f in os.listdir(thumb_dir)):
        return "thumbnails_done"

    return "created"


def rebuild_state_from_files(project_dir):
    """Try to reconstruct state from files when project.json is incomplete."""
    state = load_state(project_dir) or {}

    # Rebuild analyses from text files
    res_dir = os.path.join(project_dir, "results")
    if not state.get("analyses") and os.path.exists(res_dir):
        analyses = {}
        for svc in ("chatgpt", "claude"):
            fp = os.path.join(res_dir, f"{svc}.txt")
            if os.path.exists(fp):
                with open(fp, "r", encoding="utf-8") as f:
                    analyses[svc] = f.read()
        if analyses:
            state["analyses"] = analyses

    # Rebuild final_result
    if not state.get("final_result"):
        final_path = os.path.join(res_dir, "final.md") if os.path.exists(res_dir) else ""
        if final_path and os.path.exists(final_path):
            with open(final_path, "r", encoding="utf-8") as f:
                state["final_result"] = f.read()

    # Rebuild ideas from final_result
    if not state.get("ideas") and state.get("final_result"):
        # Import here to avoid circular
        from core import parse_ideas
        state["ideas"] = parse_ideas(state["final_result"])

    # Rebuild my_popular_path
    if not state.get("my_popular_path"):
        ss_dir = os.path.join(project_dir, "screenshots")
        pop = os.path.join(ss_dir, "my_popular.png")
        if os.path.exists(pop):
            state["my_popular_path"] = pop

    # Rebuild generated thumbnails
    if not state.get("generated_thumbnails"):
        thumb_dir = os.path.join(project_dir, "thumbnails")
        if os.path.exists(thumb_dir):
            thumbs = []
            for fname in sorted(os.listdir(thumb_dir)):
                if fname.endswith(".jpg"):
                    parts = fname.replace(".jpg", "").split("_")
                    svc = parts[0] if parts else "unknown"
                    idx = int(parts[1]) - 1 if len(parts) > 1 and parts[1].isdigit() else 0
                    thumbs.append({
                        "service": svc, "index": idx,
                        "prompt": "", "text_line1": "", "text_line2": "",
                        "image_path": os.path.join(thumb_dir, fname)
                    })
            if thumbs:
                state["generated_thumbnails"] = thumbs

    # Update stage
    state["stage"] = detect_stage(project_dir)

    _save_state(project_dir, state)
    return state


def get_past_selected_ideas(exclude_project_dir=None, language=None):
    """Collect already-used idea titles from projects, freshest LAST.

    Returns a list of title strings (TITLE_RU or TITLE) — both archived ideas
    from completed cycles and the currently selected ones.

    language: if given, only projects of that language are counted. Each channel
    has its own language, so a Spanish title is no protection against repeating
    a Russian video — mixing them is what let «УРАЛ — Не Горы, А Рудник» be
    regenerated 10 days after it went live (2026-07-20).

    Order: projects are sorted by how recently they were touched (mtime of
    project.json), NOT by folder name. Folder names start with the CREATION
    date, so the alphabetical order put the oldest-created project first even
    if it is the one being worked on today — and the caller's "last N" tail
    then came from a project nobody had opened in months.
    """
    if not os.path.exists(PROJECTS_DIR):
        return []

    exclude = os.path.normpath(exclude_project_dir) if exclude_project_dir else None
    buckets = []  # (mtime, titles)

    for name in sorted(os.listdir(PROJECTS_DIR)):
        path = os.path.join(PROJECTS_DIR, name)
        if not os.path.isdir(path):
            continue
        state = load_state(path)
        if not state:
            continue

        if language and state.get("language") and state.get("language") != language:
            continue

        titles = []
        # Archived ideas (past cycles) + the ideas in production right now.
        # The current project's active ideas are included too: they are the
        # freshest thing on the channel, so repeating them is the worst case.
        for key in ("archived_ideas", "selected_ideas"):
            for idea in state.get(key, []):
                t = idea.get("title_ru") or idea.get("title") or ""
                if t:
                    titles.append(t)
        if not titles:
            continue

        try:
            mtime = os.path.getmtime(os.path.join(path, "project.json"))
        except OSError:
            mtime = 0
        # The project being worked on right now always sorts last.
        if exclude and os.path.normpath(path) == exclude:
            mtime = float("inf")
        buckets.append((mtime, titles))

    buckets.sort(key=lambda b: b[0])
    result = []
    for _, titles in buckets:
        result.extend(titles)
    return result


def archive_and_reset(project_dir):
    """Archive current selected ideas and reset project for a new idea cycle.

    Moves selected_ideas into archived_ideas list, clears working state,
    deletes result files so rebuild_state_from_files won't restore old data,
    and resets stage to 'created' so a new analysis can be run.
    """
    state = load_state(project_dir) or {}

    # Accumulate archived ideas
    archived = state.get("archived_ideas", [])
    current_selected = state.get("selected_ideas", [])
    if current_selected:
        archived.extend(current_selected)

    # Clear working state
    updates = {
        "archived_ideas": archived,
        "stage": "created",
        "analyses": {},
        "aggregation": "",
        "final_result": "",
        "ideas": [],
        "selected_ideas": [],
        "current_idea_index": 0,
        "title_variants": [],
        "chosen_title": "",
        "generated_thumbnails": [],
        "ideas_data": {},
    }
    save_state(project_dir, updates)

    # Move all work files into archive folder
    archive_name = f"archive_{datetime.now().strftime('%Y-%m-%d_%H%M')}"
    archive_dir = os.path.join(project_dir, archive_name)
    os.makedirs(_long_path(archive_dir), exist_ok=True)

    def _safe_move(src, dst):
        """Move src→dst using long-path prefixes on Windows."""
        try:
            shutil.move(_long_path(src), _long_path(dst))
            return True
        except Exception as exc:
            log.warning("archive_and_reset: failed to move %s -> %s: %s", src, dst, exc)
            return False

    # Move results
    res_dir = os.path.join(project_dir, "results")
    if os.path.exists(res_dir) and os.listdir(res_dir):
        if _safe_move(res_dir, os.path.join(archive_dir, "results")):
            os.makedirs(_long_path(res_dir), exist_ok=True)

    # Move screenshots
    ss_dir = os.path.join(project_dir, "screenshots")
    if os.path.exists(ss_dir) and any(f.endswith(".png") for f in os.listdir(ss_dir)):
        if _safe_move(ss_dir, os.path.join(archive_dir, "screenshots")):
            os.makedirs(_long_path(ss_dir), exist_ok=True)

    # Move video folders (video_1_..., video_2_..., etc.)
    for name in os.listdir(project_dir):
        if name.startswith("video_") and os.path.isdir(os.path.join(project_dir, name)):
            _safe_move(os.path.join(project_dir, name), os.path.join(archive_dir, name))

    # Move thumbnails folder
    thumb_dir = os.path.join(project_dir, "thumbnails")
    if os.path.exists(thumb_dir) and os.listdir(thumb_dir):
        if _safe_move(thumb_dir, os.path.join(archive_dir, "thumbnails")):
            os.makedirs(_long_path(thumb_dir), exist_ok=True)

    # Move final delivery folders (named after idea titles)
    for name in os.listdir(project_dir):
        full = os.path.join(project_dir, name)
        if os.path.isdir(full) and name not in ("results", "screenshots", "thumbnails", archive_name) and not name.startswith("archive_"):
            _safe_move(full, os.path.join(archive_dir, name))

    return len(current_selected)


def stage_label(stage):
    """Human-readable stage name."""
    labels = {
        "created": "Создан",
        "analysis_done": "Анализ готов — выбор идей",
        "ideas_selected": "Идеи выбраны",
        "titles_done": "Названия готовы — выбор",
        "title_selected": "Название выбрано",
        "thumbnails_done": "Превью готовы",
    }
    return labels.get(stage, stage)
