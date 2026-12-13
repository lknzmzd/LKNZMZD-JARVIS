import os
import signal
import shutil
import subprocess
import time
import sys
import threading
from unittest.mock import Mock

import pytest

import relay_supervisor as rs


class FakeStop:
    def __init__(self, cancel=False):
        self.cancel = cancel
        self.requested = False
        self.delays = []

    def is_set(self):
        return self.requested

    def wait(self, delay):
        self.delays.append(delay)
        self.requested = self.cancel
        return self.requested


def scenario(codes, durations, *, cancel=False):
    stop = FakeStop(cancel)
    children = []
    timestamps = iter([t for duration in durations for t in (0, duration)])
    events = []
    def start():
        child = Mock()
        code = codes[len(children)]
        child.wait.return_value = code
        child.poll.return_value = code
        children.append(child)
        return child
    result = rs.supervise(start, stop, clock=lambda: next(timestamps),
                          jitter=lambda a, b: 0.5,
                          report=lambda event, **kw: events.append(event))
    return result, stop.delays, children, events


def test_restart_budget_and_backoff():
    result, delays, children, events = scenario([1, 1, 1, 1], [20]*4)
    assert result == 1
    assert delays == [2.5, 4.5, 8.5]
    assert len(children) == 4 and events[-1] == "restart_budget_exhausted"
    for child in children:
        child.terminate.assert_not_called()


def test_recover_then_clean_exit():
    result, delays, children, events = scenario([1, 0], [20, 20])
    assert result == 0 and delays == [2.5] and len(children) == 2
    assert events[-1] == "stopped"


@pytest.mark.parametrize("code", [0, 130, 143, -2, -15, 0xC000013A, -1073741510])
def test_intentional_exit_never_restarts(code):
    result, delays, children, _ = scenario([code], [20])
    assert result == 0 and delays == [] and len(children) == 1


def test_startup_error_no_restart():
    result, delays, children, events = scenario([1], [9])
    assert result == 1 and not delays and len(children) == 1
    assert events[-1] == "startup_failure"


def test_stop_during_backoff():
    result, delays, children, _ = scenario([1], [20], cancel=True)
    assert result == 0 and delays == [2.5] and len(children) == 1


def test_spawn_error_and_preexisting_stop():
    start = Mock(side_effect=OSError("private path"))
    report = Mock()
    stop = FakeStop()
    assert rs.supervise(start, stop, report=report) == 1
    report.assert_called_once_with("spawn_failed")
    stop.requested = True
    assert rs.supervise(start, stop, report=Mock()) == 0
    start.assert_called_once()


def test_only_fixed_relay_command(monkeypatch):
    launch = Mock()
    monkeypatch.setattr(rs.subprocess, "Popen", launch)
    rs.start_relay(8765)
    launch.assert_called_once_with(
        [sys.executable, str(rs.ROOT / "sync_relay.py"), "serve", "--port", "8765"],
        cwd=rs.ROOT, stdin=subprocess.DEVNULL, shell=False,
    )
    for invalid in (0, 65536, True, "8765"):
        with pytest.raises(ValueError):
            rs.start_relay(invalid)


def test_stop_escalates_only_owned_child():
    child = Mock()
    child.poll.return_value = None
    child.wait.side_effect = [subprocess.TimeoutExpired("synthetic", 5), -9]
    rs.stop_owned(child)
    child.terminate.assert_called_once()
    child.kill.assert_called_once()


def test_control_error_no_restart():
    child = Mock()
    child.poll.return_value = None
    child.wait.side_effect = OSError("private")
    start = Mock(return_value=child)
    events = []
    assert rs.supervise(start, FakeStop(), report=lambda event, **kw: events.append(event)) == 1
    assert events[-1] == "child_control_failed"
    start.assert_called_once()


def test_real_process_clean_exit():
    child = subprocess.Popen([sys.executable, "-c", "raise SystemExit(0)"])
    assert rs.wait_owned(child, threading.Event()) == 0
    assert child.poll() == 0


def test_real_process_stop():
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    stop = threading.Event()
    timer = threading.Timer(0.1, stop.set)
    timer.start()
    try:
        assert rs.wait_owned(child, stop) is None
        assert child.poll() is not None
    finally:
        timer.cancel()
        if child.poll() is None:
            child.kill()
            child.wait(timeout=5)

def test_real_crash_then_recovery():
    codes = iter([1, 0])
    children = []
    def start():
        child = subprocess.Popen([sys.executable, "-c", f"raise SystemExit({next(codes)})"])
        children.append(child)
        return child
    stop = FakeStop()
    timestamps = iter([0, 20, 21])
    assert rs.supervise(start, stop, clock=lambda: next(timestamps),
                        jitter=lambda a, b: 0, report=Mock()) == 0
    assert stop.delays == [2] and [c.poll() for c in children] == [1, 0]


def test_broken_output_is_nonfatal(monkeypatch):
    monkeypatch.setattr("builtins.print", Mock(side_effect=BrokenPipeError))
    rs.emit("child_started")


@pytest.mark.skipif(os.name == "nt", reason="POSIX signal semantics")
def test_real_supervisor_sigterm_stops_child(tmp_path):
    shutil.copyfile(rs.__file__, tmp_path / "relay_supervisor.py")
    (tmp_path / "sync_relay.py").write_text(
        "import os, time\nfrom pathlib import Path\n"
        "Path('child.tmp').write_text(str(os.getpid())); Path('child.tmp').replace('child.pid')\n"
        "time.sleep(60)\n", encoding="utf-8"
    )
    parent = subprocess.Popen([sys.executable, str(tmp_path / "relay_supervisor.py")],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    marker = tmp_path / "child.pid"
    pid = None
    try:
        until = time.monotonic() + 10
        while not marker.exists() and time.monotonic() < until:
            time.sleep(0.05)
        pid = int(marker.read_text())
        parent.send_signal(signal.SIGTERM)
        assert parent.wait(timeout=10) == 0
        with pytest.raises(ProcessLookupError):
            os.kill(pid, 0)
    finally:
        if parent.poll() is None:
            parent.kill()
            parent.wait(timeout=5)
            if pid is not None:
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
