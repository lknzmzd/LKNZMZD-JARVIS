import json
import sqlite3
from contextlib import closing
import pytest
import deployment as d


@pytest.fixture
def root(tmp_path):
    root=tmp_path/"repo"
    (root/"data").mkdir(parents=True)
    return root


def database(root,name="personal_tasks.sqlite3"):
    path=root/"data"/name
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("CREATE TABLE sample(value TEXT)")
        conn.execute("INSERT INTO sample VALUES('synthetic')")
    return path


def test_backup_and_staged_recovery(root):
    path=database(root)
    original=path.read_bytes()
    (root/".env").write_text("PRIVATE=synthetic-secret")
    (root/"data"/"relay.token").write_text("synthetic-token")
    (root/"data"/"operators_auth.json").write_text("{}")
    backup=root.parent/"backup"
    staged=root.parent/"staged"
    result=d.create_backup(root,backup)
    assert set(result["files"])=={path.name}
    assert d.verify(backup,root)==result
    assert d.stage_recovery(root,backup,staged)==result
    assert path.read_bytes()==original
    assert set(p.name for p in staged.iterdir())=={path.name,d.MANIFEST}
    with closing(sqlite3.connect(staged/path.name)) as conn:
        assert conn.execute("SELECT value FROM sample").fetchone()==("synthetic",)
    with pytest.raises(FileExistsError):
        d.stage_recovery(root,backup,staged)


def test_wal_snapshot(root):
    path=database(root)
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("INSERT INTO sample VALUES('second')")
        conn.commit()
        assert path.with_name(path.name+"-wal").exists()
        backup=root.parent/"backup"
        d.create_backup(root,backup)
        with closing(sqlite3.connect(backup/path.name)) as copy:
            assert copy.execute("SELECT count(*) FROM sample").fetchone()==(2,)


def test_no_overwrite_or_in_repo_destination(root):
    database(root)
    with pytest.raises(ValueError):
        d.create_backup(root,root/"backup")
    dest=root.parent/"backup"
    dest.mkdir()
    with pytest.raises(FileExistsError):
        d.create_backup(root,dest)
    assert list(dest.iterdir())==[]


def test_corrupt_backup_rejected_before_stage(root):
    path=database(root)
    dest=root.parent/"backup"
    d.create_backup(root,dest)
    with (dest/path.name).open("ab") as stream:
        stream.write(b"bad")
    with pytest.raises(ValueError):
        d.stage_recovery(root,dest,root.parent/"staged")
    assert not (root.parent/"staged").exists()


def test_manifest_traversal_and_extra_files(root):
    database(root)
    dest=root.parent/"backup"
    d.create_backup(root,dest)
    manifest=dest/d.MANIFEST
    original=manifest.read_text()
    data=json.loads(original)
    data["files"]["../escape.sqlite3"]=next(iter(data["files"].values()))
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        d.verify(dest,root)
    manifest.write_text(original)
    (dest/"extra.txt").write_text("synthetic")
    with pytest.raises(ValueError):
        d.verify(dest,root)


def test_preflight_safety_and_no_secret_output(root,monkeypatch):
    (root/".env").write_text("JARVIS_HARDWARE_ENABLED=1\nNVIDIA_API_KEY=synthetic-secret-value\n")
    result=d.preflight(root,{})
    by={row["check"]:row["passed"] for row in result["checks"]}
    assert not by["safety:JARVIS_HARDWARE_ENABLED"]
    assert "synthetic-secret-value" not in json.dumps(result)
    result=d.preflight(root,{"JARVIS_HARDWARE_ENABLED":"0","JARVIS_SIMULATION_MODE":"typo","JARVIS_BAUD_RATE":"bad"})
    by={row["check"]:row["passed"] for row in result["checks"]}
    assert by["safety:JARVIS_HARDWARE_ENABLED"]
    assert not by["safety:JARVIS_SIMULATION_MODE"] and not by["numeric:JARVIS_BAUD_RATE"]
    assert not (root/"data"/"personal_tasks.sqlite3").exists()
