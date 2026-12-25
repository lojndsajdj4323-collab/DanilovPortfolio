# AI Automation Portfolio

Four redacted engineering case studies for an AI Automation Engineer or AI Integration Engineer role.

The repository contains two n8n orchestration projects and two source snapshots from real local production workflows. The public copy keeps implementation boundaries, state handling, validation, error paths and QA code. Secrets, private channels, browser profiles, customer data, binary media and private assets are excluded.

## Projects

### 1. AI Sales Agent

A B2B intake and quotation workflow that accepts Telegram or website events, qualifies a request, validates SKU and stock data, creates a versioned quote, synchronizes Bitrix24 and sends the quote only after an authorized approval.

Status: local backend and n8n workflow regression tested. Telegram, Bitrix24 and external LLM calls are blocked without deployment credentials.

[Open the case](01_ai_sales_agent/README.md) · [Workflows](01_ai_sales_agent/workflows) · [Backend](01_ai_sales_agent/backend/app.py) · [Metrics](01_ai_sales_agent/metrics.json)

### 2. Corporate RAG Assistant

A document ingestion and question answering workflow using Google Drive, ACL-aware retrieval, version activation, Qdrant integration, citation validation and escalation when evidence is missing.

Status: local hybrid fallback retrieval and 50-question endpoint benchmark tested. External embeddings and Qdrant were not configured in the audit environment.

[Open the case](02_corporate_rag_assistant/README.md) · [Workflows](02_corporate_rag_assistant/workflows) · [Backend](02_corporate_rag_assistant/backend/app.py) · [Metrics](02_corporate_rag_assistant/metrics.json)

### 3. Blocktoon Production Pipeline

A Blender and FFmpeg production pipeline for vertical Roblox-style Shorts. The source snapshot contains engine modules, episode assembly, camera and character helpers, voice timing, captions, render commands and motion, geometry, rig and segment QA.

Status: source snapshot and static consistency checks complete. Blender rendering and private asset loading were not rerun in this environment.

[Open the case](03_blocktoon_pipeline/README.md) · [Source snapshot](03_blocktoon_pipeline/source_redacted/README.md) · [Metrics](03_blocktoon_pipeline/metrics.json)

### 4. AltHistAnalyze

A desktop and Python pipeline for YouTube channel snapshots, multi-model analysis, structured idea parsing, research, draft-review-final script production and thumbnail generation with resume state and manual fallback.

Status: source snapshot and standard library state and quality checks complete. AdsPower, YouTube UI and external LLM calls were not rerun in this environment.

[Open the case](04_alt_hist_analyze/README.md) · [Source snapshot](04_alt_hist_analyze/source_redacted/README.md) · [Metrics](04_alt_hist_analyze/metrics.json)

## Verification

- [Latest test report](TEST_REPORT.md)
- [Security report](SECURITY_REPORT.md)
- [Known limitations](KNOWN_LIMITATIONS.md)
- [Architecture diagrams](docs/ARCHITECTURE.md)
- [Change log](CHANGELOG.md)
- [Resume bullets](docs/resume_bullets.md)

## Stack

n8n, FastAPI, Python, SQLite, REST, Telegram Bot API, Bitrix24 REST API, Google Drive, OpenAI-compatible APIs, embeddings, Qdrant, Selenium, AdsPower, Blender, FFmpeg, structured output, idempotency, retries, audit logging and human approval.

## Evidence policy

Numbers in the case files are technical measurements from a local snapshot or a controlled synthetic benchmark. They are not claims about a customer, revenue, external adoption or commercial KPI. Every integration that could not be called without credentials is marked `BLOCKED` or `NOT TESTED`.
