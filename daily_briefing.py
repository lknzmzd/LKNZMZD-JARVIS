"""On-demand local briefing. No AI, command dispatch or personal data persistence."""
import sqlite3
import time
import shutil
from pathlib import Path

from personal_tasks import TaskStore
from personal_plans import Plans
from reminder_monitor import ReminderMonitor

LIMIT = 10
WINDOW = 86400
PRIORITY = {"high": 0, "normal": 1, "low": 2}


def build_briefing(session, *, tasks=None, plans=None, monitor=None, clock=time.time, disk=shutil.disk_usage):
    TaskStore.owner(session)
    tasks = tasks if tasks is not None else TaskStore()
    plans = plans if plans is not None else Plans()
    monitor = monitor if monitor is not None else ReminderMonitor(tasks=tasks)
    now = int(clock())
    result = {"now": now, "window_end": now + WINDOW}
    try:
        pending = [t for t in tasks.snapshot(session)["tasks"] if t["status"] == "pending"]
        pending.sort(key=lambda t: (PRIORITY[t["priority"]], t["due"], t["id"]))
        due = [t for t in pending if t["due"] <= now]
        soon = [t for t in pending if now < t["due"] <= now + WINDOW]
        def item(t):
            return {k: t[k] for k in ("title", "due", "priority")}
        result["tasks"] = {"available": True, "pending": len(pending), "due_count": len(due),
                           "upcoming_count": len(soon), "due": [item(t) for t in due[:LIMIT]],
                           "upcoming": [item(t) for t in soon[:LIMIT]]}
    except (sqlite3.Error, OSError, ValueError, KeyError, TypeError):
        result["tasks"] = {"available": False}
    try:
        active = [p for p in plans.snapshot(session) if p["status"] == "active"]
        result["plans"] = {"available": True, "active_count": len(active),
                           "checkpoint_count": sum(s["state"] == "review_required" for p in active for s in p["steps"]),
                           "active": [{"goal": p["goal"], "completed": p["completed"], "total": p["total"],
                                       "ready": sum(s["state"] == "ready" for s in p["steps"]),
                                       "review_required": sum(s["state"] == "review_required" for s in p["steps"])}
                                      for p in active[:LIMIT]]}
    except (sqlite3.Error, OSError, ValueError, KeyError, TypeError):
        result["plans"] = {"available": False}
    try:
        status = monitor.status(session)
        result["worker"] = {"available": True, **{k: status[k] for k in ("state", "shown", "failed", "reserved", "stop_requested")}}
    except (sqlite3.Error, OSError, ValueError, KeyError, TypeError):
        result["worker"] = {"available": False}
    try:
        usage = disk(Path(__file__).resolve().parent)
        result["disk"] = {"available": True, "free_bytes": usage.free, "total_bytes": usage.total}
    except (OSError, ValueError):
        result["disk"] = {"available": False}
    return result
