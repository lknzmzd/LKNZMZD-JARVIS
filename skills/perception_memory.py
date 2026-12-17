from perception import analyze_room_camera_structured, analyze_screen_structured
from jarvis.memory.memory_store import (
    remember_person_seen,
    remember_object_seen,
    remember_place,
)
from tracked_objects import update_tracked_object_seen, resolve_tracked_object_name
from zone_heatmap import record_object_in_zone
from location_zones import normalize_zone_name
from events import emit_event


def perception_scan_room_to_memory():
    result = analyze_room_camera_structured()

    if not result.get("success"):
        emit_event(
            "perception.scan_room_failed",
            {"message": result.get("message", "unknown failure")},
            source="perception_memory",
            level="warning",
        )
        return result.get("message", "Room scan failed.")

    data = result["data"]

    saved_people = []
    saved_objects = []
    tracked_updates = []
    heatmap_updates = []

    for person in data.get("people", []):
        saved = remember_person_seen(
            person_name=person.get("name", "unknown_person"),
            location=normalize_zone_name(person.get("location", "unknown_location")),
            confidence=float(person.get("confidence", 0.5)),
            recognized=bool(person.get("recognized", False)),
            notes=person.get("notes", ""),
        )
        saved_people.append(saved["name"])

        emit_event(
            "person.seen",
            {
                "name": saved["name"],
                "location": saved["last_seen_location"],
                "confidence": saved["confidence"],
            },
            source="perception_memory",
        )

    for obj in data.get("objects", []):
        obj_name = obj.get("name", "unknown_object")
        obj_location_raw = obj.get("location", "unknown_location")
        obj_location = normalize_zone_name(obj_location_raw)
        obj_conf = float(obj.get("confidence", 0.5))
        obj_notes = obj.get("notes", "")

        saved = remember_object_seen(
            object_name=obj_name,
            location=obj_location,
            confidence=obj_conf,
            notes=obj_notes,
        )
        saved_objects.append(saved["name"])

        emit_event(
            "object.seen",
            {
                "name": saved["name"],
                "location_raw": obj_location_raw,
                "location": saved["last_seen_location"],
                "confidence": saved["confidence"],
            },
            source="perception_memory",
        )

        heatmap = record_object_in_zone(obj_name, obj_location, obj_conf)
        heatmap_updates.append(f"{heatmap['object']}->{heatmap['zone']}")

        emit_event(
            "object.heatmap_updated",
            {
                "name": obj_name,
                "zone": obj_location,
                "count": heatmap["count"],
            },
            source="perception_memory",
        )

        canonical = resolve_tracked_object_name(obj_name)
        if canonical:
            tracked_item = update_tracked_object_seen(
                detected_name=obj_name,
                location=obj_location,
                confidence=obj_conf,
                notes=obj_notes,
            )
            if tracked_item:
                tracked_updates.append(tracked_item["name"])
                emit_event(
                    "tracked_object.seen",
                    {
                        "name": tracked_item["name"],
                        "location": tracked_item["last_seen_location"],
                        "confidence": tracked_item["confidence"],
                    },
                    source="perception_memory",
                )

    scene_summary = data.get("scene_summary", "").strip()
    if scene_summary:
        remember_place("latest_room_scene", scene_summary)
        emit_event(
            "scene.updated",
            {"summary": scene_summary},
            source="perception_memory",
        )

    return (
        f"Room scan saved. "
        f"People: {', '.join(saved_people) if saved_people else 'none'}. "
        f"Objects: {', '.join(saved_objects) if saved_objects else 'none'}. "
        f"Tracked updated: {', '.join(tracked_updates) if tracked_updates else 'none'}. "
        f"Heatmap updated: {', '.join(heatmap_updates) if heatmap_updates else 'none'}."
    )


def perception_scan_screen_to_memory():
    result = analyze_screen_structured()

    if not result.get("success"):
        emit_event(
            "perception.scan_screen_failed",
            {"message": result.get("message", "unknown failure")},
            source="perception_memory",
            level="warning",
        )
        return result.get("message", "Screen scan failed.")

    data = result["data"]

    summary = data.get("main_content", "").strip()
    apps = data.get("apps_visible", [])
    errors = data.get("possible_errors", [])

    if summary:
        remember_place("latest_screen_summary", summary)

    emit_event(
        "screen.analyzed",
        {
            "apps_visible": apps,
            "main_content": summary,
            "possible_errors": errors,
        },
        source="perception_memory",
    )

    return (
        f"Screen scan saved. "
        f"Apps: {', '.join(apps) if apps else 'none'}. "
        f"Summary: {summary if summary else 'none'}."
    )