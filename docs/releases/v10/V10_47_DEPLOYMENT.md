# V10.47 — Deployment Readiness & Acceptance (candidate)

V10.46 hotfix workflow 49658595018 passed Windows/Linux and real Chromium checks. The release remains a localhost-only research preview, not production hardware or public web hosting.

## Readiness

In the existing virtual environment, run:

```cmd
python -m pip check
python deployment.py check
```

The check reports Python 3.12, required installed distributions, conservative hardware/simulation flags, numeric configuration, known provider selection, assets and free space. It reads .env without interpolating secrets and overlays process environment. No values or paths are intentionally printed; no device/provider calls or service starts. It is not a complete configuration parser, version compatibility audit or proof that all runtime modules honor those flags. Camera/voice and provider settings still need explicit review. pip check separately checks installed dependency consistency. A failed check is a reason to investigate, not an instruction to disable safety controls.

## Backup and recovery rehearsal

Use a private encrypted volume outside the repository. Stop all JARVIS processes, including reminder/sync workers, before backup; per-database snapshots are consistent but not a single cross-database transaction. Backup tool uses [SQLite backup API](https://www.sqlite.org/backup.html) and read-only source connections. Example Windows CMD paths (replace with your own existing private parent directory):

```cmd
python deployment.py backup "D:\PrivateBackups\jarvis-v1047"
python deployment.py verify "D:\PrivateBackups\jarvis-v1047"
python deployment.py stage "D:\PrivateBackups\jarvis-v1047" "D:\PrivateBackups\jarvis-recovery-test"
```

Backup covers only the five present personal SQLite stores (tasks, plans, intelligence, documents, workspace profiles), with bounded size, SHA-256 manifest and SQLite quick_check. Missing stores are omitted. Stage verifies and copies to a new directory, then verifies again. Never overwrites an existing destination or live data. Failure may leave incomplete output; do not use it as a valid backup. These snapshots are **not encrypted by JARVIS**; use restricted ACLs and encrypted storage. POSIX permissions are best-effort; on Windows configure ACLs yourself. The manifest detects accidental corruption, not malicious replacement of both file and manifest. Use only backups you created in trusted directories; no archive extraction or untrusted backup processing.

This is NOT a complete disaster-recovery backup: .env, operator credentials, JSON stores, relay state/token, logs, captured images, source, optional model/runtime files are excluded. Protect these separately according to your requirements. Never restore stale relay state into active synchronization. Never downgrade into an executable legacy queue. Before manually restoring any database, stop every process, back up current state, check matching code/schema and operator identity, and test the staged copy. Do not restore due tasks with reminder workers running; imported/restored records can generate notifications. No automatic live restore.

## Acceptance matrix

Automated: full Python, JS, real Chromium smoke; new synthetic backup, WAL, corruption, stage, manifest and preflight tests. Manual: fresh clean installation, sign-in/logout, task and memory roundtrip, optional NVIDIA synthetic request, local camera/gesture consent and shutdown, same-device CPU/RAM measurement, actual private SSH relay deployment and sync conflict rehearsal, full private backup recovery exercise. No real device, server, credentials or provider was used to implement this release. V11 remains a candidate until these manual checks and new CI pass. No public dashboard deployment or physical actuation approval.
