from events import emit_event
from audit_log import add_audit_entry
from security import (
    enable_security,
    disable_security,
    security_status,
    get_security_alerts,
    clear_security_alerts,
    add_security_alert,
    is_security_enabled,
    current_security_mode,
    is_quiet_hours_now,
    count_recent_failed_access,
    security_summary,
)
from behavior_orchestrator import run_behavior_manually


def _trigger_security_observer_alert():
    """
    Run observer alert through the governed behavior path
    so policy/recovery/audit stay consistent.
    """
    return run_behavior_manually("observer_alert", manual_override=True)


def _emit_security_event(event_type: str, payload: dict, level: str = "info"):
    emit_event(
        event_type,
        payload,
        source="security",
        level=level,
    )


def _audit_security(action: str, result: str, explanation: str, context: dict | None = None, severity: str = "info"):
    add_audit_entry(
        "security",
        action,
        result,
        explanation,
        context or {},
        severity=severity,
    )


def _raise_security_alert(
    alert_type: str,
    severity: str,
    message: str,
    payload: dict | None = None,
    event_type: str | None = None,
):
    payload = payload or {}

    alert = add_security_alert(
        alert_type=alert_type,
        severity=severity,
        message=message,
        payload=payload,
    )

    observer_result = _trigger_security_observer_alert()

    event_payload = {
        "alert": alert,
        "observer_result": observer_result,
    }

    _emit_security_event(
        event_type or f"security.alert.{alert_type}",
        event_payload,
        level="warning" if severity in {"warning", "medium"} else "error",
    )

    _audit_security(
        action=alert_type,
        result="raised",
        explanation=message,
        context=event_payload,
        severity="warning" if severity in {"warning", "medium"} else "error",
    )

    return {
        "alert": alert,
        "observer_result": observer_result,
    }


def security_enable(mode: str = "armed_home"):
    result = enable_security(mode)

    payload = {
        "mode": mode,
        "result": result,
        "security_enabled": True,
    }

    _emit_security_event("security.enabled", payload)
    _audit_security(
        action="enable_security",
        result="executed",
        explanation=f"security enabled in {mode}",
        context=payload,
    )

    return result


def security_disable():
    result = disable_security()

    payload = {
        "result": result,
        "security_enabled": False,
    }

    _emit_security_event("security.disabled", payload)
    _audit_security(
        action="disable_security",
        result="executed",
        explanation="security disabled",
        context=payload,
    )

    return result


def security_get_status():
    status = security_status()
    summary = security_summary()

    return (
        f"Security enabled={status.get('enabled')} | "
        f"mode={status.get('armed_mode')} | "
        f"quiet_hours_now={is_quiet_hours_now()} | "
        f"active_alert_count={summary.get('active_alert_count')} | "
        f"recent_failed_access_24h={summary.get('recent_failed_access_24h')}"
    )


def security_list_alerts():
    alerts = get_security_alerts(limit=20, include_cleared=False)
    if not alerts:
        return "No security alerts."

    parts = []
    for alert in alerts[-10:]:
        parts.append(
            f"{alert['timestamp_iso']} | {alert['severity']} | {alert['type']} | {alert['message']}"
        )

    return "Security alerts: " + " | ".join(parts)


def security_clear_alerts():
    result = clear_security_alerts()

    payload = {
        "result": result,
    }

    _emit_security_event("security.alerts_cleared", payload)
    _audit_security(
        action="clear_security_alerts",
        result="executed",
        explanation="security alerts cleared",
        context=payload,
    )

    return result


def security_raise_unknown_person_alert(location: str = "room_camera"):
    result = _raise_security_alert(
        alert_type="unknown_person_detected",
        severity="warning",
        message=f"Unknown person detected at {location}",
        payload={"location": location},
        event_type="security.alert.unknown_person",
    )

    return f"Security alert raised: unknown person at {location} | observer={result['observer_result'].get('status')}"


def security_raise_unauthorized_access(person_name: str = "unknown"):
    result = _raise_security_alert(
        alert_type="unauthorized_access_attempt",
        severity="high",
        message=f"Unauthorized access attempt by {person_name}",
        payload={"name": person_name},
        event_type="security.alert.unauthorized_access",
    )

    return f"Security alert raised: unauthorized access by {person_name} | observer={result['observer_result'].get('status')}"


def security_raise_quiet_hours_unlock(person_name: str = "unknown"):
    result = _raise_security_alert(
        alert_type="door_unlock_during_quiet_hours",
        severity="high",
        message=f"Door unlock during quiet hours by {person_name}",
        payload={"name": person_name},
        event_type="security.alert.quiet_hours_unlock",
    )

    return f"Security alert raised: quiet-hours unlock by {person_name} | observer={result['observer_result'].get('status')}"


def security_check_repeated_failed_access():
    failed = count_recent_failed_access(hours=24.0)

    if failed >= 3:
        result = _raise_security_alert(
            alert_type="repeated_failed_access",
            severity="high",
            message=f"Repeated failed access detected: {failed} failures in 24 hours",
            payload={"count": failed},
            event_type="security.alert.repeated_failed_access",
        )
        return f"Security alert raised: repeated failed access ({failed}) | observer={result['observer_result'].get('status')}"

    payload = {
        "count": failed,
        "threshold": 3,
    }

    _emit_security_event(
        "security.repeated_failed_access_checked",
        payload,
        level="info",
    )
    _audit_security(
        action="repeated_failed_access_check",
        result="clear",
        explanation=f"no repeated failed access issue; count={failed}",
        context=payload,
    )

    return f"No repeated failed access issue. Count={failed}"


def security_mode_summary():
    if not is_security_enabled():
        return "Security is disabled."

    summary = security_summary()

    return (
        f"Security is active in {current_security_mode()} mode | "
        f"quiet_hours_now={summary.get('quiet_hours_now')} | "
        f"active_alert_count={summary.get('active_alert_count')}"
    )