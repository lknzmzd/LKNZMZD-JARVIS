from __future__ import annotations

from typing import Any
import os

from jarvis.memory.object_location_memory import answer_object_location
from personal_intelligence import contextual_text, scope_active
from assistant import assistant_is_available, ask_text, assistant_status, last_text_provider
from runtime_health import collect_runtime_health, summarize_runtime_health
from jarvis.memory.semantic_memory import search_memory, remember_fact, semantic_memory_summary
from skill_registry import registry_summary
from state import load_state
from jarvis.intelligence.tool_intelligence import tool_intelligence_status, recommend_tools
from jarvis.intelligence.model_router import choose_model, classify_privacy
from jarvis.intelligence.intelligence_engine import analyze_command, direct_answer, intelligence_status, smart_offline_answer
from jarvis.memory.knowledge_engine import answer_question, knowledge_status, search_knowledge


def build_brain_context(query: str = '') -> dict[str, Any]:
    health = collect_runtime_health()
    registry = registry_summary()
    return {
        'state': load_state(),
        'runtime': summarize_runtime_health(health),
        'memory_hits': search_memory(query, limit=5, min_score=0.01) if query else [],
        'semantic_memory': semantic_memory_summary(),
        'skills': {
            'skill_count': registry['skill_count'],
            'function_count': registry['function_count'],
        },
        'assistant': assistant_status(),
        'tool_intelligence': tool_intelligence_status(),
        'tool_recommendations': recommend_tools(query, limit=5) if query else [],
        'model_route': choose_model(query),
        'intelligence': analyze_command(query, include_memory=False) if query else intelligence_status(),
        'knowledge': {
            'status': knowledge_status(),
            'hits': search_knowledge(query, limit=5) if query else [],
        },
    }


def brain_status() -> dict[str, Any]:
    ctx = build_brain_context('')
    return {
        'assistant_ready': ctx['runtime'].get('assistant_ready'),
        'dashboard_ready': ctx['runtime'].get('dashboard_ready'),
        'voice_ready': ctx['runtime'].get('voice_ready'),
        'vision_ready': ctx['runtime'].get('vision_ready'),
        'semantic_memory_items': ctx['semantic_memory'].get('count'),
        'skills': ctx['skills'],
        'intelligence': ctx.get('intelligence', {}),
        'knowledge': ctx.get('knowledge', {}).get('status', {}),
    }


def think(query: str) -> str:
    query = str(query).strip()
    if not query:
        return 'Ask me something to analyze.'
    local_memory = answer_object_location(query)
    if local_memory is not None:
        return local_memory
    direct = direct_answer(query)
    if direct:
        if scope_active():
            return direct
        try:
            remember_fact(
                f'Operator asked: {query} | Jarvis answered: {direct[:500]}',
                source='agent_brain',
                tags=['conversation', 'direct'],
                importance=0.2,
            )
        except Exception:
            pass
        return direct

    local_knowledge = answer_question(query)
    if local_knowledge.get('answered') and float(local_knowledge.get('confidence', 0)) >= 0.36:
        answer = str(local_knowledge.get('answer', '')).strip()
        if scope_active():
            return answer
        try:
            remember_fact(
                f'Operator asked: {query} | Jarvis answered from local knowledge: {answer[:500]}',
                source='agent_brain',
                tags=['conversation', 'knowledge'],
                importance=0.22,
            )
        except Exception:
            pass
        return answer

    # Successful cloud and local-model answers need no legacy context snapshot.
    # The fallback reads only what it needs; scoped requests must not surface shared memory.
    def fallback(error=None):
        ctx = {'runtime': summarize_runtime_health(collect_runtime_health()),
               'memory_hits': [] if scope_active() or classify_privacy(query)['private']
               else search_memory(query, limit=3, min_score=0.01)}
        return _offline_answer(query, ctx, cloud_error=error)

    if assistant_is_available() and not classify_privacy(query)['private']:
        try:
            answer = contextual_text(query, instructions='Match the requested level of detail. Provide advice only; do not execute actions.', ask=ask_text)
            provider = last_text_provider()
            if provider:
                answer = f'[{"Nemotron 3 Ultra" if provider == "nvidia" else "OpenAI"}] {answer}'
        except Exception as exc:
            answer = fallback(type(exc).__name__)
    elif os.getenv('JARVIS_OLLAMA_MODEL','').strip() and os.getenv('JARVIS_AUTO_LOCAL','1').lower() not in {'0','false','no','off'}:
        # Only the general-answer brain reaches here, after deterministic answers.
        # No tool, runtime, memory or camera payload is sent to Ollama.
        from jarvis.intelligence.local_inference import local_chat
        candidate = local_chat(query)
        answer = candidate if candidate.startswith('[Local Ollama:') else fallback()
    else:
        answer = fallback()
    if scope_active():
        return answer
    try:
        remember_fact(
            f'Operator asked: {query} | Jarvis answered: {answer[:500]}',
            source='agent_brain',
            tags=['conversation'],
            importance=0.25,
        )
    except Exception:
        pass
    return answer


def _offline_answer(query: str, ctx: dict[str, Any], cloud_error: str | None = None) -> str:
    local = answer_question(query)
    if local.get('answered'):
        prefix = 'Cloud brain is unavailable, so I am answering from the V10.7 local knowledge pack. ' if cloud_error else ''
        return prefix + str(local.get('answer', '')).strip()
    smart = smart_offline_answer(query)
    if smart and 'I understand the request' not in smart:
        if cloud_error:
            return 'Cloud brain is unavailable, so I am answering with local intelligence mode. ' + smart
        return smart
    hits = ctx.get('memory_hits') or []
    status = ctx.get('runtime', {})
    parts = []
    if cloud_error:
        parts.append('Cloud brain is unavailable, so I am answering with local brain mode.')
    elif hits and not scope_active() and not classify_privacy(query)['private']:
        parts.append('I found related memory: ' + ' | '.join(h.get('text', '') for h in hits[:3]))
    else:
        parts.append('I am running in offline brain mode because cloud reasoning is unavailable or the request is private.')
    parts.append(
        f"Current readiness: dashboard={status.get('dashboard_ready')}, voice={status.get('voice_ready')}, "
        f"vision={status.get('vision_ready')}, hardware={status.get('hardware_ready')}."
    )
    parts.append(
        'For direct control, use commands like: security status, show memory, skill registry, '
        'intelligence status, analyze command, tool intelligence status, search tools, calculate 12*7, generate password, autonomy status, '
        'run routines, or dashboard quick actions.'
    )
    return ' '.join(parts)
