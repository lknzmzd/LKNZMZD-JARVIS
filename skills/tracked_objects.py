from tracked_objects import (
    list_tracked_objects,
    tracked_object_status,
    add_tracked_object,
    remove_tracked_object,
    update_tracked_object_seen,
    get_object_history,
    get_confidence_summary,
    estimate_likely_location,
    get_movement_summary,
)
from events import emit_event
from location_zones import normalize_zone_name, describe_zone


def tracked_list():
    items = list_tracked_objects()
    if not items:
        return "No tracked objects configured."

    parts = []
    for item in items:
        parts.append(
            f"{item['name']} "
            f"(priority={item['priority']}, expected={', '.join(item['expected_places']) if item['expected_places'] else 'none'})"
        )

    return "Tracked objects: " + " | ".join(parts)


def tracked_where_is(name: str):
    item = tracked_object_status(name)
    if not item:
        return f"{name} is not configured as a tracked object."

    if not item.get("last_seen_location"):
        expected = ", ".join(item.get("expected_places", [])) or "unknown places"
        return f"{item['name']} has not been seen yet. Expected places: {expected}."

    likely = estimate_likely_location(name)
    likely_text = ""
    if likely and likely.get("likely_location"):
        likely_zone = describe_zone(likely["likely_location"])
        likely_text = f" Most likely still at {likely['likely_location']} ({likely_zone})."

    current_zone = describe_zone(item["last_seen_location"])

    return (
        f"{item['name']} was last seen at {item['last_seen_location']} "
        f"on {item['last_seen_iso']} with confidence {item['confidence']}. "
        f"Zone: {current_zone}."
        f"{likely_text}"
    )


def tracked_add(name: str):
    item = add_tracked_object(name=name)
    emit_event(
        "tracked_object.added",
        {"name": item["name"]},
        source="tracked_objects"
    )
    return f"Tracked object {item['name']} added."


def tracked_remove(name: str):
    success = remove_tracked_object(name)
    if success:
        emit_event(
            "tracked_object.removed",
            {"name": name},
            source="tracked_objects"
        )
        return f"Tracked object {name} removed."
    return f"Tracked object {name} not found."


def tracked_update_seen(name: str, location: str, confidence: float = 1.0, notes: str = ""):
    normalized_location = normalize_zone_name(location)

    item = update_tracked_object_seen(
        detected_name=name,
        location=normalized_location,
        confidence=confidence,
        notes=notes,
    )
    if not item:
        return f"{name} is not a tracked object."

    emit_event(
        "tracked_object.seen",
        {
            "name": item["name"],
            "location_raw": location,
            "location_normalized": item["last_seen_location"],
            "confidence": item["confidence"],
        },
        source="tracked_objects"
    )

    return (
        f"Tracked object {item['name']} updated at {item['last_seen_location']} "
        f"on {item['last_seen_iso']}."
    )


def tracked_history(name: str):
    history = get_object_history(name, limit=5)
    if not history:
        return f"No history for {name}."

    parts = []
    for h in history:
        parts.append(
            f"{h['location']} ({h['timestamp_iso']}, conf={h['confidence']})"
        )

    return f"History for {name}: " + " | ".join(parts)


def tracked_confidence(name: str):
    summary = get_confidence_summary(name)
    if not summary:
        return f"No confidence data for {name}."

    return (
        f"Confidence for {name}: latest={summary['latest_confidence']}, "
        f"average={summary['average_confidence']}, samples={summary['samples']}."
    )


def tracked_likely_location(name: str):
    estimate = estimate_likely_location(name)
    if not estimate:
        return f"No likely location data for {name}."

    location = estimate.get("likely_location", "unknown")
    reason = estimate.get("reason", "")
    score = estimate.get("score", None)
    zone = describe_zone(location)

    if score is not None:
        return f"Likely location for {name}: {location} ({zone}, score={score}, {reason})."

    return f"Likely location for {name}: {location} ({zone}, {reason})."


def tracked_movement(name: str):
    summary = get_movement_summary(name)
    if not summary:
        return f"No movement summary for {name}."
    return summary