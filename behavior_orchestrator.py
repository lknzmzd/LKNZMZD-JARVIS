from typing import Dict, Any, Callable

from room_state import infer_room_state
from security import is_security_enabled, is_quiet_hours_now, current_security_mode
from events import emit_event
from audit_log import add_audit_entry
from device_policy import evaluate_policy
from recovery_engine import execute_with_recovery
from skills.robotics import (
    observer_idle,
    observer_focus,
    observer_alert,
    observer_scan,
)


BEHAVIOR_REGISTRY: Dict[str, Callable[[], str]] = {
    "observer_idle": observer_idle,
    "observer_focus": observer_focus,
    "observer_alert": observer_alert,
    "observer_scan": observer_scan,
}


def _build_context() -> Dict[str, Any]:
    state = infer_room_state(hours=1.0)
    return {
        "room_state": state,
        "security_enabled": is_security_enabled(),
        "security_mode": current_security_mode(),
        "quiet_hours_now": is_quiet_hours_now(),
    }


def decide_behavior(context: Dict[str, Any]) -> Dict[str, Any]:
    state = context["room_state"]
    occupied = bool(state.get("occupied", False))
    room_activity = state.get("room_activity", "idle")
    entry_activity = state.get("entry_activity", "idle")
    desk_activity = state.get("desk_activity", "idle")
    quiet_hours_now = bool(context.get("quiet_hours_now", False))
    security_enabled = bool(context.get("security_enabled", False))
    security_mode = context.get("security_mode", "off")

    if security_enabled and entry_activity == "active":
        return {
            "behavior": "observer_alert",
            "reason": "security enabled and entry activity detected",
            "matched_rule": "security_entry_alert",
            "priority": 100,
            "confidence": 0.95,
        }

    if security_enabled and quiet_hours_now and occupied:
        return {
            "behavior": "observer_alert",
            "reason": "security enabled and occupied during quiet hours",
            "matched_rule": "security_quiet_hours_alert",
            "priority": 95,
            "confidence": 0.90,
        }

    if not occupied:
        return {
            "behavior": "observer_idle",
            "reason": "room not occupied",
            "matched_rule": "room_unoccupied_idle",
            "priority": 10,
            "confidence": 0.95,
        }

    if desk_activity == "active" and entry_activity == "idle":
        return {
            "behavior": "observer_focus",
            "reason": "desk activity detected",
            "matched_rule": "desk_focus",
            "priority": 70,
            "confidence": 0.90,
        }

    if room_activity == "mixed_activity":
        return {
            "behavior": "observer_scan",
            "reason": "multiple active zones detected",
            "matched_rule": "mixed_activity_scan",
            "priority": 60,
            "confidence": 0.85,
        }

    if room_activity == "entry_activity":
        if security_enabled:
            return {
                "behavior": "observer_alert",
                "reason": "entry activity detected while security is enabled",
                "matched_rule": "entry_activity_security_alert",
                "priority": 90,
                "confidence": 0.90,
            }

        return {
            "behavior": "observer_scan",
            "reason": "entry activity detected without security escalation",
            "matched_rule": "entry_activity_scan",
            "priority": 50,
            "confidence": 0.80,
        }

    if room_activity in {"general_presence", "occupied_low_activity"}:
        return {
            "behavior": "observer_idle",
            "reason": "general room presence without focused task",
            "matched_rule": "general_presence_idle",
            "priority": 20,
            "confidence": 0.75,
        }

    return {
        "behavior": "observer_idle",
        "reason": "fallback behavior",
        "matched_rule": "fallback_idle",
        "priority": 0,
        "confidence": 0.50,
    }


def _policy_action_name_for_behavior(behavior_name: str) -> str:
    return behavior_name


def execute_behavior(behavior_name: str) -> str:
    action = BEHAVIOR_REGISTRY.get(behavior_name)
    if not action:
        return f"unknown_behavior:{behavior_name}"
    return action()


