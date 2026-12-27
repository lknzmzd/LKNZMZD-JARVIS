"""Persistent local reminders; never dispatches commands or invokes providers."""
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from uuid import uuid4

DB = Path("data") / "personal_tasks.sqlite3"
PERIODS = {"once": 0, "daily": 86400, "weekly": 604800}
PRIORITIES = {"low": 0, "normal": 1, "high": 2}


class Conflict(Exception):
    pass


class TaskStore:
    def __init__(self, path=DB, clock=time.time):
        self.path = Path(path)
        self.clock = clock

    @staticmethod
    def owner(session):
        name = session.get("name") if isinstance(session, dict) else None
        if not isinstance(name, str) or not name.strip():
            raise PermissionError("Verified operator required.")
        return name.strip().lower()

    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path, timeout=3)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("CREATE TABLE IF NOT EXISTS reminders (id TEXT PRIMARY KEY, owner TEXT NOT NULL, title TEXT NOT NULL, due INTEGER NOT NULL, priority TEXT NOT NULL, recurrence TEXT NOT NULL, status TEXT NOT NULL, revision INTEGER NOT NULL)")
            conn.execute("CREATE TABLE IF NOT EXISTS reminder_events (seq INTEGER PRIMARY KEY AUTOINCREMENT, task_id TEXT NOT NULL REFERENCES reminders(id) ON DELETE CASCADE, at INTEGER NOT NULL, event TEXT NOT NULL, due INTEGER NOT NULL)")
            return conn
        except Exception:
            conn.close()
            raise

    def snapshot(self, session):
        owner = self.owner(session)
        now = int(self.clock())
        with closing(self.connect()) as conn:
            rows = conn.execute("SELECT id,title,due,priority,recurrence,status,revision FROM reminders WHERE owner=? ORDER BY CASE status WHEN 'pending' THEN 0 ELSE 1 END, CASE priority WHEN 'high' THEN 0 WHEN 'normal' THEN 1 ELSE 2 END,due,id", (owner,)).fetchall()
            events = conn.execute("SELECT e.seq,e.task_id,e.at,e.event,e.due,r.title FROM reminder_events e JOIN reminders r ON r.id=e.task_id WHERE r.owner=? ORDER BY e.seq DESC LIMIT 50", (owner,)).fetchall()
        return dict(now=now, tasks=[dict(r) for r in rows], history=[dict(e) for e in events])

    @staticmethod
    def event(conn, task_id, now, action, due):
        conn.execute("INSERT INTO reminder_events(task_id,at,event,due) VALUES(?,?,?,?)", (task_id,now,action,due))
        conn.execute("DELETE FROM reminder_events WHERE task_id=? AND seq NOT IN (SELECT seq FROM reminder_events WHERE task_id=? ORDER BY seq DESC LIMIT 50)", (task_id,task_id))

    @staticmethod
    def validate(body, now):
        if not isinstance(body, dict) or set(body) != {"title","due","priority","recurrence"}:
            raise ValueError("Invalid task fields.")
        title, due, priority, recurrence = (body[k] for k in ("title","due","priority","recurrence"))
        if not isinstance(title,str) or not title.strip() or len(title)>200 or any(ord(c)<32 for c in title):
            raise ValueError("Task title must contain 1–200 printable characters.")
        if type(due) is not int or not now-60 <= due <= now+366*86400:
            raise ValueError("Deadline must be within the next year.")
        if not isinstance(priority,str) or priority not in PRIORITIES or not isinstance(recurrence,str) or recurrence not in PERIODS:
            raise ValueError("Invalid priority or recurrence.")
        return title.strip(), due, priority, recurrence

    def create(self, session, body):
        owner = self.owner(session)
        now = int(self.clock())
        title, due, priority, recurrence = self.validate(body, now)
        task_id = uuid4().hex
        with closing(self.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute("SELECT COUNT(*) FROM reminders WHERE owner=?", (owner,)).fetchone()[0]>=100:
                raise ValueError("100-task limit. Delete archived tasks first.")
            conn.execute("INSERT INTO reminders VALUES(?,?,?,?,?,?,?,?)", (task_id,owner,title.strip(),due,priority,recurrence,"pending",1))
            self.event(conn,task_id,now,"created",due)
        return task_id

    def change(self, session, body):
        owner = self.owner(session)
        now = int(self.clock())
        if not isinstance(body, dict):
            raise ValueError("Invalid task operation.")
        fields = {"id", "revision", "action"}
        if body.get("action") == "edit":
            fields.add("task")
        if set(body) != fields:
            raise ValueError("Invalid task operation.")
        task_id, rev, action = (body[k] for k in ("id","revision","action"))
        if not isinstance(task_id,str) or len(task_id)!=32 or type(rev) is not int or rev<1 or action not in ("complete","snooze","cancel","delete","edit"):
            raise ValueError("Invalid task operation.")
        with closing(self.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            row=conn.execute("SELECT * FROM reminders WHERE id=? AND owner=?", (task_id,owner)).fetchone()
            if row is None:
                raise LookupError("Task not found.")
            if row["revision"]!=rev:
                raise Conflict("Task changed in another tab. Refresh and retry.")
            if action=="delete":
                if row["status"]=="pending":
                    raise ValueError("Cancel or complete the task before deleting it.")
                # Retain deletion receipts for locally created as well as imported IDs.
                conn.execute("CREATE TABLE IF NOT EXISTS imported_task_ids (owner TEXT NOT NULL, task_id TEXT NOT NULL, PRIMARY KEY(owner,task_id))")
                conn.execute("INSERT OR IGNORE INTO imported_task_ids VALUES(?,?)", (owner,task_id))
                conn.execute("DELETE FROM reminders WHERE id=? AND owner=?", (task_id,owner))
                return
            if row["status"]!="pending":
                raise ValueError("Task is already closed.")
            if action == "edit":
                title, due, priority, recurrence = self.validate(body["task"], now)
                if due <= now:
                    raise ValueError("Choose a future deadline when editing a task.")
                self.event(conn, task_id, now, action, row["due"])
                conn.execute("UPDATE reminders SET title=?, due=?, priority=?, recurrence=?, "
                             "revision=revision+1 WHERE id=? AND owner=?",
                             (title, due, priority, recurrence, task_id, owner))
                return
            due,status=row["due"],"pending"
            self.event(conn,task_id,now,action,due)
            if action=="cancel":
                status="cancelled"
            elif action=="snooze":
                due=max(now,due)+600
            else:
                period=PERIODS[row["recurrence"]]
                if not period:
                    status="completed"
                else:
                    # Preserve the current occurrence's phase; skip missed occurrences.
                    due += period*max(1,(now-due)//period+1)
            conn.execute("UPDATE reminders SET due=?,status=?,revision=revision+1 WHERE id=? AND owner=?", (due,status,task_id,owner))


store=TaskStore()
