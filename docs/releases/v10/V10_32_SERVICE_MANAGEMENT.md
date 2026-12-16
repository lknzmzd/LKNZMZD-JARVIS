# V10.32 — Background Service Management (candidate)

Manage the existing interactive reminder worker from a separate local terminal:

```cmd
python launcher.py reminders
python launcher.py reminder-status
python launcher.py reminder-stop
```

Each invocation independently prompts for the existing operator name and PIN/passphrase. No credentials in arguments, no dashboard session changes, no automatic startup. Direct equivalents: `python reminder_worker.py start|status|stop` (choose one action); the old no-argument start remains supported.

Status returns the existing heartbeat and attempt counts plus a stop_requested boolean. Stop writes an operator- and runner-scoped request; the worker exits gracefully on its next poll (normally ten seconds), releases its own lease, and clears its request. An in-flight notification may complete before the next poll. Stop does not kill a process or release its lease prematurely. Suspended or unresponsive workers may not stop until they resume; stale leases expire and replacement workers ignore old stop requests. No task content is printed.

Stop all older workers before updating: older workers do not honor this request. Back up the local database while JARVIS is stopped. The new SQLite table is additive. No dependency or cloud service added. This is not a Windows Service or remote management interface.

## Acceptance

Run `python -m pytest -q tests/test_reminder_monitor.py tests/test_personal_tasks.py tests/test_dashboard_routes.py`. Start an authenticated worker, open another terminal, check status, request stop, and confirm the worker closes and status reports stopped. Restart and confirm a previously shown reminder does not replay. Test wrong PIN and separate operators. The actual Windows desktop and account integration require local acceptance.
