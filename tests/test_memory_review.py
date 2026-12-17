import sqlite3
import pytest
import personal_intelligence as pi
from jarvis.memory.memory_review import ReviewConflict, DAY

A={"name":"Alice"}
B={"name":"Bob"}


@pytest.fixture(autouse=True)
def isolated(tmp_path,monkeypatch):
    monkeypatch.setattr(pi,"DB_PATH",tmp_path/"facts.sqlite3")


def save(text,session=A):
    with pi.operator_scope(session):
        assert "Saved locally" in pi.personal_command(text)


def item(session=A):
    return pi.personal_facts(session,include_review=True)[0]


def test_review_changes_and_age(monkeypatch):
    clock=[10000000]
    monkeypatch.setattr(pi.time,"time",lambda:clock[0])
    save("Remember profile: project | alpha")
    row=item()
    assert row["review"]["state"]=="unreviewed"
    assert pi.personal_review(A,row["id"],row["review"]["version"])["state"]=="reviewed"
    assert pi.personal_facts(A,review_only=True)==[]
    clock[0]+=180*DAY
    assert item()["review"]["state"]=="stale"
    old=item()["review"]["version"]
    save("Remember profile: project | beta")
    assert item()["review"]["state"]=="changed"
    with pytest.raises(ReviewConflict):
        pi.personal_review(A,row["id"],old)
    assert item()["review"]["state"]=="changed"
    assert pi.personal_review(A,row["id"],item()["review"]["version"])["state"]=="reviewed"
    assert pi.personal_fact_history(A,row["id"])["revisions"][0]["value"]=="alpha"


def test_same_timestamp_aba_cannot_review_old_version(monkeypatch):
    monkeypatch.setattr(pi.time,"time",lambda:10000000)
    save("Remember profile: project | alpha")
    row=item()
    save("Remember profile: project | beta")
    save("Remember profile: project | alpha")
    assert row["review"]["version"]!=item()["review"]["version"]
    with pytest.raises(ReviewConflict):
        pi.personal_review(A,row["id"],row["review"]["version"])


def test_owner_isolation_and_cleanup():
    save("Remember profile: project | alpha")
    row=item()
    save("Remember profile: project | beta",B)
    with pytest.raises(LookupError):
        pi.personal_review(B,row["id"],row["review"]["version"])
    with pytest.raises(PermissionError):
        pi.personal_review(None,row["id"],row["review"]["version"])
    with pytest.raises(ValueError):
        pi.personal_review(A,row["id"],"invalid")
    pi.personal_review(A,row["id"],row["review"]["version"])
    other=item(B)
    pi.personal_review(B,other["id"],other["review"]["version"])
    assert pi.personal_forget(A,row["id"])
    with pi.db() as conn:
        assert conn.execute("SELECT COUNT(*) FROM fact_reviews").fetchone()[0]==1
    with pi.operator_scope(B):
        pi.personal_command("clear personal memory confirm")
    with pi.db() as conn:
        assert conn.execute("SELECT COUNT(*) FROM fact_reviews").fetchone()[0]==0


def test_legacy_fact_gets_no_invented_review():
    with sqlite3.connect(pi.DB_PATH) as c:
        c.execute("CREATE TABLE facts(id INTEGER PRIMARY KEY,owner TEXT NOT NULL,kind TEXT NOT NULL,subject TEXT NOT NULL,value TEXT NOT NULL,updated REAL NOT NULL,UNIQUE(owner,kind,subject))")
        c.execute("INSERT INTO facts VALUES(1,'alice','location','screwdriver','drawer',12345)")
    row=item()
    assert row["review"]["state"]=="unreviewed" and row["review"]["reviewed_at"] is None
    assert row["review"]["review_after_days"]==30
    assert row["updated"]==12345 and row["source"]=="operator-reported"
    assert "review" not in pi.personal_facts(A)[0]


def test_filter_and_location_expiry(monkeypatch):
    clock=[10000000]
    monkeypatch.setattr(pi.time,"time",lambda:clock[0])
    save("Remember that I left my screwdriver on the table.")
    row=item()
    pi.personal_review(A,row["id"],row["review"]["version"])
    save("Remember profile: project | alpha")
    assert len(pi.personal_facts(A,review_only=True))==1
    clock[0]+=30*DAY
    assert pi.personal_facts(A,"screwdriver",review_only=True)[0]["review"]["state"]=="stale"
    assert pi.personal_facts(B,review_only=True)==[]
