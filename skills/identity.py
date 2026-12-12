from identity_manager import (
    list_identities,
    get_identity,
    add_identity,
    activate_identity,
    deactivate_identity,
    identity_summary,
)
from permissions import (
    check_permission,
    permission_summary_for_role,
    permission_exists,
    list_permission_names,
)
from events import emit_event
from audit_log import add_audit_entry


def _emit_identity_event(event_type: str, payload: dict, level: str = "info"):
    emit_event(
        event_type,
        payload,
        source="identity",
        level=level,
    )


def _audit_identity(action: str, result: str, explanation: str, context: dict | None = None, severity: str = "info"):
    add_audit_entry(
        "identity",
        action,
        result,
        explanation,
        context or {},
        severity=severity,
    )


def identity_list():
    users = list_identities()
    if not users:
        return "No identities stored."

    parts = []
    for user in users:
        parts.append(
            f"{user['name']} | role={user['role']} | active={user['active']}"
        )

    summary = identity_summary()
    return (
        "Identities: " + " | ".join(parts) +
        f" || total={summary.get('total_identities')} | "
        f"active={summary.get('active_identities')} | "
        f"inactive={summary.get('inactive_identities')}"
    )


def identity_show(name: str):
    user = get_identity(name)
    if not user:
        return f"No identity found for {name}."

    return (
        f"{user['name']} | role={user['role']} | "
        f"active={user['active']} | notes={user.get('notes', '')} | "
        f"created={user.get('created_at_iso')} | "
        f"updated={user.get('updated_at_iso')}"
    )


def identity_add(name: str, role: str):
    user = add_identity(name, role)

    payload = {
        "name": user.get("name"),
        "role": user.get("role"),
        "active": user.get("active"),
        "created_at": user.get("created_at_iso"),
        "updated_at": user.get("updated_at_iso"),
    }

    _emit_identity_event("identity.added", payload)
    _audit_identity(
        action="identity_add",
        result="executed",
        explanation=f"identity added: {user.get('name')} as {user.get('role')}",
        context=payload,
    )

    return f"Identity added: {user['name']} as {user['role']}."


def identity_deactivate(name: str):
    user_before = get_identity(name)
    ok = deactivate_identity(name)

    if not ok:
        _audit_identity(
            action="identity_deactivate",
            result="not_found",
            explanation=f"identity not found: {name}",
            context={"name": name},
            severity="warning",
        )
        return f"Identity not found: {name}."

    payload = {
        "name": user_before.get("name") if user_before else name,
        "active": False,
    }

    _emit_identity_event("identity.deactivated", payload, level="warning")
    _audit_identity(
        action="identity_deactivate",
        result="executed",
        explanation=f"identity deactivated: {payload['name']}",
        context=payload,
        severity="warning",
    )

    return f"Identity deactivated: {payload['name']}."


def identity_activate(name: str):
    user_before = get_identity(name)
    ok = activate_identity(name)

    if not ok:
        _audit_identity(
            action="identity_activate",
            result="not_found",
            explanation=f"identity not found: {name}",
            context={"name": name},
            severity="warning",
        )
        return f"Identity not found: {name}."

    payload = {
        "name": user_before.get("name") if user_before else name,
        "active": True,
    }

    _emit_identity_event("identity.activated", payload)
    _audit_identity(
        action="identity_activate",
        result="executed",
        explanation=f"identity activated: {payload['name']}",
        context=payload,
    )

    return f"Identity activated: {payload['name']}."


def identity_check_permission(name: str, permission_name: str):
    permission_name = str(permission_name).strip()

    if not permission_name:
        return "Permission name is missing."

    result = check_permission(name, permission_name)

    _audit_identity(
        action="identity_check_permission",
        result="allowed" if result.get("allowed") else "denied",
        explanation=result.get("reason", "permission check completed"),
        context=result,
        severity="info" if result.get("allowed") else "warning",
    )

    return (
        f"Permission check: {result['identity_name']} | "
        f"role={result['role']} | "
        f"permission={result['permission_name']} | "
        f"allowed={result['allowed']} | "
        f"permission_exists={result.get('permission_exists')} | "
        f"reason={result.get('reason')}"
    )


def identity_role_permissions(role: str):
    normalized_role = str(role).strip().lower()
    perms = permission_summary_for_role(normalized_role)

    if not perms:
        return f"Role {role} permissions: none"

    return f"Role {normalized_role} permissions: {perms}"


def identity_permission_catalog():
    names = list_permission_names()
    if not names:
        return "No permissions defined."

    return "Available permissions: " + ", ".join(names)


def identity_permission_exists(permission_name: str):
    permission_name = str(permission_name).strip()
    if not permission_name:
        return "Permission name is missing."

    exists = permission_exists(permission_name)
    return f"Permission {permission_name} exists={exists}"