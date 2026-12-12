JARVIS V10.9 — NVIDIA Vision Reliability Hotfix 2
Prerequisite: V10.9 + NVIDIA Camera Hotfix (the version reporting APITimeoutError).
Stop JARVIS, back up assistant.py and test_nvidia_vision.py, then overlay the ZIP in your project root. No .env, dashboard, identity or memory files are included. No new dependencies (Pillow is already required).

1. python test_nvidia_vision.py
   Tests the configured camera model with a synthetic red square, never the webcam.
2. If Omni fails: python test_nvidia_vision.py --model super --activate
   Tests NVIDIA's alternative early-access Nemotron 3.5 Super VL model. Saves only the camera model setting after the synthetic result passes. It uses the existing NVIDIA key; Ultra remains the text model. No automatic provider/model switch occurs.
3. python launcher.py dashboard --host 127.0.0.1 --port 5000
   Only test the webcam after the synthetic test passes. Previously granted NVIDIA camera opt-in still applies.

To restore Omni: python test_nvidia_vision.py --model omni --activate
To disable NVIDIA camera uploads: python setup_nvidia_vision.py --disable (restart JARVIS; existing OpenAI camera behavior may still be available if configured).

Changes: streaming final answer only; camera-only 120s HTTP timeout (configurable via JARVIS_NVIDIA_CAMERA_TIMEOUT, 15–180s), JPEG compression with maximum 768px side; token budget 4096; explicit diagnostic model selection; elapsed time and sanitized error type. No automatic retries or fallback after an NVIDIA camera request. The timeout is an HTTP timeout and elapsed-time check between chunks, not a hard wall-clock deadline; a stalled stream can take longer. The dashboard still waits for the full answer. Smaller frames can lose fine detail.

Tests: 13 isolated mocked camera tests and 11 previous NVIDIA provider tests passed. Python syntax compilation passed. Actual hosted endpoint behavior, access, Windows webcam and latency are not verified here. A timeout does not establish server overload, and this patch cannot guarantee recovery if NVIDIA is unavailable. Neither a synthetic result nor a camera description should be used for access-control decisions.
