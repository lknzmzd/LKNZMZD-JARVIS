# V10.16 — Cockpit, Login & Hand Tracking (candidate)

## Changes

- Top workspace navigation replaces the persistent left navigation rail. Chats and detailed system/operations panels open on demand; the original panel IDs and controls are retained.
- A viewport-constrained Command Center keeps the composer visible. Reactor geometry and particles scale with its available space. The console itself remains scrollable for long answers; detailed pages and dialogs may scroll when necessary.
- Operator login now supports typing the existing local account name, shows an inline error, and distinguishes an empty account list from a failed lookup. The server preserves exact PIN/passphrase characters instead of trimming them.
- No default operator account or authentication bypass. For a fresh repository folder, stop the application and run `python set_operator_pin.py` from that folder; create or update the local account and restart. Existing installations must keep their private configuration and data.
- Optional browser hand tracking uses local MediaPipe Hands assets (pinned npm package version 0.4.1675469240), explicit Start/Stop, mirrored camera preview, up to two hands, 21 landmarks per detected hand, and a visual-only pinch indicator. No gesture invokes a command or hardware action.
- Camera capture requires an authenticated session and user permission. Stop, close, logout/operator change, switching pages, or hiding/leaving the tab stops capture; pending permission results are discarded and released. No webcam frames are sent to the JARVIS server by this module.

## Setup

Use Node.js with npm installed, stop JARVIS, and run `python setup_hand_tracking.py` once. The installer downloads pinned assets from npm without running package lifecycle scripts. Assets are ignored by Git. No CDN scripts or model requests are needed during hand tracking. Existing NVIDIA camera analysis is separate and retains its own cloud privacy requirements.

Restart on localhost: `python launcher.py dashboard --host 127.0.0.1 --port 5000`. Hard-refresh the browser, sign in, open Hand tracking, then Start camera. Allow camera permission. Test both hands and Stop/Close. If another app or the existing camera bridge occupies the webcam, release it first.

## Verification

- Exact GitHub HTML and CSS blob contents were reproduced locally; Chromium layout checks passed at 1600x850, 1366x650, 1024x600, 390x844 and 390x600 with representative mock status data and long chat history. No document overflow, no reactor/console overlap, composer visible, login fields fillable, status dialog visible, and inactive dashboard hidden after switching pages.
- Nine synthetic lifecycle assertions passed against the hand-tracker factory. Reproduce with `node tests/test_hand_tracking.cjs`.
- All 178 previous HTML IDs retained, 197 total, no duplicates.
- No live Flask sign-in, actual MediaPipe model download or physical camera detection was tested in this environment. Full Python and voice regression suites have not been rerun for this candidate. Local user acceptance is required.

The primary layout is designed to fit one screen; chat history and detailed panels intentionally retain internal scrolling to prevent inaccessible content. Very short viewports use a compact mode. No autonomous gesture execution or background surveillance is implemented.
