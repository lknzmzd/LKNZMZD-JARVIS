import ast
import json
from pathlib import Path
from unittest.mock import patch
import pytest
import memory
from jarvis.memory.object_location_memory import answer_object_location as answer

@pytest.fixture(autouse=True)
def local_store(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, 'DATA_DIR', str(tmp_path))
    monkeypatch.setattr(memory, 'MEMORY_FILE', str(tmp_path / 'memory.json'))
    return tmp_path / 'memory.json'


def test_original_legacy_note():
    memory.remember_note('I left my screwdriver on the table.')
    assert 'on the table' in answer('Where is my screwdriver?')
    assert 'not verified' in answer('Where is my screwdriver?')


def test_exact_reported_conversation():
    assert answer('JARVIS, remember that I left my screwdriver on the table.') == 'Saved locally: your screwdriver was last reported on the table.'
    assert 'on the table' in answer('Where is my screwdriver?')


def test_update_and_dedup():
    answer('Remember that I left my screwdriver on the table')
    assert 'Already saved' in answer('Remember that I left my screwdriver on the table')
    assert len(memory.get_notes()) == 1
    answer('Remember that my screwdriver is in the drawer')
    assert 'in the drawer' in answer('Where did I leave my screwdriver?')
    answer('Remember that I left my screwdriver on the table')
    assert 'on the table' in answer('Where is my screwdriver?')
    assert len(memory.get_notes()) == 3


def test_distinct_objects():
    answer('Remember that I left my red screwdriver under the desk')
    answer('Remember that I left my screwdriver on the table')
    assert 'under the desk' in answer('Where is my RED screwdriver?')
    assert 'on the table' in answer('Where is my screwdriver?')


def test_missing_location():
    assert 'no saved location' in answer('Where is my hammer?')


def test_reopen_disk(local_store):
    answer('Remember that I left my notebook on the table')
    with patch.object(memory, 'remember_note', side_effect=AssertionError('unexpected write')):
        assert 'on the table' in answer('Where is my notebook?')
    assert json.loads(local_store.read_text())['notes']


def test_legacy_string_note(local_store):
    local_store.write_text(json.dumps({'notes':['I put my keys in the drawer']}))
    assert 'in the drawer' in answer('Where are my keys?')


def test_does_not_invent_observations():
    memory.remember_note('I might have left my screwdriver on the table')
    assert 'no saved location' in answer('Where is my screwdriver?')


def test_unrelated_routes_preserved():
    for query in ('Open camera and describe what you see', 'What color is my shirt?', 'Who am I?', 'Where is my last screenshot?', 'Where is my nearest hospital?', 'Where is my screwdriver in this image?', 'remember person John', 'Where is Berlin?', 'Remember that I like coffee'):
        assert answer(query) is None, query


def test_corruption_does_not_overwrite(local_store):
    local_store.write_text('broken json')
    assert 'could not' in answer('Remember that I left my screwdriver on the table')
    assert local_store.read_text() == 'broken json'
    assert 'could not' in answer('Where is my screwdriver?')


def test_failed_write_not_acknowledged():
    with patch.object(memory, 'remember_note', return_value=False):
        assert 'could not' in answer('Remember that I left my screwdriver on the table')


def test_existing_clear_notes():
    answer('Remember that I left my screwdriver on the table')
    memory.clear_notes()
    assert 'no saved location' in answer('Where is my screwdriver?')


def _isolated_function(file, name):
    # Exercise exact production entry-point code without optional Flask/SDK imports.
    tree = ast.parse(Path(file).read_text(encoding='utf-8'))
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    env = {'answer_object_location':answer}
    exec(compile(ast.Module(body=[node],type_ignores=[]), file, 'exec'),env)
    return env[name]


def test_dashboard_route_precedes_every_other_handler():
    run = _isolated_function('dashboard.py','_run_dashboard_command')
    assert run('JARVIS, remember that I left my screwdriver on the table.')['route'] == 'local_object_memory'
    result = run('Where is my screwdriver?')
    assert result['route'] == 'local_object_memory'
    assert 'on the table' in result['result']


def test_brain_route_precedes_cloud():
    think = _isolated_function('jarvis/intelligence/agent_brain.py','think')
    assert 'Saved locally' in think('Remember that I left my screwdriver on the table')
    assert 'on the table' in think('Where is my screwdriver?')


def test_fresh_process_recall(local_store):
    import os
    import subprocess
    import sys
    answer('Remember that I left my screwdriver on the table')
    program = "import os, memory; memory.MEMORY_FILE = os.environ['TEST_MEMORY_FILE']; from jarvis.memory.object_location_memory import answer_object_location; print(answer_object_location('Where is my screwdriver?'))"
    result = subprocess.run([sys.executable, '-c', program], env={**os.environ,'TEST_MEMORY_FILE':str(local_store)}, capture_output=True, text=True, check=True, timeout=10)
    assert 'on the table' in result.stdout
