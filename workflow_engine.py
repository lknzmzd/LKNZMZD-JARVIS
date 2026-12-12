from __future__ import annotations

import time
import uuid
from typing import Any

from planner import make_plan

_LAST_WORKFLOW: dict[str, Any] | None = None


def build_workflow(command: str) -> dict[str, Any]:
    global _LAST_WORKFLOW
    steps = make_plan(command)
    workflow = {
        "id": str(uuid.uuid4()),
        "command": command,
        "created_at": time.time(),
        "step_count": len(steps),
        "steps": steps,
        "status": "planned",
    }
    _LAST_WORKFLOW = workflow
    return workflow


def workflow_status() -> dict[str, Any]:
    return {
        "engine": "Jarvis V10.6 lightweight workflow engine",
        "last_workflow": _LAST_WORKFLOW,
    }


def format_workflow(workflow: dict[str, Any]) -> str:
    parts = [f"Workflow {workflow.get('id')} planned for: {workflow.get('command')}"]
    for step in workflow.get("steps", []):
        parts.append(f"{step.get('step_number')}. {step.get('text')} [{step.get('type')} -> {step.get('action')}]")
    return " | ".join(parts)
