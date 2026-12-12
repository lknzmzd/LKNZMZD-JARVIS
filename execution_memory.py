from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from json_store import append_jsonl, now_iso, now_ts, read_jsonl_tail

EXECUTION_LOG = "execution_history.jsonl"


def record_execution(record: Dict[str, Any]) -> Dict[str, Any]:
    payload = dict(record or {})
    payload.setdefault("execution_id", str(uuid.uuid4()))
    payload.setdefault("timestamp", now_ts())
    payload.setdefault("timestamp_iso", now_iso())
    append_jsonl(EXECUTION_LOG, payload)
    return payload


def recent_executions(limit: int = 25) -> List[Dict[str, Any]]:
    return read_jsonl_tail(EXECUTION_LOG, limit=max(1, int(limit or 25)))


def last_execution(command_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    items = recent_executions(limit=250)
    if not items:
        return None
    if not command_id:
        return items[-1]
    for item in reversed(items):
        if item.get("command_id") == command_id or item.get("execution_id") == command_id:
            return item
    return None


def execution_summary(limit: int = 100) -> Dict[str, Any]:
    items = recent_executions(limit=limit)
    counts: Dict[str, int] = {}
    blocked = 0
    failed = 0
    for item in items:
        status = str(item.get("status", "unknown"))
        counts[status] = counts.get(status, 0) + 1
        if status == "blocked":
            blocked += 1
        if status in {"failed", "error"}:
            failed += 1
    return {
        "total_sampled": len(items),
        "counts": counts,
        "blocked": blocked,
        "failed": failed,
        "recent": items[-10:],
    }
