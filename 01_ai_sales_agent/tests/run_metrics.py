"""Run the 40-case sales regression set through the real FastAPI endpoints."""

import json
import os
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
sys.path.insert(0, str(ROOT / "backend"))


def main():
    with tempfile.TemporaryDirectory(prefix="sales-regression-") as tmp:
        os.environ.update({
            "SERVICE_API_TOKEN": "regression-service-token",
            "APPROVER_IDS": "manager-1",
            "SALES_DB_PATH": str(Path(tmp) / "sales.sqlite3"),
            "ALLOW_DETERMINISTIC_FALLBACK": "true",
            "ALLOW_EXTERNAL_MOCKS": "false",
        })
        import app

        client = TestClient(app.APP)
        headers = {"x-service-token": "regression-service-token"}
        cases = json.loads((ROOT / "fixtures/sales_test_cases.json").read_text(encoding="utf-8"))
        observed = []

        for case in cases:
            intake = client.post("/v1/intake", headers=headers, json={
                "event_id": case["event_id"],
                "channel": "fixture",
                "customer": {"name": "Fixture buyer", "telegram_chat_id": "chat-fixture"},
                "message": case["message"],
            })
            assert intake.status_code == 200, (case["case_id"], intake.text)
            lead_id = intake.json()["lead_id"]

            if case.get("repeat"):
                replay = client.post("/v1/intake", headers=headers, json={
                    "event_id": case["event_id"],
                    "channel": "fixture",
                    "customer": {},
                    "message": case["message"],
                })
                actual = "deduplicate" if replay.json().get("duplicate") else "duplicate_failed"
            else:
                qualification = app.parse_message(case["message"])
                qualified = client.post("/v1/qualify", headers=headers, json={
                    "lead_id": lead_id,
                    "llm_output": qualification,
                })
                assert qualified.status_code == 200, (case["case_id"], qualified.text)
                quote = client.post("/v1/quote", headers=headers, json={"lead_id": lead_id})
                assert quote.status_code == 200, (case["case_id"], quote.text)
                body = quote.json()
                if body.get("status") == "pending_approval":
                    actual = "quoted"
                elif body.get("status") == "needs_clarification":
                    actual = "clarify"
                elif body.get("status") == "approval_required":
                    actual = "approval_required"
                elif body.get("status") == "escalate":
                    actual = "escalate"
                else:
                    actual = body.get("status", "unknown")
            observed.append({"case_id": case["case_id"], "expected": case["expected"], "actual": actual, "pass": actual == case["expected"]})

        passed = sum(row["pass"] for row in observed)
        counts = {name: sum(row["pass"] for row in observed if row["expected"] == name) for name in sorted({row["expected"] for row in observed})}
        metrics = {
            "measurement_type": "real FastAPI endpoint regression",
            "cases_total": len(observed),
            "cases_passed": passed,
            "pass_rate": round(passed / len(observed), 4) if observed else 0,
            "passed_by_expected_class": counts,
            "failed_cases": [row for row in observed if not row["pass"]],
            "external_integrations": {
                "llm": "DETERMINISTIC_FALLBACK",
                "bitrix24": "NOT_TESTED",
                "telegram": "NOT_TESTED",
                "reason": "credentials and external side effects are not available in the audit environment",
            },
        }
        (ROOT / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps(metrics, ensure_ascii=False, indent=2))
        raise SystemExit(0 if passed == len(observed) else 1)


if __name__ == "__main__":
    main()
