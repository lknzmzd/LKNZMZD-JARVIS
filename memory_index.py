from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Tuple

from events import read_events
from json_store import load_json
from memory import get_note_entries, load_memory, load_tasks

_WORD_RE = re.compile(r"[a-zA-Z0-9_\-]{2,}")


def _tokens(text: str) -> set[str]:
    return {m.group(0).lower() for m in _WORD_RE.finditer(str(text or ""))}


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, dict):
        parts = []
        for key, item in value.items():
            if key in {"embedding", "image", "image_data"}:
                continue
            parts.append(f"{key}: {_text(item)}")
        return " | ".join(parts)
    if isinstance(value, list):
        return " | ".join(_text(item) for item in value)
    return str(value)


def _doc(source: str, title: str, content: str, meta: Dict[str, Any] | None = None) -> Dict[str, Any]:
    return {"source": source, "title": title, "content": content.strip(), "meta": meta or {}}


def collect_memory_documents() -> List[Dict[str, Any]]:
    docs: List[Dict[str, Any]] = []

    for index, note in enumerate(get_note_entries(limit=500), start=1):
        text = str(note.get("text", "")).strip()
        if text:
            docs.append(_doc("memory.notes", f"note:{index}", text, note))

    memory = load_memory()
    for project_name, facts in memory.get("projects", {}).items():
        docs.append(_doc("memory.projects", str(project_name), _text(facts), {"project": project_name}))

    tasks = load_tasks().get("tasks", [])
    for index, task in enumerate(tasks, start=1):
        docs.append(_doc("tasks", f"task:{index}", _text(task), {"index": index}))

    knowledge = load_json("knowledge.json", {"qa_pairs": []})
    for index, pair in enumerate(knowledge.get("qa_pairs", []), start=1):
        q = str(pair.get("question", "")).strip()
        a = str(pair.get("answer", "")).strip()
        if q or a:
            docs.append(_doc("knowledge", q or f"qa:{index}", f"Q: {q}\nA: {a}", {"index": index}))

    for filename, root_key, source in [
        ("people.json", "people", "people"),
        ("objects.json", "objects", "objects"),
        ("tracked_objects.json", "tracked_objects", "tracked_objects"),
        ("devices.json", "devices", "devices"),
        ("room_state.json", None, "room_state"),
        ("preferences.json", "users", "preferences"),
        ("habits.json", "users", "habits"),
    ]:
        data = load_json(filename, {})
        if root_key and isinstance(data.get(root_key), dict):
            for name, item in data.get(root_key, {}).items():
                docs.append(_doc(source, str(name), _text(item), {"file": filename}))
        elif data:
            docs.append(_doc(source, filename, _text(data), {"file": filename}))

    for event in read_events(limit=200):
        docs.append(_doc("events", str(event.get("type", "event")), _text(event), {"event_id": event.get("event_id")}))

    return [d for d in docs if d.get("content")]


def _score(query: str, document: Dict[str, Any]) -> int:
    q = query.lower().strip()
    content = f"{document.get('title', '')}\n{document.get('content', '')}".lower()
    if not q:
        return 0
    score = 0
    if q in content:
        score += 12
    qt = _tokens(q)
    dt = _tokens(content)
    overlap = qt & dt
    score += len(overlap) * 3
    for token in qt:
        if any(token in d for d in dt):
            score += 1
    return score


def search_memory(query: str, limit: int = 8, min_score: int = 1) -> List[Dict[str, Any]]:
    results: List[Tuple[int, Dict[str, Any]]] = []
    for doc in collect_memory_documents():
        score = _score(query, doc)
        if score >= min_score:
            item = dict(doc)
            item["score"] = score
            results.append((score, item))
    results.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in results[: max(1, int(limit or 8))]]


def build_memory_context(query: str, limit: int = 5, max_chars: int = 1800) -> str:
    parts = []
    used = 0
    for item in search_memory(query, limit=limit):
        content = item.get("content", "").replace("\n", " ")
        snippet = content[:360]
        line = f"[{item.get('source')}] {item.get('title')}: {snippet}"
        if used + len(line) > max_chars:
            break
        parts.append(line)
        used += len(line)
    return "\n".join(parts)
