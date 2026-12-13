from unittest.mock import Mock
import sqlite3
import pytest
from personal_tasks import TaskStore
from personal_plans import Plans
from daily_briefing import build_briefing

A={"name":"Alice"}
B={"name":"Bob"}


def test_briefing_scoped_and_window(tmp_path):
    tasks=TaskStore(tmp_path/"tasks.sqlite3",lambda:1000)
    plans=Plans(tmp_path/"plans.sqlite3",lambda:1000)
    for owner,title,due in [(A,"Due",1000),(A,"Soon",87400),(A,"Later",87401),(B,"Secret",1000)]:
        tasks.create(owner,dict(title=title,due=due,priority="normal",recurrence="once"))
    p=plans.create(A,dict(goal="Review",steps=[dict(title="Check",depends_on=[],checkpoint=True)]))
    plans.change(A,dict(id=p,revision=1,action="approve"))
    plans.create(B,dict(goal="Private plan",steps=[dict(title="Other",depends_on=[],checkpoint=False)]))
    b=build_briefing(A,tasks=tasks,plans=plans,clock=lambda:1000)
    assert b["tasks"]["pending"]==3 and b["tasks"]["due_count"]==1
    assert b["tasks"]["upcoming_count"]==1 and b["tasks"]["upcoming"][0]["title"]=="Soon"
    assert b["plans"]["active_count"]==1 and b["plans"]["checkpoint_count"]==1
    assert "Secret" not in str(b) and "Private plan" not in str(b)
    assert b["worker"]["state"]=="stopped"
    assert tasks.snapshot(A)["tasks"][0]["revision"]==1


def test_partial_failure_and_guest(tmp_path):
    tasks=Mock()
    tasks.snapshot.side_effect=sqlite3.OperationalError("private path")
    plans=Plans(tmp_path/"plans.sqlite3",lambda:1000)
    monitor=Mock()
    monitor.status.side_effect=OSError("private path")
    b=build_briefing(A,tasks=tasks,plans=plans,monitor=monitor,clock=lambda:1000,disk=Mock(side_effect=OSError()))
    assert not b["tasks"]["available"] and not b["worker"]["available"] and not b["disk"]["available"]
    assert b["plans"]["available"] and "private path" not in str(b)
    with pytest.raises(PermissionError):
        build_briefing(None,tasks=tasks,plans=plans,monitor=monitor)


def test_bounded_priority_order(tmp_path):
    tasks=TaskStore(tmp_path/"tasks.sqlite3",lambda:1000)
    plans=Plans(tmp_path/"plans.sqlite3",lambda:1000)
    for i in range(12):
        tasks.create(A,dict(title=str(i),due=1000,priority="high" if i==11 else "low",recurrence="once"))
    b=build_briefing(A,tasks=tasks,plans=plans,clock=lambda:1000)
    assert b["tasks"]["due_count"]==12 and len(b["tasks"]["due"])==10
    assert b["tasks"]["due"][0]["title"]=="11"
