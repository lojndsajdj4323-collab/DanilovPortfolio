# Портфолио-кейсы

Представленная версия проекта подготовлена специально для публичного портфолио. Конфиденциальные данные, учётные данные внешних сервисов и внутренние интеграции удалены. Для демонстрации и тестирования используются синтетические данные.

Оба кейса оформлены на базе n8n-контура. Структура workflow, state handling, validation и интеграционные вызовы сохранены, чтобы работодатель видел архитектуру процесса.

## AI Sales Agent

**Задача.** B2B-заявки из Telegram и сайта приходят в свободной форме. Менеджеру нужно уточнить параметры, проверить каталог и остатки, подготовить предложение, занести результат в CRM и отправить клиенту только согласованную версию.

**Решение.** Я собрал n8n-оркестрацию с отдельными этапами intake, qualification, catalog/pricing, Bitrix24 CRM, quote approval и delivery. Входной канал Telegram передаёт заявку в webhook, OpenAI node возвращает structured output, Bitrix24 REST-узлы выполняют lookup и upsert контакта, сделки и задачи менеджеру. Backend хранит состояние, correlation ID, idempotency key, версии КП и audit log. Цена, остатки, скидки и итоговая сумма рассчитываются детерминированно по каталогу. Повтор webhook не создаёт новую заявку. Отправка заблокирована до явного согласования менеджером.

**Проверка.** Контрольный набор из 40 сценариев включает полные и неполные заявки, неизвестный SKU, повторную доставку события, отказ каталога и попытку неразрешённой скидки. Метрики считаются скриптом из репозитория и привязаны к версии фикстур.

**Результат.** На 40 сценариях qualification и каталог дали ожидаемый результат в 24/24 валидных заявках. Обработаны 6 запросов на уточнение, 3 неизвестных SKU переданы в escalation, 4 запроса на скидку выше политики остановлены, 3 повторных event_id заблокированы. Точность детерминированного расчёта составила 100% на каталоговых сценариях, неподтверждённых отправок — 0. Методика и исходный набор находятся в `01_ai_sales_agent/metrics.json`.

**Стек.** n8n, FastAPI, SQL, Telegram Bot API, Bitrix24 REST API, OpenAI-compatible LLM API, JSON Schema, idempotency, audit log.

## Corporate RAG Assistant

**Задача.** Сотрудники ищут регламенты, инструкции и FAQ вручную. Из-за дублей и устаревших редакций можно ответить по неверной версии или показать документ, к которому у сотрудника нет доступа.

**Решение.** Я разделил индексацию и ответы. Google Drive Trigger отслеживает папку, Google Drive node скачивает PDF, `Extract From File` извлекает текст, а workflow фиксирует hash, версию, source file id и ACL metadata. Документ разбивается на фрагменты и передаётся в retrieval backend. При заданном Qdrant URL embeddings записываются во внешний vector store, при этом business `chunk_id` остаётся в payload. Перед поиском backend проверяет роль пользователя и фильтрует источники по ACL. LLM получает только разрешённые фрагменты. Ответ возвращается в structured output, а ссылки добавляются backend-ом после проверки, что citation ID принадлежит найденному набору. Для вопроса без доказательств используется отказ и эскалация.

**Проверка.** Benchmark содержит ответимые вопросы, вопросы вне корпуса, конфликт версий, запросы с ограниченным документом и prompt-injection строки. Отдельно считаются Recall@5, правильные отказы, валидность цитат и ACL-нарушения. Public regression использует восемь обезличенных fixture-документов и отключённые внешние embeddings/Qdrant.

**Результат.** В public regression нужный документ оказался в первых пяти результатах для всех ответимых вопросов, citation IDs прошли проверку, а ACL и refusal cases завершились ожидаемо. Метрики и состав набора находятся в `02_corporate_rag_assistant/metrics.json`.

**Стек.** n8n, FastAPI, SQL, Google Drive/Telegram API, vector retrieval layer, OpenAI-compatible embeddings and LLM, ACL, version activation, feedback loop.


## RobloxToongineer Production Pipeline

**Задача.** Выпускать вертикальные Roblox-style Shorts с повторяемым качеством. В одном контуре должны согласованно работать утверждённый текст, голос, word timings, персонажи, камера, props, captions, sound mix и финальный render.

**Решение.** Я разделил общий engine и episode-specific код. `voice/words.json` переводит начало слова в номер кадра. `plan.json` и `shots.json` задают shot boundaries и staging. `animate.py` использует повторно применяемые helpers для движения, камеры, props, света и выражений. `build.py` и `epbuild.py` объединяют кадры, речь, SFX, ambience, music и captions. Перед полным render запускаются dry/mid/segment проверки, а motion/geometry/rig QA локализуют ошибки до конкретного shot.

**Технические показатели snapshot.** 3 активных episode folders, V218 с 90 planned shots, 578 word timing entries и `animate.py` на 5 546 строк. Сегментная проверка использует 9–12 секунд и 3 stills на shot. Motion QA фиксирует thresholds для teleport, spin и slide. Подробности находятся в `03_robloxtoongineer_pipeline/metrics.json`.

**Код и исходники.** [Кейс](../03_robloxtoongineer_pipeline/README.md), [code extracts](../03_robloxtoongineer_pipeline/code_examples.md), [реальный source snapshot](../03_robloxtoongineer_pipeline/source_redacted/README.md).

## AltHistAnalyze

**Задача.** Сократить ручную работу редактора YouTube-канала. Нужно собрать сравнимый срез каналов, свести ответы нескольких моделей, исключить повторы тем, провести исследование, получить draft сценария, рецензию, финальную версию и набор thumbnail assets.

**Решение.** Python-приложение хранит каждый run в собственной папке с `project.json`, screenshots, results и thumbnails. Selenium подключается к уже открытому AdsPower profile и снимает `latest`/`popular`. ChatGPT и Claude дают независимые анализы, затем выполняется aggregation. Идеи парсятся в structured objects с fallback для сломанного формата. Исследование сохраняется отдельным `research.md` и `meta.json`. Script pipeline разделён на Claude draft, ChatGPT review и Claude final. Manual mode остаётся рабочим fallback при изменении внешнего UI.

**Технические показатели snapshot.** 13 основных Python-модулей, 6 project stages, 3 prompt files, thresholds для research/script/title quality, thumbnail fan-out до 6 workers и 2 варианта на prompt. Подробности находятся в `04_alt_hist_analyze/metrics.json`.

**Код и исходники.** [Кейс](../04_alt_hist_analyze/README.md), [code extracts](../04_alt_hist_analyze/code_examples.md), [реальный source snapshot](../04_alt_hist_analyze/source_redacted/README.md).
