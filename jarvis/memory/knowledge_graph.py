"""Live operator-owned knowledge graph; only explicit links are persisted."""
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

DB = Path("data") / "knowledge_graph.sqlite3"
PREDICATES = ("related to", "supports", "references", "depends on")
MAX_LINKS = 100


def owner(session):
    name = session.get("name") if isinstance(session, dict) else None
    if not isinstance(name, str) or not name.strip():
        raise PermissionError("Verified operator required.")
    return name.strip().casefold()


def signature(node):
    # Source content is not copied into the link store.
    payload = json.dumps([node["id"], node["label"], node.get("detail"), node.get("version")],
                         ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def sources(session):
    from personal_intelligence import db
    from jarvis.memory.cognitive_memory import relation_parts, fact_text
    from document_library import library
    from personal_tasks import store
    key = owner(session)
    records, relations = [], []
    with db() as conn:
        rows = conn.execute("SELECT id,kind,subject,value,updated FROM facts WHERE owner=? ORDER BY id LIMIT 500",
                            (key,)).fetchall()
        for row in rows:
            identifier = "fact:" + str(row["id"])
            try:
                parts = relation_parts(row)
                label = fact_text(row)
            except (ValueError, TypeError, IndexError, KeyError):
                parts, label = None, row["value"]
            records.append(dict(id=identifier, kind="fact", label=label, detail=row["kind"],
                                version=row["updated"], source="Personal memory #" + str(row["id"])))
            if parts and all(isinstance(p, str) and p.strip() for p in parts):
                relations.append((identifier, *parts))
    for item in library.list(session):
        records.append(dict(id="document:"+item["id"], kind="document", label=item["name"],
                            detail="Indexed document", source="Documents"))
    for item in store.snapshot(session)["tasks"]:
        records.append(dict(id="task:"+item["id"], kind="task", label=item["title"],
                            detail="Personal task", source="Tasks", status=item["status"]))
    return records, relations


def entity_id(label):
    # A shared lexical label is not a verified identity match.
    import unicodedata
    value = " ".join(unicodedata.normalize("NFKC", label).casefold().split())
    return "label:"+hashlib.sha256(value.encode("utf-8")).hexdigest()


class Graph:
    def __init__(self, path=DB, load=sources):
        self.path, self.load = Path(path), load

    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path, timeout=3)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("CREATE TABLE IF NOT EXISTS links (id TEXT PRIMARY KEY, owner TEXT NOT NULL, a TEXT NOT NULL, b TEXT NOT NULL, predicate TEXT NOT NULL, sig_a TEXT NOT NULL, sig_b TEXT NOT NULL, UNIQUE(owner,a,b,predicate))")
            return conn
        except Exception:
            conn.close()
            raise

    def snapshot(self, session):
        key = owner(session)
        records, relations = self.load(session)
        nodes = {r["id"]: dict(r) for r in records}
        edges = []
        for fact, subject, predicate, obj in relations:
            if fact not in nodes:
                continue
            a, b = entity_id(subject), entity_id(obj)
            for identifier, label in ((a, subject), (b, obj)):
                nodes.setdefault(identifier, dict(id=identifier, kind="label", label=label,
                                                  detail="Shared text label, not a verified identity", source="Explicit memory"))
            edges.extend([
                dict(id=fact+":subject", a=fact, b=a, predicate="subject", evidence=fact, origin="source"),
                dict(id=fact+":object", a=fact, b=b, predicate="object", evidence=fact, origin="source"),
                dict(id=fact+":relation", a=a, b=b, predicate=predicate, evidence=fact, origin="source")])
        stale = []
        with closing(self.connect()) as conn:
            rows = conn.execute("SELECT * FROM links WHERE owner=? ORDER BY id", (key,)).fetchall()
        for row in rows:
            a, b = nodes.get(row["a"]), nodes.get(row["b"])
            if not a or not b or signature(a)!=row["sig_a"] or signature(b)!=row["sig_b"]:
                stale.append(row["id"])
                continue
            edges.append(dict(id=row["id"], a=row["a"], b=row["b"], predicate=row["predicate"],
                              origin="operator", evidence=None))
        # Fingerprints bind a user's selection to the displayed record revision.
        for record in nodes.values():
            if record["kind"]!="label":
                record["fingerprint"] = signature(record)
        return dict(nodes=list(nodes.values()), edges=edges, stale=stale)

    def add(self, session, body):
        key = owner(session)
        if not isinstance(body, dict) or set(body)!={"a","b","predicate","sig_a","sig_b"}:
            raise ValueError("Invalid link fields.")
        a,b,p,sa,sb = (body[k] for k in ("a","b","predicate","sig_a","sig_b"))
        if any(not isinstance(x,str) or len(x)>100 for x in (a,b,p,sa,sb)) or a==b or p not in PREDICATES:
            raise ValueError("Choose two distinct records and an allowed relationship.")
        records,_ = self.load(session)
        nodes = {r["id"]:r for r in records}
        if a not in nodes or b not in nodes or signature(nodes[a])!=sa or signature(nodes[b])!=sb:
            raise ValueError("Source changed or unavailable. Refresh before approving.")
        if p=="related to" and a>b:
            a,b,sa,sb=b,a,sb,sa
        with closing(self.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute("SELECT COUNT(*) FROM links WHERE owner=?", (key,)).fetchone()[0]>=MAX_LINKS:
                raise ValueError("Link limit reached. Remove old links first.")
            try:
                conn.execute("INSERT INTO links VALUES(?,?,?,?,?,?,?)", (uuid4().hex,key,a,b,p,sa,sb))
            except sqlite3.IntegrityError:
                raise ValueError("Link already exists. Remove the previous link first.") from None

    def remove(self, session, identifier):
        key = owner(session)
        if not isinstance(identifier,str) or len(identifier)!=32:
            raise ValueError("Invalid link ID.")
        with closing(self.connect()) as conn, conn:
            return conn.execute("DELETE FROM links WHERE owner=? AND id=?", (key,identifier)).rowcount==1


graph = Graph()
