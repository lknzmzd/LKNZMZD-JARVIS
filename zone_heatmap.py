import json
import os
import time
from typing import Dict, Any, Optional

DATA_DIR = "data"
ZONE_HEATMAP_FILE = os.path.join(DATA_DIR, "zone_heatmap.json")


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


def _now_iso() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


def load_zone_heatmap() -> Dict[str, Any]:
    return _load_json(ZONE_HEATMAP_FILE, {"objects": {}, "zones": {}})


def save_zone_heatmap(data: Dict[str, Any]):
    _save_json(ZONE_HEATMAP_FILE, data)


def record_object_in_zone(object_name: str, zone_name: str, confidence: float = 1.0):
    data = load_zone_heatmap()

    objects = data.setdefault("objects", {})
    zones = data.setdefault("zones", {})

    obj_key = object_name.strip().lower()
    zone_key = zone_name.strip().lower()

    obj_entry = objects.setdefault(obj_key, {
        "name": object_name,
        "zones": {},
        "updated_iso": None,
    })

    zone_entry = obj_entry["zones"].setdefault(zone_key, {
        "count": 0,
        "confidence_total": 0.0,
        "last_seen_iso": None,
    })

    zone_entry["count"] += 1
    zone_entry["confidence_total"] += float(confidence)
    zone_entry["last_seen_iso"] = _now_iso()
    obj_entry["updated_iso"] = _now_iso()

    reverse_zone = zones.setdefault(zone_key, {
        "objects": {},
        "updated_iso": None,
    })

    reverse_obj = reverse_zone["objects"].setdefault(obj_key, {
        "count": 0,
        "confidence_total": 0.0,
        "last_seen_iso": None,
    })

    reverse_obj["count"] += 1
    reverse_obj["confidence_total"] += float(confidence)
    reverse_obj["last_seen_iso"] = _now_iso()
    reverse_zone["updated_iso"] = _now_iso()

    save_zone_heatmap(data)
    return {
        "object": obj_key,
        "zone": zone_key,
        "count": zone_entry["count"],
    }


def get_object_heatmap(object_name: str) -> Optional[Dict[str, Any]]:
    data = load_zone_heatmap()
    return data.get("objects", {}).get(object_name.strip().lower())


def get_zone_heatmap(zone_name: str) -> Optional[Dict[str, Any]]:
    data = load_zone_heatmap()
    return data.get("zones", {}).get(zone_name.strip().lower())


def get_object_top_zone(object_name: str) -> Optional[Dict[str, Any]]:
    obj = get_object_heatmap(object_name)
    if not obj:
        return None

    zones = obj.get("zones", {})
    if not zones:
        return None

    best_zone = None
    best_score = -1.0

    for zone_name, info in zones.items():
        count = info.get("count", 0)
        conf_total = float(info.get("confidence_total", 0.0))
        score = count + conf_total

        if score > best_score:
            best_zone = zone_name
            best_score = score

    if not best_zone:
        return None

    return {
        "zone": best_zone,
        "score": round(best_score, 3),
        "details": zones[best_zone],
    }


def list_heatmap_objects():
    data = load_zone_heatmap()
    return list(data.get("objects", {}).keys())


def list_heatmap_zones():
    data = load_zone_heatmap()
    return list(data.get("zones", {}).keys())