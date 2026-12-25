"""
Sound notification system.
Put .mp3 or .wav files in the sounds/ folder and map them here.
If a file doesn't exist — the sound is silently skipped.
"""

import os
import threading

SOUNDS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")

# ══════════════════════════════════════════
# Sound event mapping — edit paths as needed
# ══════════════════════════════════════════

SOUND_EVENTS = {
    # Claude / LLM states
    "claude_done":       "claude-done.mp3",       # Claude finished generating (Download appeared)
    "claude_continue":   "claude_continue.mp3",    # Continue button appeared — needs manual click
    "claude_retry":      "claude_retry.mp3",       # Retry/error button appeared — needs manual click
    "llm_response":      "llm_response.mp3",       # Any LLM finished responding

    # Pipeline steps
    "analysis_done":     "analysis_done.mp3",      # Analysis complete, ideas ready
    "ideas_ready":       "ideas_ready.mp3",        # Ideas parsed and shown
    "thumbs_done":       "thumbs_done.mp3",        # Thumbnails generated
    "draft_ready":       "draft_ready.mp3",        # Script draft downloaded and saved
    "review_ready":      "review_ready.mp3",       # GPT review received
    "script_done":       "script_done.mp3",        # Final script ready
    "research_done":     "research_done.mp3",      # Research complete

    # Errors / attention needed
    "error":             "error.mp3",              # Something went wrong
    "attention":         "attention.mp3",          # User action needed
    "file_detected":     "file_detected.mp3",      # New file found in Downloads

    # General
    "success":           "success.mp3",            # Generic success
    "pipeline_done":     "pipeline_done.mp3",      # Entire pipeline finished
}

# Lazy-init pygame mixer (shared across threads)
_mixer_ready = False
_mixer_lock = threading.Lock()


def _ensure_mixer():
    """Initialize pygame mixer once."""
    global _mixer_ready
    if _mixer_ready:
        return True
    with _mixer_lock:
        if _mixer_ready:
            return True
        try:
            import pygame
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=1024)
            _mixer_ready = True
            return True
        except Exception:
            return False


def play_sound(event_name):
    """Play a sound for the given event. Non-blocking. Silent if file missing."""
    filename = SOUND_EVENTS.get(event_name, "")
    if not filename:
        return
    filepath = os.path.join(SOUNDS_DIR, filename)
    if not os.path.exists(filepath):
        return
    threading.Thread(target=_play_file, args=(filepath,), daemon=True).start()


def _play_file(filepath):
    """Play .mp3 or .wav file."""
    ext = os.path.splitext(filepath)[1].lower()

    # For .wav on Windows — use winsound (fast, no deps)
    if ext == ".wav":
        try:
            import winsound
            winsound.PlaySound(filepath, winsound.SND_FILENAME)
            return
        except Exception:
            pass

    # For .mp3 (and .wav fallback) — use pygame
    if _ensure_mixer():
        try:
            import pygame
            sound = pygame.mixer.Sound(filepath)
            sound.play()
            # Wait for playback to finish
            import time
            while pygame.mixer.get_busy():
                time.sleep(0.1)
            return
        except Exception:
            pass

    # Fallback: playsound library
    try:
        from playsound import playsound
        playsound(filepath)
        return
    except Exception:
        pass

    # Last resort: system beep
    try:
        import winsound
        winsound.MessageBeep()
    except Exception:
        pass
