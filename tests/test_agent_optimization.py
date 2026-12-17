"""Deterministic call-budget and context-isolation evaluations (no real providers)."""
from unittest.mock import Mock
import pytest
from jarvis.intelligence import agent_brain as brain


@pytest.fixture
def stub(monkeypatch):
    for name,value in {
        'answer_object_location':None,'direct_answer':None,'answer_question':{'answered':False},
        'assistant_is_available':True,'contextual_text':'Synthetic answer','last_text_provider':None,
        'scope_active':True,'smart_offline_answer':None,'collect_runtime_health':{},
        'summarize_runtime_health':{},'search_memory':[{'text':'Shared test marker'}],
        'remember_fact':None,'build_brain_context':None,
    }.items():
        monkeypatch.setattr(brain,name,Mock(return_value=value))
    monkeypatch.delenv('JARVIS_OLLAMA_MODEL',raising=False)


def test_success_does_not_build_context_or_read_shared_memory(stub):
    assert brain.think('Explain recursion') == 'Synthetic answer'
    brain.contextual_text.assert_called_once()
    brain.build_brain_context.assert_not_called()
    brain.collect_runtime_health.assert_not_called()
    brain.search_memory.assert_not_called()
    brain.remember_fact.assert_not_called()


def test_direct_answer_uses_zero_provider_calls(stub):
    brain.direct_answer.return_value='42'
    assert brain.think('Calculate 6 * 7') == '42'
    brain.contextual_text.assert_not_called()
    brain.collect_runtime_health.assert_not_called()


def test_cloud_failure_does_not_expose_shared_memory(stub):
    brain.contextual_text.side_effect=RuntimeError('Synthetic error detail')
    answer=brain.think('Explain recursion')
    assert 'Cloud brain is unavailable' in answer
    assert 'Shared test marker' not in answer and 'Synthetic error detail' not in answer
    brain.search_memory.assert_not_called()


def test_private_query_never_uses_cloud_or_shared_memory(stub):
    brain.scope_active.return_value=False
    answer=brain.think('Explain my personal preferences')
    brain.contextual_text.assert_not_called()
    brain.search_memory.assert_not_called()
    assert 'Shared test marker' not in answer
