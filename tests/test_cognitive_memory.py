import json
import sqlite3
from unittest.mock import Mock
import pytest
import personal_intelligence as pi

A={'name':'Alex'}; B={'name':'Other'}
@pytest.fixture(autouse=True)
def db_path(tmp_path,monkeypatch):
    monkeypatch.setattr(pi,'DB_PATH',tmp_path/'personal.sqlite3')

def cmd(text,owner=A,thread='main'):
    with pi.operator_scope(owner,thread): return pi.personal_command(text)

def test_legacy_db_migration(tmp_path):
    with sqlite3.connect(pi.DB_PATH) as c:
        c.execute('CREATE TABLE facts(id INTEGER PRIMARY KEY,owner TEXT NOT NULL,kind TEXT NOT NULL,subject TEXT NOT NULL,value TEXT NOT NULL,updated REAL NOT NULL,UNIQUE(owner,kind,subject))')
        c.execute('INSERT INTO facts VALUES (2,?,?,?,?,?)',('alex','location','screwdriver','in the drawer',12345))
    assert 'in the drawer' in cmd('Where is my screwdriver?')
    assert pi.personal_fact_history(A,2)['revisions']==[]
    cmd('Remember that I left my screwdriver on the table.')
    assert pi.personal_fact_history(A,2)['revisions'][0]['value']=='in the drawer'

def test_location_revision_stable_id_and_truthfulness():
    assert '(#1)' in cmd('Remember that I left my screwdriver on the table.')
    assert '(#1)' in cmd('Remember that I left my screwdriver in the drawer.')
    assert 'Already saved' in cmd('Remember that I left my screwdriver in the drawer.')
    history=pi.personal_fact_history(A,1)
    assert history['current'].endswith('in the drawer') and len(history['revisions'])==1
    assert history['revisions'][0]['value']=='on the table'
    assert 'not verified' in cmd('Where is my screwdriver?')
    assert 'Previous: on the table' in cmd('fact history: 1')

def test_profile_updates_and_no_cloud():
    assert '(#1)' in cmd('Remember profile: Project | JARVIS')
    assert '(#1)' in cmd('remember profile: project | Warehouse Pet')
    assert 'Warehouse Pet' in cmd('profile: PROJECT')
    assert 'Warehouse Pet' in cmd('What is my project?')
    assert 'JARVIS' in cmd('fact history: 1')
    ask=Mock(return_value='Answer')
    with pi.operator_scope(A):pi.contextual_text('Explain recursion',ask=ask)
    assert 'Warehouse Pet' not in str(ask.call_args)

def test_graph_two_hops_only_and_no_cross_owner():
    cmd('remember relation: JARVIS | uses | Nemotron')
    cmd('remember relation: Nemotron | developed by | NVIDIA')
    cmd('remember relation: NVIDIA | unrelated third hop | other')
    cmd('remember relation: JARVIS | private fact | forbidden', B)
    result=cmd('memory graph: JARVIS')
    assert 'hop 1' in result and 'hop 2' in result
    assert 'NVIDIA' in result and 'third hop' not in result and 'forbidden' not in result
    assert 'No matching' in cmd('memory graph: JARVIS',{'name':'Third'})

def test_relation_correction_and_reverse_search():
    cmd('remember relation: JARVIS | uses | model-a')
    cmd('remember relation: JARVIS | uses | model-b')
    assert 'model-a' not in cmd('memory graph: JARVIS')
    assert 'jarvis' in cmd('memory graph: model-b')
    assert 'model-a' in cmd('fact history: 1')

def test_ranked_retrieval_exact_and_account_isolation():
    cmd('remember profile: project | robotics')
    cmd('remember relation: JARVIS | uses | robotics controller')
    cmd('remember profile: project | robotics secret',B) # rejected credential term
    cmd('remember profile: project | robotics other',B)
    assert len(pi.personal_facts(A,'robotics'))==2
    assert len(pi.personal_facts(B,'robotics'))==1
    assert 'other' not in cmd('search memory: robotics')
    assert pi.personal_facts(A,'nonexistent')==[]

