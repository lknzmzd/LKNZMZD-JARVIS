from audit_log import (
    read_audit_entries,
    get_last_audit_entry,
    clear_audit_log,
)
from events import emit_event


def explain_last_action():
    item = get_last_audit_entry()
    if not item:
        return "No audit trail available yet."

    return (
        f"Last action: {item['action']} | "
        f"Category: {item['category']} | "
        f"Result: {item['result']} | "
        f"Explanation: {item['explanation']} | "
        f"Time: {item['timestamp_iso']}"
    )


def explain_last_blocked_action():
    items = read_audit_entries(limit=200)
    for item in reversed(items):
        if item.get("result") == "blocked":
            return (
                f"Last blocked action: {item['action']} | "
                f"Explanation: {item['explanation']} | "
                f"Time: {item['timestamp_iso']}"
            )

    return "No blocked actions found."


def explain_action(action_name: str):
    item = get_last_audit_entry(action=action_name)
    if not item:
        return f"No audit entry found for {action_name}."

    return (
        f"Action: {item['action']} | "
        f"Category: {item['category']} | "
        f"Result: {item['result']} | "
        f"Explanation: {item['explanation']} | "
        f"Time: {item['timestamp_iso']}"
    )


def show_audit_log():
    items = read_audit_entries(limit=20)
    if not items:
        return "Audit log is empty."

    parts = []
    for item in items[-10:]:
        parts.append(
            f"{item['timestamp_iso']} | {item['category']} | {item['action']} | {item['result']} | {item['explanation']}"
        )

    return "Audit log: " + " | ".join(parts)


def clear_audit():
    result = clear_audit_log()
    emit_event("audit.cleared", {}, source="explanations")
    return result