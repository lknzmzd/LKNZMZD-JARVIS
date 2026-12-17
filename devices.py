from typing import Dict, Any

from hardware import (
    connect_hardware,
    disconnect_hardware,
    hardware_status,
    ping_hardware,
    servo_move,
    led_set,
    look_left,
    look_center,
    look_right,
    eyes_idle,
    eyes_focus,
    blink_once,
    send_command,
)
from state import set_camera_open
from jarvis.memory.memory_store import remember_device_state
from events import emit_event
from device_policy import evaluate_policy
from audit_log import add_audit_entry
from recovery_engine import execute_with_recovery


def _policy_gate(action_name: str, manual_override: bool = False):
    return evaluate_policy(action_name, manual_override=manual_override)


def _fallback_registry():
    return {
        "door_lock": door_lock,
        "lights_off": lights_off,
        "observer_alert": lambda: observer_alert(manual_override=True),
        "observer_idle": observer_idle,
    }


def door_unlock(manual_override: bool = False) -> str:
    decision = _policy_gate("door_unlock", manual_override=manual_override)
    if not decision["allowed"]:
        emit_event("device.blocked", {"action": "door_unlock", "reason": decision["reason"]}, source="devices", level="warning")
        add_audit_entry("device", "door_unlock", "blocked", decision["reason"], decision["context"])
        return f"Blocked by policy: {decision['reason']}"

    def primary():
        result = send_command("door", "unlock")
        remember_device_state("door", "unlocked", location="room_entry")
        emit_event("door.unlock", {"result": result}, source="devices")
        return result

    recovery = execute_with_recovery("door_unlock", primary, _fallback_registry())
    add_audit_entry("device", "door_unlock", "executed" if recovery["success"] else "failed", "door unlock executed through recovery layer", recovery)
    return str(recovery["result"])


def door_lock() -> str:
    result = send_command("door", "lock")
    remember_device_state("door", "locked", location="room_entry")
    emit_event("door.lock", {"result": result}, source="devices")
    add_audit_entry("device", "door_lock", "executed", "door locked successfully", {"result": result})
    return result


def door_status() -> Dict[str, Any]:
    return {"name": "door", "hardware": hardware_status()}


def lights_on(manual_override: bool = False) -> str:
    decision = _policy_gate("lights_on", manual_override=manual_override)
    if not decision["allowed"]:
        emit_event("device.blocked", {"action": "lights_on", "reason": decision["reason"]}, source="devices", level="warning")
        add_audit_entry("device", "lights_on", "blocked", decision["reason"], decision["context"])
        return f"Blocked by policy: {decision['reason']}"

    def primary():
        result = led_set("on")
        remember_device_state("lights", "on", location="room")
        emit_event("lights.on", {"result": result}, source="devices")
        return result

    recovery = execute_with_recovery("lights_on", primary, _fallback_registry())
    add_audit_entry("device", "lights_on", "executed" if recovery["success"] else "failed", "lights on executed through recovery layer", recovery)
    return str(recovery["result"])


def lights_off() -> str:
    result = led_set("off")
    remember_device_state("lights", "off", location="room")
    emit_event("lights.off", {"result": result}, source="devices")
    add_audit_entry("device", "lights_off", "executed", "lights turned off", {"result": result})
    return result


def lights_status() -> Dict[str, Any]:
    return {"name": "lights", "hardware": hardware_status()}


def observer_look_left() -> str:
    result = look_left()
    remember_device_state("observer", "look_left", location="room")
    emit_event("observer.look_left", {"result": result}, source="devices")
    add_audit_entry("device", "observer_look_left", "executed", "observer looked left", {"result": result})
    return result


def observer_look_center() -> str:
    result = look_center()
    remember_device_state("observer", "look_center", location="room")
    emit_event("observer.look_center", {"result": result}, source="devices")
    add_audit_entry("device", "observer_look_center", "executed", "observer centered view", {"result": result})
    return result


def observer_look_right() -> str:
    result = look_right()
    remember_device_state("observer", "look_right", location="room")
    emit_event("observer.look_right", {"result": result}, source="devices")
    add_audit_entry("device", "observer_look_right", "executed", "observer looked right", {"result": result})
    return result


def observer_idle() -> str:
    parts = [
        eyes_idle(),
        send_command("servo", "group", group="eyelids", value=90),
        look_center(),
    ]
    result = " | ".join(parts)
    remember_device_state("observer", "idle", location="room")
    emit_event("observer.idle", {"result": result}, source="devices")
    add_audit_entry("device", "observer_idle", "executed", "observer entered idle behavior", {"result": result})
    return result


