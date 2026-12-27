# Corporate RAG Assistant

Production-oriented reference implementation for an ACL-aware corporate knowledge assistant.

Представленная версия проекта подготовлена специально для публичного портфолио. Конфиденциальные данные, учётные данные внешних сервисов и внутренние интеграции удалены. Для демонстрации и тестирования используются синтетические данные.

Ассистент для поиска ответов во внутренних регламентах, инструкциях и FAQ с учётом прав сотрудника.

## Что делает система

- получает PDF из Google Drive, извлекает текст и метаданные доступа;
- принимает документ и его версию через ingestion API;
- вычисляет content hash и не переиндексирует уже активную неизменённую версию;
- разбивает текст на фрагменты с metadata, source URL, version и access groups;
- активирует новую версию после индексации и фильтрует remote vector hits по активному набору фрагментов;
- применяет ACL до retrieval и передачи контекста модели;
- возвращает ответ с проверенными citation IDs;
- отказывается от ответа при низкой релевантности, конфликте источников или prompt injection;
- сохраняет query log, latency и feedback;
- записывает embeddings и фрагменты в Qdrant с business `chunk_id` в payload.

## Запуск

```bash
cp .env.example .env
python3 -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.app:APP --reload --port 8002
```

Импортировать workflow из папки `workflows`, настроить Google Drive и Telegram credentials в n8n, а параметры embeddings и Qdrant задать в backend environment.

## n8n workflows

- `01_rag_ingest.json` — Google Drive Trigger, получение PDF, extraction, ACL metadata и ingestion.
- `02_rag_telegram_query.json` — Telegram query, ACL-aware retrieval и ответ.
- `03_rag_feedback.json` — feedback webhook и запись оценки ответа.
- `04_rag_error_handler.json` — error trigger и operations alert webhook.

## Проверки

```bash
python3 02_corporate_rag_assistant/tests/run_metrics.py
python3 -m unittest -v tests.test_backend_audit
```

Набор содержит 50 вопросов разных классов и проходит через `/v1/ingest`, `/v1/retrieve` и `/v1/query` с локальным sparse retrieval. Embeddings API и Qdrant отключены в воспроизводимом regression run. Метрики включают Recall@5, Precision@5 и MRR, а также проверку ID цитат, прав доступа и отказов при недостатке источников. Отдельный live evaluation для генеративных ответов и Qdrant требует deployment credentials и не входит в public run.
