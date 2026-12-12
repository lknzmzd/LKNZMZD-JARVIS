import json
import os
import time
from typing import Any, Callable, Dict, List, Optional

from audit_log import add_audit_entry
from events import emit_event

DATA_DIR = "data"
RECOVERY_FILE = os.path.join(DATA_DIR, "recovery.json")


def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def _now_ts() -> float:
    return time.time()


def _now_iso() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


def _load_json(path: str, default: Any):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, type(default)) else default
    except Exception:
        return default


def _save_json(path: str, data: Any):
    _ensure_data_dir()
    temp_path = path + ".tmp"

    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    os.replace(temp_path, path)


def _default_recovery():
    return {
        "enabled": True,
        "max_retries": 1,
        "fallbacks": {
            "door_unlock": ["door_lock"],
            "lights_on": ["lights_off"],
            "observer_scan": ["observer_alert", "observer_idle"],
            "observer_focus": ["observer_idle"],
            "observer_alert": ["observer_idle"],
        },
        "meta": {
            "updated_at": None,
            "updated_at_iso": None,
        },
    }


def _normalize_recovery_config(data: Dict[str, Any]) -> Dict[str, Any]:
    default = _default_recovery()

    if not isinstance(data, dict):
        return default

    data.setdefault("enabled", default["enabled"])
    data.setdefault("max_retries", default["max_retries"])
    data.setdefault("fallbacks", {})
    data.setdefault("meta", {
        "updated_at": None,
        "updated_at_iso": None,
    })

    if not isinstance(data["fallbacks"], dict):
        data["fallbacks"] = {}

    for action_name, fallback_list in default["fallbacks"].items():
        data["fallbacks"].setdefault(action_name, fallback_list)

    try:
        data["max_retries"] = max(0, int(data["max_retries"]))
    except (TypeError, ValueError):
        data["max_retries"] = default["max_retries"]

    return data


def _touch_recovery_config(data: Dict[str, Any]):
    meta = data.setdefault("meta", {})
    meta["updated_at"] = _now_ts()
    meta["updated_at_iso"] = _now_iso()


def load_recovery_config() -> Dict[str, Any]:
    data = _load_json(RECOVERY_FILE, _default_recovery())
    return _normalize_recovery_config(data)


def save_recovery_config(data: Dict[str, Any]):
    normalized = _normalize_recovery_config(data)
    _touch_recovery_config(normalized)
    _save_json(RECOVERY_FILE, normalized)


def recovery_enabled() -> bool:
    return bool(load_recovery_config().get("enabled", True))


def set_recovery_enabled(enabled: bool) -> bool:
    data = load_recovery_config()
    data["enabled"] = bool(enabled)
    save_recovery_config(data)
    return data["enabled"]


def get_max_retries() -> int:
    return int(load_recovery_config().get("max_retries", 1))


def set_max_retries(max_retries: int) -> int:
    data = load_recovery_config()
    try:
        data["max_retries"] = max(0, int(max_retries))
    except (TypeError, ValueError):
        data["max_retries"] = 1
    save_recovery_config(data)
    return int(data["max_retries"])


def get_fallbacks(action_name: str) -> List[str]:
    data = load_recovery_config()
    fallbacks = data.get("fallbacks", {}).get(action_name, [])
    return fallbacks if isinstance(fallbacks, list) else []


def set_fallbacks(action_name: str, fallback_actions: List[str]) -> bool:
    if not action_name:
        return False

    cleaned = [
        str(item).strip()
        for item in fallback_actions
        if str(item).strip()
    ]

    data = load_recovery_config()
    data.setdefault("fallbacks", {})[action_name] = cleaned
    save_recovery_config(data)
    return True


def add_fallback(action_name: str, fallback_action: str) -> bool:
    action_name = str(action_name).strip()
    fallback_action = str(fallback_action).strip()

    if not action_name or not fallback_action:
        return False

    data = load_recovery_config()
    fallbacks = data.setdefault("fallbacks", {}).setdefault(action_name, [])

    if fallback_action not in fallbacks:
        fallbacks.append(fallback_action)
        save_recovery_config(data)

    return True


def remove_fallback(action_name: str, fallback_action: str) -> bool:
    action_name = str(action_name).strip()
    fallback_action = str(fallback_action).strip()

    if not action_name or not fallback_action:
        return False

    data = load_recovery_config()
    fallbacks = data.setdefault("fallbacks", {}).get(action_name, [])

    if fallback_action not in fallbacks:
        return False

    data["fallbacks"][action_name] = [item for item in fallbacks if item != fallback_action]
    save_recovery_config(data)
    return True


def _looks_failed(result: Any) -> bool:
    if result is None:
        return True

    if isinstance(result, dict):
        if "success" in result:
            return not bool(result.get("success"))
        if "allowed" in result and result.get("allowed") is False:
            return True
        if "status" in result:
            status = str(result.get("status", "")).lower()
            if status in {"error", "failed", "blocked"}:
                return True

    if isinstance(result, str):
        text = result.lower()
        failure_markers = [
            "blocked by policy",
            "error",
            "failed",
            "unknown_action",
            "could not",
            "not allowed",
            "denied",
            "unavailable",
        ]
        return any(marker in text for marker in failure_markers)

    return False


def _safe_call(callable_obj: Callable[[], Any]) -> Dict[str, Any]:
    try:
        result = callable_obj()
        return {
            "ok": True,
            "result": result,
            "error": None,
        }
    except Exception as exc:
        return {
            "ok": False,
            "result": None,
            "error": str(exc),
        }


