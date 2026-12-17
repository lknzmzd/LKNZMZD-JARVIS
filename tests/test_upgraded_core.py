import pytest
from jarvis.memory import semantic_memory
from jarvis.intelligence.agent_brain import brain_status, think
from jarvis.memory.semantic_memory import remember_fact, search_memory, semantic_memory_summary
from skill_registry import registry_summary


@pytest.fixture(autouse=True)
def isolated_legacy_memory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(semantic_memory, 'MEMORY_FILE', tmp_path / 'semantic_memory.json')
    monkeypatch.setenv('JARVIS_AI_PROVIDER', 'offline')
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    monkeypatch.delenv('NVIDIA_API_KEY', raising=False)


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
