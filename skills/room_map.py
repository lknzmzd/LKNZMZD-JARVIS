import json
import os

from zone_heatmap import (
    get_object_heatmap,
    get_zone_heatmap,
    get_object_top_zone,
    list_heatmap_objects,
    list_heatmap_zones,
)
from location_zones import describe_zone

ROOM_MAP_FILE = os.path.join("data", "room_map.json")


def _load_room_map():
    if not os.path.exists(ROOM_MAP_FILE):
        return {"room_name": "unknown_room", "zones": {}}

    try:
        with open(ROOM_MAP_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"room_name": "unknown_room", "zones": {}}


def room_map_summary():
    data = _load_room_map()
    room_name = data.get("room_name", "unknown_room")
    zones = data.get("zones", {})

    if not zones:
        return f"Room map {room_name} has no zones."

    parts = []
    for zone_name, info in zones.items():
        parts.append(f"{zone_name} ({info.get('type', 'unknown')})")

    return f"Room map {room_name}: " + " | ".join(parts)


def room_map_describe_zone(zone_name: str):
    data = _load_room_map()
    zones = data.get("zones", {})
    zone = zones.get(zone_name.strip().lower())

    if not zone:
        return f"Zone {zone_name} is not defined in room map."

    neighbors = ", ".join(zone.get("neighbors", [])) or "none"

    return (
        f"{zone_name}: "
        f"type={zone.get('type', 'unknown')}, "
        f"label={zone.get('label', zone_name)}, "
        f"neighbors={neighbors}."
    )


def room_map_object_heatmap(object_name: str):
    obj = get_object_heatmap(object_name)
    if not obj:
        return f"No heatmap data for {object_name}."

    zones = obj.get("zones", {})
    if not zones:
        return f"No zone sightings stored for {object_name}."

    parts = []
    for zone_name, info in zones.items():
        parts.append(
            f"{zone_name}: count={info.get('count', 0)}, "
            f"conf_total={round(float(info.get('confidence_total', 0.0)), 3)}"
        )

    return f"Heatmap for {object_name}: " + " | ".join(parts)


def room_map_zone_heatmap(zone_name: str):
    zone = get_zone_heatmap(zone_name)
    if not zone:
        return f"No heatmap data for zone {zone_name}."

    objects = zone.get("objects", {})
    if not objects:
        return f"Zone {zone_name} has no object sightings."

    parts = []
    for object_name, info in objects.items():
        parts.append(
            f"{object_name}: count={info.get('count', 0)}, "
            f"conf_total={round(float(info.get('confidence_total', 0.0)), 3)}"
        )

    return f"Zone heatmap for {zone_name}: " + " | ".join(parts)


def room_map_object_usual_location(object_name: str):
    top = get_object_top_zone(object_name)
    if not top:
        return f"No usual location data for {object_name}."

    zone = top["zone"]
    zone_desc = describe_zone(zone)
    return (
        f"{object_name} usually appears in {zone}. "
        f"Zone info: {zone_desc}. "
        f"Score={top['score']}."
    )


def room_map_list_heatmap_objects():
    items = list_heatmap_objects()
    if not items:
        return "No heatmap objects stored yet."
    return "Heatmap objects: " + " | ".join(items)


def room_map_list_heatmap_zones():
    items = list_heatmap_zones()
    if not items:
        return "No heatmap zones stored yet."
    return "Heatmap zones: " + " | ".join(items)