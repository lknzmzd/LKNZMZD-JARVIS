from events import emit_event
from devices import lights_on, lights_off
from jarvis.memory.memory_store import remember_device_state, get_device_info


def lighting_turn_on():
    result = lights_on()
    remember_device_state("lights", "on", location="room", notes="smart lighting skill")
    emit_event(
        "lighting.on_requested",
        {"result": result},
        source="smart_lighting"
    )
    return result


def lighting_turn_off():
    result = lights_off()
    remember_device_state("lights", "off", location="room", notes="smart lighting skill")
    emit_event(
        "lighting.off_requested",
        {"result": result},
        source="smart_lighting"
    )
    return result


def lighting_status():
    info = get_device_info("lights")
    if not info:
        return "Lights state is unknown."

    return (
        f"Lights are {info['state']}. "
        f"Last updated at {info['updated_iso']}."
    )


def lighting_focus_mode():
    result = lights_on()
    remember_device_state("lights", "focus_mode", location="room", notes="focus mode")
    emit_event(
        "lighting.focus_mode",
        {"result": result},
        source="smart_lighting"
    )
    return "Focus lighting activated."


def lighting_sleep_mode():
    result = lights_off()
    remember_device_state("lights", "sleep_mode", location="room", notes="sleep mode")
    emit_event(
        "lighting.sleep_mode",
        {"result": result},
        source="smart_lighting"
    )
    return "Sleep lighting activated."