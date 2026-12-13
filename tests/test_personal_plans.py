from copy import deepcopy
import pytest
from personal_plans import Plans, Conflict, validate_draft

A = {"name":"Alice"}
B = {"name":"Bob"}
DRAFT = {"goal":"Release tested software","steps":[
    {"title":"Define requirements","depends_on":[],"checkpoint":False},
    {"title":"Review constraints","depends_on":[1],"checkpoint":True},
    {"title":"Independent preparation","depends_on":[],"checkpoint":False},
    {"title":"Verify delivery","depends_on":[2,3],"checkpoint":False},
]}


@pytest.fixture
def store(tmp_path):
    return Plans(tmp_path/"plans.sqlite3",clock=lambda:100)


def change(store, identifier, revision, action, session=A, **extra):
    store.change(session,dict(id=identifier,revision=revision,action=action,**extra))


def test_lifecycle_and_dependency_gates(store):
    id=store.create(A,DRAFT)
    assert store.snapshot(A)[0]["status"]=="draft"
    with pytest.raises(ValueError):
        change(store,id,1,"complete",step=1)
    change(store,id,1,"approve")
    p=store.snapshot(A)[0]
    assert [s["state"] for s in p["steps"]]==["ready","blocked","ready","blocked"]
    with pytest.raises(ValueError):
        change(store,id,2,"review",step=2)
    change(store,id,2,"complete",step=1)
    assert store.snapshot(A)[0]["steps"][1]["state"]=="review_required"
    with pytest.raises(ValueError):
        change(store,id,3,"complete",step=2)
    change(store,id,3,"review",step=2)
    change(store,id,4,"complete",step=2)
    assert store.snapshot(A)[0]["steps"][3]["state"]=="blocked"
    change(store,id,5,"complete",step=3)
    change(store,id,6,"complete",step=4)
    p=store.snapshot(A)[0]
    assert p["status"]=="completed" and p["completed"]==p["total"]==4


def test_persistence_owner_isolation_and_conflict(store):
    id=store.create(A,DRAFT)
    restored=Plans(store.path)
    assert restored.snapshot({"name":"ALICE"})[0]["id"]==id
    assert restored.snapshot(B)==[]
    with pytest.raises(LookupError):
        change(restored,id,1,"approve",session=B)
    change(restored,id,1,"approve")
    with pytest.raises(Conflict):
        change(restored,id,1,"cancel")


def test_revision_resets_approval_and_progress(store):
    id=store.create(A,DRAFT)
    change(store,id,1,"approve")
    change(store,id,2,"complete",step=1)
    replacement=deepcopy(DRAFT)
    replacement["goal"]="Revised goal"
    change(store,id,3,"revise",draft=replacement)
    p=store.snapshot(A)[0]
    assert p["status"]=="draft" and p["completed"]==0 and p["goal"]=="Revised goal"
    assert all(not s["reviewed"] and s["state"]=="inactive" for s in p["steps"])


def test_closed_plan_delete(store):
    id=store.create(A,DRAFT)
    with pytest.raises(ValueError):
        change(store,id,1,"delete")
    change(store,id,1,"cancel")
    with pytest.raises(ValueError):
        change(store,id,2,"revise",draft=DRAFT)
    change(store,id,2,"delete")
    assert store.snapshot(A)==[]


@pytest.mark.parametrize("deps",[[2],[3],[0],[True],[1,1],["1"],{}])
def test_bad_dependencies(deps):
    draft=deepcopy(DRAFT)
    draft["steps"][1]["depends_on"]=deps
    with pytest.raises(ValueError):
        validate_draft(draft)


@pytest.mark.parametrize("changes",[{"goal":""},{"goal":"x"*201},{"steps":[]},{"steps":DRAFT["steps"]*4},{"owner":"Bob"}])
def test_bad_draft(changes):
    with pytest.raises(ValueError):
        validate_draft(dict(DRAFT,**changes))


def test_limits_and_guest(store):
    with pytest.raises(PermissionError):
        store.snapshot(None)
    with pytest.raises(PermissionError):
        store.create({},DRAFT)
    for _ in range(10):
        store.create(A,DRAFT)
    with pytest.raises(ValueError):
        store.create(A,DRAFT)


def test_bad_mutations_leave_revision_unchanged(store):
    id=store.create(A,DRAFT)
    for body in [dict(id=id,revision=True,action="approve"),dict(id=id,revision=1,action="execute"),
                 dict(id=id,revision=1,action="approve",owner="Bob")]:
        with pytest.raises(ValueError):
            store.change(A,body)
    assert store.snapshot(A)[0]["revision"]==1
