"""Transport and validation shared by the two workflow services."""
import hmac
import json
import os
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from fastapi import Header, HTTPException
from pydantic import BaseModel, ConfigDict


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def authorize(x_service_token: str = Header(default='')) -> None:
    expected = os.getenv('SERVICE_API_TOKEN', '')
    if not expected:
        raise HTTPException(503, 'SERVICE_API_TOKEN must be configured')
    if not hmac.compare_digest(expected, x_service_token):
        raise HTTPException(401, 'invalid_service_token')


@contextmanager
def connect(path: str):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA foreign_keys=ON')
    connection.execute('PRAGMA journal_mode=WAL')
    try:
        yield connection
        connection.commit()
    except BaseException:
        connection.rollback()
        raise
    finally:
        connection.close()


class IntegrationError(Exception):
    def __init__(self, service: str, code: str, *, uncertain: bool = False):
        super().__init__(f'{service}/{code}')
        self.service, self.code, self.uncertain = service, code, uncertain


class JsonClient:
    """Only reads and inference requests may be retried automatically.

    Mutation timeouts are surfaced as uncertain. The caller owns reconciliation.
    Request URLs, headers and provider response bodies are excluded from errors.
    """
    def __init__(self, transport: httpx.BaseTransport | None = None):
        self.client = httpx.Client(transport=transport, timeout=25, follow_redirects=False)
        self.sleep = time.sleep

    def request(self, service: str, method: str, url: str, *, body=None,
                headers=None, retry_safe=False) -> dict[str, Any]:
        attempts = 3 if retry_safe else 1
        for attempt in range(attempts):
            try:
                response = self.client.request(method, url, json=body, headers=headers)
            except httpx.TransportError as error:
                if retry_safe and attempt + 1 < attempts:
                    self.sleep(0.2 * 2**attempt)
                    continue
                raise IntegrationError(service, 'transport_error', uncertain=not retry_safe) from error
            if response.status_code in (429, 500, 502, 503, 504) and retry_safe and attempt + 1 < attempts:
                self.sleep(0.2 * 2**attempt)
                continue
            if response.is_error:
                raise IntegrationError(service, f'http_{response.status_code}',
                                       uncertain=not retry_safe and response.status_code >= 500)
            try:
                payload = response.json()
            except (ValueError, json.JSONDecodeError) as error:
                raise IntegrationError(service, 'invalid_json', uncertain=not retry_safe) from error
            if not isinstance(payload, dict):
                raise IntegrationError(service, 'unexpected_shape', uncertain=not retry_safe)
            return payload
        raise IntegrationError(service, 'exhausted')
