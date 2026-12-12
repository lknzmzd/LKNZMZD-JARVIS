from session_manager import (
    start_user_session,
    touch_user_session,
    end_user_session,
    set_active_user,
    get_active_user,
    get_last_operator,
    get_present_users,
    get_user_session,
    session_summary,
    get_last_session_id,
)
from preferences import get_user_preferences
from skills.preferences import preferences_apply_for_active_user
from events import emit_event
from audit_log import add_audit_entry


def _emit_session_event(event_type: str, payload: dict, level: str = "info"):
    emit_event(
        event_type,
        payload,
        source="session_presence",
        level=level,
    )


def _audit_session(action: str, result: str, explanation: str, context: dict | None = None, severity: str = "info"):
    add_audit_entry(
        "session",
        action,
        result,
        explanation,
        context or {},
        severity=severity,
    )


def session_start(name: str):
    session = start_user_session(name, source="manual_start")

    payload = {
        "name": session.get("name"),
        "role": session.get("role"),
        "session_id": session.get("session_id"),
        "present": session.get("present"),
        "active": session.get("active"),
        "started_at": session.get("session_started_iso"),
        "last_seen": session.get("last_seen_iso"),
    }

    _emit_session_event("session.started", payload)
    _audit_session(
        action="session_start",
        result="executed",
        explanation=f"session started for {session.get('name')}",
        context=payload,
    )

    pref = get_user_preferences(session["name"])
    if pref and pref.get("auto_apply_on_session_start", False):
        applied = preferences_apply_for_active_user()

        _audit_session(
            action="session_auto_apply_preferences",
            result="executed",
            explanation=f"preferences auto-applied on session start for {session.get('name')}",
            context={
                "name": session.get("name"),
                "session_id": session.get("session_id"),
                "preferences_result": applied,
            },
        )

        return f"Session started for {session['name']} as {session['role']}. {applied}"

    return f"Session started for {session['name']} as {session['role']}."


def session_touch(name: str):
    session = touch_user_session(name, source="manual_touch")
    if not session:
        return f"Could not update session for {name}."

    payload = {
        "name": session.get("name"),
        "role": session.get("role"),
        "session_id": session.get("session_id"),
        "present": session.get("present"),
        "active": session.get("active"),
        "last_seen": session.get("last_seen_iso"),
        "touch_count": session.get("touch_count"),
    }

    _emit_session_event("session.touched", payload)
    _audit_session(
        action="session_touch",
        result="executed",
        explanation=f"session updated for {session.get('name')}",
        context=payload,
    )

    return f"Session updated for {session['name']}."


def session_end(name: str):
    session_before = get_user_session(name)
    ok = end_user_session(name, source="manual_end")

    if not ok:
        _audit_session(
            action="session_end",
            result="not_found",
            explanation=f"no active session found for {name}",
            context={"name": name},
            severity="warning",
        )
        return f"No active session found for {name}."

    payload = {
        "name": session_before.get("name") if session_before else name,
        "session_id": session_before.get("session_id") if session_before else None,
        "ended_by": "manual_end",
    }

    _emit_session_event("session.ended", payload)
    _audit_session(
        action="session_end",
        result="executed",
        explanation=f"session ended for {payload['name']}",
        context=payload,
    )

    return f"Session ended for {name}."


def session_set_active(name: str):
    ok = set_active_user(name)
    if not ok:
        _audit_session(
            action="session_set_active",
            result="failed",
            explanation=f"could not set active user to {name}",
            context={"name": name},
            severity="warning",
        )
        return f"Could not set active user to {name}. The user may not be present."

    session = get_user_session(name)

    payload = {
        "name": name,
        "resolved_name": session.get("name") if session else name,
        "session_id": session.get("session_id") if session else get_last_session_id(),
    }

    _emit_session_event("session.active_user_set", payload)
    _audit_session(
        action="session_set_active",
        result="executed",
        explanation=f"active user set to {payload['resolved_name']}",
        context=payload,
    )

    return f"Active user set to {payload['resolved_name']}."


def session_active_user():
    user = get_active_user()
    if not user:
        return "There is no active user."
    return f"Active user is {user}."


def session_last_operator():
    user = get_last_operator()
    if not user:
        return "There is no last operator yet."
    return f"Last operator was {user}."


def session_present_users():
    users = get_present_users()
    if not users:
        return "No users are currently present."

    parts = []
    for user in users:
        parts.append(
            f"{user['name']} | role={user['role']} | active={user.get('active')} | "
            f"last_seen={user['last_seen_iso']} | session_id={user.get('session_id')}"
        )
    return "Present users: " + " | ".join(parts)


def session_show(name: str):
    session = get_user_session(name)
    if not session:
        return f"No session found for {name}."

    return (
        f"{session['name']} | role={session['role']} | present={session['present']} | "
        f"active={session.get('active')} | session_id={session.get('session_id')} | "
        f"started={session.get('session_started_iso')} | last_seen={session.get('last_seen_iso')} | "
        f"ended={session.get('ended_at_iso')} | touch_count={session.get('touch_count')}"
    )


def session_status():
    summary = session_summary()
    return (
        f"Active user={summary['active_user']} | "
        f"last_operator={summary['last_operator']} | "
        f"last_session_id={summary.get('last_session_id')} | "
        f"present_count={summary['present_count']} | "
        f"session_count={summary.get('session_count')} | "
        f"present_users={', '.join(summary['present_users']) if summary['present_users'] else 'none'}"
    )