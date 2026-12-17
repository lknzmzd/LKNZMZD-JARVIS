"""Local transactional dashboard sessions. Raw bearer tokens are never persisted."""
from contextlib import contextmanager, closing
import hashlib
from pathlib import Path
import re
import sqlite3

SCHEMA = """CREATE TABLE IF NOT EXISTS auth_sessions (
 token_digest TEXT PRIMARY KEY, owner TEXT NOT NULL, name TEXT NOT NULL,
 role TEXT NOT NULL, credential_tag TEXT NOT NULL,
 created_at REAL NOT NULL, created_at_iso TEXT NOT NULL, expires_at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS auth_sessions_owner ON auth_sessions(owner,created_at);
CREATE INDEX IF NOT EXISTS auth_sessions_expiry ON auth_sessions(expires_at);"""
MAX_SESSIONS = 128
MAX_PER_OWNER = 8


class SessionCapacity(RuntimeError):
    pass


def token_digest(token):
    if not isinstance(token,str) or not re.fullmatch(r"[A-Za-z0-9_-]{32}",token):
        return None
    return hashlib.sha256(token.encode("ascii")).hexdigest()


class SessionStore:
    def __init__(self,path):
        self.path=Path(path)

    @contextmanager
    def connection(self):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(self.path,timeout=3)) as conn:
            conn.row_factory=sqlite3.Row
            conn.executescript(SCHEMA)
            with conn:
                yield conn

    def issue(self,session,owner,credential_tag):
        digest=token_digest(session["token"])
        if digest is None:
            raise ValueError("Invalid generated session token.")
        with self.connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("DELETE FROM auth_sessions WHERE expires_at<=?",(session["created_at"],))
            # New login replaces the oldest sessions for this account only.
            conn.execute("""DELETE FROM auth_sessions WHERE token_digest IN
                (SELECT token_digest FROM auth_sessions WHERE owner=?
                 ORDER BY created_at DESC,token_digest DESC LIMIT -1 OFFSET ?)""",
                (owner,MAX_PER_OWNER-1))
            if conn.execute("SELECT COUNT(*) FROM auth_sessions").fetchone()[0]>=MAX_SESSIONS:
                raise SessionCapacity("Local session capacity reached.")
            conn.execute("INSERT INTO auth_sessions VALUES(?,?,?,?,?,?,?,?)",
                (digest,owner,session["name"],session["role"],credential_tag,
                 session["created_at"],session["created_at_iso"],session["expires_at"]))

    def lookup(self,token,now):
        digest=token_digest(token)
        if digest is None:
            return None
        with self.connection() as conn:
            row=conn.execute("SELECT * FROM auth_sessions WHERE token_digest=? AND expires_at>?",(digest,now)).fetchone()
            return dict(row) if row else None

    def revoke(self,token):
        digest=token_digest(token)
        if digest is None:
            return False
        return self.revoke_digest(digest)

    def revoke_digest(self,digest):
        with self.connection() as conn:
            return conn.execute("DELETE FROM auth_sessions WHERE token_digest=?",(digest,)).rowcount==1

    def revoke_owner(self,owner):
        with self.connection() as conn:
            return conn.execute("DELETE FROM auth_sessions WHERE owner=?",(owner,)).rowcount

    def active(self,now):
        with self.connection() as conn:
            return [dict(row) for row in conn.execute(
                "SELECT * FROM auth_sessions WHERE expires_at>? ORDER BY created_at DESC,token_digest DESC LIMIT ?",
                (now,MAX_SESSIONS))]
