"""Bounded local authentication admission; no stored credentials or account identifiers."""
from collections import deque
from contextlib import contextmanager
from threading import Lock
from time import monotonic
from math import ceil


class LoginBusy(RuntimeError):
    def __init__(self, retry_after):
        super().__init__("Login temporarily limited. Try again shortly.")
        self.retry_after = retry_after


class LoginGate:
    def __init__(self, *, clock=monotonic, limit=8, window=60):
        self.clock=clock
        self.limit=limit
        self.window=window
        self.attempts=deque()
        self.lock=Lock()

    @contextmanager
    def admit(self):
        # Do not let a queue of expensive password checks accumulate.
        if not self.lock.acquire(blocking=False):
            raise LoginBusy(1)
        try:
            now=self.clock()
            while self.attempts and now-self.attempts[0]>=self.window:
                self.attempts.popleft()
            if len(self.attempts)>=self.limit:
                raise LoginBusy(max(1,ceil(self.window-(now-self.attempts[0]))))
            self.attempts.append(now)
            yield
        finally:
            self.lock.release()
