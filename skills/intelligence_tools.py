from __future__ import annotations

from jarvis.intelligence.intelligence_engine import (
    analyze_command,
    build_task_plan,
    direct_answer,
    format_analysis,
    intelligence_status,
    rewrite_command,
    smart_offline_answer,
    suggest_next_actions,
)


def intelligence_analyze(command: str) -> str:
    """Analyze a command and explain intent, route, tools, and memory context."""
    return format_analysis(analyze_command(command))


def intelligence_status_summary() -> dict:
    """Return V10.6 intelligence status."""
    return intelligence_status()


def intelligence_rewrite(command: str) -> dict:
    """Rewrite/normalize a messy natural-language command."""
    return rewrite_command(command)


def intelligence_plan(command: str) -> dict:
    """Build an intent-aware task plan."""
    return build_task_plan(command)


def intelligence_suggest(command: str = "") -> list[dict]:
    """Suggest useful next commands."""
    return suggest_next_actions(command)


def intelligence_direct_answer(command: str) -> str:
    """Return a local direct answer when possible."""
    return direct_answer(command) or smart_offline_answer(command)
