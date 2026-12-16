# Security and privacy

**Development preview; localhost only.** Do not expose the Flask server to the internet or an untrusted LAN. Legacy routes and device controls have not undergone a comprehensive security audit. Keep simulation enabled and physical hardware disabled.

- Never commit `.env`, credentials, runtime data, operator databases, session tokens, recordings or audit logs. `.gitignore` is not a substitute for reviewing staged content and history.
- Use the local `set_operator_pin.py` utility to configure strong unique passphrases; default demo accounts have been removed. Legacy unsalted PINs require rotation. Personal memory is logically scoped, not encrypted.
- Cloud text, camera images and approved conversation context can leave the computer. Do not use workplace material or another person's images without permission. Privacy heuristics are not comprehensive data-loss prevention.
- If a secret is committed, revoke/rotate it immediately; deleting the file from the latest commit is insufficient.
- Report suspected vulnerabilities privately through the repository's private vulnerability reporting feature if enabled. Do not post secrets, exploitable details or private logs in public issues. If private reporting is unavailable, ask the maintainer for a private channel.

The public repository contains only source and synthetic examples. An automated scan cannot prove the absence of all confidential material. Review the code and its provenance before publication.

V10.35 task transfer bundles are encrypted, but a recipient with the transfer passphrase can read or forge them. Use a separate randomly generated passphrase, transfer it separately, and never commit bundles. The local databases remain unencrypted. This feature does not authorize exposing the Flask dashboard to a network.

V10.36 introduces a separate relay bound to 127.0.0.1 only, intended exclusively for a verified SSH tunnel. The relay token grants access to the entire single mailbox. Never expose the relay through a public proxy or port forward, reuse its token for other services, or treat a matching digest as proof of the sender's identity. The existing dashboard remains localhost-only. See V10_36_SERVER_RELAY.md for limitations.

V10.39 adds a localhost-only HTTP perimeter and requires verified sessions on dashboard APIs, with legacy shared routes restricted to owner/admin. WebSocket monitoring and new Spotify account linking are temporarily disabled pending redesign. This is not a comprehensive execution or multi-user authorization audit; keep simulation enabled and physical hardware disabled.

V10.40 removes the legacy job worker/dispatcher and quarantines existing queued records in a read-only projection. Running records are shown as unknown outcomes, not recovered or replayed. Do not downgrade into a legacy executable queue with existing job data. Other direct command, approval, automation and hardware paths are not certified; keep physical hardware disabled.

V10.42 introduces opt-in foreground additive task synchronization; all current task records for the authenticated operator may be shared with the trusted relay group. Do not synchronize workplace data without authorization. The passphrase/token are not persisted by the worker, but holders can forge bundles; rollback detection is session-local only. Local edits and deletions are not propagated. Keep the relay and dashboard loopback-only.

V10.47 personal SQLite snapshot tooling excludes credentials and relay state, but snapshots contain unencrypted private data. Use restricted encrypted storage outside the repository; SHA-256 verifies accidental corruption, not authenticity. Stop services before snapshotting and never restore into a running installation. No live restore endpoint exists.

RC2 adds a process-local shared login admission budget (eight checks per rolling minute, one in flight) and a 4 KiB JSON login body limit. Restart resets the budget; a local caller can temporarily deny login to other users. This is not distributed throttling, full session-store concurrency protection or a reason to expose the dashboard publicly.

RC3 uses a local SQLite dashboard session store with SHA-256 digests of random bearer tokens and credential tags. Raw tokens are returned only to their authenticating client; legacy JSON sessions are ignored, not migrated. Session database and old JSON remain private. Credential changes invalidate old sessions on lookup; observed invalid roles are revoked. Unobserved role changes that revert to the old value are not versioned, and already admitted requests may complete. Local malware, browser token storage, other legacy services and credential/identity JSON writes remain outside the transaction guarantee. Do not downgrade or restore stale session data.
