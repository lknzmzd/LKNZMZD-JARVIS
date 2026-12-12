from __future__ import annotations

from typing import Any, Dict, List

from autonomy import autonomy_status, get_autonomy_events
from events import read_events, replay_timeline
from hardware import hardware_status
from memory import load_memory, get_note_entries, list_tasks
from room_state import get_room_state
from security import security_summary, security_status
from session_manager import get_active_user, get_present_users
from state import load_state
from camera_registry import list_cameras
from operator_controls import current_operator
from approval_manager import approval_summary
from operator_auth import session_summary


def _level_counts(events: List[Dict[str, Any]]) -> Dict[str, int]:
    counts = {"info": 0, "warning": 0, "error": 0, "critical": 0}
    for event in events:
        level = str(event.get("level", "info")).lower()
        counts[level] = counts.get(level, 0) + 1
    return counts


def _parse_status_string(text: Any) -> Dict[str, Any]:
    if isinstance(text, dict):
        return text
    result: Dict[str, Any] = {"raw": text}
    if not isinstance(text, str):
        return result
    for part in text.split("|"):
        if "=" in part:
            key, value = part.split("=", 1)
        elif ":" in part:
            key, value = part.split(":", 1)
        else:
            continue
        key = key.strip().lower().replace(" ", "_")
        value = value.strip()
        result[key] = value.lower() == "true" if value.lower() in {"true", "false"} else value
    return result


def build_monitor_overview() -> Dict[str, Any]:
    state = load_state()
    memory = load_memory()
    autonomy = _parse_status_string(autonomy_status())
    hardware = _parse_status_string(hardware_status())
    security_cfg = security_status()
    security = security_summary()
    room = get_room_state()
    events = read_events(limit=150)
    recent_events = events[-30:]
    autonomy_events = get_autonomy_events()[-10:]
    notes = get_note_entries(limit=6)
    tasks = list_tasks()
    devices = state.get("devices", {}) if isinstance(state.get("devices"), dict) else {}
    runtime = state.get("runtime", {}) if isinstance(state.get("runtime"), dict) else {}
    connected = bool(hardware.get("connected", False)) or str(hardware.get("raw", "")).startswith("connected")
    autonomy_running = bool(autonomy.get("autonomy_running", False)) or bool(autonomy.get("running", False))
    cameras = list_cameras()
    operator = current_operator()
    approvals = approval_summary()
    sessions = session_summary()
    return {
        "topbar": {
            "mode": state.get("mode", "normal"),
            "autonomy_running": autonomy_running,
            "autonomy_enabled": autonomy_running,
            "security_enabled": bool(security.get("enabled", False)),
            "security_mode": security_cfg.get("armed_mode", "off"),
            "hardware_connected": connected,
            "active_user": get_active_user() or runtime.get("active_user"),
            "present_users": get_present_users(),
            "active_project": state.get("active_project"),
        },
        "current": {
            "last_command": memory.get("last_command"),
            "last_response": memory.get("last_response"),
            "last_task": state.get("last_task"),
            "active_project": state.get("active_project"),
            "camera_open": bool(state.get("camera_open", False)),
        },
        "security": security,
        "occupancy": room,
        "devices": {
            "door": devices.get("door", {}),
            "lights": devices.get("lights", {}),
            "observer": devices.get("observer", {}),
            "hardware": devices.get("hardware", {"connected": connected, "raw": hardware.get("raw")}),
            "camera": devices.get("camera", {}),
        },
        "autonomy": autonomy,
        "autonomy_feed": autonomy_events,
        "events": {"items": recent_events, "counts": _level_counts(events), "timeline": replay_timeline(limit=120)},
        "memory": {"notes": notes, "tasks": tasks[-8:] if isinstance(tasks, list) else tasks},
        "operator": operator,
        "operator_sessions": sessions,
        "approvals": approvals,
        "cameras": cameras,
    }
