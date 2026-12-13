from unittest.mock import Mock
import pytest
from personal_tasks import TaskStore
from reminder_monitor import ReminderMonitor, AlreadyRunning, StopRequested
from reminder_worker import authorize, MAX_RUN_SECONDS

A = {"name":"Alice"}
B = {"name":"Bob"}


@pytest.fixture
def setup(tmp_path):
    clock = Mock(return_value=1000)
    tasks = TaskStore(tmp_path/"tasks.sqlite3", clock)
    return tasks, clock, ReminderMonitor(tasks,clock)


def add(tasks, session=A, due=1000, recurrence="once"):
    return tasks.create(session,dict(title="Private task",due=due,priority="normal",recurrence=recurrence))


def test_due_only_and_generic_count(setup):
    tasks,clock,worker=setup
    add(tasks);add(tasks,due=1200);add(tasks,B)
    notify=Mock()
    assert worker.tick(A,lambda:True,notify)==1
    notify.assert_called_once_with(1)
    assert worker.status(A)["shown"]==1
    assert worker.status(B)["shown"]==0
    assert worker.tick(A,lambda:True,notify)==0
    clock.return_value=1200
    assert worker.tick(A,lambda:True,notify)==1


def test_restart_does_not_replay(setup):
    tasks,clock,worker=setup
    add(tasks)
    worker.tick(A,lambda:True,Mock())
    worker.stop(A)
    replacement=ReminderMonitor(tasks,clock)
    notify=Mock()
    assert replacement.tick(A,lambda:True,notify)==0
    notify.assert_not_called()


def test_lease_and_crash_recovery(setup):
    tasks,clock,worker=setup
    add(tasks)
    assert len(worker.claim(A))==1
    replacement=ReminderMonitor(tasks,clock)
    with pytest.raises(AlreadyRunning):
        replacement.claim(A)
    clock.return_value=1036
    assert replacement.status(A)["state"]=="stale"
    assert replacement.claim(A)==[]
    worker.stop(A)
    assert replacement.status(A)["state"]=="running"
    assert replacement.status(A)["reserved"]==1


def test_independent_operator_leases(setup):
    tasks,clock,worker=setup
    add(tasks,A);add(tasks,B)
    assert len(worker.claim(A))==1
    other=ReminderMonitor(tasks,clock)
    assert len(other.claim(B))==1
    assert other.status(A)["reserved"]==1
    assert other.status(B)["reserved"]==1


def test_failure_retries_with_delay_and_limit(setup):
    tasks,clock,worker=setup
    add(tasks)
    notify=Mock(side_effect=RuntimeError("test"))
    with pytest.raises(RuntimeError):
        worker.tick(A,lambda:True,notify)
    assert worker.status(A)["failed"]==1
    assert worker.tick(A,lambda:True,notify)==0
    for moment in (1060,1120):
        clock.return_value=moment
        with pytest.raises(RuntimeError):
            worker.tick(A,lambda:True,notify)
    clock.return_value=1180
    assert worker.tick(A,lambda:True,notify)==0
    assert notify.call_count==3


def test_retry_success_after_restart(setup):
    tasks,clock,worker=setup
    add(tasks)
    with pytest.raises(RuntimeError):
        worker.tick(A,lambda:True,Mock(side_effect=RuntimeError()))
    worker.stop(A)
    replacement=ReminderMonitor(tasks,clock)
    clock.return_value=1060
    assert replacement.tick(A,lambda:True,Mock())==1
    assert replacement.status(A)["shown"]==1
    clock.return_value=1120
    assert replacement.tick(A,lambda:True,Mock())==0


def test_snooze_new_occurrence(setup):
    tasks,clock,worker=setup
    identifier=add(tasks)
    worker.tick(A,lambda:True,Mock())
    tasks.change(A,dict(id=identifier,revision=1,action="snooze"))
    assert worker.tick(A,lambda:True,Mock())==0
    clock.return_value=1600
    assert worker.tick(A,lambda:True,Mock())==1
    assert worker.status(A)["shown"]==1


