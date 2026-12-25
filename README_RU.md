# AI Automation Portfolio

Четыре обезличенных инженерных кейса для роли AI Automation Engineer или AI Integration Engineer.

В репозитории находятся два n8n-контура и два source snapshot реальных локальных production-процессов. Из публичной копии удалены ключи, приватные каналы, browser profiles, персональные данные, бинарные медиа и закрытые ассеты. В коде сохранены архитектура, state management, validation, error paths и QA.

## Проекты

1. **AI Sales Agent** — intake B2B-заявки, квалификация, проверка SKU и stock, версия КП, Bitrix24 upsert, approval и подтверждённая Telegram-доставка.
2. **Corporate RAG Assistant** — ingestion документов из Google Drive, ACL-aware retrieval, версии, Qdrant integration, citation validation и escalation.
3. **Blocktoon Production Pipeline** — Blender/FFmpeg pipeline для вертикальных Shorts с voice timings, scene assembly и motion/geometry/rig QA.
4. **AltHistAnalyze** — pipeline анализа YouTube, structured idea parsing, research, draft-review-final script и thumbnails.

## Статусы проверки

- Sales Agent — локальные backend и n8n regression tests пройдены. Telegram, Bitrix24 и внешняя LLM требуют credentials.
- Corporate RAG — локальный fallback и benchmark на 50 вопросов запущены. Embeddings API и Qdrant в текущем окружении не подключались.
- Blocktoon — source snapshot и статические проверки пройдены. Blender render на закрытых ассетах не запускался.
- AltHistAnalyze — source snapshot, state logic и quality checks проверены. AdsPower, YouTube UI и внешние LLM не запускались.

## Документы

- [TEST_REPORT.md](TEST_REPORT.md)
- [SECURITY_REPORT.md](SECURITY_REPORT.md)
- [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md)
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [CHANGELOG.md](CHANGELOG.md)
- [GITHUB_PUBLISH_GUIDE.md](GITHUB_PUBLISH_GUIDE.md)
