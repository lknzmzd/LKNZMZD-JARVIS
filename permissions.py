from typing import Dict, Any, Optional, List

from identity_manager import get_identity_role
from session_manager import get_active_user
from audit_log import add_audit_entry


ROLE_PERMISSIONS = {
    "owner": {
        "door_unlock": True,
        "security_override": True,
        "policy_override": True,
        "manual_behavior_override": True,
        "system_control": True,
    },
    "admin": {
        "door_unlock": True,
        "security_override": True,
        "policy_override": False,
        "manual_behavior_override": True,
        "system_control": True,
    },
    "resident": {
        "door_unlock": True,
        "security_override": False,
        "policy_override": False,
        "manual_behavior_override": True,
        "system_control": False,
    },
    "guest": {
        "door_unlock": False,
        "security_override": False,
        "policy_override": False,
        "manual_behavior_override": False,
        "system_control": False,
    },
    "temporary_visitor": {
        "door_unlock": False,
        "security_override": False,
        "policy_override": False,
        "manual_behavior_override": False,
        "system_control": False,
    },
    "inactive": {
        "door_unlock": False,
        "security_override": False,
        "policy_override": False,
        "manual_behavior_override": False,
        "system_control": False,
    },
    "unknown": {
        "door_unlock": False,
        "security_override": False,
        "policy_override": False,
        "manual_behavior_override": False,
        "system_control": False,
    },
}


def _normalize_role(role: Optional[str]) -> str:
    role = str(role).strip().lower() if role is not None else "unknown"
    if role not in ROLE_PERMISSIONS:
        return "unknown"
    return role


def _resolve_identity_name(identity_name: Optional[str]) -> str:
    if identity_name is not None and str(identity_name).strip():
        return str(identity_name).strip()

    active_user = get_active_user()
    if active_user is not None and str(active_user).strip():
        return str(active_user).strip()

    return "unknown"


def list_roles() -> List[str]:
    return sorted(ROLE_PERMISSIONS.keys())


def list_permission_names() -> List[str]:
    names = set()

    for permissions in ROLE_PERMISSIONS.values():
        for permission_name in permissions.keys():
            names.add(permission_name)

    return sorted(names)


def permission_exists(permission_name: str) -> bool:
    permission_name = str(permission_name).strip()
    if not permission_name:
        return False

    return permission_name in list_permission_names()


def permission_summary_for_role(role: str) -> Dict[str, bool]:
    normalized_role = _normalize_role(role)
    return dict(ROLE_PERMISSIONS.get(normalized_role, ROLE_PERMISSIONS["unknown"]))


def role_has_permission(role: str, permission_name: str) -> bool:
    normalized_role = _normalize_role(role)
    permission_name = str(permission_name).strip()

    permissions = permission_summary_for_role(normalized_role)
    return bool(permissions.get(permission_name, False))


def get_permissions_for_identity(identity_name: Optional[str]) -> Dict[str, Any]:
    resolved_identity = _resolve_identity_name(identity_name)

    try:
        role = _normalize_role(get_identity_role(resolved_identity))
    except Exception:
        role = "unknown"

    permissions = permission_summary_for_role(role)

    return {
        "identity_name": resolved_identity,
        "role": role,
        "permissions": permissions,
    }


def check_permission(identity_name: Optional[str], permission_name: str) -> Dict[str, Any]:
    resolved_identity = _resolve_identity_name(identity_name)
    permission_name = str(permission_name).strip()

    try:
        role = _normalize_role(get_identity_role(resolved_identity))
    except Exception as exc:
        role = "unknown"
        permissions = permission_summary_for_role(role)
        allowed = False

        result = {
            "identity_name": resolved_identity,
            "role": role,
            "permission_name": permission_name,
            "allowed": allowed,
            "permission_exists": permission_exists(permission_name),
            "permissions": permissions,
            "reason": f"identity role lookup failed: {exc}",
        }

        add_audit_entry(
            "permission",
            permission_name,
            "denied",
            f"permission check failed during identity lookup for {resolved_identity}",
            result,
            severity="warning",
        )

        return result

    permissions = permission_summary_for_role(role)
    allowed = bool(permissions.get(permission_name, False))

    if not permission_name:
        allowed = False
        reason = "permission name is missing"
        result_status = "denied"
        severity = "warning"
    elif not permission_exists(permission_name):
        allowed = False
        reason = f"unknown permission: {permission_name}"
        result_status = "denied"
        severity = "warning"
    else:
        reason = f"permission check for {resolved_identity} with role {role}"
        result_status = "allowed" if allowed else "denied"
        severity = "info"

    result = {
        "identity_name": resolved_identity,
        "role": role,
        "permission_name": permission_name,
        "allowed": allowed,
        "permission_exists": permission_exists(permission_name),
        "permissions": permissions,
        "reason": reason,
    }

    add_audit_entry(
        "permission",
        permission_name or "missing_permission_name",
        result_status,
        reason,
        result,
        severity=severity,
    )

    return result


def check_permissions(identity_name: Optional[str], permission_names: List[str]) -> Dict[str, Any]:
    resolved_identity = _resolve_identity_name(identity_name)

    try:
        role = _normalize_role(get_identity_role(resolved_identity))
    except Exception:
        role = "unknown"

    permissions = permission_summary_for_role(role)
    checks: Dict[str, bool] = {}

    for permission_name in permission_names:
        key = str(permission_name).strip()
        if not key or not permission_exists(key):
            checks[key] = False
        else:
            checks[key] = bool(permissions.get(key, False))

    result = {
        "identity_name": resolved_identity,
        "role": role,
        "checks": checks,
        "permissions": permissions,
    }

    add_audit_entry(
        "permission",
        "batch_check",
        "allowed" if any(checks.values()) else "denied",
        f"batch permission check for {resolved_identity} with role {role}",
        result,
    )

    return result


def check_active_user_permission(permission_name: str) -> Dict[str, Any]:
    return check_permission(None, permission_name)