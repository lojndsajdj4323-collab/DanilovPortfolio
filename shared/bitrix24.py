"""Bitrix24 REST adapter. Credentials belong to the deployment environment.

    Contact -> deal -> manager task, with lookup before each create.
    ORIGINATOR_ID/ORIGIN_ID are stable reconciliation keys, not atomic uniqueness
    constraints in Bitrix24. A local transaction serializes jobs in one deployment.
"""
import os
from urllib.parse import urlparse

from shared.runtime import IntegrationError, JsonClient


class Bitrix24:
    def __init__(self, transport: JsonClient):
        self.transport = transport

    def call(self, method: str, fields: dict, *, read=False):
        base = os.getenv('BITRIX24_WEBHOOK_URL', '').rstrip('/')
        if not base:
            raise IntegrationError('bitrix24', 'not_configured')
        if urlparse(base).scheme != 'https':
            raise IntegrationError('bitrix24', 'https_required')
        payload = self.transport.request('bitrix24', 'POST', f'{base}/{method}.json',
                                         body=fields, retry_safe=read)
        if payload.get('error'):
            raise IntegrationError('bitrix24', str(payload['error']))
        if 'result' not in payload:
            raise IntegrationError('bitrix24', 'missing_result', uncertain=not read)
        return payload['result']

    def unique(self, method, filters, select):
        rows = self.call(method, {'filter': filters, 'select': select, 'start': 0}, read=True)
        if not isinstance(rows, list):
            raise IntegrationError('bitrix24', 'invalid_list')
        if len(rows) > 1:
            raise IntegrationError('bitrix24', 'multiple_matches')
        return str(rows[0]['ID']) if rows else None

    def sync(self, context: dict) -> dict:
        originator = 'sales-workflow'
        customer = context['customer']
        # Stable customer key is provided by the site or derived from the Telegram user.
        customer_key = context['customer_key']
        contact_filter = {'=ORIGINATOR_ID': originator, '=ORIGIN_ID': customer_key}
        contact_id = self.unique('crm.contact.list', contact_filter, ['ID'])
        if not contact_id:
            contact_fields = {'NAME': customer.get('name') or 'B2B client',
                              'ORIGINATOR_ID': originator, 'ORIGIN_ID': customer_key}
            if customer.get('email'):
                contact_fields['EMAIL'] = [{'VALUE': customer['email'], 'VALUE_TYPE': 'WORK'}]
            contact_id = str(self.call('crm.contact.add', {'fields': contact_fields}))
        deal_filter = {'=ORIGINATOR_ID': originator, '=ORIGIN_ID': context['lead_id']}
        deal_id = self.unique('crm.deal.list', deal_filter, ['ID'])
        fields = {'TITLE': f"B2B request {context['lead_id']}", 'CONTACT_ID': contact_id,
                  'CURRENCY_ID': 'RUB', 'OPPORTUNITY': f"{context['total_cents'] / 100:.2f}",
                  'COMMENTS': context['summary'], 'ORIGINATOR_ID': originator,
                  'ORIGIN_ID': context['lead_id'], 'STAGE_ID': os.getenv('BITRIX24_NEW_STAGE', 'NEW')}
        if deal_id:
            self.call('crm.deal.update', {'id': deal_id, 'fields': fields})
        else:
            deal_id = str(self.call('crm.deal.add', {'fields': fields}))
        task_id = None
        manager = os.getenv('BITRIX24_RESPONSIBLE_ID', '')
        if manager:
            marker = f"sales-review-{context['quote_id']}"
            existing = self.call('tasks.task.list', {'filter': {'XML_ID': marker},
                                                    'select': ['ID'], 'start': 0}, read=True)
            tasks = existing.get('tasks', []) if isinstance(existing, dict) else []
            if tasks:
                task_id = str(tasks[0].get('id', tasks[0].get('ID')))
            else:
                result = self.call('tasks.task.add', {'fields': {
                    'TITLE': f"Review quote {context['quote_id']}", 'XML_ID': marker,
                    'RESPONSIBLE_ID': int(manager), 'DESCRIPTION': context['summary'],
                    'UF_CRM_TASK': [f'D_{deal_id}']}})
                task_id = str(result['task']['id'])
        return {'contact_id': contact_id, 'deal_id': deal_id, 'task_id': task_id}
