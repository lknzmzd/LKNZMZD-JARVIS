import json
import os
import time
from typing import Any, Dict, List, Optional

DATA_DIR = "data"
MEMORY_FILE = os.path.join(DATA_DIR, "memory.json")
TASKS_FILE = os.path.join(DATA_DIR, "tasks.json")
PROFILE_FILE = os.path.join(DATA_DIR, "profile.json")


def _now_ts() -> float:
    return time.time()


def _now_iso() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def _load_json(path: str, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, type(default)) else default
    except Exception:
        return default


def _save_json(path: str, data):
    _ensure_data_dir()
    temp_path = path + ".tmp"

    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    os.replace(temp_path, path)


def _default_memory() -> Dict[str, Any]:
    return {
        "notes": [],
        "projects": {},
        "last_command": None,
        "last_response": None,
        "last_screenshot": None,
        "meta": {
            "updated_at": None,
            "updated_at_iso": None,
        },
    }


def _default_tasks() -> Dict[str, Any]:
    return {
        "tasks": [],
        "meta": {
            "updated_at": None,
            "updated_at_iso": None,
        },
    }


def _default_profile() -> Dict[str, Any]:
    return {
        "name": "User",
        "preferred_name": "User",
        "main_project": None,
        "interests": [],
        "work_context": "",
    }


def _touch_memory(memory: Dict[str, Any]):
    meta = memory.setdefault("meta", {})
    meta["updated_at"] = _now_ts()
    meta["updated_at_iso"] = _now_iso()


def _touch_tasks(tasks_data: Dict[str, Any]):
    meta = tasks_data.setdefault("meta", {})
    meta["updated_at"] = _now_ts()
    meta["updated_at_iso"] = _now_iso()


def load_memory() -> Dict[str, Any]:
    memory = _load_json(MEMORY_FILE, _default_memory())

    memory.setdefault("notes", [])
    memory.setdefault("projects", {})
    memory.setdefault("last_command", None)
    memory.setdefault("last_response", None)
    memory.setdefault("last_screenshot", None)
    memory.setdefault("meta", {
        "updated_at": None,
        "updated_at_iso": None,
    })

    if not isinstance(memory["notes"], list):
        memory["notes"] = []

    if not isinstance(memory["projects"], dict):
        memory["projects"] = {}

    return memory


def save_memory(memory: Dict[str, Any]):
    _touch_memory(memory)
    _save_json(MEMORY_FILE, memory)


def remember_note(note: str):
    note = str(note).strip()
    if not note:
        return False

    memory = load_memory()
    notes = memory.setdefault("notes", [])

    notes.append({
        "text": note,
        "created_at": _now_ts(),
        "created_at_iso": _now_iso(),
    })

    save_memory(memory)
    return True


def remember_unique_note(note: str):
    note = str(note).strip()
    if not note:
        return False

    existing = get_notes()
    if note in existing:
        return False

    return remember_note(note)


def get_notes() -> List[str]:
    memory = load_memory()
    raw_notes = memory.get("notes", [])

    results: List[str] = []

    for item in raw_notes:
        if isinstance(item, str):
            results.append(item)
        elif isinstance(item, dict):
            text = item.get("text")
            if text:
                results.append(str(text))

    return results


def get_note_entries(limit: Optional[int] = None) -> List[Dict[str, Any]]:
    memory = load_memory()
    raw_notes = memory.get("notes", [])

    entries: List[Dict[str, Any]] = []

    for item in raw_notes:
        if isinstance(item, str):
            entries.append({
                "text": item,
                "created_at": None,
                "created_at_iso": None,
            })
        elif isinstance(item, dict):
            entries.append({
                "text": item.get("text", ""),
                "created_at": item.get("created_at"),
                "created_at_iso": item.get("created_at_iso"),
            })

    if isinstance(limit, int) and limit > 0:
        return entries[-limit:]

    return entries


def remove_note(note: str) -> bool:
    target = str(note).strip().lower()
    if not target:
        return False

    memory = load_memory()
    raw_notes = memory.get("notes", [])
    updated_notes = []
    removed = False

    for item in raw_notes:
        if isinstance(item, str):
            text = item
        elif isinstance(item, dict):
            text = str(item.get("text", ""))
        else:
            text = ""

        if not removed and text.strip().lower() == target:
            removed = True
            continue

        updated_notes.append(item)

    if removed:
        memory["notes"] = updated_notes
        save_memory(memory)

    return removed


def clear_notes():
    memory = load_memory()
    memory["notes"] = []
    save_memory(memory)


def set_last_command(command: str):
    memory = load_memory()
    memory["last_command"] = str(command).strip() if command is not None else None
    save_memory(memory)


def get_last_command():
    memory = load_memory()
    return memory.get("last_command")


def set_last_response(response: str):
    memory = load_memory()
    memory["last_response"] = str(response).strip() if response is not None else None
    save_memory(memory)


def get_last_response():
    memory = load_memory()
    return memory.get("last_response")


def set_last_screenshot(path: str):
    memory = load_memory()
    memory["last_screenshot"] = str(path).strip() if path is not None else None
    save_memory(memory)


def get_last_screenshot():
    memory = load_memory()
    return memory.get("last_screenshot")


