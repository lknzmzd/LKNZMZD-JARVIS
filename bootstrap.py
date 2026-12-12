from __future__ import annotations

from typing import Any, Dict

from json_store import DATA_DIR, data_path, load_json, save_json, touch_jsonl, now_iso, now_ts

DEFAULT_JSON_FILES: Dict[str, Any] = {
    "jobs.json": {
        "jobs": [],
        "meta": {"updated_at": None, "updated_at_iso": None, "worker_running": False},
    },
    "objects.json": {"objects": {}},
    "places.json": {"places": {}},
    "plugins.json": [
        {"name":"memory_search","module":"memory_index","function":"search_memory","description":"Search local Jarvis memory.","risk":"low","enabled": True,"source":"local"},
        {"name":"health","module":"runtime_health","function":"collect_runtime_health","description":"Collect runtime health status.","risk":"low","enabled": True,"source":"local"},
        {"name":"jobs","module":"job_queue","function":"job_summary","description":"Show job queue summary.","risk":"low","enabled": True,"source":"local"}
    ],
    "agent_runtime.json": {
        "enabled": True,
        "approval_required_for": ["high", "critical"],
        "max_steps_per_command": 8,
        "dry_run_default": False,
        "meta": {"updated_at": None, "updated_at_iso": None},
    },
}

JSONL_FILES = [
    "events.jsonl",
    "audit_log.jsonl",
    "execution_history.jsonl",
]


def ensure_runtime_files() -> Dict[str, Any]:
    """Create missing runtime files without overwriting user state."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    created = []
    existing = []

    for name, default in DEFAULT_JSON_FILES.items():
        path = data_path(name)
        if path.exists():
            existing.append(name)
            continue
        payload = default
        if isinstance(payload, dict):
            payload = dict(payload)
            meta = payload.setdefault("meta", {})
            if isinstance(meta, dict):
                meta["updated_at"] = now_ts()
                meta["updated_at_iso"] = now_iso()
        save_json(name, payload)
        created.append(name)

    for name in JSONL_FILES:
        path = data_path(name)
        if path.exists():
            existing.append(name)
            continue
        touch_jsonl(name)
        created.append(name)

    return {"ok": True, "created": created, "existing": existing, "data_dir": str(DATA_DIR)}


def bootstrap_status() -> Dict[str, Any]:
    ensure_runtime_files()
    files = {}
    for name in list(DEFAULT_JSON_FILES.keys()) + JSONL_FILES:
        files[name] = data_path(name).exists()
    return {"ok": all(files.values()), "files": files, "data_dir": str(DATA_DIR)}


if __name__ == "__main__":
    import json
    print(json.dumps(ensure_runtime_files(), indent=2))
