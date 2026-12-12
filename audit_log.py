import json
import os
import time
import uuid
from typing import Dict, Any, List, Optional

DATA_DIR = "data"
AUDIT_FILE = os.path.join(DATA_DIR, "audit_log.jsonl")


def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def _now_ts() -> float:
    return time.time()


def _now_iso() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


def _safe_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def add_audit_entry(
    category: str,
    action: str,
    result: str,
    explanation: str,
    context: Optional[Dict[str, Any]] = None,
    command_id: Optional[str] = None,
    session_id: Optional[str] = None,
    severity: str = "info",
):
    _ensure_data_dir()

    context = context or {}

    entry = {
        "audit_id": str(uuid.uuid4()),
        "timestamp": _now_ts(),
        "timestamp_iso": _now_iso(),
        "category": str(category).strip(),
        "action": str(action).strip(),
        "result": str(result).strip(),
        "severity": str(severity).strip() or "info",
        "explanation": str(explanation).strip(),
        "command_id": command_id or context.get("command_id"),
        "session_id": session_id or context.get("session_id"),
        "context": context,
    }

    with open(AUDIT_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    return entry


def read_audit_entries(limit: int = 100) -> List[Dict[str, Any]]:
    limit = max(1, _safe_int(limit, 100))

    if not os.path.exists(AUDIT_FILE):
        return []

    with open(AUDIT_FILE, "r", encoding="utf-8") as f:
        lines = f.readlines()

    lines = lines[-limit:]
    items: List[Dict[str, Any]] = []

    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
            if isinstance(item, dict):
                items.append(item)
        except Exception:
            continue

    return items


def find_audit_entries(
    category: Optional[str] = None,
    action: Optional[str] = None,
    result: Optional[str] = None,
    severity: Optional[str] = None,
    command_id: Optional[str] = None,
    session_id: Optional[str] = None,
    limit: int = 100,
    search_limit: int = 2000,
) -> List[Dict[str, Any]]:
    limit = max(1, _safe_int(limit, 100))
    search_limit = max(limit, _safe_int(search_limit, 2000))

    items = read_audit_entries(limit=search_limit)
    results: List[Dict[str, Any]] = []

    for item in items:
        if category and item.get("category") != category:
            continue
        if action and item.get("action") != action:
            continue
        if result and item.get("result") != result:
            continue
        if severity and item.get("severity") != severity:
            continue
        if command_id and item.get("command_id") != command_id:
            continue
        if session_id and item.get("session_id") != session_id:
            continue
        results.append(item)

    return results[-limit:]


def get_last_audit_entry(
    category: Optional[str] = None,
    action: Optional[str] = None,
    result: Optional[str] = None,
    severity: Optional[str] = None,
    command_id: Optional[str] = None,
    session_id: Optional[str] = None,
):
    items = read_audit_entries(limit=2000)

    for item in reversed(items):
        if category and item.get("category") != category:
            continue
        if action and item.get("action") != action:
            continue
        if result and item.get("result") != result:
            continue
        if severity and item.get("severity") != severity:
            continue
        if command_id and item.get("command_id") != command_id:
            continue
        if session_id and item.get("session_id") != session_id:
            continue
        return item

    return None


def count_audit_entries(
    category: Optional[str] = None,
    action: Optional[str] = None,
    result: Optional[str] = None,
    severity: Optional[str] = None,
    command_id: Optional[str] = None,
    session_id: Optional[str] = None,
    search_limit: int = 5000,
) -> int:
    items = find_audit_entries(
        category=category,
        action=action,
        result=result,
        severity=severity,
        command_id=command_id,
        session_id=session_id,
        limit=search_limit,
        search_limit=search_limit,
    )
    return len(items)


def get_last_blocked_action():
    return get_last_audit_entry(result="blocked")


def get_last_failed_action():
    return get_last_audit_entry(result="failed")


def clear_audit_log() -> str:
    _ensure_data_dir()
    with open(AUDIT_FILE, "w", encoding="utf-8") as f:
        f.write("")
    return "Audit log cleared."


def trim_audit_log(max_entries: int = 5000) -> str:
    max_entries = max(1, _safe_int(max_entries, 5000))

    if not os.path.exists(AUDIT_FILE):
        return "No audit log found."

    with open(AUDIT_FILE, "r", encoding="utf-8") as f:
        lines = f.readlines()

    trimmed = lines[-max_entries:]

    with open(AUDIT_FILE, "w", encoding="utf-8") as f:
        f.writelines(trimmed)

    return f"Trimmed audit log to {len(trimmed)} entries."


def audit_summary() -> Dict[str, Any]:
    recent = read_audit_entries(limit=200)

    return {
        "total_recent_entries": len(recent),
        "blocked_recent": len([x for x in recent if x.get("result") == "blocked"]),
        "failed_recent": len([x for x in recent if x.get("result") == "failed"]),
        "warning_recent": len([x for x in recent if x.get("severity") == "warning"]),
        "error_recent": len([x for x in recent if x.get("severity") == "error"]),
        "last_entry": recent[-1] if recent else None,
        "last_blocked": get_last_blocked_action(),
        "last_failed": get_last_failed_action(),
    }