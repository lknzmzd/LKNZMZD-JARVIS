# V11.1 Alpha 1 — Electronics Intelligence Workbench

V11.0 RC3 corrected workflow 49782490459 passed. This user-directed development preview is not a declaration of stable V11.0 or production readiness.

## Workflow
1. Open Electronics lab and choose Identify components from a photo. Existing NVIDIA image analysis checks provider/model, previews the selected JPEG/PNG and requires explicit per-request consent. The electronics prompt requests visible positions, markings, candidate models, uncertainty and verification questions. A model answer is unverified; no automatic inventory import or wiring instruction is trusted. Use only authorized personal photos.
2. Return to Electronics lab and confirm exact board and datasheet. The temporary, tab-local checklist supports ESP32-C3 SuperMini and ESP32-CAM. Other parts require identification before recipes. Closing/signing out clears local fields.
3. Generate a serial diagnostic for a confirmed board, with external hardware disconnected. Select correct board, programming method and port. For C3 native USB verify CDC settings. Compile and upload yourself; expect serial heartbeat at 115200.
4. Conditional C3 servo recipe unlocks only after operator asserts serial test passed, exact positional servo model, 50 Hz/1500 us center and 3.3 V signal compatibility, verified free exposed GPIO4, rated separate supply/common ground/no backfeed, and an unloaded secured mechanism. Do not assume clone pinout or wire colors. Arduino-ESP32 core 3.x, compile target guard. PWM output is requested only after explicit CENTER serial line, one attempt per reset, then detached after 1.5 seconds if write succeeds. Servo power-on movement may occur regardless of software. Use only low-voltage bench hardware; disconnect supply after observation. This code is a template, not compiled or hardware validated.
5. Paste compiler/serial output or observations, prepare a local Ollama chat draft containing selected code and evidence. Nothing is sent or executed automatically; review before submitting. Local Ollama must be configured for AI-assisted revision. No automatic revision application, persistent inventory, CAD, pinout inference, live camera overlays, flashing or serial-port access.

## Technical references
- Espressif Arduino LEDC: https://docs.espressif.com/projects/arduino-esp32/en/latest/libraries/ledc.html
- ESP32 core 2.x to 3.x API migration: https://docs.espressif.com/projects/arduino-esp32/en/latest/migration_guides/2.x_to_3.0.html
- C3 serial connectivity: https://docs.espressif.com/projects/esp-idf/en/latest/esp32c3/get-started/establish-serial-connection.html
- Servo electrical specs and pin polarity are model-specific; use the actual manufacturer's datasheet. For example https://www.pololu.com/product/3424/faqs explicitly advises checking supply voltage and connector orientation.

## Verification
Controller simulations test unknown board rejection, each electrical confirmation, camera-board recipe separation, explicit copy, local draft, session reset and vision preset consent. Full CI is required; no physical boards, actual photos, live provider, Arduino compiler or serial port were used in this implementation. Future work should add verified source-backed catalog entries, compile tests and actual bench measurements before broadening firmware generation.
