from unittest.mock import Mock
import json
import httpx
import pytest
from jarvis.intelligence.offline_workspace import discover, generate, Busy, _LOCK

SESSION = {"name":"Alice"}
BODY = {"model":"small:latest","question":"Test question","mode":"chat"}


def transport(*, tags=None, details=None, response=None):
    calls = []
    def handler(req):
        calls.append(req)
        assert req.url.host == "127.0.0.1" and req.url.port == 11434
        if req.url.path == "/api/tags":
            return httpx.Response(200,json={"models": tags if tags is not None else [{"name":"small:latest","size":1000}]})
        if req.url.path == "/api/show":
            return httpx.Response(200,json=details if details is not None else {})
        if req.url.path == "/api/chat":
            return httpx.Response(200,json=response if response is not None else {"done":True,"done_reason":"stop","message":{"content":"Local answer"},"eval_count":10,"eval_duration":2000000000})
        raise AssertionError("Unexpected endpoint")
    return lambda: httpx.Client(base_url="http://127.0.0.1:11434",transport=httpx.MockTransport(handler)), calls


def run(body=BODY, **kwargs):
    make, calls = transport()
    result = generate(body,session=SESSION,authorized=lambda:True,confirmed=lambda:True,**{"make_client":make,**kwargs})
    return result,calls


def test_discovery_filters_and_memory():
    make,calls=transport(tags=[{"name":"small:latest","size":1000},{"name":"large:latest","size":8000},{"name":"remote:cloud","size":10},{"name":"alias","size":1,"remote_host":"remote"},{"name":"bad","size":0}])
    result=discover(make_client=make,memory=lambda:4000,confirmed=lambda:True)
    assert [m["name"] for m in result["models"]]==["small:latest","large:latest"]
    assert [m["memory_hint"] for m in result["models"]]==["smaller candidate","check memory"]
    assert len(calls)==1


@pytest.mark.parametrize("changes",[{"model":"bad:cloud"},{"mode":"shell"},{"question":""},{"question":"x"*1001},{"extra":True}])
def test_invalid_requests(changes):
    make,calls=transport()
    with pytest.raises(ValueError):
        run(dict(BODY,**changes),make_client=make)
    assert calls==[]


def test_unconfirmed_guest_and_busy():
    make,calls=transport()
    for authorized,confirmed,error in [(lambda:False,lambda:True,PermissionError),(lambda:True,lambda:False,ValueError)]:
        with pytest.raises(error):
            generate(BODY,session=SESSION,authorized=authorized,confirmed=confirmed,make_client=make)
    with _LOCK,pytest.raises(Busy):
        run(make_client=make)
    assert calls==[]


def test_chat_exact_request():
    result,calls=run()
    assert result["answer"]=="Local answer" and result["tokens_per_second"]==5
    assert [r.url.path for r in calls]==["/api/tags","/api/show","/api/chat"]
    data=json.loads(calls[-1].content)
    assert data["messages"][-1]["content"]==BODY["question"]
    assert data["model"]==BODY["model"] and "tools" not in data


def test_remote_and_missing_model_rejected():
    for kwargs in [{"tags":[]},{"details":{"remote_model":"remote"}}]:
        make,calls=transport(**kwargs)
        with pytest.raises(ValueError):
            run(make_client=make)
        assert all(r.url.path!="/api/chat" for r in calls)


def test_documents_exact_sources_and_no_match():
    lib=Mock()
    lib.search.return_value=[{"ref":1,"name":"private.txt","location":"Text","chunk":1,"excerpt":"Local evidence"}]
    result,calls=run(dict(BODY,mode="documents"),library=lib)
    lib.search.assert_called_once_with(SESSION,BODY["question"])
    payload=json.loads(json.loads(calls[-1].content)["messages"][-1]["content"])
    assert payload=={"question":BODY["question"],"excerpts":[{"ref":1,"text":"Local evidence"}]}
    assert result["sources"]==lib.search.return_value
    lib.search.return_value=[]
    result,calls=run(dict(BODY,mode="documents"),library=lib)
    assert result["status"]=="no_sources" and not calls


def test_incomplete_answer_releases_lock():
    make,calls=transport(response={"done":True,"done_reason":"length","message":{"content":"partial"}})
    with pytest.raises(RuntimeError):
        run(make_client=make)
    assert run()[0]["status"]=="complete"


def test_session_revocation_prevents_generation():
    make,calls=transport()
    with pytest.raises(PermissionError):
        generate(BODY,session=SESSION,authorized=Mock(side_effect=[True,False]),confirmed=lambda:True,make_client=make)
    assert all(r.url.path!="/api/chat" for r in calls)


def test_no_redirect_following():
    from jarvis.intelligence.offline_workspace import client
    with client() as conn:
        assert conn.base_url.host=="127.0.0.1"
        assert not conn.follow_redirects and not conn.trust_env
