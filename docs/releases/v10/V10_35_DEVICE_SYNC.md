# V10.35 — Secure Multi-Device Sync Foundation (candidate)

This is explicit encrypted task transfer, not continuous bidirectional synchronization. Install updated requirements, stop the reminder worker before importing, and ensure the same intended operator is configured independently on both devices.

On source:

```cmd
python device_sync.py export tasks.jarvis-sync
```

Transfer the encrypted file using a trusted private channel. Use a separate password-manager-generated random transfer passphrase (at least 20 characters), communicated separately from the file. Do not reuse the operator PIN. The source path must not exist. On destination:

```cmd
python device_sync.py preview tasks.jarvis-sync
python device_sync.py import tasks.jarvis-sync
```

Each operation requires local operator authentication and the bundle passphrase. Import requires typing IMPORT. Only current task records are exported (including closed tasks); no history, plans, credentials, API keys, tokens, documents or memory. AES-256-GCM authenticates the fixed-format envelope; scrypt derives a key from the passphrase with a fresh random salt. Maximum 256 KiB and 100 tasks. Names match the existing normalized operator name, not a globally verified identity. Anyone holding the file and passphrase can decrypt or forge it; share only with trusted recipients. Encryption is not protection against weak passwords or compromised endpoints. Local SQLite remains unencrypted.

Imports atomically add missing records, skip identical records, skip conflicts without overwriting, and retain receipts for imported IDs so deleting an imported task does not reimport it. Source deletions and edits do not propagate; old bundles can restore a previously deleted locally-originated ID without an import receipt. No live sync, network listener, server deployment or device enrollment. Imported due tasks may alert independently on each device. Preview and actual import may differ if the destination changes between operations; the final counts reflect the committed transaction. Keep a backup before importing. Never use workplace data without authorization. The .jarvis-sync extension is Git-ignored; do not commit transfer files even if renamed.

Run `python -m pytest -q tests/test_device_sync.py tests/test_personal_tasks.py tests/test_reminder_monitor.py` and verify a two-device transfer, wrong passphrase rejection and conflict behavior. Python/runtime and Windows acceptance pending.
