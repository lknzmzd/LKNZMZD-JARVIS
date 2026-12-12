from __future__ import annotations

import json
import os
import time
import uuid
from typing import Any, Dict, List, Optional

from events import emit_event

DATA_DIR = "data"
APPROVALS_FILE = os.path.join(DATA_DIR, "approvals.json")


def _ensure_data_dir() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)


def _now_ts() -> float:
    return time.time()


def _now_iso() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


def _default() -> Dict[str, Any]:
    return {"items": [], "meta": {"updated_at": None, "updated_at_iso": None}}


def _load() -> Dict[str, Any]:
    if not os.path.exists(APPROVALS_FILE):
        return _default()
    try:
        with open(APPROVALS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else _default()
    except Exception:
        return _default()


def _save(data: Dict[str, Any]) -> None:
    _ensure_data_dir()
    data.setdefault("meta", {})
    data["meta"]["updated_at"] = _now_ts()
    data["meta"]["updated_at_iso"] = _now_iso()
    tmp = APPROVALS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, APPROVALS_FILE)


def list_approvals(status: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
    items = _load().get("items", [])
    if status:
        items = [x for x in items if x.get("status") == status]
    return items[-max(1, int(limit)):]


def get_approval(approval_id: str) -> Optional[Dict[str, Any]]:
    for item in _load().get("items", []):
        if item.get("approval_id") == approval_id:
            return item
    return None


def request_approval(action: str, args: Optional[Dict[str, Any]] = None, requester: Optional[str] = None, requester_role: Optional[str] = None, reason: str = "") -> Dict[str, Any]:
    item = {
        "approval_id": str(uuid.uuid4()),
        "action": str(action).strip(),
        "args": args or {},
        "status": "pending",
        "requester": requester,
        "requester_role": requester_role,
        "reason": reason,
        "created_at": _now_ts(),
        "created_at_iso": _now_iso(),
        "approved_at": None,
        "approved_at_iso": None,
        "approved_by": None,
        "approval_token": None,
        "decision_note": "",
    }
    data = _load()
    data.setdefault("items", []).append(item)
    _save(data)
    emit_event("approval.requested", {"approval_id": item["approval_id"], "action": item["action"], "requester": requester}, source="dashboard", level="warning")
    return item


def approve_request(approval_id: str, approver: str, note: str = "") -> Optional[Dict[str, Any]]:
    data = _load()
    for item in data.get("items", []):
        if item.get("approval_id") != approval_id:
            continue
        if item.get("status") != "pending":
            return item
        item["status"] = "approved"
        item["approved_at"] = _now_ts()
        item["approved_at_iso"] = _now_iso()
        item["approved_by"] = approver
        item["decision_note"] = note
        item["approval_token"] = str(uuid.uuid4())
        _save(data)
        emit_event("approval.approved", {"approval_id": approval_id, "action": item.get("action"), "approved_by": approver}, source="dashboard")
        return item
    return None


def reject_request(approval_id: str, approver: str, note: str = "") -> Optional[Dict[str, Any]]:
    data = _load()
    for item in data.get("items", []):
        if item.get("approval_id") != approval_id:
            continue
        if item.get("status") != "pending":
            return item
        item["status"] = "rejected"
        item["approved_at"] = _now_ts()
        item["approved_at_iso"] = _now_iso()
        item["approved_by"] = approver
        item["decision_note"] = note
        _save(data)
        emit_event("approval.rejected", {"approval_id": approval_id, "action": item.get("action"), "approved_by": approver}, source="dashboard", level="warning")
        return item
    return None


def consume_approval(approval_id: str, approval_token: str) -> Optional[Dict[str, Any]]:
    data = _load()
    for item in data.get("items", []):
        if item.get("approval_id") != approval_id:
            continue
        if item.get("status") != "approved":
            return None
        if str(item.get("approval_token") or "") != str(approval_token or ""):
            return None
        item["status"] = "consumed"
        _save(data)
        emit_event("approval.consumed", {"approval_id": approval_id, "action": item.get("action")}, source="dashboard")
        return item
    return None


def approval_summary() -> Dict[str, Any]:
    items = _load().get("items", [])
    counts: Dict[str, int] = {}
    for item in items:
        status = str(item.get("status", "unknown"))
        counts[status] = counts.get(status, 0) + 1
    return {"counts": counts, "recent": items[-10:]}