def observer_focus() -> str:
    def primary():
        parts = [
            eyes_focus(),
            send_command("servo", "group", group="eyelids", value=60),
            look_center(),
        ]
        result = " | ".join(parts)
        remember_device_state("observer", "focus", location="room")
        emit_event("observer.focus", {"result": result}, source="devices")
        return result

    recovery = execute_with_recovery("observer_focus", primary, _fallback_registry())
    add_audit_entry("device", "observer_focus", "executed" if recovery["success"] else "failed", "observer focus executed through recovery layer", recovery)
    return str(recovery["result"])


def observer_alert(manual_override: bool = False) -> str:
    decision = _policy_gate("observer_alert", manual_override=manual_override)
    if not decision["allowed"]:
        emit_event("device.blocked", {"action": "observer_alert", "reason": decision["reason"]}, source="devices", level="warning")
        add_audit_entry("device", "observer_alert", "blocked", decision["reason"], decision["context"])
        return f"Blocked by policy: {decision['reason']}"

    def primary():
        parts = [
            eyes_focus(),
            send_command("servo", "group", group="eyelids", value=45),
            look_center(),
        ]
        result = " | ".join(parts)
        remember_device_state("observer", "alert", location="room")
        emit_event("observer.alert", {"result": result}, source="devices")
        return result

    recovery = execute_with_recovery("observer_alert", primary, _fallback_registry())
    add_audit_entry("device", "observer_alert", "executed" if recovery["success"] else "failed", "observer alert executed through recovery layer", recovery)
    return str(recovery["result"])


def observer_scan(manual_override: bool = False) -> str:
    decision = _policy_gate("observer_scan", manual_override=manual_override)
    if not decision["allowed"]:
        emit_event("device.blocked", {"action": "observer_scan", "reason": decision["reason"]}, source="devices", level="warning")
        add_audit_entry("device", "observer_scan", "blocked", decision["reason"], decision["context"])
        return f"Blocked by policy: {decision['reason']}"

    def primary():
        parts = [
            look_left(),
            look_center(),
            look_right(),
            look_center(),
        ]
        result = " | ".join(parts)
        remember_device_state("observer", "scan", location="room")
        emit_event("observer.scan", {"result": result}, source="devices")
        return result

    recovery = execute_with_recovery("observer_scan", primary, _fallback_registry())
    add_audit_entry("device", "observer_scan", "executed" if recovery["success"] else "failed", "observer scan executed through recovery layer", recovery)
    return str(recovery["result"])


def observer_blink() -> str:
    result = blink_once()
    remember_device_state("observer", "blink", location="room")
    emit_event("observer.blink", {"result": result}, source="devices")
    add_audit_entry("device", "observer_blink", "executed", "observer blinked", {"result": result})
    return result


def observer_move_servo(servo_id: int, angle: int) -> str:
    result = servo_move(servo_id, angle)
    remember_device_state("observer_servo", f"id={servo_id},angle={angle}", location="room")
    emit_event("observer.servo_move", {"servo_id": servo_id, "angle": angle, "result": result}, source="devices")
    add_audit_entry("device", "observer_move_servo", "executed", f"moved servo {servo_id} to {angle}", {"result": result})
    return result


def system_connect_hardware() -> str:
    result = connect_hardware()
    emit_event("hardware.connect", {"result": result}, source="devices")
    add_audit_entry("device", "system_connect_hardware", "executed", "hardware connected", {"result": result})
    return result


def system_disconnect_hardware() -> str:
    result = disconnect_hardware()
    emit_event("hardware.disconnect", {"result": result}, source="devices")
    add_audit_entry("device", "system_disconnect_hardware", "executed", "hardware disconnected", {"result": result})
    return result


def system_ping_hardware() -> str:
    result = ping_hardware()
    emit_event("hardware.ping", {"result": result}, source="devices")
    add_audit_entry("device", "system_ping_hardware", "executed", "hardware ping executed", {"result": result})
    return result


def camera_mark_open(is_open: bool) -> str:
    set_camera_open(is_open)
    remember_device_state("camera", "open" if is_open else "closed", location="room")
    emit_event("camera.state_change", {"open": is_open}, source="devices")
    add_audit_entry("device", "camera_mark_open", "executed", f"camera set to {'open' if is_open else 'closed'}", {})
    return "camera state updated"