from copy import deepcopy
import pytest
from workspace_profiles import WorkspaceStore, Conflict, PANELS, validate_document


def document():
    layout = dict(panels={key: dict(x=i*.3, y=.1, width=.28, height=.8)
                          for i, key in enumerate(PANELS)},
                  order=list(PANELS), angle=90, density="compact")
    return dict(active="Engineering", profiles={"Engineering": layout})


def test_restart_isolation_and_revision(tmp_path):
    path = tmp_path / "workspace.sqlite3"
    store = WorkspaceStore(path)
    alice, bob = {"name": "Alice"}, {"name": "Bob"}
    assert store.read(alice) == dict(revision=0, active=None, profiles={})
    saved = store.write(alice, 0, document())
    assert saved["revision"] == 1
    assert WorkspaceStore(path).read({"name": "ALICE"}) == saved
    assert store.read(bob)["profiles"] == {}
    store.write(bob, 0, dict(active=None, profiles={}))
    with pytest.raises(Conflict):
        store.write(alice, 0, dict(active=None, profiles={}))
    assert store.read(alice) == saved
    assert store.write(alice, 1, dict(active=None, profiles={}))["revision"] == 2


@pytest.mark.parametrize("session", [None, {}, {"name": ""}, {"name": 1}])
def test_unverified_operator_rejected(tmp_path, session):
    path = tmp_path / "workspace.sqlite3"
    store = WorkspaceStore(path)
    with pytest.raises(PermissionError):
        store.read(session)
    with pytest.raises(PermissionError):
        store.write(session, 0, document())
    assert not path.exists()


@pytest.mark.parametrize("field,value", [
    ("width", 0), ("width", .01), ("width", 2),
    ("x", .99), ("y", -1), ("height", True),
    ("width", float("nan")), ("width", 10**400),
])
def test_geometry_rejected(field, value):
    data = document()
    data["profiles"]["Engineering"]["panels"]["move"][field] = value
    with pytest.raises(ValueError):
        validate_document(data)


@pytest.mark.parametrize("field,value", [
    ("angle", 360), ("angle", True), ("density", "arbitrary"),
    ("order", ["move", "move", "move-memory"]),
    ("order", ["move", {}, "move-memory"]),
    ("panels", {}),
])
def test_invalid_layout(field, value):
    data = document()
    data["profiles"]["Engineering"][field] = value
    with pytest.raises(ValueError):
        validate_document(data)


@pytest.mark.parametrize("name", ["../private", "__proto__", "constructor", "a"*33, "a\n"])
def test_profile_names(name):
    data = document()
    data["profiles"][name] = deepcopy(data["profiles"]["Engineering"])
    with pytest.raises(ValueError):
        validate_document(data)


def test_document_limits_and_extra_fields():
    data = document()
    data["active"] = "missing"
    with pytest.raises(ValueError):
        validate_document(data)
    data = document()
    data["profiles"] = {str(i): data["profiles"]["Engineering"] for i in range(9)}
    with pytest.raises(ValueError):
        validate_document(data)
    data = document()
    data["operator"] = "other"
    with pytest.raises(ValueError):
        validate_document(data)


def test_invalid_write_does_not_replace_valid(tmp_path):
    store = WorkspaceStore(tmp_path / "workspace.sqlite3")
    session = {"name": "Alice"}
    saved = store.write(session, 0, document())
    data = document()
    data["profiles"]["Engineering"]["camera"] = "not permitted"
    with pytest.raises(ValueError):
        store.write(session, 1, data)
    assert store.read(session) == saved
