import json
import pytest
import job_queue as jobs


@pytest.fixture
def archive(tmp_path, monkeypatch):
    path = tmp_path / "jobs.json"
    monkeypatch.setattr(jobs, "JOBS_FILE", str(path))
    return path


def test_history_projection_and_no_mutation(archive):
    raw = json.dumps({"jobs":[
        {"job_id":"a","action":"example","status":"queued","args":{"private":"secret"}},
        {"job_id":"b","action":"example","status":"running","error":"private"},
        {"job_id":"c","action":"example","status":"completed","result":"private"},
        {"job_id":"d","action":"example","status":"failed"},
        {"job_id":"e","action":"example","status":"cancelled"}]}).encode()
    archive.write_bytes(raw)
    assert [row["status"] for row in jobs.list_jobs()] == [
        "quarantined","outcome_unknown","completed","failed","cancelled"]
    assert jobs.get_job("a")["id"] == "a"
    assert jobs.get_job("missing") is None
    summary = jobs.job_summary()
    assert summary["counts"]["outcome_unknown"] == 1
    assert summary["history_available"] and not summary["execution_enabled"]
    assert not summary["worker_running"]
    assert "private" not in str(summary) and "secret" not in str(summary)
    assert archive.read_bytes() == raw


def test_execution_apis_fail_closed(archive):
    archive.write_text('{"jobs":[]}', encoding="utf-8")
    before = archive.read_bytes()
    for fn, args in [(jobs.enqueue_job,("example",)),(jobs.cancel_job,("a",)),(jobs.ensure_worker_running,())]:
        with pytest.raises(jobs.QueueUnavailable):
            fn(*args)
    jobs.stop_worker()
    assert archive.read_bytes() == before


@pytest.mark.parametrize("payload", [
    b"not-json", b"[]", b'{"jobs":{}}', b'{"jobs":[null]}',
    b'{"jobs":[{"job_id":"a"},{"job_id":"a"}]}', b'{"jobs":[{}]}'])
def test_invalid_history_not_silently_reset(archive,payload):
    archive.write_bytes(payload)
    with pytest.raises(jobs.JobHistoryUnavailable):
        jobs.list_jobs()
    assert not jobs.job_summary()["history_available"]
    assert archive.read_bytes() == payload


def test_missing_history_no_file_creation(archive):
    assert jobs.list_jobs() == []
    assert jobs.job_summary()["history_available"]
    with pytest.raises(jobs.QueueUnavailable):
        jobs.enqueue_job("example")
    assert not archive.exists()


def test_size_bound(archive,monkeypatch):
    archive.write_bytes(b'{"jobs":[]}')
    monkeypatch.setattr(jobs,"MAX_HISTORY_BYTES",4)
    with pytest.raises(jobs.JobHistoryUnavailable):
        jobs.list_jobs()
    assert archive.read_bytes() == b'{"jobs":[]}'


def test_no_execution_dependencies():
    import ast
    from pathlib import Path
    tree = ast.parse(Path(jobs.__file__).read_text(encoding="utf-8"))
    names = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    assert not names.intersection({"devices","hardware","autonomy","skills.security","safe_executor","subprocess"})
