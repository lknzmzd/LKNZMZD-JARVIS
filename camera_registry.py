import json
import os
from typing import Dict, Any, Optional, List

DATA_DIR = "data"
CAMERAS_FILE = os.path.join(DATA_DIR, "cameras.json")


def _load_json(path: str, default: Any):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _save_json(path: str, data: Any) -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def load_cameras() -> Dict[str, Any]:
    return _load_json(CAMERAS_FILE, {"cameras": {}})


def save_cameras(data: Dict[str, Any]) -> None:
    _save_json(CAMERAS_FILE, data)


def list_cameras() -> List[Dict[str, Any]]:
    data = load_cameras()
    return list(data.get("cameras", {}).values())


def get_camera(camera_name: str) -> Optional[Dict[str, Any]]:
    data = load_cameras()
    return data.get("cameras", {}).get(camera_name.strip().lower())


def get_camera_zone(camera_name: str) -> str:
    cam = get_camera(camera_name)
    if not cam:
        return "unknown_zone"
    return cam.get("zone", "unknown_zone")


def camera_exists(camera_name: str) -> bool:
    return get_camera(camera_name) is not None
