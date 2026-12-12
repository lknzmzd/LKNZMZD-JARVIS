from behavior_orchestrator import (
    orchestrate_behavior,
    behavior_status,
    run_behavior_manually,
)
from events import emit_event
from preferences import get_active_user_preferences
from audit_log import add_audit_entry


def behavior_run():
    result = orchestrate_behavior()

    recommended_behavior = result.get("recommended_behavior")
    reason = result.get("reason")
    execution_status = result.get("execution_status")
    execution_result = result.get("execution_result")
    execution_success = result.get("execution_success")
    matched_rule = result.get("matched_rule")
    priority = result.get("priority")
    confidence = result.get("confidence")

    emit_event(
        "behavior.run_requested",
        {
            "recommended_behavior": recommended_behavior,
            "reason": reason,
            "execution_status": execution_status,
            "execution_success": execution_success,
            "matched_rule": matched_rule,
            "priority": priority,
            "confidence": confidence,
        },
        source="behavior_skill"
    )

    add_audit_entry(
        "behavior",
        recommended_behavior or "unknown_behavior",
        "executed" if execution_success else "failed",
        reason or "behavior orchestration completed",
        {
            "execution_status": execution_status,
            "execution_result": execution_result,
            "execution_success": execution_success,
            "matched_rule": matched_rule,
            "priority": priority,
            "confidence": confidence,
            "policy": result.get("policy"),
            "recovery": result.get("recovery"),
            "room_state": result.get("room_state"),
            "security_enabled": result.get("security_enabled"),
            "security_mode": result.get("security_mode"),
            "quiet_hours_now": result.get("quiet_hours_now"),
        }
    )

    return (
        f"Behavior executed: {recommended_behavior} | "
        f"Reason: {reason} | "
        f"Execution status: {execution_status} | "
        f"Result: {execution_result}"
    )


def behavior_get_status():
    result = behavior_status()
    pref = get_active_user_preferences()

    extra = ""
    if pref:
        extra = (
            f" | active_user_pref_mode={pref.get('preferred_mode')} "
            f"| active_user_pref_observer={pref.get('preferred_observer_behavior')}"
        )

    return (
        f"Recommended behavior: {result.get('recommended_behavior')} | "
        f"Reason: {result.get('reason')} | "
        f"Matched rule: {result.get('matched_rule')} | "
        f"Priority: {result.get('priority')} | "
        f"Confidence: {result.get('confidence')} | "
        f"Policy allowed: {result.get('policy_allowed')} | "
        f"Policy reason: {result.get('policy_reason')} | "
        f"Room activity: {result.get('room_state', {}).get('room_activity')} | "
        f"Security enabled: {result.get('security_enabled')} | "
        f"Quiet hours: {result.get('quiet_hours_now')}"
        f"{extra}"
    )


def behavior_run_idle():
    result = run_behavior_manually("observer_idle", manual_override=True)

    emit_event(
        "behavior.manual_idle",
        {
            "status": result.get("status"),
            "success": result.get("success"),
            "result": result.get("result"),
            "policy": result.get("policy"),
            "recovery": result.get("recovery"),
        },
        source="behavior_skill"
    )

    add_audit_entry(
        "behavior",
        "observer_idle",
        "executed" if result.get("success") else result.get("status", "failed"),
        "manual idle behavior requested",
        result,
    )

    return str(result.get("result"))


def behavior_run_focus():
    result = run_behavior_manually("observer_focus", manual_override=True)

    emit_event(
        "behavior.manual_focus",
        {
            "status": result.get("status"),
            "success": result.get("success"),
            "result": result.get("result"),
            "policy": result.get("policy"),
            "recovery": result.get("recovery"),
        },
        source="behavior_skill"
    )

    add_audit_entry(
        "behavior",
        "observer_focus",
        "executed" if result.get("success") else result.get("status", "failed"),
        "manual focus behavior requested",
        result,
    )

    return str(result.get("result"))


def behavior_run_alert():
    result = run_behavior_manually("observer_alert", manual_override=True)

    emit_event(
        "behavior.manual_alert",
        {
            "status": result.get("status"),
            "success": result.get("success"),
            "result": result.get("result"),
            "policy": result.get("policy"),
            "recovery": result.get("recovery"),
            "manual_override": True,
        },
        source="behavior_skill"
    )

    add_audit_entry(
        "behavior",
        "observer_alert",
        "executed" if result.get("success") else result.get("status", "failed"),
        "manual alert behavior requested",
        {
            **result,
            "manual_override": True,
        },
    )

    return str(result.get("result"))


def behavior_run_scan():
    result = run_behavior_manually("observer_scan", manual_override=True)

    emit_event(
        "behavior.manual_scan",
        {
            "status": result.get("status"),
            "success": result.get("success"),
            "result": result.get("result"),
            "policy": result.get("policy"),
            "recovery": result.get("recovery"),
            "manual_override": True,
        },
        source="behavior_skill"
    )

    add_audit_entry(
        "behavior",
        "observer_scan",
        "executed" if result.get("success") else result.get("status", "failed"),
        "manual scan behavior requested",
        {
            **result,
            "manual_override": True,
        },
    )

    return str(result.get("result"))