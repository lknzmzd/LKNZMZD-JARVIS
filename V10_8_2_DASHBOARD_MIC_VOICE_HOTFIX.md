# Jarvis Core V10.8.2 - Dashboard MIC Voice Hotfix

This patch connects the J.A.R.V.I.S Core dashboard MIC button to real local microphone listening.

## Changed files

- `dashboard.py`
- `static/dashboard.js`
- `static/dashboard.css`

## What changed

- Added `/api/voice/status`
- Added `/api/voice/listen`
- Dashboard MIC button now calls the voice endpoint instead of showing a placeholder message
- Voice command flow:
  1. Python listens through the local system microphone
  2. Speech is converted to text using the existing `voice.listen()` function
  3. The recognized text is sent through the same dashboard command path as typed commands
  4. Jarvis returns an answer
  5. Jarvis speaks the answer using the existing TTS engine when available
- MIC button now visually enters a green live-listening state while recording

## Notes

This uses the microphone available to the Python/Flask process. Because Jarvis runs locally, this should use your Windows input device. If no speech is detected, check Windows microphone privacy permissions and default input device.

If you get a PyAudio error, install PyAudio inside the Jarvis `.venv`.
