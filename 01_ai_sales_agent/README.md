# AI Sales Agent

Production-oriented reference implementation for an approval-controlled B2B sales workflow.

Представленная версия проекта подготовлена специально для публичного портфолио. Конфиденциальные данные, учётные данные внешних сервисов и внутренние интеграции удалены. Для демонстрации и тестирования используются синтетические данные.

Система обработки входящих B2B-заявок из Telegram и с сайта. Она извлекает параметры заказа, проверяет товары и остатки, считает стоимость, создаёт версию коммерческого предложения и передаёт её менеджеру на согласование.

## Что делает система

- принимает webhook с `event_id`, каналом, клиентом и текстом заявки;
- распознаёт повторные события по стабильному ключу;
- получает структурированные параметры заказа через LLM API;
- проверяет SKU, остатки, цены и скидки в backend;
- считает стоимость в целых копейках;
- создаёт версионируемое КП и ждёт согласования менеджера;
- синхронизирует контакт, сделку и задачу в Bitrix24 через REST upsert;
- фиксирует согласование, доставку и audit log;
- отдаёт агрегированные показатели через `/v1/metrics`.

## Запуск

```bash
cp .env.example .env
python3 -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.app:APP --reload --port 8001
```

Импортировать `workflows/*.json` в n8n и задать `SALES_BACKEND_URL`, например `http://host.docker.internal:8001`. Telegram и Bitrix credentials задаются в соответствующих узлах n8n.

## n8n workflows

- `00_sales_telegram_intake.json` — Telegram Trigger и вход в intake webhook.
- `01_sales_intake.json` — intake, idempotency, квалификация и создание КП.
- `02_sales_approval_delivery.json` — согласование версии КП, Bitrix24 upsert и отправка после approval.
- `03_sales_error_handler.json` — error trigger и уведомление.

## Проверки

```bash
python3 01_ai_sales_agent/tests/run_metrics.py
python3 -m unittest -v tests.test_backend_audit
```

Регрессионный набор содержит 40 сценариев в `fixtures/sales_test_cases.json`. Тест передаёт qualify endpoint структурированный JSON, который обычно возвращает LLM. Так проверяются intake, API и бизнес-правила после извлечения данных. Вызов LLM и внешние сервисы в эти 40 сценариев не входят. Проверяются обработка заказа, уточнения, SKU и остатки, лимиты скидок, согласование, версии КП, receipt доставки и идемпотентность повторной доставки.

## Инженерные решения

LLM извлекает параметры заявки и не получает доступ к SQL, CRM или изменению цен. Backend строго валидирует structured output, проверяет SKU, stock и discount policy, затем рассчитывает сумму. Approval связан с `quote_id + version + approved_by`. Доставка требует receipt, повторный intake останавливается до повторного запуска qualification, а повторная доставка остаётся идемпотентной.