def test_requires_auth_and_rejects_malformed_or_credentials():
    for c in ('remember profile: a | b','remember relation: a | b | c','profile: a','memory graph: a','fact history: 1','search memory: a'):
        assert 'Sign in' in cmd(c,None)
    assert 'fields separated' in cmd('remember relation: a | b')
    assert 'Do not store' in cmd('remember profile: API key | example')
    assert 'Do not store' in cmd('remember relation: a | uses | nvapi-1234567890')
    assert pi.personal_facts(A)==[]

def test_forget_cascades_and_cannot_access_other_owner():
    cmd('remember profile: city | first');cmd('remember profile: city | second')
    assert not pi.personal_forget(B,1)
    with pytest.raises(PermissionError):pi.personal_fact_history(B,1)
    assert pi.personal_forget(A,1)
    with pi.db() as c:assert c.execute('SELECT COUNT(*) FROM fact_revisions').fetchone()[0]==0
    cmd('remember profile: city | third')
    assert pi.personal_facts(A)[0]['id']>1
    assert pi.personal_fact_history(A,pi.personal_facts(A)[0]['id'])['revisions']==[]

def test_clear_removes_all_revisions_only_for_owner():
    for owner in (A,B):
        cmd('remember profile: city | first',owner);cmd('remember profile: city | second',owner)
    cmd('clear personal memory confirm')
    assert pi.personal_facts(A)==[] and len(pi.personal_facts(B))==1
    with pi.db() as c: assert c.execute('SELECT COUNT(*) FROM fact_revisions').fetchone()[0]==1

def test_revision_limit():
    for i in range(15):cmd(f'remember profile: project | project-{i}')
    history=pi.personal_fact_history(A,1)
    assert len(history['revisions'])==10 and history['revisions'][0]['value']=='project-13'

def test_conversation_rename_delete_no_cross_account():
    thread=pi.create_conversation(A,'First')['id']; cmd('enable conversation history')
    with pi.operator_scope(A,thread): pi.contextual_text('Explain recursion',ask=lambda *a,**k:'An answer')
    for owner in (None,B):
        with pytest.raises(PermissionError):pi.manage_conversation(owner,thread,title='Other')
        with pytest.raises(PermissionError):pi.manage_conversation(owner,thread,delete=True)
    assert pi.manage_conversation(A,thread,title='Second')['title']=='Second'
    with pytest.raises(ValueError):pi.manage_conversation(A,thread,title=' ')
    with pytest.raises(PermissionError):pi.manage_conversation(A,'main',delete=True)
    assert len(pi.conversation_turns(A,thread))==1
    pi.manage_conversation(A,thread,delete=True)
    with pytest.raises(PermissionError):pi.conversation_turns(A,thread)
    with pi.db() as c:assert c.execute('SELECT COUNT(*) FROM turns').fetchone()[0]==0

def test_inflight_conversation_delete_cannot_resurrect_turn():
    thread=pi.create_conversation(A,'First')['id'];cmd('enable conversation history')
    def ask(*a,**k):
        pi.manage_conversation(A,thread,delete=True)
        return 'An answer'
    with pi.operator_scope(A,thread):pi.contextual_text('Explain recursion',ask=ask)
    with pi.db() as c:
        assert c.execute('SELECT COUNT(*) FROM turns').fetchone()[0]==0
        assert c.execute('SELECT COUNT(*) FROM turn_conversations').fetchone()[0]==0

def test_conversation_privacy_override_never_enables_global():
    cmd('enable conversation history');cmd('enable cloud conversation context')
    thread=pi.create_conversation(A,'Private context')['id']
    def ask(query, t):
        call=Mock(return_value='Example answer')
        with pi.operator_scope(A,t):pi.contextual_text(query,ask=call)
        return call.call_args.args[0]
    ask('Explain robotics',thread);ask('Explain recursion','main')
    assert 'Explain robotics' in ask('Give an example',thread)
    assert 'off' in cmd('pause cloud context for this conversation',thread=thread)
    assert ask('Give a new example',thread)=='Give a new example'
    assert 'Explain recursion' in ask('Give an example','main')
    assert 'on' in cmd('resume cloud context for this conversation',thread=thread)
    assert 'Give a new example' in ask('One more example',thread)
    cmd('disable cloud conversation context')
    assert 'off' in cmd('resume cloud context for this conversation',thread=thread)
    assert ask('Explain loops',thread)=='Explain loops'