def execute_behavior_with_governance(
    behavior_name: str,
    manual_override: bool = False,
    identity_name: str | None = None,
) -> Dict[str, Any]:
    policy_action = _policy_action_name_for_behavior(behavior_name)

    policy_result = evaluate_policy(
        action_name=policy_action,
        manual_override=manual_override,
        identity_name=identity_name,
    )

    if not policy_result.get("allowed", False):
        result = {
            "success": False,
            "behavior": behavior_name,
            "status": "blocked",
            "result": f"blocked by policy: {policy_result.get('reason', 'unknown reason')}",
            "policy": policy_result,
            "recovery": None,
        }

        add_audit_entry(
            "behavior",
            behavior_name,
            "blocked",
            f"behavior blocked by policy: {policy_result.get('reason', 'unknown reason')}",
            result,
            severity="warning",
        )

        emit_event(
            "behavior.blocked",
            result,
            source="behavior_orchestrator",
            level="warning",
        )

        return result

    recovery_result = execute_with_recovery(
        action_name=behavior_name,
        primary_callable=lambda: execute_behavior(behavior_name),
        fallback_registry=BEHAVIOR_REGISTRY,
    )

    final_status = "success" if recovery_result.get("success", False) else "failed"

    result = {
        "success": recovery_result.get("success", False),
        "behavior": behavior_name,
        "status": final_status,
        "result": recovery_result.get("result"),
        "policy": policy_result,
        "recovery": recovery_result,
    }

    add_audit_entry(
        "behavior",
        behavior_name,
        "success" if result["success"] else "failed",
        f"behavior execution completed with status {final_status}",
        result,
        severity="info" if result["success"] else "error",
    )

    emit_event(
        "behavior.executed",
        result,
        source="behavior_orchestrator",
        level="info" if result["success"] else "error",
    )

    return result


def orchestrate_behavior() -> Dict[str, Any]:
    context = _build_context()
    decision = decide_behavior(context)

    execution = execute_behavior_with_governance(decision["behavior"])

    payload = {
        "recommended_behavior": decision["behavior"],
        "reason": decision["reason"],
        "matched_rule": decision.get("matched_rule"),
        "priority": decision.get("priority"),
        "confidence": decision.get("confidence"),
        "execution_status": execution.get("status"),
        "execution_success": execution.get("success"),
        "execution_result": execution.get("result"),
        "policy": execution.get("policy"),
        "recovery": execution.get("recovery"),
        "room_state": context["room_state"],
        "security_enabled": context["security_enabled"],
        "security_mode": context["security_mode"],
        "quiet_hours_now": context["quiet_hours_now"],
    }

    emit_event(
        "behavior.orchestrated",
        payload,
        source="behavior_orchestrator"
    )

    return payload


def behavior_status() -> Dict[str, Any]:
    context = _build_context()
    decision = decide_behavior(context)

    policy_preview = evaluate_policy(
        action_name=_policy_action_name_for_behavior(decision["behavior"]),
        manual_override=False,
        identity_name=None,
    )

    return {
        "recommended_behavior": decision["behavior"],
        "reason": decision["reason"],
        "matched_rule": decision.get("matched_rule"),
        "priority": decision.get("priority"),
        "confidence": decision.get("confidence"),
        "policy_allowed": policy_preview.get("allowed"),
        "policy_reason": policy_preview.get("reason"),
        "room_state": context["room_state"],
        "security_enabled": context["security_enabled"],
        "security_mode": context["security_mode"],
        "quiet_hours_now": context["quiet_hours_now"],
    }


def run_behavior_manually(
    behavior_name: str,
    identity_name: str | None = None,
    manual_override: bool = True,
) -> Dict[str, Any]:
    return execute_behavior_with_governance(
        behavior_name=behavior_name,
        manual_override=manual_override,
        identity_name=identity_name,
    )