def execute_with_recovery(
    action_name: str,
    primary_callable: Callable[[], Any],
    fallback_registry: Dict[str, Callable[[], Any]],
) -> Dict[str, Any]:
    cfg = load_recovery_config()
    enabled = bool(cfg.get("enabled", True))

    attempts: List[Dict[str, Any]] = []
    fallback_attempts: List[Dict[str, Any]] = []

    if not enabled:
        primary_call = _safe_call(primary_callable)
        primary_result = primary_call["result"]
        success = primary_call["ok"] and not _looks_failed(primary_result)

        if not primary_call["ok"]:
            primary_result = f"error: {primary_call['error']}"

        return {
            "success": success,
            "action": action_name,
            "result": primary_result,
            "primary_result": primary_result,
            "recovery_used": False,
            "retries": 0,
            "attempt_count": 1,
            "fallback_action": None,
            "fallback_attempts": [],
            "attempts": [{
                "stage": "primary",
                "attempt_number": 1,
                "result": primary_result,
                "error": primary_call["error"],
                "success": success,
            }],
            "failure_reason": None if success else "primary action failed while recovery disabled",
            "final_stage": "primary",
        }

    max_retries = int(cfg.get("max_retries", 1))
    primary_result = None
    retries = 0

    for attempt_number in range(1, max_retries + 2):
        primary_call = _safe_call(primary_callable)

        if primary_call["ok"]:
            primary_result = primary_call["result"]
            success = not _looks_failed(primary_result)
            error_text = None
        else:
            primary_result = None
            success = False
            error_text = primary_call["error"]

        attempts.append({
            "stage": "primary",
            "attempt_number": attempt_number,
            "result": primary_result,
            "error": error_text,
            "success": success,
        })

        if success:
            add_audit_entry(
                "recovery",
                action_name,
                "success",
                "primary action succeeded",
                {
                    "retries": retries,
                    "result": primary_result,
                    "attempt_count": len(attempts),
                },
            )

            return {
                "success": True,
                "action": action_name,
                "result": primary_result,
                "primary_result": primary_result,
                "recovery_used": retries > 0,
                "retries": retries,
                "attempt_count": len(attempts),
                "fallback_action": None,
                "fallback_attempts": [],
                "attempts": attempts,
                "failure_reason": None,
                "final_stage": "primary",
            }

        if attempt_number <= max_retries + 0:
            if attempt_number <= max_retries:
                retries += 1
                emit_event(
                    "recovery.retry",
                    {
                        "action_name": action_name,
                        "retry_number": retries,
                        "attempt_number": attempt_number,
                        "last_result": str(primary_result),
                        "error": error_text,
                    },
                    source="recovery",
                    level="warning",
                )

    for fallback_action in get_fallbacks(action_name):
        fallback_callable = fallback_registry.get(fallback_action)
        if not fallback_callable:
            fallback_attempts.append({
                "fallback_action": fallback_action,
                "result": None,
                "error": "fallback callable not registered",
                "success": False,
            })
            continue

        fallback_call = _safe_call(fallback_callable)

        if fallback_call["ok"]:
            fallback_result = fallback_call["result"]
            fallback_success = not _looks_failed(fallback_result)
            fallback_error = None
        else:
            fallback_result = None
            fallback_success = False
            fallback_error = fallback_call["error"]

        fallback_attempts.append({
            "fallback_action": fallback_action,
            "result": fallback_result,
            "error": fallback_error,
            "success": fallback_success,
        })

        if fallback_success:
            emit_event(
                "recovery.fallback_success",
                {
                    "action_name": action_name,
                    "fallback_action": fallback_action,
                    "primary_result": str(primary_result),
                    "fallback_result": str(fallback_result),
                    "retries": retries,
                },
                source="recovery",
                level="warning",
            )

            add_audit_entry(
                "recovery",
                action_name,
                "fallback_success",
                f"primary failed; fallback {fallback_action} succeeded",
                {
                    "retries": retries,
                    "primary_result": primary_result,
                    "fallback_result": fallback_result,
                    "fallback_action": fallback_action,
                    "attempt_count": len(attempts),
                },
            )

            return {
                "success": True,
                "action": action_name,
                "result": fallback_result,
                "primary_result": primary_result,
                "recovery_used": True,
                "retries": retries,
                "attempt_count": len(attempts),
                "fallback_action": fallback_action,
                "fallback_attempts": fallback_attempts,
                "attempts": attempts,
                "failure_reason": None,
                "final_stage": "fallback",
            }

    failure_reason = "primary action failed and all fallbacks failed or unavailable"

    emit_event(
        "recovery.failed",
        {
            "action_name": action_name,
            "retries": retries,
            "primary_result": str(primary_result),
            "attempt_count": len(attempts),
            "fallback_attempts": fallback_attempts,
        },
        source="recovery",
        level="error",
    )

    add_audit_entry(
        "recovery",
        action_name,
        "failed",
        failure_reason,
        {
            "retries": retries,
            "primary_result": primary_result,
            "attempt_count": len(attempts),
            "fallback_attempts": fallback_attempts,
        },
    )

    return {
        "success": False,
        "action": action_name,
        "result": primary_result,
        "primary_result": primary_result,
        "recovery_used": retries > 0 or len(fallback_attempts) > 0,
        "retries": retries,
        "attempt_count": len(attempts),
        "fallback_action": None,
        "fallback_attempts": fallback_attempts,
        "attempts": attempts,
        "failure_reason": failure_reason,
        "final_stage": "failed",
    }


def recovery_summary() -> Dict[str, Any]:
    cfg = load_recovery_config()
    return {
        "enabled": cfg.get("enabled", True),
        "max_retries": cfg.get("max_retries", 1),
        "fallbacks": cfg.get("fallbacks", {}),
        "meta": cfg.get("meta", {}),
    }