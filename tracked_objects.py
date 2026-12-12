import json
import os
import time
from typing import Dict, Any, Optional, List

DATA_DIR = "data"
TRACKED_OBJECTS_FILE = os.path.join(DATA_DIR, "tracked_objects.json")
MAX_HISTORY_PER_OBJECT = 25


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


def _normalize_name(text: str) -> str:
    return str(text).strip().lower()


def _normalize_location(location: str) -> str:
    return str(location).strip().lower().replace(" ", "_")


def _clean_string_list(values: Optional[List[str]]) -> List[str]:
    if not values:
        return []

    cleaned = []
    seen = set()

    for value in values:
        text = str(value).strip()
        if not text:
            continue
        key = _normalize_name(text)
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(text)

    return cleaned


def _default_store() -> Dict[str, Any]:
    return {
        "tracked_objects": {},
        "meta": {
            "updated_at": None,
            "updated_at_iso": None,
        },
    }


def _touch_store(data: Dict[str, Any]):
    meta = data.setdefault("meta", {})
    meta["updated_at"] = _now_ts()
    meta["updated_at_iso"] = _now_iso()


def _normalize_history_entry(entry: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(entry, dict):
        entry = {}

    return {
        "location": _normalize_location(entry.get("location", "unknown")),
        "timestamp": entry.get("timestamp"),
        "timestamp_iso": entry.get("timestamp_iso"),
        "confidence": float(entry.get("confidence", 0.0) or 0.0),
        "notes": str(entry.get("notes", "")).strip(),
        "source": str(entry.get("source", "unknown")).strip(),
    }


def _normalize_object_record(canonical_name: str, item: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(item, dict):
        item = {}

    history = item.get("history", [])
    if not isinstance(history, list):
        history = []

    normalized_history = []
    for entry in history[-MAX_HISTORY_PER_OBJECT:]:
        normalized_history.append(_normalize_history_entry(entry))

    return {
        "name": str(item.get("name", canonical_name)).strip() or canonical_name,
        "canonical_name": canonical_name,
        "aliases": _clean_string_list(item.get("aliases", [])),
        "priority": str(item.get("priority", "medium")).strip().lower() or "medium",
        "expected_places": [_normalize_location(x) for x in _clean_string_list(item.get("expected_places", []))],
        "last_seen_location": (
            _normalize_location(item.get("last_seen_location"))
            if item.get("last_seen_location")
            else None
        ),
        "last_seen_timestamp": item.get("last_seen_timestamp"),
        "last_seen_iso": item.get("last_seen_iso"),
        "confidence": float(item.get("confidence", 0.0) or 0.0),
        "notes": str(item.get("notes", "")).strip(),
        "history": normalized_history,
        "created_at": item.get("created_at"),
        "created_at_iso": item.get("created_at_iso"),
        "updated_at": item.get("updated_at"),
        "updated_at_iso": item.get("updated_at_iso"),
    }


def load_tracked_objects() -> Dict[str, Any]:
    data = _load_json(TRACKED_OBJECTS_FILE, _default_store())

    data.setdefault("tracked_objects", {})
    data.setdefault("meta", {
        "updated_at": None,
        "updated_at_iso": None,
    })

    if not isinstance(data["tracked_objects"], dict):
        data["tracked_objects"] = {}

    normalized_objects = {}
    for key, item in data["tracked_objects"].items():
        canonical = _normalize_name(str(key))
        if not canonical:
            continue
        normalized_objects[canonical] = _normalize_object_record(canonical, item)

    data["tracked_objects"] = normalized_objects
    return data


def save_tracked_objects(data: Dict[str, Any]):
    data.setdefault("tracked_objects", {})
    if not isinstance(data["tracked_objects"], dict):
        data["tracked_objects"] = {}

    normalized_objects = {}
    for key, item in data["tracked_objects"].items():
        canonical = _normalize_name(str(key))
        if not canonical:
            continue
        normalized_objects[canonical] = _normalize_object_record(canonical, item)

    data["tracked_objects"] = normalized_objects
    _touch_store(data)
    _save_json(TRACKED_OBJECTS_FILE, data)


def list_tracked_objects() -> List[Dict[str, Any]]:
    data = load_tracked_objects()
    return list(data.get("tracked_objects", {}).values())


def get_tracked_object(canonical_name: str) -> Optional[Dict[str, Any]]:
    data = load_tracked_objects()
    item = data.get("tracked_objects", {}).get(_normalize_name(canonical_name))
    if not item:
        return None
    return dict(item)


def tracked_object_exists(name: str) -> bool:
    canonical = resolve_tracked_object_name(name) or _normalize_name(name)
    return get_tracked_object(canonical) is not None


def resolve_tracked_object_name(detected_name: str) -> Optional[str]:
    data = load_tracked_objects()
    tracked = data.get("tracked_objects", {})
    detected = _normalize_name(detected_name)

    for canonical, item in tracked.items():
        if detected == canonical:
            return canonical

        aliases = item.get("aliases", [])
        for alias in aliases:
            if detected == _normalize_name(alias):
                return canonical

        display_name = item.get("name", "")
        if detected == _normalize_name(display_name):
            return canonical

    return None


def _append_history(
    item: Dict[str, Any],
    location: str,
    confidence: float,
    notes: str,
    source: str = "manual",
):
    history = item.setdefault("history", [])
    history.append({
        "location": _normalize_location(location),
        "timestamp": _now_ts(),
        "timestamp_iso": _now_iso(),
        "confidence": float(confidence),
        "notes": str(notes).strip(),
        "source": str(source).strip() or "unknown",
    })

    if len(history) > MAX_HISTORY_PER_OBJECT:
        item["history"] = history[-MAX_HISTORY_PER_OBJECT:]


def update_tracked_object_seen(
    detected_name: str,
    location: str,
    confidence: float = 1.0,
    notes: str = "",
    source: str = "manual",
) -> Optional[Dict[str, Any]]:
    data = load_tracked_objects()
    tracked = data.get("tracked_objects", {})

    canonical = resolve_tracked_object_name(detected_name)
    if not canonical:
        return None

    item = tracked[canonical]
    item.setdefault("history", [])

    now_ts = _now_ts()
    now_iso = _now_iso()
    normalized_location = _normalize_location(location)

    item["last_seen_location"] = normalized_location
    item["last_seen_timestamp"] = now_ts
    item["last_seen_iso"] = now_iso
    item["confidence"] = float(confidence)
    item["notes"] = str(notes).strip()
    item["updated_at"] = now_ts
    item["updated_at_iso"] = now_iso

    _append_history(item, normalized_location, confidence, notes, source=source)

    save_tracked_objects(data)
    return dict(item)


def add_tracked_object(
    name: str,
    aliases: Optional[List[str]] = None,
    priority: str = "medium",
    expected_places: Optional[List[str]] = None,
    notes: str = "",
) -> Dict[str, Any]:
    data = load_tracked_objects()
    tracked = data.setdefault("tracked_objects", {})

    canonical = _normalize_name(name)
    now_ts = _now_ts()
    now_iso = _now_iso()

    tracked[canonical] = {
        "name": str(name).strip(),
        "canonical_name": canonical,
        "aliases": _clean_string_list(aliases or []),
        "priority": str(priority).strip().lower() or "medium",
        "expected_places": [_normalize_location(x) for x in _clean_string_list(expected_places or [])],
        "last_seen_location": None,
        "last_seen_timestamp": None,
        "last_seen_iso": None,
        "confidence": 0.0,
        "notes": str(notes).strip(),
        "history": [],
        "created_at": now_ts,
        "created_at_iso": now_iso,
        "updated_at": now_ts,
        "updated_at_iso": now_iso,
    }

    save_tracked_objects(data)
    return dict(tracked[canonical])


def remove_tracked_object(name: str) -> bool:
    data = load_tracked_objects()
    tracked = data.get("tracked_objects", {})

    canonical = resolve_tracked_object_name(name) or _normalize_name(name)

    if canonical in tracked:
        del tracked[canonical]
        save_tracked_objects(data)
        return True

    return False


def set_tracked_object_aliases(name: str, aliases: List[str]) -> bool:
    data = load_tracked_objects()
    tracked = data.get("tracked_objects", {})

    canonical = resolve_tracked_object_name(name) or _normalize_name(name)
    if canonical not in tracked:
        return False

    tracked[canonical]["aliases"] = _clean_string_list(aliases)
    tracked[canonical]["updated_at"] = _now_ts()
    tracked[canonical]["updated_at_iso"] = _now_iso()
    save_tracked_objects(data)
    return True


def set_expected_places(name: str, expected_places: List[str]) -> bool:
    data = load_tracked_objects()
    tracked = data.get("tracked_objects", {})

    canonical = resolve_tracked_object_name(name) or _normalize_name(name)
    if canonical not in tracked:
        return False

    tracked[canonical]["expected_places"] = [
        _normalize_location(x) for x in _clean_string_list(expected_places)
    ]
    tracked[canonical]["updated_at"] = _now_ts()
    tracked[canonical]["updated_at_iso"] = _now_iso()
    save_tracked_objects(data)
    return True


def tracked_object_status(name: str) -> Optional[Dict[str, Any]]:
    canonical = resolve_tracked_object_name(name) or _normalize_name(name)
    return get_tracked_object(canonical)


def get_object_history(name: str, limit: int = 5) -> List[Dict[str, Any]]:
    item = tracked_object_status(name)
    if not item:
        return []

    history = item.get("history", [])
    try:
        limit = max(1, int(limit))
    except (TypeError, ValueError):
        limit = 5

    return history[-limit:]


def get_confidence_summary(name: str) -> Optional[Dict[str, Any]]:
    item = tracked_object_status(name)
    if not item:
        return None

    history = item.get("history", [])
    if not history:
        return {
            "latest_confidence": float(item.get("confidence", 0.0)),
            "average_confidence": 0.0,
            "samples": 0,
        }

    confidences = [float(h.get("confidence", 0.0)) for h in history]
    avg = sum(confidences) / len(confidences)
    min_conf = min(confidences)
    max_conf = max(confidences)

    return {
        "latest_confidence": float(item.get("confidence", 0.0)),
        "average_confidence": round(avg, 3),
        "min_confidence": round(min_conf, 3),
        "max_confidence": round(max_conf, 3),
        "samples": len(confidences),
    }


def estimate_likely_location(name: str) -> Optional[Dict[str, Any]]:
    item = tracked_object_status(name)
    if not item:
        return None

    history = item.get("history", [])
    if not history:
        return {
            "likely_location": item.get("last_seen_location"),
            "reason": "no history available",
            "score": round(float(item.get("confidence", 0.0)), 3),
        }

    location_scores: Dict[str, float] = {}
    recent_history = history[-10:]

    total = len(recent_history)
    for idx, entry in enumerate(recent_history, start=1):
        location = entry.get("location", "unknown")
        conf = float(entry.get("confidence", 0.0))

        # Give more recent items slightly more weight.
        recency_weight = idx / total
        score = conf * (0.5 + recency_weight)
        location_scores[location] = location_scores.get(location, 0.0) + score

    if not location_scores:
        return {
            "likely_location": item.get("last_seen_location"),
            "reason": "no scored locations",
            "score": round(float(item.get("confidence", 0.0)), 3),
        }

    best_location = max(location_scores, key=location_scores.get)

    return {
        "likely_location": best_location,
        "reason": "based on recent weighted history",
        "score": round(location_scores[best_location], 3),
        "last_seen_location": item.get("last_seen_location"),
    }


def get_movement_summary(name: str) -> Optional[str]:
    item = tracked_object_status(name)
    if not item:
        return None

    history = item.get("history", [])
    if not history:
        return f"{item['name']} has no movement history yet."

    recent = history[-5:]
    path = " -> ".join(entry.get("location", "unknown") for entry in recent)
    return f"{item['name']} recent movement: {path}"


def tracked_objects_summary() -> Dict[str, Any]:
    items = list_tracked_objects()

    with_location = [item for item in items if item.get("last_seen_location")]
    high_conf = [item for item in items if float(item.get("confidence", 0.0)) >= 0.8]

    return {
        "total_objects": len(items),
        "objects_with_location": len(with_location),
        "high_confidence_objects": len(high_conf),
        "tracked_names": [item.get("name") for item in items],
    }