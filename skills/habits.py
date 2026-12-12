from habit_learning import (
    list_habits,
    infer_learned_preferences_for_user,
    get_active_user_learned_preferences,
    set_adaptive_enabled,
    adaptive_enabled,
    set_auto_apply_learned,
    auto_apply_learned_enabled,
)
from session_manager import get_active_user
from preferences import set_user_preferences
from events import emit_event
from audit_log import add_audit_entry


def habits_status():
    return (
        f"Adaptive enabled={adaptive_enabled()} | "
        f"auto_apply_learned={auto_apply_learned_enabled()}"
    )


def habits_enable():
    result = set_adaptive_enabled(True)
    emit_event("habits.enabled", {"enabled": result}, source="habits")
    return "Habit learning enabled."


def habits_disable():
    result = set_adaptive_enabled(False)
    emit_event("habits.disabled", {"enabled": result}, source="habits")
    return "Habit learning disabled."


def habits_enable_auto_apply():
    result = set_auto_apply_learned(True)
    emit_event("habits.auto_apply_enabled", {"enabled": result}, source="habits")
    return "Adaptive auto-apply enabled."


def habits_disable_auto_apply():
    result = set_auto_apply_learned(False)
    emit_event("habits.auto_apply_disabled", {"enabled": result}, source="habits")
    return "Adaptive auto-apply disabled."


def habits_show_all():
    data = list_habits()
    return str(data)


def habits_show_user(name: str):
    learned = infer_learned_preferences_for_user(name)
    if not learned:
        return f"No learned preferences found for {name}."
    return str(learned)


def habits_show_active():
    active = get_active_user()
    if not active:
        return "There is no active user."

    learned = get_active_user_learned_preferences()
    if not learned:
        return f"No learned preferences found for active user {active}."

    return str(learned)


def habits_promote_user(name: str):
    learned = infer_learned_preferences_for_user(name)
    if not learned:
        return f"No learned preferences available to promote for {name}."

    updates = {}

    if learned.get("learned_mode"):
        updates["preferred_mode"] = learned["learned_mode"]
    if learned.get("learned_lighting"):
        updates["preferred_lighting"] = learned["learned_lighting"]
    if learned.get("learned_observer_behavior"):
        updates["preferred_observer_behavior"] = learned["learned_observer_behavior"]

    updated = set_user_preferences(name, **updates)

    emit_event(
        "habits.promoted_to_preferences",
        {"name": name, "learned": learned, "updated": updated},
        source="habits"
    )
    add_audit_entry(
        "habits",
        "promote_user_preferences",
        "executed",
        f"promoted learned preferences for {name}",
        {"name": name, "learned": learned, "updated": updated}
    )

    return f"Promoted learned preferences for {name}: {updated}"