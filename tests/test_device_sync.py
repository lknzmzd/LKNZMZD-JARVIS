import pytest
from personal_tasks import TaskStore
from device_sync import export_bundle, import_bundle, seal, unseal, validate

A={"name":"Alice"}
B={"name":"Bob"}
P="test-only-transfer-passphrase-123"


def add(store, session=A, title="Example"):
    return store.create(session,dict(title=title,due=1000,priority="normal",recurrence="once"))


def test_transfer_preview_repeat_and_owner(tmp_path):
    source=TaskStore(tmp_path/"a.sqlite3",lambda:1000)
    target=TaskStore(tmp_path/"b.sqlite3",lambda:1000)
    ident=add(source)
    add(source,B,"Other operator secret")
    blob=export_bundle(source,A,P)
    assert b"Example" not in blob
    assert import_bundle(target,A,blob,P)["new"]==1
    assert target.snapshot(A)["tasks"]==[]
    with pytest.raises(PermissionError):
        import_bundle(target,B,blob,P,apply=True)
    assert import_bundle(target,A,blob,P,apply=True)["new"]==1
    assert target.snapshot(A)["tasks"][0]["id"]==ident
    assert target.snapshot(B)["tasks"]==[]
    assert import_bundle(target,A,blob,P,apply=True)["identical"]==1


def test_tampering_and_wrong_passphrase(tmp_path):
    store=TaskStore(tmp_path/"a.sqlite3",lambda:1000)
    add(store)
    blob=export_bundle(store,A,P)
    with pytest.raises(ValueError):
        unseal(blob[:-1]+bytes([blob[-1]^1]),P)
    with pytest.raises(ValueError):
        unseal(blob,"wrong-but-long-enough-passphrase")
    assert export_bundle(store,A,P)!=blob


def test_conflicts_and_deleted_import(tmp_path):
    source=TaskStore(tmp_path/"a.sqlite3",lambda:1000)
    target=TaskStore(tmp_path/"b.sqlite3",lambda:1000)
    ident=add(source)
    blob=export_bundle(source,A,P)
    import_bundle(target,A,blob,P,apply=True)
    target.change(A,dict(id=ident,revision=1,action="cancel"))
    assert import_bundle(target,A,blob,P,apply=True)["conflicts"]==1
    target.change(A,dict(id=ident,revision=2,action="delete"))
    assert import_bundle(target,A,blob,P,apply=True)["previously_imported"]==1
    assert target.snapshot(A)["tasks"]==[]


def test_validation_and_revocation(tmp_path):
    source=TaskStore(tmp_path/"a.sqlite3",lambda:1000)
    target=TaskStore(tmp_path/"b.sqlite3",lambda:1000)
    add(source)
    blob=export_bundle(source,A,P)
    payload=unseal(blob,P)
    payload["tasks"][0]["revision"]=True
    with pytest.raises(ValueError):
        import_bundle(target,A,seal(payload,P),P,apply=True)
    with pytest.raises(PermissionError):
        import_bundle(target,A,blob,P,apply=True,authorized=lambda:False)
    assert target.snapshot(A)["tasks"]==[]
