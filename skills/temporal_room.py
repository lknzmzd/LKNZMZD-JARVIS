from jarvis.perception.temporal_intelligence import (
    object_history_in_period,
    object_moved_recently,
    room_changes_recently,
    object_usual_time_pattern,
)
from events import emit_event


def temporal_where_was_object(object_name: str, period: str = "today"):
    result = object_history_in_period(object_name, period)
    if not result:
        return f"I do not have tracked history for {object_name}."

    entries = result.get("entries", [])
    if not entries:
        return f"No sightings for {object_name} in {period}."

    parts = []
    for entry in entries[-5:]:
        parts.append(f"{entry['location']} ({entry['timestamp_iso']})")

    emit_event(
        "temporal.object_history_queried",
        {"object_name": object_name, "period": period},
        source="temporal_room"
    )

    return f"{object_name} in {period}: " + " | ".join(parts)


def temporal_object_moved(object_name: str, hours: float = 3.0):
    result = object_moved_recently(object_name, hours=hours)
    if not result:
        return f"I do not have movement data for {object_name}."

    emit_event(
        "temporal.object_movement_checked",
        {"object_name": object_name, "hours": hours},
        source="temporal_room"
    )

    if result["moved"]:
        return (
            f"Yes, {object_name} moved in the last {hours} hours. "
            f"Locations: {', '.join(result['unique_locations'])}."
        )

    if result["unique_locations"]:
        return (
            f"No significant movement detected for {object_name} in the last {hours} hours. "
            f"It stayed at {result['unique_locations'][0]}."
        )

    return f"No recent movement data for {object_name}."


def temporal_room_changes(hours: float = 3.0):
    result = room_changes_recently(hours=hours)

    objects = result.get("objects", [])
    people = result.get("people", [])

    emit_event(
        "temporal.room_changes_checked",
        {"hours": hours},
        source="temporal_room"
    )

    if not objects and not people:
        return f"No significant room changes in the last {hours} hours."

    obj_text = (
        "Objects: " + " | ".join(
            f"{o['name']} at {o['location']} ({o['last_seen_iso']})"
            for o in objects
        )
    ) if objects else "Objects: none"

    people_text = (
        "People: " + " | ".join(
            f"{p['name']} at {p['location']} ({p['last_seen_iso']})"
            for p in people
        )
    ) if people else "People: none"

    return f"Room changes in last {hours} hours. {obj_text}. {people_text}."


def temporal_usual_time_pattern(object_name: str):
    result = object_usual_time_pattern(object_name)
    if not result:
        return f"I do not have time-pattern data for {object_name}."

    emit_event(
        "temporal.object_pattern_checked",
        {"object_name": object_name},
        source="temporal_room"
    )

    if result["pattern"] == "no history":
        return f"No time pattern available for {object_name}."

    dist = result["distribution"]
    return (
        f"{object_name} appears most often during the {result['pattern']}. "
        f"Distribution: morning={dist['morning']}, afternoon={dist['afternoon']}, "
        f"evening={dist['evening']}, night={dist['night']}."
    )