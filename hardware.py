import json
import time

try:
    import serial
except ImportError:
    serial = None

SERIAL_PORT = "COM3"   # change this to your real port later
BAUD_RATE = 115200

ser = None


def connect_hardware():
    global ser

    if serial is None:
        return "pyserial is not installed."

    if ser and ser.is_open:
        return "Hardware already connected."

    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        time.sleep(2)
        return f"Connected to hardware on {SERIAL_PORT}"
    except Exception as e:
        ser = None
        return f"Hardware connection failed: {e}"


def disconnect_hardware():
    global ser

    if ser and ser.is_open:
        ser.close()
        ser = None
        return "Hardware disconnected."

    ser = None
    return "Hardware was not connected."


def hardware_status():
    if ser and ser.is_open:
        return f"connected:{SERIAL_PORT}"
    return "disconnected"


def send_command(module: str, action: str, **kwargs):
    global ser

    if not ser or not ser.is_open:
        return "Hardware not connected"

    payload = {
        "module": module,
        "action": action,
        **kwargs,
    }

    try:
        message = json.dumps(payload) + "\n"
        ser.write(message.encode("utf-8"))
        return f"Sent {payload}"
    except Exception as e:
        return f"Send failed: {e}"


def ping_hardware():
    return send_command("system", "ping")


def servo_move(servo_id: int, angle: int):
    angle = max(0, min(180, int(angle)))
    return send_command("servo", "move", id=int(servo_id), value=angle)


def servo_group(group_name: str, value: int | None = None):
    payload = {"group": group_name}
    if value is not None:
        payload["value"] = int(value)
    return send_command("servo", "group", **payload)


def led_set(state: str):
    state = state.lower().strip()
    if state not in {"on", "off"}:
        return "LED state must be 'on' or 'off'."
    return send_command("led", "set", state=state)


def look_left():
    return servo_move(1, 60)


def look_center():
    return servo_move(1, 90)


def look_right():
    return servo_move(1, 120)


def eyes_idle():
    return send_command("servo", "group_idle", group="eyes")


def eyes_focus():
    return send_command("servo", "group_focus", group="eyes")


def blink_once():
    return send_command("servo", "blink", group="eyes")


def raw_hardware_command(command: dict):
    global ser

    if not isinstance(command, dict):
        return "Command must be a dictionary."

    if not ser or not ser.is_open:
        return "Hardware not connected"

    try:
        message = json.dumps(command) + "\n"
        ser.write(message.encode("utf-8"))
        return f"Sent raw command: {command}"
    except Exception as e:
        return f"Raw send failed: {e}"