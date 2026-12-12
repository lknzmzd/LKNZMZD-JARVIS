import json
import os
import time
import uuid
from typing import Any, Dict, List, Optional

DATA_DIR = "data"
SECURITY_FILE = os.path.join(DATA_DIR, "security.json")

VALID_SECURITY_MODES = {
    "off",
    "armed_home",
    "armed_away",
    "armed_night",
}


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


def _default_security_config():
    return {
        "enabled": False,
        "armed_mode": "off",
        "quiet_hours": {
            "enabled": True,
            "start_hour": 23,
            "end_hour": 6,
        },
        "alerts": [],
        "rules": {
            "unknown_person_detected": True,
            "unauthorized_access_attempt": True,
            "door_unlock_during_quiet_hours": True,
            "repeated_failed_access": True,
        },
        "meta": {
            "updated_at": None,
            "updated_at_iso": None,
        },
    }


def _normalize_hour(value: Any, default: int) -> int:
    try:
        hour = int(value)
        if 0 <= hour <= 23:
            return hour
    except (TypeError, ValueError):
        pass
    return default


def _normalize_security_config(data: Dict[str, Any]) -> Dict[str, Any]:
    default = _default_security_config()

    if not isinstance(data, dict):
        return default

    data.setdefault("enabled", default["enabled"])
    data.setdefault("armed_mode", default["armed_mode"])
    data.setdefault("quiet_hours", {})
    data.setdefault("alerts", [])
    data.setdefault("rules", {})
    data.setdefault("meta", {
        "updated_at": None,
        "updated_at_iso": None,
    })

    if data["armed_mode"] not in VALID_SECURITY_MODES:
        data["armed_mode"] = default["armed_mode"]

    if not isinstance(data["quiet_hours"], dict):
        data["quiet_hours"] = {}

    quiet_hours = data["quiet_hours"]
    quiet_hours.setdefault("enabled", True)
    quiet_hours["start_hour"] = _normalize_hour(quiet_hours.get("start_hour", 23), 23)
    quiet_hours["end_hour"] = _normalize_hour(quiet_hours.get("end_hour", 6), 6)

    if not isinstance(data["alerts"], list):
        data["alerts"] = []

    if not isinstance(data["rules"], dict):
        data["rules"] = {}

    for rule_name, default_value in default["rules"].items():
        data["rules"].setdefault(rule_name, default_value)

    return data


def _touch_security_config(data: Dict[str, Any]):
    meta = data.setdefault("meta", {})
    meta["updated_at"] = _now_ts()
    meta["updated_at_iso"] = _now_iso()


def load_security_config() -> Dict[str, Any]:
    data = _load_json(SECURITY_FILE, _default_security_config())
    return _normalize_security_config(data)


def save_security_config(data: Dict[str, Any]):
    normalized = _normalize_security_config(data)
    _touch_security_config(normalized)
    _save_json(SECURITY_FILE, normalized)


def security_status() -> Dict[str, Any]:
    return load_security_config()


def enable_security(mode: str = "armed_home") -> str:
    mode = str(mode).strip()

    if mode not in VALID_SECURITY_MODES or mode == "off":
        mode = "armed_home"

    data = load_security_config()
    data["enabled"] = True
    data["armed_mode"] = mode
    save_security_config(data)

    return f"Security enabled in {mode} mode."


def disable_security() -> str:
    data = load_security_config()
    data["enabled"] = False
    data["armed_mode"] = "off"
    save_security_config(data)
    return "Security disabled."


def set_security_mode(mode: str) -> str:
    mode = str(mode).strip()

    if mode not in VALID_SECURITY_MODES:
        return f"Invalid security mode: {mode}"

    if mode == "off":
        return disable_security()

    return enable_security(mode)


def is_security_enabled() -> bool:
    return bool(load_security_config().get("enabled", False))


def current_security_mode() -> str:
    return str(load_security_config().get("armed_mode", "off"))


def security_rule_enabled(rule_name: str, default: bool = False) -> bool:
    data = load_security_config()
    return bool(data.get("rules", {}).get(rule_name, default))


def set_security_rule(rule_name: str, enabled: bool) -> bool:
    if not rule_name:
        return False

    data = load_security_config()
    data.setdefault("rules", {})[rule_name] = bool(enabled)
    save_security_config(data)
    return True


