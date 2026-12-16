"""Supported CLI startup for the localhost-only dashboard release candidate."""
import os
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


class StartupBlocked(ValueError):
    pass


def prepare_dashboard(root=ROOT, environ=None):
    """Load literal .env defaults, then reject unsupported safety configuration.

    Called before importing legacy runtime modules by the dashboard entry point.
    This is a startup guard, not authorization for individual actions.
    """
    from dotenv import dotenv_values
    from deployment import SAFE, TRUE, FALSE
    root = Path(root).resolve()
    env = os.environ if environ is None else environ
    values = {}
    config = root / ".env"
    if config.exists():
        values = dotenv_values(config, interpolate=False)
    effective = {key: value for key, value in values.items() if value is not None}
    effective.update(env)
    for name, expected in SAFE.items():
        raw = effective.get(name, "1" if expected else "0")
        if not isinstance(raw, str) or raw.strip().lower() not in (TRUE if expected else FALSE):
            raise StartupBlocked("Dashboard startup blocked by safety setting: " + name)
    for name, default, low, high in (
        ("JARVIS_BAUD_RATE", "115200", 1, 10000000),
        ("JARVIS_ACTION_COOLDOWN_SECONDS", "2", 0, 3600),
    ):
        raw = effective.get(name, default)
        if not isinstance(raw, str) or not re.fullmatch(r"[0-9]{1,8}", raw) or not low <= int(raw) <= high:
            raise StartupBlocked("Dashboard startup blocked by numeric setting: " + name)
    # Mutate only after all checks pass. Never print configuration values.
    for key, value in values.items():
        if value is not None:
            env.setdefault(key, value)
    return root


def bootstrap_dashboard():
    try:
        root = prepare_dashboard()
        os.chdir(root)
    except (OSError, UnicodeError, ImportError, ValueError) as exc:
        # Only our fixed-name validation errors are safe to display.
        message = str(exc) if isinstance(exc, StartupBlocked) else "Dashboard startup configuration could not be loaded."
        raise SystemExit(message) from None
