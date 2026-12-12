import os
import webbrowser
import subprocess
from vision import open_camera, close_camera

def run_command(text: str) -> str | None:
    text = text.lower()

    if "open youtube" in text:
        webbrowser.open("https://www.youtube.com")
        return "Opening YouTube."

    if "open google" in text:
        webbrowser.open("https://www.google.com")
        return "Opening Google."

    if "open gmail" in text:
        webbrowser.open("https://mail.google.com")
        return "Opening Gmail."

    if "open notepad" in text:
        os.system("notepad")
        return "Opening Notepad."

    if "open calculator" in text or "open calc" in text:
        os.system("calc")
        return "Opening Calculator."

    if "open vscode" in text or "open visual studio code" in text:
        subprocess.Popen("code")
        return "Opening Visual Studio Code."

    if "open camera" in text:
        return open_camera()

    if "close camera" in text:
        return close_camera()

    return None