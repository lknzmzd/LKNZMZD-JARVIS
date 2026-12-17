from __future__ import annotations
import os
from typing import Any
from assistant import assistant_is_available, assistant_status, vision_is_available, camera_vision_provider
from jarvis.intelligence.ai_privacy import PRIVATE_TOPICS, classify_privacy
from runtime_health import collect_runtime_health, summarize_runtime_health


def model_policy() -> dict[str, Any]:
    status = assistant_status()
    return {'local_first': True, 'cloud_enabled': status['available'], 'cloud_model': status['text_model'],
            'local_model': os.getenv('JARVIS_LOCAL_MODEL', 'local/offline-brain'),
            'private_topics': PRIVATE_TOPICS, 'cloud_allowed_for': ['general_chat','coding_help','summarization','non_private_planning'],
            'cloud_context': 'explicit user text only; heuristic privacy filter, not DLP'}


def classify_model_need(command: str) -> dict[str, Any]:
    text = str(command or '').lower()
    heavy = any(word in text for word in ('analyze','compare','research','write','code','debug','explain','strategy','plan'))
    vision = any(word in text for word in ('image','camera','screen','screenshot','see','look'))
    tool = any(word in text for word in ('open','play','lock','unlock','turn on','turn off','run','search','calculate','convert'))
    return {'needs_cloud_reasoning': bool(heavy and assistant_is_available()), 'needs_vision': vision, 'needs_tool': tool,
            'complexity': 'high' if heavy else 'medium' if tool or vision else 'low'}


def choose_model(command: str = '') -> dict[str, Any]:
    status = assistant_status()
    health = summarize_runtime_health(collect_runtime_health())
    need = classify_model_need(command)
    privacy = classify_privacy(command)
    policy = model_policy()
    selected = policy['local_model']
    route = 'local_first'
    if command.strip().lower().startswith('local chat:'):
        selected = os.getenv('JARVIS_OLLAMA_MODEL','not configured'); route = 'local_ollama'
    elif command.strip().lower().startswith('chat:'):
        if privacy['private']:
            route = 'local_private'
        elif status['available']:
            selected = status['text_model']; route = 'cloud_reasoning'
    elif need['needs_vision'] and camera_vision_provider() and any(word in command.lower() for word in ('camera','webcam','what do you see','what can you see','my shirt')):
        selected = status.get('camera_vision_model') or 'unavailable'; route = 'cloud_camera_if_requested'
    elif privacy['private']:
        route = 'local_private'
        if os.getenv('JARVIS_OLLAMA_MODEL','').strip() and os.getenv('JARVIS_AUTO_LOCAL','1').lower() not in {'0','false','no','off'}:
            selected = os.getenv('JARVIS_OLLAMA_MODEL'); route = 'local_private_ollama_if_needed'
    elif need['needs_vision'] and health.get('vision_ready') and vision_is_available():
        selected = status['vision_model']; route = 'cloud_vision'
    elif command.strip() and status['available']:
        selected = status['text_model']; route = 'cloud_reasoning'
    elif command.strip() and os.getenv('JARVIS_OLLAMA_MODEL','').strip() and os.getenv('JARVIS_AUTO_LOCAL','1').lower() not in {'0','false','no','off'}:
        selected = os.getenv('JARVIS_OLLAMA_MODEL'); route = 'local_ollama_if_needed'
    return {'selected_model': selected, 'route': route, 'assistant_available': status['available'],
            'assistant_status': status, 'runtime': health, 'need': need, 'privacy': privacy, 'policy': policy,
            'note': 'Advisory prediction; explicit mode, verified local memory, camera opt-in and existing tool rules take precedence. Actual provider is reported in request telemetry.'}


def model_router_status(command: str = '') -> dict[str, Any]:
    status = assistant_status()
    return {'router': 'Jarvis V10.12 multi-provider model router', 'default_text_model': status['text_model'],
            'default_vision_model': status['vision_model'], 'local_model': os.getenv('JARVIS_LOCAL_MODEL', 'local/offline-brain'),
            'providers': status, 'selection': choose_model(command)}
