from context_adaptation import (
    list_context_adaptation,
    current_context_snapshot,
    infer_contextual_preferences_for_user,
    get_active_user_contextual_preferences,
    set_contextual_enabled,
    contextual_enabled,
    set_contextual_auto_apply,
    contextual_auto_apply_enabled,
)
from session_manager import get_active_user
from preferences import set_user_preferences
from events import emit_event
from audit_log import add_audit_entry


def context_adaptation_status():
    return (
        f"contextual_enabled={contextual_enabled()} | "
        f"auto_apply_contextual={contextual_auto_apply_enabled()} | "
        f"context={current_context_snapshot()}"
    )


def context_adaptation_enable():
    result = set_contextual_enabled(True)
    emit_event("context_adaptation.enabled", {"enabled": result}, source="context_adaptation")
    return "Contextual adaptation enabled."


def context_adaptation_disable():
    result = set_contextual_enabled(False)
    emit_event("context_adaptation.disabled", {"enabled": result}, source="context_adaptation")
    return "Contextual adaptation disabled."


def context_adaptation_enable_auto_apply():
    result = set_contextual_auto_apply(True)
    emit_event("context_adaptation.auto_apply_enabled", {"enabled": result}, source="context_adaptation")
    return "Contextual auto-apply enabled."


def context_adaptation_disable_auto_apply():
    result = set_contextual_auto_apply(False)
    emit_event("context_adaptation.auto_apply_disabled", {"enabled": result}, source="context_adaptation")
    return "Contextual auto-apply disabled."


def context_adaptation_show_all():
    return str(list_context_adaptation())


def context_adaptation_show_active():
    active = get_active_user()
    if not active:
        return "There is no active user."

    learned = get_active_user_contextual_preferences()
    if not learned:
        return f"No contextual preferences found for active user {active}."

    return str(learned)


def context_adaptation_show_user(name: str):
    learned = infer_contextual_preferences_for_user(name)
    if not learned:
        return f"No contextual preferences found for {name} in the current context."
    return str(learned)


def context_adaptation_promote_user(name: str):
    learned = infer_contextual_preferences_for_user(name)
    if not learned:
        return f"No contextual preferences available to promote for {name}."

    updates = {}

    if learned.get("learned_mode"):
        updates["preferred_mode"] = learned["learned_mode"]
    if learned.get("learned_lighting"):
        updates["preferred_lighting"] = learned["learned_lighting"]
    if learned.get("learned_observer_behavior"):
        updates["preferred_observer_behavior"] = learned["learned_observer_behavior"]

    updated = set_user_preferences(name, **updates)

    emit_event(
        "context_adaptation.promoted",
        {"name": name, "learned": learned, "updated": updated},
        source="context_adaptation"
    )
    add_audit_entry(
        "context_adaptation",
        "promote_contextual_preferences",
        "executed",
        f"promoted contextual preferences for {name}",
        {"name": name, "learned": learned, "updated": updated}
    )

    return f"Promoted contextual preferences for {name}: {updated}"