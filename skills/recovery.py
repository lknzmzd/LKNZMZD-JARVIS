from events import emit_event
from audit_log import add_audit_entry, find_audit_entries
from recovery_engine import (
    recovery_summary,
    set_recovery_enabled,
    get_max_retries,
    get_fallbacks,
)


def _emit_recovery_event(event_type: str, payload: dict, level: str = "info"):
    emit_event(
        event_type,
        payload,
        source="recovery_skill",
        level=level,
    )


def _audit_recovery(action: str, result: str, explanation: str, context: dict | None = None, severity: str = "info"):
    add_audit_entry(
        "recovery",
        action,
        result,
        explanation,
        context or {},
        severity=severity,
    )


def recovery_status():
    summary = recovery_summary()
    fallbacks = summary.get("fallbacks", {})

    return (
        f"Recovery enabled={summary.get('enabled')} | "
        f"max_retries={summary.get('max_retries')} | "
        f"fallback_actions={len(fallbacks)} | "
        f"meta_updated_at={summary.get('meta', {}).get('updated_at_iso')}"
    )


def recovery_enable():
    enabled = set_recovery_enabled(True)

    payload = {
        "enabled": enabled,
        "summary": recovery_summary(),
    }

    _emit_recovery_event("recovery.enabled", payload)
    _audit_recovery(
        action="enable_recovery",
        result="executed",
        explanation="recovery enabled",
        context=payload,
    )

    return "Recovery enabled."


def recovery_disable():
    enabled = set_recovery_enabled(False)

    payload = {
        "enabled": enabled,
        "summary": recovery_summary(),
    }

    _emit_recovery_event("recovery.disabled", payload, level="warning")
    _audit_recovery(
        action="disable_recovery",
        result="executed",
        explanation="recovery disabled",
        context=payload,
        severity="warning",
    )

    return "Recovery disabled."


def recovery_recent():
    items = find_audit_entries(
        category="recovery",
        limit=50,
        search_limit=500,
    )

    if not items:
        return "No recovery entries found."

    parts = []
    for item in items[-10:]:
        parts.append(
            f"{item.get('timestamp_iso')} | "
            f"{item.get('action')} | "
            f"{item.get('result')} | "
            f"{item.get('explanation')}"
        )

    return "Recovery log: " + " | ".join(parts)


def recovery_fallbacks_summary():
    summary = recovery_summary()
    fallbacks = summary.get("fallbacks", {})

    if not fallbacks:
        return "No recovery fallbacks configured."

    parts = []
    for action_name in sorted(fallbacks.keys()):
        fallback_list = fallbacks.get(action_name, [])
        joined = ", ".join(fallback_list) if fallback_list else "none"
        parts.append(f"{action_name} -> {joined}")

    return "Recovery fallbacks: " + " | ".join(parts)


def recovery_config_summary():
    summary = recovery_summary()

    return (
        f"Recovery config: enabled={summary.get('enabled')} | "
        f"max_retries={get_max_retries()} | "
        f"fallback_count={len(summary.get('fallbacks', {}))}"
    )


def recovery_action_fallbacks(action_name: str):
    action_name = str(action_name).strip()
    if not action_name:
        return "Action name is missing."

    fallbacks = get_fallbacks(action_name)
    if not fallbacks:
        return f"No fallbacks configured for {action_name}."

    return f"Fallbacks for {action_name}: " + ", ".join(fallbacks)