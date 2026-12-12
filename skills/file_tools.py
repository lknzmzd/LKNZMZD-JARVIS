from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from security_guardrails import evaluate_path


def file_list_folder(path: str = ".", limit: int = 50) -> str:
    guard = evaluate_path(path, write=False)
    if not guard.allowed:
        return guard.reason
    p = Path(path).expanduser()
    if not p.exists() or not p.is_dir():
        return f"Folder not found: {p}"
    items = list(p.iterdir())[:max(1, min(200, int(limit or 50)))]
    if not items:
        return f"Folder is empty: {p}"
    return " | ".join(f"{'DIR' if item.is_dir() else 'FILE'} {item.name}" for item in items)


def file_find(name: str, root: str = ".", limit: int = 30) -> str:
    name = str(name or "").strip().lower()
    if not name:
        return "Search filename is missing."
    guard = evaluate_path(root, write=False)
    if not guard.allowed:
        return guard.reason
    root_path = Path(root).expanduser()
    if not root_path.exists() or not root_path.is_dir():
        return f"Root folder not found: {root_path}"
    matches = []
    for dirpath, dirnames, filenames in os.walk(root_path):
        dirnames[:] = [d for d in dirnames if d not in {".git", ".venv", "node_modules", "__pycache__"}]
        for filename in filenames:
            if name in filename.lower():
                matches.append(str(Path(dirpath) / filename))
                if len(matches) >= limit:
                    break
        if len(matches) >= limit:
            break
    return "Found files: " + " | ".join(matches) if matches else "No matching files found."


def file_summary(path: str) -> dict[str, Any] | str:
    guard = evaluate_path(path, write=False)
    if not guard.allowed:
        return guard.reason
    p = Path(path).expanduser()
    if not p.exists():
        return f"Path not found: {p}"
    stat = p.stat()
    return {
        "path": str(p),
        "name": p.name,
        "type": "directory" if p.is_dir() else "file",
        "size_bytes": stat.st_size,
        "modified_at": stat.st_mtime,
    }


def file_make_folder(path: str) -> str:
    guard = evaluate_path(path, write=True)
    if not guard.allowed:
        return guard.reason
    p = Path(path).expanduser()
    p.mkdir(parents=True, exist_ok=True)
    return f"Folder ready: {p}"


def file_write_text(path: str, text: str, append: bool = True) -> str:
    guard = evaluate_path(path, write=True)
    if not guard.allowed:
        return guard.reason
    p = Path(path).expanduser()
    p.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if append else "w"
    with p.open(mode, encoding="utf-8") as f:
        f.write(str(text) + "\n")
    return f"Text {'appended to' if append else 'written to'} {p}"


def file_organize_preview(path: str = ".") -> dict[str, Any] | str:
    guard = evaluate_path(path, write=False)
    if not guard.allowed:
        return guard.reason
    p = Path(path).expanduser()
    if not p.exists() or not p.is_dir():
        return f"Folder not found: {p}"
    buckets: dict[str, list[str]] = {}
    for item in p.iterdir():
        if item.is_file():
            ext = item.suffix.lower().lstrip(".") or "no_extension"
            buckets.setdefault(ext, []).append(item.name)
    return {"folder": str(p), "dry_run": True, "buckets": buckets}
