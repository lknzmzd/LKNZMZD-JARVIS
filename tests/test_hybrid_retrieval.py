from unittest.mock import Mock
import pytest
import hybrid_retrieval as h


def record(text):
    return dict(name="Test source",location="Text",chunk=1,excerpt=text)


def test_semantic_match_without_shared_words():
    records=[record("automobile repair"),record("unrelated weather"),record("car notes")]
    out=h.rank("car maintenance",records,[[1,0],[1,0],[0,1],[.5,.866]])
    assert out[0]["excerpt"]=="automobile repair"
    assert out[0]["keyword_score"]==0 and out[0]["semantic_score"]==1
    assert len(out)==2 and [s["ref"] for s in out]==[1,2]


def test_keyword_retains_low_similarity():
    out=h.rank("conveyor", [record("conveyor inspection")],[[1,0],[0,1]])
    assert out[0]["hybrid_score"]==.25


@pytest.mark.parametrize("bad",[[],[0,0],[True,1],[float("nan"),1],[float("inf"),1],[10**400],["1"],[1]*4097])
def test_bad_vector(bad):
    with pytest.raises(RuntimeError):
        h.unit(bad)


def test_dimension_mismatch_and_count():
    with pytest.raises(RuntimeError):
        h.rank("q",[record("x")],[[1,0],[1]])
    with pytest.raises(RuntimeError):
        h.rank("q",[record("x")],[[1,0]])


def test_batches_and_exact_input():
    records=[record("source "+str(i)) for i in range(10)]
    request=Mock(side_effect=[{"embeddings":[[1,0]]*8},{"embeddings":[[1,0]]*3}])
    out=h.retrieve(object(),"embed:latest","question",records,authorized=lambda:True,confirmed=lambda:True,request=request)
    assert len(out)==3
    assert request.call_count==2
    assert request.call_args_list[0].args[1:]==("POST","/api/embed")
    assert request.call_args_list[0].kwargs["json"]==dict(model="embed:latest",input=["question"]+[r["excerpt"] for r in records[:7]],truncate=False)
    assert request.call_args_list[1].kwargs["json"]["input"]==[r["excerpt"] for r in records[7:]]


def test_empty_no_request_and_large_rejected():
    request=Mock()
    kw=dict(authorized=lambda:True,confirmed=lambda:True,request=request)
    assert h.retrieve(None,"embed","q",[],**kw)==[]
    with pytest.raises(ValueError):
        h.retrieve(None,"embed","q",[record("x")]*129,**kw)
    request.assert_not_called()


def test_revocation_stops_later_batches():
    request=Mock(return_value={"embeddings":[[1,0]]*8})
    with pytest.raises(PermissionError):
        h.retrieve(None,"embed","q",[record("x")]*10,authorized=Mock(side_effect=[True,False]),confirmed=lambda:True,request=request)
    assert request.call_count==1


def test_bad_batch_stops():
    request=Mock(return_value={"embeddings":[]})
    with pytest.raises(RuntimeError):
        h.retrieve(None,"embed","q",[record("x")],authorized=lambda:True,confirmed=lambda:True,request=request)


def test_budget_checked():
    request=Mock()
    with pytest.raises(RuntimeError):
        h.retrieve(None,"embed","q",[record("x")],authorized=lambda:True,confirmed=lambda:True,request=request,clock=Mock(side_effect=[0,101]))
    request.assert_not_called()
