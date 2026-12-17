import pytest
from jarvis.auth.login_gate import LoginGate, LoginBusy


def test_window_counts_all_attempts_and_recovers():
    now=[100]
    gate=LoginGate(clock=lambda:now[0],limit=2)
    for _ in range(2):
        with gate.admit():
            pass
    with pytest.raises(LoginBusy) as exc:
        with gate.admit():
            pytest.fail("Unexpected admission")
    assert exc.value.retry_after==60
    now[0]+=59.5
    with pytest.raises(LoginBusy) as exc:
        with gate.admit():
            pass
    assert exc.value.retry_after==1
    now[0]+=0.5
    with gate.admit():
        pass


def test_concurrent_check_does_not_queue():
    gate=LoginGate()
    with gate.admit():
        with pytest.raises(LoginBusy) as exc:
            with gate.admit():
                pytest.fail("Unexpected overlapping password check")
        assert exc.value.retry_after==1
    with gate.admit():
        pass


def test_failed_check_releases_lock_but_counts():
    gate=LoginGate(limit=1)
    with pytest.raises(RuntimeError):
        with gate.admit():
            raise RuntimeError("synthetic")
    with pytest.raises(LoginBusy) as exc:
        with gate.admit():
            pass
    assert exc.value.retry_after>1
