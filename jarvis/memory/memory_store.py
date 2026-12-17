import json
import os
import time
from typing import Any, Dict, List, Optional

DATA_DIR = "data"
OBJECTS_FILE = os.path.join(DATA_DIR, "objects.json")
PEOPLE_FILE = os.path.join(DATA_DIR, "people.json")
PLACES_FILE = os.path.join(DATA_DIR, "places.json")
DEVICES_FILE = os.path.join(DATA_DIR, "devices.json")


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


def _now_ts() -> float:
    return time.time()


def _now_iso() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


# -----------------------------
# OBJECT MEMORY
# -----------------------------

def load_objects() -> Dict[str, Any]:
    return _load_json(OBJECTS_FILE, {"objects": {}})


def save_objects(data: Dict[str, Any]):
    _save_json(OBJECTS_FILE, data)


def remember_object_seen(
    object_name: str,
    location: str,
    confidence: float = 1.0,
    notes: str = "",
):
    data = load_objects()
    objects = data.setdefault("objects", {})

    objects[object_name.lower()] = {
        "name": object_name,
        "last_seen_location": location,
        "last_seen_timestamp": _now_ts(),
        "last_seen_iso": _now_iso(),
        "confidence": confidence,
        "notes": notes,
    }

    save_objects(data)
    return objects[object_name.lower()]


def get_object_info(object_name: str) -> Optional[Dict[str, Any]]:
    data = load_objects()
    return data.get("objects", {}).get(object_name.lower())


def list_objects() -> List[Dict[str, Any]]:
    data = load_objects()
    return list(data.get("objects", {}).values())


# -----------------------------
# PEOPLE MEMORY
# -----------------------------

def load_people() -> Dict[str, Any]:
    return _load_json(PEOPLE_FILE, {"people": {}})


def save_people(data: Dict[str, Any]):
    _save_json(PEOPLE_FILE, data)


def remember_person_seen(
    person_name: str,
    location: str,
    confidence: float = 1.0,
    recognized: bool = True,
    notes: str = "",
):
    data = load_people()
    people = data.setdefault("people", {})

    people[person_name.lower()] = {
        "name": person_name,
        "last_seen_location": location,
        "last_seen_timestamp": _now_ts(),
        "last_seen_iso": _now_iso(),
        "confidence": confidence,
        "recognized": recognized,
        "notes": notes,
    }

    save_people(data)
    return people[person_name.lower()]


def get_person_info(person_name: str) -> Optional[Dict[str, Any]]:
    data = load_people()
    return data.get("people", {}).get(person_name.lower())


def list_people() -> List[Dict[str, Any]]:
    data = load_people()
    return list(data.get("people", {}).values())


# -----------------------------
# PLACE MEMORY
# -----------------------------

def load_places() -> Dict[str, Any]:
    return _load_json(PLACES_FILE, {"places": {}})


def save_places(data: Dict[str, Any]):
    _save_json(PLACES_FILE, data)


def remember_place(place_name: str, description: str):
    data = load_places()
    places = data.setdefault("places", {})

    places[place_name.lower()] = {
        "name": place_name,
        "description": description,
        "updated_timestamp": _now_ts(),
        "updated_iso": _now_iso(),
    }

    save_places(data)
    return places[place_name.lower()]


def get_place_info(place_name: str) -> Optional[Dict[str, Any]]:
    data = load_places()
    return data.get("places", {}).get(place_name.lower())


def list_places() -> List[Dict[str, Any]]:
    data = load_places()
    return list(data.get("places", {}).values())


# -----------------------------
# DEVICE MEMORY
# -----------------------------

def load_devices() -> Dict[str, Any]:
    return _load_json(DEVICES_FILE, {"devices": {}})


def save_devices(data: Dict[str, Any]):
    _save_json(DEVICES_FILE, data)


def remember_device_state(
    device_name: str,
    state: str,
    location: str = "",
    notes: str = "",
):
    data = load_devices()
    devices = data.setdefault("devices", {})

    devices[device_name.lower()] = {
        "name": device_name,
        "state": state,
        "location": location,
        "notes": notes,
        "updated_timestamp": _now_ts(),
        "updated_iso": _now_iso(),
    }

    save_devices(data)
    return devices[device_name.lower()]


def get_device_info(device_name: str) -> Optional[Dict[str, Any]]:
    data = load_devices()
    return data.get("devices", {}).get(device_name.lower())


def list_devices() -> List[Dict[str, Any]]:
    data = load_devices()
    return list(data.get("devices", {}).values())