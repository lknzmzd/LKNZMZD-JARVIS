"""Safer hardware layer example.

Rename your old `hardware.py` to `hardware_old.py`, then use this as `hardware.py`
after checking your serial port. This version reads config and supports simulation.
"""
from __future__ import annotations

import json
import time
from typing import Any, Dict

try:
    import serial
except ImportError:  # pyserial optional in simulation mode
    serial = None

from jarvis_config import CONFIG

ser = None


def connect_hardware() -> str:
    global ser
    if CONFIG.simulation_mode or not CONFIG.hardware_enabled:
        return f"SIMULATION: hardware connection skipped ({CONFIG.serial_port})"
    if serial is None:
        return "pyserial is not installed. Run: pip install pyserial"
    if ser and ser.is_open:
        return f"Hardware already connected on {CONFIG.serial_port}."
    try:
        ser = serial.Serial(CONFIG.serial_port, CONFIG.baud_rate, timeout=1)
        time.sleep(2)
        return f"Connected to hardware on {CONFIG.serial_port}"
    except Exception as exc:
        ser = None
        return f"Hardware connection failed: {exc}"


def disconnect_hardware() -> str:
    global ser
    if ser and ser.is_open:
        ser.close()
        ser = None
        return "Hardware disconnected."
    ser = None
    return "Hardware was not connected."


def hardware_status() -> str:
    if CONFIG.simulation_mode or not CONFIG.hardware_enabled:
        return "simulation"
    if ser and ser.is_open:
        return f"connected:{CONFIG.serial_port}"
    return "disconnected"


def send_command(module: str, action: str, **kwargs: Any) -> str:
    global ser
    payload: Dict[str, Any] = {"module": module, "action": action, **kwargs}
    if CONFIG.simulation_mode or not CONFIG.hardware_enabled:
        return f"SIMULATED SERIAL: {payload}"
    if not ser or not ser.is_open:
        return "Hardware not connected"
    try:
        ser.write((json.dumps(payload) + "\n").encode("utf-8"))
        return f"Sent {payload}"
    except Exception as exc:
        return f"Send failed: {exc}"


def ping_hardware() -> str:
    return send_command("system", "ping")


def servo_move(servo_id: int, angle: int) -> str:
    if not CONFIG.allow_servo_motion:
        return "Servo motion blocked: JARVIS_ALLOW_SERVO_MOTION is false"
    angle = max(0, min(180, int(angle)))
    return send_command("servo", "move", id=int(servo_id), value=angle)


def servo_group(group_name: str, value: int | None = None) -> str:
    payload = {"group": group_name}
    if value is not None:
        payload["value"] = int(value)
    return send_command("servo", "group", **payload)


def led_set(state: str) -> str:
    if not CONFIG.allow_lights:
        return "Light control blocked: JARVIS_ALLOW_LIGHTS is false"
    state = state.lower().strip()
    if state not in {"on", "off"}:
        return "LED state must be 'on' or 'off'."
    return send_command("led", "set", state=state)


def look_left() -> str:
    return servo_move(1, 60)


def look_center() -> str:
    return servo_move(1, 90)


def look_right() -> str:
    return servo_move(1, 120)


def eyes_idle() -> str:
    return send_command("servo", "group_idle", group="eyes")


def eyes_focus() -> str:
    return send_command("servo", "group_focus", group="eyes")


def blink_once() -> str:
    return send_command("servo", "blink", group="eyes")


def raw_hardware_command(command: dict) -> str:
    if not isinstance(command, dict):
        return "Command must be a dictionary."
    if CONFIG.simulation_mode or not CONFIG.hardware_enabled:
        return f"SIMULATED RAW SERIAL: {command}"
    if not ser or not ser.is_open:
        return "Hardware not connected"
    try:
        ser.write((json.dumps(command) + "\n").encode("utf-8"))
        return f"Sent raw command: {command}"
    except Exception as exc:
        return f"Raw send failed: {exc}"
