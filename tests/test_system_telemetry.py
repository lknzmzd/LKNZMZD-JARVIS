from collections import namedtuple
from types import SimpleNamespace as NS
from unittest.mock import Mock
import json
import pytest
from system_telemetry import Telemetry, cpu_percent, network_rates, gpu_sample, number


@pytest.mark.parametrize('previous,current,expected', [
    (None, (10, 4), None), ((10, 4), (20, 8), 60),
    ((10, 4), (10, 4), None), ((10, 4), (8, 3), None),
    ((10, 4), (20, 16), None), ((10, 4), (20, 14), 0),
])
def test_cpu(previous, current, expected):
    assert cpu_percent(previous, current) == expected


@pytest.mark.parametrize('previous,current,seconds,expected', [
    (None, (100, 100), 2, (None, None)),
    ((100, 200), (300, 600), 2, (100, 200)),
    ((100, 200), (90, 600), 2, (None, None)),
    ((100, 200), (300, 600), 0, (None, None)),
    ((100, 200), (100, 200), 2, (0, 0)),
])
def test_network(previous, current, seconds, expected):
    assert network_rates(previous, current, seconds) == expected


def test_cache_and_missing_sensors():
    api = Mock()
    Cpu = namedtuple('Cpu', 'user system idle')
    api.cpu_times.side_effect = [Cpu(2, 2, 6), Cpu(6, 4, 10)]
    api.net_io_counters.side_effect = [NS(bytes_sent=100, bytes_recv=200), NS(bytes_sent=500, bytes_recv=1000)]
    api.virtual_memory.return_value = NS(percent=42, total=1000, available=580)
    api.disk_usage.return_value = NS(percent=20, total=100, free=80)
    api.cpu_count.return_value = 8
    api.pids.return_value = [1, 2]
    api.boot_time.return_value = 900
    api.sensors_battery.side_effect = NotImplementedError
    api.sensors_temperatures.side_effect = AttributeError
    clock = [0]
    t = Telemetry(api, None, clock=lambda: clock[0], wall=lambda: 1000)
    first = t.snapshot()
    assert first['cpu_percent'] is None and first['rx_bytes_per_second'] is None
    assert first['ram_percent'] == 42 and first['battery_percent'] is None
    first['gpu']['percent'] = 99
    clock[0] = 1
    assert t.snapshot()['gpu']['percent'] is None
    assert api.cpu_times.call_count == 1
    clock[0] = 4
    second = t.snapshot()
    assert second['cpu_percent'] == 60 and second['tx_bytes_per_second'] == 100
    assert second['rx_bytes_per_second'] == 200 and second['sequence'] == 2
    assert second['process_count'] == 2 and second['host_uptime_seconds'] == 100
    json.dumps(second, allow_nan=False)


def test_optional_os_and_gpu_absence():
    sample = Telemetry(None, None).snapshot()
    assert sample['os_collector'] is False
    assert sample['ram_percent'] is None and sample['gpu']['percent'] is None
    assert sample['disk_percent'] is None


def test_nvml_cleanup_and_first_gpu():
    api = Mock()
    api.nvmlDeviceGetCount.return_value = 2
    api.nvmlDeviceGetUtilizationRates.return_value = NS(gpu=18)
    api.nvmlDeviceGetTemperature.side_effect = RuntimeError
    api.nvmlDeviceGetMemoryInfo.return_value = NS(used=200, total=1000)
    result = gpu_sample(api)
    assert result['count'] == 2 and result['index'] == 0 and result['percent'] == 18
    assert result['temperature_c'] is None and result['memory_used_bytes'] == 200
    api.nvmlDeviceGetHandleByIndex.assert_called_once_with(0)
    api.nvmlShutdown.assert_called_once()


def test_invalid_numbers():
    for value in (True, float('nan'), float('inf'), -1, '12', 101):
        assert number(value, 0, 100) is None
    assert number(0, 0, 100) == 0


def test_missing_sensor_methods_and_partial_data():
    sample = Telemetry(NS(), None).snapshot()
    assert sample['ram_percent'] is None and sample['battery_percent'] is None
    assert sample['cpu_percent'] is None
