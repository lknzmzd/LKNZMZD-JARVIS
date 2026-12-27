from unittest.mock import Mock
import sqlite3
import pytest
from personal_tasks import TaskStore, Conflict

A = {"name": "Alice"}
B = {"name": "Bob"}


@pytest.fixture
def store(tmp_path):
    clock = Mock(return_value=1000)
    return TaskStore(tmp_path / "tasks.sqlite3", clock), clock


def new(store, recurrence="once", due=1100, priority="normal"):
    return store.create(A, dict(title="Review notes", due=due, priority=priority, recurrence=recurrence))


def change(store, id, action, revision=1, session=A):
    store.change(session, dict(id=id, action=action, revision=revision))


def test_restart_isolation_and_history(store):
    s, clock = store
    id = new(s)
    snap = TaskStore(s.path, clock).snapshot({"name": "ALICE"})
    assert snap["tasks"][0]["id"] == id
    assert snap["history"][0]["event"] == "created"
    assert s.snapshot(B)["tasks"] == []
    with pytest.raises(LookupError):
        change(s, id, "complete", session=B)
    assert s.snapshot(B)["history"] == []


@pytest.mark.parametrize("session", [None, {}, {"name": ""}, {"name": 1}])
def test_guest_rejected(store, session):
    s, _ = store
    with pytest.raises(PermissionError):
        s.snapshot(session)
    with pytest.raises(PermissionError):
        s.create(session, {})
    with pytest.raises(PermissionError):
        s.change(session, {})
    assert not s.path.exists()


@pytest.mark.parametrize("field,value", [
    ("title", ""), ("title", "x"*201), ("due", True), ("due", 0),
    ("due", 10**20), ("priority", "urgent"), ("recurrence", []),
])
def test_validation(store, field, value):
    s, _ = store
    body = dict(title="Test", due=1100, priority="normal", recurrence="once")
    body[field] = value
    with pytest.raises(ValueError):
        s.create(A, body)


def test_one_time_completion_and_conflict(store):
    s, _ = store
    id = new(s)
    change(s,id,"complete")
    task = s.snapshot(A)["tasks"][0]
    assert task["status"] == "completed" and task["revision"] == 2
    with pytest.raises(Conflict):
        change(s,id,"cancel")
    with pytest.raises(ValueError):
        change(s,id,"complete",2)
    assert [e["event"] for e in s.snapshot(A)["history"]] == ["complete","created"]


@pytest.mark.parametrize("recurrence,period", [("daily",86400),("weekly",604800)])
def test_recurring_skip_missed_occurrences(store, recurrence, period):
    s, clock = store
    id = new(s,recurrence)
    clock.return_value = 1100+period*3+1
    change(s,id,"complete")
    task = s.snapshot(A)["tasks"][0]
    assert task["due"] == 1100+period*4 and task["status"] == "pending"
    assert s.snapshot(A)["history"][0]["due"] == 1100


def test_snooze_and_delete(store):
    s, clock = store
    id = new(s)
    with pytest.raises(ValueError):
        change(s,id,"delete")
    clock.return_value = 1200
    change(s,id,"snooze")
    assert s.snapshot(A)["tasks"][0]["due"] == 1800
    change(s,id,"cancel",2)
    change(s,id,"delete",3)
    assert s.snapshot(A)["tasks"] == [] and s.snapshot(A)["history"] == []


def test_priority_and_limit(store):
    s, _ = store
    new(s,priority="low")
    new(s,priority="high")
    assert s.snapshot(A)["tasks"][0]["priority"] == "high"
    for _ in range(98):
        new(s)
    with pytest.raises(ValueError):
        new(s)


def test_history_bound(store):
    s, _ = store
    id = new(s,"daily")
    for rev in range(1,56):
        change(s,id,"complete",rev)
    with sqlite3.connect(s.path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM reminder_events").fetchone()[0] == 50
    assert len(s.snapshot(A)["history"]) == 50


def test_edit_pending_and_conflicting_revisions(store):
    s, clock = store
    task_id = new(s)
    update = dict(title="New title", due=1350, priority="high", recurrence="weekly")
    body = dict(id=task_id, revision=1, action="edit", task=update)
    with pytest.raises(LookupError):
        s.change(B, body)
    for invalid in (dict(due=1000), dict(title=""), dict(priority="urgent"), dict(owner="Bob")):
        with pytest.raises(ValueError):
            s.change(A, {**body,"task": {**update,**invalid}})
    s.change(A, body)
    assert s.snapshot(A)["tasks"] == [dict(**update,id=task_id,revision=2,status="pending")]
    assert s.snapshot(A)["history"][0]["event"] == "edit"
    with pytest.raises(Conflict):
        s.change(A, body)
    change(s,task_id,"cancel",2)
    with pytest.raises(ValueError):
        s.change(A,{**body,"revision":3})
