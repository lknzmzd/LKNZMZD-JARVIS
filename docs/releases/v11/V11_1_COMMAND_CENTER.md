# V11.1 Alpha 2 · Personal Command Center

This preview connects the existing operator stores to the home screen. It also adds a local electronics notebook, a Windows launcher and a signed-in Chromium check. Keep the dashboard on the loopback interface.

## First use

On Windows with Python 3.12 and the Python launcher, double-click `Start-JARVIS.cmd`. The first run installs the packages from `requirements.txt` into `.venv`, copies the example configuration only if `.env` is absent, and runs the interactive owner setup only if no credentials file exists. Dependency installation runs again if the requirements file changes. Subsequent launches reuse the environment. If the environment is incomplete, activate it and run `python -m pip install -r requirements.txt`.

For manual installation follow the [installation guide](../../INSTALLATION.md). Run `python launcher.py dashboard --open-browser` to open a browser after the local port is bound. Omit the browser flag to open the address yourself. Stop the process with Ctrl+C.

## Work from the conversation

Use **Auto** for the natural phrases below. Slash shortcuts go to the dashboard's built-in tools in all three modes. No provider key is needed for these shortcuts. Other Auto and Cloud requests may go to providers. Use the buttons or exact slash commands for sensitive content. Dictation has separate audio consent and can involve a speech service.

| Input | Result |
|---|---|
| `/today`, `Brief me`, `Günlük xülasə` | Read a local snapshot of due and upcoming tasks, plan progress, checkpoint counts, worker state and a recommended next step. |
| `/find invoice` | Look across tasks, plan goals and steps, current personal facts and permitted documents. Ctrl+K or Cmd+K opens the same search. |
| `/remind in 15 minutes to check the build` | Open a reminder preview with a local deadline. |
| `Xatırlat sabah saat 09:00 sənədləri yoxla` | Prepare a reminder for tomorrow at 09:00. |
| `Erinnere mich morgen um 13:15 an den Termin` | Prepare a reminder for tomorrow at 13:15. |
| `Напомни мне через 20 минут позвонить` | Prepare a reminder in 20 minutes. |
| `Bana 30 dakika sonra toplantıyı hatırlat` | Prepare a reminder in 30 minutes. |
| `/plan Prototype` | Open a draft plan. Add one step per line after the goal with Shift+Enter. A leading exclamation mark makes a step a review checkpoint. |
| `/help` | Display examples in the conversation. |

Reminder parsing recognizes a limited set of numeric times, today, tomorrow and ISO calendar dates. A clock time alone selects its next occurrence. Relative offsets round up to a whole minute. Review the date and title every time, especially around daylight-saving changes. An ambiguous repeated clock hour uses the browser's earlier occurrence. For other phrasing, choose the time manually. Nothing is scheduled until you save. Repeating reminders advance in fixed 24-hour or 7-day periods on completion. Keep the dashboard visible or run the separate [desktop reminder worker](../../../README.md#background-reminder-service) to receive alerts.

The three earliest pending tasks appear in **Up next** on larger screens. Click a title to edit it or the circle to complete it. **Tasks** lists all records, including completed ones. Editing requires a future deadline. Concurrent edits are rejected using the current revision. History records the old deadline and displays the current title. Additive synchronization still flags conflicting edits for manual resolution.

Plans start as drafts. Generated dependencies are sequential and editable. Approving a plan enables manual tracking. Steps never invoke tools or hardware.

## Private search

The dashboard sends a bounded POST request to the local server. Results use word overlap and phrase matching, with up to five results per source. Memory results show their review state. Document search uses the existing index, returns location and excerpt when content matches, and also checks filenames. Only owner/admin sessions can search documents. A failed source is identified separately from an empty result. The results are rendered as text and are not passed to a model. Search does not include raw chat logs, older memory revisions or bench records.

## Electronics lab

Expand **My bench notebook** to save an entry with a part or project name, the current board family, servo model, reference and observation. Include a reference or an observation. Keep credentials and other private material out of pasted logs. Up to 50 entries are available per owner/admin operator. Every save makes a separate entry. Delete individual notes from their details panel.

References are operator-supplied text. JARVIS does not fetch or certify them. Loading a note resets every electrical confirmation, the selected sketch and test eligibility. The lab never flashes firmware, opens a serial port or operates a device automatically. The [Alpha 1 workbench limits](V11_1_ELECTRONICS.md) still apply to all sketches.

## Upgrading and rollback

Stop JARVIS and back up your existing configuration and data in a private location. Keep existing accounts and secrets. Search uses the existing databases. Pending reminder edits use the existing revision and event tables. The new operator-owned notebook lives in `data/bench_log.sqlite3`, which is included in the optional personal backup utility. The file is unencrypted, as are the other local personal stores. Use a protected local account and disk.

If rollback is necessary, stop JARVIS, retain a private backup of any new data and restore the preceding Alpha 1 source. That version ignores the notebook. Edits to existing tasks remain visible. To revert data as well, restore your matching pre-upgrade backup separately. Never restore active tokens or downgrade to legacy JSON sessions.

## Verification

Run the following in a disposable checkout with synthetic data. The authenticated browser check uses a temporary copy and two synthetic operators. It checks reminder preview and editing, the briefing, search, plan creation, electronics confirmation reset, task completion, account isolation and a narrow viewport.

```sh
python -m pip install -r requirements.txt pytest playwright
python -m playwright install chromium
python -m compileall -q .
python -m pytest -q tests
python run_browser_tests.py
python run_workspace_layout_check.py
python run_operational_acceptance.py --browser
```

Manual acceptance still covers Windows first launch, installed voice devices, external model quality, actual electronics, and a separate review of legacy routes.
