from __future__ import annotations

import math
import re
import uuid
from pathlib import Path
from typing import Any

from storage import load_json, save_json, now_iso, now_ts

MEMORY_FILE = Path('data/semantic_memory.json')
TOKEN_RE = re.compile(r"[a-zA-Z0-9_']+")
STOPWORDS = {
    'the','a','an','and','or','to','of','in','on','for','with','is','are','was','were','be','by','it','this','that',
    'my','your','you','i','me','we','our','as','at','from','about','what','show','tell','please','jarvis'
}


def _default() -> dict[str, Any]:
    return {'items': [], 'meta': {'created_at': now_ts(), 'created_at_iso': now_iso(), 'version': 1}}


def _tokens(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text or '') if len(t) > 1 and t.lower() not in STOPWORDS]


def _vector(text: str) -> dict[str, float]:
    counts: dict[str, float] = {}
    for token in _tokens(text):
        counts[token] = counts.get(token, 0.0) + 1.0
    norm = math.sqrt(sum(v * v for v in counts.values())) or 1.0
    return {k: v / norm for k, v in counts.items()}


def _cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if not a or not b:
        return 0.0
    small, big = (a, b) if len(a) <= len(b) else (b, a)
    return sum(v * big.get(k, 0.0) for k, v in small.items())


def load_semantic_memory() -> dict[str, Any]:
    data = load_json(MEMORY_FILE, _default())
    if not isinstance(data, dict):
        return _default()
    data.setdefault('items', [])
    data.setdefault('meta', {})
    return data


def remember_fact(text: str, *, source: str = 'user', tags: list[str] | None = None, importance: float = 0.5) -> dict[str, Any]:
    text = str(text).strip()
    if not text:
        raise ValueError('Cannot remember an empty fact')
    data = load_semantic_memory()
    item = {
        'id': str(uuid.uuid4()),
        'text': text,
        'source': source,
        'tags': sorted(set(tags or [])),
        'importance': max(0.0, min(1.0, float(importance))),
        'created_at': now_ts(),
        'created_at_iso': now_iso(),
        'updated_at': now_ts(),
        'updated_at_iso': now_iso(),
        'vector': _vector(text),
    }
    data['items'].append(item)
    data['meta']['updated_at'] = now_ts()
    data['meta']['updated_at_iso'] = now_iso()
    save_json(MEMORY_FILE, data)
    return {k: v for k, v in item.items() if k != 'vector'}


def search_memory(query: str, *, limit: int = 5, min_score: float = 0.05) -> list[dict[str, Any]]:
    qv = _vector(query)
    data = load_semantic_memory()
    scored = []
    for item in data.get('items', []):
        score = _cosine(qv, item.get('vector') or _vector(item.get('text', '')))
        if score >= min_score:
            public = {k: v for k, v in item.items() if k != 'vector'}
            public['score'] = round(score, 4)
            scored.append(public)
    scored.sort(key=lambda x: (x.get('score', 0), x.get('importance', 0), x.get('updated_at', 0)), reverse=True)
    return scored[:max(1, int(limit))]


def recent_memory(limit: int = 10) -> list[dict[str, Any]]:
    data = load_semantic_memory()
    items = [{k: v for k, v in item.items() if k != 'vector'} for item in data.get('items', [])]
    items.sort(key=lambda x: x.get('created_at', 0), reverse=True)
    return items[:max(1, int(limit))]


def semantic_memory_summary() -> dict[str, Any]:
    data = load_semantic_memory()
    tags: dict[str, int] = {}
    for item in data.get('items', []):
        for tag in item.get('tags', []):
            tags[tag] = tags.get(tag, 0) + 1
    return {
        'count': len(data.get('items', [])),
        'top_tags': sorted(tags.items(), key=lambda x: x[1], reverse=True)[:10],
        'recent': recent_memory(5),
        'meta': data.get('meta', {}),
    }


def format_memory_results(items: list[dict[str, Any]]) -> str:
    if not items:
        return 'No matching semantic memory found.'
    parts = []
    for item in items:
        score = item.get('score')
        prefix = f"{item.get('created_at_iso', '')}"
        if score is not None:
            prefix += f" score={score}"
        parts.append(f"[{prefix}] {item.get('text', '')}")
    return 'Semantic memory: ' + ' | '.join(parts)
