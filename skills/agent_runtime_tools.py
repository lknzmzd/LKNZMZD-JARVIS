from __future__ import annotations

import json
from typing import Any

from agent_runtime import (
    annotate_plan,
    classify_step_risk,
    execute_agent_command,
    plan_max_risk,
    summarize_agent_result,
)
from bootstrap import bootstrap_status, ensure_runtime_files
from jarvis.memory.execution_memory import execution_summary, last_execution, recent_executions
from memory_index import build_memory_context, search_memory as search_memory_index
from plugin_registry import list_plugins, plugin_catalog_text, register_plugin, run_plugin
from safe_executor import execute_action, ExecutionContext
from jarvis_config import startup_summary


def agent_runtime_status() -> dict[str, Any]:
    return {
        "runtime_files": bootstrap_status(),
        "config": startup_summary(),
        "executions": execution_summary(limit=50),
        "plugins": list_plugins(False),
    }


def agent_plan(command: str) -> str:
    result = execute_agent_command(command, dry_run=True, source="agent_runtime_skill")
    return summarize_agent_result(result)


def agent_execute(command: str, approved: bool = False) -> str:
    result = execute_agent_command(command, dry_run=False, approved=approved, source="agent_runtime_skill")
    return summarize_agent_result(result)


def agent_execute_approved(command: str) -> str:
    return agent_execute(command, approved=True)


def agent_recent_executions(limit: int = 10) -> str:
    items = recent_executions(limit=limit)
    if not items:
        return "No agent executions recorded yet."
    lines = []
    for item in items[-limit:]:
        lines.append(f"{item.get('timestamp_iso')} status={item.get('status')} command={item.get('command')}")
    return "\n".join(lines)


def agent_last_execution() -> str:
    item = last_execution()
    if not item:
        return "No agent executions recorded yet."
    return json.dumps(item, indent=2, ensure_ascii=False)


def bootstrap_runtime_status() -> str:
    return json.dumps(bootstrap_status(), indent=2, ensure_ascii=False)


def bootstrap_runtime_files() -> str:
    return json.dumps(ensure_runtime_files(), indent=2, ensure_ascii=False)


def memory_index_search(query: str, limit: int = 8) -> str:
    results = search_memory_index(query, limit=limit)
    if not results:
        return f"No indexed memory hits for: {query}"
    lines = []
    for item in results:
        snippet = str(item.get("content", "")).replace("\n", " ")[:240]
        lines.append(f"[{item.get('source')}] {item.get('title')} score={item.get('score')}: {snippet}")
    return "\n".join(lines)


def memory_index_context(query: str, limit: int = 5) -> str:
    context = build_memory_context(query, limit=limit)
    return context or f"No indexed memory context found for: {query}"


def plugin_list() -> str:
    return plugin_catalog_text() or "No plugins registered."


def plugin_run(name: str) -> str:
    result = run_plugin(name)
    return json.dumps(result, indent=2, ensure_ascii=False)


def config_status() -> str:
    return json.dumps(startup_summary(), indent=2, ensure_ascii=False)


def safe_executor_status() -> dict[str, Any]:
    sample = execute_action("status_check", lambda: "ok", ctx=ExecutionContext(source="safe_executor_status"))
    return {"config": startup_summary(), "sample": sample.to_dict()}
