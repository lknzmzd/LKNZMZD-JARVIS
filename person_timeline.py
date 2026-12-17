import time
from typing import Dict, Any, List, Optional

from jarvis.memory.memory_store import list_people, get_person_info
from events import read_events


def _now_ts() -> float:
    return time.time()


def _hours_ago_to_ts(hours: float) -> float:
    return _now_ts() - (hours * 3600)


def _period_to_hours(period: str) -> float:
    p = period.strip().lower()

    if p in {"last hour", "past hour", "1 hour"}:
        return 1.0
    if p in {"last 2 hours", "past 2 hours", "2 hours"}:
        return 2.0
    if p in {"last 6 hours", "past 6 hours", "6 hours"}:
        return 6.0
    if p in {"today"}:
        return 24.0
    if p in {"this morning"}:
        return 6.0
    if p in {"recently"}:
        return 3.0

    return 24.0


def person_last_seen(person_name: str) -> Optional[Dict[str, Any]]:
    return get_person_info(person_name)


def people_seen_in_period(period: str = "today") -> List[Dict[str, Any]]:
    hours = _period_to_hours(period)
    since_ts = _hours_ago_to_ts(hours)

    people = []
    for person in list_people():
        ts = float(person.get("last_seen_timestamp", 0) or 0)
        if ts >= since_ts:
            people.append(person)

    return people


def access_events_in_period(period: str = "today") -> List[Dict[str, Any]]:
    hours = _period_to_hours(period)
    since_ts = _hours_ago_to_ts(hours)

    relevant_types = {
        "door.unlock",
        "door.lock",
        "door.unlock_authorized",
        "door.unlock_denied",
        "door.authorization_checked",
    }

    events = read_events(limit=1000)
    results = []

    for event in events:
        ts = float(event.get("timestamp", 0) or 0)
        if ts < since_ts:
            continue
        if event.get("type") in relevant_types:
            results.append(event)

    return results


def person_related_events(person_name: str, period: str = "today") -> List[Dict[str, Any]]:
    hours = _period_to_hours(period)
    since_ts = _hours_ago_to_ts(hours)
    target = person_name.strip().lower()

    events = read_events(limit=1000)
    results = []

    for event in events:
        ts = float(event.get("timestamp", 0) or 0)
        if ts < since_ts:
            continue

        payload = event.get("payload", {})
        payload_text = str(payload).lower()

        if target in payload_text:
            results.append(event)

    return results


def recent_people_movements(period: str = "today") -> List[Dict[str, Any]]:
    hours = _period_to_hours(period)
    since_ts = _hours_ago_to_ts(hours)

    people = []
    for person in list_people():
        ts = float(person.get("last_seen_timestamp", 0) or 0)
        if ts >= since_ts:
            people.append({
                "name": person.get("name"),
                "location": person.get("last_seen_location"),
                "last_seen_iso": person.get("last_seen_iso"),
                "confidence": person.get("confidence"),
                "recognized": person.get("recognized"),
            })

    return people