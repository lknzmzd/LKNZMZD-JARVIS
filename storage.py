from __future__ import annotations

import json
import os
import shutil
import threading
import time
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / 'data'
BACKUP_DIR = DATA_DIR / 'backups'
_LOCKS: dict[str, threading.RLock] = {}
_GLOBAL_LOCK = threading.RLock()


def _lock_for(path: str | os.PathLike[str]) -> threading.RLock:
    key = str(Path(path).resolve())
    with _GLOBAL_LOCK:
        if key not in _LOCKS:
            _LOCKS[key] = threading.RLock()
        return _LOCKS[key]


def ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)


def now_ts() -> float:
    return time.time()


def now_iso() -> str:
    return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())


def load_json(path: str | os.PathLike[str], default: Any) -> Any:
    p = Path(path)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    if not p.exists():
        return default
    with _lock_for(p):
        try:
            return json.loads(p.read_text(encoding='utf-8'))
        except Exception:
            return default


def save_json(path: str | os.PathLike[str], data: Any, *, backup: bool = True) -> None:
    ensure_data_dir()
    p = Path(path)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    p.parent.mkdir(parents=True, exist_ok=True)
    with _lock_for(p):
        if backup and p.exists() and p.suffix == '.json':
            stamp = time.strftime('%Y%m%d-%H%M%S', time.localtime())
            backup_name = f'{p.stem}.{stamp}.json'
            try:
                shutil.copy2(p, BACKUP_DIR / backup_name)
            except Exception:
                pass
        tmp = p.with_suffix(p.suffix + '.tmp')
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
        os.replace(tmp, p)


def append_jsonl(path: str | os.PathLike[str], record: dict[str, Any]) -> None:
    ensure_data_dir()
    p = Path(path)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    p.parent.mkdir(parents=True, exist_ok=True)
    with _lock_for(p):
        with p.open('a', encoding='utf-8') as f:
            f.write(json.dumps(record, ensure_ascii=False) + '\n')


def tail_jsonl(path: str | os.PathLike[str], limit: int = 100) -> list[dict[str, Any]]:
    p = Path(path)
    if not p.is_absolute():
        p = PROJECT_ROOT / p
    if not p.exists():
        return []
    try:
        lines = p.read_text(encoding='utf-8').splitlines()[-max(1, int(limit)):]
    except Exception:
        return []
    out = []
    for line in lines:
        try:
            item = json.loads(line)
            if isinstance(item, dict):
                out.append(item)
        except Exception:
            continue
    return out
