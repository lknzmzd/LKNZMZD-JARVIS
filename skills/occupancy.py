from events import emit_event
from room_state import infer_room_state, get_room_state


def occupancy_update():
    state = infer_room_state(hours=1.0)

    emit_event(
        "room_state.updated",
        {
            "occupied": state["occupied"],
            "room_activity": state["room_activity"],
            "entry_activity": state["entry_activity"],
            "desk_activity": state["desk_activity"],
            "active_zones": state["active_zones"],
        },
        source="occupancy"
    )

    return (
        f"Room state updated. "
        f"Occupied={state['occupied']}, "
        f"activity={state['room_activity']}, "
        f"zones={', '.join(state['active_zones']) if state['active_zones'] else 'none'}."
    )


def occupancy_status():
    state = get_room_state()

    return (
        f"Room occupied={state.get('occupied')} | "
        f"room_activity={state.get('room_activity')} | "
        f"entry_activity={state.get('entry_activity')} | "
        f"desk_activity={state.get('desk_activity')} | "
        f"active_zones={', '.join(state.get('active_zones', [])) if state.get('active_zones') else 'none'}."
    )


def occupancy_is_room_occupied():
    state = get_room_state()
    return "yes" if state.get("occupied", False) else "no"


def occupancy_notes():
    state = get_room_state()
    notes = state.get("notes", "")
    if not notes:
        return "No room notes available."
    return notes


def occupancy_summary():
    state = get_room_state()

    return (
        f"Room summary: occupied={state.get('occupied')}, "
        f"activity={state.get('room_activity')}, "
        f"entry={state.get('entry_activity')}, "
        f"desk={state.get('desk_activity')}, "
        f"recent_presence={state.get('presence_count_recent')}, "
        f"updated={state.get('last_updated_iso')}."
    )