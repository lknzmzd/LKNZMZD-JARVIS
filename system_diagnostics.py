"""Read-only, process-local diagnostics over measured host samples."""
from collections import deque
from copy import deepcopy
from math import isfinite
from threading import Lock
import socket

# Screening thresholds, not manufacturer-specific safe operating limits.
RULES = {
    "cpu": ("CPU load", "%", 90, 80, 3, "Check Task Manager for sustained CPU-heavy workloads; avoid ending unfamiliar processes."),
    "ram": ("RAM usage", "%", 90, 80, 3, "Review memory-heavy applications and local model size before closing anything."),
    "disk": ("Project volume usage", "%", 90, 85, 1, "Review free space and back up important data before removing files."),
    "cpu_temp": ("CPU temperature", "C", 85, 75, 3, "Check cooling and compare with the CPU manufacturer's limits."),
    "gpu_temp": ("NVIDIA GPU 0 temperature", "C", 85, 75, 3, "Check cooling and compare with the GPU manufacturer's limits."),
}
MAX_GAP = 12


def valid(value, unit):
    if type(value) not in (int, float):
        return None
    low, high = (0, 100) if unit == "%" else (-40, 150)
    if not low <= value <= high or not isfinite(value):
        return None
    return value


class Diagnostics:
    def __init__(self):
        self.lock = Lock()
        self.last = None
        self.states = {}
        self.events = deque(maxlen=50)
        self.cached = None

    def observe(self, sample):
        with self.lock:
            seq, at = sample["sequence"], sample["sampled_at"]
            if self.last and seq <= self.last[0]:
                return deepcopy(self.cached)
            if self.last and (seq != self.last[0]+1 or not 0 < at-self.last[1] <= MAX_GAP):
                for key, state in self.states.items():
                    if state["status"] == "warning":
                        self.events.appendleft(dict(at=at, metric=key, event="monitoring_gap", value=None))
                self.states.clear()
            self.last = (seq, at)
            values = dict(cpu=sample.get("cpu_percent"), ram=sample.get("ram_percent"),
                          disk=sample.get("disk_percent"), cpu_temp=sample.get("cpu_temperature_c"),
                          gpu_temp=(sample.get("gpu") or {}).get("temperature_c"))
            checks = []
            for key, (label, unit, high, low, required, advice) in RULES.items():
                state = self.states.setdefault(key, dict(status="unavailable", high=0, low=0))
                prior = state["status"]
                value = valid(values[key], unit)
                event = None
                if value is None:
                    state.update(status="unavailable", high=0, low=0)
                    if prior == "warning":
                        event = "sensor_unavailable"
                elif prior == "warning":
                    state["low"] = state["low"]+1 if value <= low else 0
                    if state["low"] >= 2:
                        state.update(status="normal", high=0, low=0)
                        event = "recovered"
                elif value >= high:
                    state["high"] += 1
                    state["low"] = 0
                    if state["high"] >= required:
                        state["status"] = "warning"
                        event = "warning"
                    else:
                        state["status"] = "observing"
                else:
                    state.update(status="normal", high=0, low=0)
                if event:
                    self.events.appendleft(dict(at=at, metric=key, event=event, value=value))
                checks.append(dict(metric=key, label=label, unit=unit, value=value,
                                   status=state["status"], threshold=high, recovery_threshold=low,
                                   required_samples=required,
                                   advice=advice if state["status"] == "warning" else None))
            self.cached = dict(sampled_at=at, sequence=seq, checks=checks,
                               warnings=sum(c["status"]=="warning" for c in checks),
                               history=list(self.events))
            return deepcopy(self.cached)


def local_service_check(connect=socket.create_connection):
    """Explicit loopback TCP probe only, not a proof of Ollama identity or readiness."""
    try:
        with connect(("127.0.0.1", 11434), timeout=0.5):
            return "Port 11434 accepts TCP connections; check Offline AI for model availability."
    except OSError:
        return "Port 11434 did not accept a TCP connection; check whether local Ollama is running."


monitor = Diagnostics()
