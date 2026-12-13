"""V10.35 encrypted, explicit task transfer. No network or credential export."""
import argparse
import getpass
import json
import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from personal_tasks import TaskStore, PERIODS, PRIORITIES

MAGIC = b"JARVIS-TASKS-1\x00"
LIMIT = 256 * 1024
FIELDS = ("id", "title", "due", "priority", "recurrence", "status", "revision")
STATUSES = ("pending", "completed", "cancelled")


def key_for(passphrase, salt):
    if not isinstance(passphrase, str) or not 20 <= len(passphrase) <= 256:
        raise ValueError("Use a separate strong transfer passphrase of 20–256 characters.")
    return Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(passphrase.encode("utf-8"))


def validate(payload, session):
    owner = TaskStore.owner(session)
    if not isinstance(payload, dict) or set(payload) != {"version", "owner", "tasks"} or type(payload["version"]) is not int or payload["version"] != 1:
        raise ValueError("Unsupported transfer format.")
    if payload["owner"] != owner:
        raise PermissionError("Bundle belongs to a different operator name.")
    rows = payload["tasks"]
    if not isinstance(rows, list) or len(rows) > 100:
        raise ValueError("Invalid task count.")
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != set(FIELDS):
            raise ValueError("Invalid task fields.")
        identifier, title, due, priority, recurrence, status, revision = (row[k] for k in FIELDS)
        if not isinstance(identifier, str) or not re.fullmatch(r"[a-f0-9]{32}", identifier) or identifier in seen:
            raise ValueError("Invalid or duplicate task ID.")
        seen.add(identifier)
        if not isinstance(title, str) or not title.strip() or len(title) > 200 or any(ord(c) < 32 for c in title):
            raise ValueError("Invalid task title.")
        if type(due) is not int or not 0 <= due <= 4102444800 or type(revision) is not int or not 1 <= revision <= 2**31-1:
            raise ValueError("Invalid deadline or revision.")
        if not isinstance(priority, str) or priority not in PRIORITIES or not isinstance(recurrence, str) or recurrence not in PERIODS or status not in STATUSES:
            raise ValueError("Invalid task state.")
    return rows


def seal(payload, passphrase):
    raw = json.dumps(payload, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    salt, nonce = os.urandom(16), os.urandom(12)
    header = MAGIC + salt + nonce
    if len(raw) + len(header) + 16 > LIMIT:
        raise ValueError("Transfer exceeds size limit.")
    return header + AESGCM(key_for(passphrase, salt)).encrypt(nonce, raw, header)


def unseal(blob, passphrase):
    offset = len(MAGIC)
    if not isinstance(blob, bytes) or not offset+44 <= len(blob) <= LIMIT or not blob.startswith(MAGIC):
        raise ValueError("Invalid transfer envelope.")
    salt, nonce = blob[offset:offset+16], blob[offset+16:offset+28]
    header = blob[:offset+28]
    try:
        raw = AESGCM(key_for(passphrase, salt)).decrypt(nonce, blob[offset+28:], header)
        return json.loads(raw.decode("utf-8"))
    except (InvalidTag, UnicodeError, json.JSONDecodeError, RecursionError):
        raise ValueError("Bundle authentication or decoding failed.") from None


def export_bundle(store, session, passphrase):
    owner = store.owner(session)
    rows = store.snapshot(session)["tasks"]
    payload = dict(version=1, owner=owner, tasks=rows)
    validate(payload, session)
    return seal(payload, passphrase)


def import_bundle(store, session, blob, passphrase, *, apply=False, authorized=lambda: True):
    owner = store.owner(session)
    rows = validate(unseal(blob, passphrase), session)
    with closing(store.connect()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("CREATE TABLE IF NOT EXISTS imported_task_ids (owner TEXT NOT NULL, task_id TEXT NOT NULL, PRIMARY KEY(owner,task_id))")
        counts = dict(new=0, identical=0, conflicts=0, previously_imported=0)
        fresh = []
        for row in rows:
            existing = conn.execute("SELECT * FROM reminders WHERE id=?", (row["id"],)).fetchone()
            if existing is not None:
                if existing["owner"] == owner and all(existing[k] == row[k] for k in FIELDS):
                    counts["identical"] += 1
                else:
                    counts["conflicts"] += 1
            elif conn.execute("SELECT 1 FROM imported_task_ids WHERE owner=? AND task_id=?", (owner,row["id"])).fetchone():
                counts["previously_imported"] += 1
            else:
                fresh.append(row)
        counts["new"] = len(fresh)
        current = conn.execute("SELECT COUNT(*) FROM reminders WHERE owner=?", (owner,)).fetchone()[0]
        if current + len(fresh) > 100:
            raise ValueError("Import would exceed the 100-task limit; nothing imported.")
        if apply:
            if not authorized():
                raise PermissionError("Local operator authorization expired.")
            now = int(store.clock())
            for row in fresh:
                conn.execute("INSERT INTO reminders(id,owner,title,due,priority,recurrence,status,revision) VALUES(?,?,?,?,?,?,?,?)",
                             (row["id"],owner,row["title"],row["due"],row["priority"],row["recurrence"],row["status"],row["revision"]))
                conn.execute("INSERT INTO imported_task_ids VALUES(?,?)", (owner,row["id"]))
                store.event(conn,row["id"],now,"imported",row["due"])
        else:
            conn.rollback()
        return counts


def main(argv=None):
    parser = argparse.ArgumentParser(description="Encrypted local JARVIS task transfer")
    parser.add_argument("action", choices=("export","preview","import"))
    parser.add_argument("file", type=Path)
    args = parser.parse_args(argv)
    path = args.file.resolve()
    if path.suffix.lower() != ".jarvis-sync":
        parser.error("Use a .jarvis-sync bundle file.")
    os.chdir(Path(__file__).resolve().parent)
    from reminder_worker import authorize, account
    from operator_auth import _verify_pin
    try:
        session, valid = authorize(input("Local JARVIS operator: "),getpass.getpass("Local PIN/passphrase: "),account=account,verify=_verify_pin)
        password = getpass.getpass("Separate transfer passphrase (20–256 characters): ")
        store = TaskStore()
        if not valid():
            raise PermissionError("Authorization expired.")
        if args.action == "export":
            if password != getpass.getpass("Confirm transfer passphrase: "):
                raise ValueError("Passphrases differ.")
            blob = export_bundle(store,session,password)
            if not valid():
                raise PermissionError("Authorization expired.")
            with path.open("xb") as out:
                out.write(blob)
            print("Encrypted task bundle created. Keep it private.")
        else:
            with path.open("rb") as source:
                blob = source.read(LIMIT+1)
            preview = import_bundle(store,session,blob,password)
            print("Preview:", json.dumps(preview))
            if args.action == "import":
                if input("Type IMPORT to add new records (never overwrite): ") != "IMPORT":
                    print("Cancelled.")
                    return
                result = import_bundle(store,session,blob,password,apply=True,authorized=valid)
                print("Import committed:", json.dumps(result))
    except (ValueError, PermissionError, OSError, sqlite3.Error):
        raise SystemExit("Transfer failed. Check local authorization, passphrase, file, format or task capacity. No partial database import.") from None


if __name__ == "__main__":
    main()
