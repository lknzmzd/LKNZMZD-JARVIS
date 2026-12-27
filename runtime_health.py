from __future__ import annotations

import importlib
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
REQUIRED_DATA_FILES = [
    "state.json",
    "memory.json",
    "knowledge.json",
    "events.jsonl",
    "devices.json",
    "security.json",
    "jobs.json",
    "approvals.json",
    "cameras.json",
    "operators_auth.json",
    "auth_sessions.sqlite3",
    "semantic_memory.json",
]
OPTIONAL_IMPORTS = {
    "flask": "dashboard",
    "flask_sock": "dashboard websocket",
    "openai": "assistant",
    "speech_recognition": "voice",
    "pyttsx3": "voice",
    "cv2": "vision",
    "camera_capture": "dashboard camera pipeline",
    "pyautogui": "vision",
    "serial": "hardware",
    "keyboard": "main",
    "agent_brain": "upgraded operator brain",
    "semantic_memory": "upgraded semantic memory",
    "skill_registry": "upgraded skill registry",
}


def _import_status(module_name: str) -> dict:
    try:
        importlib.import_module(module_name)
        return {"available": True, "error": None}
    except Exception as exc:
        return {"available": False, "error": str(exc)}


def collect_runtime_health() -> dict:
    data_files = {name: (DATA_DIR / name).exists() for name in REQUIRED_DATA_FILES}
    package_imports = {"agent_brain": "jarvis.intelligence.agent_brain", "semantic_memory": "jarvis.memory.semantic_memory"}
    imports = {name: _import_status(package_imports.get(name, name)) for name in OPTIONAL_IMPORTS}
    templates_ok = (PROJECT_ROOT / "templates" / "dashboard.html").exists()
    templates_ok = templates_ok and all((PROJECT_ROOT / "templates" / name).is_file()
                                        for name in ("command_dialogs.html", "console_icons.html"))
    static_ok = all((PROJECT_ROOT / "static" / name).is_file() for name in (
        "dashboard.js", "dashboard.css", "command_intents.js", "command_center.js",
        "command_center.css", "orb.js"))
    return {
        "project_root": str(PROJECT_ROOT),
        "data_dir": str(DATA_DIR),
        "data_files": data_files,
        "imports": imports,
        "dashboard_assets": {"templates": templates_ok, "static": static_ok},
        "env": {
            "OPENAI_API_KEY": bool(os.getenv("OPENAI_API_KEY", "").strip()),
            "NVIDIA_API_KEY": bool(os.getenv("NVIDIA_API_KEY", "").strip()),
            "DISPLAY": bool(os.getenv("DISPLAY", "")),
        },
    }


def summarize_runtime_health(health: dict | None = None) -> dict:
    health = health or collect_runtime_health()
    missing_files = [name for name, ok in health["data_files"].items() if not ok]
    missing_imports = [name for name, info in health["imports"].items() if not info["available"]]
    return {
        "ok": not missing_files,
        "missing_files": missing_files,
        "missing_imports": missing_imports,
        "assistant_ready": _assistant_ready(),
        "dashboard_ready": health["imports"].get("flask", {}).get("available", False) and health.get("dashboard_assets", {}).get("templates", False) and health.get("dashboard_assets", {}).get("static", False),
        "websocket_ready": False,  # Transport disabled; package presence is not readiness.
        "websocket_package_available": health["imports"].get("flask_sock", {}).get("available", False),
        "voice_ready": health["imports"].get("speech_recognition", {}).get("available", False),
        "tts_ready": health["imports"].get("pyttsx3", {}).get("available", False),
        "vision_ready": health["imports"].get("cv2", {}).get("available", False),
        "hardware_ready": health["imports"].get("serial", {}).get("available", False),
    }


def _assistant_ready():
    try:
        from assistant import assistant_is_available
        return assistant_is_available()
    except Exception:
        return False
