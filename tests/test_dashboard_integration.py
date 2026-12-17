"""Integration checks against the actual Flask application, not a surrogate route table."""
import time
from pathlib import Path

import pytest


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("JARVIS_AI_PROVIDER", "offline")
    monkeypatch.setenv("JARVIS_SIMULATION_MODE", "1")
    monkeypatch.setenv("JARVIS_HARDWARE_ENABLED", "0")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    import dashboard
    from jarvis.auth.login_gate import LoginGate
    monkeypatch.setattr(dashboard,"login_gate",LoginGate())
    import operator_auth as auth
    import identity_manager
    import personal_tasks
    import personal_intelligence as pi
    import personal_plans
    import daily_briefing
    import job_queue
    from unittest.mock import Mock
    # Relative stores live in tmp_path. Explicitly replace shared store instances.
    monkeypatch.setattr(pi,"DB_PATH",tmp_path/"facts.sqlite3")
    monkeypatch.setattr(personal_tasks, "store", personal_tasks.TaskStore(tmp_path / "tasks.sqlite3"))
    monkeypatch.setattr(personal_plans, "plans", personal_plans.Plans(tmp_path / "plans.sqlite3"))
    # build_briefing calls TaskStore.owner; use a factory class with the same contract.
    class TasksFactory:
        owner = staticmethod(personal_tasks.TaskStore.owner)
        def __new__(cls):
            return personal_tasks.store
    monkeypatch.setattr(daily_briefing, "TaskStore", TasksFactory)
    monkeypatch.setattr(daily_briefing, "Plans", lambda: personal_plans.plans)
    monkeypatch.setattr(job_queue, "JOBS_FILE", str(tmp_path / "jobs.json"))
    monkeypatch.setattr(auth, "emit_event", Mock())
    monkeypatch.setattr(auth, "start_user_session", Mock())
    for name, role in (("test-owner", "owner"), ("test-guest", "guest")):
        identity_manager.add_identity(name, role)
    data = auth.load_operator_auth()
    for name in ("test-owner", "test-guest"):
        data["operators"][name]["pin_hash"] = auth._secure_pin_hash("Synthetic-test-passphrase-42")
    auth.save_operator_auth(data)
    monkeypatch.setitem(dashboard.app.config, "TESTING", True)
    return dashboard.app.test_client()


def login(client, name):
    response = client.post("/api/auth/login", json={"name":name,"pin":"Synthetic-test-passphrase-42"})
    assert response.status_code == 200
    return {"X-Operator-Token": response.json["session"]["token"]}


def test_real_dashboard_boot_and_session(client):
    shell = client.get("/")
    assert shell.status_code == 200 and b"JARVIS CORE" in shell.data
    assert client.get("/static/dashboard.js").status_code == 200
    assert client.get("/api/jobs").status_code == 401
    assert client.get("/api/personal/tasks").status_code == 401
    assert client.post("/api/auth/login",json={"name":"test-owner","pin":"wrong"}).status_code == 403
    owner = login(client,"test-owner")
    assert client.get("/api/auth/session",headers=owner).json["session"]["role"] == "owner"
    assert client.get("/api/jobs",headers=owner).json["summary"]["execution_enabled"] is False
    for route in ("/api/jobs/enqueue","/api/jobs/old/cancel","/api/emergency/stop","/api/emergency/lockdown"):
        assert client.post(route,headers=owner,json={}).status_code == 503
    assert client.post("/api/auth/logout",headers=owner).status_code == 200
    assert client.get("/api/jobs",headers=owner).status_code == 401


