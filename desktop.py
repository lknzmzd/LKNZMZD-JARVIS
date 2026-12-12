import os
import subprocess
import webbrowser
from state import set_last_app

def handle_desktop_command(text: str) -> str | None:
    t = text.lower().strip()

    websites = {
        "open youtube": "https://www.youtube.com",
        "open google": "https://www.google.com",
        "open gmail": "https://mail.google.com",
        "open github": "https://github.com",
        "open chatgpt": "https://chatgpt.com",
    }

    for command, url in websites.items():
        if command in t:
            webbrowser.open(url)
            app_name = command.replace("open ", "").title()
            set_last_app(app_name)
            return f"Opening {app_name}."

    if "open notepad" in t:
        os.system("notepad")
        set_last_app("Notepad")
        return "Opening Notepad."

    if "open calculator" in t or "open calc" in t:
        os.system("calc")
        set_last_app("Calculator")
        return "Opening Calculator."

    if "open paint" in t:
        os.system("mspaint")
        set_last_app("Paint")
        return "Opening Paint."

    if "open file explorer" in t or "open explorer" in t:
        os.system("explorer")
        set_last_app("File Explorer")
        return "Opening File Explorer."

    if "open vscode" in t or "open visual studio code" in t:
        try:
            subprocess.Popen("code")
            set_last_app("Visual Studio Code")
            return "Opening Visual Studio Code."
        except Exception:
            return "Could not open Visual Studio Code from PATH."

    if "open downloads" in t:
        path = os.path.join(os.path.expanduser("~"), "Downloads")
        os.startfile(path)
        set_last_app("Downloads")
        return "Opening Downloads."

    if "open desktop" in t:
        path = os.path.join(os.path.expanduser("~"), "Desktop")
        os.startfile(path)
        set_last_app("Desktop")
        return "Opening Desktop."

    return None