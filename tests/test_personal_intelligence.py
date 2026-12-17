import ast
import json
from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest
import personal_intelligence as pi
import assistant
from jarvis.intelligence import local_inference
import operator_auth


@pytest.fixture(autouse=True)
def isolated_db(tmp_path,monkeypatch):
    monkeypatch.setattr(pi,'DB_PATH',tmp_path/'personal.sqlite3')


def command(text, user='Alex'):
    with pi.operator_scope({'name':user} if user else None):
        return pi.personal_command(text)


def chat(text,user='Alex',answer='A clear explanation.'):
    ask=MagicMock(return_value=answer)
    with pi.operator_scope({'name':user} if user else None):
        result=pi.contextual_text(text,ask=ask)
    return result,ask.call_args.args[0]


def test_legacy_unsigned_preserved():
    assert command('Where is my screwdriver?',None) is None
    assert command('Remember that I left my screwdriver on the table',None) is None
    assert 'Sign in' in command('show personal memory',None)


def test_location_update_and_isolation():
    assert 'Saved locally' in command('JARVIS, remember that I left my screwdriver on the table.')
    assert 'on the table' in command('Where is my screwdriver?')
    assert 'no saved personal location' in command('Where is my screwdriver?', 'Jordan')
    assert 'Already saved' in command('Remember that I left my screwdriver on the table')
    command('Remember that I left my screwdriver in the drawer')
    assert 'in the drawer' in command('Where is my screwdriver?')
    with pi.db() as conn:
        assert conn.execute('select count(*) from facts').fetchone()[0]==1


def test_general_fact_recall_and_delete():
    command('Remember that I prefer concise answers')
    assert 'concise answers' in command('recall: concise')
    assert 'No matching' in command('recall: concise','Jordan')
    ident=command('show personal memory').split()[0]
    assert 'No matching' in command('forget fact: '+ident,'Jordan')
    assert 'deleted' in command('forget fact: '+ident)
    assert 'No matching' in command('recall: concise')


def test_no_credentials():
    assert 'Do not store' in command('Remember that my password is in the drawer')
    assert 'Do not store' in command('Remember that my API key is nvapi-1234567890123456')
    assert 'No personal facts' in command('show personal memory')


def test_scope_reset():
    with pi.operator_scope({'name':'Alex'}):
        assert pi.scope_active()
    assert not pi.scope_active()


def test_history_disabled_default():
    _,payload=chat('Explain recursion')
    assert payload=='Explain recursion'
    assert 'No personal conversation' in command('conversation history')


def test_history_enabled_no_cloud_context():
    command('enable conversation history')
    chat('Explain recursion',answer='Recursion calls itself.')
    _,payload=chat('Give me an example')
    assert payload=='Give me an example'
    assert 'Recursion calls itself.' in command('conversation history')
    assert 'No personal conversation' in command('conversation history','Jordan')


def test_cloud_opt_in_only_after_history():
    assert 'first' in command('enable cloud conversation context')
    command('enable conversation history')
    command('enable cloud conversation context')
    chat('Explain recursion',answer='Recursion calls itself.')
    command('Remember that I prefer concise answers')
    _,payload=chat('Give me an example')
    assert 'Recursion calls itself.' in payload and 'Give me an example' in payload
    assert 'concise answers' not in payload
    _,other=chat('Give me an example','Jordan')
    assert other=='Give me an example'
    command('disable cloud conversation context')
    assert chat('Now show code')[1]=='Now show code'


def test_private_prompt_never_sent():
    ask=MagicMock()
    with pi.operator_scope({'name':'Alex'}):
        with pytest.raises(RuntimeError): pi.contextual_text('my api key is abc',ask=ask)
    ask.assert_not_called()


def test_private_response_not_saved():
    command('enable conversation history')
    chat('Explain recursion',answer='Example token nvapi-1234567890123456')
    assert 'No personal conversation' in command('conversation history')