def get_quiet_hours() -> Dict[str, Any]:
    data = load_security_config()
    quiet = data.get("quiet_hours", {})
    return {
        "enabled": bool(quiet.get("enabled", False)),
        "start_hour": _normalize_hour(quiet.get("start_hour", 23), 23),
        "end_hour": _normalize_hour(quiet.get("end_hour", 6), 6),
    }


def set_quiet_hours(enabled: bool, start_hour: int, end_hour: int) -> Dict[str, Any]:
    data = load_security_config()
    data["quiet_hours"] = {
        "enabled": bool(enabled),
        "start_hour": _normalize_hour(start_hour, 23),
        "end_hour": _normalize_hour(end_hour, 6),
    }
    save_security_config(data)
    return data["quiet_hours"]


def is_quiet_hours_now() -> bool:
    quiet = get_quiet_hours()

    if not quiet.get("enabled", False):
        return False

    start_hour = int(quiet.get("start_hour", 23))
    end_hour = int(quiet.get("end_hour", 6))
    current_hour = time.localtime().tm_hour

    if start_hour < end_hour:
        return start_hour <= current_hour < end_hour

    return current_hour >= start_hour or current_hour < end_hour


def add_security_alert(
    alert_type: str,
    severity: str = "warning",
    message: str = "",
    payload: Optional[Dict[str, Any]] = None,
):
    data = load_security_config()
    alerts: List[Dict[str, Any]] = data.setdefault("alerts", [])

    entry = {
        "alert_id": str(uuid.uuid4()),
        "timestamp": _now_ts(),
        "timestamp_iso": _now_iso(),
        "type": str(alert_type).strip(),
        "severity": str(severity).strip() or "warning",
        "message": str(message).strip(),
        "payload": payload or {},
        "cleared": False,
        "cleared_at": None,
        "cleared_at_iso": None,
    }

    alerts.append(entry)
    data["alerts"] = alerts[-200:]
    save_security_config(data)
    return entry


def get_security_alerts(
    limit: int = 20,
    severity: Optional[str] = None,
    alert_type: Optional[str] = None,
    include_cleared: bool = True,
):
    data = load_security_config()
    alerts = data.get("alerts", [])

    results = []

    for alert in alerts:
        if not include_cleared and alert.get("cleared", False):
            continue
        if severity and alert.get("severity") != severity:
            continue
        if alert_type and alert.get("type") != alert_type:
            continue
        results.append(alert)

    return results[-max(1, int(limit)):]


def get_last_security_alert(
    severity: Optional[str] = None,
    alert_type: Optional[str] = None,
    include_cleared: bool = True,
):
    alerts = get_security_alerts(
        limit=200,
        severity=severity,
        alert_type=alert_type,
        include_cleared=include_cleared,
    )

    if not alerts:
        return None

    return alerts[-1]


def clear_security_alerts() -> str:
    data = load_security_config()
    data["alerts"] = []
    save_security_config(data)
    return "Security alerts cleared."


def mark_alert_cleared(alert_id: str) -> bool:
    alert_id = str(alert_id).strip()
    if not alert_id:
        return False

    data = load_security_config()
    alerts = data.get("alerts", [])

    for alert in alerts:
        if alert.get("alert_id") == alert_id:
            alert["cleared"] = True
            alert["cleared_at"] = _now_ts()
            alert["cleared_at_iso"] = _now_iso()
            save_security_config(data)
            return True

    return False


def count_recent_failed_access(hours: float = 24.0) -> int:
    from events import read_events

    try:
        hours = float(hours)
    except (TypeError, ValueError):
        hours = 24.0

    since_ts = _now_ts() - (hours * 3600)
    count = 0

    for event in read_events(limit=2000):
        ts = float(event.get("timestamp", 0) or 0)
        if ts < since_ts:
            continue
        if event.get("type") in {"door.unlock_denied", "person.access_denied"}:
            count += 1

    return count


def security_summary() -> Dict[str, Any]:
    data = load_security_config()

    active_alerts = [
        alert for alert in data.get("alerts", [])
        if not alert.get("cleared", False)
    ]

    return {
        "enabled": bool(data.get("enabled", False)),
        "armed_mode": str(data.get("armed_mode", "off")),
        "quiet_hours_now": is_quiet_hours_now(),
        "quiet_hours": get_quiet_hours(),
        "rules": dict(data.get("rules", {})),
        "active_alert_count": len(active_alerts),
        "recent_failed_access_24h": count_recent_failed_access(24.0),
        "meta": dict(data.get("meta", {})),
    }