import pytest
from jarvis.memory import project_parts as planner, bench_log

OWNER = dict(name="Alex", role="owner")
OTHER = dict(name="Sam", role="admin")
PART = dict(name="Motor", stock=3, location="Shelf A", reference="Index p.3")


@pytest.fixture(autouse=True)
def isolate(monkeypatch, tmp_path):
    monkeypatch.setattr(bench_log, "DB", tmp_path / "bench_log.sqlite3")


def save(revision, entry=PART, key="", action="save_part", session=OWNER):
    return planner.update(session, dict(action=action, revision=revision, id=key, entry=entry))


def test_demand_across_builds_and_stock_updates():
    part = save(0)["saved"]
    build = dict(name="Rover", copies=2, lines=[dict(part=part, units=1)])
    first = save(1, build, action="save_build")["saved"]
    result = save(2, dict(build, name="Crane"), action="save_build")
    assert all(row["missing"] == 0 for row in result["builds"])
    assert result["parts"][0]["missing"] == 1
    assert result["parts"][0]["required"] == 4
    assert result["parts"][0]["stock"] == 3
    with pytest.raises(planner.Conflict):
        save(3, None, part, "delete_part")
    with pytest.raises(planner.Conflict):
        save(1, dict(PART, stock=8), part)
    assert planner.snapshot(OWNER) == {k:v for k,v in result.items() if k != "saved"}
    report = save(3, dict(PART, stock=5, name="Motor A"), part)
    assert report["parts"][0]["missing"] == 0
    assert report["builds"][0]["lines"][0]["name"] == "Motor A"
    assert save(4, dict(build, copies=6), first, "save_build")["parts"][0]["missing"] == 3
    save(5, None, first, "delete_build")
    save(6, None, result["saved"], "delete_build")
    assert save(7, None, part, "delete_part")["parts"] == []


def test_private_storage_and_bad_references():
    part = save(0)["saved"]
    for session in (None, {}, dict(name="Alex", role="guest")):
        with pytest.raises(PermissionError):
            planner.snapshot(session)
    assert planner.snapshot(OTHER)["parts"] == []
    with pytest.raises(LookupError):
        save(0, key=part, session=OTHER)
    line = dict(part=part, units=1)
    build = dict(name="Rig", copies=1, lines=[line])
    with pytest.raises(ValueError):
        save(0, build, action="save_build", session=OTHER)
    for lines in ([], [line, line], [dict(line, part="bad")], [dict(line, units=False)],
                  [dict(line, units=0)], [dict(line, units=1.5)], [dict(line, confirmed=True)]):
        with pytest.raises(ValueError):
            save(1, dict(build, lines=lines), action="save_build")
    assert planner.snapshot(OWNER)["revision"] == 1


@pytest.mark.parametrize("changes", [dict(name="  "),dict(stock=-1),dict(stock=True),dict(stock=1.5),
                                     dict(reference="bad\nline"),dict(stock=1000000),dict(name="x"*101),
                                     dict(location=[]),dict(confirmed=True)])
def test_bad_entry_does_not_change_revision(changes):
    with pytest.raises(ValueError):
        save(0, dict(PART, **changes))
    assert planner.snapshot(OWNER)["revision"] == 0


def test_repeated_names_limits_and_notebook_coexistence(monkeypatch):
    save(0)
    with pytest.raises(ValueError):
        save(1, dict(PART, name=" motor "))
    monkeypatch.setattr(planner, "MAX_PARTS", 1)
    with pytest.raises(ValueError):
        save(1, dict(PART, name="Battery"))
    bench_log.save(OWNER, dict(board="unknown", servo="", label="Rig", reference="1", observation=""))
    assert bench_log.notes(OWNER)[0]["label"] == "Rig"
    assert planner.snapshot(OWNER)["parts"][0]["name"] == "Motor"
