from schedule_engine import (
    get_active_routines,
    get_routine_summary,
    set_routines_enabled,
)
from events import emit_event
from state import set_mode
from devices import (
    observer_idle,
    observer_focus,
    observer_scan,
)
from skills.behavior import behavior_run
from skills.security import security_enable
from preferences import get_active_user_preferences
from audit_log import add_audit_entry


def _run_action(action: str) -> str:
    if action == "set_mode_productivity":
        set_mode("productivity")
        add_audit_entry("routine_action", action, "executed", "mode changed to productivity", {})
        return "mode set to productivity"

    if action == "set_mode_robotics":
        set_mode("robotics")
        add_audit_entry("routine_action", action, "executed", "mode changed to robotics", {})
        return "mode set to robotics"

    if action == "observer_idle":
        result = observer_idle()
        add_audit_entry("routine_action", action, "executed", "observer idle triggered by routine", {"result": result})
        return result

    if action == "observer_focus":
        result = observer_focus()
        add_audit_entry("routine_action", action, "executed", "observer focus triggered by routine", {"result": result})
        return result

    if action == "observer_scan":
        result = observer_scan()
        add_audit_entry("routine_action", action, "executed", "observer scan triggered by routine", {"result": result})
        return result

    if action == "behavior_run":
        result = behavior_run()
        add_audit_entry("routine_action", action, "executed", "behavior orchestrator triggered by routine", {"result": result})
        return result

    if action == "security_arm_night":
        result = security_enable("armed_night")
        add_audit_entry("routine_action", action, "executed", "security armed night by routine", {"result": result})
        return result

    add_audit_entry("routine_action", action, "unknown", "unknown routine action", {})
    return f"unknown_action:{action}"


def routines_status():
    summary = get_routine_summary()
    active_pref = get_active_user_preferences()
    return (
        f"Routines enabled={summary['enabled']} | "
        f"day={summary['current_day']} | "
        f"hour={summary['current_hour']} | "
        f"active={', '.join(summary['active_routines']) if summary['active_routines'] else 'none'} | "
        f"active_user_pref_mode={active_pref.get('preferred_mode') if active_pref else 'none'}."
    )


def routines_enable():
    result = set_routines_enabled(True)
    emit_event("routines.enabled", {"enabled": result}, source="routines")
    add_audit_entry("routines", "enable", "executed", "routines enabled", {"enabled": result})
    return "Routines enabled."


def routines_disable():
    result = set_routines_enabled(False)
    emit_event("routines.disabled", {"enabled": result}, source="routines")
    add_audit_entry("routines", "disable", "executed", "routines disabled", {"enabled": result})
    return "Routines disabled."


def routines_run_now():
    active = get_active_routines()
    if not active:
        add_audit_entry("routines", "run_now", "no_active_routines", "no active routines right now", {})
        return "No active routines right now."

    outputs = []

    for routine in active:
        routine_name = routine.get("name", "unnamed")
        actions = routine.get("actions", [])

        routine_outputs = []
        for action in actions:
            try:
                routine_outputs.append(_run_action(action))
            except Exception as e:
                routine_outputs.append(f"failed:{action}:{e}")
                add_audit_entry("routine_action", action, "failed", "routine action raised exception", {"exception": str(e)})

        emit_event(
            "routine.executed",
            {
                "routine_name": routine_name,
                "actions": actions,
                "outputs": routine_outputs,
            },
            source="routines"
        )

        add_audit_entry(
            "routine",
            routine_name,
            "executed",
            "routine executed with partial-tolerant flow",
            {
                "actions": actions,
                "outputs": routine_outputs,
            }
        )

        outputs.append(f"{routine_name}: {' | '.join(routine_outputs)}")

    return "Routine run results: " + " || ".join(outputs)


def routines_active_now():
    active = get_active_routines()
    if not active:
        return "No active routines right now."

    return "Active routines: " + " | ".join(
        r.get("name", "unnamed") for r in active
    )