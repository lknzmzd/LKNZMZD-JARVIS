import time
from typing import Dict, Any, List, Optional

from events import emit_event, read_events
from jarvis.memory.memory_store import remember_person_seen
from camera_registry import get_camera_zone


def _normalize_name(value: str, fallback: str) -> str:
    text = str(value).strip()
    return text if text else fallback


def _safe_hours(hours: float, default: float = 3.0) -> float:
    try:
        hours = float(hours)
    except (TypeError, ValueError):
        return default

    if hours <= 0:
        return default

    return hours


def _safe_limit(limit: int, default: int = 1000) -> int:
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        return default

    if limit <= 0:
        return default

    return limit


def register_presence(
    camera_name: str,
    person_name: str = "unknown_person",
    recognized: bool = False,
    confidence: float = 0.5,
    notes: str = "",
) -> Dict[str, Any]:
    camera_name = _normalize_name(camera_name, "unknown_camera")
    person_name = _normalize_name(person_name, "unknown_person")
    zone = get_camera_zone(camera_name) or "unknown_zone"

    saved = remember_person_seen(
        person_name=person_name,
        location=zone,
        confidence=confidence,
        recognized=recognized,
        notes=notes or f"detected by {camera_name}",
    )

    event_payload = {
        "camera": camera_name,
        "camera_name": camera_name,
        "zone": zone,
        "person_name": person_name,
        "recognized": bool(recognized),
        "confidence": float(confidence),
        "notes": str(notes).strip(),
    }

    event = emit_event(
        "presence.detected",
        event_payload,
        source="presence_zones"
    )

    return {
        "saved_person": saved,
        "event": event,
        "zone": zone,
        "camera_name": camera_name,
        "person_name": person_name,
        "recognized": bool(recognized),
        "confidence": float(confidence),
    }


def recent_presence_events(hours: float = 3.0, limit: int = 1000) -> List[Dict[str, Any]]:
    hours = _safe_hours(hours, 3.0)
    limit = _safe_limit(limit, 1000)

    since_ts = time.time() - (hours * 3600)
    events = read_events(limit=limit)

    results = []
    for event in events:
        ts = float(event.get("timestamp", 0) or 0)
        if ts < since_ts:
            continue
        if event.get("type") == "presence.detected":
            results.append(event)

    return results


def recent_presence_by_zone(zone: str, hours: float = 3.0, limit: int = 1000) -> List[Dict[str, Any]]:
    zone = _normalize_name(zone, "unknown_zone")
    events = recent_presence_events(hours=hours, limit=limit)

    results = []
    for event in events:
        payload = event.get("payload", {})
        if payload.get("zone", "unknown_zone") == zone:
            results.append(event)

    return results


def recent_presence_by_camera(camera_name: str, hours: float = 3.0, limit: int = 1000) -> List[Dict[str, Any]]:
    camera_name = _normalize_name(camera_name, "unknown_camera")
    events = recent_presence_events(hours=hours, limit=limit)

    results = []
    for event in events:
        payload = event.get("payload", {})
        event_camera = payload.get("camera_name") or payload.get("camera") or "unknown_camera"
        if event_camera == camera_name:
            results.append(event)

    return results


def recent_presence_by_person(person_name: str, hours: float = 3.0, limit: int = 1000) -> List[Dict[str, Any]]:
    person_name = _normalize_name(person_name, "unknown_person")
    events = recent_presence_events(hours=hours, limit=limit)

    results = []
    for event in events:
        payload = event.get("payload", {})
        if payload.get("person_name", "unknown_person") == person_name:
            results.append(event)

    return results


def recent_recognized_presence(hours: float = 3.0, limit: int = 1000) -> List[Dict[str, Any]]:
    events = recent_presence_events(hours=hours, limit=limit)

    results = []
    for event in events:
        payload = event.get("payload", {})
        if bool(payload.get("recognized", False)):
            results.append(event)

    return results


def presence_summary_by_zone(hours: float = 3.0, limit: int = 1000) -> Dict[str, Any]:
    events = recent_presence_events(hours=hours, limit=limit)

    zones: Dict[str, int] = {}
    for event in events:
        payload = event.get("payload", {})
        zone = payload.get("zone", "unknown_zone")
        zones[zone] = zones.get(zone, 0) + 1

    return {
        "hours": _safe_hours(hours, 3.0),
        "zones": zones,
        "event_count": len(events),
    }


def presence_summary_by_camera(hours: float = 3.0, limit: int = 1000) -> Dict[str, Any]:
    events = recent_presence_events(hours=hours, limit=limit)

    cameras: Dict[str, int] = {}
    for event in events:
        payload = event.get("payload", {})
        camera_name = payload.get("camera_name") or payload.get("camera") or "unknown_camera"
        cameras[camera_name] = cameras.get(camera_name, 0) + 1

    return {
        "hours": _safe_hours(hours, 3.0),
        "cameras": cameras,
        "event_count": len(events),
    }


def presence_summary_by_person(hours: float = 3.0, limit: int = 1000) -> Dict[str, Any]:
    events = recent_presence_events(hours=hours, limit=limit)

    people: Dict[str, int] = {}
    recognized_count = 0

    for event in events:
        payload = event.get("payload", {})
        person_name = payload.get("person_name", "unknown_person")
        people[person_name] = people.get(person_name, 0) + 1

        if bool(payload.get("recognized", False)):
            recognized_count += 1

    return {
        "hours": _safe_hours(hours, 3.0),
        "people": people,
        "recognized_count": recognized_count,
        "event_count": len(events),
    }


def presence_overview(hours: float = 3.0, limit: int = 1000) -> Dict[str, Any]:
    events = recent_presence_events(hours=hours, limit=limit)

    zones = {}
    cameras = {}
    people = {}
    recognized_count = 0

    for event in events:
        payload = event.get("payload", {})
        zone = payload.get("zone", "unknown_zone")
        camera_name = payload.get("camera_name") or payload.get("camera") or "unknown_camera"
        person_name = payload.get("person_name", "unknown_person")

        zones[zone] = zones.get(zone, 0) + 1
        cameras[camera_name] = cameras.get(camera_name, 0) + 1
        people[person_name] = people.get(person_name, 0) + 1

        if bool(payload.get("recognized", False)):
            recognized_count += 1

    dominant_zone = max(zones, key=zones.get) if zones else None
    dominant_camera = max(cameras, key=cameras.get) if cameras else None
    most_seen_person = max(people, key=people.get) if people else None

    return {
        "hours": _safe_hours(hours, 3.0),
        "event_count": len(events),
        "recognized_count": recognized_count,
        "zones": zones,
        "cameras": cameras,
        "people": people,
        "dominant_zone": dominant_zone,
        "dominant_camera": dominant_camera,
        "most_seen_person": most_seen_person,
    }