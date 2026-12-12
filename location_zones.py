import json
import os
from typing import Dict, Any, Optional, List

DATA_DIR = "data"
LOCATION_ZONES_FILE = os.path.join(DATA_DIR, "location_zones.json")


def _load_json(path: str, default: Any):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def load_location_zones() -> Dict[str, Any]:
    return _load_json(LOCATION_ZONES_FILE, {"zones": {}})


def list_zones() -> List[Dict[str, Any]]:
    data = load_location_zones()
    return list(data.get("zones", {}).values())


def get_zone(zone_name: str) -> Optional[Dict[str, Any]]:
    data = load_location_zones()
    return data.get("zones", {}).get(zone_name.lower())


def normalize_zone_name(raw_location: str) -> str:
    """
    Map free-text location into canonical zone name when possible.
    If no match is found, return a normalized free-text fallback.
    """
    if not raw_location:
        return "unknown"

    raw = raw_location.strip().lower()
    data = load_location_zones()
    zones = data.get("zones", {})

    for canonical, zone in zones.items():
        if raw == canonical.lower():
            return canonical

        aliases = zone.get("aliases", [])
        for alias in aliases:
            if raw == alias.strip().lower():
                return canonical

    # soft contains matching
    for canonical, zone in zones.items():
        if canonical.lower() in raw:
            return canonical

        aliases = zone.get("aliases", [])
        for alias in aliases:
            alias_clean = alias.strip().lower()
            if alias_clean in raw or raw in alias_clean:
                return canonical

    # fallback normalized text
    return raw.replace(" ", "_")


def describe_zone(raw_location: str) -> str:
    canonical = normalize_zone_name(raw_location)
    zone = get_zone(canonical)

    if zone:
        return f"{zone['name']}: {zone.get('description', '')}".strip()

    return canonical


def zone_exists(raw_location: str) -> bool:
    canonical = normalize_zone_name(raw_location)
    return get_zone(canonical) is not None