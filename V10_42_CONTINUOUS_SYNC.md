# V10.42 — Continuous additive multi-device synchronization (candidate)

V10.41 full Windows/Linux workflow 49358810646 completed successfully. V10.42 adds a foreground, explicitly authorized synchronization worker using the existing V10.36 encrypted mailbox through a verified SSH tunnel. The server protocol and dependencies are unchanged.

## Setup
Back up local task databases and the relay database with relevant services stopped. Use only a dedicated relay trust group for the same intended operator on both laptops; the owner name is not globally verified identity. On the trusted server set up V10.36/V10.38 and open an authenticated SSH tunnel on each laptop. On each updated laptop run:

```cmd
python continuous_sync.py
```

Enter local operator credentials, the relay token and the same separate strong transfer passphrase, then type START. The worker polls every 30 seconds, runs in the foreground for up to the existing 12-hour local authorization period, and stops on Ctrl+C. A second worker on the same laptop is unnecessary. Credentials are in process memory, not persisted by this worker. No dashboard/cloud API calls, OS autostart or automatic hardware actions. Local task reminders may notify on imported due records.

## Semantics
Only new task IDs are shared automatically in both directions. Each cycle downloads and authenticates the current encrypted snapshot, checks operator identity and validation rules, compares remote/local records under a local SQLite write transaction, adds missing records, and publishes the union only if new IDs exist. Server compare-and-swap prevents replacement of an intervening upload; network races trigger a fresh read with capped delays, not blind write replay. Divergent revisions or task states stop sync without importing other records in that transaction. Local edits, completions, snoozes and deletions do not propagate. Deleting a task now records its ID even if locally originated; imported/deleted records are skipped locally but preserved on the remote. Old deletions made before this update cannot be reconstructed. A conflict requires stopping workers and reviewing both datasets manually; no automatic resolution. Do not mix manual mailbox replacement with active sync.

The mailbox is limited to 100 total distinct records (including closed/deleted-locally records retained remotely) and 256 KiB. Capacity or validation failures stop rather than discard records. The worker detects changed/missing previously seen rows during its current session, not a rollback across process restarts. A malicious trusted token/passphrase holder can forge or replace data. Local and remote writes are not a distributed transaction; imported rows may remain after a failed upload, and an upload response may be lost after a successful commit. Next cycle re-reads current state. Local edits racing a publish can produce a divergent snapshot and stop the next cycle. No complete revision/tombstone propagation, history merge, end-to-end sender signatures or unattended synchronization.

## Verification
Tests use actual Flask relay handlers via httpx WSGI transport and disposable SQLite stores. Coverage includes two-device union/no-op, divergent records, local deletion receipts, owner and passphrase isolation, credential expiry, CAS race, mailbox rewrite detection, capacity and bounded network retries. Run python -m pytest -q tests/test_continuous_sync.py tests/test_device_sync.py tests/test_personal_tasks.py. The full CI workflow discovers the new suite automatically. Real SSH, Windows interactive use and server deployment remain separate acceptance checks.
