import json
import os
from typing import Dict, Any, Optional

from session_manager import get_active_user

DATA_DIR = "data"
PREFERENCES_FILE = os.path.join(DATA_DIR, "preferences.json")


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


def _default_preferences():
    return {"users": {}}


def load_preferences() -> Dict[str, Any]:
    return _load_json(PREFERENCES_FILE, _default_preferences())


def save_preferences(data: Dict[str, Any]):
    _save_json(PREFERENCES_FILE, data)


def _norm(name: str) -> str:
    return name.strip().lower()


def get_user_preferences(name: str) -> Optional[Dict[str, Any]]:
    data = load_preferences()
    return data.get("users", {}).get(_norm(name))


def set_user_preferences(
    name: str,
    preferred_mode: Optional[str] = None,
    preferred_lighting: Optional[str] = None,
    preferred_observer_behavior: Optional[str] = None,
    auto_apply_on_session_start: Optional[bool] = None,
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    data = load_preferences()
    users = data.setdefault("users", {})
    key = _norm(name)

    current = users.get(key, {
        "preferred_mode": "normal",
        "preferred_lighting": "normal",
        "preferred_observer_behavior": "observer_idle",
        "auto_apply_on_session_start": True,
        "notes": ""
    })

    if preferred_mode is not None:
        current["preferred_mode"] = preferred_mode
    if preferred_lighting is not None:
        current["preferred_lighting"] = preferred_lighting
    if preferred_observer_behavior is not None:
        current["preferred_observer_behavior"] = preferred_observer_behavior
    if auto_apply_on_session_start is not None:
        current["auto_apply_on_session_start"] = bool(auto_apply_on_session_start)
    if notes is not None:
        current["notes"] = notes

    users[key] = current
    save_preferences(data)
    return current


def list_preferences() -> Dict[str, Any]:
    return load_preferences().get("users", {})


def get_active_user_preferences() -> Optional[Dict[str, Any]]:
    active = get_active_user()
    if not active:
        return None
    return get_user_preferences(active)