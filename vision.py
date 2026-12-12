from __future__ import annotations

import base64
import os
import threading
import time
from io import BytesIO

try:
    import cv2
except Exception:
    cv2 = None

try:
    import pyautogui
except Exception:
    pyautogui = None

try:
    from PIL import Image
except Exception:
    Image = None

camera = None
camera_thread = None
camera_running = False
latest_frame = None
frame_lock = threading.Lock()
HEADLESS = os.environ.get("DISPLAY", "") == "" and os.name != "nt"


def _can_show_windows() -> bool:
    return cv2 is not None and not HEADLESS


def vision_status() -> dict:
    return {
        "cv2_available": cv2 is not None,
        "pyautogui_available": pyautogui is not None,
        "pil_available": Image is not None,
        "headless": HEADLESS,
        "camera_running": camera_running,
    }


def _camera_loop():
    global camera_running, latest_frame, camera

    while camera_running and camera is not None:
        ret, frame = camera.read()
        if not ret:
            time.sleep(0.05)
            continue

        with frame_lock:
            latest_frame = frame.copy()

        if _can_show_windows():
            try:
                cv2.imshow("Jarvis Camera", frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    close_camera()
                    break
            except Exception:
                pass


def open_camera():
    global camera, camera_thread, camera_running

    if cv2 is None:
        return "OpenCV is not installed."

    if camera_running:
        return "Camera is already open."

    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        camera = None
        return "Could not open camera."

    camera_running = True
    camera_thread = threading.Thread(target=_camera_loop, daemon=True)
    camera_thread.start()

    return "Camera opened."


def close_camera():
    global camera, camera_running, latest_frame

    if not camera_running:
        return "Camera is not open."

    camera_running = False

    if camera is not None:
        try:
            camera.release()
        except Exception:
            pass
        camera = None

    latest_frame = None

    if _can_show_windows():
        try:
            cv2.destroyAllWindows()
        except Exception:
            pass

    return "Camera closed."


def camera_is_open() -> bool:
    return camera_running


def get_camera_frame_bgr():
    global latest_frame

    if cv2 is None:
        return None

    with frame_lock:
        if latest_frame is not None:
            return latest_frame.copy()

    temp = cv2.VideoCapture(0)
    if not temp.isOpened():
        return None

    ret, frame = temp.read()
    temp.release()

    if not ret:
        return None

    return frame


def _bgr_frame_to_data_url(frame_bgr) -> str:
    if cv2 is None:
        raise RuntimeError("OpenCV is not installed.")

    success, buffer = cv2.imencode(".jpg", frame_bgr)
    if not success:
        raise RuntimeError("Could not encode camera frame.")

    image_base64 = base64.b64encode(buffer.tobytes()).decode("utf-8")
    return f"data:image/jpeg;base64,{image_base64}"


def get_camera_data_url() -> str | None:
    frame = get_camera_frame_bgr()
    if frame is None:
        return None
    return _bgr_frame_to_data_url(frame)


def get_screenshot_data_url() -> str:
    if pyautogui is None:
        raise RuntimeError("pyautogui is not installed.")
    if HEADLESS:
        raise RuntimeError("Screenshots are not available in a headless environment.")

    screenshot = pyautogui.screenshot()
    buffered = BytesIO()
    screenshot.save(buffered, format="PNG")
    image_base64 = base64.b64encode(buffered.getvalue()).decode("utf-8")
    return f"data:image/png;base64,{image_base64}"


def save_screenshot(path: str = "jarvis_screenshot.png") -> str:
    if pyautogui is None:
        raise RuntimeError("pyautogui is not installed.")
    if HEADLESS:
        raise RuntimeError("Screenshots are not available in a headless environment.")

    screenshot = pyautogui.screenshot()
    screenshot.save(path)
    return path
