import json
import os
import time
from typing import Dict, Any, Optional

from security import current_security_mode, is_quiet_hours_now, is_security_enabled
from schedule_engine import get_active_routines
from room_state import get_room_state
from audit_log import add_audit_entry
from permissions import check_permission

DATA_DIR = "data"
DEVICE_POLICY_FILE = os.path.join(DATA_DIR, "device_policy.json")


def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def _now_ts() -> float:
    return time.time()


def _now_iso() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


def _load_json(path: str, default: Any):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, type(default)) else default
    except Exception:
        return default


def _save_json(path: str, data: Any):
    _ensure_data_dir()
    temp_path = path + ".tmp"

    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    os.replace(temp_path, path)


def _default_policy():
    return {
        "enabled": True,
        "rules": {
            "door_unlock_block_when_armed_away": True,
            "lights_on_block_during_night_mode": True,
            "observer_scan_block_during_quiet_hours": True,
            "observer_alert_always_allowed": True,
            "manual_override_allowed": True,
        },
        "meta": {
            "updated_at": None,
            "updated_at_iso": None,
        },
    }


def _normalize_policy(data: Dict[str, Any]) -> Dict[str, Any]:
    default = _default_policy()

    if not isinstance(data, dict):
        return default

    data.setdefault("enabled", default["enabled"])
    data.setdefault("rules", {})
    data.setdefault("meta", {
        "updated_at": None,
        "updated_at_iso": None,
    })

    if not isinstance(data["rules"], dict):
        data["rules"] = {}

    for key, value in default["rules"].items():
        data["rules"].setdefault(key, value)

    return data


def _touch_policy(data: Dict[str, Any]):
    meta = data.setdefault("meta", {})
    meta["updated_at"] = _now_ts()
    meta["updated_at_iso"] = _now_iso()


def load_device_policy() -> Dict[str, Any]:
    data = _load_json(DEVICE_POLICY_FILE, _default_policy())
    return _normalize_policy(data)


def save_device_policy(data: Dict[str, Any]):
    normalized = _normalize_policy(data)
    _touch_policy(normalized)
    _save_json(DEVICE_POLICY_FILE, normalized)


def policy_enabled() -> bool:
    return bool(load_device_policy().get("enabled", True))


def set_policy_enabled(enabled: bool) -> bool:
    data = load_device_policy()
    data["enabled"] = bool(enabled)
    save_device_policy(data)
    return data["enabled"]


def get_policy_rules() -> Dict[str, bool]:
    data = load_device_policy()
    return dict(data.get("rules", {}))


def set_policy_rule(rule_name: str, enabled: bool) -> bool:
    if not rule_name:
        return False

    data = load_device_policy()
    rules = data.setdefault("rules", {})
    rules[rule_name] = bool(enabled)
    save_device_policy(data)
    return True


def reset_policy_rules() -> Dict[str, Any]:
    data = _default_policy()
    save_device_policy(data)
    return data


def _active_routine_names():
    routines = get_active_routines()
    if not isinstance(routines, list):
        return []

    names = []
    for item in routines:
        if isinstance(item, dict):
            names.append(item.get("name", ""))
        elif isinstance(item, str):
            names.append(item)
    return [name for name in names if name]


def get_policy_context() -> Dict[str, Any]:
    return {
        "security_enabled": is_security_enabled(),
        "security_mode": current_security_mode(),
        "quiet_hours_now": is_quiet_hours_now(),
        "active_routines": _active_routine_names(),
        "room_state": get_room_state(),
    }


def _safe_permission_result(identity_name: str) -> Dict[str, Any]:
    try:
        result = check_permission(identity_name, "policy_override")
        if not isinstance(result, dict):
            return {
                "allowed": False,
                "role": None,
                "reason": "invalid permission result",
            }
        return {
            "allowed": bool(result.get("allowed", False)),
            "role": result.get("role"),
            "reason": result.get("reason"),
        }
    except Exception as exc:
        return {
            "allowed": False,
            "role": None,
            "reason": f"permission check failed: {exc}",
        }


