import json
import os
import time
from typing import Any, Dict, Optional

DATA_DIR = "data"
STATE_FILE = os.path.join(DATA_DIR, "state.json")


def _now_ts() -> float:
    return time.time()


def _now_iso() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def _load_json(path: str, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, type(default)) else default
    except Exception:
        return default


def _save_json(path: str, data):
    _ensure_data_dir()
    temp_path = path + ".tmp"

    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    os.replace(temp_path, path)


def _default_state() -> Dict[str, Any]:
    return {
        "mode": "normal",
        "active_project": None,
        "camera_open": False,
        "last_app": None,
        "last_task": None,
        "devices": {
            "camera": {
                "open": False,
            },
            "hardware": {
                "connected": None,
                "last_ping": None,
            },
            "door": {
                "locked": None,
            },
            "lights": {
                "on": None,
            },
            "observer": {
                "state": None,
            },
        },
        "runtime": {
            "autonomy_enabled": None,
            "security_mode": None,
            "active_user": None,
            "last_command_id": None,
            "last_session_id": None,
        },
        "meta": {
            "updated_at": None,
            "updated_at_iso": None,
        },
    }


def _touch_state(state: Dict[str, Any]):
    meta = state.setdefault("meta", {})
    meta["updated_at"] = _now_ts()
    meta["updated_at_iso"] = _now_iso()


def load_state() -> Dict[str, Any]:
    state = _load_json(STATE_FILE, _default_state())

    state.setdefault("mode", "normal")
    state.setdefault("active_project", None)
    state.setdefault("camera_open", False)
    state.setdefault("last_app", None)
    state.setdefault("last_task", None)

    devices = state.setdefault("devices", {})
    if not isinstance(devices, dict):
        devices = {}
        state["devices"] = devices

    camera = devices.setdefault("camera", {})
    if not isinstance(camera, dict):
        camera = {}
        devices["camera"] = camera
    camera.setdefault("open", bool(state.get("camera_open", False)))

    hardware = devices.setdefault("hardware", {})
    if not isinstance(hardware, dict):
        hardware = {}
        devices["hardware"] = hardware
    hardware.setdefault("connected", None)
    hardware.setdefault("last_ping", None)

    door = devices.setdefault("door", {})
    if not isinstance(door, dict):
        door = {}
        devices["door"] = door
    door.setdefault("locked", None)

    lights = devices.setdefault("lights", {})
    if not isinstance(lights, dict):
        lights = {}
        devices["lights"] = lights
    lights.setdefault("on", None)

    observer = devices.setdefault("observer", {})
    if not isinstance(observer, dict):
        observer = {}
        devices["observer"] = observer
    observer.setdefault("state", None)

    runtime = state.setdefault("runtime", {})
    if not isinstance(runtime, dict):
        runtime = {}
        state["runtime"] = runtime
    runtime.setdefault("autonomy_enabled", None)
    runtime.setdefault("security_mode", None)
    runtime.setdefault("active_user", None)
    runtime.setdefault("last_command_id", None)
    runtime.setdefault("last_session_id", None)

    state.setdefault("meta", {
        "updated_at": None,
        "updated_at_iso": None,
    })

    return state


def save_state(state: Dict[str, Any]):
    state["camera_open"] = bool(
        state.get("devices", {}).get("camera", {}).get("open", state.get("camera_open", False))
    )
    _touch_state(state)
    _save_json(STATE_FILE, state)


def get_state_value(key: str, default=None):
    return load_state().get(key, default)


def set_state_value(key: str, value):
    state = load_state()
    state[key] = value
    save_state(state)


def get_nested_state(path: str, default=None):
    state = load_state()
    current = state

    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            return default
        current = current[part]

    return current


def set_nested_state(path: str, value):
    parts = path.split(".")
    if not parts:
        return

    state = load_state()
    current = state

    for part in parts[:-1]:
        child = current.get(part)
        if not isinstance(child, dict):
            child = {}
            current[part] = child
        current = child

    current[parts[-1]] = value
    save_state(state)


def get_mode():
    return load_state().get("mode", "normal")


