import pytest
from jarvis.automation.context_guidance import recommend


def sample():
    return dict(tasks=dict(available=True,due_count=1,upcoming_count=1,
                           due=[dict(title="Urgent",priority="high")],
                           upcoming=[dict(title="Tomorrow",priority="normal")]),
                plans=dict(available=True,checkpoint_count=1,
                           active=[dict(goal="Build",review_required=1,ready=1)]),
                worker=dict(available=True,failed=0,reserved=0,state="running",stop_requested=False),
                disk=dict(available=True,free_bytes=20*1024**3,total_bytes=100*1024**3))


def test_context_modes_and_high_priority():
    b=sample()
    for mode,second in [("focus","upcoming"),("planning","checkpoint")]:
        result=recommend(b,mode)
        assert [x["code"] for x in result["recommendations"]][:2]==["due",second]
    assert recommend(b)["mode"]=="balanced"


def test_maintenance_and_limit():
    b=sample()
    b["worker"].update(state="stale",failed=1,reserved=1)
    b["disk"]["free_bytes"]=10
    result=recommend(b,"maintenance")
    assert result["total"]==7 and len(result["recommendations"])==5
    assert {x["code"] for x in result["recommendations"][:4]}=={"due","delivery","heartbeat","disk"}


def test_missing_sources_not_false_reassurance():
    b={k:{"available":False} for k in ("tasks","plans","worker","disk")}
    result=recommend(b)
    assert not result["recommendations"] and len(result["unavailable"])==4
    with pytest.raises(ValueError):
        recommend(b,"automatic")


def test_no_mutation_and_no_automatic_action():
    import copy
    b=sample()
    before=copy.deepcopy(b)
    result=recommend(b)
    assert b==before
    assert all(set(r)=={"code","category","severity","title","reason","target"} for r in result["recommendations"])
