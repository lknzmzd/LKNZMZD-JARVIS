import json
import os
import time
import uuid
from typing import Dict, Any, Optional, List

from identity_manager import get_identity, get_identity_role

DATA_DIR = "data"
SESSIONS_FILE = os.path.join(DATA_DIR, "user_sessions.json")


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


def _default_sessions():
    return {
        "active_user": None,
        "last_operator": None,
        "last_session_id": None,
        "sessions": {},
        "meta": {
            "updated_at": None,
            "updated_at_iso": None,
        },
    }


def _touch_sessions(data: Dict[str, Any]):
    meta = data.setdefault("meta", {})
    meta["updated_at"] = _now_ts()
    meta["updated_at_iso"] = _now_iso()


def normalize_name(name: str) -> str:
    return str(name).strip().lower()


def _normalize_session_record(key: str, session: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(session, dict):
        session = {}

    name = str(session.get("name", key)).strip() or key
    role = str(session.get("role", "unknown")).strip().lower() or "unknown"

    normalized = {
        "session_id": session.get("session_id") or str(uuid.uuid4()),
        "name": name,
        "role": role,
        "present": bool(session.get("present", False)),
        "active": bool(session.get("active", session.get("present", False))),
        "session_started_at": session.get("session_started_at"),
        "session_started_iso": session.get("session_started_iso"),
        "last_seen_at": session.get("last_seen_at"),
        "last_seen_iso": session.get("last_seen_iso"),
        "ended_at": session.get("ended_at"),
        "ended_at_iso": session.get("ended_at_iso"),
        "ended_by": session.get("ended_by"),
        "source": session.get("source", "unknown"),
        "touch_count": int(session.get("touch_count", 0) or 0),
    }

    return normalized


def load_sessions() -> Dict[str, Any]:
    data = _load_json(SESSIONS_FILE, _default_sessions())

    data.setdefault("active_user", None)
    data.setdefault("last_operator", None)
    data.setdefault("last_session_id", None)
    data.setdefault("sessions", {})
    data.setdefault("meta", {
        "updated_at": None,
        "updated_at_iso": None,
    })

    if not isinstance(data["sessions"], dict):
        data["sessions"] = {}

    normalized_sessions = {}
    for key, session in data["sessions"].items():
        normalized_key = normalize_name(str(key))
        if not normalized_key:
            continue
        normalized_sessions[normalized_key] = _normalize_session_record(normalized_key, session)

    data["sessions"] = normalized_sessions
    return data


def save_sessions(data: Dict[str, Any]):
    data.setdefault("sessions", {})
    if not isinstance(data["sessions"], dict):
        data["sessions"] = {}

    normalized_sessions = {}
    for key, session in data["sessions"].items():
        normalized_key = normalize_name(str(key))
        if not normalized_key:
            continue
        normalized_sessions[normalized_key] = _normalize_session_record(normalized_key, session)

    data["sessions"] = normalized_sessions
    _touch_sessions(data)
    _save_json(SESSIONS_FILE, data)


def list_sessions(include_inactive: bool = True) -> List[Dict[str, Any]]:
    data = load_sessions()
    sessions = list(data.get("sessions", {}).values())

    if include_inactive:
        return sessions

    return [s for s in sessions if s.get("present", False)]


def start_user_session(name: str, source: str = "manual") -> Dict[str, Any]:
    key = normalize_name(name)
    if not key:
        return {
            "session_id": None,
            "name": "",
            "role": "unknown",
            "present": False,
            "active": False,
            "session_started_at": None,
            "session_started_iso": None,
            "last_seen_at": None,
            "last_seen_iso": None,
            "ended_at": None,
            "ended_at_iso": None,
            "ended_by": None,
            "source": source,
            "touch_count": 0,
        }

    user = get_identity(name)
    role = get_identity_role(name)

    data = load_sessions()
    sessions = data.setdefault("sessions", {})
    existing = sessions.get(key, {})

    now_ts = _now_ts()
    now_iso = _now_iso()

    session = {
        "session_id": existing.get("session_id") or str(uuid.uuid4()),
        "name": user["name"] if user else str(name).strip(),
        "role": role,
        "present": True,
        "active": True,
        "session_started_at": existing.get("session_started_at") or now_ts,
        "session_started_iso": existing.get("session_started_iso") or now_iso,
        "last_seen_at": now_ts,
        "last_seen_iso": now_iso,
        "ended_at": None,
        "ended_at_iso": None,
        "ended_by": None,
        "source": source,
        "touch_count": int(existing.get("touch_count", 0) or 0) + 1,
    }

    sessions[key] = session
    data["active_user"] = session["name"]
    data["last_operator"] = session["name"]
    data["last_session_id"] = session["session_id"]

    save_sessions(data)
    return session


def touch_user_session(name: str, source: str = "activity") -> Optional[Dict[str, Any]]:
    key = normalize_name(name)
    if not key:
        return None

    data = load_sessions()
    sessions = data.setdefault("sessions", {})

    if key not in sessions:
        return start_user_session(name, source=source)

    session = sessions[key]
    session["present"] = True
    session["active"] = True
    session["last_seen_at"] = _now_ts()
    session["last_seen_iso"] = _now_iso()
    session["ended_at"] = None
    session["ended_at_iso"] = None
    session["ended_by"] = None
    session["source"] = source
    session["touch_count"] = int(session.get("touch_count", 0) or 0) + 1

    sessions[key] = session
    data["active_user"] = session["name"]
    data["last_operator"] = session["name"]
    data["last_session_id"] = session.get("session_id")

    save_sessions(data)
    return session


def end_user_session(name: str, source: str = "manual_exit") -> bool:
    key = normalize_name(name)
    if not key:
        return False

    data = load_sessions()
    sessions = data.setdefault("sessions", {})

    if key not in sessions:
        return False

    sessions[key]["present"] = False
    sessions[key]["active"] = False
    sessions[key]["last_seen_at"] = _now_ts()
    sessions[key]["last_seen_iso"] = _now_iso()
    sessions[key]["ended_at"] = _now_ts()
    sessions[key]["ended_at_iso"] = _now_iso()
    sessions[key]["ended_by"] = source

    active_user = data.get("active_user")
    if active_user and normalize_name(active_user) == key:
        data["active_user"] = None

    save_sessions(data)
    return True


def end_all_present_sessions(source: str = "system_reset") -> int:
    data = load_sessions()
    sessions = data.setdefault("sessions", {})
    changed = 0

    for key, session in sessions.items():
        if session.get("present", False):
            session["present"] = False
            session["active"] = False
            session["last_seen_at"] = _now_ts()
            session["last_seen_iso"] = _now_iso()
            session["ended_at"] = _now_ts()
            session["ended_at_iso"] = _now_iso()
            session["ended_by"] = source
            changed += 1

    data["active_user"] = None
    save_sessions(data)
    return changed


def set_active_user(name: str) -> bool:
    key = normalize_name(name)
    if not key:
        return False

    data = load_sessions()
    sessions = data.setdefault("sessions", {})

    if key not in sessions:
        return False

    if not sessions[key].get("present", False):
        return False

    for session_key, session in sessions.items():
        session["active"] = session_key == key and session.get("present", False)

    data["active_user"] = sessions[key]["name"]
    data["last_operator"] = sessions[key]["name"]
    data["last_session_id"] = sessions[key].get("session_id")

    save_sessions(data)
    return True


def get_active_user() -> Optional[str]:
    return load_sessions().get("active_user")


def get_last_operator() -> Optional[str]:
    return load_sessions().get("last_operator")


def get_last_session_id() -> Optional[str]:
    return load_sessions().get("last_session_id")


def get_present_users() -> List[Dict[str, Any]]:
    data = load_sessions()
    sessions = data.get("sessions", {})
    return [s for s in sessions.values() if s.get("present", False)]


def get_user_session(name: str) -> Optional[Dict[str, Any]]:
    key = normalize_name(name)
    if not key:
        return None

    data = load_sessions()
    session = data.get("sessions", {}).get(key)
    return dict(session) if session else None


def session_exists(name: str) -> bool:
    return get_user_session(name) is not None


def clear_sessions() -> str:
    save_sessions(_default_sessions())
    return "Sessions cleared."


def clear_stale_sessions(max_age_hours: float = 24.0) -> int:
    try:
        max_age_hours = float(max_age_hours)
    except (TypeError, ValueError):
        max_age_hours = 24.0

    cutoff = _now_ts() - (max_age_hours * 3600)

    data = load_sessions()
    sessions = data.setdefault("sessions", {})
    removed = []

    for key, session in sessions.items():
        last_seen_at = session.get("last_seen_at")
        if session.get("present", False):
            continue
        if last_seen_at is None:
            removed.append(key)
            continue
        try:
            if float(last_seen_at) < cutoff:
                removed.append(key)
        except (TypeError, ValueError):
            removed.append(key)

    for key in removed:
        del sessions[key]

    if removed:
        save_sessions(data)

    return len(removed)


def session_summary() -> Dict[str, Any]:
    data = load_sessions()
    present = get_present_users()
    sessions = list_sessions(include_inactive=True)

    return {
        "active_user": data.get("active_user"),
        "last_operator": data.get("last_operator"),
        "last_session_id": data.get("last_session_id"),
        "present_count": len(present),
        "session_count": len(sessions),
        "present_users": [u.get("name") for u in present],
        "meta": data.get("meta", {}),
    }