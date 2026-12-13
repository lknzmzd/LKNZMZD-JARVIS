"""Foreground recovery supervisor for the dedicated localhost relay only."""
import argparse
import json
import random
import signal
import subprocess
import sys
import time
from pathlib import Path
from threading import Event

ROOT = Path(__file__).resolve().parent
MAX_RESTARTS = 3
MIN_RUNTIME = 10.0
INTENTIONAL = {0, 130, 143, -2, -15, 0xC000013A, -1073741510}


def emit(event, **details):
    try:
        print(json.dumps({"event": event, **details}), flush=True)
    except OSError:
        # A closed output stream must not orphan the relay child.
        pass


def start_relay(port):
    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError("Invalid local relay port.")
    return subprocess.Popen(
        [sys.executable, str(ROOT / "sync_relay.py"), "serve", "--port", str(port)],
        cwd=ROOT, stdin=subprocess.DEVNULL, shell=False,
    )


def stop_owned(child):
    """Stop only a child we started. Never discover/kill processes by port or PID."""
    if child.poll() is not None:
        return
    child.terminate()
    try:
        child.wait(timeout=5)
    except subprocess.TimeoutExpired:
        child.kill()
        child.wait(timeout=5)


def wait_owned(child, stop):
    try:
        while not stop.is_set():
            try:
                return child.wait(timeout=0.25)
            except subprocess.TimeoutExpired:
                continue
        return None
    finally:
        if child.poll() is None:
            stop_owned(child)


def supervise(start, stop, *, clock=time.monotonic, jitter=random.uniform, report=emit):
    """Return 0 for requested/clean stop, 1 for a failure requiring intervention."""
    restarts = 0
    while not stop.is_set():
        started = clock()
        try:
            child = start()
        except OSError:
            report("spawn_failed")
            return 1
        report("child_started", restarts=restarts)
        try:
            code = wait_owned(child, stop)
        except (OSError, subprocess.TimeoutExpired):
            report("child_control_failed")
            return 1
        if stop.is_set() or code in INTENTIONAL:
            report("stopped", requested=stop.is_set(), exit_code=code)
            return 0
        elapsed = clock() - started
        report("child_failed", exit_code=code, restarts=restarts)
        if elapsed < MIN_RUNTIME:
            report("startup_failure", action="manual_review")
            return 1
        if restarts >= MAX_RESTARTS:
            report("restart_budget_exhausted", action="manual_review")
            return 1
        delay = 2 ** (restarts + 1) + jitter(0, 1)
        report("restart_wait", seconds=round(delay, 2), attempt=restarts + 1)
        if stop.wait(delay):
            break
        restarts += 1
    report("stopped", requested=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a port from 1024 to 65535.")
    stop = Event()
    previous = {}
    try:
        for sig in (signal.SIGINT, signal.SIGTERM):
            previous[sig] = signal.signal(sig, lambda *_: stop.set())
        return supervise(lambda: start_relay(args.port), stop)
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


if __name__ == "__main__":
    raise SystemExit(main())
