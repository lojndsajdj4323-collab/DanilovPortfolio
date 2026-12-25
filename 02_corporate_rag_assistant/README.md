# Corporate RAG Assistant

Обезличенный reference-проект корпоративного ассистента для поиска по внутренним регламентам, инструкциям и FAQ.

**Статус проверки.** Локальный гибридный fallback retrieval и benchmark на 50 синтетических вопросах прогнаны через реальные endpoints. Embeddings API и Qdrant имеют статус `NOT TESTED`, потому что credentials и сервер не подключались.

## Что делает система

- получает PDF из Google Drive Trigger, скачивает файл и извлекает текст через `Extract From File`;
- принимает документ и его версию через ingestion API;
- вычисляет content hash и создаёт staging-версию;
- разбивает текст на фрагменты с metadata, source URL, version и access groups;
- активирует новую версию только после успешной индексации;
- фильтрует ACL до retrieval и до передачи контекста LLM;
- возвращает ответ только с проверенными citation IDs;
- отказывается от ответа при низкой релевантности, конфликте источников или prompt injection;
- сохраняет query log, latency и feedback;
- при заданном `QDRANT_URL` пишет embeddings в Qdrant, сохраняя business `chunk_id` в payload.

## Запуск

```bash
cp .env.example .env
python3 -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.app:APP --reload --port 8002
```

Импортировать workflows из папки `workflows`. Для Telegram и Google Drive подключить credentials в n8n. Backend принимает те же JSON payloads, поэтому workflow можно проверить HTTP-клиентом до подключения каналов.

## n8n workflows

- `01_rag_ingest.json` — Google Drive Trigger для создания и обновления PDF, download, extraction, ACL metadata и ingestion.
- `02_rag_telegram_query.json` — Telegram query, ACL-aware retrieval и ответ.
- `03_rag_feedback.json` — feedback webhook и запись оценки ответа.
- `04_rag_error_handler.json` — error trigger и operations alert webhook.

## Измерение

```bash
cd /path/to/AI_Automation_Portfolio
python3 02_corporate_rag_assistant/tests/run_metrics.py
python3 -m unittest -v tests.test_backend_audit
```

Benchmark содержит 50 вопросов разных классов. Метрики считаются через реальные `/v1/ingest`, `/v1/retrieve` и `/v1/query`, отдельно показывают local fallback, embeddings/Qdrant status, Recall@5, Precision@5, MRR, groundedness, citation validity и latency p50/p95.
