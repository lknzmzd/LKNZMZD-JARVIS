import time
from typing import List, Dict, Any, Optional

from tracked_objects import tracked_object_status
from jarvis.memory.memory_store import list_objects, list_people


def _now_ts() -> float:
    return time.time()


def _hours_ago_to_ts(hours: float) -> float:
    return _now_ts() - (hours * 3600)


def _filter_history_since(history: List[Dict[str, Any]], since_ts: float) -> List[Dict[str, Any]]:
    return [
        item for item in history
        if float(item.get("timestamp", 0)) >= since_ts
    ]


def _period_to_hours(period: str) -> Optional[float]:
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

    return None


def object_history_in_period(object_name: str, period: str) -> Optional[Dict[str, Any]]:
    item = tracked_object_status(object_name)
    if not item:
        return None

    history = item.get("history", [])
    hours = _period_to_hours(period)
    if hours is None:
        hours = 24.0

    filtered = _filter_history_since(history, _hours_ago_to_ts(hours))

    return {
        "object_name": item["name"],
        "period": period,
        "entries": filtered,
    }


def object_moved_recently(object_name: str, hours: float = 3.0) -> Optional[Dict[str, Any]]:
    item = tracked_object_status(object_name)
    if not item:
        return None

    history = item.get("history", [])
    filtered = _filter_history_since(history, _hours_ago_to_ts(hours))

    unique_locations = []
    for entry in filtered:
        loc = entry.get("location")
        if loc and loc not in unique_locations:
            unique_locations.append(loc)

    return {
        "object_name": item["name"],
        "hours": hours,
        "entries": filtered,
        "unique_locations": unique_locations,
        "moved": len(unique_locations) > 1,
    }


def room_changes_recently(hours: float = 3.0) -> Dict[str, Any]:
    since_ts = _hours_ago_to_ts(hours)

    changed_objects = []
    for obj in list_objects():
        ts = float(obj.get("last_seen_timestamp", 0) or 0)
        if ts >= since_ts:
            changed_objects.append({
                "name": obj.get("name"),
                "location": obj.get("last_seen_location"),
                "last_seen_iso": obj.get("last_seen_iso"),
            })

    changed_people = []
    for person in list_people():
        ts = float(person.get("last_seen_timestamp", 0) or 0)
        if ts >= since_ts:
            changed_people.append({
                "name": person.get("name"),
                "location": person.get("last_seen_location"),
                "last_seen_iso": person.get("last_seen_iso"),
            })

    return {
        "hours": hours,
        "objects": changed_objects,
        "people": changed_people,
    }


def object_usual_time_pattern(object_name: str) -> Optional[Dict[str, Any]]:
    item = tracked_object_status(object_name)
    if not item:
        return None

    history = item.get("history", [])
    if not history:
        return {
            "object_name": item["name"],
            "pattern": "no history",
        }

    buckets = {
        "morning": 0,
        "afternoon": 0,
        "evening": 0,
        "night": 0,
    }

    for entry in history:
        ts = float(entry.get("timestamp", 0) or 0)
        local_hour = time.localtime(ts).tm_hour

        if 6 <= local_hour < 12:
            buckets["morning"] += 1
        elif 12 <= local_hour < 18:
            buckets["afternoon"] += 1
        elif 18 <= local_hour < 24:
            buckets["evening"] += 1
        else:
            buckets["night"] += 1

    dominant = max(buckets, key=buckets.get)

    return {
        "object_name": item["name"],
        "pattern": dominant,
        "distribution": buckets,
    }