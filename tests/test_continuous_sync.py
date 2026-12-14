import hashlib
from unittest.mock import Mock
import httpx
import pytest
from personal_tasks import TaskStore
from sync_relay import create_app
from device_sync import unseal,seal,export_bundle,import_bundle
from relay_client import status,download,publish
from continuous_sync import SyncWorker,SyncConflict,run_loop

A = {"name":"Alice"}
B = {"name":"Bob"}
P = "synthetic-only-transfer-passphrase"
TOKEN = "a"*64


@pytest.fixture
def setup(tmp_path):
    app = create_app(tmp_path/"relay.sqlite3",TOKEN)
    with httpx.Client(transport=httpx.WSGITransport(app=app),base_url="http://127.0.0.1",
                      headers={"Authorization":"Bearer "+TOKEN}) as client:
        yield client,TaskStore(tmp_path/"a.sqlite3",lambda:1000),TaskStore(tmp_path/"b.sqlite3",lambda:1000)


def add(store,title,session=A):
    return store.create(session,dict(title=title,due=1100,priority="normal",recurrence="once"))


def worker(client,store,session=A,valid=lambda:True,password=P):
    return SyncWorker(client,store,session,password,valid)


def ids(store,session=A):
    return {row["id"] for row in store.snapshot(session)["tasks"]}


def test_two_way_additive_convergence_and_noop(setup):
    client,a,b = setup
    one,two = add(a,"One"),add(b,"Two")
    add(a,"Private other operator",B)
    wa,wb = worker(client,a),worker(client,b)
    assert wa.cycle()["published"] == 1
    assert wb.cycle() == dict(imported=1,published=1,deleted_locally=0)
    assert wa.cycle()["imported"] == 1
    digest,_ = status(client)
    assert wa.cycle()["published"] == wb.cycle()["published"] == 0
    assert status(client)[0] == digest
    assert ids(a) == ids(b) == {one,two}
    assert ids(b,B) == set()
    blob = download(client,digest)
    assert b"Private other operator" not in blob
    assert {row["id"] for row in unseal(blob,P)["tasks"]} == {one,two}


def test_conflicting_edit_stops_without_partial_import(setup):
    client,a,b = setup
    one = add(a,"One")
    wa,wb = worker(client,a),worker(client,b)
    wa.cycle(); wb.cycle()
    b.change(A,dict(id=one,revision=1,action="cancel"))
    two = add(a,"Two")
    wa.cycle()
    before = status(client)
    with pytest.raises(SyncConflict):
        wb.cycle()
    assert ids(b) == {one}
    assert b.snapshot(A)["tasks"][0]["status"] == "cancelled"
    assert two not in ids(b)
    assert status(client) == before


def test_local_origin_deleted_not_resurrected(setup):
    client,a,b = setup
    one = add(a,"One")
    wa,wb = worker(client,a),worker(client,b)
    wa.cycle(); wb.cycle()
    a.change(A,dict(id=one,revision=1,action="cancel"))
    a.change(A,dict(id=one,revision=2,action="delete"))
    result = wa.cycle()
    assert result["deleted_locally"] == 1 and ids(a) == set()
    assert ids(b) == {one}
    assert import_bundle(a,A,download(client,status(client)[0]),P,apply=True)["previously_imported"] == 1


def test_wrong_owner_passphrase_and_revocation(setup):
    client,a,b = setup
    add(a,"One")
    worker(client,a).cycle()
    before = status(client)
    with pytest.raises(PermissionError):
        worker(client,b,B).cycle()
    with pytest.raises(ValueError):
        worker(client,b,password="wrong-but-long-enough-passphrase").cycle()
    with pytest.raises(PermissionError):
        worker(client,b,valid=lambda:False).cycle()
    assert ids(b) == ids(b,B) == set() and status(client) == before


def test_cas_race_re_reads_without_overwrite(setup,monkeypatch):
    client,a,b = setup
    one,two = add(a,"One"),add(b,"Two")
    wa,wb = worker(client,a),worker(client,b)
    import continuous_sync as cs
    original = cs.publish
    def race(client_arg,blob,expected):
        original(client_arg,export_bundle(b,A,P),expected)
        return original(client_arg,blob,expected)
    monkeypatch.setattr(cs,"publish",race)
    with pytest.raises(httpx.HTTPStatusError) as error:
        wa.cycle()
    assert error.value.response.status_code == 409
    assert {row["id"] for row in unseal(download(client,status(client)[0]),P)["tasks"]} == {two}
    monkeypatch.setattr(cs,"publish",original)
    wa.cycle(); wb.cycle()
    assert ids(a) == ids(b) == {one,two}


def test_mailbox_rewrite_during_session_rejected(setup):
    client,a,b = setup
    add(a,"One")
    wa = worker(client,a)
    wa.cycle()
    digest,_ = status(client)
    publish(client,seal(dict(version=1,owner="alice",tasks=[]),P),digest)
    with pytest.raises(SyncConflict):
        wa.cycle()
    assert len(ids(a)) == 1


def test_combined_capacity_no_partial_import(setup):
    client,a,b = setup
    for i in range(60):
        add(a,str(i));add(b,str(i))
    worker(client,a).cycle()
    before=status(client)
    with pytest.raises(SyncConflict):
        worker(client,b).cycle()
    assert len(ids(b)) == 60 and status(client) == before


def test_retry_budget_and_permanent_error():
    error=httpx.ConnectError("synthetic")
    w=Mock()
    w.cycle.side_effect=error
    delays=[]
    assert run_loop(w,sleep=delays.append,report=lambda _:None) == 1
    assert delays == [30,60,120,240] and w.cycle.call_count == 5
    req=httpx.Request("GET","http://127.0.0.1")
    w=Mock()
    w.cycle.side_effect=httpx.HTTPStatusError("synthetic",request=req,response=httpx.Response(401,request=req))
    assert run_loop(w,sleep=lambda _:pytest.fail("Unexpected retry"),report=lambda _:None) == 1


def test_revocation_before_local_commit_rolls_back(setup):
    client,a,b = setup
    add(a,"One")
    worker(client,a).cycle()
    # Cycle checks before status, after status, before reconcile; reconcile checks
    # at entry, before writes and before commit.
    valid=Mock(side_effect=[True,True,True,True,True,False])
    with pytest.raises(PermissionError):
        worker(client,b,valid=valid).cycle()
    assert ids(b) == set()
