from __future__ import annotations

from typing import Any, Dict, List, Optional

from identity_manager import get_identity_role
from session_manager import get_active_user

ROLE_ORDER = {
    "unknown": 0,
    "inactive": 0,
    "temporary_visitor": 1,
    "guest": 1,
    "resident": 2,
    "admin": 3,
    "owner": 4,
}

ACTION_POLICY: Dict[str, Dict[str, Any]] = {
    "door.lock": {"min_role": "guest", "label": "Lock Door"},
    "door.unlock": {"min_role": "resident", "approval_roles": ["resident"], "label": "Unlock Door"},
    "lights.on": {"min_role": "guest", "label": "Lights On"},
    "lights.off": {"min_role": "guest", "label": "Lights Off"},
    "observer.focus": {"min_role": "guest", "label": "Observer Focus"},
    "observer.idle": {"min_role": "guest", "label": "Observer Idle"},
    "autonomy.start": {"min_role": "resident", "label": "Start Autonomy"},
    "autonomy.stop": {"min_role": "resident", "label": "Stop Autonomy"},
    "security.enable_home": {"min_role": "resident", "label": "Arm Home"},
    "security.enable_night": {"min_role": "resident", "label": "Arm Night"},
    "security.disable": {"min_role": "admin", "approval_roles": ["resident"], "label": "Disarm Security"},
    "system.emergency_stop": {"min_role": "resident", "approval_roles": ["guest", "resident"], "label": "Emergency Stop"},
    "system.lockdown": {"min_role": "admin", "approval_roles": ["resident"], "label": "Full Lockdown"},
}


def normalize_role(role: Optional[str]) -> str:
    value = str(role or "unknown").strip().lower()
    return value if value in ROLE_ORDER else "unknown"


def role_rank(role: Optional[str]) -> int:
    return ROLE_ORDER.get(normalize_role(role), 0)


def current_operator() -> Dict[str, Any]:
    name = get_active_user()
    role = get_identity_role(name) if name else "unknown"
    return {"name": name, "role": normalize_role(role)}


def get_action_policy(action: str) -> Dict[str, Any]:
    base = ACTION_POLICY.get(str(action).strip(), {})
    return {
        "action": str(action).strip(),
        "label": base.get("label") or str(action).strip(),
        "min_role": normalize_role(base.get("min_role", "owner")),
        "approval_roles": [normalize_role(x) for x in base.get("approval_roles", [])],
    }


def authorize_action(action: str, operator_name: Optional[str] = None, operator_role: Optional[str] = None) -> Dict[str, Any]:
    policy = get_action_policy(action)
    name = operator_name or get_active_user()
    role = normalize_role(operator_role or (get_identity_role(name) if name else "unknown"))
    min_role = normalize_role(policy["min_role"])
    result = {
        "action": action,
        "operator": {"name": name, "role": role},
        "policy": policy,
        "allowed": False,
        "approval_required": False,
        "reason": "unknown",
    }
    if role_rank(role) >= role_rank(min_role):
        result["allowed"] = True
        result["reason"] = "allowed"
        return result
    if role in set(policy.get("approval_roles", [])):
        result["approval_required"] = True
        result["reason"] = "approval_required"
        return result
    result["reason"] = "insufficient_role"
    return result


def capabilities_for_role(role: str) -> Dict[str, List[str]]:
    role = normalize_role(role)
    direct: List[str] = []
    with_approval: List[str] = []
    denied: List[str] = []
    for action in sorted(ACTION_POLICY):
        auth = authorize_action(action, operator_role=role)
        if auth["allowed"]:
            direct.append(action)
        elif auth["approval_required"]:
            with_approval.append(action)
        else:
            denied.append(action)
    return {"direct": direct, "with_approval": with_approval, "denied": denied}


def operator_capabilities(operator_name: Optional[str] = None) -> Dict[str, Any]:
    op = current_operator() if operator_name is None else {"name": operator_name, "role": normalize_role(get_identity_role(operator_name))}
    caps = capabilities_for_role(op["role"])
    return {"operator": op, "capabilities": caps, "policies": [get_action_policy(a) for a in sorted(ACTION_POLICY)]}
