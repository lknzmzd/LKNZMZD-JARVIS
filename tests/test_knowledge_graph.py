from copy import deepcopy
import pytest
from jarvis.memory.knowledge_graph import Graph, entity_id

A = {"name": "Alice"}
B = {"name": "Bob"}
F = dict(id="fact:1", kind="fact", label="motor → belongs to → conveyor",
         detail="relation", version=1, source="Personal memory #1")
D = dict(id="document:"+"a"*32, kind="document", label="manual.pdf",
         detail="Indexed document", source="Documents")
T = dict(id="task:"+"b"*32, kind="task", label="Inspect conveyor",
         detail="Personal task", source="Tasks", status="pending")


@pytest.fixture
def fixture(tmp_path):
    rows = [deepcopy(F), deepcopy(D), deepcopy(T)]
    def load(session):
        return (deepcopy(rows), [("fact:1","motor","belongs to","conveyor")]) if session["name"].casefold()=="alice" else ([],[])
    return Graph(tmp_path/"graph.sqlite3",load), rows


def payload(g, a=F["id"], b=D["id"], predicate="references"):
    nodes = {n["id"]:n for n in g.snapshot(A)["nodes"]}
    return dict(a=a,b=b,predicate=predicate,sig_a=nodes[a]["fingerprint"],sig_b=nodes[b]["fingerprint"])


def test_source_projection(fixture):
    g,_=fixture
    snap=g.snapshot(A)
    assert len(snap["nodes"])==5 and len(snap["edges"])==3
    assert all(e["evidence"]=="fact:1" and e["origin"]=="source" for e in snap["edges"])
    assert entity_id(" MOTOR ")==entity_id("motor")
    assert g.snapshot(B)==dict(nodes=[],edges=[],stale=[])


def test_persistence_isolation_and_delete(fixture):
    g,_=fixture
    g.add(A,payload(g))
    restored=Graph(g.path,g.load)
    edge=next(e for e in restored.snapshot({"name":"ALICE"})["edges"] if e["origin"]=="operator")
    assert edge["predicate"]=="references"
    assert not restored.remove(B,edge["id"])
    assert restored.snapshot(B)["edges"]==[]
    assert restored.remove(A,edge["id"])
    assert len(restored.snapshot(A)["nodes"])==5


def test_changed_record_invalidates_link(fixture):
    g,rows=fixture
    body=payload(g)
    g.add(A,body)
    rows[0]["version"]=2
    result=g.snapshot(A)
    assert len(result["stale"])==1
    assert not any(e["origin"]=="operator" for e in result["edges"])
    with pytest.raises(ValueError):
        g.add(A,body)
    assert g.remove(A,result["stale"][0])


def test_deleted_source_invalidates_link(fixture):
    g,rows=fixture
    g.add(A,payload(g))
    rows.pop(1)
    result=g.snapshot(A)
    assert len(result["stale"])==1
    assert not any(n["id"]==D["id"] for n in result["nodes"])


def test_task_status_does_not_invalidate_link(fixture):
    g,rows=fixture
    g.add(A,payload(g,b=T["id"]))
    rows[2]["status"]="completed"
    assert g.snapshot(A)["stale"]==[]


def test_symmetric_duplicate(fixture):
    g,_=fixture
    g.add(A,payload(g,predicate="related to"))
    with pytest.raises(ValueError):
        g.add(A,payload(g,a=D["id"],b=F["id"],predicate="related to"))


@pytest.mark.parametrize("changes", [
    {"a":"fact:999"}, {"predicate":"execute"}, {"sig_a":"wrong"},
    {"b":"fact:1"}, {"a":[]}, {"owner":"Bob"},
])
def test_bad_link(fixture,changes):
    g,_=fixture
    with pytest.raises(ValueError):
        g.add(A,dict(payload(g),**changes))


def test_other_operator_cannot_link(fixture):
    g,_=fixture
    with pytest.raises(ValueError):
        g.add(B,payload(g))


@pytest.mark.parametrize("session",[None,{},{"name":""},{"name":1}])
def test_guest(fixture,session):
    g,_=fixture
    with pytest.raises(PermissionError):
        g.snapshot(session)
    with pytest.raises(PermissionError):
        g.add(session,{})
    with pytest.raises(PermissionError):
        g.remove(session,"x"*32)
    assert not g.path.exists()


def test_link_database_does_not_copy_record_text(fixture):
    g,_=fixture
    g.add(A,payload(g))
    with g.connect() as conn:
        row=tuple(conn.execute("SELECT * FROM links").fetchone())
        assert F["label"] not in row and D["label"] not in row
