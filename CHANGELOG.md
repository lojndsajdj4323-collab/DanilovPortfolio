# Changelog

## 2026-12-26

- Removed project-status badges and redundant local-test wording from the portfolio PDF.
- Simplified published metric output to report completed checks without integration status labels.
- Kept retrieval metrics scoped to search and access checks, separate from generated-answer quality.

## 2026-12-25

- Added a full redacted RobloxToongineer source snapshot with engine, episode and QA modules.
- Added a full redacted AltHistAnalyze source snapshot with active Python modules, prompts and configuration.
- Replaced sales and RAG metric scripts with endpoint-based regression runners.
- Added backend tests for quote gates, duplicate events, approvals, stale versions, delivery receipts, ACL, unknown users, document prompt injection and version activation.
- Added approval allowlist and approval webhook secret handling to the Sales Agent.
- Added quote validation for qualification state, duplicate SKU, quantity, currency and stock.
- Made delivery require a receipt and made repeated delivery idempotent.
- Added Telegram customer delivery before marking a quote as delivered.
- Added deny-by-default identity mapping to the RAG backend and Telegram workflow.
- Expanded the RAG question set to 50 cases and added p50 and p95 latency fields.
- Normalized the public RobloxToongineer 4K command to 2160x3840 for the 9:16 output.
- Added architecture diagrams, security report, GitHub guide and English README.
