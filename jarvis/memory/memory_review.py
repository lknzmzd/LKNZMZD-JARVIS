"""Local fact review metadata. Review is an operator acknowledgment, not proof."""
import hashlib
import json
import re
import math

SCHEMA = """
CREATE TABLE IF NOT EXISTS fact_reviews (
 owner TEXT NOT NULL, fact_id INTEGER NOT NULL,
 reviewed_version TEXT NOT NULL, reviewed_at REAL NOT NULL,
 PRIMARY KEY(owner,fact_id));
CREATE TRIGGER IF NOT EXISTS fact_review_cleanup AFTER DELETE ON facts
BEGIN DELETE FROM fact_reviews WHERE owner=OLD.owner AND fact_id=OLD.id; END;
"""
DAY = 86400
REVIEW_DAYS = {"location":30, "profile":180, "relation":180, "note":180}
PRIORITY = {"changed":0,"stale":1,"unreviewed":2,"reviewed":3}
QUERY = """SELECT f.*, r.reviewed_version, r.reviewed_at,
 (SELECT COALESCE(MAX(v.id),0) FROM fact_revisions v
  WHERE v.owner=f.owner AND v.fact_id=f.id) AS last_revision
 FROM facts f LEFT JOIN fact_reviews r ON r.owner=f.owner AND r.fact_id=f.id
 WHERE f.owner=?"""


class ReviewConflict(ValueError):
    pass


def version(row):
    # Include the latest archived revision so A -> B -> A cannot validate an old
    # acknowledgment even if wall-clock timestamps happen to be identical.
    raw = json.dumps([row[k] for k in ("id","owner","kind","subject","value","updated","last_revision")],
                     ensure_ascii=True,separators=(",",":"),allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def describe(row, now):
    current = version(row)
    reviewed_at = row["reviewed_at"]
    days = REVIEW_DAYS.get(row["kind"],180)
    if row["reviewed_version"] is None:
        state = "unreviewed"
    elif row["reviewed_version"] != current:
        state = "changed"
    elif not isinstance(reviewed_at,(float,int)) or not math.isfinite(reviewed_at) or not 0 <= now-reviewed_at < days*DAY:
        state = "stale"
    else:
        state = "reviewed"
    return dict(state=state, version=current, reviewed_at=reviewed_at,
                review_after_days=days, source="operator-reported")


def acknowledge(conn, owner, identifier, expected, now):
    if not isinstance(expected,str) or not re.fullmatch(r"[a-f0-9]{64}",expected):
        raise ValueError("Invalid fact revision.")
    if not conn.in_transaction:
        conn.execute("BEGIN IMMEDIATE")
    row = conn.execute(QUERY+" AND f.id=?", (owner,identifier)).fetchone()
    if row is None:
        raise LookupError("Fact unavailable.")
    current = version(row)
    if current != expected:
        raise ReviewConflict("Fact changed since it was displayed. Refresh and review the current value.")
    conn.execute("INSERT INTO fact_reviews VALUES(?,?,?,?) ON CONFLICT(owner,fact_id) DO UPDATE SET reviewed_version=excluded.reviewed_version,reviewed_at=excluded.reviewed_at",
                 (owner,identifier,current,now))
    return dict(state="reviewed",version=current,reviewed_at=now,
                review_after_days=REVIEW_DAYS.get(row["kind"],180),source="operator-reported")
