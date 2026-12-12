from person_timeline import (
    person_last_seen,
    people_seen_in_period,
    access_events_in_period,
    person_related_events,
    recent_people_movements,
)
from events import emit_event


def people_who_were_seen(period: str = "today"):
    people = people_seen_in_period(period)
    if not people:
        return f"No people were seen in {period}."

    parts = []
    for person in people:
        parts.append(
            f"{person['name']} at {person['last_seen_location']} ({person['last_seen_iso']})"
        )

    emit_event(
        "person_timeline.people_seen_query",
        {"period": period},
        source="person_timeline"
    )

    return f"People seen in {period}: " + " | ".join(parts)


def person_when_last_seen(person_name: str):
    person = person_last_seen(person_name)
    if not person:
        return f"I do not have timeline data for {person_name}."

    emit_event(
        "person_timeline.last_seen_query",
        {"person_name": person_name},
        source="person_timeline"
    )

    return (
        f"{person['name']} was last seen at {person['last_seen_location']} "
        f"on {person['last_seen_iso']} with confidence {person['confidence']}."
    )


def access_history(period: str = "today"):
    events = access_events_in_period(period)
    if not events:
        return f"No access events in {period}."

    parts = []
    for event in events[-10:]:
        parts.append(f"{event['timestamp_iso']} | {event['type']} | {event.get('payload', {})}")

    emit_event(
        "person_timeline.access_history_query",
        {"period": period},
        source="person_timeline"
    )

    return f"Access history in {period}: " + " | ".join(parts)


def person_activity(person_name: str, period: str = "today"):
    events = person_related_events(person_name, period)
    if not events:
        return f"No activity found for {person_name} in {period}."

    parts = []
    for event in events[-10:]:
        parts.append(f"{event['timestamp_iso']} | {event['type']}")

    emit_event(
        "person_timeline.person_activity_query",
        {"person_name": person_name, "period": period},
        source="person_timeline"
    )

    return f"Activity for {person_name} in {period}: " + " | ".join(parts)


def people_recent_movements(period: str = "today"):
    items = recent_people_movements(period)
    if not items:
        return f"No people movement data in {period}."

    parts = []
    for item in items:
        parts.append(
            f"{item['name']} at {item['location']} "
            f"({item['last_seen_iso']}, conf={item['confidence']})"
        )

    emit_event(
        "person_timeline.people_movement_query",
        {"period": period},
        source="person_timeline"
    )

    return f"People movements in {period}: " + " | ".join(parts)