"""Central runtime configuration for JARVIS.

Drop this file into your JARVIS root as `jarvis_config.py`.
It gives you a single source of truth for safety and deployment modes.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _bool_env(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class JarvisConfig:
    project_root: Path = Path(__file__).resolve().parent
    data_dir: Path = project_root / "data"

    # Runtime modes
    dev_mode: bool = _bool_env("JARVIS_DEV_MODE", True)
    simulation_mode: bool = _bool_env("JARVIS_SIMULATION_MODE", True)
    hardware_enabled: bool = _bool_env("JARVIS_HARDWARE_ENABLED", False)
    camera_enabled: bool = _bool_env("JARVIS_CAMERA_ENABLED", False)
    voice_enabled: bool = _bool_env("JARVIS_VOICE_ENABLED", False)

    # Dangerous capability switches. Keep false until you have hardware safety tested.
    allow_door_unlock: bool = _bool_env("JARVIS_ALLOW_DOOR_UNLOCK", False)
    allow_servo_motion: bool = _bool_env("JARVIS_ALLOW_SERVO_MOTION", False)
    allow_lights: bool = _bool_env("JARVIS_ALLOW_LIGHTS", True)

    # Serial hardware
    serial_port: str = os.getenv("JARVIS_SERIAL_PORT", "COM3")
    baud_rate: int = int(os.getenv("JARVIS_BAUD_RATE", "115200"))

    # Confirmation/cooldown defaults
    require_confirmation_for_dangerous: bool = _bool_env("JARVIS_CONFIRM_DANGEROUS", True)
    default_cooldown_seconds: int = int(os.getenv("JARVIS_ACTION_COOLDOWN_SECONDS", "2"))


CONFIG = JarvisConfig()


def startup_summary() -> dict:
    return {
        "dev_mode": CONFIG.dev_mode,
        "simulation_mode": CONFIG.simulation_mode,
        "hardware_enabled": CONFIG.hardware_enabled,
        "camera_enabled": CONFIG.camera_enabled,
        "voice_enabled": CONFIG.voice_enabled,
        "allow_door_unlock": CONFIG.allow_door_unlock,
        "allow_servo_motion": CONFIG.allow_servo_motion,
        "allow_lights": CONFIG.allow_lights,
        "serial_port": CONFIG.serial_port,
        "data_dir": str(CONFIG.data_dir),
    }
