from perception import analyze_room_camera_structured
from presence_zones import (
    register_presence,
    recent_presence_events,
    presence_summary_by_zone,
    presence_summary_by_camera,
)
from events import emit_event
from camera_registry import list_cameras, get_camera_zone


def presence_scan_camera(camera_name: str):
    result = analyze_room_camera_structured(camera_name=camera_name)

    if not result.get("success"):
        emit_event(
            "presence.scan_failed",
            {
                "camera_name": camera_name,
                "message": result.get("message", "unknown failure")
            },
            source="presence_monitor",
            level="warning"
        )
        return result.get("message", "Presence scan failed.")

    data = result["data"]
    people = data.get("people", [])

    if not people:
        emit_event(
            "presence.scan_empty",
            {
                "camera_name": camera_name,
                "zone": get_camera_zone(camera_name)
            },
            source="presence_monitor"
        )
        return f"No people detected on {camera_name}."

    detected = []
    for person in people:
        person_name = person.get("name", "unknown_person")
        confidence = float(person.get("confidence", 0.5))
        recognized = bool(person.get("recognized", False))
        notes = person.get("notes", "")

        reg = register_presence(
            camera_name=camera_name,
            person_name=person_name,
            recognized=recognized,
            confidence=confidence,
            notes=notes,
        )
        detected.append(f"{person_name}@{reg['zone']}")

    return f"Presence detected on {camera_name}: " + " | ".join(detected)


def presence_scan_all_cameras():
    cams = list_cameras()
    if not cams:
        return "No cameras configured."

    results = []
    for cam in cams:
        if not cam.get("enabled", True):
            continue
        results.append(presence_scan_camera(cam["name"]))

    return " | ".join(results) if results else "No enabled cameras."


def presence_recent(hours: float = 3.0):
    events = recent_presence_events(hours=hours)
    if not events:
        return f"No presence events in the last {hours} hours."

    parts = []
    for event in events[-10:]:
        p = event.get("payload", {})
        parts.append(
            f"{event['timestamp_iso']} | {p.get('camera_name')} | {p.get('zone')} | {p.get('person_name')}"
        )

    return "Recent presence: " + " | ".join(parts)


def presence_by_zone(hours: float = 3.0):
    summary = presence_summary_by_zone(hours=hours)
    zones = summary.get("zones", {})
    if not zones:
        return f"No presence by zone in the last {hours} hours."

    parts = [f"{zone}={count}" for zone, count in zones.items()]
    return f"Presence by zone in last {hours} hours: " + " | ".join(parts)


def presence_by_camera(hours: float = 3.0):
    summary = presence_summary_by_camera(hours=hours)
    cameras = summary.get("cameras", {})
    if not cameras:
        return f"No presence by camera in the last {hours} hours."

    parts = [f"{camera}={count}" for camera, count in cameras.items()]
    return f"Presence by camera in last {hours} hours: " + " | ".join(parts)