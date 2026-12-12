from __future__ import annotations

import json
import random
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _load_list(name: str) -> list[str]:
    path = DATA_DIR / name
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return [str(x) for x in data] if isinstance(data, list) else []
    except Exception:
        return []


def fun_random_fact() -> str:
    items = _load_list("facts.json")
    return random.choice(items) if items else "No local facts are installed."


def fun_random_joke() -> str:
    items = _load_list("jokes.json")
    return random.choice(items) if items else "No local jokes are installed."


def fun_random_quote() -> str:
    items = _load_list("quotes.json")
    return random.choice(items) if items else "No local quotes are installed."


def fun_motivate() -> str:
    return fun_random_quote()
