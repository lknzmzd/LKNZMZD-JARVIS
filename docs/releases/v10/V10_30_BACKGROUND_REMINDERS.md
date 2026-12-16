# V10.30 — Background Task Service (candidate)

## Scope

Builds on merged V10.29. Adds a manually launched, independent local desktop reminder worker that reads the existing personal task database even when Flask and the browser are closed. It does not execute task descriptions, call AI providers or modify task completion, recurrence or deadlines.

- Run `python reminder_worker.py` from the repository. Enter your existing local operator name and PIN/passphrase in the terminal. The worker verifies the existing PBKDF2 credential and active identity without creating or changing dashboard login sessions. The PIN is not retained or stored by the worker.
- A separate 12-hour authorization expires automatically, and the worker checks the account and credential fingerprint on every poll. Changing the PIN or deactivating the identity stops the worker at its next check. Logging out of the browser does not stop this independent authorization. Close the worker window to stop immediately.
- The worker uses the existing SQLite task store with two additive tables: reminder_workers and desktop_attempts. It checks pending deadlines every ten seconds and claims the current due occurrence atomically. A 35-second heartbeat lease prevents concurrently active workers for the same operator; expired leases can be taken over. Clock changes and suspended processes may affect lease timing.
- The desktop notification is a small Tkinter window which is restored from minimized state and briefly raised above other windows. It displays only the number of newly due reminders, not private titles. Minimize the window to continue monitoring. This is not a native Windows Action Center toast, a registered Windows Service, or automatic login/startup integration.
- Reservations are stored before notification so restarting does not replay the same task/deadline. A successful popup callback is recorded as shown, not proof the user saw it. Failed or interrupted attempts are recorded as failed or unconfirmed and are not automatically replayed. A crash between reservation and display can therefore miss a popup; the task remains due and visible in Tasks. Snoozing or advancing a recurring task creates a new occurrence. Old attempt rows are pruned on worker polling; deleted tasks cascade-delete their attempt rows.
- The existing browser reminders remain independent; browser and desktop may both alert for the same occurrence. The Tasks workspace displays the operator's worker heartbeat state and current due attempt counts. The worker stops when its window is closed, the local user session ends, or authorization expires. No guarantee of delivery while the PC is asleep, shut down, or the interactive desktop is inaccessible.
- No new third-party dependencies. Requires a Python installation with Tkinter and an interactive desktop. No public credentials or runtime data are committed. Existing data/personal_tasks.sqlite3 is Git-ignored; back it up while all JARVIS processes are stopped.

## Windows acceptance

1. Stop JARVIS, fetch and switch to feature/v10.30-background-reminders. Run the tests below.
2. Start the dashboard and sign in. Create a harmless task due in one minute.
3. In a separate terminal, from the same repository, run `python reminder_worker.py`. Authenticate with your existing local operator account. Minimize the worker.
4. Close the browser and optionally stop the dashboard server. Keep the worker running. Verify that the reminder window appears when the task becomes due.
5. Restart the dashboard and verify worker status under Tasks. Stop/restart the worker and confirm the same occurrence does not replay. Snooze or create a new task and check the new occurrence. Close the worker window and verify stopped status.
6. If Tkinter is missing, test `python -m tkinter` and install a Python distribution with Tk support. Do not configure unattended startup or save a PIN in a script.

## Verification

12 Python tests passed on byte-identical copies of reminder_monitor.py, reminder_worker.py, personal_tasks.py and tests/test_reminder_monitor.py (Git blob hashes verified). Actual temporary SQLite task stores were used; the desktop callback and credential source were mocked. Cases cover due-only selection, restart deduplication, lease takeover, independent operators, failed/unconfirmed attempts, snooze, recurrence, cancellation and authorization.

18 task browser-controller assertions passed in V8 against the committed JavaScript, including four added worker-health assertions. JavaScript syntax checked, all 348 prior HTML IDs retained (349 unique), and static inspection found 207 distinct route/method pairs and no duplicate top-level Python function names.

```cmd
python -m pytest -q tests/test_reminder_monitor.py tests/test_personal_tasks.py tests/test_dashboard_routes.py
node tests/test_personal_tasks_ui.cjs
python launcher.py dashboard --host 127.0.0.1 --port 5000
```

Actual Windows popup rendering, local account adapter integration, full Flask startup, desktop delivery and the complete current-branch regression suite remain unverified. This is a manually started interactive worker, not a fully unattended operating-system service.
