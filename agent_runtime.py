from __future__ import annotations

import uuid
import time
from typing import Any, Dict, List, Tuple

from audit_log import add_audit_entry
from bootstrap import ensure_runtime_files
from events import emit_event
from jarvis.memory.execution_memory import record_execution
from json_store import load_json
from planner import make_plan
from router import route_step

RISK_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}
HIGH_RISK_ACTIONS = {
    "unlock_door",
    "disable_security",
    "clear_security_alerts",
    "clear_audit_log",
    "execute_execution_graph",
    "build_and_execute_graph",
}
MEDIUM_RISK_ACTIONS = {
    "lights_on",
    "lights_off",
    "observer_focus",
    "observer_scan",
    "observer_alert",
    "start_autonomy",
    "stop_autonomy",
    "enable_security",
    "lock_door",
    "connect_hardware",
    "disconnect_hardware",
}
CRITICAL_TEXT_MARKERS = [
    "unlock door",
    "open door",
    "disarm security",
    "disable security",
    "clear audit",
    "delete",
    "remove all",
    "factory reset",
]


def _runtime_config() -> Dict[str, Any]:
    config = load_json("agent_runtime.json", {})
    if not isinstance(config, dict):
        config = {}
    return {
        "enabled": bool(config.get("enabled", True)),
        "approval_required_for": config.get("approval_required_for", ["high", "critical"]),
        "max_steps_per_command": int(config.get("max_steps_per_command", 8) or 8),
        "dry_run_default": bool(config.get("dry_run_default", False)),
    }


def classify_step_risk(step: Dict[str, Any]) -> Dict[str, Any]:
    action = str(step.get("action") or "").strip().lower()
    text = str(step.get("text") or "").strip().lower()
    step_type = str(step.get("type") or "general").strip().lower()

    read_only_markers = ("status", "summary", "list", "show", "get", "recent", "where_is", "history", "confidence")
    if action and any(marker in action for marker in read_only_markers):
        return {"level": "low", "reason": "read-only inspection"}

    if action in HIGH_RISK_ACTIONS or any(marker in text for marker in CRITICAL_TEXT_MARKERS):
        level = "critical" if action == "unlock_door" or "unlock door" in text else "high"
        return {"level": level, "reason": "physical/security/destructive action"}

    if action in MEDIUM_RISK_ACTIONS or step_type in {"door", "security", "hardware", "autonomy", "lighting", "behavior"}:
        return {"level": "medium", "reason": "state-changing action"}

    if step_type in {"memory", "knowledge", "preferences", "habits", "context_adaptation", "routines"}:
        return {"level": "medium", "reason": "persistent state mutation possible"}

    return {"level": "low", "reason": "read-only or conversational"}


