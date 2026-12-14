# V10.44 — Advanced Memory Architecture (candidate)

V10.43 full Windows/Linux regression run 49397310666 completed successfully. Existing cognitive facts already preserve up to ten prior values and explicit operator provenance; this release adds review metadata, not a second memory store.

## Design

References: [W3C PROV model primer](https://www.w3.org/TR/prov-primer/) distinguishes attribution and revisions; [SQLite transactions](https://www.sqlite.org/lang_transaction.html) explains immediate write transactions. The implementation is inspired by these concepts, not a claim of PROV compliance.

- Every stored personal fact can be acknowledged by its operator in Personal Cognitive Memory. Acknowledgment records the exact current revision, time and existing operator-reported provenance, not a truth score or external verification.
- Existing records initially have no acknowledgment. Changed values remain distinct from the version reviewed; history remains visible. A stale browser cannot acknowledge a changed record, including same-timestamp A → B → A, because revision metadata is included in the comparison.
- A reviewed location becomes due for review after 30 days, other facts after 180 days; these are conservative fixed reminders, not empirically calibrated truth lifetimes. No automatic deletion or blocking of recall. Unreviewed, changed and stale facts appear in an optional review queue (up to 100 results). Search uses existing lexical relevance; unfiltered review queue prioritizes changed, stale, then unreviewed facts.
- Additive SQLite table with owner-scoped lookup and deletion trigger. No duplicate fact text in review table, no destructive migration, no cloud calls. Existing facts/history remain intact, and forgetting a fact removes associated review metadata. SQLite deletion is logical, not secure erasure of disk pages/backups.
- Existing fact history and forget endpoints are explicitly allowed for authenticated operators, with ownership enforced by their handlers. Previously the perimeter restricted these personal endpoints to owner/admin.
- No semantic contradiction inference, autonomous memory learning, new embeddings, conversation history retention changes, or synchronization of personal facts. Review does not change reasoning-provider consent or automatically influence the answer pipeline. Local memory database remains unencrypted.

## Verification

Run python -m pytest -q tests/test_memory_review.py tests/test_cognitive_memory.py tests/test_dashboard_integration.py in a disposable clone. Tests cover legacy rows, same-timestamp changes, review expiry, cross-owner access, cleanup, filter and real Flask endpoint authorization. CI executes the full Python and JavaScript collections on Windows and Linux. Browser interaction and real database migration acceptance remain separate checks; back up the local database before upgrading.
