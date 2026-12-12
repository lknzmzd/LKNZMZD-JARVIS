import json
import os
import time
from typing import Any, Dict, Optional

from session_manager import get_active_user
from state import get_mode
from skills.occupancy import occupancy_is_room_occupied
from skills.security import security_mode_summary

DATA_DIR = "data"
CONTEXT_FILE = os.path.join(DATA_DIR, "context_adaptation.json")


def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def _load_json(path: str, default: Any):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _save_json(path: str, data: Any):
    _ensure_data_dir()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _default_data():
    return {
        "enabled": True,
        "auto_apply_contextual": False,
        "minimum_observations": 3,
        "users": {}
    }


def load_context_adaptation() -> Dict[str, Any]:
    return _load_json(CONTEXT_FILE, _default_data())


def save_context_adaptation(data: Dict[str, Any]):
    _save_json(CONTEXT_FILE, data)


def _norm(name: str) -> str:
    return name.strip().lower()


def contextual_enabled() -> bool:
    return bool(load_context_adaptation().get("enabled", True))


def set_contextual_enabled(enabled: bool) -> bool:
    data = load_context_adaptation()
    data["enabled"] = bool(enabled)
    save_context_adaptation(data)
    return data["enabled"]


def contextual_auto_apply_enabled() -> bool:
    return bool(load_context_adaptation().get("auto_apply_contextual", False))


def set_contextual_auto_apply(enabled: bool) -> bool:
    data = load_context_adaptation()
    data["auto_apply_contextual"] = bool(enabled)
    save_context_adaptation(data)
    return data["auto_apply_contextual"]


def get_context_minimum_observations() -> int:
    return int(load_context_adaptation().get("minimum_observations", 3))


def _time_bucket() -> str:
    hour = time.localtime().tm_hour
    if 5 <= hour < 12:
        return "morning"
    if 12 <= hour < 17:
        return "afternoon"
    if 17 <= hour < 22:
        return "evening"
    return "night"


def _occupancy_bucket() -> str:
    try:
        occupied = occupancy_is_room_occupied()
        text = str(occupied).lower()
        return "occupied" if "yes" in text or "true" in text or "occupied" in text else "not_occupied"
    except Exception:
        return "unknown"


def _security_bucket() -> str:
    try:
        text = str(security_mode_summary()).lower()
        if "armed_night" in text:
            return "armed_night"
        if "armed_away" in text:
            return "armed_away"
        if "armed_home" in text:
            return "armed_home"
        if "disarmed" in text:
            return "disarmed"
        return "unknown"
    except Exception:
        return "unknown"


def current_context_snapshot() -> Dict[str, str]:
    return {
        "time_bucket": _time_bucket(),
        "occupancy": _occupancy_bucket(),
        "security_mode": _security_bucket(),
        "system_mode": get_mode() or "normal",
    }


def _context_key(ctx: Dict[str, str]) -> str:
    return (
        f"time={ctx['time_bucket']}|"
        f"occupancy={ctx['occupancy']}|"
        f"security={ctx['security_mode']}|"
        f"mode={ctx['system_mode']}"
    )


def _ensure_user_struct(data: Dict[str, Any], user_name: str) -> Dict[str, Any]:
    users = data.setdefault("users", {})
    key = _norm(user_name)
    users.setdefault(key, {
        "name": user_name,
        "contexts": {},
        "last_updated": None,
    })
    return users[key]


def record_contextual_action(
    action_type: str,
    action_value: str,
    user_name: Optional[str] = None,
):
    if not contextual_enabled():
        return None

    resolved_user = user_name or get_active_user()
    if not resolved_user:
        return None

    data = load_context_adaptation()
    user = _ensure_user_struct(data, resolved_user)

    ctx = current_context_snapshot()
    ctx_key = _context_key(ctx)

    contexts = user.setdefault("contexts", {})
    entry = contexts.setdefault(ctx_key, {
        "context": ctx,
        "actions": {},
        "count": 0,
    })

    actions = entry.setdefault("actions", {})
    group = actions.setdefault(action_type, {})
    group[action_value] = int(group.get(action_value, 0)) + 1
    entry["count"] = int(entry.get("count", 0)) + 1
    user["last_updated"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())

    save_context_adaptation(data)

    return {
        "user": resolved_user,
        "context": ctx,
        "action_type": action_type,
        "action_value": action_value,
    }


def _best_candidate(counter_map: Dict[str, int], minimum: int) -> Optional[str]:
    if not counter_map:
        return None
    best_key = None
    best_value = -1
    for key, value in counter_map.items():
        if value > best_value:
            best_key = key
            best_value = value
    if best_value < minimum:
        return None
    return best_key


def infer_contextual_preferences_for_user(user_name: str) -> Optional[Dict[str, Any]]:
    data = load_context_adaptation()
    user = data.get("users", {}).get(_norm(user_name))
    if not user:
        return None

    ctx = current_context_snapshot()
    ctx_key = _context_key(ctx)
    entry = user.get("contexts", {}).get(ctx_key)

    if not entry:
        return None

    minimum = get_context_minimum_observations()
    actions = entry.get("actions", {})

    learned = {
        "user": user_name,
        "context": ctx,
        "context_key": ctx_key,
        "learned_mode": _best_candidate(actions.get("mode", {}), minimum),
        "learned_lighting": _best_candidate(actions.get("lighting", {}), minimum),
        "learned_observer_behavior": _best_candidate(actions.get("observer_behavior", {}), minimum),
    }

    if not any([
        learned["learned_mode"],
        learned["learned_lighting"],
        learned["learned_observer_behavior"],
    ]):
        return None

    return learned


def get_active_user_contextual_preferences() -> Optional[Dict[str, Any]]:
    active = get_active_user()
    if not active:
        return None
    return infer_contextual_preferences_for_user(active)


def list_context_adaptation() -> Dict[str, Any]:
    return load_context_adaptation()