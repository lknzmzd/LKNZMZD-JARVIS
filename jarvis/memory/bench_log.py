"""Private, explicitly saved electronics bench notes. Never supplies permissions."""
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from personal_tasks import TaskStore

DB = Path("data") / "bench_log.sqlite3"
MAX_NOTES = 50
FIELDS = {"board", "servo", "label", "reference", "observation"}


def _connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB, timeout=3)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("""CREATE TABLE IF NOT EXISTS notes (
            id TEXT PRIMARY KEY, owner TEXT NOT NULL, created INTEGER NOT NULL,
            board TEXT NOT NULL, servo TEXT NOT NULL, label TEXT NOT NULL,
            reference TEXT NOT NULL, observation TEXT NOT NULL)""")
        return conn
    except Exception:
        conn.close()
        raise


def _text(value, limit, multiline=False):
    if (not isinstance(value, str) or len(value) > limit or
            any(not c.isprintable() and not (multiline and c in "\n\r\t") for c in value)):
        raise ValueError("Check bench note fields and lengths.")
    return value.strip()


def notes(session):
    owner = TaskStore.owner(session)
    with closing(_connect()) as conn:
        return [dict(row) for row in conn.execute(
            "SELECT id,created,board,servo,label,reference,observation FROM notes "
            "WHERE owner=? ORDER BY created DESC,rowid DESC LIMIT ?", (owner, MAX_NOTES))]


def save(session, body):
    owner = TaskStore.owner(session)
    if not isinstance(body, dict) or set(body) != FIELDS:
        raise ValueError("Invalid bench note.")
    board = body["board"]
    label = _text(body["label"], 100)
    servo = _text(body["servo"], 100)
    reference = _text(body["reference"], 300)
    observation = _text(body["observation"], 4000, multiline=True)
    if board not in ("unknown", "c3", "cam") or not label or not (reference or observation):
        raise ValueError("Enter a part or project name and a reference or observation.")
    with closing(_connect()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        count = conn.execute("SELECT COUNT(*) FROM notes WHERE owner=?", (owner,)).fetchone()[0]
        if count >= MAX_NOTES:
            raise ValueError("Notebook full. Remove an old entry before adding another.")
        conn.execute("INSERT INTO notes VALUES(?,?,?,?,?,?,?,?)", (
            uuid4().hex, owner, int(time.time()), board, servo, label, reference, observation))


def remove(session, body):
    owner = TaskStore.owner(session)
    if not isinstance(body, dict) or set(body) != {"id"} or len(_text(body["id"], 32)) != 32:
        raise ValueError("Invalid note identifier.")
    with closing(_connect()) as conn, conn:
        if not conn.execute("DELETE FROM notes WHERE owner=? AND id=?", (owner,body["id"])).rowcount:
            raise LookupError("Note not found.")
