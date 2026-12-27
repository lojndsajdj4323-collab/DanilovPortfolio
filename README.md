# AI Automation Portfolio

Four production-oriented reference implementations for AI Automation Engineer and AI Integration Engineer roles.

Представленная версия проекта подготовлена специально для публичного портфолио. Конфиденциальные данные, учётные данные внешних сервисов и внутренние интеграции удалены. Для демонстрации и тестирования используются синтетические данные.

The repository includes two n8n systems with FastAPI backends, plus the project code for RobloxToongineer and AltHistAnalyze. It keeps the workflow logic, service adapters, state handling, validation and quality checks.

## Projects

### AI Sales Agent
Processes inbound B2B requests, extracts order details, checks the catalog and stock, calculates a versioned quotation, routes approval and connects the workflow to Bitrix24 and Telegram.

[Case](01_ai_sales_agent/README.md) · [n8n workflows](01_ai_sales_agent/workflows) · [FastAPI backend](01_ai_sales_agent/backend/app.py) · [Metrics](01_ai_sales_agent/metrics.json)

### Corporate RAG Assistant
Ingests corporate documents, applies access rules during retrieval, searches indexed fragments, validates citation IDs and routes questions without sufficient evidence for escalation.

[Case](02_corporate_rag_assistant/README.md) · [n8n workflows](02_corporate_rag_assistant/workflows) · [FastAPI backend](02_corporate_rag_assistant/backend/app.py) · [Metrics](02_corporate_rag_assistant/metrics.json)

### RobloxToongineer Production Pipeline
A Blender and FFmpeg pipeline for vertical animation. It includes scene assembly, camera and character controls, voice timing, captions, rendering and automated motion, geometry and rig checks.

[Case](03_robloxtoongineer_pipeline/README.md) · [Project source](03_robloxtoongineer_pipeline/source_redacted/README.md) · [Metrics](03_robloxtoongineer_pipeline/metrics.json)

### AltHistAnalyze
A desktop and Python pipeline for YouTube channel analysis, multi-model research, structured idea extraction, script review, thumbnail generation and resuming work from saved project state.

[Case](04_alt_hist_analyze/README.md) · [Project source](04_alt_hist_analyze/source_redacted/README.md) · [Metrics](04_alt_hist_analyze/metrics.json)

## Verification

- Sales Agent: 40/40 FastAPI regression scenarios passed. The set covers SKU and stock checks, currency, discounts, quote versions, approval, delivery receipts and duplicate events.
- Corporate RAG: 50/50 API scenarios passed. Retrieval metrics include Recall@5, Precision@5 and MRR. Citation IDs, access control and refusal cases are checked separately.
- Backend audit: 10 unit tests passed.
- n8n: 8 workflow files passed the workflow reference validator.
- Python syntax, shell syntax, relative Markdown links and text secret scan passed.

The two automation cases include local regression for deterministic backend behavior, access rules and refusal paths.

See [test results](TEST_REPORT.md), [security review](SECURITY_REPORT.md), [architecture](docs/ARCHITECTURE.md), [change log](CHANGELOG.md) and [resume bullets](docs/resume_bullets.md).

## Stack

n8n, FastAPI, Python, SQLite, REST API, Telegram Bot API, Bitrix24 REST API, Google Drive, LLM APIs, embeddings, Qdrant, Selenium, AdsPower, Blender and FFmpeg.
