"""Read-only legacy job history. Execution quarantined pending authorization redesign."""
import json
import os
from collections import Counter

DATA_DIR = "data"
JOBS_FILE = os.path.join(DATA_DIR, "jobs.json")
MAX_HISTORY_BYTES = 16 * 1024 * 1024
NOTICE = "Legacy job execution disabled; no queued action was executed. Manual review required."


class QueueUnavailable(RuntimeError):
    pass


class JobHistoryUnavailable(RuntimeError):
    pass


def _load_jobs():
    # Never reset or rewrite a malformed archive. Missing file is a valid empty history.
    try:
        with open(JOBS_FILE, "rb") as source:
            raw = source.read(MAX_HISTORY_BYTES + 1)
    except FileNotFoundError:
        return []
    except OSError:
        raise JobHistoryUnavailable("Legacy job history unavailable.") from None
    if len(raw) > MAX_HISTORY_BYTES:
        raise JobHistoryUnavailable("Legacy job history exceeds review limit.")
    try:
        data = json.loads(raw)
    except (ValueError, UnicodeError, RecursionError):
        raise JobHistoryUnavailable("Legacy job history is invalid; original retained.") from None
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
        raise JobHistoryUnavailable("Legacy job history is invalid; original retained.")
    ids = set()
    for row in data["jobs"]:
        if not isinstance(row, dict):
            raise JobHistoryUnavailable("Legacy job history contains invalid records.")
        identifier = row.get("job_id")
        if not isinstance(identifier, str) or not identifier or identifier in ids:
            raise JobHistoryUnavailable("Legacy job history contains invalid identifiers.")
        ids.add(identifier)
    return data["jobs"]


def _view(row):
    # Return only display metadata; legacy args/results/errors may contain private data.
    stored = row.get("status")
    if stored == "queued":
        state = "quarantined"
    elif stored == "running":
        state = "outcome_unknown"
    elif stored in ("completed", "failed", "cancelled"):
        state = stored
    else:
        state = "unknown"
    return {
        "job_id": row["job_id"],
        "id": row["job_id"],  # compatibility with older dashboard renderer
        "action": row.get("action") if isinstance(row.get("action"), str) else "unknown",
        "status": state,
        "created_at_iso": row.get("created_at_iso") if isinstance(row.get("created_at_iso"), str) else None,
    }


def list_jobs(limit=100):
    bounded = max(1, min(500, int(limit)))
    return [_view(row) for row in _load_jobs()[-bounded:]]


def get_job(job_id):
    return next((_view(row) for row in _load_jobs() if row["job_id"] == job_id), None)


def job_summary():
    try:
        rows = [_view(row) for row in _load_jobs()]
    except JobHistoryUnavailable:
        return {"counts": {}, "worker_running": False, "execution_enabled": False,
                "history_available": False, "recent": [], "notice": NOTICE}
    return {"counts": dict(Counter(row["status"] for row in rows)), "worker_running": False,
            "execution_enabled": False, "history_available": True, "recent": rows[-10:], "notice": NOTICE}


def enqueue_job(action, args=None, source="dashboard", run_at=None):
    raise QueueUnavailable(NOTICE)


def cancel_job(job_id):
    # The archive is immutable in this release, including queued records.
    raise QueueUnavailable(NOTICE)


def ensure_worker_running():
    raise QueueUnavailable(NOTICE)


def stop_worker():
    # No worker exists in this implementation.
    return None
