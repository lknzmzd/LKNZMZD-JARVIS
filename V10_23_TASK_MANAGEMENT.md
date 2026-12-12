# V10.23 — Autonomous Task Management (candidate)

## Scope

Builds on merged V10.22. The Tasks workspace provides a persistent, operator-scoped local reminder manager, not an unrestricted autonomous executor.

- Create tasks with a title, deadline (entered in the browser's local time and stored as Unix seconds), low/normal/high priority and once/24-hour/7-day recurrence.
- A signed-in, visible dashboard polls every ten seconds independently of WebSocket updates. Due tasks are counted in the Tasks button and highlighted in the list. A generic toast is emitted once per task/deadline in the current page session. The page checks again when becoming visible. Multiple browser tabs may each show a reminder.
- Complete a one-time task to archive it. Completing a recurring task advances to the next future occurrence; missed occurrences are skipped, not replayed. Early completion advances by one period.
- Delay adds ten minutes to the later of now or the existing deadline, shifting the recurrence phase. Recurrences are elapsed-time intervals, not local calendar schedules; daylight-saving transitions may change local clock time.
- Cancel stops future reminders. Closed tasks can be deleted after confirmation; this removes associated history from the active database, not backups or recoverable storage remnants.
- Recent history records actual create, complete, snooze and cancel events with timestamps and the prior due time. It does not claim that external work was performed.
- Up to 100 tasks per operator, with 50 stored events per task and the latest 50 events shown in the UI. Revisions and immediate SQLite transactions prevent silent overwrites from stale edits.
- The API derives identity from verified operator sessions, rejects caller-provided identity and arbitrary actions, bounds request size, and returns no-store responses. Data lives in Git-ignored data/personal_tasks.sqlite3. No task text is sent to NVIDIA, Ollama or another provider.
- No task descriptions are executed, no legacy job queue is invoked, no shell or hardware permissions are expanded, and no new dependencies are required.

## Setup and acceptance

Stop JARVIS, fetch and switch to feature/v10.23-task-management. Start the dashboard as usual on localhost and hard-refresh. Sign in, open Tasks, create a harmless task due in one minute, and verify the due count and generic reminder. Complete it and check history. Create a recurring test task, complete it, verify the next occurrence, delay it, cancel it and delete it. Restart JARVIS and verify that remaining tasks persist. Test another operator if available. Keep your existing .env and data folder private.

## Verification

- 18 Python tests passed in a local temporary SQLite database using byte-identical copies of the published module and test file (Git blob hashes matched).
- 14 mocked browser-controller assertions passed in V8 against the published JavaScript, including signed-in polling, hidden tab handling, unchanged render stability, due counts, duplicate notification prevention, confirmation, revision-bound requests and stale-session cleanup.
- Reproduce with `python -m pytest -q tests/test_personal_tasks.py` and `node tests/test_personal_tasks_ui.cjs`.

The complete Flask application, actual Windows browser rendering, live timed notifications and full current-branch regression suite remain unverified. The container command environment was unavailable, so testing used isolated Python copies and a mocked JavaScript harness. Reminders are not delivered while the dashboard is closed, hidden or signed out; overdue reminders are detected when it becomes active again. This version does not implement a background Windows service, OS notifications, external calendar sync, calendar-aware recurrence or automated execution of workflows.
