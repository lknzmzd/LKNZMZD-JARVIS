# V10.18 — Spatial Intelligence & Interactive Windows (candidate)

## Scope

Builds on merged V10.17. The existing camera preview, one-hand cursor, pinch selection, hologram rotation, Chats/Status shortcuts and explicit camera stop are retained. The main cockpit and backend are unchanged.

- Three floating panels: AI core, providers, and local memory/voice status. The two data panels mirror already-displayed HUD summaries; no new API calls, personal fact contents, or cloud requests.
- Pinch and hold any panel to focus and move it. Overlapping panels use a deterministic front-to-back hit test; the focused panel moves to the front.
- Click a panel or use Tab followed by Enter/Space to focus it without gestures.
- Optional two-hand resize is off by default and requires gestures to be enabled first. Show two separated hands with both pinches open for at least 250 ms, then close both pinches and hold for at least 180 ms. Move hands farther apart or closer together to resize the focused panel. Release both to rearm.
- Resizing is bounded by the workspace, with minimum size where the available area permits. Loss of tracking or stale frames resets gesture state. One-hand selection is paused while two hands are present.
- Reset layout restores the three panel positions and sizes; Reset core also restores rotation. Positions, sizes and focus are temporary, not stored.
- No arbitrary DOM clicks, operating-system input, command submission, physical actions, or security changes. Opening Chats or Status still stops the camera.
- Reuses the local MediaPipe assets from V10.16. No new dependencies or API keys for existing installations.

## Windows acceptance

1. Stop JARVIS, fetch and switch to feature/v10.18-spatial-workspace, start the dashboard and hard-refresh.
2. Sign in, open Spatial workspace, start the camera, then enable gestures.
3. Hover a panel with one hand, pinch and hold, move it, release. Verify that only the selected panel moves.
4. Select another panel and verify it moves to the front when overlapping. Use Reset layout to restore all three.
5. Show two hands before enabling two-hand resize; no size change should occur.
6. Enable two-hand resize, select a panel, hold both pinches open briefly, pinch both and hold, then spread or close the hands. Release both. Verify the panel stays inside its area.
7. Lose tracking, stop the camera, or close the dialog; no further gestures should be accepted. Reopening requires enabling gestures again.
8. Verify existing rotation, navigation, memory and voice features. Keep the camera restricted to authorized environments.

## Verification

- 26 new spatial engine and mocked browser integration assertions passed against the committed JavaScript.
- 33 existing V10.17 gesture engine and mocked browser assertions passed against the updated gesture script.
- Both changed/new scripts parse. All 211 previous HTML IDs retained, 221 total with no duplicates.
- Reproduce with `node tests/test_spatial_interface.cjs` and `node tests/test_gesture_interface.cjs`.
- Actual webcam ergonomics, browser rendering of the expanded dialog, full Python and voice regression suites and live provider tests have not been performed for this candidate.

This is a bounded 2D browser workspace with spatial-style controls, not true 3D/AR or unrestricted desktop control. Panels can overlap intentionally; very small screens may require dialog scrolling. Some mirrored dashboard metrics are simulated or heuristic, not independently measured. No backend changes or runtime data migration are included.
