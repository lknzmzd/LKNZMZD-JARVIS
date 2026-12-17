import json
from unittest.mock import Mock
import pytest
from jarvis.intelligence.agent_council import run_council, Busy, _LOCK, MAX_RESPONSE

BODY = dict(role='engineering', question='Review a synthetic design.', model='test-model', consent=True)


def run(body=BODY, invoke=None, authorized=lambda: True, config=lambda: 'test-model'):
    return run_council(body, authorized=authorized, config=config, invoke=invoke)


@pytest.mark.parametrize('changes', [dict(consent=False), dict(consent=1), dict(role='shell'),
    dict(role=[]), dict(question=''), dict(question='x'*2001), dict(model='other'), dict(extra='private')])
def test_invalid_before_calls(changes):
    invoke = Mock()
    with pytest.raises(ValueError):
        run(dict(BODY, **changes), invoke)
    invoke.assert_not_called()


def test_guest_and_busy():
    invoke = Mock()
    with pytest.raises(PermissionError):
        run(invoke=invoke, authorized=lambda: False)
    with _LOCK, pytest.raises(Busy):
        run(invoke=invoke)
    invoke.assert_not_called()


def test_two_exact_calls():
    invoke = Mock(side_effect=['Draft', 'Review'])
    result = run(invoke=invoke)
    assert result['status'] == 'reviewed' and result['calls'] == 2
    assert result['draft'] == 'Draft' and result['review'] == 'Review'
    assert invoke.call_args_list[0].args == (BODY['question'],)
    assert json.loads(invoke.call_args_list[1].args[0]) == dict(question=BODY['question'], specialist='engineering', draft='Draft', draft_truncated=False)
    assert all(c.kwargs['provider']=='nvidia' for c in invoke.call_args_list)


def test_review_failure_returns_draft_without_retry():
    invoke = Mock(side_effect=['Draft', RuntimeError('private error')])
    result = run(invoke=invoke)
    assert result['status'] == 'partial' and result['review'] is None
    assert 'private error' not in str(result) and invoke.call_count == 2


def test_first_failure_no_review_and_lock_released():
    invoke = Mock(side_effect=RuntimeError('failed'))
    with pytest.raises(RuntimeError):
        run(invoke=invoke)
    assert invoke.call_count == 1
    assert run(invoke=Mock(return_value='ok'))['status']=='reviewed'


def test_model_change_stops_review():
    invoke = Mock(return_value='Draft')
    result = run(invoke=invoke, config=Mock(side_effect=['test-model','test-model','different']))
    assert result['status']=='partial' and result['calls']==1 and invoke.call_count==1


def test_revoked_session_stops_review():
    invoke = Mock(return_value='Draft')
    with pytest.raises(PermissionError):
        run(invoke=invoke, authorized=Mock(side_effect=[True,True,False]))
    assert invoke.call_count==1


def test_output_bound_and_review_input():
    invoke=Mock(side_effect=['a'*(MAX_RESPONSE+1),'b'*(MAX_RESPONSE+1)])
    result=run(invoke=invoke)
    assert len(result['draft'])==len(result['review'])==MAX_RESPONSE
    assert result['draft_truncated'] and result['review_truncated']
    assert json.loads(invoke.call_args_list[1].args[0])['draft']==result['draft']


def test_single_pass_budget_and_mode():
    invoke = Mock(return_value='Draft')
    result = run(dict(BODY, mode='single'), invoke)
    assert result['status'] == 'single' and result['mode'] == 'single'
    assert result['calls'] == result['max_calls'] == 1
    assert result['review'] is None and result['elapsed_ms'] >= 0
    invoke.assert_called_once()


@pytest.mark.parametrize('mode', ['auto', None, [], 2])
def test_invalid_mode_no_call(mode):
    invoke = Mock()
    with pytest.raises(ValueError):
        run(dict(BODY, mode=mode), invoke)
    invoke.assert_not_called()


def test_private_question_rejected_before_provider():
    invoke = Mock()
    with pytest.raises(ValueError):
        run(dict(BODY, question='Read my private key'), invoke)
    invoke.assert_not_called()


def test_generated_sensitive_draft_not_resent():
    invoke = Mock(return_value='Example contact: sample@example.test')
    result = run(invoke=invoke)
    assert result['status'] == 'partial' and result['calls'] == 1
    assert result['review'] is None and 'privacy filter' in result['reason']
    invoke.assert_called_once()
