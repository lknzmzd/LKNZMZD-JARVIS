import json
import os
import time
from typing import Dict, Any, List, Optional

DATA_DIR = "data"
ROUTINES_FILE = os.path.join(DATA_DIR, "routines.json")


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


def _default_routines():
    return {
        "enabled": False,
        "timezone_note": "local system time",
        "routines": []
    }


def load_routines() -> Dict[str, Any]:
    return _load_json(ROUTINES_FILE, _default_routines())


def save_routines(data: Dict[str, Any]):
    _save_json(ROUTINES_FILE, data)


def routines_enabled() -> bool:
    return bool(load_routines().get("enabled", False))


def set_routines_enabled(enabled: bool):
    data = load_routines()
    data["enabled"] = bool(enabled)
    save_routines(data)
    return data["enabled"]


def _current_day_code() -> str:
    codes = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
    return codes[time.localtime().tm_wday]


def _current_hour() -> int:
    return time.localtime().tm_hour


def _hour_in_range(current_hour: int, start_hour: int, end_hour: int) -> bool:
    if start_hour < end_hour:
        return start_hour <= current_hour < end_hour
    return current_hour >= start_hour or current_hour < end_hour


def get_active_routines() -> List[Dict[str, Any]]:
    data = load_routines()
    if not data.get("enabled", False):
        return []

    current_day = _current_day_code()
    current_hour = _current_hour()

    active = []
    for routine in data.get("routines", []):
        if not routine.get("enabled", False):
            continue

        days = routine.get("days", [])
        if current_day not in days:
            continue

        start_hour = int(routine.get("start_hour", 0))
        end_hour = int(routine.get("end_hour", 0))

        if _hour_in_range(current_hour, start_hour, end_hour):
            active.append(routine)

    return active


def get_routine_summary() -> Dict[str, Any]:
    data = load_routines()
    active = get_active_routines()

    return {
        "enabled": data.get("enabled", False),
        "current_day": _current_day_code(),
        "current_hour": _current_hour(),
        "active_routines": [r.get("name", "unnamed") for r in active],
        "all_routines": [r.get("name", "unnamed") for r in data.get("routines", [])],
    }


def get_routine_by_name(name: str) -> Optional[Dict[str, Any]]:
    data = load_routines()
    for routine in data.get("routines", []):
        if routine.get("name", "").lower() == name.strip().lower():
            return routine
    return None