def set_mode(mode: str):
    state = load_state()
    state["mode"] = str(mode).strip() if mode is not None else "normal"
    save_state(state)


def get_active_project():
    return load_state().get("active_project")


def set_active_project(project_name: str):
    state = load_state()
    state["active_project"] = str(project_name).strip() if project_name is not None else None
    save_state(state)


def set_camera_open(is_open: bool):
    state = load_state()
    is_open = bool(is_open)
    state["camera_open"] = is_open
    state.setdefault("devices", {}).setdefault("camera", {})["open"] = is_open
    save_state(state)


def get_camera_open():
    state = load_state()

    device_camera_open = (
        state.get("devices", {})
        .get("camera", {})
        .get("open")
    )

    if device_camera_open is not None:
        return bool(device_camera_open)

    return bool(state.get("camera_open", False))


def set_last_app(app_name: str):
    state = load_state()
    state["last_app"] = str(app_name).strip() if app_name is not None else None
    save_state(state)


def get_last_app():
    return load_state().get("last_app")


def set_last_task(task_text: str):
    state = load_state()
    state["last_task"] = str(task_text).strip() if task_text is not None else None
    save_state(state)


def get_last_task():
    return load_state().get("last_task")


def set_hardware_connected(is_connected: Optional[bool]):
    state = load_state()
    state.setdefault("devices", {}).setdefault("hardware", {})["connected"] = is_connected
    save_state(state)


def get_hardware_connected():
    return load_state().get("devices", {}).get("hardware", {}).get("connected")


def set_last_hardware_ping(timestamp: Optional[float] = None):
    state = load_state()
    state.setdefault("devices", {}).setdefault("hardware", {})["last_ping"] = (
        timestamp if timestamp is not None else _now_ts()
    )
    save_state(state)


def get_last_hardware_ping():
    return load_state().get("devices", {}).get("hardware", {}).get("last_ping")


def set_door_locked(is_locked: Optional[bool]):
    state = load_state()
    state.setdefault("devices", {}).setdefault("door", {})["locked"] = is_locked
    save_state(state)


def get_door_locked():
    return load_state().get("devices", {}).get("door", {}).get("locked")


def set_lights_on(is_on: Optional[bool]):
    state = load_state()
    state.setdefault("devices", {}).setdefault("lights", {})["on"] = is_on
    save_state(state)


def get_lights_on():
    return load_state().get("devices", {}).get("lights", {}).get("on")


def set_observer_state(observer_state: Optional[str]):
    state = load_state()
    state.setdefault("devices", {}).setdefault("observer", {})["state"] = observer_state
    save_state(state)


def get_observer_state():
    return load_state().get("devices", {}).get("observer", {}).get("state")


def set_autonomy_enabled(enabled: Optional[bool]):
    state = load_state()
    state.setdefault("runtime", {})["autonomy_enabled"] = enabled
    save_state(state)


def get_autonomy_enabled():
    return load_state().get("runtime", {}).get("autonomy_enabled")


def set_security_mode(mode: Optional[str]):
    state = load_state()
    state.setdefault("runtime", {})["security_mode"] = mode
    save_state(state)


def get_security_mode():
    return load_state().get("runtime", {}).get("security_mode")


def set_active_user(user_name: Optional[str]):
    state = load_state()
    state.setdefault("runtime", {})["active_user"] = user_name
    save_state(state)


def get_active_user():
    return load_state().get("runtime", {}).get("active_user")


def set_last_command_id(command_id: Optional[str]):
    state = load_state()
    state.setdefault("runtime", {})["last_command_id"] = command_id
    save_state(state)


def get_last_command_id():
    return load_state().get("runtime", {}).get("last_command_id")


def set_last_session_id(session_id: Optional[str]):
    state = load_state()
    state.setdefault("runtime", {})["last_session_id"] = session_id
    save_state(state)


def get_last_session_id():
    return load_state().get("runtime", {}).get("last_session_id")


def clear_runtime_state():
    state = load_state()
    state["runtime"] = {
        "autonomy_enabled": None,
        "security_mode": None,
        "active_user": None,
        "last_command_id": None,
        "last_session_id": None,
    }
    save_state(state)


def reset_state():
    save_state(_default_state())