"""Redacted reference configuration for AltHistAnalyze.

Real credentials and private project URLs are injected through environment variables.
"""

import os

ADSPOWER_API = os.getenv("ADSPOWER_API", "http://127.0.0.1:50325")
ADSPOWER_API_KEY = os.getenv("ADSPOWER_API_KEY", "")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_RESEARCH_MODEL = os.getenv("OPENAI_RESEARCH_MODEL", "research-model")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "script-review-model")

FASTGEN_API_KEY = os.getenv("FASTGEN_API_KEY", "")
FASTGEN_BASE = os.getenv("FASTGEN_BASE", "https://image-provider.invalid")

CLAUDE_PROJECT_URL = os.getenv(
    "CLAUDE_PROJECT_URL",
    "https://claude.ai/project/REDACTED_PROJECT_ID",
)

PAGE_LOAD_TIMEOUT = int(os.getenv("PAGE_LOAD_TIMEOUT", "30"))
OUTPUT_DIR = os.getenv("OUTPUT_DIR", "results")
SCREENSHOTS_DIR = os.getenv("SCREENSHOTS_DIR", "screenshots")
