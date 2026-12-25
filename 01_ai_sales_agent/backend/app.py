import hashlib
import json
import os
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Optional

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from shared.bitrix24 import Bitrix24
from shared.llm_client import LLMClient
from shared.runtime import IntegrationError, JsonClient, authorize, connect, utcnow

APP = FastAPI(title='AI Sales Agent API', version='2.0.0')
DB_PATH = os.getenv('SALES_DB_PATH', str(Path(__file__).resolve().parent / 'sales.sqlite3'))
CATALOG_PATH = os.getenv('CATALOG_PATH', str(Path(__file__).resolve().parents[1] / 'fixtures' / 'catalog.json'))
ALLOW_DETERMINISTIC_FALLBACK = os.getenv('ALLOW_DETERMINISTIC_FALLBACK', 'false').lower() == 'true'
ALLOW_EXTERNAL_MOCKS = os.getenv('ALLOW_EXTERNAL_MOCKS', 'false').lower() == 'true'


def configured_approvers() -> set[str]:
    raw = os.getenv('APPROVER_IDS', '')
    return {item.strip() for item in raw.split(',') if item.strip()}


def init_db():
    with connect(DB_PATH) as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS events (event_id TEXT PRIMARY KEY, correlation_id TEXT NOT NULL, received_at TEXT NOT NULL, payload_json TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS leads (lead_id TEXT PRIMARY KEY, event_id TEXT UNIQUE NOT NULL, channel TEXT NOT NULL, customer_json TEXT NOT NULL, message TEXT NOT NULL, status TEXT NOT NULL, qualification_json TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS quotes (quote_id TEXT PRIMARY KEY, lead_id TEXT NOT NULL, version INTEGER NOT NULL, status TEXT NOT NULL, currency TEXT NOT NULL, subtotal_cents INTEGER NOT NULL, discount_cents INTEGER NOT NULL, total_cents INTEGER NOT NULL, items_json TEXT NOT NULL, created_at TEXT NOT NULL, approved_by TEXT, approved_at TEXT, delivered_at TEXT, UNIQUE(lead_id, version));
        CREATE TABLE IF NOT EXISTS crm_sync (lead_id TEXT PRIMARY KEY, provider TEXT NOT NULL, contact_id TEXT, deal_id TEXT, task_id TEXT, status TEXT NOT NULL, last_error TEXT, updated_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS audit_log (id INTEGER PRIMARY KEY AUTOINCREMENT, correlation_id TEXT, entity_type TEXT, entity_id TEXT, action TEXT, data_json TEXT, created_at TEXT NOT NULL);
        ''')
        if Path(CATALOG_PATH).exists():
            rows = json.loads(Path(CATALOG_PATH).read_text(encoding='utf-8'))
            c.execute('CREATE TABLE IF NOT EXISTS catalog (sku TEXT PRIMARY KEY, name TEXT, unit_price_cents INTEGER, currency TEXT, stock INTEGER, delivery_days INTEGER)')
            for row in rows:
                c.execute('INSERT OR REPLACE INTO catalog VALUES (?,?,?,?,?,?)', (row['sku'], row['name'], row['unit_price_cents'], row['currency'], row['stock'], row['delivery_days']))


init_db()


class Intake(BaseModel):
    event_id: str = Field(min_length=3)
    channel: str = 'webhook'
    customer: dict[str, Any] = Field(default_factory=dict)
    message: str = Field(min_length=1)
    correlation_id: Optional[str] = None


class Qualify(BaseModel):
    lead_id: str
    correlation_id: Optional[str] = None
    llm_output: Optional[dict[str, Any]] = None


class QuoteRequest(BaseModel):
    lead_id: str
    correlation_id: Optional[str] = None
    discount_percent: Optional[Decimal] = None
    currency: Optional[str] = None


class Approval(BaseModel):
    quote_id: str
    version: int
    action: str
    approved_by: str = Field(min_length=2)
    correlation_id: Optional[str] = None


class Delivery(BaseModel):
    quote_id: str
    version: int
    delivery_receipt: str = Field(min_length=3)
    channel: str = 'telegram'
    correlation_id: Optional[str] = None


class CrmSync(BaseModel):
    lead_id: str
    quote_id: str
    correlation_id: Optional[str] = None


def audit(c, correlation_id, entity_type, entity_id, action, data):
    c.execute('INSERT INTO audit_log(correlation_id,entity_type,entity_id,action,data_json,created_at) VALUES (?,?,?,?,?,?)',
              (correlation_id, entity_type, entity_id, action, json.dumps(data, ensure_ascii=False), utcnow()))


def parse_message(message: str) -> dict[str, Any]:
    upper = message.upper()
    items = []
    for sku in re.findall(r'\b[A-Z]+-\d{3,}|\b[A-Z]+-[A-Z]+\b', upper):
        if sku not in [x['sku'] for x in items]:
            match = re.search(r'(\d+)\s*(?:ШТ|PCS|X)?\s*' + re.escape(sku), upper)
            items.append({'sku': sku, 'quantity': int(match.group(1)) if match else 1})
    if not items:
        match = re.search(r'(\d+)\s*(?:ДВЕР|ДВЕРЕЙ|ШТ)', upper)
        if match:
            items.append({'sku': None, 'quantity': int(match.group(1))})
    missing = []
    if not items:
        missing.append('sku_and_quantity')
    if not re.search(r'МОСКВ|СПБ|САНКТ|АДРЕС|ДОСТАВ', upper):
        missing.append('delivery_location')
    discount_match = re.search(r'(\d+)\s*(?:%|ПРОЦЕНТ)', upper)
    return {'intent': 'purchase' if any(x in upper for x in ['НУЖН', 'ЗАКАЗ', 'КУПЛ', 'ДВЕР']) else 'question', 'items': items, 'missing_fields': missing, 'requested_discount_percent': int(discount_match.group(1)) if discount_match else 0}


def llm_schema():
    return {'type': 'object', 'additionalProperties': False, 'properties': {
        'intent': {'type': 'string', 'enum': ['purchase', 'question', 'support', 'other']},
        'items': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': False, 'properties': {'sku': {'type': ['string', 'null']}, 'quantity': {'type': 'integer', 'minimum': 1}}, 'required': ['sku', 'quantity']}},
        'missing_fields': {'type': 'array', 'items': {'type': 'string'}},
        'requested_discount_percent': {'type': 'integer', 'minimum': 0, 'maximum': 100},
    }, 'required': ['intent', 'items', 'missing_fields', 'requested_discount_percent']}


def qualify_with_llm(message: str) -> dict[str, Any]:
    try:
        return LLMClient(JsonClient()).complete_json(system='Extract a sales request. Never invent a SKU. Return only the requested JSON schema.', user=message, schema=llm_schema(), schema_name='sales_qualification', purpose='lead_qualification')
    except IntegrationError:
        if not ALLOW_DETERMINISTIC_FALLBACK:
            raise
        return parse_message(message)


@APP.get('/health')
def health():
    return {'ok': True, 'service': 'sales-agent', 'version': '2.0.0'}


@APP.post('/v1/intake', dependencies=[Depends(authorize)])
def intake(req: Intake):
    correlation = req.correlation_id or hashlib.sha256(req.event_id.encode()).hexdigest()[:16]
    lead_id = 'lead_' + hashlib.sha256(req.event_id.encode()).hexdigest()[:20]
    with connect(DB_PATH) as c:
        existing = c.execute('SELECT * FROM events WHERE event_id=?', (req.event_id,)).fetchone()
        if existing:
            lead = c.execute('SELECT * FROM leads WHERE event_id=?', (req.event_id,)).fetchone()
            return {'accepted': True, 'duplicate': True, 'event_id': req.event_id, 'correlation_id': existing['correlation_id'], 'lead_id': lead['lead_id'] if lead else lead_id, 'status': lead['status'] if lead else 'received'}
        c.execute('INSERT INTO events VALUES (?,?,?,?)', (req.event_id, correlation, utcnow(), req.model_dump_json()))
        c.execute('INSERT INTO leads VALUES (?,?,?,?,?,?,?,?,?)', (lead_id, req.event_id, req.channel, json.dumps(req.customer, ensure_ascii=False), req.message, 'received', None, utcnow(), utcnow()))
        audit(c, correlation, 'lead', lead_id, 'intake', {'event_id': req.event_id, 'channel': req.channel})
        return {'accepted': True, 'duplicate': False, 'event_id': req.event_id, 'correlation_id': correlation, 'lead_id': lead_id, 'status': 'received'}


@APP.post('/v1/qualify', dependencies=[Depends(authorize)])
def qualify(req: Qualify):
    with connect(DB_PATH) as c:
        lead = c.execute('SELECT * FROM leads WHERE lead_id=?', (req.lead_id,)).fetchone()
        if not lead:
            raise HTTPException(404, 'lead_not_found')
        parsed = req.llm_output or qualify_with_llm(lead['message'])
        parsed['items'] = [{'sku': x.get('sku'), 'quantity': int(x.get('quantity', 1))} for x in parsed.get('items', []) if isinstance(x, dict) and x.get('sku')]
        missing = list(parsed.get('missing_fields') or [])
        if not parsed['items'] and 'sku_and_quantity' not in missing:
            missing.append('sku_and_quantity')
        status = 'qualified' if not missing else 'needs_clarification'
        parsed = {**parsed, 'missing_fields': missing}
        c.execute('UPDATE leads SET status=?, qualification_json=?, updated_at=? WHERE lead_id=?', (status, json.dumps(parsed, ensure_ascii=False), utcnow(), req.lead_id))
        audit(c, req.correlation_id, 'lead', req.lead_id, 'qualification', parsed)
        return {'lead_id': req.lead_id, 'status': status, 'qualification': parsed}


@APP.post('/v1/quote', dependencies=[Depends(authorize)])
def quote(req: QuoteRequest):
    with connect(DB_PATH) as c:
        lead = c.execute('SELECT * FROM leads WHERE lead_id=?', (req.lead_id,)).fetchone()
        if not lead:
            raise HTTPException(404, 'lead_not_found')
        q = json.loads(lead['qualification_json'] or '{}')
        if lead['status'] != 'qualified' or q.get('missing_fields'):
            return {'status': 'needs_clarification', 'missing_fields': q.get('missing_fields') or ['qualification_required']}
        requested_discount = req.discount_percent if req.discount_percent is not None else Decimal(str(q.get('requested_discount_percent', 0)))
        if requested_discount < 0 or requested_discount > 15:
            return {'status': 'approval_required', 'reason': 'discount_outside_policy', 'requested_discount_percent': float(requested_discount), 'max_discount_percent': 15}
        raw_items = q.get('items') or []
        skus = [item.get('sku') for item in raw_items if isinstance(item, dict)]
        if not raw_items or any(not sku for sku in skus):
            return {'status': 'needs_clarification', 'missing_fields': ['sku_and_quantity']}
        if len(skus) != len(set(skus)):
            return {'status': 'escalate', 'reason': 'duplicate_sku'}
        items, subtotal, currencies = [], 0, set()
        for item in q.get('items', []):
            row = c.execute('SELECT * FROM catalog WHERE sku=?', (item['sku'],)).fetchone()
            if not row:
                return {'status': 'escalate', 'reason': 'unknown_sku', 'sku': item['sku']}
            quantity = item.get('quantity')
            if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
                return {'status': 'escalate', 'reason': 'invalid_quantity', 'sku': item['sku']}
            if quantity > row['stock']:
                return {'status': 'escalate', 'reason': 'insufficient_stock', 'sku': item['sku'], 'available': row['stock']}
            currencies.add(row['currency'])
            line = row['unit_price_cents'] * quantity
            subtotal += line
            items.append({'sku': row['sku'], 'name': row['name'], 'quantity': quantity, 'unit_price_cents': row['unit_price_cents'], 'line_total_cents': line, 'delivery_days': row['delivery_days'], 'currency': row['currency']})
        if req.currency and req.currency not in currencies:
            return {'status': 'escalate', 'reason': 'currency_mismatch', 'requested_currency': req.currency, 'catalog_currencies': sorted(currencies)}
        if len(currencies) != 1:
            return {'status': 'escalate', 'reason': 'mixed_currency', 'catalog_currencies': sorted(currencies)}
        discount = int((Decimal(subtotal) * requested_discount / Decimal(100)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
        total = subtotal - discount
        quote_id = 'quote_' + hashlib.sha256((req.lead_id + utcnow()).encode()).hexdigest()[:20]
        version = 1 + int(c.execute('SELECT COALESCE(MAX(version),0) FROM quotes WHERE lead_id=?', (req.lead_id,)).fetchone()[0])
        c.execute("UPDATE quotes SET status='superseded' WHERE lead_id=? AND status IN ('pending_approval','approved')", (req.lead_id,))
        c.execute('INSERT INTO quotes VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)', (quote_id, req.lead_id, version, 'pending_approval', 'RUB', subtotal, discount, total, json.dumps(items, ensure_ascii=False), utcnow(), None, None, None))
        audit(c, req.correlation_id, 'quote', quote_id, 'created', {'version': version, 'total_cents': total})
        return {'status': 'pending_approval', 'quote_id': quote_id, 'version': version, 'currency': 'RUB', 'subtotal_cents': subtotal, 'discount_cents': discount, 'total_cents': total, 'items': items}


@APP.get('/v1/quotes/{quote_id}', dependencies=[Depends(authorize)])
def quote_details(quote_id: str):
    with connect(DB_PATH) as c:
        row = c.execute('SELECT q.*, l.customer_json, l.message, l.lead_id FROM quotes q JOIN leads l ON l.lead_id=q.lead_id WHERE q.quote_id=?', (quote_id,)).fetchone()
        if not row:
            raise HTTPException(404, 'quote_not_found')
        return {**dict(row), 'items': json.loads(row['items_json']), 'customer': json.loads(row['customer_json'])}


@APP.post('/v1/crm/sync', dependencies=[Depends(authorize)])
def crm_sync(req: CrmSync):
    with connect(DB_PATH) as c:
        lead = c.execute('SELECT * FROM leads WHERE lead_id=?', (req.lead_id,)).fetchone()
        quote = c.execute('SELECT * FROM quotes WHERE quote_id=? AND lead_id=?', (req.quote_id, req.lead_id)).fetchone()
        if not lead or not quote:
            raise HTTPException(404, 'lead_or_quote_not_found')
        customer = json.loads(lead['customer_json'])
        context = {'lead_id': req.lead_id, 'quote_id': req.quote_id, 'customer': customer, 'customer_key': customer.get('external_id') or customer.get('email') or req.lead_id, 'total_cents': quote['total_cents'], 'summary': lead['message']}
        if not os.getenv('BITRIX24_WEBHOOK_URL'):
            if not ALLOW_EXTERNAL_MOCKS:
                raise HTTPException(503, 'BITRIX24_WEBHOOK_URL_not_configured')
            result, provider = {'contact_id': 'mock-contact', 'deal_id': 'mock-deal', 'task_id': 'mock-task'}, 'bitrix24-mock-for-test'
        else:
            try:
                result, provider = Bitrix24(JsonClient()).sync(context), 'bitrix24'
            except IntegrationError as error:
                c.execute('INSERT OR REPLACE INTO crm_sync VALUES (?,?,?,?,?,?,?,?)', (req.lead_id, 'bitrix24', None, None, None, 'failed', str(error), utcnow()))
                audit(c, req.correlation_id, 'lead', req.lead_id, 'crm_sync_failed', {'code': error.code, 'uncertain': error.uncertain})
                raise HTTPException(502, {'error': 'bitrix24_sync_failed', 'uncertain': error.uncertain})
        c.execute('INSERT OR REPLACE INTO crm_sync VALUES (?,?,?,?,?,?,?,?)', (req.lead_id, provider, result['contact_id'], result['deal_id'], result.get('task_id'), 'synced', None, utcnow()))
        audit(c, req.correlation_id, 'lead', req.lead_id, 'crm_sync', {'provider': provider, **result})
        return {'ok': True, 'provider': provider, 'lead_id': req.lead_id, **result}


@APP.post('/v1/quotes/approve', dependencies=[Depends(authorize)])
def approve(req: Approval):
    if req.action not in {'approve', 'reject', 'request_changes'}:
        raise HTTPException(400, 'invalid_action')
    approvers = configured_approvers()
    if not approvers:
        raise HTTPException(503, 'APPROVER_IDS must be configured')
    if req.approved_by not in approvers:
        raise HTTPException(403, 'approver_not_authorized')
    with connect(DB_PATH) as c:
        q = c.execute('SELECT * FROM quotes WHERE quote_id=? AND version=?', (req.quote_id, req.version)).fetchone()
        if not q:
            raise HTTPException(404, 'quote_version_not_found')
        latest = c.execute('SELECT MAX(version) FROM quotes WHERE lead_id=?', (q['lead_id'],)).fetchone()[0]
        if req.version != latest:
            return {'ok': False, 'quote_id': req.quote_id, 'version': req.version, 'status': 'superseded', 'reason': 'stale_quote_version'}
        status = {'approve': 'approved', 'reject': 'rejected', 'request_changes': 'changes_requested'}[req.action]
        c.execute('UPDATE quotes SET status=?, approved_by=?, approved_at=? WHERE quote_id=? AND version=?', (status, req.approved_by, utcnow(), req.quote_id, req.version))
        audit(c, req.correlation_id, 'quote', req.quote_id, 'approval', {'version': req.version, 'status': status, 'approved_by': req.approved_by})
        return {'ok': True, 'quote_id': req.quote_id, 'version': req.version, 'status': status}


@APP.post('/v1/quotes/deliver', dependencies=[Depends(authorize)])
def deliver(req: Delivery):
    with connect(DB_PATH) as c:
        q = c.execute('SELECT * FROM quotes WHERE quote_id=? AND version=?', (req.quote_id, req.version)).fetchone()
        if not q:
            raise HTTPException(404, 'quote_version_not_found')
        latest = c.execute('SELECT MAX(version) FROM quotes WHERE lead_id=?', (q['lead_id'],)).fetchone()[0]
        if req.version != latest:
            return {'sent': False, 'reason': 'stale_quote_version', 'status': q['status']}
        if q['status'] == 'delivered':
            return {'sent': True, 'duplicate': True, 'quote_id': req.quote_id, 'version': req.version, 'status': 'delivered'}
        if q['status'] != 'approved':
            return {'sent': False, 'reason': 'approval_required', 'status': q['status']}
        c.execute('UPDATE quotes SET status=?, delivered_at=? WHERE quote_id=? AND version=?', ('delivered', utcnow(), req.quote_id, req.version))
        audit(c, req.correlation_id, 'quote', req.quote_id, 'delivery', {'version': req.version, 'channel': req.channel, 'delivery_receipt': req.delivery_receipt})
        return {'sent': True, 'quote_id': req.quote_id, 'version': req.version, 'status': 'delivered', 'channel': req.channel, 'delivery_receipt': req.delivery_receipt}


@APP.get('/v1/metrics', dependencies=[Depends(authorize)])
def metrics():
    with connect(DB_PATH) as c:
        return {'unique_events': c.execute('SELECT COUNT(*) FROM events').fetchone()[0], 'leads': c.execute('SELECT COUNT(*) FROM leads').fetchone()[0], 'quotes': c.execute('SELECT COUNT(*) FROM quotes').fetchone()[0], 'approved_quotes': c.execute("SELECT COUNT(*) FROM quotes WHERE status IN ('approved','delivered')").fetchone()[0], 'delivered_quotes': c.execute("SELECT COUNT(*) FROM quotes WHERE status='delivered'").fetchone()[0], 'crm_synced': c.execute("SELECT COUNT(*) FROM crm_sync WHERE status='synced'").fetchone()[0], 'audit_events': c.execute('SELECT COUNT(*) FROM audit_log').fetchone()[0]}
