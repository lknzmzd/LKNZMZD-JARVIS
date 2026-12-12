# V10.20 — Real System Telemetry (candidate)

## Changes

Replaces the previous synthetic host readings in Command Center and Operations and adds a detailed **System → Measured host telemetry** panel.

- CPU utilization from elapsed OS CPU-time counters; logical CPU count.
- RAM usage, total and available bytes from psutil.
- Used percentage, capacity and free space of the volume containing the JARVIS project (not necessarily the Windows system drive).
- Aggregate network receive/transmit bytes per second from host interface counters. This is measured traffic, not link capacity, internet speed, latency, or remote network discovery.
- Host process count, boot-based uptime, battery charge and AC status where supported.
- Optional NVIDIA NVML GPU index 0 load, temperature, memory usage/capacity and NVIDIA GPU count. No fabricated values for Intel/AMD or unsupported sensors.
- CPU temperatures only when a recognized CPU sensor is exposed by the OS. Windows commonly does not expose these through psutil.
- Unknown sensors show N/A. CPU and network rates need two samples; zero is a valid measurement. Counter resets return unavailable rather than a negative or invented rate.
- Bounded in-memory chart of the latest 30 received samples for CPU/GPU/RAM; missing measurements break the line. This is sample-index history, not a fixed-time or persistent record.
- Replaced invented numerical health scores with required-file check status, removed guessed task progress, and clarified configuration/dependency status versus live connectivity. The reactor, quantum visual and music animation remain decorative; simulation-mode hardware and legacy agent features are unchanged.

## Privacy and performance

Authenticated GET /api/system/telemetry uses the existing verified operator session and Cache-Control: no-store. Only aggregate host metrics are returned; no IP/MAC addresses, process names, credentials, command history or camera data. The collector does not send telemetry to cloud providers, write history to disk or alter the host. A process-wide lock and two-second cache avoid duplicate concurrent sampling. The dashboard polls separately every four seconds, including when WebSocket is connected, pauses new polls in hidden tabs, aborts timed-out requests and clears measurements on operator changes. Values older than 12 seconds since receipt are hidden. The endpoint reports the machine running Flask, which may differ from the browser's computer.

## Setup

Stop JARVIS, fetch and switch to feature/v10.20-real-telemetry. Install the updated requirements:

```cmd
python -m pip install -r requirements.txt
```

For supported NVIDIA GPUs only, optionally install the NVML Python binding:

```cmd
python -m pip install nvidia-ml-py
```

An installed compatible NVIDIA driver is required for GPU metrics. No additional NVIDIA cloud API key is needed. Restart JARVIS on localhost, hard-refresh the browser, and sign in. The first CPU/network sample may show N/A; verify again after the next sample. Open System for detailed readings. Compare with Windows Task Manager, noting that sampling intervals and network units may differ. Never overwrite the existing .env or data directory.

## Verification

- 16 Python unit tests passed on the exact GitHub collector and test blob contents (local git hashes matched).
- A real Linux host smoke test produced CPU, RAM, project disk, process count and network rate readings from psutil 7.2.2. No Windows host or physical GPU was used; optional GPU behavior was mocked.
- 21 assertions passed against the committed JavaScript in a V8 mocked DOM/controller harness, covering formatting, missing data, bounded history, stale samples, duplicate requests and session isolation.
- Reproduce with `python -m pytest -q tests/test_system_telemetry.py` and `node tests/test_telemetry_ui.cjs`.
- Full current-branch Flask integration, browser layout, live Windows/NVIDIA hardware and the complete regression suite remain unverified.

Scope is read-only host telemetry, not autonomous diagnostics, GPU support for all vendors, network probing, or production health monitoring. Keep JARVIS on localhost. No change to existing gesture, camera, voice, cloud reasoning or personal-memory routing was intended.
