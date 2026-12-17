from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / 'data'
KNOWLEDGE_PACK_FILE = DATA_DIR / 'local_knowledge_pack.json'
USER_KNOWLEDGE_FILE = DATA_DIR / 'knowledge.json'

STOPWORDS = {
    'a','an','and','are','as','at','be','by','can','could','do','does','for','from','how','i','in','is','it','me','of','on','or','please','the','this','to','what','when','where','who','why','will','with','you','your','jarvis','tell','explain','about','give','show','make','my'
}


def _load_json(path: Path, default: Any) -> Any:
    try:
        if path.exists():
            return json.loads(path.read_text(encoding='utf-8'))
    except Exception:
        pass
    return default


def _save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')


def normalize_text(text: str) -> str:
    text = str(text or '').lower()
    text = re.sub(r"[^a-z0-9#+.\s-]", ' ', text)
    text = re.sub(r"\s+", ' ', text).strip()
    return text


def tokenize(text: str) -> list[str]:
    words = normalize_text(text).split()
    tokens: list[str] = []
    for word in words:
        word = word.strip('-')
        if len(word) < 2 or word in STOPWORDS:
            continue
        tokens.append(word)
    return tokens


def _entry_text(entry: dict[str, Any]) -> str:
    fields = [
        entry.get('question', ''),
        entry.get('title', ''),
        entry.get('answer', ''),
        ' '.join(entry.get('aliases', []) if isinstance(entry.get('aliases'), list) else []),
        ' '.join(entry.get('keywords', []) if isinstance(entry.get('keywords'), list) else []),
        entry.get('category', ''),
    ]
    return ' '.join(str(x) for x in fields if x)


def load_knowledge_pack() -> dict[str, Any]:
    data = _load_json(KNOWLEDGE_PACK_FILE, {})
    if not isinstance(data, dict):
        return {'version': '10.7', 'entries': []}
    data.setdefault('version', '10.7')
    data.setdefault('entries', [])
    return data


def load_user_qa_entries() -> list[dict[str, Any]]:
    data = _load_json(USER_KNOWLEDGE_FILE, {'qa_pairs': []})
    entries: list[dict[str, Any]] = []
    for index, item in enumerate(data.get('qa_pairs', []) if isinstance(data, dict) else []):
        if not isinstance(item, dict):
            continue
        question = str(item.get('question', '')).strip()
        answer = str(item.get('answer', '')).strip()
        if not question or not answer:
            continue
        entries.append({
            'id': f'user_qa_{index+1}',
            'category': 'user_saved_knowledge',
            'title': question,
            'question': question,
            'answer': answer,
            'keywords': tokenize(question),
            'source': 'data/knowledge.json',
            'confidence': 0.95,
        })
    return entries


def all_knowledge_entries() -> list[dict[str, Any]]:
    pack = load_knowledge_pack()
    entries = [item for item in pack.get('entries', []) if isinstance(item, dict)]
    return entries + load_user_qa_entries()


@dataclass
class KnowledgeHit:
    entry: dict[str, Any]
    score: float
    matched_terms: list[str]

    def as_dict(self) -> dict[str, Any]:
        item = dict(self.entry)
        item['score'] = round(float(self.score), 4)
        item['matched_terms'] = self.matched_terms
        return item


def _score_entry(query_tokens: list[str], query_text: str, entry: dict[str, Any]) -> KnowledgeHit | None:
    entry_text = normalize_text(_entry_text(entry))
    if not entry_text:
        return None
    entry_tokens = tokenize(entry_text)
    if not entry_tokens:
        return None

    q_counter = Counter(query_tokens)
    e_counter = Counter(entry_tokens)
    matched = sorted(set(q_counter) & set(e_counter))
    if not matched:
        # phrase/alias fallback for short queries
        aliases = entry.get('aliases', []) if isinstance(entry.get('aliases'), list) else []
        if any(normalize_text(alias) and normalize_text(alias) in query_text for alias in aliases):
            matched = [normalize_text(aliases[0])]
        else:
            return None

    overlap = sum(min(q_counter[t], e_counter[t]) for t in matched)
    coverage = overlap / max(1, len(query_tokens))
    density = overlap / max(1, len(set(entry_tokens)))
    exact_boost = 0.0
    question = normalize_text(entry.get('question', ''))
    title = normalize_text(entry.get('title', ''))
    if question and (question in query_text or query_text in question):
        exact_boost += 0.35
    if title and (title in query_text or query_text in title):
        exact_boost += 0.22
    keyword_boost = 0.0
    keywords = [normalize_text(k) for k in entry.get('keywords', [])] if isinstance(entry.get('keywords'), list) else []
    keyword_boost += min(0.20, 0.04 * sum(1 for k in keywords if k and k in query_text))
    base = (0.72 * coverage) + (0.18 * math.sqrt(density)) + exact_boost + keyword_boost
    return KnowledgeHit(entry=entry, score=min(1.0, base), matched_terms=matched[:12])


