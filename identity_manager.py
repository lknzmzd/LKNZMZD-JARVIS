import json
import os
import time
from typing import Dict, Any, Optional, List

DATA_DIR = "data"
IDENTITIES_FILE = os.path.join(DATA_DIR, "identities.json")

VALID_ROLES = {
    "owner",
    "admin",
    "resident",
    "guest",
    "temporary_visitor",
    "inactive",
    "unknown",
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


def _default_identities():
    return {
        "users": {},
        "meta": {
            "updated_at": None,
            "updated_at_iso": None,
        },
    }


def _touch_identities(data: Dict[str, Any]):
    meta = data.setdefault("meta", {})
    meta["updated_at"] = _now_ts()
    meta["updated_at_iso"] = _now_iso()


def _normalize_role(role: Optional[str]) -> str:
    value = str(role).strip().lower() if role is not None else "unknown"
    if value not in VALID_ROLES:
        return "unknown"
    return value


def _normalize_identity_record(name_key: str, user: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(user, dict):
        user = {}

    display_name = str(user.get("name", name_key)).strip() or name_key

    normalized = {
        "name": display_name,
        "role": _normalize_role(user.get("role", "unknown")),
        "active": bool(user.get("active", True)),
        "notes": str(user.get("notes", "")).strip(),
        "created_at": user.get("created_at"),
        "created_at_iso": user.get("created_at_iso"),
        "updated_at": user.get("updated_at"),
        "updated_at_iso": user.get("updated_at_iso"),
    }

    return normalized


def load_identities() -> Dict[str, Any]:
    data = _load_json(IDENTITIES_FILE, _default_identities())

    data.setdefault("users", {})
    data.setdefault("meta", {
        "updated_at": None,
        "updated_at_iso": None,
    })

    if not isinstance(data["users"], dict):
        data["users"] = {}

    normalized_users = {}
    for key, user in data["users"].items():
        normalized_key = normalize_identity_name(str(key))
        if not normalized_key:
            continue
        normalized_users[normalized_key] = _normalize_identity_record(normalized_key, user)

    data["users"] = normalized_users
    return data


def save_identities(data: Dict[str, Any]):
    data.setdefault("users", {})
    if not isinstance(data["users"], dict):
        data["users"] = {}

    normalized_users = {}
    for key, user in data["users"].items():
        normalized_key = normalize_identity_name(str(key))
        if not normalized_key:
            continue
        normalized_users[normalized_key] = _normalize_identity_record(normalized_key, user)

    data["users"] = normalized_users
    _touch_identities(data)
    _save_json(IDENTITIES_FILE, data)


def normalize_identity_name(name: str) -> str:
    return str(name).strip().lower()


def identity_exists(name: str) -> bool:
    key = normalize_identity_name(name)
    if not key:
        return False

    data = load_identities()
    return key in data.get("users", {})


def list_identities(include_inactive: bool = True) -> List[Dict[str, Any]]:
    data = load_identities()
    users = list(data.get("users", {}).values())

    if include_inactive:
        return users

    return [user for user in users if user.get("active", True)]


def list_identity_names(include_inactive: bool = True) -> List[str]:
    users = list_identities(include_inactive=include_inactive)
    return [str(user.get("name", "")) for user in users if user.get("name")]


def get_identity(name: str) -> Optional[Dict[str, Any]]:
    key = normalize_identity_name(name)
    if not key:
        return None

    data = load_identities()
    user = data.get("users", {}).get(key)
    if not user:
        return None

    return dict(user)


def get_identity_role(name: str) -> str:
    user = get_identity(name)
    if not user:
        return "unknown"
    if not user.get("active", True):
        return "inactive"
    return _normalize_role(user.get("role", "unknown"))


def add_identity(name: str, role: str, notes: str = "") -> Dict[str, Any]:
    data = load_identities()
    key = normalize_identity_name(name)

    if not key:
        return {
            "name": "",
            "role": "unknown",
            "active": False,
            "notes": "",
            "created_at": None,
            "created_at_iso": None,
            "updated_at": None,
            "updated_at_iso": None,
        }

    now_ts = _now_ts()
    now_iso = _now_iso()
    existing = data.setdefault("users", {}).get(key, {})

    user = {
        "name": str(name).strip(),
        "role": _normalize_role(role),
        "active": True,
        "notes": str(notes).strip(),
        "created_at": existing.get("created_at", now_ts),
        "created_at_iso": existing.get("created_at_iso", now_iso),
        "updated_at": now_ts,
        "updated_at_iso": now_iso,
    }

    data["users"][key] = user
    save_identities(data)
    return user


def update_identity(
    name: str,
    role: Optional[str] = None,
    notes: Optional[str] = None,
    active: Optional[bool] = None,
) -> Optional[Dict[str, Any]]:
    data = load_identities()
    key = normalize_identity_name(name)

    if key not in data.get("users", {}):
        return None

    user = data["users"][key]

    if role is not None:
        user["role"] = _normalize_role(role)

    if notes is not None:
        user["notes"] = str(notes).strip()

    if active is not None:
        user["active"] = bool(active)

    user["updated_at"] = _now_ts()
    user["updated_at_iso"] = _now_iso()

    save_identities(data)
    return dict(user)


def deactivate_identity(name: str) -> bool:
    updated = update_identity(name, active=False)
    return updated is not None


def activate_identity(name: str) -> bool:
    updated = update_identity(name, active=True)
    return updated is not None


def remove_identity(name: str) -> bool:
    data = load_identities()
    key = normalize_identity_name(name)

    if key not in data.get("users", {}):
        return False

    del data["users"][key]
    save_identities(data)
    return True


def set_identity_role(name: str, role: str) -> bool:
    updated = update_identity(name, role=role)
    return updated is not None


def set_identity_notes(name: str, notes: str) -> bool:
    updated = update_identity(name, notes=notes)
    return updated is not None


def identity_summary() -> Dict[str, Any]:
    users = list_identities(include_inactive=True)

    active_count = len([u for u in users if u.get("active", True)])
    inactive_count = len(users) - active_count

    role_counts: Dict[str, int] = {}
    for user in users:
        role = _normalize_role(user.get("role", "unknown"))
        role_counts[role] = role_counts.get(role, 0) + 1

    data = load_identities()

    return {
        "total_identities": len(users),
        "active_identities": active_count,
        "inactive_identities": inactive_count,
        "role_counts": role_counts,
        "meta": data.get("meta", {}),
    }