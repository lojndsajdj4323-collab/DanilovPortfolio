"""Small repository scanner used for the public portfolio audit.

It is intentionally conservative about reporting. It scans text artifacts and does not
claim that external credentials or media metadata have been verified when they are absent.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_PARTS = {".git", ".venv", "__pycache__", ".pytest_cache", "node_modules"}
TEXT_SUFFIXES = {".md", ".py", ".json", ".sh", ".yml", ".yaml", ".txt", ".env", ".example", ".toml", ".cfg"}
PATTERNS = {
    "openai_or_anthropic_key": re.compile(r"sk-(?:proj|ant)-[A-Za-z0-9_-]{20,}"),
    "generic_secret_assignment": re.compile(r"(?i)(?:api[_-]?key|secret|token|password)\s*[:=]\s*['\"][^'\"]{12,}['\"]"),
    "bearer_token": re.compile(r"(?i)bearer\s+[A-Za-z0-9._-]{16,}"),
    "private_user_path": re.compile(r"/Users/[^/\s]+/(?:Desktop|Downloads|Documents|Library|Projects)/|/home/(?!node/)[^/\s]+/"),
    "roblox_asset_id": re.compile(r"rbxasset(?:id)?://"),
}


def iter_files():
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in SKIP_PARTS for part in path.parts):
            continue
        if path.relative_to(ROOT).as_posix() in {"scripts/security_scan.py", "reports/security_scan.json"}:
            continue
        if path.suffix.lower() in TEXT_SUFFIXES or path.name in {".gitignore", ".env.example"}:
            yield path


def main():
    findings = []
    scanned = 0
    for path in iter_files():
        scanned += 1
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            findings.append({"severity": "BLOCKED", "file": str(path.relative_to(ROOT)), "reason": str(exc)})
            continue
        for name, pattern in PATTERNS.items():
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                value = match.group(0)
                # Example placeholders are allowed and are useful for reviewers.
                if "REDACTED" in value or "replace-with" in value or "example.invalid" in value:
                    continue
                findings.append({"severity": "HIGH", "type": name, "file": str(path.relative_to(ROOT)), "line": line, "sample": value[:80]})

    report = {
        "root": ".",
        "files_scanned": scanned,
        "findings": findings,
        "status": "PASS" if not findings else "FAIL",
        "tool": "scripts/security_scan.py regex scanner",
        "limitations": [
            "No Git history was present in the portfolio folder, so history scanning was not applicable.",
            "Binary image, video and Blender metadata were excluded from this text scan and must be reviewed before publication.",
            "A real external provider credential was not used during the audit.",
        ],
    }
    out = ROOT / "reports/security_scan.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not findings else 1


if __name__ == "__main__":
    raise SystemExit(main())