def test_real_personal_isolation_and_briefing(client):
    owner = login(client,"test-owner")
    guest = login(client,"test-guest")
    assert client.get("/api/jobs",headers=guest).status_code == 403
    body = {"title":"Synthetic owner task","due":int(time.time())+600,"priority":"high","recurrence":"once"}
    response = client.post("/api/personal/tasks",headers=owner,json=body)
    assert response.status_code == 200
    task = response.json["tasks"][0]
    assert client.get("/api/personal/tasks",headers=guest).json["tasks"] == []
    assert client.patch("/api/personal/tasks",headers=guest,json={"id":task["id"],"revision":task["revision"],"action":"complete"}).status_code == 404
    response = client.get("/api/personal/briefing?mode=focus",headers=owner)
    assert response.status_code == 200
    assert response.json["briefing"]["tasks"]["upcoming_count"] == 1
    assert response.headers["Cache-Control"] == "no-store"
    assert client.get("/api/personal/briefing?mode=invalid",headers=owner).status_code == 400
    assert "Synthetic owner task" not in client.get("/api/personal/proactive",headers=owner).get_data(as_text=True)
    assert client.get("/api/personal/briefing",headers=guest).json["briefing"]["tasks"]["pending"] == 0


def test_real_memory_review_authorization(client):
    import personal_intelligence as pi
    owner=login(client,"test-owner")
    guest=login(client,"test-guest")
    with pi.operator_scope({"name":"test-guest"}):
        pi.personal_command("Remember profile: project | alpha")
    row=client.get("/api/personal/facts",headers=guest).json["items"][0]
    path="/api/personal/facts/"+str(row["id"])
    body={"version":row["review"]["version"]}
    assert client.post(path+"/review",json=body).status_code==401
    assert client.post(path+"/review",headers=owner,json=body).status_code==404
    assert client.get(path,headers=guest).status_code==200
    assert client.post(path+"/review",headers=guest,json=body).status_code==200
    assert client.get("/api/personal/facts?review=needed",headers=guest).json["items"]==[]
    with pi.operator_scope({"name":"test-guest"}):
        pi.personal_command("Remember profile: project | beta")
    assert client.post(path+"/review",headers=guest,json=body).status_code==409
    assert client.get("/api/personal/facts?review=needed",headers=guest).json["items"][0]["review"]["state"]=="changed"
    assert client.delete(path,headers=guest).status_code==200


def test_real_release_identity(client):
    from jarvis.runtime.release_info import release_info
    info = release_info()
    assert info["display_version"].encode() in client.get("/").data
    assert client.get("/api/release").status_code == 401
    guest = login(client,"test-guest")
    assert client.get("/api/release",headers=guest).json["release"] == info
    owner = login(client,"test-owner")
    health = client.get("/api/health",headers=owner).json
    assert health["release"] == info
    assert health["summary"]["websocket_ready"] is False
    network = client.get("/api/network/status",headers=owner).json
    assert network["websocket"]["mode"] == "polling"
    assert network["websocket"]["available"] is False


def test_real_login_admission(client,monkeypatch):
    import dashboard
    from jarvis.auth.login_gate import LoginGate
    now=[0]
    monkeypatch.setattr(dashboard,"login_gate",LoginGate(clock=lambda:now[0],limit=2))
    body={"name":"test-owner","pin":"wrong"}
    assert client.post("/api/auth/login",json={"name":"x"*5000,"pin":"bad"}).status_code==413
    assert client.post("/api/auth/login",json=body).status_code==403
    assert client.post("/api/auth/login",json={"name":"nonexistent","pin":"wrong"}).status_code==403
    response=client.post("/api/auth/login",json={"name":"test-owner","pin":"Synthetic-test-passphrase-42"})
    assert response.status_code==429 and response.headers["Retry-After"]=="60"
    now[0]=60
    assert login(client,"test-owner")


def test_real_session_response_is_private(client):
    owner=login(client,"test-owner")
    guest=login(client,"test-guest")
    response=client.get("/api/auth/session",headers=guest)
    assert response.status_code==200
    assert response.json["session"]["name"]=="test-guest"
    assert "test-owner" not in response.get_data(as_text=True)
    assert "credential_tag" not in response.get_data(as_text=True)
    assert "token_digest" not in response.get_data(as_text=True)
    assert client.post("/api/auth/logout",headers=owner).status_code==200
    assert client.get("/api/auth/session",headers=owner).status_code==401
    assert client.get("/api/auth/session",headers=guest).status_code==200
