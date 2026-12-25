"""OpenAI-compatible adapter with strict JSON output and redacted errors."""
import json
import os
from typing import Any

from shared.runtime import IntegrationError, JsonClient


class LLMClient:
    def __init__(self, transport: JsonClient):
        self.transport = transport

    def complete_json(self, *, system: str, user: str, schema: dict[str, Any],
                      schema_name: str, purpose: str) -> dict[str, Any]:
        url = os.getenv('LLM_API_URL', 'https://api.openai.com/v1/chat/completions')
        key = os.getenv('LLM_API_KEY', '')
        model = os.getenv('LLM_MODEL', 'gpt-4o-mini')
        if not key:
            raise IntegrationError('llm', 'not_configured')
        body = {
            'model': model,
            'temperature': 0,
            'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}],
            'response_format': {'type': 'json_schema', 'json_schema': {
                'name': schema_name, 'strict': True, 'schema': schema,
            }},
            'metadata': {'workflow_purpose': purpose},
        }
        response = self.transport.request('llm', 'POST', url, body=body,
                                          headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'},
                                          retry_safe=True)
        try:
            content = response['choices'][0]['message']['content']
            parsed = json.loads(content)
        except (KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError) as error:
            raise IntegrationError('llm', 'invalid_structured_output') from error
        if not isinstance(parsed, dict):
            raise IntegrationError('llm', 'invalid_structured_output')
        return parsed

    def embed(self, text: str) -> list[float]:
        url = os.getenv('EMBEDDING_API_URL', 'https://api.openai.com/v1/embeddings')
        key = os.getenv('LLM_API_KEY', '')
        model = os.getenv('EMBEDDING_MODEL', 'text-embedding-3-small')
        if not key:
            raise IntegrationError('embeddings', 'not_configured')
        response = self.transport.request('embeddings', 'POST', url,
                                          body={'model': model, 'input': text},
                                          headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'},
                                          retry_safe=True)
        try:
            vector = response['data'][0]['embedding']
        except (KeyError, IndexError, TypeError) as error:
            raise IntegrationError('embeddings', 'invalid_response') from error
        if not isinstance(vector, list) or not vector:
            raise IntegrationError('embeddings', 'invalid_vector')
        return [float(x) for x in vector]
