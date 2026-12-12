"""Validated operator-scoped spatial layout preferences; no sensor or chat data."""
import json
import re
import sqlite3
from contextlib import closing
from math import isfinite
from pathlib import Path

PANELS = ("move", "move-provider", "move-memory")
MAX_PROFILES = 8
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,31}\Z")
DB = Path("data") / "workspace_profiles.sqlite3"


class Conflict(Exception):
    pass


def exact(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError("Unexpected workspace fields.")


def fraction(value):
    if type(value) not in (int, float) or not 0 <= value <= 1 or not isfinite(value):
        raise ValueError("Invalid normalized geometry.")
    return float(value)


def validate_layout(value):
    exact(value, ("panels", "order", "angle", "density"))
    exact(value["panels"], PANELS)
    panels = {}
    for key in PANELS:
        rect = value["panels"][key]
        exact(rect, ("x", "y", "width", "height"))
        r = {k: fraction(v) for k, v in rect.items()}
        if min(r["width"], r["height"]) < .02 or r["x"] + r["width"] > 1.000001 or r["y"] + r["height"] > 1.000001:
            raise ValueError("Panel outside workspace bounds.")
        panels[key] = r
    order = value["order"]
    if not isinstance(order, list) or len(order) != 3 or any(not isinstance(x, str) for x in order) or set(order) != set(PANELS):
        raise ValueError("Invalid panel layering.")
    angle = value["angle"]
    if type(angle) is not int or not 0 <= angle < 360:
        raise ValueError("Invalid rotation.")
    if value["density"] not in ("standard", "compact"):
        raise ValueError("Invalid dashboard density.")
    return dict(panels=panels, order=order[:], angle=angle, density=value["density"])


def validate_document(value):
    exact(value, ("active", "profiles"))
    profiles = value["profiles"]
    if not isinstance(profiles, dict) or len(profiles) > MAX_PROFILES:
        raise ValueError("Maximum eight workspace profiles.")
    clean = {}
    for name, layout in profiles.items():
        if not isinstance(name, str) or not NAME.fullmatch(name) or name in ("__proto__", "constructor", "prototype"):
            raise ValueError("Profile names: 1–32 ASCII letters, numbers, spaces, underscores or hyphens; start with a letter or number.")
        clean[name] = validate_layout(layout)
    active = value["active"]
    if active is not None and (not isinstance(active, str) or active not in clean):
        raise ValueError("Active profile must exist.")
    return dict(active=active, profiles=clean)


class WorkspaceStore:
    def __init__(self, path=DB):
        self.path = Path(path)

    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.path, timeout=3)
        try:
            conn.execute("CREATE TABLE IF NOT EXISTS workspace_v1 (operator TEXT PRIMARY KEY, revision INTEGER NOT NULL, document TEXT NOT NULL)")
            return conn
        except Exception:
            conn.close()
            raise

    @staticmethod
    def operator(session):
        name = session.get("name") if isinstance(session, dict) else None
        if not isinstance(name, str) or not name.strip():
            raise PermissionError("Verified operator required.")
        return name.strip().lower()

    def read(self, session):
        operator = self.operator(session)
        with closing(self.connect()) as conn:
            row = conn.execute("SELECT revision, document FROM workspace_v1 WHERE operator = ?", (operator,)).fetchone()
        if row is None:
            return dict(revision=0, active=None, profiles={})
        return dict(revision=row[0], **validate_document(json.loads(row[1])))

    def write(self, session, revision, document):
        operator = self.operator(session)
        if type(revision) is not int or revision < 0:
            raise ValueError("Invalid workspace revision.")
        clean = validate_document(document)
        with closing(self.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT revision FROM workspace_v1 WHERE operator = ?", (operator,)).fetchone()
            current = row[0] if row else 0
            if revision != current:
                raise Conflict("Workspace changed in another tab. Reload profiles before saving.")
            next_revision = current + 1
            conn.execute("INSERT INTO workspace_v1(operator,revision,document) VALUES(?,?,?) ON CONFLICT(operator) DO UPDATE SET revision=excluded.revision,document=excluded.document",
                         (operator, next_revision, json.dumps(clean, allow_nan=False, separators=(",", ":"))))
        return dict(revision=next_revision, **clean)


store = WorkspaceStore()
