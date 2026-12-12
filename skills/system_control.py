from desktop import handle_desktop_command
from vision import (
    open_camera,
    close_camera,
    get_camera_data_url,
    get_screenshot_data_url,
    save_screenshot,
)
from assistant import ask_jarvis_about_image, ask_jarvis_about_camera
from state import set_camera_open, get_camera_open
from memory import set_last_screenshot


def system_open_camera():
    result = open_camera()
    if "opened" in result.lower():
        set_camera_open(True)
    return result


def system_close_camera():
    result = close_camera()
    if "closed" in result.lower():
        set_camera_open(False)
    return result


def system_camera_status():
    return "camera is open" if get_camera_open() else "camera is closed"


def system_take_screenshot():
    path = save_screenshot()
    set_last_screenshot(path)
    return f"screenshot saved as {path}"


def system_describe_screen():
    image_url = get_screenshot_data_url()
    return ask_jarvis_about_image(
        "Describe the computer screen briefly and practically.",
        image_url
    )


def system_describe_camera():
    image_url = get_camera_data_url()
    if not image_url:
        return "I could not capture a camera frame."
    return ask_jarvis_about_camera(
        "Describe what is visible in this camera image briefly and practically. Do not identify any real person by name; describe only visible details.",
        image_url
    )


def system_ask_camera(question: str):
    """Answer a targeted question about the current camera frame.

    This is used for follow-up questions like "what is he holding?" after the
    camera is open. It prevents those visual questions from being routed to web
    search or Wikipedia.
    """
    if not get_camera_open():
        system_open_camera()
    image_url = get_camera_data_url()
    if not image_url:
        return "I could not capture a camera frame."
    prompt = (
        "You are Jarvis vision. Look only at the current camera image and answer "
        "the operator's question directly and briefly. The operator asks: "
        f"{question}\n\n"
        "Focus on visible objects, hands, clothing, people, room details, and safety-relevant context. "
        "If the requested detail is not clearly visible, say that you are not sure instead of guessing. "
        "Do not identify any real person by name; describe only visible details."
    )
    return ask_jarvis_about_camera(prompt, image_url)


def system_check_person():
    image_url = get_camera_data_url()
    if not image_url:
        return "I could not capture a camera frame."
    return ask_jarvis_about_image(
        "Answer only yes or no first, then one short sentence: is there a person visible in this camera image?",
        image_url
    )


def system_desktop_command(command: str):
    return handle_desktop_command(command)