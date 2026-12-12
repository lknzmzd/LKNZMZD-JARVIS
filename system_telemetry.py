"""Read-only, bounded host telemetry. No network calls, identifiers or persistence."""
from copy import deepcopy
from math import isfinite
from pathlib import Path
from threading import Lock
from time import monotonic, time

try:
    import psutil
except ImportError:
    psutil = None
try:
    import pynvml
except ImportError:
    pynvml = None


def number(value, lower=0, upper=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not isfinite(value) or value < lower or (upper is not None and value > upper):
        return None
    return round(value, 2)


def safe(call):
    try:
        return call()
    except Exception:
        return None


def cpu_counters(cpu):
    values = cpu._asdict()
    total = sum(v for k, v in values.items() if k not in ('guest', 'guest_nice'))
    idle = values.get('idle', 0) + values.get('iowait', 0)
    return total, idle


def cpu_percent(previous, current):
    if previous is None or current is None:
        return None
    total, idle = current[0]-previous[0], current[1]-previous[1]
    if total <= 0 or idle < 0 or idle > total:
        return None
    return number(100*(total-idle)/total, 0, 100)


def network_rates(previous, current, seconds):
    if previous is None or current is None or seconds <= 0:
        return None, None
    sent, received = current[0]-previous[0], current[1]-previous[1]
    if sent < 0 or received < 0:
        return None, None
    return number(sent/seconds), number(received/seconds)


def cpu_temperature(api):
    sensors = api.sensors_temperatures()
    # Do not mislabel unrelated board, drive or battery sensors as CPU.
    values = [number(entry.current, -40, 150)
              for key, entries in sensors.items()
              if key.lower() in ('coretemp', 'k10temp', 'zenpower', 'cpu_thermal')
              for entry in entries]
    return max((v for v in values if v is not None), default=None)


def gpu_sample(api):
    result = {'count': None, 'index': None, 'percent': None, 'temperature_c': None,
              'memory_used_bytes': None, 'memory_total_bytes': None}
    if api is None:
        return result
    initialized = False
    try:
        api.nvmlInit()
        initialized = True
        result['count'] = number(api.nvmlDeviceGetCount())
        if not result['count']:
            return result
        handle = api.nvmlDeviceGetHandleByIndex(0)
        result['index'] = 0
        result['percent'] = safe(lambda: number(api.nvmlDeviceGetUtilizationRates(handle).gpu, 0, 100))
        result['temperature_c'] = safe(lambda: number(api.nvmlDeviceGetTemperature(handle, api.NVML_TEMPERATURE_GPU), -40, 150))
        memory = safe(lambda: api.nvmlDeviceGetMemoryInfo(handle))
        if memory is not None:
            result['memory_used_bytes'] = number(memory.used)
            result['memory_total_bytes'] = number(memory.total)
    except Exception:
        pass
    finally:
        if initialized:
            safe(api.nvmlShutdown)
    return result


class Telemetry:
    """One process-wide cached sample; independent of browser and request thread."""
    def __init__(self, os_api=psutil, gpu_api=pynvml, clock=monotonic, wall=time, cache_seconds=2.0):
        self.os_api, self.gpu_api = os_api, gpu_api
        self.clock, self.wall, self.cache_seconds = clock, wall, cache_seconds
        self.lock = Lock()
        self.previous_cpu = self.previous_net = self.previous_time = None
        self.cached = None
        self.last = None
        self.sequence = 0

    def snapshot(self):
        with self.lock:
            now = self.clock()
            if self.cached is not None and 0 <= now-self.last < self.cache_seconds:
                return deepcopy(self.cached)
            api = self.os_api
            cpu = net = memory = disk = battery = None
            if api is not None:
                cpu = safe(lambda: cpu_counters(api.cpu_times()))
                net = safe(lambda: api.net_io_counters(nowrap=False))
                net = safe(lambda: (net.bytes_sent, net.bytes_recv)) if net is not None else None
                memory = safe(lambda: api.virtual_memory())
                disk = safe(lambda: api.disk_usage(str(Path(__file__).resolve().parent)))
                battery = safe(lambda: api.sensors_battery())
            elapsed = now-self.previous_time if self.previous_time is not None else 0
            tx, rx = network_rates(self.previous_net, net, elapsed)
            self.sequence += 1
            self.cached = {
                'sequence': self.sequence, 'sampled_at': self.wall(),
                'scope': 'JARVIS server host', 'os_collector': api is not None,
                'cpu_percent': cpu_percent(self.previous_cpu, cpu),
                'cpu_logical_count': safe(lambda: number(api.cpu_count())) if api else None,
                'cpu_temperature_c': safe(lambda: cpu_temperature(api)) if api else None,
                'ram_percent': safe(lambda: number(memory.percent, 0, 100)),
                'ram_total_bytes': safe(lambda: number(memory.total)),
                'ram_available_bytes': safe(lambda: number(memory.available)),
                'disk_percent': safe(lambda: number(disk.percent, 0, 100)),
                'disk_total_bytes': safe(lambda: number(disk.total)),
                'disk_free_bytes': safe(lambda: number(disk.free)),
                'battery_percent': safe(lambda: number(battery.percent, 0, 100)),
                'battery_plugged': safe(lambda: bool(battery.power_plugged)) if battery is not None else None,
                'process_count': safe(lambda: len(api.pids())) if api else None,
                'host_uptime_seconds': safe(lambda: number(self.wall()-api.boot_time())) if api else None,
                'tx_bytes_per_second': tx, 'rx_bytes_per_second': rx,
                'gpu': gpu_sample(self.gpu_api),
            }
            self.previous_cpu, self.previous_net, self.previous_time = cpu, net, now
            self.last = now
            return deepcopy(self.cached)


collector = Telemetry()
