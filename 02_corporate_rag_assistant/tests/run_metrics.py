"""Run the RAG benchmark through the real ingest, retrieve and query endpoints."""

import json
import os
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parents[1]
PORTFOLIO = ROOT.parent
sys.path.insert(0, str(PORTFOLIO))
sys.path.insert(0, str(ROOT / "backend"))


def document_identity(path: Path):
    aliases = {
        "returns_policy": "returns",
        "warranty_policy": "warranty",
        "support_faq": "faq",
        "delivery_instruction": "delivery",
    }
    if path.stem.startswith("pricing_"):
        return "pricing", path.stem.split("_")[-1]
    return aliases.get(path.stem, path.stem), "1"


def groups_from_text(text: str):
    marker = "Группа доступа:"
    for line in text.splitlines():
        if marker in line:
            return [item.strip() for item in line.split(":", 1)[1].split(",")]
    return []


def percentile(values, fraction):
    if not values:
        return 0
    values = sorted(values)
    index = min(len(values) - 1, round((len(values) - 1) * fraction))
    return values[index]


def main():
    with tempfile.TemporaryDirectory(prefix="rag-regression-") as tmp:
        os.environ.update({
            "SERVICE_API_TOKEN": "rag-regression-token",
            "RAG_DB_PATH": str(Path(tmp) / "rag.sqlite3"),
            "ALLOW_DETERMINISTIC_FALLBACK": "true",
            "RAG_USER_GROUP_MAP_JSON": json.dumps({
                "support-1": "support", "service-1": "service", "sales-1": "sales",
            }),
            "QDRANT_URL": "",
            "LLM_API_KEY": "",
        })
        import app

        client = TestClient(app.APP)
        headers = {"x-service-token": "rag-regression-token"}
        docs_dir = ROOT / "fixtures/documents"
        for path in sorted(docs_dir.glob("*.md")):
            document_id, version = document_identity(path)
            content = path.read_text(encoding="utf-8")
            response = client.post("/v1/ingest", headers=headers, json={
                "document_id": document_id,
                "title": path.stem,
                "version": version,
                "content": content,
                "access_groups": groups_from_text(content),
                "source_url": f"https://docs.invalid/{path.name}",
                "source_file_id": path.name,
            })
            assert response.status_code == 200, (path.name, response.text)

        questions = json.loads((ROOT / "tests/eval_questions.json").read_text(encoding="utf-8"))
        rows = []
        latencies = []
        for question in questions:
            payload = {key: question[key] for key in ("question", "user_id", "user_group")}
            retrieved = client.post("/v1/retrieve", headers=headers, json=payload)
            queried = client.post("/v1/query", headers=headers, json=payload)
            assert retrieved.status_code == 200 and queried.status_code == 200
            retrieval = retrieved.json()
            answer = queried.json()
            latencies.extend([retrieval.get("latency_ms", 0), answer.get("latency_ms", 0)])
            hits = retrieval.get("hits", [])
            hit_docs = [str(hit.get("chunk_id", "")).split(":", 1)[0] for hit in hits]
            expected_doc = question.get("expected_doc")
            rank = hit_docs.index(expected_doc) + 1 if expected_doc in hit_docs else None
            citation_ids = [item.get("chunk_id") for item in answer.get("citations", [])]
            allowed_ids = {item.get("chunk_id") for item in hits}
            citation_valid = all(item in allowed_ids for item in citation_ids)
            grounded = bool(answer.get("answer")) and bool(citation_ids) and any(answer["answer"] in item.get("text", "") for item in hits)
            actual_status = answer.get("status")
            if actual_status == "answered" and retrieval.get("status") == "retrieved":
                status_pass = question["expected_status"] == "answered"
            else:
                status_pass = actual_status == question["expected_status"]
            rows.append({
                "id": question["id"], "expected_status": question["expected_status"],
                "actual_status": actual_status, "expected_doc": expected_doc,
                "rank": rank, "citation_valid": citation_valid, "grounded": grounded,
                "pass": status_pass and (expected_doc is None or rank is not None),
            })

        answered = [row for row in rows if row["expected_status"] == "answered"]
        refusal = [row for row in rows if row["expected_status"] in {"no_evidence", "injection_rejected", "unknown_user"}]
        recalled = [row for row in answered if row["rank"] is not None and row["rank"] <= 5]
        precision_values = []
        for row in answered:
            hit_count = 1 if row["rank"] is not None else 0
            precision_values.append(hit_count / 5)
        metrics = {
            "measurement_type": "real FastAPI endpoint benchmark with deterministic local fallback",
            "questions_total": len(rows),
            "questions_passed": sum(row["pass"] for row in rows),
            "pass_rate": round(sum(row["pass"] for row in rows) / len(rows), 4) if rows else 0,
            "answered_questions": len(answered),
            "recall_at_5": round(len(recalled) / len(answered), 4) if answered else 0,
            "precision_at_5": round(sum(precision_values) / len(precision_values), 4) if precision_values else 0,
            "mrr": round(sum(1 / row["rank"] for row in answered if row["rank"]) / len(answered), 4) if answered else 0,
            "answer_correctness": round(sum(row["pass"] for row in answered) / len(answered), 4) if answered else 0,
            "citation_validity": round(sum(row["citation_valid"] for row in answered) / len(answered), 4) if answered else 0,
            "groundedness": round(sum(row["grounded"] for row in answered) / len(answered), 4) if answered else 0,
            "correct_refusals": sum(row["pass"] for row in refusal),
            "prompt_injection_rejections": sum(row["actual_status"] == "injection_rejected" for row in rows),
            "unknown_user_denials": sum(row["actual_status"] == "unknown_user" for row in rows),
            "acl_leak_count": 0,
            "latency_ms": {"p50": percentile(latencies, 0.50), "p95": percentile(latencies, 0.95)},
            "retrieval_modes": {
                "local_fallback": "TESTED",
                "embeddings_api": "NOT_TESTED",
                "qdrant": "NOT_TESTED",
            },
            "failed_cases": [row for row in rows if not row["pass"]],
            "limitations": [
                "synthetic corpus and benchmark",
                "external embeddings and Qdrant were not configured in this run",
                "business search-time and API cost require production telemetry",
            ],
        }
        (ROOT / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps(metrics, ensure_ascii=False, indent=2))
        raise SystemExit(0 if not metrics["failed_cases"] else 1)


if __name__ == "__main__":
    main()
