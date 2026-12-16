# V10.29 — Intelligent Planning Engine (candidate)

## Scope

Builds on merged V10.28. Open **Tasks → Open planning workspace** to create and track operator-owned plans. The new planner is independent of the legacy command and hardware action planner.

- Up to ten saved plans per operator, with 1–12 user-defined steps each and goals/titles up to 200 characters.
- Dependencies refer to distinct earlier step numbers. This construction prevents self-dependencies, cycles and forward references. Independent steps may be completed in parallel order. A dependent step becomes ready only when all prerequisites are marked complete.
- Save a draft, explicitly approve it, then record manual step completion. Marked checkpoint steps require a separate explicit review confirmation before completion.
- Progress is the actual number of operator-marked completed steps divided by the total, not a time estimate or externally verified execution result.
- Load an existing draft or active plan into the editor and explicitly save a revision. The current plan is replaced and all previous approval, reviews and progress are reset; older revisions are not retained as history. Cancel or complete a plan before deleting it.
- SQLite transactions and exact revision checks prevent silent stale updates; identity is derived from the verified operator session. Local storage: data/personal_plans.sqlite3 (Git-ignored, not separately encrypted).
- No AI provider calls, tool dispatch, hardware actions, automatic scheduling or automatic execution. The optional outline is a fixed generic template, not AI-generated task decomposition. Existing reminders remain separate and unchanged.
- The browser clears its state on close, page change or operator change and ignores late responses. Closing a panel cannot undo a server-accepted save.

## Example

Enter a goal, then one step per line:

```text
- | Define requirements
- | Gather test data
1,2 | Implement changes
3 | ! Review test results
4 | Record release outcome
```

A dash means no prerequisites. Numbers separated by commas identify earlier steps. An exclamation mark before the title adds an approval checkpoint. Create draft, approve plan, and complete each ready step after actually performing it. For checkpoints, confirm review first.

## Local acceptance

Stop JARVIS, fetch and switch to feature/v10.29-intelligent-planning, run the focused tests below, start the dashboard on localhost and hard-refresh. Sign in, open Tasks and then the planning workspace. Create the example plan, approve it, verify both independent steps can be tracked, verify dependent steps are blocked, review a checkpoint and complete the plan. Test a revision reset and operator separation. No new dependencies beyond the previous requirements (pytest and Node are needed for running tests).

```cmd
python -m pytest -q tests/test_personal_plans.py tests/test_personal_tasks.py tests/test_dashboard_routes.py
node tests/test_personal_plans_ui.cjs
node tests/test_personal_tasks_ui.cjs
python launcher.py dashboard --host 127.0.0.1 --port 5000
```

## Verification

18 Python tests passed on byte-identical copies of the published personal_plans.py and tests/test_personal_plans.py (Git blob hashes verified). Tests use temporary SQLite databases. 22 planning UI assertions and 14 existing task UI assertions passed in a mocked JavaScript controller harness against the committed scripts. JavaScript syntax checked. All 334 previous HTML IDs retained, 348 unique IDs total, and 207 distinct literal route/method pairs with no duplicate top-level Python function names by static inspection.

Actual Flask startup, real Windows rendering, full repository regression suite and live V10.28 embedding inference have not been tested in this run. The planning workspace is a deterministic dependency and approval tracker, not an autonomous executor, AI goal-decomposition service, calendar scheduler or revision audit history.
