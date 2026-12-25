# Changelog

## 2026-12-25

- Added a full redacted Blocktoon source snapshot with engine, episode and QA modules.
- Added a full redacted AltHistAnalyze source snapshot with active Python modules, prompts and configuration.
- Replaced sales and RAG metric scripts with endpoint-based regression runners.
- Added backend tests for quote gates, duplicate events, approvals, stale versions, delivery receipts, ACL, unknown users, document prompt injection and version activation.
- Added approval allowlist and approval webhook secret handling to the Sales Agent.
- Added quote validation for qualification state, duplicate SKU, quantity, currency and stock.
- Made delivery require a receipt and made repeated delivery idempotent.
- Added Telegram customer delivery before marking a quote as delivered.
- Added deny-by-default identity mapping to the RAG backend and Telegram workflow.
- Expanded the RAG benchmark to 50 synthetic questions and added p50 and p95 latency fields.
- Normalized the public Blocktoon 4K command to 2160x3840 for the 9:16 output.
- Added architecture diagrams, security report, known limitations, GitHub guide and English README.
