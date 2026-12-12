"""Mandatory safe execution layer for JARVIS.

Drop this into your JARVIS root as `safe_executor.py`.
Then route hardware/device/autonomy actions through `execute_action()` instead of calling
hardware functions directly.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional

try:
    from jarvis_config import CONFIG
except Exception:  # fallback if file has not been added yet
    class _Fallback:
        simulation_mode = True
        hardware_enabled = False
        allow_door_unlock = False
        allow_servo_motion = False
        allow_lights = True
        require_confirmation_for_dangerous = True
        default_cooldown_seconds = 2
    CONFIG = _Fallback()

try:
    from events import emit_event
except Exception:
    def emit_event(event_type: str, payload: Optional[Dict[str, Any]] = None, source: str = "safe_executor", level: str = "info", **_: Any) -> Dict[str, Any]:
        return {"type": event_type, "payload": payload or {}, "source": source, "level": level}

try:
    from audit_log import add_audit_entry
except Exception:
    def add_audit_entry(category: str, action: str, result: str, explanation: str, context: Optional[Dict[str, Any]] = None, **_: Any) -> Dict[str, Any]:
        return {"category": category, "action": action, "result": result, "explanation": explanation, "context": context or {}}


DANGEROUS_ACTIONS = {
    "door_unlock",
    "security_disable",
    "raw_hardware_command",
    "observer_servo_move",
    "servo_move",
}

CAPABILITY_SWITCHES = {
    "door_unlock": "allow_door_unlock",
    "servo_move": "allow_servo_motion",
    "observer_servo_move": "allow_servo_motion",
    "lights_on": "allow_lights",
    "lights_off": "allow_lights",
}

_last_execution: Dict[str, float] = {}


@dataclass
class ExecutionContext:
    actor: str = "system"
    session_id: Optional[str] = None
    command_id: Optional[str] = None
    source: str = "router"
    confirmed: bool = False
    manual_override: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionResult:
    allowed: bool
    simulated: bool
    action: str
    result: Any = None
    reason: str = ""
    elapsed_ms: int = 0
    context: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "allowed": self.allowed,
            "simulated": self.simulated,
            "action": self.action,
            "result": self.result,
            "reason": self.reason,
            "elapsed_ms": self.elapsed_ms,
            "context": self.context,
        }


def _cooldown_blocked(action: str, seconds: int) -> bool:
    now = time.time()
    last = _last_execution.get(action)
    if last is None:
        return False
    return now - last < seconds


def _capability_allowed(action: str) -> tuple[bool, str]:
    switch_name = CAPABILITY_SWITCHES.get(action)
    if not switch_name:
        return True, "no capability switch required"
    enabled = bool(getattr(CONFIG, switch_name, False))
    if enabled:
        return True, f"capability switch enabled: {switch_name}"
    return False, f"capability switch disabled: {switch_name}"


def _simulation_result(action: str, kwargs: Dict[str, Any]) -> str:
    return f"SIMULATED: {action} {kwargs}"


def execute_action(
    action: str,
    fn: Callable[..., Any],
    *,
    ctx: Optional[ExecutionContext] = None,
    cooldown_seconds: Optional[int] = None,
    dangerous: Optional[bool] = None,
    **kwargs: Any,
) -> ExecutionResult:
    """Validate, simulate or execute an action with audit/events.

    Use this for all device/hardware/security/autonomy actions.
    """
    started = time.time()
    ctx = ctx or ExecutionContext()
    dangerous = action in DANGEROUS_ACTIONS if dangerous is None else dangerous
    cooldown_seconds = CONFIG.default_cooldown_seconds if cooldown_seconds is None else int(cooldown_seconds)

    base_context = {
        "actor": ctx.actor,
        "session_id": ctx.session_id,
        "command_id": ctx.command_id,
        "source": ctx.source,
        "confirmed": ctx.confirmed,
        "manual_override": ctx.manual_override,
        "dangerous": dangerous,
        "kwargs": kwargs,
        **ctx.metadata,
    }

    if _cooldown_blocked(action, cooldown_seconds):
        reason = f"cooldown active for {cooldown_seconds}s"
        add_audit_entry("execution", action, "blocked", reason, base_context, severity="warning")
        emit_event("execution.blocked", {"action": action, "reason": reason, **base_context}, source="safe_executor", level="warning")
        return ExecutionResult(False, False, action, None, reason, int((time.time() - started) * 1000), base_context)

    capability_ok, capability_reason = _capability_allowed(action)
    if not capability_ok and not ctx.manual_override:
        add_audit_entry("execution", action, "blocked", capability_reason, base_context, severity="warning")
        emit_event("execution.blocked", {"action": action, "reason": capability_reason, **base_context}, source="safe_executor", level="warning")
        return ExecutionResult(False, False, action, None, capability_reason, int((time.time() - started) * 1000), base_context)

    if dangerous and CONFIG.require_confirmation_for_dangerous and not ctx.confirmed and not ctx.manual_override:
        reason = "confirmation required for dangerous action"
        add_audit_entry("execution", action, "blocked", reason, base_context, severity="warning")
        emit_event("execution.confirmation_required", {"action": action, **base_context}, source="safe_executor", level="warning")
        return ExecutionResult(False, False, action, None, reason, int((time.time() - started) * 1000), base_context)

    simulated = bool(CONFIG.simulation_mode or not CONFIG.hardware_enabled)
    try:
        if simulated:
            result = _simulation_result(action, kwargs)
        else:
            result = fn(**kwargs)

        _last_execution[action] = time.time()
        add_audit_entry("execution", action, "simulated" if simulated else "executed", "action completed through safe executor", {**base_context, "result": result})
        emit_event("execution.completed", {"action": action, "simulated": simulated, "result": str(result), **base_context}, source="safe_executor")
        return ExecutionResult(True, simulated, action, result, "ok", int((time.time() - started) * 1000), base_context)
    except Exception as exc:
        reason = f"execution failed: {exc}"
        add_audit_entry("execution", action, "failed", reason, base_context, severity="error")
        emit_event("execution.failed", {"action": action, "reason": reason, **base_context}, source="safe_executor", level="error")
        return ExecutionResult(False, simulated, action, None, reason, int((time.time() - started) * 1000), base_context)
