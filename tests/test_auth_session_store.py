import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from unittest.mock import Mock
import pytest
import operator_auth as auth
from identity_manager import add_identity,set_identity_role
from jarvis.auth.auth_session_store import SessionStore,MAX_PER_OWNER

PIN="Synthetic-session-test-42"


@pytest.fixture(autouse=True)
def isolated(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(auth,"emit_event",Mock())
    monkeypatch.setattr(auth,"start_user_session",Mock())
    for name in ("alice","bob"):
        add_identity(name,"owner")
    data=auth.load_operator_auth()
    for name in ("alice","bob"):
        data["operators"][name]["pin_hash"]=auth._secure_pin_hash(PIN)
    auth.save_operator_auth(data)


def test_no_legacy_token_or_raw_token_persistence():
    import json
    from pathlib import Path
    old={"sessions":[{"token":"x"*32,"name":"alice","role":"owner","expires_at":9999999999,"status":"active"}]}
    Path("data/operator_sessions.json").write_text(json.dumps(old))
    assert auth.get_session("x"*32) is None
    session=auth.login_operator("alice",PIN)
    token=session["token"]
    assert auth.get_session(token)==session
    assert token.encode() not in Path(auth.SESSION_DB).read_bytes()
    assert "credential_tag" not in str(auth.session_summary())
    assert token not in str(auth.session_summary())
    assert auth.logout_operator(token)
    assert auth.get_session(token) is None
    assert json.loads(Path("data/operator_sessions.json").read_text())==old


def test_rotation_and_observed_role_change_invalidate():
    session=auth.login_operator("alice",PIN)
    data=auth.load_operator_auth()
    data["operators"]["alice"]["pin_hash"]=auth._secure_pin_hash("Synthetic-rotated-42")
    auth.save_operator_auth(data)
    assert auth.get_session(session["token"]) is None
    assert auth.login_operator("alice",PIN) is None
    fresh=auth.login_operator("alice","Synthetic-rotated-42")
    set_identity_role("alice","resident")
    assert auth.get_session(fresh["token"]) is None
    set_identity_role("alice","owner")
    assert auth.get_session(fresh["token"]) is None


def test_concurrent_issue_and_revoke_no_lost_updates():
    # Use the store directly so the test exercises SQLite write contention,
    # not PBKDF2 runtime or the dashboard admission limiter.
    import secrets
    store=SessionStore(auth.SESSION_DB)
    def create(i):
        s=dict(token=secrets.token_urlsafe(24),name="alice",role="owner",
               created_at=100+i,created_at_iso="synthetic",expires_at=10000)
        store.issue(s,"alice","synthetic-tag")
        return s["token"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        tokens=list(pool.map(create,range(8)))
    assert all(store.lookup(t,200) for t in tokens)
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert all(pool.map(store.revoke,tokens))
    assert store.active(200)==[]


def test_per_owner_capacity_preserves_other_owner():
    import secrets
    store=SessionStore(auth.SESSION_DB)
    def create(owner,i):
        s=dict(token=secrets.token_urlsafe(24),name=owner,role="owner",
               created_at=100+i,created_at_iso="synthetic",expires_at=10000)
        store.issue(s,owner,"tag")
        return s["token"]
    bob=create("bob",0)
    tokens=[create("alice",i) for i in range(MAX_PER_OWNER+1)]
    assert store.lookup(tokens[0],200) is None
    assert all(store.lookup(t,200) for t in tokens[1:])
    assert store.lookup(bob,200)
    assert store.revoke_owner("alice")==MAX_PER_OWNER
    assert store.lookup(bob,200)
    assert store.lookup(bob,10000) is None


def test_invalid_store_fails_closed():
    from pathlib import Path
    Path(auth.SESSION_DB).write_bytes(b"not sqlite")
    assert auth.get_session("x"*32) is None
    assert auth.session_summary()["available"] is False
    with pytest.raises(sqlite3.Error):
        auth.login_operator("alice",PIN)
    assert Path(auth.SESSION_DB).read_bytes()==b"not sqlite"
