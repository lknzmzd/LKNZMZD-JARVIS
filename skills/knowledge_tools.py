from __future__ import annotations

from typing import Any

from jarvis.memory.knowledge_engine import (
    add_local_knowledge,
    answer_question,
    format_knowledge_hits,
    knowledge_status,
    search_knowledge,
)


def knowledge_answer(question: str) -> str:
    """Answer a question from the local V10.7 knowledge pack when possible."""
    result = answer_question(question)
    if result.get('answered'):
        confidence = result.get('confidence', 0)
        title = result.get('title', 'local knowledge')
        return f"{result.get('answer')} [local knowledge: {title}, confidence={confidence}]"
    return result.get('message', 'No local knowledge answer found.')


def knowledge_search(query: str, limit: int = 8) -> str:
    """Search the local V10.7 knowledge pack."""
    return format_knowledge_hits(search_knowledge(query, limit=limit))


def knowledge_summary() -> dict[str, Any]:
    """Return local knowledge pack status and category counts."""
    return knowledge_status()


def knowledge_add(question: str, answer: str, category: str = 'operator_added') -> dict[str, Any]:
    """Add or update operator knowledge in data/knowledge.json."""
    return add_local_knowledge(question, answer, category)


def knowledge_categories() -> list[str]:
    """List available local knowledge categories."""
    return sorted(knowledge_status().get('categories', {}).keys())
