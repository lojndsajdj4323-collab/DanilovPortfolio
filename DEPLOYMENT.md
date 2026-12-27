# Запуск полного стека

## Переменные окружения

1. Скопировать `.env.example` в `.env`. Задать `N8N_ENCRYPTION_KEY` и `SERVICE_API_TOKEN`.
2. Для approval в Sales Agent задать `APPROVER_IDS` через запятую и длинный `APPROVAL_WEBHOOK_SECRET`.
3. Для RAG задать `RAG_USER_GROUP_MAP_JSON` с явным mapping `user_id -> group`. Неизвестный пользователь получает отказ.
4. Подключить `LLM_API_KEY`, `BITRIX24_WEBHOOK_URL`, Google Drive credential и Telegram credentials в n8n. Внешние credentials не хранятся в репозитории.
5. При использовании внешнего OpenAI-compatible провайдера заменить `LLM_API_URL` и `EMBEDDING_API_URL`. Qdrant подключается только при заданном `QDRANT_URL`.

## Запуск

```bash
docker compose up --build
```

Открыть n8n на `http://localhost:5678`, импортировать JSON из папок `01_ai_sales_agent/workflows/` и `02_corporate_rag_assistant/workflows/`. В каждой группе узлов с credentials выбрать свои credential bindings после импорта. Экспортированные workflow содержат redacted references и не содержат ключи.

## Проверка

```bash
python3 scripts/security_scan.py
python3 -m unittest -v tests.test_backend_audit
python3 01_ai_sales_agent/tests/run_metrics.py
python3 02_corporate_rag_assistant/tests/run_metrics.py
```

Набор Sales Agent проходит 40 сценариев через FastAPI. В квалификации используются заранее заданные JSON-ответы, поэтому эта проверка измеряет обработку заявки, расчёт КП, скидки, версии и повторные события, но не качество вызова LLM. Без `BITRIX24_WEBHOOK_URL` CRM sync возвращает ошибку конфигурации. Набор RAG проходит 50 вопросов через локальный sparse retrieval при отключённых embeddings API и Qdrant. Он проверяет retrieval, доступы и формат цитат, но не качество генерации ответа или работу Qdrant.

Bitrix24 workflow использует штатные REST methods `crm.contact.*`, `crm.deal.*` и `tasks.task.add`. Google Drive workflow запускает ingestion по событию создания файла. Qdrant используется как внешний vector store при заданном `QDRANT_URL`.
