from __future__ import annotations

import json
import os
import threading
import time
from typing import Any, Dict, List, Optional

from events import emit_event
from skills.presence_monitor import presence_scan_all_cameras
from skills.occupancy import occupancy_update
from skills.routines import routines_run_now
from skills.security import security_check_repeated_failed_access
from skills.action_graph import graph_build_and_execute
from devices import observer_idle

DATA_DIR = "data"
AUTOMATION_FILE = os.path.join(DATA_DIR, "automation.json")

_AUTONOMY_THREAD: Optional[threading.Thread] = None
_AUTONOMY_STOP = threading.Event()
_AUTONOMY_RUNTIME: Dict[str, Any] = {
    "running": False,
    "started_at": None,
    "loop_count": 0,
    "last_results": [],
    "rule_last_run": {},
}


def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def _load_json(path: str, default: Any):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _save_json(path: str, data: Any):
    _ensure_data_dir()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def _default_automation():
    return {
        "autonomy_enabled": True,
        "rules": [
            {
                "name": "presence_scan",
                "enabled": True,
                "interval_seconds": 20,
                "action": "presence_scan"
            },
            {
                "name": "occupancy_refresh",
                "enabled": True,
                "interval_seconds": 25,
                "action": "occupancy_update"
            },
            {
                "name": "decision_graph_execution",
                "enabled": True,
                "interval_seconds": 45,
                "action": "decision_graph_execution"
            },
            {
                "name": "routine_execution",
                "enabled": True,
                "interval_seconds": 300,
                "action": "schedule_routines"
            },
            {
                "name": "security_failed_access_check",
                "enabled": True,
                "interval_seconds": 120,
                "action": "security_failed_access_check"
            },
            {
                "name": "idle_observer_refresh",
                "enabled": False,
                "interval_seconds": 180,
                "action": "idle_robotics_behavior"
            }
        ],
        "event_rules": []
    }


def load_automation_config() -> Dict[str, Any]:
    return _load_json(AUTOMATION_FILE, _default_automation())


def save_automation_config(data: Dict[str, Any]):
    _save_json(AUTOMATION_FILE, data)


def _append_runtime_result(item: Dict[str, Any]):
    _AUTONOMY_RUNTIME["last_results"].append(item)
    _AUTONOMY_RUNTIME["last_results"] = _AUTONOMY_RUNTIME["last_results"][-50:]


def _run_rule(rule: Dict[str, Any]) -> str:
    action = rule.get("action", "")

    if action == "presence_scan":
        return presence_scan_all_cameras()

    if action == "occupancy_update":
        return occupancy_update()

    if action == "decision_graph_execution":
        return graph_build_and_execute()

    if action == "schedule_routines":
        return routines_run_now()

    if action == "security_failed_access_check":
        return security_check_repeated_failed_access()

    if action == "idle_robotics_behavior":
        return observer_idle()

    return f"unknown_autonomy_action:{action}"


def _should_run_rule(rule: Dict[str, Any], now_ts: float) -> bool:
    if not rule.get("enabled", True):
        return False

    name = rule.get("name", "unnamed")
    interval = int(rule.get("interval_seconds", 60))
    last_run = _AUTONOMY_RUNTIME["rule_last_run"].get(name)

    if last_run is None:
        return True

    return (now_ts - last_run) >= interval


def _autonomy_loop():
    emit_event(
        "autonomy.started",
        {"started_at": time.time()},
        source="autonomy",
    )

    while not _AUTONOMY_STOP.is_set():
        config = load_automation_config()

        if not config.get("autonomy_enabled", True):
            time.sleep(1.0)
            continue

        now_ts = time.time()
        _AUTONOMY_RUNTIME["loop_count"] += 1

        for rule in config.get("rules", []):
            name = rule.get("name", "unnamed")
            if not _should_run_rule(rule, now_ts):
                continue

            try:
                result = _run_rule(rule)
                _AUTONOMY_RUNTIME["rule_last_run"][name] = now_ts

                item = {
                    "time": now_ts,
                    "rule": name,
                    "action": rule.get("action"),
                    "result": result,
                    "status": "ok",
                }
                _append_runtime_result(item)

                emit_event(
                    "autonomy.rule_executed",
                    {
                        "rule": name,
                        "action": rule.get("action"),
                        "result": result,
                    },
                    source="autonomy",
                )

            except Exception as exc:
                _AUTONOMY_RUNTIME["rule_last_run"][name] = now_ts

                item = {
                    "time": now_ts,
                    "rule": name,
                    "action": rule.get("action"),
                    "result": str(exc),
                    "status": "error",
                }
                _append_runtime_result(item)

                emit_event(
                    "autonomy.rule_failed",
                    {
                        "rule": name,
                        "action": rule.get("action"),
                        "error": str(exc),
                    },
                    source="autonomy",
                    level="warning",
                )

        time.sleep(1.0)

    emit_event(
        "autonomy.stopped",
        {"stopped_at": time.time()},
        source="autonomy",
    )


def start_autonomy() -> str:
    global _AUTONOMY_THREAD

    if _AUTONOMY_RUNTIME["running"]:
        return "Autonomy is already running."

    _AUTONOMY_STOP.clear()
    _AUTONOMY_RUNTIME["running"] = True
    _AUTONOMY_RUNTIME["started_at"] = time.time()
    _AUTONOMY_RUNTIME["loop_count"] = 0

    _AUTONOMY_THREAD = threading.Thread(target=_autonomy_loop, daemon=True)
    _AUTONOMY_THREAD.start()

    return "Autonomy started."


def stop_autonomy() -> str:
    global _AUTONOMY_THREAD

    if not _AUTONOMY_RUNTIME["running"]:
        return "Autonomy is not running."

    _AUTONOMY_STOP.set()

    if _AUTONOMY_THREAD is not None:
        _AUTONOMY_THREAD.join(timeout=3.0)

    _AUTONOMY_RUNTIME["running"] = False
    _AUTONOMY_THREAD = None

    return "Autonomy stopped."


def autonomy_status() -> str:
    started_at = _AUTONOMY_RUNTIME.get("started_at")
    uptime = int(time.time() - started_at) if started_at else 0

    return (
        f"Autonomy running={_AUTONOMY_RUNTIME['running']} | "
        f"uptime_seconds={uptime} | "
        f"loop_count={_AUTONOMY_RUNTIME['loop_count']}"
    )


def get_autonomy_events() -> List[Dict[str, Any]]:
    return _AUTONOMY_RUNTIME["last_results"][-30:]