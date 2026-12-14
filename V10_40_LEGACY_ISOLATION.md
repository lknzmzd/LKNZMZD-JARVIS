# V10.40 — Legacy Execution Isolation (candidate)

## Motivation
V10.39 Windows and Linux reliability jobs completed successfully (run 49242249886). The legacy queue still imported device/security/autonomy implementations directly, recorded jobs without durable per-job authorization, and could execute previously queued entries after a restart. A running record cannot establish whether a side effect happened. The legacy approval consumer also lacked a complete durable binding to the queued request. Rather than silently inventing a safe replay contract, this release removes that dispatch path.

References: [OWASP Authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), [AWS Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/). Default-deny execution until authorization and side-effect semantics are established.

## Changes
- job_queue is now a read-only history adapter. No device/autonomy imports, worker thread, dispatch registry or execution.
- Prior queued entries are displayed as quarantined; running entries as outcome_unknown. Terminal records retain their historical status, not a new verification of success.
- Original jobs.json is untouched. Malformed or oversized data is reported unavailable, not reset. No private argument/result/error content is returned by the adapter.
- Legacy enqueue, cancel and emergency queue endpoints return 503 without creating jobs or consuming approvals. Legacy buttons disabled and explicitly labeled. Do not use any of these controls as a physical emergency stop.
- Personal task reminders and plans use separate modules and are unchanged. Read-only job summaries remain compatible with existing consumers.
- Removed dead unauthenticated WebSocket handler and unused legacy queue authorization helper from dashboard.py.

## Upgrade safety
Stop all existing JARVIS processes before updating; updating files cannot stop an already running legacy worker. Back up the private data directory locally. Do not downgrade to an executable legacy queue with old job data: quarantine is a read-only projection, not a destructive migration. Old records must not be automatically replayed. Physical equipment must be controlled independently; keep simulation enabled and physical hardware disabled.

## Acceptance and residual risk
Run python -m pytest -q tests/test_job_quarantine.py tests/test_dashboard_routes.py. The cross-platform CI workflow also runs the prior security and reliability suites. Live Windows dashboard acceptance remains necessary. This does not certify direct commands, legacy recovery, approval storage, physical device controls or unrelated autonomy paths. It is an intentional temporary removal of unsafe queued execution, not a complete replacement execution engine. Reintroduce only after action contracts, actor binding, expiry, cancellation and side-effect reconciliation have tests.