def test_recurring_completion_new_occurrence(setup):
    tasks,clock,worker=setup
    identifier=add(tasks,recurrence="daily")
    worker.tick(A,lambda:True,Mock())
    tasks.change(A,dict(id=identifier,revision=1,action="complete"))
    clock.return_value=87400
    assert worker.tick(A,lambda:True,Mock())==1


def test_cancel_removes_active_attempt(setup):
    tasks,clock,worker=setup
    identifier=add(tasks)
    worker.tick(A,lambda:True,Mock())
    tasks.change(A,dict(id=identifier,revision=1,action="cancel"))
    assert worker.claim(A)==[]
    assert worker.status(A)["shown"]==0


def test_revocation_before_and_after_reservation(setup):
    tasks,clock,worker=setup
    add(tasks)
    notify=Mock()
    with pytest.raises(PermissionError):
        worker.tick(A,lambda:False,notify)
    assert worker.status(A)["state"]=="stopped"
    with pytest.raises(PermissionError):
        worker.tick(A,Mock(side_effect=[True,False]),notify)
    notify.assert_not_called()
    assert worker.status(A)["reserved"]==1


def test_guest_rejected(setup):
    _,_,worker=setup
    with pytest.raises(PermissionError):
        worker.claim(None)
    with pytest.raises(PermissionError):
        worker.status({})


def test_worker_authorization_expiry_and_credential_change():
    clock=Mock(return_value=0)
    record={"name":"Alice","pin_hash":"pbkdf2_sha256$test"}
    session,valid=authorize(" Alice ","test",account=lambda key:record,verify=lambda p,h:p=="test",clock=clock)
    assert session==A and valid()
    clock.return_value=MAX_RUN_SECONDS
    assert not valid()
    clock.return_value=0
    record["pin_hash"]="changed"
    assert not valid()


def test_worker_authorization_invalid():
    with pytest.raises(PermissionError):
        authorize("Alice","wrong",account=lambda k:{"name":"Alice","pin_hash":"pbkdf2_sha256$test"},verify=lambda p,h:False)
    with pytest.raises(PermissionError):
        authorize("Alice","test",account=lambda k:None,verify=lambda p,h:True)


def test_stop_request_keeps_lease_until_worker_exits(setup):
    tasks,clock,worker=setup
    worker.tick(A,lambda:True,Mock())
    manager=ReminderMonitor(tasks,clock)
    assert manager.request_stop(A)
    assert manager.request_stop(A)
    assert manager.status(A)["stop_requested"]
    with pytest.raises(AlreadyRunning):
        manager.claim(A)
    add(tasks)
    notify=Mock()
    with pytest.raises(StopRequested):
        worker.tick(A,lambda:True,notify)
    notify.assert_not_called()
    worker.stop(A)
    assert manager.status(A)["state"]=="stopped"
    assert not manager.status(A)["stop_requested"]
    assert manager.tick(A,lambda:True,notify)==1


def test_stop_is_operator_scoped(setup):
    tasks,clock,worker=setup
    worker.claim(A)
    other=ReminderMonitor(tasks,clock)
    other.claim(B)
    assert other.request_stop(B)
    assert not other.status(A)["stop_requested"]
    worker.claim(A)
    with pytest.raises(StopRequested):
        other.claim(B)


def test_stale_stop_does_not_affect_replacement(setup):
    tasks,clock,worker=setup
    worker.claim(A)
    assert worker.request_stop(A)
    clock.return_value=1036
    replacement=ReminderMonitor(tasks,clock)
    assert not replacement.request_stop(A)
    assert not replacement.status(A)["stop_requested"]
    replacement.claim(A)
    worker.stop(A)
    assert replacement.status(A)["state"]=="running"
    assert not replacement.status(A)["stop_requested"]


def test_stop_without_active_worker_and_guest(setup):
    _,_,worker=setup
    assert not worker.request_stop(A)
    with pytest.raises(PermissionError):
        worker.request_stop(None)
