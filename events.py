import json
import os
import time
import uuid
from typing import Any, Dict, List, Optional

DATA_DIR = "data"
EVENTS_FILE = os.path.join(DATA_DIR, "events.jsonl")


def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def _now_ts() -> float:
    return time.time()


def _now_iso() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


def _safe_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _matches_payload_filters(
    event: Dict[str, Any],
    payload_filters: Optional[Dict[str, Any]] = None,
) -> bool:
    if not payload_filters:
        return True

    payload = event.get("payload", {})
    if not isinstance(payload, dict):
        return False

    for key, expected_value in payload_filters.items():
        if payload.get(key) != expected_value:
            return False

    return True


def emit_event(
    event_type: str,
    payload: Optional[Dict[str, Any]] = None,
    source: str = "system",
    level: str = "info",
    command_id: Optional[str] = None,
    session_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Append a single event to data/events.jsonl
    """
    _ensure_data_dir()

    payload = payload or {}

    event = {
        "event_id": str(uuid.uuid4()),
        "timestamp": _now_ts(),
        "timestamp_iso": _now_iso(),
        "type": event_type,
        "source": source,
        "level": level,
        "command_id": command_id or payload.get("command_id"),
        "session_id": session_id or payload.get("session_id"),
        "payload": payload,
    }

    with open(EVENTS_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")

    return event


def read_events(limit: int = 100) -> List[Dict[str, Any]]:
    """
    Read the last N events from the event log.
    """
    limit = max(1, _safe_int(limit, 100))

    if not os.path.exists(EVENTS_FILE):
        return []

    with open(EVENTS_FILE, "r", encoding="utf-8") as f:
        lines = f.readlines()

    lines = lines[-limit:]
    events: List[Dict[str, Any]] = []

    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
            if isinstance(event, dict):
                events.append(event)
        except json.JSONDecodeError:
            continue

    return events


def find_events(
    event_type: Optional[str] = None,
    source: Optional[str] = None,
    level: Optional[str] = None,
    command_id: Optional[str] = None,
    session_id: Optional[str] = None,
    payload_filters: Optional[Dict[str, Any]] = None,
    limit: int = 100,
    search_limit: int = 2000,
) -> List[Dict[str, Any]]:
    """
    Filter recent events by type/source/level/command_id/session_id/payload.
    """
    limit = max(1, _safe_int(limit, 100))
    search_limit = max(limit, _safe_int(search_limit, 2000))

    events = read_events(limit=search_limit)
    results: List[Dict[str, Any]] = []

    for event in events:
        if event_type and event.get("type") != event_type:
            continue
        if source and event.get("source") != source:
            continue
        if level and event.get("level") != level:
            continue
        if command_id and event.get("command_id") != command_id:
            continue
        if session_id and event.get("session_id") != session_id:
            continue
        if not _matches_payload_filters(event, payload_filters):
            continue

        results.append(event)

    return results[-limit:]


def get_last_event(
    event_type: Optional[str] = None,
    source: Optional[str] = None,
    level: Optional[str] = None,
    command_id: Optional[str] = None,
    session_id: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Get the most recent event matching the given filters.
    """
    events = read_events(limit=2000)
    if not events:
        return None

    for event in reversed(events):
        if event_type and event.get("type") != event_type:
            continue
        if source and event.get("source") != source:
            continue
        if level and event.get("level") != level:
            continue
        if command_id and event.get("command_id") != command_id:
            continue
        if session_id and event.get("session_id") != session_id:
            continue
        return event

    return None


def count_events(
    event_type: Optional[str] = None,
    source: Optional[str] = None,
    level: Optional[str] = None,
    command_id: Optional[str] = None,
    session_id: Optional[str] = None,
    payload_filters: Optional[Dict[str, Any]] = None,
    search_limit: int = 5000,
) -> int:
    """
    Count matching events in the recent event window.
    """
    events = find_events(
        event_type=event_type,
        source=source,
        level=level,
        command_id=command_id,
        session_id=session_id,
        payload_filters=payload_filters,
        limit=search_limit,
        search_limit=search_limit,
    )
    return len(events)


def get_recent_event_types(limit: int = 100) -> List[str]:
    """
    Return recent event types in order.
    """
    events = read_events(limit=limit)
    return [str(event.get("type", "")) for event in events if event.get("type")]


def clear_events() -> str:
    """
    Clears the event log.
    """
    _ensure_data_dir()
    with open(EVENTS_FILE, "w", encoding="utf-8") as f:
        f.write("")
    return "Event log cleared."


def trim_events(max_events: int = 5000) -> str:
    """
    Keep only the most recent max_events entries.
    """
    max_events = max(1, _safe_int(max_events, 5000))

    if not os.path.exists(EVENTS_FILE):
        return "No event log found."

    with open(EVENTS_FILE, "r", encoding="utf-8") as f:
        lines = f.readlines()

    trimmed = lines[-max_events:]

    with open(EVENTS_FILE, "w", encoding="utf-8") as f:
        f.writelines(trimmed)

    return f"Trimmed event log to {len(trimmed)} events."

def replay_timeline(limit: int = 200, group_by: str = "minute") -> Dict[str, Any]:
    events = read_events(limit=limit)
    buckets: Dict[str, Dict[str, Any]] = {}
    for event in events:
        ts = str(event.get("timestamp_iso", ""))
        key = ts[:13] if group_by == "hour" else ts[:16]
        if not key:
            key = "unknown"
        bucket = buckets.setdefault(key, {"bucket": key, "items": [], "counts": {}})
        bucket["items"].append(event)
        etype = str(event.get("type", "unknown"))
        bucket["counts"][etype] = bucket["counts"].get(etype, 0) + 1
    return {"items": events, "buckets": list(buckets.values())[-50:], "total": len(events)}
