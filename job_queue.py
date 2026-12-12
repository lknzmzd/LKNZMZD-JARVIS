from __future__ import annotations

import json
import os
import threading
import time
import uuid
from typing import Any, Callable, Dict, List, Optional

from autonomy import start_autonomy, stop_autonomy
from devices import door_lock, door_unlock, lights_off, lights_on, observer_focus, observer_idle
from events import emit_event
from skills.security import security_disable, security_enable

DATA_DIR = "data"
JOBS_FILE = os.path.join(DATA_DIR, "jobs.json")
_LOCK = threading.Lock()
_WORKER_THREAD: Optional[threading.Thread] = None
_WORKER_STOP = threading.Event()


def _ensure_data_dir() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)


def _now_ts() -> float:
    return time.time()


def _now_iso() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


def _default_jobs() -> Dict[str, Any]:
    return {
        "jobs": [],
        "meta": {
            "updated_at": None,
            "updated_at_iso": None,
            "worker_running": False,
        },
    }


def _load_jobs() -> Dict[str, Any]:
    if not os.path.exists(JOBS_FILE):
        return _default_jobs()
    try:
        with open(JOBS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else _default_jobs()
    except Exception:
        return _default_jobs()


def _save_jobs(data: Dict[str, Any]) -> None:
    _ensure_data_dir()
    data.setdefault("meta", {})
    data["meta"]["updated_at"] = _now_ts()
    data["meta"]["updated_at_iso"] = _now_iso()
    data["meta"]["worker_running"] = bool(_WORKER_THREAD and _WORKER_THREAD.is_alive())
    tmp = JOBS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, JOBS_FILE)


def _action_map() -> Dict[str, Callable[..., Any]]:
    return {
        "door.lock": door_lock,
        "door.unlock": door_unlock,
        "lights.on": lights_on,
        "lights.off": lights_off,
        "observer.focus": observer_focus,
        "observer.idle": observer_idle,
        "autonomy.start": start_autonomy,
        "autonomy.stop": stop_autonomy,
        "security.enable_home": lambda: security_enable("home"),
        "security.enable_night": lambda: security_enable("night"),
        "security.disable": security_disable,
        "system.lockdown": _lockdown,
        "system.emergency_stop": _emergency_stop,
    }


def _lockdown() -> Dict[str, Any]:
    results = {
        "door": door_lock(),
        "lights": lights_off(),
        "observer": observer_idle(),
        "autonomy": stop_autonomy(),
        "security": security_enable("night"),
    }
    return results


def _emergency_stop() -> Dict[str, Any]:
    results = {
        "autonomy": stop_autonomy(),
        "observer": observer_idle(),
    }
    return results


def list_jobs(limit: int = 100) -> List[Dict[str, Any]]:
    data = _load_jobs()
    jobs = data.get("jobs", [])
    return jobs[-max(1, int(limit)):]


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    for job in _load_jobs().get("jobs", []):
        if job.get("job_id") == job_id:
            return job
    return None


def enqueue_job(action: str, args: Optional[Dict[str, Any]] = None, source: str = "dashboard", run_at: Optional[float] = None) -> Dict[str, Any]:
    action = str(action).strip()
    job = {
        "job_id": str(uuid.uuid4()),
        "action": action,
        "args": args or {},
        "status": "queued",
        "source": source,
        "created_at": _now_ts(),
        "created_at_iso": _now_iso(),
        "run_at": run_at,
        "started_at": None,
        "finished_at": None,
        "result": None,
        "error": None,
    }
    with _LOCK:
        data = _load_jobs()
        jobs = data.setdefault("jobs", [])
        jobs.append(job)
        _save_jobs(data)
    emit_event("job.queued", {"job_id": job["job_id"], "action": action}, source=source)
    ensure_worker_running()
    return job


def cancel_job(job_id: str) -> bool:
    with _LOCK:
        data = _load_jobs()
        changed = False
        for job in data.get("jobs", []):
            if job.get("job_id") == job_id and job.get("status") == "queued":
                job["status"] = "cancelled"
                job["finished_at"] = _now_ts()
                changed = True
                break
        if changed:
            _save_jobs(data)
    if changed:
        emit_event("job.cancelled", {"job_id": job_id}, source="dashboard", level="warning")
    return changed


def job_summary() -> Dict[str, Any]:
    jobs = _load_jobs().get("jobs", [])
    counts: Dict[str, int] = {}
    for job in jobs:
        status = str(job.get("status", "unknown"))
        counts[status] = counts.get(status, 0) + 1
    return {
        "counts": counts,
        "worker_running": bool(_WORKER_THREAD and _WORKER_THREAD.is_alive()),
        "recent": jobs[-10:],
    }


def _run_job(job: Dict[str, Any]) -> None:
    func = _action_map().get(job.get("action", ""))
    if func is None:
        raise ValueError(f"Unsupported job action: {job.get('action')}")
    args = job.get("args") or {}
    if args:
        result = func(**args)
    else:
        result = func()
    job["result"] = result


def _worker_loop() -> None:
    while not _WORKER_STOP.is_set():
        picked = None
        with _LOCK:
            data = _load_jobs()
            jobs = data.get("jobs", [])
            now = _now_ts()
            for job in jobs:
                if job.get("status") == "queued":
                    run_at = job.get("run_at")
                    if run_at is not None and run_at > now:
                        continue
                    job["status"] = "running"
                    job["started_at"] = now
                    picked = job
                    _save_jobs(data)
                    break
        if picked is None:
            time.sleep(0.5)
            continue
        try:
            emit_event("job.started", {"job_id": picked["job_id"], "action": picked["action"]}, source="worker")
            _run_job(picked)
            picked["status"] = "completed"
            emit_event("job.completed", {"job_id": picked["job_id"], "action": picked["action"]}, source="worker")
        except Exception as exc:
            picked["status"] = "failed"
            picked["error"] = str(exc)
            emit_event("job.failed", {"job_id": picked["job_id"], "action": picked["action"], "error": str(exc)}, source="worker", level="error")
        finally:
            picked["finished_at"] = _now_ts()
            with _LOCK:
                data = _load_jobs()
                for job in data.get("jobs", []):
                    if job.get("job_id") == picked.get("job_id"):
                        job.update(picked)
                        break
                _save_jobs(data)


def ensure_worker_running() -> None:
    global _WORKER_THREAD
    if _WORKER_THREAD and _WORKER_THREAD.is_alive():
        return
    _WORKER_STOP.clear()
    _WORKER_THREAD = threading.Thread(target=_worker_loop, name="jarvis-job-worker", daemon=True)
    _WORKER_THREAD.start()


def stop_worker() -> None:
    _WORKER_STOP.set()