def search_knowledge(query: str, limit: int = 8, min_score: float = 0.12, category: str | None = None) -> list[dict[str, Any]]:
    query_text = normalize_text(query)
    query_tokens = tokenize(query_text)
    if not query_tokens and not query_text:
        return []
    hits: list[KnowledgeHit] = []
    for entry in all_knowledge_entries():
        if category and normalize_text(entry.get('category', '')) != normalize_text(category):
            continue
        hit = _score_entry(query_tokens or query_text.split(), query_text, entry)
        if hit and hit.score >= min_score:
            hits.append(hit)
    hits.sort(key=lambda h: h.score, reverse=True)
    return [h.as_dict() for h in hits[:limit]]


def answer_question(query: str, *, min_score: float = 0.22) -> dict[str, Any]:
    hits = search_knowledge(query, limit=5, min_score=min_score)
    if not hits:
        return {
            'answered': False,
            'answer': '',
            'confidence': 0.0,
            'sources': [],
            'message': 'No strong local knowledge match found.',
        }

    best = hits[0]
    answer = str(best.get('answer', '')).strip()
    confidence = float(best.get('score', 0.0))
    category = best.get('category', 'general')
    title = best.get('title') or best.get('question') or best.get('id')
    if confidence < min_score or not answer:
        return {
            'answered': False,
            'answer': '',
            'confidence': confidence,
            'sources': hits,
            'message': 'Local knowledge match was too weak.',
        }
    related = []
    for item in hits[1:4]:
        related_title = item.get('title') or item.get('question') or item.get('id')
        if related_title:
            related.append(str(related_title))
    prefix = ''
    if confidence < 0.42:
        prefix = 'I found a likely local knowledge match. '
    return {
        'answered': True,
        'answer': f"{prefix}{answer}",
        'confidence': round(confidence, 4),
        'category': category,
        'title': title,
        'related': related,
        'sources': hits,
    }


def knowledge_status() -> dict[str, Any]:
    entries = all_knowledge_entries()
    categories: dict[str, int] = {}
    for entry in entries:
        cat = str(entry.get('category', 'uncategorized'))
        categories[cat] = categories.get(cat, 0) + 1
    return {
        'version': '10.7',
        'pack_file': str(KNOWLEDGE_PACK_FILE.relative_to(PROJECT_ROOT)),
        'entries': len(entries),
        'categories': dict(sorted(categories.items())),
        'user_saved_entries': len(load_user_qa_entries()),
    }


def format_knowledge_hits(hits: list[dict[str, Any]]) -> str:
    if not hits:
        return 'No local knowledge matches found.'
    parts = []
    for hit in hits:
        title = hit.get('title') or hit.get('question') or hit.get('id')
        score = hit.get('score', 0)
        answer = str(hit.get('answer', '')).strip().replace('\n', ' ')
        if len(answer) > 220:
            answer = answer[:217] + '...'
        parts.append(f"[{score}] {title}: {answer}")
    return ' | '.join(parts)


def add_local_knowledge(question: str, answer: str, category: str = 'operator_added') -> dict[str, Any]:
    # Store operator-added knowledge in data/knowledge.json so it remains separate from the shipped pack.
    data = _load_json(USER_KNOWLEDGE_FILE, {'qa_pairs': []})
    if not isinstance(data, dict):
        data = {'qa_pairs': []}
    qa_pairs = data.setdefault('qa_pairs', [])
    question_norm = normalize_text(question)
    for item in qa_pairs:
        if normalize_text(item.get('question', '')) == question_norm:
            item['answer'] = answer
            item['category'] = category
            _save_json(USER_KNOWLEDGE_FILE, data)
            return {'updated': True, 'question': question, 'answer': answer, 'category': category}
    qa_pairs.append({'question': question, 'answer': answer, 'category': category})
    _save_json(USER_KNOWLEDGE_FILE, data)
    return {'created': True, 'question': question, 'answer': answer, 'category': category}
