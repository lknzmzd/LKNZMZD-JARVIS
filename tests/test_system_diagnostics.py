from unittest.mock import MagicMock
import pytest
from system_diagnostics import Diagnostics, local_service_check, valid


def sample(seq, *, at=None, cpu=25, ram=40, disk=50, cpu_temp=None, gpu_temp=None):
    return dict(sequence=seq, sampled_at=seq*4 if at is None else at,
                cpu_percent=cpu, ram_percent=ram, disk_percent=disk,
                cpu_temperature_c=cpu_temp, gpu=dict(temperature_c=gpu_temp))


def state(result, key):
    return next(c for c in result['checks'] if c['metric']==key)['status']


def test_spike_duplicate_and_out_of_order():
    d=Diagnostics()
    first=d.observe(sample(1,cpu=95))
    assert state(first,'cpu')=='observing'
    assert d.observe(sample(1,cpu=95))==first
    second=d.observe(sample(2,cpu=95))
    assert state(second,'cpu')=='observing'
    assert d.observe(sample(1,cpu=95))==second
    third=d.observe(sample(3,cpu=50))
    assert state(third,'cpu')=='normal' and third['history']==[]


@pytest.mark.parametrize('field,key,value', [('cpu','cpu',95),('ram','ram',95),('cpu_temp','cpu_temp',90),('gpu_temp','gpu_temp',90)])
def test_sustained_warning(field,key,value):
    d=Diagnostics()
    for i in (1,2):
        assert state(d.observe(sample(i,**{field:value})),key)=='observing'
    result=d.observe(sample(3,**{field:value}))
    assert state(result,key)=='warning' and result['warnings']==1
    assert result['history'][0]['event']=='warning'
    assert next(c for c in result['checks'] if c['metric']==key)['advice']


def test_hysteresis():
    d=Diagnostics()
    for i in range(1,4): d.observe(sample(i,cpu=95))
    assert state(d.observe(sample(4,cpu=70)),'cpu')=='warning'
    assert state(d.observe(sample(5,cpu=85)),'cpu')=='warning'
    assert state(d.observe(sample(6,cpu=70)),'cpu')=='warning'
    result=d.observe(sample(7,cpu=70))
    assert state(result,'cpu')=='normal'
    assert [e['event'] for e in result['history']]==['recovered','warning']


def test_disk_immediate_and_recovery():
    d=Diagnostics()
    assert state(d.observe(sample(1,disk=90)),'disk')=='warning'
    assert state(d.observe(sample(2,disk=86)),'disk')=='warning'
    assert state(d.observe(sample(3,disk=85)),'disk')=='warning'
    assert state(d.observe(sample(4,disk=85)),'disk')=='normal'


def test_unavailable_not_recovered():
    d=Diagnostics()
    for i in range(1,4): d.observe(sample(i,gpu_temp=90))
    result=d.observe(sample(4,gpu_temp=None))
    assert state(result,'gpu_temp')=='unavailable'
    assert result['history'][0]['event']=='sensor_unavailable'
    assert state(d.observe(sample(5,gpu_temp=90)),'gpu_temp')=='observing'


@pytest.mark.parametrize('seq,at', [(3,12),(2,30),(2,1)])
def test_gap_resets_streak(seq,at):
    d=Diagnostics()
    d.observe(sample(1,cpu=99))
    assert state(d.observe(sample(seq,at=at,cpu=99)),'cpu')=='observing'


def test_active_gap_is_not_recovery():
    d=Diagnostics()
    d.observe(sample(1,disk=95))
    result=d.observe(sample(2,at=40,disk=20))
    assert result['history'][0]['event']=='monitoring_gap'
    assert state(result,'disk')=='normal'


def test_history_bound_and_defensive_copy():
    d=Diagnostics()
    for i in range(1,100): d.observe(sample(i,disk=95 if i%2 else None))
    result=d.observe(sample(99))
    assert len(result['history'])==50
    result['history'].clear()
    assert len(d.observe(sample(99))['history'])==50


@pytest.mark.parametrize('value', [None,True,float('nan'),float('inf'),-1,101,10**400,'90'])
def test_invalid_percent(value):
    assert valid(value,'%') is None


def test_loopback_probe():
    connect=MagicMock()
    assert 'accepts TCP' in local_service_check(connect)
    connect.assert_called_once_with(('127.0.0.1',11434),timeout=0.5)
    connect.side_effect=OSError('private details')
    result=local_service_check(connect)
    assert 'did not accept' in result and 'private details' not in result