def _finalize_policy_decision(
    action_name: str,
    allowed: bool,
    reason: str,
    ctx: Dict[str, Any],
    matched_rule: Optional[str] = None,
    manual_override: bool = False,
    policy_active: bool = True,
    identity_name: Optional[str] = None,
):
    result = {
        "action_name": action_name,
        "allowed": allowed,
        "reason": reason,
        "matched_rule": matched_rule,
        "policy_enabled": policy_active,
        "manual_override": manual_override,
        "identity_name": identity_name,
        "context": ctx,
    }

    add_audit_entry(
        "policy",
        action_name,
        "allowed" if allowed else "blocked",
        explanation=reason,
        context={
            **ctx,
            "matched_rule": matched_rule,
            "manual_override": manual_override,
            "policy_enabled": policy_active,
            "identity_name": identity_name,
        },
    )

    return result


def evaluate_policy(
    action_name: str,
    manual_override: bool = False,
    identity_name: Optional[str] = None,
) -> Dict[str, Any]:
    data = load_device_policy()
    rules = data.get("rules", {})
    ctx = get_policy_context()
    policy_active = bool(data.get("enabled", True))

    if identity_name:
        override_perm = _safe_permission_result(identity_name)
        ctx["identity_name"] = identity_name
        ctx["identity_role"] = override_perm.get("role")
        ctx["identity_override_allowed"] = override_perm.get("allowed", False)
        ctx["identity_override_reason"] = override_perm.get("reason")

        if manual_override and override_perm.get("allowed", False):
            return _finalize_policy_decision(
                action_name=action_name,
                allowed=True,
                reason=f"manual override allowed for identity {identity_name}",
                ctx=ctx,
                matched_rule="identity_policy_override",
                manual_override=True,
                policy_active=policy_active,
                identity_name=identity_name,
            )

    if not policy_active:
        return _finalize_policy_decision(
            action_name=action_name,
            allowed=True,
            reason="policy disabled",
            ctx=ctx,
            matched_rule="policy_disabled",
            manual_override=manual_override,
            policy_active=False,
            identity_name=identity_name,
        )

    if manual_override and rules.get("manual_override_allowed", True):
        return _finalize_policy_decision(
            action_name=action_name,
            allowed=True,
            reason="manual override allowed",
            ctx=ctx,
            matched_rule="manual_override_allowed",
            manual_override=True,
            policy_active=True,
            identity_name=identity_name,
        )

    security_mode = ctx.get("security_mode")
    quiet_hours_now = ctx.get("quiet_hours_now")
    active_routines = ctx.get("active_routines", [])

    if (
        action_name == "door_unlock"
        and rules.get("door_unlock_block_when_armed_away", True)
        and security_mode == "armed_away"
    ):
        return _finalize_policy_decision(
            action_name=action_name,
            allowed=False,
            reason="door unlock blocked while armed_away",
            ctx=ctx,
            matched_rule="door_unlock_block_when_armed_away",
            manual_override=manual_override,
            policy_active=True,
            identity_name=identity_name,
        )

    if (
        action_name == "lights_on"
        and rules.get("lights_on_block_during_night_mode", True)
        and "night_mode" in active_routines
    ):
        return _finalize_policy_decision(
            action_name=action_name,
            allowed=False,
            reason="lights on blocked during night_mode",
            ctx=ctx,
            matched_rule="lights_on_block_during_night_mode",
            manual_override=manual_override,
            policy_active=True,
            identity_name=identity_name,
        )

    if (
        action_name == "observer_scan"
        and rules.get("observer_scan_block_during_quiet_hours", True)
        and quiet_hours_now
    ):
        return _finalize_policy_decision(
            action_name=action_name,
            allowed=False,
            reason="observer scan blocked during quiet hours",
            ctx=ctx,
            matched_rule="observer_scan_block_during_quiet_hours",
            manual_override=manual_override,
            policy_active=True,
            identity_name=identity_name,
        )

    if (
        action_name == "observer_alert"
        and rules.get("observer_alert_always_allowed", True)
    ):
        return _finalize_policy_decision(
            action_name=action_name,
            allowed=True,
            reason="observer alert always allowed",
            ctx=ctx,
            matched_rule="observer_alert_always_allowed",
            manual_override=manual_override,
            policy_active=True,
            identity_name=identity_name,
        )

    return _finalize_policy_decision(
        action_name=action_name,
        allowed=True,
        reason="no blocking rule matched",
        ctx=ctx,
        matched_rule=None,
        manual_override=manual_override,
        policy_active=True,
        identity_name=identity_name,
    )


def policy_summary() -> Dict[str, Any]:
    data = load_device_policy()
    return {
        "enabled": data.get("enabled", True),
        "rules": data.get("rules", {}),
        "context": get_policy_context(),
        "meta": data.get("meta", {}),
    }