def test_context_budget():
    command('enable conversation history'); command('enable cloud conversation context')
    for i in range(5): chat(f'Question {i}', answer='a'*2000)
    _,payload=chat('next')
    assert len(payload)<=pi.MAX_CONTEXT_CHARS
    assert 'Question 0' not in payload


def test_retention_and_clear():
    with patch.object(pi,'MAX_TURNS',3):
        command('enable conversation history')
        for i in range(5): chat(f'Question {i}')
    with pi.db() as conn:
        assert conn.execute('select count(*) from turns').fetchone()[0]==3
    command('clear conversation history confirm')
    assert 'No personal conversation' in command('conversation history')
    assert 'history: off' in command('personal memory status')


def test_db_error_does_not_acknowledge(tmp_path, monkeypatch):
    path=tmp_path/'bad.sqlite3'; path.write_text('broken')
    monkeypatch.setattr(pi,'DB_PATH',path)
    assert 'unavailable' in command('Remember that I left my screwdriver on the table')
    assert path.read_text()=='broken'


def test_persistent_reopen():
    command('Remember that I left my screwdriver on the table')
    # Each operation independently opens and closes the SQLite connection.
    assert 'on the table' in command('Where is my screwdriver?')


def test_usage_metrics_without_content():
    pi.record_usage('nvidia','model','text','success',2.5,50,100)
    pi.record_usage('nvidia','model','text','APITimeoutError',5)
    report=pi.usage_report()
    assert '1/2 successful' in report and '3.75s' in report and '50/100' in report
    with pi.db() as conn:
        fields={row['name'] for row in conn.execute('pragma table_info(usage)')}
    assert not {'prompt','question','answer','image','api_key'} & fields


def test_explicit_chat_bypasses_legacy_tools():
    with patch.object(assistant,'ask_text',return_value='A clear answer.') as ask, patch.object(assistant,'last_text_provider',return_value='nvidia'):
        assert 'Nemotron 3 Ultra' in command('chat: Explain recursion')
        assert ask.call_args.args[0]=='Explain recursion'
        assert 'blocked' in command('chat: show my camera')
        assert ask.call_count==1


def test_local_model_disabled(monkeypatch):
    monkeypatch.delenv('JARVIS_OLLAMA_MODEL',raising=False)
    assert 'not configured' in command('local chat: test')


def test_local_model_loopback_only(monkeypatch):
    monkeypatch.setenv('JARVIS_OLLAMA_MODEL','example:3b')
    with patch.object(local_inference.httpx,'Client') as client, patch.object(assistant,'ask_text') as cloud:
        mock=client.return_value.__enter__.return_value
        mock.get.return_value.json.return_value={'models':[{'name':'example:3b'}]}
        mock.post.return_value.json.return_value={'done':True,'done_reason':'stop','message':{'content':'Local answer'},'prompt_eval_count':10,'eval_count':3}
        assert 'Local answer' in command('local chat: test')
        assert client.call_args.kwargs['base_url']=='http://127.0.0.1:11434'
        assert client.call_args.kwargs['trust_env'] is False
        assert client.call_args.kwargs['follow_redirects'] is False
        cloud.assert_not_called()


def test_remote_model_rejected(monkeypatch):
    monkeypatch.setenv('JARVIS_OLLAMA_MODEL','example:3b')
    with patch.object(local_inference.httpx,'Client') as client:
        mock=client.return_value.__enter__.return_value
        mock.get.return_value.json.return_value={'models':[{'name':'example:3b','remote_host':'example.com'}]}
        assert 'not listed' in command('local chat: test')
        mock.post.assert_not_called()


