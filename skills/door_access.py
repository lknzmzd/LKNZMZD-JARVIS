from events import emit_event
from jarvis.memory.memory_store import (
    remember_person_seen,
    get_person_info,
    list_people,
)
from devices import (
    door_unlock,
    door_lock,
)
from assistant import ask_jarvis_about_image
from vision import get_camera_data_url
from permissions import check_permission
from identity_manager import get_identity_role
from session_manager import start_user_session, touch_user_session


def door_list_known_people():
    people = list_people()
    if not people:
        return "No known people stored yet."
    return "Known people: " + " | ".join(
        f"{p['name']} last seen at {p['last_seen_location']} on {p['last_seen_iso']}"
        for p in people
    )


def door_remember_person(person_name: str, location: str = "door_area", confidence: float = 1.0):
    person = remember_person_seen(
        person_name=person_name,
        location=location,
        confidence=confidence,
        recognized=True,
        notes="manual registration"
    )
    emit_event(
        "person.remembered",
        {"name": person_name, "location": location, "confidence": confidence},
        source="door_access"
    )
    return f"Remembered {person_name}."


def door_who_is_known(person_name: str):
    person = get_person_info(person_name)
    if not person:
        return f"I do not know {person_name} yet."

    role = get_identity_role(person_name)

    return (
        f"{person['name']} was last seen at {person['last_seen_location']} "
        f"on {person['last_seen_iso']} | role={role}"
    )


def door_recognize_from_camera():
    image_url = get_camera_data_url()
    if not image_url:
        return {"success": False, "message": "Could not capture camera image."}

    result = ask_jarvis_about_image(
        "Look at this door camera image. "
        "If a person is visible, briefly describe them in one sentence. "
        "Do not guess identity unless explicitly known.",
        image_url
    )

    emit_event(
        "door.camera_checked",
        {"result": result},
        source="door_access"
    )

    return {"success": True, "message": result}


def door_manual_authorize(person_name: str):
    person_name_clean = person_name.strip()
    if not person_name_clean:
        return "Person name is missing."

    remember_person_seen(
        person_name=person_name_clean,
        location="door_area",
        confidence=1.0,
        recognized=True,
        notes="manual authorize"
    )

    permission = check_permission(person_name_clean, "door_unlock")

    emit_event(
        "door.authorization_checked",
        {
            "name": person_name_clean,
            "authorized": permission["allowed"],
            "role": permission["role"],
        },
        source="door_access"
    )

    if permission["allowed"]:
        result = door_unlock()
        start_user_session(person_name_clean, source="door_access")
        emit_event(
            "door.unlock_authorized",
            {"name": person_name_clean, "role": permission["role"], "result": result},
            source="door_access"
        )
        emit_event(
            "person.access_granted",
            {"name": person_name_clean, "location": "door_area", "role": permission["role"]},
            source="door_access"
        )
        return f"Access granted for {person_name_clean} as {permission['role']}. {result}"

    emit_event(
        "person.access_denied",
        {"name": person_name_clean, "location": "door_area", "role": permission["role"]},
        source="door_access",
        level="warning"
    )
    return f"Access denied for {person_name_clean}. role={permission['role']}"


def door_unlock_for_authorized_name(person_name: str):
    person_name_clean = person_name.strip()
    if not person_name_clean:
        return "Person name is missing."

    permission = check_permission(person_name_clean, "door_unlock")

    if permission["allowed"]:
        remember_person_seen(
            person_name=person_name_clean,
            location="door_area",
            confidence=1.0,
            recognized=True,
            notes="authorized door unlock"
        )
        result = door_unlock()
        touch_user_session(person_name_clean, source="door_unlock")
        emit_event(
            "door.unlock_authorized",
            {"name": person_name_clean, "role": permission["role"], "result": result},
            source="door_access"
        )
        emit_event(
            "person.access_granted",
            {"name": person_name_clean, "location": "door_area", "role": permission["role"]},
            source="door_access"
        )
        return f"Door unlock result for {person_name_clean} ({permission['role']}): {result}"

    emit_event(
        "door.unlock_denied",
        {"name": person_name_clean, "role": permission["role"]},
        source="door_access",
        level="warning"
    )
    emit_event(
        "person.access_denied",
        {"name": person_name_clean, "location": "door_area", "role": permission["role"]},
        source="door_access",
        level="warning"
    )
    return f"{person_name_clean} is not allowed to unlock the door. role={permission['role']}"


def door_lock_now():
    result = door_lock()
    emit_event(
        "door.lock_requested",
        {"result": result},
        source="door_access"
    )
    return result