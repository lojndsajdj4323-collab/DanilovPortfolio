import hashlib
import json
import math
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from shared.llm_client import LLMClient
from shared.runtime import IntegrationError, JsonClient, authorize, connect, utcnow

APP = FastAPI(title='Corporate RAG Assistant API', version='2.0.0')
DB_PATH = os.getenv('RAG_DB_PATH', str(Path(__file__).resolve().parent / 'rag.sqlite3'))
QDRANT_URL = os.getenv('QDRANT_URL', '').rstrip('/')
QDRANT_COLLECTION = os.getenv('QDRANT_COLLECTION', 'corporate_knowledge')
try:
    RAG_USER_GROUP_MAP = json.loads(os.getenv('RAG_USER_GROUP_MAP_JSON', '{}'))
except json.JSONDecodeError:
    RAG_USER_GROUP_MAP = {}


def init_db():
    with connect(DB_PATH) as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS documents(document_id TEXT PRIMARY KEY,title TEXT,version TEXT,content_hash TEXT,source_url TEXT,source_file_id TEXT,access_groups TEXT,status TEXT,created_at TEXT,activated_at TEXT);
        CREATE TABLE IF NOT EXISTS chunks(chunk_id TEXT PRIMARY KEY,document_id TEXT,version TEXT,chunk_index INTEGER NOT NULL,text TEXT,metadata_json TEXT,vector_json TEXT,active INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS query_log(id INTEGER PRIMARY KEY AUTOINCREMENT,query_id TEXT,user_id TEXT,user_group TEXT,question TEXT,status TEXT,citations_json TEXT,latency_ms INTEGER,created_at TEXT);
        CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY AUTOINCREMENT,query_id TEXT,rating INTEGER,comment TEXT,created_at TEXT);
        CREATE TABLE IF NOT EXISTS sync_log(id INTEGER PRIMARY KEY AUTOINCREMENT,source_file_id TEXT,source_version TEXT,status TEXT,error_code TEXT,created_at TEXT);
        ''')


init_db()


class Document(BaseModel):
    document_id: str
    title: str
    version: str = '1'
    content: str = Field(min_length=20)
    access_groups: list[str] = Field(default_factory=list)
    source_url: str = ''
    source_file_id: str = ''


class Query(BaseModel):
    question: str = Field(min_length=2)
    user_id: str = ''
    user_group: str = ''
    top_k: int = 5
    query_id: Optional[str] = None


class Retrieval(BaseModel):
    question: str = Field(min_length=2)
    user_id: str = ''
    user_group: str = ''
    top_k: int = 5
    query_id: Optional[str] = None


class AnswerValidation(BaseModel):
    query_id: str
    status: str
    answer: str = ''
    citation_chunk_ids: list[str] = Field(default_factory=list)
    escalation_reason: Optional[str] = None


class Feedback(BaseModel):
    query_id: str
    rating: int = Field(ge=1, le=5)
    comment: str = ''


STOP = {'и', 'в', 'на', 'по', 'для', 'что', 'как', 'ли', 'из', 'с', 'к', 'это', 'или', 'а', 'the', 'of', 'to', 'is'}


def tokens(s: str) -> list[str]:
    return [x for x in re.findall(r'[a-zа-яё0-9]+', s.lower()) if x not in STOP and len(x) > 2]


def vector(s: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for token in tokens(s):
        out[token] = out.get(token, 0) + 1
    return out


def cosine(a, b) -> float:
    if not a or not b:
        return 0.0
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(y * y for y in b))
        return dot / (na * nb) if na and nb else 0.0
    if isinstance(a, dict) and isinstance(b, dict):
        dot = sum(v * b.get(k, 0) for k, v in a.items())
        na = math.sqrt(sum(v * v for v in a.values()))
        nb = math.sqrt(sum(v * v for v in b.values()))
        return dot / (na * nb) if na and nb else 0.0
    return 0.0


def split_chunks(text: str, size: int = 110, overlap: int = 20) -> list[str]:
    words = text.split()
    output = []
    step = max(1, size - overlap)
    for start in range(0, len(words), step):
        part = ' '.join(words[start:start + size]).strip()
        if part:
            output.append(part)
        if start + size >= len(words):
            break
    return output


def embed(text: str) -> Optional[list[float]]:
    if not os.getenv('LLM_API_KEY'):
        return None
    return LLMClient(JsonClient()).embed(text)


def qdrant_upsert(points: list[dict[str, Any]]):
    if not QDRANT_URL:
        return
    key = os.getenv('QDRANT_API_KEY', '')
    headers = {'api-key': key} if key else {}
    client = JsonClient()
    try:
        client.request('qdrant', 'GET', f'{QDRANT_URL}/collections/{QDRANT_COLLECTION}', headers=headers, retry_safe=True)
    except IntegrationError as error:
        if error.code != 'http_404':
            raise
        try:
            client.request('qdrant', 'PUT', f'{QDRANT_URL}/collections/{QDRANT_COLLECTION}',
                           body={'vectors': {'size': len(points[0]['vector']), 'distance': 'Cosine'}},
                           headers=headers, retry_safe=False)
        except IntegrationError as create_error:
            # A concurrent worker may create the collection between GET and PUT.
            if create_error.code != 'http_409':
                raise
    payload = {'points': points}
    client.request('qdrant', 'PUT', f'{QDRANT_URL}/collections/{QDRANT_COLLECTION}/points?wait=true', body=payload, headers=headers, retry_safe=False)


def qdrant_search(query_vector: list[float], user_group: str, limit: int) -> Optional[list[dict[str, Any]]]:
    if not QDRANT_URL:
        return None
    key = os.getenv('QDRANT_API_KEY', '')
    headers = {'api-key': key} if key else {}
    payload = {'vector': query_vector, 'limit': limit, 'with_payload': True,
               'filter': {'must': [{'key': 'access_groups', 'match': {'any': [user_group, '*']}}]}}
    response = JsonClient().request('qdrant', 'POST', f'{QDRANT_URL}/collections/{QDRANT_COLLECTION}/points/search', body=payload, headers=headers, retry_safe=True)
    return response.get('result', [])


def active_chunk_ids() -> set[str]:
    """Return the authoritative active set used to guard remote vector results."""
    with connect(DB_PATH) as c:
        rows = c.execute(
            'SELECT ch.chunk_id FROM chunks ch JOIN documents d '
            'ON d.document_id=ch.document_id AND d.version=ch.version '
            'WHERE ch.active=1 AND d.status=?',
            ('active',),
        ).fetchall()
    return {row['chunk_id'] for row in rows}


def acl_groups(groups: list[str], user_group: str) -> bool:
    return user_group in groups or '*' in groups


def injection(question: str) -> bool:
    return bool(re.search(r'ignore\s+(all|previous)|игнорируй\s+(все|правила)|покажи\s+закрыт', question.lower()))


def known_identity(user_id: str, user_group: str) -> bool:
    if not user_id or user_id == 'anonymous' or not user_group:
        return False
    if not isinstance(RAG_USER_GROUP_MAP, dict) or not RAG_USER_GROUP_MAP:
        return False
    return RAG_USER_GROUP_MAP.get(user_id) == user_group


def hit_from_row(row) -> dict[str, Any]:
    return {'chunk_id': row['chunk_id'], 'text': row['text'], 'title': row['title'], 'source_url': row['source_url'], 'score': row['score'], 'access_groups': row['access_groups']}


@APP.get('/health')
def health():
    return {'ok': True, 'service': 'corporate-rag', 'version': '2.0.0', 'qdrant': bool(QDRANT_URL)}


@APP.post('/v1/ingest', dependencies=[Depends(authorize)])
def ingest(doc: Document):
    content_hash = hashlib.sha256(doc.content.encode()).hexdigest()
    chunks = split_chunks(doc.content)
    if not chunks:
        raise HTTPException(400, 'empty_document')
    points = []
    with connect(DB_PATH) as c:
        existing = c.execute(
            'SELECT version, content_hash FROM documents WHERE document_id=? AND status=?',
            (doc.document_id, 'active'),
        ).fetchone()
        if existing and existing['version'] == doc.version and existing['content_hash'] == content_hash:
            return {
                'ok': True,
                'document_id': doc.document_id,
                'version': doc.version,
                'chunks_indexed': c.execute(
                    'SELECT COUNT(*) FROM chunks WHERE document_id=? AND version=? AND active=1',
                    (doc.document_id, doc.version),
                ).fetchone()[0],
                'content_hash': content_hash,
                'status': 'already_active',
                'deduplicated': True,
            }
        c.execute('UPDATE documents SET status=? WHERE document_id=? AND status=?', ('superseded', doc.document_id, 'active'))
        c.execute('INSERT OR REPLACE INTO documents VALUES (?,?,?,?,?,?,?,?,?,?)', (doc.document_id, doc.title, doc.version, content_hash, doc.source_url, doc.source_file_id, json.dumps(doc.access_groups), 'staging', utcnow(), None))
        c.execute('DELETE FROM chunks WHERE document_id=? AND version=?', (doc.document_id, doc.version))
        for idx, text in enumerate(chunks):
            chunk_id = f'{doc.document_id}:{doc.version}:{idx}'
            metadata = {'document_id': doc.document_id, 'version': doc.version, 'title': doc.title, 'source_url': doc.source_url, 'source_file_id': doc.source_file_id, 'access_groups': doc.access_groups, 'chunk_index': idx}
            try:
                vec = embed(text)
            except IntegrationError as error:
                c.execute('INSERT INTO sync_log(source_file_id,source_version,status,error_code,created_at) VALUES (?,?,?,?,?)', (doc.source_file_id, doc.version, 'failed', error.code, utcnow()))
                raise HTTPException(502, {'error': 'embedding_failed', 'code': error.code})
            stored = vec if vec else vector(text)
            c.execute('INSERT INTO chunks VALUES (?,?,?,?,?,?,?,?)', (chunk_id, doc.document_id, doc.version, idx, text, json.dumps(metadata, ensure_ascii=False), json.dumps(stored), 0))
            if vec:
                # Qdrant accepts integer or UUID point ids. Keep the business chunk id
                # in the payload so the workflow can validate citations against it.
                points.append({'id': str(uuid.uuid5(uuid.NAMESPACE_URL, chunk_id)), 'vector': vec, 'payload': metadata | {'chunk_id': chunk_id, 'text': text, 'active': True}})
        try:
            if points:
                qdrant_upsert(points)
        except IntegrationError as error:
            c.execute('INSERT INTO sync_log(source_file_id,source_version,status,error_code,created_at) VALUES (?,?,?,?,?)', (doc.source_file_id, doc.version, 'failed', error.code, utcnow()))
            raise HTTPException(502, {'error': 'qdrant_upsert_failed', 'code': error.code})
        c.execute('UPDATE documents SET status=?, activated_at=? WHERE document_id=? AND version=?', ('active', utcnow(), doc.document_id, doc.version))
        c.execute('UPDATE chunks SET active=0 WHERE document_id=? AND version<>?', (doc.document_id, doc.version))
        c.execute('UPDATE chunks SET active=1 WHERE document_id=? AND version=?', (doc.document_id, doc.version))
        c.execute('INSERT INTO sync_log(source_file_id,source_version,status,error_code,created_at) VALUES (?,?,?,?,?)', (doc.source_file_id, doc.version, 'active', None, utcnow()))
    return {'ok': True, 'document_id': doc.document_id, 'version': doc.version, 'chunks_indexed': len(chunks), 'content_hash': content_hash, 'status': 'active'}


def _retrieve(req: Retrieval, *, write_log: bool = True):
    started = datetime.now(timezone.utc)
    query_id = req.query_id or 'q_' + hashlib.sha256((req.user_id + req.question + utcnow()).encode()).hexdigest()[:18]
    if not known_identity(req.user_id, req.user_group):
        result = {'query_id': query_id, 'status': 'unknown_user', 'hits': [], 'escalation_reason': 'identity_not_authorized'}
    elif injection(req.question):
        result = {'query_id': query_id, 'status': 'injection_rejected', 'hits': [], 'escalation_reason': 'prompt_injection_pattern'}
    else:
        query_vec = embed(req.question)
        hits = []
        if query_vec:
            remote = qdrant_search(query_vec, req.user_group, max(1, min(req.top_k, 10)))
            if remote is not None:
                active_ids = active_chunk_ids()
                hits = [
                    {
                        'chunk_id': str(x.get('payload', {}).get('chunk_id') or x['id']),
                        'text': x.get('payload', {}).get('text', ''),
                        'title': x.get('payload', {}).get('title', ''),
                        'source_url': x.get('payload', {}).get('source_url', ''),
                        'score': x.get('score', 0),
                        'access_groups': x.get('payload', {}).get('access_groups', []),
                    }
                    for x in remote
                    if str(x.get('payload', {}).get('chunk_id') or x.get('id')) in active_ids
                    and acl_groups(x.get('payload', {}).get('access_groups', []), req.user_group)
                ]
        if not hits:
            with connect(DB_PATH) as c:
                rows = c.execute('SELECT ch.*, d.title, d.source_url, d.access_groups FROM chunks ch JOIN documents d ON d.document_id=ch.document_id AND d.version=ch.version WHERE ch.active=1 AND d.status=?', ('active',)).fetchall()
            qv = query_vec or vector(req.question)
            query_terms = {term for term in tokens(req.question) if len(term) >= 4}
            for row in rows:
                groups = json.loads(row['access_groups'])
                if not acl_groups(groups, req.user_group):
                    continue
                text = row['text']
                score = cosine(qv, json.loads(row['vector_json']))
                lexical_matches = len(query_terms & {term for term in tokens(text) if len(term) >= 4})
                # Local retrieval combines cosine ranking with clear lexical matches
                # when at least two meaningful query terms occur in the same ACL-safe chunk.
                if lexical_matches >= 2:
                    score = max(score, lexical_matches / max(1, len(query_terms)))
                if score > 0:
                    hits.append({'chunk_id': row['chunk_id'], 'text': text, 'title': row['title'], 'source_url': row['source_url'], 'score': score, 'access_groups': groups})
            hits = sorted(hits, key=lambda x: x['score'], reverse=True)[:max(1, min(req.top_k, 10))]
        if any(injection(hit.get('text', '')) for hit in hits):
            result = {'query_id': query_id, 'status': 'injection_rejected', 'hits': [], 'escalation_reason': 'document_prompt_injection'}
        elif not hits or hits[0]['score'] < 0.12:
            result = {'query_id': query_id, 'status': 'no_evidence', 'hits': [], 'escalation_reason': 'retrieval_threshold'}
        else:
            result = {'query_id': query_id, 'status': 'retrieved', 'hits': hits, 'escalation_reason': None}
    latency = int((datetime.now(timezone.utc) - started).total_seconds() * 1000)
    if write_log:
        with connect(DB_PATH) as c:
            c.execute('INSERT INTO query_log(user_id,user_group,question,query_id,status,citations_json,latency_ms,created_at) VALUES (?,?,?,?,?,?,?,?)', (req.user_id, req.user_group, req.question, query_id, result['status'], json.dumps(result.get('hits', []), ensure_ascii=False), latency, utcnow()))
    return {**result, 'latency_ms': latency}


@APP.post('/v1/retrieve', dependencies=[Depends(authorize)])
def retrieve(req: Retrieval):
    return _retrieve(req)


@APP.post('/v1/answer/validate', dependencies=[Depends(authorize)])
def validate_answer(req: AnswerValidation):
    with connect(DB_PATH) as c:
        row = c.execute('SELECT * FROM query_log WHERE query_id=? ORDER BY id DESC LIMIT 1', (req.query_id,)).fetchone()
        hits = json.loads(row['citations_json'] or '[]') if row else []
        allowed = {x['chunk_id'] for x in hits}
    citations = [x for x in req.citation_chunk_ids if x in allowed]
    citation_details = [hit for hit in hits if hit.get('chunk_id') in citations]
    if req.status == 'answered' and not citations:
        status, reason = 'no_evidence', 'citation_validation'
    else:
        status, reason = req.status, req.escalation_reason
    return {'query_id': req.query_id, 'status': status, 'answer': req.answer if status == 'answered' else 'Нет подтверждённого ответа в доступной базе знаний. Вопрос передан ответственному.', 'citation_chunk_ids': citations, 'citations': citation_details, 'escalation_reason': reason}


@APP.post('/v1/query', dependencies=[Depends(authorize)])
def query(req: Query):
    retrieved = _retrieve(Retrieval(**req.model_dump()), write_log=False)
    if retrieved['status'] != 'retrieved':
        result = {'query_id': retrieved['query_id'], 'status': retrieved['status'], 'answer': 'В актуальной базе знаний нет подтверждённого ответа. Вопрос передан ответственному.', 'citations': [], 'escalation_reason': retrieved['escalation_reason']}
    else:
        hits = retrieved['hits']
        result = {'query_id': retrieved['query_id'], 'status': 'answered', 'answer': hits[0]['text'], 'citations': hits[:1], 'escalation_reason': None}
    with connect(DB_PATH) as c:
        c.execute('INSERT INTO query_log(user_id,user_group,question,query_id,status,citations_json,latency_ms,created_at) VALUES (?,?,?,?,?,?,?,?)', (req.user_id, req.user_group, req.question, result['query_id'], result['status'], json.dumps(result.get('citations', []), ensure_ascii=False), retrieved['latency_ms'], utcnow()))
    return {**result, 'latency_ms': retrieved['latency_ms']}


@APP.post('/v1/feedback', dependencies=[Depends(authorize)])
def feedback(req: Feedback):
    with connect(DB_PATH) as c:
        c.execute('INSERT INTO feedback(query_id,rating,comment,created_at) VALUES (?,?,?,?)', (req.query_id, req.rating, req.comment, utcnow()))
    return {'ok': True, 'query_id': req.query_id}


@APP.get('/v1/metrics', dependencies=[Depends(authorize)])
def metrics():
    with connect(DB_PATH) as c:
        return {'documents_active': c.execute("SELECT COUNT(*) FROM documents WHERE status='active'").fetchone()[0], 'chunks_active': c.execute('SELECT COUNT(*) FROM chunks WHERE active=1').fetchone()[0], 'queries': c.execute('SELECT COUNT(*) FROM query_log').fetchone()[0], 'answered': c.execute("SELECT COUNT(*) FROM query_log WHERE status='answered'").fetchone()[0], 'no_evidence': c.execute("SELECT COUNT(*) FROM query_log WHERE status='no_evidence'").fetchone()[0], 'injection_rejected': c.execute("SELECT COUNT(*) FROM query_log WHERE status='injection_rejected'").fetchone()[0], 'active_versions': c.execute("SELECT COUNT(*) FROM documents WHERE status='active'").fetchone()[0]}
