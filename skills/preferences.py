from preferences import (
    get_user_preferences,
    set_user_preferences,
    list_preferences,
    get_active_user_preferences,
)
from session_manager import get_active_user
from events import emit_event
from audit_log import add_audit_entry
from habit_learning import get_active_user_learned_preferences
from context_adaptation import get_active_user_contextual_preferences
from jarvis.intelligence.decision_fusion import build_fused_decision
from action_graph import (
    build_execution_graph_from_fusion,
    execute_execution_graph,
)


def _emit_preferences_event(event_type: str, payload: dict, level: str = "info"):
    emit_event(
        event_type,
        payload,
        source="preferences",
        level=level,
    )


def _audit_preferences(action: str, result: str, explanation: str, context: dict | None = None, severity: str = "info"):
    add_audit_entry(
        "preferences",
        action,
        result,
        explanation,
        context or {},
        severity=severity,
    )


def _parse_bool(value: str) -> bool:
    return str(value).strip().lower() in {"true", "1", "yes", "on"}


def preferences_list():
    prefs = list_preferences()
    if not prefs:
        return "No user preferences stored."

    parts = []
    for name, pref in prefs.items():
        parts.append(
            f"{name}: mode={pref.get('preferred_mode')} | "
            f"lighting={pref.get('preferred_lighting')} | "
            f"observer={pref.get('preferred_observer_behavior')}"
        )
    return "Preferences: " + " | ".join(parts)


def preferences_show(name: str):
    pref = get_user_preferences(name)
    if not pref:
        return f"No preferences found for {name}."

    return (
        f"{name}: mode={pref.get('preferred_mode')} | "
        f"lighting={pref.get('preferred_lighting')} | "
        f"observer={pref.get('preferred_observer_behavior')} | "
        f"auto_apply={pref.get('auto_apply_on_session_start')} | "
        f"notes={pref.get('notes', '')}"
    )


def preferences_set(name: str, field: str, value: str):
    name = str(name).strip()
    field = str(field).strip().lower()
    value = str(value).strip()

    if not name:
        return "User name is missing."

    kwargs = {}

    if field == "mode":
        kwargs["preferred_mode"] = value
    elif field == "lighting":
        kwargs["preferred_lighting"] = value
    elif field == "observer":
        kwargs["preferred_observer_behavior"] = value
    elif field == "auto_apply":
        kwargs["auto_apply_on_session_start"] = _parse_bool(value)
    elif field == "notes":
        kwargs["notes"] = value
    else:
        return "Unknown preference field. Use: mode, lighting, observer, auto_apply, notes"

    updated = set_user_preferences(name, **kwargs)

    payload = {
        "name": name,
        "field": field,
        "value": value,
        "updated": updated,
        "applied_kwargs": kwargs,
    }

    _emit_preferences_event(
        "preferences.updated",
        payload,
    )
    _audit_preferences(
        action=f"set_{field}",
        result="executed",
        explanation=f"updated preference for {name}",
        context=payload,
    )

    return f"Updated {field} preference for {name}."


def preferences_active():
    active = get_active_user()
    if not active:
        return "There is no active user."

    pref = get_active_user_preferences()
    learned = get_active_user_learned_preferences()
    contextual = get_active_user_contextual_preferences()
    fused = build_fused_decision()

    parts = [f"Active user {active}"]

    if pref:
        parts.append(
            f"stored: mode={pref.get('preferred_mode')} | "
            f"lighting={pref.get('preferred_lighting')} | "
            f"observer={pref.get('preferred_observer_behavior')}"
        )

    if learned:
        parts.append(f"learned={learned}")

    if contextual:
        parts.append(f"contextual={contextual}")

    parts.append(
        f"fused: mode={fused.get('mode', {}).get('value')} ({fused.get('mode', {}).get('source')}) | "
        f"lighting={fused.get('lighting', {}).get('value')} ({fused.get('lighting', {}).get('source')}) | "
        f"observer={fused.get('observer_behavior', {}).get('value')} ({fused.get('observer_behavior', {}).get('source')}) | "
        f"quality={fused.get('decision_quality', {}).get('label')} ({fused.get('decision_quality', {}).get('score')})"
    )

    return " | ".join(parts)


def preferences_apply_for_active_user():
    active = get_active_user()
    if not active:
        return "There is no active user."

    graph = build_execution_graph_from_fusion()
    execution = execute_execution_graph(graph)

    payload = {
        "name": active,
        "graph_id": graph.get("graph_id"),
        "execution_id": execution.get("execution_id"),
        "graph": graph,
        "execution": execution,
        "overall_status": execution.get("overall_status"),
        "success_count": execution.get("success_count"),
        "failure_count": execution.get("failure_count"),
        "skipped_count": execution.get("skipped_count"),
    }

    _emit_preferences_event(
        "preferences.applied_via_graph",
        payload,
        level="info" if execution.get("overall_status") in {"success", "partial"} else "error",
    )
    _audit_preferences(
        action="apply_via_execution_graph",
        result="executed" if execution.get("overall_status") in {"success", "partial"} else "failed",
        explanation=f"applied fused preferences for {active} using execution graph",
        context=payload,
        severity="info" if execution.get("overall_status") in {"success", "partial"} else "error",
    )

    return (
        f"Applied fused preferences for {active} via execution graph | "
        f"status={execution.get('overall_status')} | "
        f"success={execution.get('success_count')} | "
        f"failed={execution.get('failure_count')} | "
        f"skipped={execution.get('skipped_count')}"
    )