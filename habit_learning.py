import json
import os
import time
from typing import Any, Dict, Optional

from session_manager import get_active_user

DATA_DIR = "data"
HABITS_FILE = os.path.join(DATA_DIR, "habits.json")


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


def _default_habits():
    return {
        "users": {},
        "adaptive_enabled": True,
        "auto_apply_learned_preferences": False,
        "minimum_observations": 3
    }


def load_habits() -> Dict[str, Any]:
    return _load_json(HABITS_FILE, _default_habits())


def save_habits(data: Dict[str, Any]):
    _save_json(HABITS_FILE, data)


def _norm(name: str) -> str:
    return name.strip().lower()


def _hour_bucket() -> str:
    hour = time.localtime().tm_hour
    if 5 <= hour < 12:
        return "morning"
    if 12 <= hour < 17:
        return "afternoon"
    if 17 <= hour < 22:
        return "evening"
    return "night"


def adaptive_enabled() -> bool:
    return bool(load_habits().get("adaptive_enabled", True))


def set_adaptive_enabled(enabled: bool) -> bool:
    data = load_habits()
    data["adaptive_enabled"] = bool(enabled)
    save_habits(data)
    return data["adaptive_enabled"]


def auto_apply_learned_enabled() -> bool:
    return bool(load_habits().get("auto_apply_learned_preferences", False))


def set_auto_apply_learned(enabled: bool) -> bool:
    data = load_habits()
    data["auto_apply_learned_preferences"] = bool(enabled)
    save_habits(data)
    return data["auto_apply_learned_preferences"]


def get_minimum_observations() -> int:
    return int(load_habits().get("minimum_observations", 3))


def _ensure_user_struct(data: Dict[str, Any], user_name: str) -> Dict[str, Any]:
    users = data.setdefault("users", {})
    key = _norm(user_name)
    users.setdefault(key, {
        "name": user_name,
        "actions": {},
        "time_buckets": {},
        "last_updated": None,
    })
    return users[key]


def record_user_action(
    action_type: str,
    action_value: str,
    user_name: Optional[str] = None,
):
    if not adaptive_enabled():
        return None

    resolved_user = user_name or get_active_user()
    if not resolved_user:
        return None

    data = load_habits()
    user = _ensure_user_struct(data, resolved_user)

    actions = user.setdefault("actions", {})
    action_group = actions.setdefault(action_type, {})
    action_group[action_value] = int(action_group.get(action_value, 0)) + 1

    bucket_name = _hour_bucket()
    time_buckets = user.setdefault("time_buckets", {})
    bucket = time_buckets.setdefault(bucket_name, {})
    bucket_group = bucket.setdefault(action_type, {})
    bucket_group[action_value] = int(bucket_group.get(action_value, 0)) + 1

    user["last_updated"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    save_habits(data)

    return {
        "user": resolved_user,
        "action_type": action_type,
        "action_value": action_value,
        "bucket": bucket_name,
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


def infer_learned_preferences_for_user(user_name: str) -> Optional[Dict[str, Any]]:
    data = load_habits()
    user = data.get("users", {}).get(_norm(user_name))
    if not user:
        return None

    minimum = get_minimum_observations()
    bucket_name = _hour_bucket()

    actions = user.get("actions", {})
    time_buckets = user.get("time_buckets", {})
    bucket = time_buckets.get(bucket_name, {})

    learned = {
        "user": user_name,
        "time_bucket": bucket_name,
        "learned_mode": _best_candidate(
            bucket.get("mode", {}) or actions.get("mode", {}),
            minimum
        ),
        "learned_lighting": _best_candidate(
            bucket.get("lighting", {}) or actions.get("lighting", {}),
            minimum
        ),
        "learned_observer_behavior": _best_candidate(
            bucket.get("observer_behavior", {}) or actions.get("observer_behavior", {}),
            minimum
        ),
    }

    if not any([
        learned["learned_mode"],
        learned["learned_lighting"],
        learned["learned_observer_behavior"],
    ]):
        return None

    return learned


def get_active_user_learned_preferences() -> Optional[Dict[str, Any]]:
    active = get_active_user()
    if not active:
        return None
    return infer_learned_preferences_for_user(active)


def list_habits() -> Dict[str, Any]:
    return load_habits()