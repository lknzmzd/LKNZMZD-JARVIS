"""Operator-owned plans. Approval and progress are records, never tool commands."""
import json
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from uuid import uuid4

DB = Path("data") / "personal_plans.sqlite3"
MAX_PLANS = 10
MAX_STEPS = 12


class Conflict(Exception):
    pass


def clean_text(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or any(ord(c) < 32 for c in value):
        raise ValueError("Enter bounded, nonempty single-line text.")
    return value.strip()


def validate_draft(body):
    if not isinstance(body, dict) or set(body) != {"goal", "steps"}:
        raise ValueError("A plan requires a goal and steps.")
    goal = clean_text(body["goal"], 200)
    steps = body["steps"]
    if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_STEPS:
        raise ValueError("Enter 1–12 steps.")
    result = []
    for i, step in enumerate(steps, 1):
        if not isinstance(step, dict) or set(step) != {"title", "depends_on", "checkpoint"}:
            raise ValueError("Invalid step fields.")
        deps = step["depends_on"]
        if (not isinstance(deps, list) or len(deps) > i-1 or
                any(type(x) is not int or not 1 <= x < i for x in deps) or len(set(deps)) != len(deps)):
            raise ValueError("Dependencies must be distinct earlier step numbers.")
        if type(step["checkpoint"]) is not bool:
            raise ValueError("Checkpoint must be true or false.")
        result.append(dict(number=i, title=clean_text(step["title"], 200),
                           depends_on=sorted(deps), checkpoint=step["checkpoint"],
                           reviewed=False, completed=False))
    return dict(goal=goal, steps=result)


def view(document, status):
    steps = document["steps"]
    done = {s["number"] for s in steps if s["completed"]}
    return dict(goal=document["goal"], steps=[
        dict(s, state=("complete" if s["completed"] else "inactive" if status != "active"
                      else "blocked" if not set(s["depends_on"]) <= done
                      else "review_required" if s["checkpoint"] and not s["reviewed"] else "ready"))
        for s in steps], completed=len(done), total=len(steps))


class Plans:
    def __init__(self, path=DB, clock=time.time):
        self.path, self.clock = Path(path), clock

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
            conn.execute("CREATE TABLE IF NOT EXISTS plans (id TEXT PRIMARY KEY, owner TEXT NOT NULL, revision INTEGER NOT NULL, status TEXT NOT NULL, document TEXT NOT NULL, updated INTEGER NOT NULL)")
            return conn
        except Exception:
            conn.close()
            raise

    def snapshot(self, session):
        owner = self.owner(session)
        with closing(self.connect()) as conn:
            rows = conn.execute("SELECT id,revision,status,document,updated FROM plans WHERE owner=? ORDER BY updated DESC,id", (owner,)).fetchall()
        return [dict(id=r["id"], revision=r["revision"], status=r["status"], updated=r["updated"],
                     **view(json.loads(r["document"]), r["status"])) for r in rows]

    def create(self, session, body):
        owner = self.owner(session)
        document = validate_draft(body)
        identifier = uuid4().hex
        with closing(self.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute("SELECT COUNT(*) FROM plans WHERE owner=?", (owner,)).fetchone()[0] >= MAX_PLANS:
                raise ValueError("Ten-plan limit. Delete a closed plan first.")
            conn.execute("INSERT INTO plans VALUES(?,?,?,?,?,?)",
                         (identifier,owner,1,"draft",json.dumps(document),int(self.clock())))
        return identifier

    def change(self, session, body):
        owner = self.owner(session)
        if not isinstance(body, dict):
            raise ValueError("Invalid plan operation.")
        action = body.get("action")
        extra = ({"step"} if action in ("review","complete") else {"draft"} if action == "revise" else set())
        if set(body) != {"id","revision","action"} | extra or action not in ("approve","review","complete","revise","cancel","delete"):
            raise ValueError("Invalid plan operation.")
        identifier, revision = body["id"], body["revision"]
        if not isinstance(identifier,str) or len(identifier)!=32 or type(revision) is not int or revision<1:
            raise ValueError("Invalid plan ID or revision.")
        with closing(self.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT * FROM plans WHERE id=? AND owner=?", (identifier,owner)).fetchone()
            if row is None:
                raise LookupError("Plan not found.")
            if row["revision"] != revision:
                raise Conflict("Plan changed. Refresh and retry.")
            status = row["status"]
            document = json.loads(row["document"])
            if action == "delete":
                if status not in ("completed","cancelled"):
                    raise ValueError("Close the plan before deleting it.")
                conn.execute("DELETE FROM plans WHERE id=? AND owner=?", (identifier,owner))
                return
            if action == "revise":
                if status not in ("draft","active"):
                    raise ValueError("Only open plans can be revised.")
                document = validate_draft(body["draft"])
                status = "draft"
            elif action == "approve":
                if status != "draft":
                    raise ValueError("Only a draft can be approved.")
                status = "active"
            elif action == "cancel":
                if status not in ("draft","active"):
                    raise ValueError("Plan is already closed.")
                status = "cancelled"
            else:
                number = body["step"]
                if status != "active" or type(number) is not int or not 1 <= number <= len(document["steps"]):
                    raise ValueError("Approve the plan and select a valid step.")
                step = document["steps"][number-1]
                state = view(document,status)["steps"][number-1]["state"]
                if action == "review":
                    if state != "review_required":
                        raise ValueError("Checkpoint is not awaiting review.")
                    step["reviewed"] = True
                else:
                    if state != "ready":
                        raise ValueError("Step is not ready; finish prerequisites and review its checkpoint.")
                    step["completed"] = True
                    if all(s["completed"] for s in document["steps"]):
                        status = "completed"
            conn.execute("UPDATE plans SET status=?,document=?,revision=revision+1,updated=? WHERE id=? AND owner=?",
                         (status,json.dumps(document),int(self.clock()),identifier,owner))


plans = Plans()