def test_no_token_in_session_summary(tmp_path, monkeypatch):
    # Exercise the actual RC3 SQLite store and credential validation instead
    # of mocking the removed legacy JSON loader.
    from identity_manager import add_identity
    from jarvis.auth.auth_session_store import token_digest
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(operator_auth, "emit_event", MagicMock())
    monkeypatch.setattr(operator_auth, "start_user_session", MagicMock())
    add_identity("Alex", "owner")
    data = operator_auth.load_operator_auth()
    pin = "Synthetic-summary-passphrase-42"
    stored = operator_auth._secure_pin_hash(pin)
    data["operators"]["alex"]["pin_hash"] = stored
    operator_auth.save_operator_auth(data)
    session = operator_auth.login_operator("Alex", pin)
    assert session is not None
    token = session["token"]
    assert operator_auth.get_session(token) == session
    result = operator_auth.session_summary()
    assert result["available"] is True
    assert result["count"] == 1
    assert len(result["items"]) == 1
    item = result["items"][0]
    assert item == {k: v for k, v in session.items() if k != "token"}
    encoded = json.dumps(result)
    for private in (token, token_digest(token), stored,
                    operator_auth._credential_tag(data["operators"]["alex"])):
        assert private not in encoded
    assert operator_auth.logout_operator(token)
    assert operator_auth.session_summary()["count"] == 0


def test_new_pin_and_legacy_compatibility():
    h=operator_auth._secure_pin_hash('new-demo-test-pin')
    assert h.startswith('pbkdf2_sha256$')
    assert operator_auth._verify_pin('new-demo-test-pin',h)
    assert not operator_auth._verify_pin('wrong',h)
    assert operator_auth._verify_pin('legacy-pin',operator_auth._hash_pin('legacy-pin'))


def test_dashboard_wrapper_and_invalid_session_fail_closed():
    tree=ast.parse(Path('dashboard.py').read_text(encoding='utf-8'))
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='_run_personal_dashboard_command')
    legacy=MagicMock(return_value={'route':'legacy'})
    verified=MagicMock(return_value={'name':'Alex'})
    env={'operator_scope':pi.operator_scope,'personal_command':pi.personal_command,'validate_conversation':pi.validate_conversation,'has_request_context':lambda:False,'_verified_personal_session':verified,'_run_dashboard_command':legacy}
    exec(compile(ast.Module(body=[node],type_ignores=[]),'dashboard.py','exec'),env)
    run=env[node.name]
    assert run('Remember that I left my screwdriver on the table')['route']=='personal_intelligence'
    assert 'on the table' in run('Where is my screwdriver?')['result']
    legacy.assert_not_called()
    assert run('Open camera and describe what you see')['route']=='legacy'
    verified.side_effect=PermissionError('expired')
    legacy.reset_mock()
    assert run('Where is my screwdriver?')['route']=='auth_required'
    legacy.assert_not_called()


def test_fresh_process_personal_recall():
    import subprocess,sys,os
    command('Remember that I left my screwdriver on the table')
    program = "from pathlib import Path; import os, personal_intelligence as p; p.DB_PATH=Path(os.environ['PI_TEST_DB']); exec(\"with p.operator_scope({'name':'Alex'}):\\n print(p.personal_command('Where is my screwdriver?'))\")"
    result=subprocess.run([sys.executable,'-c',program],env={**os.environ,'PI_TEST_DB':str(pi.DB_PATH)},capture_output=True,text=True,check=True,timeout=10)
    assert 'on the table' in result.stdout


def test_real_text_provider_usage_recorded(monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setenv('NVIDIA_API_KEY','fake-key')
    monkeypatch.setenv('JARVIS_AI_PROVIDER','nvidia')
    with patch.object(assistant,'OpenAI') as sdk:
        sdk.return_value.__enter__.return_value.chat.completions.create.return_value=SimpleNamespace(choices=[SimpleNamespace(finish_reason='stop',message=SimpleNamespace(content='Answer'))],usage=SimpleNamespace(prompt_tokens=5,completion_tokens=7))
        assert assistant.ask_text('Explain recursion')=='Answer'
    assert '5/7' in pi.usage_report()
