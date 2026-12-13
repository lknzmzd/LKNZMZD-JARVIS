# V10.26 — Intelligent System Diagnostics (candidate)

Builds on merged V10.25, including Agent Council and Offline AI. The Diagnostics dialog interprets the existing measured host telemetry without calling an AI model or changing system settings.

## Diagnostic rules

| Metric | Warning threshold | Consecutive samples | Recovery threshold |
| --- | --- | --- | --- |
| CPU utilization | 90% | 3 | 80% |
| RAM utilization | 90% | 3 | 80% |
| Project volume utilization | 90% | 1 | 85% |
| CPU temperature (supported sensors) | 85 C | 3 | 75 C |
| NVIDIA GPU 0 temperature (optional NVML) | 85 C | 3 | 75 C |

Recovery requires two consecutive readings at or below the recovery threshold. Duplicate cached and out-of-order samples do not increase the warning streak. Skipped samples, clock changes and gaps greater than 12 seconds reset the streak. A lost sensor or monitoring gap is recorded separately from an actual recovery. Missing sensors display N/A, not a healthy reading. Thresholds are generic screening heuristics, not manufacturer-specific thermal limits or a safety certification.

## Interface and scope

- The existing authenticated telemetry polling supplies host warnings and a count in the Diagnostics button without an extra background request.
- The panel displays actual readings, warning thresholds, conservative troubleshooting suggestions and the latest 50 warning/recovery/sensor-loss/gap transitions. History contains aggregate host data only, is shared by signed-in operators, is held in memory and resets with the server process.
- Opening Diagnostics or clicking Refresh local checks reads the existing redacted provider configuration and last recorded request outcomes, plus a bounded TCP connection probe to 127.0.0.1:11434. A listening port does not prove that Ollama or a model is healthy. Use Offline AI for model discovery and test generation. No cloud health requests are sent.
- Monitoring depends on the existing authenticated telemetry requests, not a background Windows service. It does not record problems while the application is closed or no dashboard collects samples. The dashboard clears stale readings and operator session state.
- Recommendations are deterministic, read-only and advisory. The module does not kill processes, delete files, restart services, modify configuration or dispatch commands. No new dependencies, runtime data migration, storage of private text or cloud uploads.

## Windows acceptance

Stop JARVIS, fetch and switch to feature/v10.26-system-diagnostics, launch the dashboard on localhost and hard-refresh. Sign in, open Diagnostics, inspect measured values and provider outcomes. Compare the readings with Task Manager. Do not deliberately overheat or overload a computer to trigger warnings; the test suite uses synthetic samples. Start and stop Ollama if convenient, click Refresh local checks and verify the corresponding port result. Verify existing telemetry, offline intelligence and Agent Council still work.

## Verification

- 22 Python tests passed on local copies of the published diagnostic module and test file; Git blob hashes matched. Includes deduplication, sustained thresholds, hysteresis, missing sensors, gap handling, history bounds and mocked loopback probe.
- 14 new diagnostics UI assertions and 21 previous telemetry UI assertions passed in V8 against the committed JavaScript using mocked browser interfaces.
- JavaScript syntax checked; all 309 existing HTML IDs retained, 320 total unique IDs.
- Reproduce with `python -m pytest -q tests/test_system_diagnostics.py`, `node tests/test_system_diagnostics_ui.cjs` and `node tests/test_telemetry_ui.cjs`.

Actual Windows hardware, real browser rendering, full Flask integration, live Ollama/NVIDIA services and full current-branch regression suite have not been tested for this candidate.
