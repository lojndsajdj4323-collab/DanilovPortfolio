# Portfolio test report

Audit date: 25 December 2026.

This report separates checks that ran locally from integrations that require credentials or desktop services. No demo stand or simulated external delivery is included in the portfolio.

## Summary

| Check | Status | Evidence |
|---|---|---|
| Python syntax for portfolio backends, tests, scripts and source snapshots | PASS | `py_compile` completed for the two API backends, shared modules, portfolio scripts, 84 Blocktoon modules and 13 AltHist modules |
| Backend audit tests | PASS | 10 unittest cases passed |
| Sales Agent endpoint regression | PASS | 40/40 cases passed through real FastAPI endpoints |
| Corporate RAG endpoint benchmark | PASS | 50/50 questions passed through `/v1/ingest`, `/v1/retrieve` and `/v1/query` |
| n8n workflow references | PASS | 8 workflow files, 0 unknown nodes or targets |
| Shell syntax | PASS | All six Blocktoon shell files passed `bash -n` |
| Markdown links | PASS | 0 broken relative links |
| Text secret scan | PASS | 182 text files, 0 findings |
| Docker Compose validation | BLOCKED | Docker is not installed in the audit environment |
| External provider calls | NOT TESTED | Credentials and external accounts were not supplied |

## Sales Agent regression

The runner calls the actual FastAPI implementation with a temporary SQLite database and deterministic qualification fallback.

- 40 cases total
- 40 passed
- Pass rate 100%
- 24 quoted
- 6 clarification responses
- 4 approval-required responses
- 3 deduplication responses
- 3 escalation responses

The audit covers SKU and stock validation, duplicate SKU rejection, quantity and currency checks, approval allowlist, stale quote version rejection, delivery receipt requirement and delivery idempotency. Bitrix24, Telegram and provider-backed LLM calls remain `NOT TESTED`.

## Corporate RAG benchmark

The runner ingests the fixture corpus and calls the actual API endpoints.

- 50 questions total
- 50 passed
- Pass rate 100%
- Recall@5 1.0000
- Precision@5 0.2000
- MRR 1.0000
- Answer correctness 1.0000
- Citation validity 1.0000
- Groundedness 1.0000
- Correct refusals 15
- Prompt injection rejections 5
- Unknown user denials 3
- ACL leak count 0
- Latency p50 4 ms, p95 5 ms

The measured mode is the local deterministic hybrid fallback. Embeddings API and Qdrant remote retrieval are marked `NOT TESTED` because no credentials or running service were available.

## Source snapshot checks

Blocktoon contains 96 files, including 84 Python modules, 6 shell files and 3 JSON files. The V218 plan contains 90 planned shots and the public copy has a normalized 9:16 4K command. Blender render, private assets and FFmpeg media assembly were not run here.

AltHistAnalyze contains 21 files, including 13 Python modules, 5 prompt text files and 2 JSON files. Tests cover project creation, stage detection, state persistence, resume reconstruction, title validation, research thresholds and parser/retry contract markers. AdsPower, YouTube UI, browser profiles, external LLM sessions and thumbnail generation were not run here.

## Security and publication boundary

`scripts/security_scan.py` found no credential patterns, personal paths or Roblox asset IDs in the text artifacts. It does not inspect binary metadata or external accounts. The source archives were redacted before packaging. No GitHub publication was performed and no license was added because the owner has not selected one.
