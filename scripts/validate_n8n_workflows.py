"""Validate committed n8n workflow exports without calling external services."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_DIRS = [ROOT / "01_ai_sales_agent" / "workflows", ROOT / "02_corporate_rag_assistant" / "workflows"]


def validate(path: Path) -> list[str]:
    errors = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"{path.relative_to(ROOT)}: invalid JSON: {exc}"]
    nodes = data.get("nodes", [])
    names = [node.get("name") for node in nodes]
    if len(names) != len(set(names)):
        errors.append(f"{path.relative_to(ROOT)}: duplicate node name")
    known = set(names)
    for source, branches in data.get("connections", {}).items():
        if source not in known:
            errors.append(f"{path.relative_to(ROOT)}: unknown source node {source}")
        for branch_group in branches.values():
            for branch in branch_group:
                for edge in branch:
                    target = edge.get("node")
                    if target not in known:
                        errors.append(f"{path.relative_to(ROOT)}: unknown target node {target}")
    for node in nodes:
        if not node.get("type") or not node.get("id"):
            errors.append(f"{path.relative_to(ROOT)}: node missing id or type")
    return errors


def main() -> int:
    files = [path for directory in WORKFLOW_DIRS for path in sorted(directory.glob("*.json"))]
    errors = [error for path in files for error in validate(path)]
    report = {
        "workflow_files": len(files),
        "workflow_errors": errors,
        "status": "PASS" if not errors else "FAIL",
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
