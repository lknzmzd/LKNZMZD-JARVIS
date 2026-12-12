import json
import os
import time
from typing import Dict, Any, List

from presence_zones import recent_presence_events

DATA_DIR = "data"
ROOM_STATE_FILE = os.path.join(DATA_DIR, "room_state.json")


ENTRY_ZONES = {"door_area", "entry_table"}
DESK_ZONES = {"desk_left", "desk_center", "desk_right"}
GENERAL_ROOM_ZONES = {"room_center"}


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


def _default_state():
    return {
        "occupied": False,
        "room_activity": "idle",
        "entry_activity": "idle",
        "desk_activity": "idle",
        "active_zones": [],
        "dominant_zone": None,
        "zone_counts": {},
        "presence_count_recent": 0,
        "presence_sources": [],
        "inference_window_hours": 1.0,
        "last_updated_ts": None,
        "last_updated_iso": None,
        "notes": "",
        "state_version": 2,
    }


def _normalize_room_state(data: Dict[str, Any]) -> Dict[str, Any]:
    default = _default_state()

    if not isinstance(data, dict):
        return default

    data.setdefault("occupied", default["occupied"])
    data.setdefault("room_activity", default["room_activity"])
    data.setdefault("entry_activity", default["entry_activity"])
    data.setdefault("desk_activity", default["desk_activity"])
    data.setdefault("active_zones", default["active_zones"])
    data.setdefault("dominant_zone", default["dominant_zone"])
    data.setdefault("zone_counts", default["zone_counts"])
    data.setdefault("presence_count_recent", default["presence_count_recent"])
    data.setdefault("presence_sources", default["presence_sources"])
    data.setdefault("inference_window_hours", default["inference_window_hours"])
    data.setdefault("last_updated_ts", default["last_updated_ts"])
    data.setdefault("last_updated_iso", default["last_updated_iso"])
    data.setdefault("notes", default["notes"])
    data.setdefault("state_version", default["state_version"])

    if not isinstance(data["active_zones"], list):
        data["active_zones"] = []

    if not isinstance(data["zone_counts"], dict):
        data["zone_counts"] = {}

    if not isinstance(data["presence_sources"], list):
        data["presence_sources"] = []

    data["occupied"] = bool(data["occupied"])
    data["notes"] = str(data.get("notes", ""))

    return data


def load_room_state() -> Dict[str, Any]:
    data = _load_json(ROOM_STATE_FILE, _default_state())
    return _normalize_room_state(data)


def save_room_state(data: Dict[str, Any]):
    normalized = _normalize_room_state(data)
    _save_json(ROOM_STATE_FILE, normalized)


def _build_zone_counts(events: List[Dict[str, Any]]) -> Dict[str, int]:
    zone_counts: Dict[str, int] = {}

    for event in events:
        payload = event.get("payload", {})
        if not isinstance(payload, dict):
            payload = {}

        zone = str(payload.get("zone", "unknown_zone")).strip() or "unknown_zone"
        zone_counts[zone] = zone_counts.get(zone, 0) + 1

    return zone_counts


def _build_presence_sources(events: List[Dict[str, Any]]) -> List[str]:
    sources = set()

    for event in events:
        payload = event.get("payload", {})
        if not isinstance(payload, dict):
            payload = {}

        camera_name = payload.get("camera")
        if camera_name:
            sources.add(str(camera_name))

        source_name = event.get("source")
        if source_name:
            sources.add(str(source_name))

    return sorted(list(sources))


def _dominant_zone(zone_counts: Dict[str, int]) -> str | None:
    if not zone_counts:
        return None

    return max(zone_counts.items(), key=lambda item: item[1])[0]


def infer_room_state(hours: float = 1.0) -> Dict[str, Any]:
    """
    Infer a simple occupancy / room state model from recent presence events.
    """
    try:
        hours = float(hours)
    except (TypeError, ValueError):
        hours = 1.0

    if hours <= 0:
        hours = 1.0

    events = recent_presence_events(hours=hours)

    state = _default_state()
    state["inference_window_hours"] = hours
    state["presence_count_recent"] = len(events)
    state["presence_sources"] = _build_presence_sources(events)

    if not events:
        state["occupied"] = False
        state["room_activity"] = "idle"
        state["entry_activity"] = "idle"
        state["desk_activity"] = "idle"
        state["active_zones"] = []
        state["dominant_zone"] = None
        state["zone_counts"] = {}
        state["notes"] = "No recent presence detected."
        state["last_updated_ts"] = _now_ts()
        state["last_updated_iso"] = _now_iso()
        save_room_state(state)
        return state

    zone_counts = _build_zone_counts(events)
    active_zones = [zone for zone, count in zone_counts.items() if count > 0]
    dominant_zone = _dominant_zone(zone_counts)

    state["occupied"] = True
    state["active_zones"] = sorted(active_zones)
    state["dominant_zone"] = dominant_zone
    state["zone_counts"] = zone_counts

    # entry activity
    if any(z in ENTRY_ZONES for z in active_zones):
        state["entry_activity"] = "active"
    else:
        state["entry_activity"] = "idle"

    # desk activity
    if any(z in DESK_ZONES for z in active_zones):
        state["desk_activity"] = "active"
    else:
        state["desk_activity"] = "idle"

    # room activity summary
    if state["entry_activity"] == "active" and state["desk_activity"] == "active":
        state["room_activity"] = "mixed_activity"
    elif state["desk_activity"] == "active":
        state["room_activity"] = "desk_focus"
    elif state["entry_activity"] == "active":
        state["room_activity"] = "entry_activity"
    elif any(z in GENERAL_ROOM_ZONES for z in active_zones):
        state["room_activity"] = "general_presence"
    else:
        state["room_activity"] = "occupied_low_activity"

    # notes / interpretation
    if state["desk_activity"] == "active" and state["entry_activity"] == "idle":
        state["notes"] = "Likely someone is working or staying near the desk."
    elif state["entry_activity"] == "active" and state["desk_activity"] == "idle":
        state["notes"] = "Likely entry or movement near the door."
    elif state["room_activity"] == "mixed_activity":
        state["notes"] = "Movement across multiple important zones."
    elif dominant_zone:
        state["notes"] = f"General room presence detected, strongest in {dominant_zone}."
    else:
        state["notes"] = "General room presence detected."

    state["last_updated_ts"] = _now_ts()
    state["last_updated_iso"] = _now_iso()
    save_room_state(state)
    return state


def get_room_state() -> Dict[str, Any]:
    return load_room_state()


def set_room_notes(notes: str) -> Dict[str, Any]:
    state = load_room_state()
    state["notes"] = str(notes).strip()
    state["last_updated_ts"] = _now_ts()
    state["last_updated_iso"] = _now_iso()
    save_room_state(state)
    return state


def clear_room_state() -> Dict[str, Any]:
    state = _default_state()
    state["last_updated_ts"] = _now_ts()
    state["last_updated_iso"] = _now_iso()
    save_room_state(state)
    return state


def room_state_summary() -> Dict[str, Any]:
    state = load_room_state()

    return {
        "occupied": state.get("occupied", False),
        "room_activity": state.get("room_activity", "idle"),
        "entry_activity": state.get("entry_activity", "idle"),
        "desk_activity": state.get("desk_activity", "idle"),
        "dominant_zone": state.get("dominant_zone"),
        "active_zone_count": len(state.get("active_zones", [])),
        "presence_count_recent": state.get("presence_count_recent", 0),
        "last_updated_iso": state.get("last_updated_iso"),
        "notes": state.get("notes", ""),
    }