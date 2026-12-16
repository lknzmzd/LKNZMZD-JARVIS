# V10.17 — Gesture Interface (candidate)

## What is new

Builds on V10.16's local MediaPipe hand tracking, preserving the existing camera preview, explicit camera permission and Start/Stop controls. The main cockpit layout, NVIDIA providers, voice, memory and tool routing are unchanged.

- Gesture control has its own explicit Enable/Disable button and is off by default, even after starting the camera.
- Use one clearly visible hand. A mirrored, smoothed index-finger cursor is mapped to a dedicated gesture surface (not the OS pointer).
- Hover a supported target for at least 250 ms with the thumb and index finger apart, then pinch and hold for at least 180 ms. Release between selections. Pinch ratio hysteresis and an open-hand arming interval reduce accidental activation.
- Rotate left/right changes the hologram by 30 degrees and synchronizes the central sphere in the Command Center. Reset restores rotation and the floating hologram's position.
- Pinch and hold the floating hologram to drag it within the bounded workspace. Release to drop it.
- Open Chats and Open Status open their existing dashboards and stop camera capture. Stop Tracking explicitly releases the camera. Mouse/keyboard can still operate the ordinary buttons.
- Two hands, missing/invalid landmarks, a gap in frames greater than 500 ms, or operator changes disarm gesture selection. The camera lifecycle retains stop-on-close, hidden tab, logout and page change behavior; a known expired session also stops capture.
- Gesture actions are explicitly allowlisted. No arbitrary DOM clicks, operating system automation, command submission, deletion, security changes or physical device actions are available from gestures.
- All inference remains local to the browser. The previous optional MediaPipe installation is reused; no new API keys, model downloads or Python dependencies are required if hand tracking already works.

## Windows acceptance

1. Stop JARVIS, fetch and switch to the feature/v10.17-gesture-interface branch. Start from the repository folder and hard-refresh.
2. Sign in, open Gesture Interface, click Start camera, and allow camera access.
3. Verify that only hand landmarks are shown until Enable gestures is clicked.
4. Hold one hand visible. Move the index finger while the thumb is apart. Check that the mirrored cursor follows and highlights only the intended control.
5. Hover Rotate Left, pinch briefly and hold. Expect exactly one 30-degree step; keeping the pinch closed must not repeat it. Release and repeat for Rotate Right.
6. Hover the floating hologram, pinch/hold until Dragging, then move and release. It must remain inside its area.
7. Test a second visible hand, loss of tracking and disabling gestures; no action should be triggered.
8. Select Open Chats or Open Status with a deliberate pinch. Verify that the camera permission indicator disappears and the selected window opens. Reopen Gesture Interface to start again.
9. Verify the dashboard, text chat, memory and voice controls still work. Do not test unsafe legacy hardware actions.

## Verification

33 assertions passed against the exact published gesture JavaScript in a V8 synthetic landmark and mocked browser wiring harness. Reproduce with node tests/test_gesture_interface.cjs. Nine prior hand-tracker factory lifecycle assertions were rerun against the exact published hand-tracking JavaScript and passed. Both scripts parsed successfully. All 197 original HTML IDs remain (211 total, unique); gesture element references exist in the template.

Actual Windows webcam gesture ergonomics, browser rendering of the new dialog and the full Python/voice regression suite have not been tested for this candidate. This is a bounded first gesture interface, not unrestricted hands-free control of all JARVIS pages. Opening another panel deliberately ends the camera session. The angle/drag position are session-local visual state, not persistent settings. Keep the application on localhost and only use cameras where authorized.
