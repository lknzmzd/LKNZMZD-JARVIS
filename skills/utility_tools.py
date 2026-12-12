from __future__ import annotations

import hashlib
import os
import platform
import random
import secrets
import socket
import string
import subprocess
import sys
import uuid
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any


def utility_system_info() -> dict[str, Any]:
    return {
        "platform": platform.platform(),
        "system": platform.system(),
        "release": platform.release(),
        "python": sys.version.split()[0],
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cwd": str(Path.cwd()),
    }


def utility_battery_status() -> str:
    try:
        import psutil  # type: ignore
        battery = psutil.sensors_battery()
        if not battery:
            return "Battery information is not available on this machine."
        plugged = "charging/plugged in" if battery.power_plugged else "on battery"
        return f"Battery is {battery.percent:.0f}% and {plugged}."
    except Exception as exc:
        return f"Battery status requires psutil or OS support: {exc}"


def utility_local_ip() -> str:
    try:
        hostname = socket.gethostname()
        ip = socket.gethostbyname(hostname)
        return f"Hostname: {hostname}. Local IP: {ip}."
    except Exception as exc:
        return f"Could not read local IP: {exc}"


def utility_generate_password(length: int = 20) -> str:
    length = max(8, min(96, int(length or 20)))
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*()-_=+"
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def utility_hash_text(text: str, algorithm: str = "sha256") -> str:
    algorithm = (algorithm or "sha256").lower()
    if algorithm not in hashlib.algorithms_available:
        return f"Unsupported hash algorithm: {algorithm}"
    h = hashlib.new(algorithm)
    h.update(str(text).encode("utf-8"))
    return h.hexdigest()


def utility_uuid() -> str:
    return str(uuid.uuid4())


def utility_coin_flip() -> str:
    return random.choice(["heads", "tails"])


def utility_dice_roll(sides: int = 6, count: int = 1) -> str:
    sides = max(2, min(1000, int(sides or 6)))
    count = max(1, min(20, int(count or 1)))
    rolls = [random.randint(1, sides) for _ in range(count)]
    return f"Rolled {count}d{sides}: {rolls} total={sum(rolls)}"


def utility_random_number(low: int = 1, high: int = 100) -> str:
    low, high = int(low), int(high)
    if low > high:
        low, high = high, low
    return str(random.randint(low, high))


def utility_now() -> str:
    now = datetime.now()
    return now.strftime("%A, %B %d, %Y %I:%M:%S %p")


def utility_open_website(url: str) -> str:
    url = str(url or "").strip()
    if not url:
        return "Website URL is missing."
    if "://" not in url:
        url = "https://" + url
    opened = webbrowser.open(url)
    return f"Opened {url}." if opened else f"Could not open {url}."


def utility_search_web(query: str) -> str:
    query = str(query or "").strip()
    if not query:
        return "Search query is missing."
    url = "https://www.google.com/search?q=" + __import__("urllib.parse").parse.quote_plus(query)
    webbrowser.open(url)
    return f"Opened web search for: {query}"


def utility_open_path(path: str) -> str:
    path = str(path or "").strip()
    if not path:
        return "Path is missing."
    p = Path(path).expanduser()
    if not p.exists():
        return f"Path does not exist: {p}"
    try:
        if platform.system() == "Windows":
            os.startfile(str(p))  # type: ignore[attr-defined]
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", str(p)])
        else:
            subprocess.Popen(["xdg-open", str(p)])
        return f"Opened path: {p}"
    except Exception as exc:
        return f"Could not open path: {exc}"
