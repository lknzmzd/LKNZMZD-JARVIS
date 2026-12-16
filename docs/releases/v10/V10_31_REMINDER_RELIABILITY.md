# V10.31 — Reminder delivery reliability (candidate)

Explicit desktop callback failures now retry after 60 seconds, up to three total attempts per occurrence, persisted across worker restarts. Successful callbacks and ambiguous crash reservations are never replayed automatically. A callback that partially displays a popup before raising may cause a duplicate. Existing V10.30 failure records without retry metadata remain unchanged. No task execution, credentials, dependencies or dashboard API changes. Stop older workers before upgrading; do not mix versions against the same database.

Run `python -m pytest -q tests/test_reminder_monitor.py tests/test_personal_tasks.py tests/test_dashboard_routes.py` before merging. Windows popup acceptance is still required. No claim of exactly-once delivery.
