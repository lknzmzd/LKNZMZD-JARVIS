from events import emit_event
from jarvis.memory.memory_store import (
    remember_object_seen,
    get_object_info,
    list_objects,
    remember_place,
    get_place_info,
    list_places,
)
from location_zones import normalize_zone_name, describe_zone


def room_remember_object(object_name: str, location: str, confidence: float = 1.0, notes: str = ""):
    normalized_location = normalize_zone_name(location)

    obj = remember_object_seen(
        object_name=object_name,
        location=normalized_location,
        confidence=confidence,
        notes=notes,
    )

    emit_event(
        "object.last_seen_updated",
        {
            "object_name": object_name,
            "location_raw": location,
            "location_normalized": normalized_location,
            "confidence": confidence,
            "notes": notes,
        },
        source="room_memory"
    )

    return (
        f"Remembered {obj['name']} at {obj['last_seen_location']} "
        f"on {obj['last_seen_iso']}."
    )


def room_where_is(object_name: str):
    obj = get_object_info(object_name)
    if not obj:
        return f"I do not know where {object_name} is."

    location = obj['last_seen_location']
    zone_desc = describe_zone(location)

    return (
        f"{obj['name']} was last seen at {location} "
        f"on {obj['last_seen_iso']}. "
        f"Zone: {zone_desc}."
    )


def room_list_objects():
    objects = list_objects()
    if not objects:
        return "No objects stored yet."

    return "Stored objects: " + " | ".join(
        f"{obj['name']} -> {obj['last_seen_location']} ({obj['last_seen_iso']})"
        for obj in objects
    )


def room_define_place(place_name: str, description: str):
    place = remember_place(place_name, description)

    emit_event(
        "place.defined",
        {
            "place_name": place_name,
            "description": description,
        },
        source="room_memory"
    )

    return f"Place {place['name']} saved."


def room_describe_place(place_name: str):
    place = get_place_info(place_name)
    if not place:
        return f"I do not know the place {place_name}."

    return (
        f"{place['name']}: {place['description']} "
        f"(updated {place['updated_iso']})"
    )


def room_list_places():
    places = list_places()
    if not places:
        return "No places stored yet."

    return "Known places: " + " | ".join(
        f"{place['name']} -> {place['description']}"
        for place in places
    )