def annotate_plan(plan: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    annotated = []
    for index, step in enumerate(plan, start=1):
        item = dict(step)
        item.setdefault("step_number", index)
        item["risk"] = classify_step_risk(item)
        annotated.append(item)
    return annotated


def plan_max_risk(plan: List[Dict[str, Any]]) -> str:
    max_level = "low"
    for step in plan:
        level = step.get("risk", {}).get("level") or classify_step_risk(step)["level"]
        if RISK_ORDER.get(level, 0) > RISK_ORDER.get(max_level, 0):
            max_level = level
    return max_level


def approval_required(plan: List[Dict[str, Any]], config: Dict[str, Any] | None = None) -> bool:
    cfg = config or _runtime_config()
    required_levels = set(cfg.get("approval_required_for", ["high", "critical"]))
    return plan_max_risk(plan) in required_levels


def _validate_plan(plan: List[Dict[str, Any]], max_steps: int) -> Tuple[List[Dict[str, Any]], List[str]]:
    warnings: List[str] = []
    if len(plan) > max_steps:
        warnings.append(f"Plan truncated from {len(plan)} to {max_steps} steps.")
        plan = plan[:max_steps]
    clean: List[Dict[str, Any]] = []
    for index, step in enumerate(plan, start=1):
        if not isinstance(step, dict):
            warnings.append(f"Dropped non-dict step at position {index}.")
            continue
        text = str(step.get("text") or step.get("step") or "").strip()
        if not text:
            warnings.append(f"Dropped empty step at position {index}.")
            continue
        item = dict(step)
        item["text"] = text
        item.setdefault("step_number", index)
        item.setdefault("type", "general")
        item.setdefault("args", {})
        item.setdefault("depends_on", [])
        clean.append(item)
    return annotate_plan(clean), warnings


def _step_result_status(result: Any) -> str:
    text = str(result or "").lower()
    if "blocked by policy" in text or "approval required" in text or "not allowed" in text or "denied" in text:
        return "blocked"
    if text.startswith("no router match"):
        return "unmatched"
    return "success"


def execute_agent_command(command: str, *, dry_run: bool | None = None, approved: bool = False, source: str = "agent_runtime") -> Dict[str, Any]:
    ensure_runtime_files()
    cfg = _runtime_config()
    command = str(command or "").strip()
    command_id = str(uuid.uuid4())
    started = time.time()

    if dry_run is None:
        dry_run = cfg["dry_run_default"]

    if not command:
        return {"ok": False, "status": "error", "error": "Command is empty.", "command_id": command_id}

    raw_plan = make_plan(command)
    plan, warnings = _validate_plan(raw_plan, max_steps=cfg["max_steps_per_command"])
    max_risk = plan_max_risk(plan)
    needs_approval = approval_required(plan, cfg)

    base = {
        "command_id": command_id,
        "command": command,
        "plan": plan,
        "warnings": warnings,
        "max_risk": max_risk,
        "approval_required": needs_approval,
        "approved": approved,
        "dry_run": dry_run,
        "source": source,
    }

    emit_event("agent.plan_created", base, source=source, command_id=command_id)

    if dry_run:
        result = {"ok": True, "status": "planned", **base, "step_results": []}
        record_execution(result)
        return result

    if needs_approval and not approved:
        result = {
            "ok": False,
            "status": "blocked",
            **base,
            "error": f"Approval required for {max_risk}-risk plan.",
            "step_results": [],
            "duration_ms": int((time.time() - started) * 1000),
        }
        emit_event("agent.execution_blocked", result, source=source, level="warning", command_id=command_id)
        add_audit_entry("agent", "approval_gate", "blocked", result["error"], result, severity="warning")
        record_execution(result)
        return result

    step_results = []
    status = "completed"
    for step in plan:
        step_started = time.time()
        try:
            result_text = route_step(step)
            step_status = _step_result_status(result_text)
            if step_status in {"blocked", "unmatched"} and status == "completed":
                status = step_status
            record = {
                "step_number": step.get("step_number"),
                "text": step.get("text"),
                "type": step.get("type"),
                "action": step.get("action"),
                "risk": step.get("risk"),
                "status": step_status,
                "result": result_text,
                "duration_ms": int((time.time() - step_started) * 1000),
            }
        except Exception as exc:
            status = "failed"
            record = {
                "step_number": step.get("step_number"),
                "text": step.get("text"),
                "type": step.get("type"),
                "action": step.get("action"),
                "risk": step.get("risk"),
                "status": "error",
                "error": str(exc),
                "duration_ms": int((time.time() - step_started) * 1000),
            }
        step_results.append(record)
        emit_event("agent.step_finished", {**record, "command_id": command_id}, source=source, command_id=command_id, level="error" if record["status"] == "error" else "info")
        if record["status"] in {"blocked", "error"}:
            break

    final = {
        "ok": status == "completed",
        "status": status,
        **base,
        "step_results": step_results,
        "duration_ms": int((time.time() - started) * 1000),
    }
    emit_event("agent.execution_finished", final, source=source, command_id=command_id, level="error" if status == "failed" else "info")
    add_audit_entry("agent", "execute_command", "executed" if final["ok"] else status, f"agent command finished: {command}", final, severity="info" if final["ok"] else "warning")
    record_execution(final)
    return final


def summarize_agent_result(result: Dict[str, Any]) -> str:
    status = result.get("status")
    if status == "planned":
        lines = [f"Planned {len(result.get('plan', []))} step(s). Max risk: {result.get('max_risk')}."]
        if result.get("approval_required"):
            lines.append("Approval is required before execution.")
        for step in result.get("plan", []):
            risk = step.get("risk", {}).get("level", "low")
            lines.append(f"{step.get('step_number')}. [{risk}] {step.get('text')} -> {step.get('action')}")
        return "\n".join(lines)

    if status == "blocked":
        return result.get("error") or "Execution blocked."

    if status == "completed":
        step_results = result.get("step_results", [])
        if len(step_results) == 1:
            return str(step_results[0].get("result"))
        return "Done. " + " | ".join(f"Step {s.get('step_number')}: {s.get('result', s.get('status'))}" for s in step_results)

    return f"Execution {status}: " + str(result.get("error") or result.get("step_results") or "unknown")
