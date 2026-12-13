"""Durable, operator-scoped desktop reminder attempts. No command execution."""
import sqlite3
import time
from contextlib import closing
from uuid import uuid4

from personal_tasks import TaskStore

INTERVAL = 10
LEASE = 35
RETRY_DELAY = 60
MAX_ATTEMPTS = 3


class AlreadyRunning(Exception):
    pass


class StopRequested(Exception):
    pass


class ReminderMonitor:
    def __init__(self, tasks=None, clock=time.time):
        self.tasks = tasks if tasks is not None else TaskStore()
        self.clock = clock
        self.runner = uuid4().hex

    def connect(self):
        conn = self.tasks.connect()
        try:
            conn.execute("CREATE TABLE IF NOT EXISTS reminder_workers (owner TEXT PRIMARY KEY, runner TEXT NOT NULL, heartbeat INTEGER NOT NULL)")
            conn.execute("CREATE TABLE IF NOT EXISTS desktop_attempts (task_id TEXT NOT NULL REFERENCES reminders(id) ON DELETE CASCADE, due INTEGER NOT NULL, runner TEXT NOT NULL, state TEXT NOT NULL, PRIMARY KEY(task_id,due))")
            conn.execute("CREATE TABLE IF NOT EXISTS desktop_retry (task_id TEXT NOT NULL, due INTEGER NOT NULL, attempts INTEGER NOT NULL, retry_at INTEGER NOT NULL, PRIMARY KEY(task_id,due), FOREIGN KEY(task_id,due) REFERENCES desktop_attempts(task_id,due) ON DELETE CASCADE)")
            conn.execute("CREATE TABLE IF NOT EXISTS reminder_stop_requests (owner TEXT PRIMARY KEY, runner TEXT NOT NULL)")
            return conn
        except Exception:
            conn.close()
            raise

    def claim(self, session):
        owner = self.tasks.owner(session)
        now = int(self.clock())
        with closing(self.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT runner,heartbeat FROM reminder_workers WHERE owner=?", (owner,)).fetchone()
            if row and row["runner"] != self.runner and 0 <= now-row["heartbeat"] <= LEASE:
                raise AlreadyRunning("Another reminder process is active for this operator.")
            if conn.execute("SELECT 1 FROM reminder_stop_requests WHERE owner=? AND runner=?", (owner,self.runner)).fetchone():
                raise StopRequested("Worker stop requested.")
            conn.execute("DELETE FROM reminder_stop_requests WHERE owner=? AND runner<>?", (owner,self.runner))
            conn.execute("INSERT INTO reminder_workers VALUES(?,?,?) ON CONFLICT(owner) DO UPDATE SET runner=excluded.runner, heartbeat=excluded.heartbeat", (owner,self.runner,now))
            # Retain only the current pending occurrence of each task.
            conn.execute("DELETE FROM desktop_attempts WHERE task_id IN (SELECT id FROM reminders WHERE owner=?) AND NOT EXISTS (SELECT 1 FROM reminders r WHERE r.id=desktop_attempts.task_id AND r.due=desktop_attempts.due AND r.status='pending')", (owner,))
            rows = conn.execute("SELECT id,due FROM reminders WHERE owner=? AND status='pending' AND due<=? ORDER BY due,id", (owner,now)).fetchall()
            claims = []
            for row in rows:
                pair = (row["id"],row["due"])
                if conn.execute("INSERT OR IGNORE INTO desktop_attempts VALUES(?,?,?,'reserved')", (*pair,self.runner)).rowcount:
                    conn.execute("INSERT INTO desktop_retry VALUES(?,?,1,0)", pair)
                    claims.append(pair)
                elif conn.execute("UPDATE desktop_attempts SET state='reserved',runner=? WHERE task_id=? AND due=? AND state='failed' AND EXISTS (SELECT 1 FROM desktop_retry WHERE task_id=? AND due=? AND attempts<? AND retry_at<=?)", (self.runner,*pair,*pair,MAX_ATTEMPTS,now)).rowcount:
                    conn.execute("UPDATE desktop_retry SET attempts=attempts+1 WHERE task_id=? AND due=?",pair)
                    claims.append(pair)
            return claims

    def finish(self, session, claims, shown):
        owner = self.tasks.owner(session)
        if type(shown) is not bool:
            raise ValueError("Invalid attempt outcome.")
        with closing(self.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            if not shown:
                conn.executemany("UPDATE desktop_retry SET retry_at=? WHERE task_id=? AND due=? AND EXISTS (SELECT 1 FROM desktop_attempts a JOIN reminders r ON r.id=a.task_id WHERE a.task_id=desktop_retry.task_id AND a.due=desktop_retry.due AND a.runner=? AND a.state='reserved' AND r.owner=?)", [(int(self.clock())+RETRY_DELAY,i,d,self.runner,owner) for i,d in claims])
            conn.executemany("UPDATE desktop_attempts SET state=? WHERE task_id=? AND due=? AND runner=? AND state='reserved' AND task_id IN (SELECT id FROM reminders WHERE owner=?)",
                             [("shown" if shown else "failed",i,d,self.runner,owner) for i,d in claims])

    def request_stop(self, session):
        """Signal only the currently leased worker; never release its lease."""
        owner = self.tasks.owner(session)
        now = int(self.clock())
        with closing(self.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT runner,heartbeat FROM reminder_workers WHERE owner=?", (owner,)).fetchone()
            if not row or not 0 <= now-row["heartbeat"] <= LEASE:
                return False
            conn.execute("INSERT INTO reminder_stop_requests VALUES(?,?) ON CONFLICT(owner) DO UPDATE SET runner=excluded.runner", (owner,row["runner"]))
            return True

    def stop(self, session):
        owner = self.tasks.owner(session)
        with closing(self.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("DELETE FROM reminder_workers WHERE owner=? AND runner=?", (owner,self.runner))
            conn.execute("DELETE FROM reminder_stop_requests WHERE owner=? AND runner=?", (owner,self.runner))

    def status(self, session):
        owner = self.tasks.owner(session)
        now = int(self.clock())
        with closing(self.connect()) as conn:
            row = conn.execute("SELECT w.heartbeat, EXISTS(SELECT 1 FROM reminder_stop_requests s WHERE s.owner=w.owner AND s.runner=w.runner) AS stop_requested FROM reminder_workers w WHERE w.owner=?", (owner,)).fetchone()
            counts = dict(conn.execute("SELECT a.state,COUNT(*) FROM desktop_attempts a JOIN reminders r ON r.id=a.task_id AND r.due=a.due WHERE r.owner=? AND r.status='pending' AND r.due<=? GROUP BY a.state",(owner,now)).fetchall())
        heartbeat = row["heartbeat"] if row else None
        return dict(state="running" if heartbeat is not None and 0<=now-heartbeat<=LEASE else "stale" if row else "stopped",
                    heartbeat=heartbeat, stop_requested=bool(row and row["stop_requested"] and 0<=now-heartbeat<=LEASE), shown=counts.get("shown",0), failed=counts.get("failed",0), reserved=counts.get("reserved",0))

    def tick(self, session, authorized, notify):
        if not authorized():
            raise PermissionError("Reminder authorization expired.")
        claims = self.claim(session)
        if not claims:
            return 0
        if not authorized():
            raise PermissionError("Reminder authorization expired.")
        try:
            notify(len(claims))
        except Exception:
            self.finish(session,claims,False)
            raise
        self.finish(session,claims,True)
        return len(claims)