def remember_project_fact(project_name: str, fact: str):
    project_name = str(project_name).strip()
    fact = str(fact).strip()

    if not project_name or not fact:
        return False

    memory = load_memory()
    projects = memory.setdefault("projects", {})
    project_key = project_name.lower()

    project_facts = projects.setdefault(project_key, [])
    project_facts.append({
        "text": fact,
        "created_at": _now_ts(),
        "created_at_iso": _now_iso(),
    })

    save_memory(memory)
    return True


def remember_unique_project_fact(project_name: str, fact: str):
    existing = get_project_facts(project_name)
    if fact in existing:
        return False
    return remember_project_fact(project_name, fact)


def get_project_facts(project_name: str) -> List[str]:
    memory = load_memory()
    projects = memory.get("projects", {})
    raw_facts = projects.get(project_name.lower(), [])

    results: List[str] = []

    for item in raw_facts:
        if isinstance(item, str):
            results.append(item)
        elif isinstance(item, dict):
            text = item.get("text")
            if text:
                results.append(str(text))

    return results


def get_project_fact_entries(project_name: str) -> List[Dict[str, Any]]:
    memory = load_memory()
    projects = memory.get("projects", {})
    raw_facts = projects.get(project_name.lower(), [])

    results: List[Dict[str, Any]] = []

    for item in raw_facts:
        if isinstance(item, str):
            results.append({
                "text": item,
                "created_at": None,
                "created_at_iso": None,
            })
        elif isinstance(item, dict):
            results.append({
                "text": item.get("text", ""),
                "created_at": item.get("created_at"),
                "created_at_iso": item.get("created_at_iso"),
            })

    return results


def clear_project_facts(project_name: str) -> bool:
    project_name = str(project_name).strip().lower()
    if not project_name:
        return False

    memory = load_memory()
    projects = memory.get("projects", {})

    if project_name not in projects:
        return False

    projects[project_name] = []
    save_memory(memory)
    return True


def load_profile() -> Dict[str, Any]:
    profile = _load_json(PROFILE_FILE, _default_profile())

    profile.setdefault("name", "User")
    profile.setdefault("preferred_name", "User")
    profile.setdefault("main_project", None)
    profile.setdefault("interests", [])
    profile.setdefault("work_context", "")

    if not isinstance(profile["interests"], list):
        profile["interests"] = []

    return profile


def save_profile(profile_data: Dict[str, Any]):
    _save_json(PROFILE_FILE, profile_data)


def load_tasks() -> Dict[str, Any]:
    tasks_data = _load_json(TASKS_FILE, _default_tasks())

    tasks_data.setdefault("tasks", [])
    tasks_data.setdefault("meta", {
        "updated_at": None,
        "updated_at_iso": None,
    })

    if not isinstance(tasks_data["tasks"], list):
        tasks_data["tasks"] = []

    return tasks_data


def save_tasks(tasks_data: Dict[str, Any]):
    _touch_tasks(tasks_data)
    _save_json(TASKS_FILE, tasks_data)


def add_task(task_text: str):
    task_text = str(task_text).strip()
    if not task_text:
        return None

    tasks_data = load_tasks()
    tasks = tasks_data.setdefault("tasks", [])

    next_id = 1 if not tasks else max(int(task.get("id", 0)) for task in tasks) + 1

    tasks.append({
        "id": next_id,
        "text": task_text,
        "done": False,
        "created_at": _now_ts(),
        "created_at_iso": _now_iso(),
        "done_at": None,
        "done_at_iso": None,
    })

    save_tasks(tasks_data)
    return next_id


def list_tasks(include_done: bool = True) -> List[Dict[str, Any]]:
    tasks_data = load_tasks()
    tasks = tasks_data.get("tasks", [])

    if include_done:
        return tasks

    return [task for task in tasks if not task.get("done", False)]


def get_task(task_id: int) -> Optional[Dict[str, Any]]:
    tasks_data = load_tasks()

    for task in tasks_data.get("tasks", []):
        if int(task.get("id", 0)) == int(task_id):
            return task

    return None


def mark_task_done(task_id: int):
    tasks_data = load_tasks()

    for task in tasks_data.get("tasks", []):
        if int(task.get("id", 0)) == int(task_id):
            task["done"] = True
            task["done_at"] = _now_ts()
            task["done_at_iso"] = _now_iso()
            save_tasks(tasks_data)
            return True

    return False


def reopen_task(task_id: int):
    tasks_data = load_tasks()

    for task in tasks_data.get("tasks", []):
        if int(task.get("id", 0)) == int(task_id):
            task["done"] = False
            task["done_at"] = None
            task["done_at_iso"] = None
            save_tasks(tasks_data)
            return True

    return False


def update_task_text(task_id: int, new_text: str):
    new_text = str(new_text).strip()
    if not new_text:
        return False

    tasks_data = load_tasks()

    for task in tasks_data.get("tasks", []):
        if int(task.get("id", 0)) == int(task_id):
            task["text"] = new_text
            save_tasks(tasks_data)
            return True

    return False


def delete_task(task_id: int):
    tasks_data = load_tasks()
    tasks = tasks_data.get("tasks", [])
    original_len = len(tasks)

    tasks_data["tasks"] = [
        task for task in tasks
        if int(task.get("id", 0)) != int(task_id)
    ]

    changed = len(tasks_data["tasks"]) != original_len
    if changed:
        save_tasks(tasks_data)

    return changed


def clear_tasks():
    save_tasks(_default_tasks())