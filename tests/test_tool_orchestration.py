import pytest
from unittest.mock import patch
import tool_orchestration as workflow


def run(command):
    return workflow.dispatch_workflow('tool workflow ' + command, authenticated=True)


def test_unrelated_command():
    assert workflow.dispatch_workflow('Explain recursion') is None


def test_requires_session():
    with patch.object(workflow, '_run_tool') as tool:
        assert workflow.dispatch_workflow('tool workflow run: time')['workflow_status'] == 'auth_required'
        tool.assert_not_called()


def test_preview_never_executes():
    with patch.object(workflow, '_run_tool') as tool:
        result = run('plan: system; calculate 17*19; calculate $prev/2')
        assert result['workflow_status'] == 'planned'
        assert len(result['workflow_steps']) == 3
        tool.assert_not_called()


def test_calculation_chain():
    result = run('run: calculate 17*19; calculate $prev/2; time')
    assert result['workflow_status'] == 'completed'
    assert [s['result'] for s in result['workflow_steps'][:2]] == ['323', '161.5']
    assert all(s['duration_ms'] >= 0 for s in result['workflow_steps'])


@pytest.mark.parametrize('bad', ['time; unlock door', 'system; write file', 'disk /etc',
    'calculate 2**10000000', 'calculate __import__("os")', 'calculate $prev+1',
    'calculate 1; time; calculate $prev', 'time;;disk', 'time;' * 6 + 'time', 'time ' + 'x'*601])
def test_validation_before_execution(bad):
    with patch.object(workflow, '_run_tool') as tool:
        assert run('run: ' + bad)['workflow_status'] == 'invalid'
        tool.assert_not_called()


def test_stop_after_failure():
    result = run('run: calculate 1/0; time; disk')
    assert result['workflow_status'] == 'failed'
    assert [s['status'] for s in result['workflow_steps']] == ['failed', 'skipped', 'skipped']


def test_bounds_intermediate_value():
    assert run('run: calculate 999999999999999*999')['workflow_status'] == 'failed'


def test_malformed_prefix_never_falls_through():
    assert run('run time')['workflow_status'] == 'invalid'


def test_missing_battery_module_stops_workflow():
    with patch.dict('sys.modules', {'psutil': None}):
        result = run('run: battery; time')
    assert [s['status'] for s in result['workflow_steps']] == ['failed', 'skipped']


def test_system_disk_are_local_and_do_not_return_paths():
    result = run('run: system; disk')
    assert result['workflow_status'] == 'completed'
    assert 'Platform:' in result['workflow_steps'][0]['result']
    assert 'GiB free' in result['workflow_steps'][1]['result']
