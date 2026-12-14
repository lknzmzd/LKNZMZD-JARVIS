"""Opt-in foreground additive task synchronization over the existing SSH relay.

Never propagate updates/deletions, overwrite divergent records or execute tasks.
"""
import argparse
import getpass
import json
import os
import sqlite3
import time
from contextlib import closing
from pathlib import Path

import httpx
from personal_tasks import TaskStore
from device_sync import FIELDS, validate, seal, unseal
from relay_client import status, download, publish
from sync_relay import DIGEST

INTERVAL = 30
MAX_FAILURES = 5


class SyncConflict(ValueError):
    """Requires manual review; never automatically choose a winner."""


def require_auth(authorized):
    if not authorized():
        raise PermissionError("Local operator authorization expired.")


def reconcile(store, session, remote, authorized):
    """Compare and import in one local write transaction; preserve every remote row."""
    require_auth(authorized)
    owner = store.owner(session)
    remote_rows = validate(remote, session)
    merged = {row["id"]: dict(row) for row in remote_rows}
    with closing(store.connect()) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("CREATE TABLE IF NOT EXISTS imported_task_ids (owner TEXT NOT NULL, task_id TEXT NOT NULL, PRIMARY KEY(owner,task_id))")
        local_rows = [dict(row) for row in conn.execute(
            "SELECT id,title,due,priority,recurrence,status,revision FROM reminders WHERE owner=?", (owner,))]
        validate(dict(version=1,owner=owner,tasks=local_rows), session)
        for row in local_rows:
            prior = merged.get(row["id"])
            if prior is not None and prior != row:
                raise SyncConflict("Divergent task records; no automatic overwrite.")
            merged[row["id"]] = row
        if len(merged) > 100:
            raise SyncConflict("Combined mailbox exceeds 100 records; manual review required.")
        local_ids = {row["id"] for row in local_rows}
        fresh = []
        skipped = 0
        for row in remote_rows:
            identifier = row["id"]
            if identifier in local_ids:
                continue
            if conn.execute("SELECT 1 FROM reminders WHERE id=?", (identifier,)).fetchone():
                raise SyncConflict("Task identifier collision; manual review required.")
            if conn.execute("SELECT 1 FROM imported_task_ids WHERE owner=? AND task_id=?", (owner,identifier)).fetchone():
                skipped += 1
                continue
            fresh.append(row)
        require_auth(authorized)
        now = int(store.clock())
        for row in fresh:
            conn.execute("INSERT INTO reminders(id,owner,title,due,priority,recurrence,status,revision) VALUES(?,?,?,?,?,?,?,?)",
                         (row["id"],owner,row["title"],row["due"],row["priority"],row["recurrence"],row["status"],row["revision"]))
            conn.execute("INSERT INTO imported_task_ids VALUES(?,?)", (owner,row["id"]))
            store.event(conn,row["id"],now,"imported",row["due"])
        require_auth(authorized)
        payload = dict(version=1,owner=owner,tasks=[merged[k] for k in sorted(merged)])
        return payload, len(fresh), skipped


class SyncWorker:
    def __init__(self, client, store, session, passphrase, authorized):
        self.client = client
        self.store = store
        self.session = session
        self.passphrase = passphrase
        self.authorized = authorized
        self.seen = {}

    def cycle(self):
        require_auth(self.authorized)
        digest, _ = status(self.client)
        require_auth(self.authorized)
        owner = self.store.owner(self.session)
        if digest is None:
            remote = dict(version=1, owner=owner, tasks=[])
        else:
            remote = unseal(download(self.client,digest),self.passphrase)
        records = {row["id"]:row for row in validate(remote,self.session)}
        # Detect deletion/rewriting of an already observed record during this run.
        if any(records.get(k) != row for k,row in self.seen.items()):
            raise SyncConflict("Previously observed mailbox records changed or disappeared.")
        self.seen = records
        require_auth(self.authorized)
        merged, imported, skipped = reconcile(self.store,self.session,remote,self.authorized)
        added = len(merged["tasks"])-len(records)
        if added:
            blob = seal(merged,self.passphrase)
            require_auth(self.authorized)
            publish(self.client,blob,digest)  # CAS; a race never blindly retries this write.
            self.seen = {row["id"]:row for row in merged["tasks"]}
        return dict(imported=imported,published=added,deleted_locally=skipped)


def run_loop(worker, *, sleep=time.sleep, report=print):
    failures = 0
    while True:
        try:
            result = worker.cycle()
            failures = 0
            report(json.dumps({"event":"sync_ok",**result}))
            sleep(INTERVAL)
        except (httpx.TransportError, httpx.HTTPStatusError) as error:
            if isinstance(error,httpx.HTTPStatusError):
                code = error.response.status_code
                if code != 409 and not 500 <= code <= 599:
                    report("Sync stopped: relay rejected request.")
                    return 1
            failures += 1
            if failures >= MAX_FAILURES:
                report("Sync stopped: retry budget exhausted.")
                return 1
            delay = min(240,INTERVAL*2**(failures-1))
            report(f"Relay unavailable or changed; re-read mailbox in {delay}s.")
            sleep(delay)
        except (ValueError, PermissionError, OSError, sqlite3.Error, KeyError, TypeError):
            report("Sync stopped: authorization, conflict, storage or bundle validation requires manual review.")
            return 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8765)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a local port from 1024 to 65535.")
    os.chdir(Path(__file__).resolve().parent)
    from reminder_worker import authorize, account
    from operator_auth import _verify_pin
    try:
        session,valid = authorize(input("Local JARVIS operator: "),getpass.getpass("Local PIN/passphrase: "),
                                  account=account,verify=_verify_pin)
        token = getpass.getpass("Relay token: ")
        password = getpass.getpass("Separate transfer passphrase: ")
        if not DIGEST.fullmatch(token) or not 20 <= len(password) <= 256:
            raise ValueError("Invalid relay credentials.")
        if password != getpass.getpass("Confirm transfer passphrase: "):
            raise ValueError("Passphrases differ.")
        print("Automatically shares all current task records with this trusted relay group. New records only; conflicts stop sync.")
        print("Imported due tasks may trigger local reminders. No edits/deletions are propagated. Use only a verified SSH tunnel.")
        if input("Type START to authorize additive synchronization for up to 12 hours: ") != "START":
            return 0
        require_auth(valid)
        with httpx.Client(base_url=f"http://127.0.0.1:{args.port}",headers={"Authorization":"Bearer "+token},
                          timeout=10.0,trust_env=False,follow_redirects=False) as client:
            return run_loop(SyncWorker(client,TaskStore(),session,password,valid))
    except KeyboardInterrupt:
        print("\nSync stopped.")
        return 0
    except (ValueError,PermissionError,OSError):
        print("Sync could not start. Check local authorization and credentials.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
