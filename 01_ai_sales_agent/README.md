# AI Sales Agent

Обезличенный reference-проект автоматизации B2B-продаж для входящих заявок из Telegram и сайта.

**Статус проверки.** Backend и 40 сценариев regression set прогнаны через реальные FastAPI endpoints. Telegram, Bitrix24 и внешний LLM в текущем окружении имеют статус `NOT TESTED` из-за отсутствия credentials.

## Что делает система

- принимает webhook с `event_id`, каналом, клиентом и текстом заявки;
- дедуплицирует повторные события по стабильному ключу;
- извлекает SKU, количество, intent и недостающие поля через LLM API или безопасный fallback;
- проверяет каталог, остатки и цену через backend allowlist;
- считает деньги в целых копейках, без расчётов внутри LLM;
- создаёт версионируемое КП и блокирует отправку до согласования менеджера;
- синхронизирует контакт, сделку и задачу в Bitrix24 через REST upsert;
- фиксирует approval, delivery и audit log;
- отдаёт агрегированные метрики через `/v1/metrics`.

## Запуск

```bash
cp .env.example .env
# добавить LLM_API_KEY при необходимости
python3 -m venv .venv
. .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.app:APP --reload --port 8001
```

Импортировать `workflows/*.json` в n8n. В n8n задать environment variable `SALES_BACKEND_URL`, например `http://host.docker.internal:8001`. Telegram и Bitrix credentials подключаются в соответствующих узлах после импорта.

## n8n workflows

- `00_sales_telegram_intake.json` — Telegram Trigger и вход в основной intake webhook.
- `01_sales_intake.json` — intake, idempotency, OpenAI structured qualification и quote.
- `02_sales_approval_delivery.json` — согласование версии КП, Bitrix24 contact/deal/task upsert и delivery после approval.
- `03_sales_error_handler.json` — error trigger и уведомление.

## Измерение

```bash
cd /path/to/AI_Automation_Portfolio
python3 01_ai_sales_agent/tests/run_metrics.py
python3 -m unittest -v tests.test_backend_audit
```

Скрипт создаёт `metrics.json` по 40 зафиксированным сценариям из `fixtures/sales_test_cases.json`. Это измерение поведения реализации на контрольном наборе, а не утверждение о результатах внешнего клиента.

## Инженерные решения

LLM не имеет доступа к SQL, CRM или изменению цен. Она возвращает только параметры намерения. Backend проверяет SKU, stock, currency, discount policy и рассчитывает сумму. Approval привязан к `quote_id + version + approved_by`, а webhook требует секретный заголовок. Старая версия переводится в `superseded`, delivery требует receipt внешнего сообщения и повторная доставка идемпотентна.
