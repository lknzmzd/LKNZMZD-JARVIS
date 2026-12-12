from agent_brain import brain_status, think
from semantic_memory import remember_fact, search_memory, semantic_memory_summary
from skill_registry import registry_summary


def test_semantic_memory_roundtrip():
    item = remember_fact('The operator likes concise high-signal answers.', tags=['test'], source='test')
    assert item['id']
    hits = search_memory('concise answers')
    assert hits


def test_registry_and_brain_status():
    registry = registry_summary()
    assert registry['skill_count'] >= 1
    status = brain_status()
    assert 'skills' in status


def test_offline_think_returns_text():
    answer = think('what can you do?')
    assert isinstance(answer, str)
    assert answer.strip()
