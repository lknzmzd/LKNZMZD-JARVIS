"""Private, bounded bills of materials. Planning never consumes physical stock."""
import json
from contextlib import closing
from uuid import uuid4

from jarvis.memory import bench_log
from personal_tasks import TaskStore

MAX_PARTS = 150
MAX_BUILDS = 20
MAX_LINES = 30


class Conflict(Exception):
    """Another tab wrote first or a part is still referenced."""


def _owner(session):
    owner = TaskStore.owner(session)
    if session.get("role") not in ("owner", "admin"):
        raise PermissionError
    return owner


def _load(conn, owner):
    # Share the backed-up database, but keep old notes and confirmations separate.
    conn.execute("""CREATE TABLE IF NOT EXISTS workshops (
        owner TEXT PRIMARY KEY, revision INTEGER NOT NULL, payload TEXT NOT NULL)""")
    row = conn.execute("SELECT revision, payload FROM workshops WHERE owner=?", (owner,)).fetchone()
    if row is None:
        return 0, {"parts": {}, "builds": {}}
    return row["revision"], json.loads(row["payload"])


def _report(revision, data):
    parts = data["parts"]
    totals = dict.fromkeys(parts, 0)
    builds = []
    for key, build in data["builds"].items():
        lines = []
        for line in build["lines"]:
            part = parts[line["part"]]
            required = line["units"] * build["copies"]
            totals[line["part"]] += required
            lines.append(dict(**line, name=part["name"], required=required,
                              stock=part["stock"], missing=max(0, required - part["stock"])))
        builds.append(dict(id=key, name=build["name"], copies=build["copies"], lines=lines,
                           missing=sum(line["missing"] for line in lines)))
    stock = [dict(id=key, **part, required=totals[key], missing=max(0, totals[key]-part["stock"]))
             for key, part in parts.items()]
    return dict(revision=revision, parts=sorted(stock, key=lambda p: p["name"].casefold()),
                builds=sorted(builds, key=lambda b: b["name"].casefold()))


def snapshot(session):
    owner = _owner(session)
    with closing(bench_log.connect()) as conn:
        return _report(*_load(conn, owner))


def _number(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"Enter a whole number between {low} and {high}.")
    return value


def _text(value, limit):
    if not isinstance(value, str) or len(value) > limit or (value and not value.isprintable()):
        raise ValueError(f"Use a single line of up to {limit} characters.")
    return value.strip()


def _fields(body, expected):
    if not isinstance(body, dict) or set(body) != set(expected):
        raise ValueError("Check the fields and try again.")


def _build(entry, parts):
    _fields(entry, ("name", "copies", "lines"))
    lines = entry["lines"]
    if not isinstance(lines, list) or not 1 <= len(lines) <= MAX_LINES:
        raise ValueError(f"Choose between 1 and {MAX_LINES} parts.")
    used = set()
    for line in lines:
        _fields(line, ("part", "units"))
        part = line["part"]
        if not isinstance(part, str) or part not in parts or part in used:
            raise ValueError("Choose each listed part once.")
        used.add(part)
        _number(line["units"], 1, 9999)
    return dict(copies=_number(entry["copies"], 1, 999), lines=lines)


def _change(data, body):
    _fields(body, ("action", "revision", "id", "entry"))
    action, key, entry = body["action"], body["id"], body["entry"]
    if action not in ("save_part", "save_build", "delete_part", "delete_build"):
        raise ValueError("Invalid workshop action.")
    part = action.endswith("_part")
    items = data["parts" if part else "builds"]
    if not isinstance(key, str) or (key and key not in items):
        raise LookupError
    if action.startswith("delete"):
        if not key or entry is not None:
            raise ValueError("Choose a saved record.")
        if part and any(line["part"] == key for b in data["builds"].values() for line in b["lines"]):
            raise Conflict("Remove this part from its build lists first.")
        del items[key]
        return None
    if not key and len(items) >= (MAX_PARTS if part else MAX_BUILDS):
        raise ValueError("Storage limit reached. Remove an unused record first.")
    if part:
        _fields(entry, ("name", "stock", "location", "reference"))
        item = dict(stock=_number(entry["stock"], 0, 999999),
                    location=_text(entry["location"], 80), reference=_text(entry["reference"], 300))
    else:
        item = _build(entry, data["parts"])
    name = _text(entry["name"], 100)
    if not name or any(k != key and v["name"].casefold() == name.casefold() for k, v in items.items()):
        raise ValueError("Enter a unique name.")
    key = key or uuid4().hex
    items[key] = dict(name=name, **item)
    return key


def update(session, body):
    owner = _owner(session)
    if not isinstance(body, dict) or type(body.get("revision")) is not int:
        raise ValueError("A workshop revision is required.")
    with closing(bench_log.connect()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        revision, data = _load(conn, owner)
        if revision != body["revision"]:
            raise Conflict("Parts or builds changed. Refresh and review the current quantities before saving.")
        key = _change(data, body)
        conn.execute("""INSERT INTO workshops (owner, revision, payload) VALUES(?,?,?)
            ON CONFLICT(owner) DO UPDATE SET revision=excluded.revision, payload=excluded.payload""",
                     (owner, revision + 1, json.dumps(data)))
        return dict(**_report(revision + 1, data), saved=key)
