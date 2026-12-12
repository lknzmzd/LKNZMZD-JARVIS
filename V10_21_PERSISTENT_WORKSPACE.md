# V10.21 — Persistent Spatial Workspace (candidate)

## What is new

Builds on merged V10.20. The Spatial workspace now supports up to eight named, operator-specific profiles. Each profile saves normalized positions and sizes of the three floating panels, their stacking order and focused panel, hologram angle, and Standard or Compact Command Center density.

- After verified sign-in, the active profile's density and angle restore; its panel geometry restores on the first opening of Spatial workspace. A different viewport rescales the saved geometry. Reset layout remains an unsaved operation.
- Save current layout creates or replaces a named profile and makes it active. Replacement, Load & activate, Delete and Reload require confirmation where they could discard settings or unsaved changes. Selecting an existing profile alone does not apply it.
- Unsaved gesture movements are temporary. Saved data is never updated automatically by a gesture, window resize or camera frame.
- Profile actions use ordinary mouse/keyboard controls. Loading a profile stops tracking; a profile cannot start a camera, enable gestures, submit commands or change hardware permissions.
- Profiles are stored in the Git-ignored local data/workspace_profiles.sqlite3 database, keyed to the verified operator name using the same case-insensitive naming convention as local operator authentication. The authenticated endpoint rejects caller-supplied operator identities and malformed or oversized payloads; revisions prevent silent lost updates across tabs. Logout/operator change clears the visible profile state and returns to default density and geometry. No cloud requests or new dependencies are needed.

## Setup and acceptance

Stop JARVIS, fetch and switch to feature/v10.21-persistent-workspace, start the dashboard from the repository directory and hard-refresh. Sign in, open Spatial workspace, arrange the panels and set the hologram angle. Choose Standard or Compact density, enter a name (e.g. Engineering) and click Save current layout. The active profile should be displayed. Create a second profile with a different layout, then use Load & activate to switch. Restart JARVIS and confirm the last active layout returns. Resize the browser and verify that the floating panels remain inside their workspace. Delete a test profile and verify the resulting state. Test a separate local operator if available, and confirm the first operator's profile is not exposed. Check existing hand tracking and telemetry. Back up the private data directory while JARVIS is stopped if you need to transfer profiles between installations; do not commit it.

## Verification

- 26 Python tests passed on byte-identical copies of the published workspace_profiles.py and tests/test_workspace_profiles.py, including SQLite persistence across store instances, isolation, revision conflicts, input validation and invalid-write rollback.
- 19 new profile-controller assertions passed in V8 against the published JavaScript.
- 33 prior gesture assertions and 31 spatial integration assertions passed in V8 with synthetic landmarks and mocked browser wiring. The spatial suite includes five new capture/restore, responsive reflow and reset assertions.
- Run `python -m pytest -q tests/test_workspace_profiles.py`, `node tests/test_workspace_profiles_ui.cjs`, `node tests/test_spatial_interface.cjs` and `node tests/test_gesture_interface.cjs`.

The complete Flask application, real browser rendering, Windows restart/sign-in and physical gesture acceptance have not been tested for this candidate. This is profile-based restoration of the existing bounded 2D workspace, not a fully customizable desktop/window manager. The active profile is one preference per operator, not per device or conversation; multi-device edits use revision conflict checks. Profiles are not encrypted separately from the other local data. Only layout preferences are persisted, not sensor readings, camera images, credentials, or conversation contents.
