# LKNZMZD JARVIS

**Core V11.2 Alpha 1 — Voice Sessions and USB Bench (development preview)** | Experimental personal AI assistant

A modular Python personal assistant combining cloud reasoning, on-demand visual analysis, local operator memory and an interactive browser command center. Developed as part of the LKNZMZD engineering ecosystem.

## Start with the assistant

Sign in, then try these in **Auto**. You can also use the buttons under the conversation.

| Request | What happens locally |
|---|---|
| `Brief me` or `/today` | Review deadlines, plans, checkpoints and the desktop reminder worker. |
| `Remind me in 20 minutes to call home` | Edit the time, priority and repeat interval before saving. |
| `Xatırlat sabah saat 09:00 sənədləri yoxla` | Review a reminder for tomorrow morning in your browser's local time. |
| `/find circuit` or Ctrl/Cmd + K | Search your tasks, plans, memory and permitted document excerpts together. |
| `/plan Prepare demo` | Add one step per line with Shift + Enter. Review dependencies before saving a draft. |
| `/brief Circuit` or `Brief me on Circuit` | Read a project update and choose a follow-up based on matching local records. |
| `/parts` or `/parts ESP32` | Manage local inventory or filter by part, storage location or reference. |
| `/build Rover` | Check an existing build or start a parts list with that name. |
| `/missing` or `What parts am I missing?` | Show combined shortages across saved builds. |
| `/voice` or Alt + V | Ask a question, interrupt speech and review drafts. |
| `/bench` | Test simulated controls or explicitly connect a supported USB board. |
| `/help` | Show local shortcuts. |

These shortcuts need no AI key. Other Auto requests can use configured providers. See the [command guide](docs/releases/v11/V11_1_COMMAND_CENTER.md) for supported phrases, limitations and verification.

## Voice sessions and USB bench

After [setting up JARVIS](#quick-start-on-windows), sign in on localhost. No AI key, microphone or board is required to try the typed controls and simulator.

### Have a conversation

1. Open **Voice session** with **Alt + V** or `/voice`. Select the spoken language and a matching local playback voice. If none is installed, replies stay on screen. Spoken input and playback depend on browser and OS support. Most summaries are in English.
2. Choose **Listen once** or **Start 5 turns**. The session stops after five phrases or 90 seconds, whichever comes first. Silence, permission failures and loss of tab visibility also stop capture. Listening pauses during answers. Press **Interrupt & listen** during playback to start a new turn, or **Stop** to end it.
3. Try “What time is it?”, “Saat neçədir?”, “Brief me”, “Brief me on Rover”, “Show sources”, “What parts am I missing?” and “Repeat”. Say “Stop listening” when the mic is active. “Remind me in 15 minutes to check the board” opens a draft for review. Edit the transcript or type directly and use **Ask here**.
4. For other questions, optionally disable Ollama cloud features, set `JARVIS_OLLAMA_LOCAL_ONLY=1` before launch, and choose an installed model under **Local AI & follow-ups**. Only the previous AI exchange is included, within a length limit. A model reply is display text and cannot trigger an action. Closing clears the voice panel. Moving text into normal chat leaves it unsent. Check your chat mode before sending.

On-device recognition requires [browser support and a language pack](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition/processLocally). If unavailable, type or explicitly opt into the browser service for a listening session. That service may transmit your audio to its provider and is disabled in Local Ollama mode. Browser audio services are separate from the Python voice integration. JARVIS does not run a background wake word listener here.

### Try the simulator

Sign in as an owner or admin, enter `/bench`, click **Run simulator**, then **Ping**. Pick a color and click **Pulse**. Use **Voice session** inside the bench to ask “Board status” or say “Light amber” and review the selection. Speech never opens a serial port or writes a command.

### Connect a board

The only live profile is the [Espressif ESP32-C3-DevKitM-1 with its onboard RGB LED on IO8](https://docs.espressif.com/projects/arduino-esp32/en/latest/boards/ESP32-C3-DevKitM-1.html). Use a bare, verified board with only its USB cable attached. **Do not use the beacon on a SuperMini, ESP32-CAM or an unknown variant.** No motors, relays, arbitrary pin writes or general serial console are enabled. Leave the existing hardware and simulation settings at their safe defaults.

1. From the bench, download and review `jarvis_beacon.ino`. Manually load it in Arduino IDE with the **ESP32C3 Dev Module** profile, Arduino-ESP32 **3.3.7** and **USB CDC On Boot disabled**. Confirm the board and port before flashing, which replaces existing firmware. Close Serial Monitor.
2. Restart from the project directory with `python launcher.py dashboard --bench-usb --open-browser`. Use a [Web Serial](https://developer.mozilla.org/en-US/docs/Web/API/Web_Serial_API) capable browser on localhost. The startup flag only enables the dashboard controls. The browser manages its own device permission. Flask never opens a port.
3. In `/bench`, expand **Connect an ESP32-C3-DevKitM-1**, confirm the setup and choose that board’s port. Opening a port may reset the board. Wait for fresh uptime and free heap samples, then click **Ping**. A matching reply tests the protocol. It cannot authenticate a board.
4. Choose a color, press **Pulse**, then confirm within 12 seconds. The firmware limits a pulse to three seconds. **Light off** requests an early stop. Observe the actual light, wait for the reported on/off cycle and record your observation separately. Save the JSON test record before closing or starting another session. An acknowledgment alone cannot verify a physical result. Simulated evidence is labeled and cannot be marked as physically observed.
5. Disconnect when finished. The session also ends on telemetry loss, missing acknowledgments, a board restart, hiding the page or after five minutes. Restart without `--bench-usb` to return to simulator-only mode. You can revoke serial permission in browser site settings.

### Verify sketches without flashing

With Node.js 20+ and Arduino CLI installed (tested with CLI 1.6.1), run these from the repository root. The ESP32 core download is large. The check compiles the exact exported sketches into temporary folders, verifies the binaries and removes them. No upload or device detection is performed.

```sh
arduino-cli core update-index --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli core install esp32:esp32@3.3.7 --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
node check_firmware.cjs
```

The four targets are `beacon`, `serial_c3`, `serial_cam` and `servo`. Pass individual names to limit the run. The two serial tests exercise compilation for ESP32-C3 and ESP32-CAM. The existing conditional servo sketch remains a manually reviewed, separate experiment. Compiling it does not validate servo compatibility.

**Electronics lab → Manufacturer references** links to the [ESP32-C3](https://documentation.espressif.com/esp32-c3_datasheet_en.pdf) and [ESP32](https://documentation.espressif.com/esp32_datasheet_en.pdf) chip datasheets, [Ai-Thinker ESP32-CAM schematic](https://docs.ai-thinker.com/_media/esp32/docs/esp32_cam_sch.pdf), and TowerPro [analog](https://towerpro.com.tw/product/sg90-analog/), [digital](https://towerpro.com.tw/product/sg90-7/) and [continuous rotation](https://towerpro.com.tw/product/sg90-360-degree-continuous-rotation-servo/) SG90 variants. The continuous model is excluded from centering. Compare your exact revision, ratings and signal specifications. Adding a reference to a notebook draft leaves every verification step to the operator.

For automated checks, run `python -m pytest -q tests`, `python run_browser_tests.py` and `python run_operational_acceptance.py --browser` in a disposable checkout with Playwright Chromium installed. With g++ and Node available, the tests exercise the firmware loop using synthetic serial input, time and RGB pins. The signed-in browser test uses simulated speech, model and Web Serial interfaces. These tests cannot assess microphone accuracy, actual playback, physical board behavior or a live local model.

## Project briefings and parts planning

Use a distinctive project name in your reminders, plan, notes and filenames. Try `/brief Rover` or, in Auto, `Jarvis, brief me on Rover`. The console summarizes matching records and suggests one useful follow-up. With the briefing as your last reply, type `show sources` or `remind me about this tomorrow at 9 am` in Auto. The shortcuts `/sources` and `/follow in 30 minutes` work in any mode. Confirm the follow-up in the editor. Clearing the console or changing conversations drops this context. Commands starting with a slash stay local in all chat modes. Natural phrases are shortcuts in Auto only. General chat may use a cloud provider.

Briefings use the same local keyword search as Ctrl/Cmd + K. They show up to five results per source and flag unavailable or limited sources. This is a snapshot based on matching words, so similar names can overlap. Search now includes bench observations and planned builds for owner and admin accounts. Source text and references are unverified. Only a signed-in operator's own records are included.

1. Open **Parts planner** or enter `/parts`. Add each component, its on-hand quantity (zero is allowed), storage location and an optional reference. References stay as text.
2. Open **Builds** and give each project a name. Choose a batch size and the units of each part needed for one copy. Each preview compares that build alone against the current stock.
3. Open **Missing** to combine demand from every saved build. For example, with three boards on hand and two builds needing two each, each build fits alone but the combined list is short one board. Export a CSV or review a reminder. No purchases, hardware actions, reservations or stock deductions occur.
4. Update counts manually. Remove completed build lists from the forecast when finished. To delete a part, remove its build references first. Refresh after changing data on another tab. A stale revision cannot overwrite newer records.

The planner is for owners and admins. Limits per operator are 150 parts, 20 builds and 30 distinct parts per build. Bench data remains local and unencrypted in `data/bench_log.sqlite3`, already included in the personal backup utility. The new table is created on demand. Before upgrading, stop the dashboard and privately back up configuration and data. Reverting to Alpha 2 ignores the extra table. Retain the database to keep the planner records. CSV downloads contain private text and are outside the backup.

## Features

- NVIDIA Nemotron 3 Ultra reasoning and optional OpenAI text fallback.
- NVIDIA Nemotron 3.5 Super VL camera analysis (explicit opt-in; images leave the device).
- Optional Ollama local chat with no automatic cloud fallback in local-chat mode.
- Offline AI workspace with installed-model discovery, local document answers and inference metrics; requires local-only Ollama configuration. See [V10.25 candidate notes](docs/releases/v10/V10_25_OFFLINE_INTELLIGENCE.md).
- Operator-scoped SQLite facts, conversation history, memory revisions, profile fields and bounded relationship search.
- Named conversations, approved response styles, streaming in cloud-chat mode and formatted code.
- Flask HUD, authenticated status polling, command console and separate Operations view.
- Authenticated local read-only workflows: preview, bounded arithmetic chaining, system/time/disk/battery inspection and stop-on-failure.
- Consent-gated multilingual voice dictation, editable transcripts and explicit local speech playback.
- Viewport-fit cockpit, on-demand status panels, clearer local operator login and optional browser hand tracking.
- Opt-in local gesture cursor, deliberate pinch selection, hologram rotation and bounded drag with interface-only actions.
- Three floating spatial panels with individual pinch drag, focus, optional two-hand resize and bounded layout reset.
- Authenticated image-plus-text analysis with local preview, per-request NVIDIA consent, local provider diagnostics and optional editable local follow-up.
- Authenticated measured host CPU, RAM, project-volume, network and optional NVIDIA GPU telemetry; unsupported sensors display N/A.
- Up to eight operator-specific spatial workspace profiles with normalized geometry, rotation and compact/standard Command Center density.
- Operator-specific document library, local keyword retrieval and explicitly approved NVIDIA answers with numbered source excerpts.
- Persistent operator-specific personal tasks, due reminders, priorities, fixed-interval recurrence and completion history.
- Optional independently launched desktop reminder worker with durable occurrence reservations, bounded retries for explicit delivery failures, operator authorization and heartbeat status.
- Authenticated local reminder service start, status and graceful stop commands; no unattended startup or stored PIN.
- Bounded NVIDIA single-pass or specialist/critic council with mode-specific consent, role-specific analysis and partial-result handling.
- Read-only measured host diagnostics with sustained resource warnings, recovery tracking and local provider/service checks.
- Local personal knowledge graph linking current memory, document names and tasks with source-backed and operator-approved relationships.
- Explicit local Ollama embedding retrieval over private document fragments or personal memory, with hybrid ranking and cited excerpts.
- Persistent operator-owned plans with validated step dependencies, explicit checkpoint reviews and manual progress tracking.
- On-demand private daily briefing in Tasks with due and upcoming tasks, plan checkpoints, reminder worker status and project disk space.
- Explainable local context guidance with Balanced, Focus, Planning and Maintenance modes; suggestions only.
- Optional session-local proactive guidance badge and deduplicated maintenance alerts while the dashboard is visible.
- Authenticated encrypted task bundle export, preview and conflict-safe import between devices; optional foreground additive task synchronization.
- Optional separate loopback-only server mailbox over SSH tunnels, with token authentication and conditional bundle replacement.
- Existing skill registry, approval workflows, simulation-mode hardware and optional voice/Spotify integrations.

This is a research/development system, not a production security or autonomous hardware controller. Host resource readouts are measured when supported; hardware simulation and decorative HUD animations remain. Cloud services require separate credentials and availability; not all legacy endpoints have been audited.

## Architecture

```mermaid
flowchart TD
  UI[HUD / Chat / CLI] --> R[Command and context routing]
  R --> M[Operator memory / SQLite]
  R --> N[NVIDIA text reasoning]
  R --> V[Opt-in camera vision]
  R --> O[Optional local Ollama]
  R --> T[Skills / approvals / simulation]
```

## Quick start on Windows

Install Python 3.12 with the Windows Python launcher. Extract the full folder, then double-click **Start-JARVIS.cmd**. The first run creates a virtual environment, installs the core packages and asks you to create a local owner. Existing credentials and configuration stay in place. The dashboard opens after the local port is bound. Keep the command window open while you use JARVIS. Press Ctrl+C to stop it.

### Manual setup (Windows CMD)

From the repository root, using Python 3.12 (recommended for optional dependencies):

```cmd
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
python set_operator_pin.py
python launcher.py dashboard --host 127.0.0.1 --port 5000
```

Open <http://127.0.0.1:5000> and sign in using the owner account created locally. No default login is provided. For an existing installation, never overwrite `.env` or `data/`; see the installation guide.

## Background reminder service

```cmd
python launcher.py reminders
python launcher.py reminder-status
python launcher.py reminder-stop
```

Each command prompts for your existing local operator credentials. Run status or stop from a separate terminal while the worker is running. See [V10.32 service management](docs/releases/v10/V10_32_SERVICE_MANAGEMENT.md) and [V10.31 delivery reliability](docs/releases/v10/V10_31_REMINDER_RELIABILITY.md). Runtime and Windows acceptance remain pending for these candidates.

## Personal daily briefing

Sign in, open **Tasks → Daily briefing** to review local priorities and service status. No cloud requests or automatic execution. See [V10.33 release notes](docs/releases/v10/V10_33_DAILY_BRIEFING.md).

## Context-aware guidance

In **Tasks**, select a context mode and click **Daily briefing & guidance**. High-severity issues remain prioritized, with explicit reasons and missing-data indicators. See [V10.34 release notes](docs/releases/v10/V10_34_CONTEXT_GUIDANCE.md).

## Secure task transfer

Use `python device_sync.py export tasks.jarvis-sync` on the source and `python device_sync.py preview tasks.jarvis-sync` followed by `python device_sync.py import tasks.jarvis-sync` on the destination. Each requires local authentication and a separate strong transfer passphrase. See [V10.35 release notes](docs/releases/v10/V10_35_DEVICE_SYNC.md) for limitations.

## Central server relay

Use the separate `sync_relay.py` and `relay_client.py` utilities to transfer encrypted task bundles through a private SSH tunnel. Do not expose the dashboard or relay directly to the network. See [V10.36 server setup](docs/releases/v10/V10_36_SERVER_RELAY.md).

## Proactive intelligence

In **Tasks**, enable proactive guidance for this session. JARVIS checks local signals while the dashboard is visible, with bounded notification frequency. See [V10.37 release notes](docs/releases/v10/V10_37_PROACTIVE_INTELLIGENCE.md).

## Automated relay recovery

On the trusted server, replace the foreground relay serve command with `python relay_supervisor.py --port 8765` after stopping the existing relay. Bounded crash restarts; no task replay or automatic repair. See [V10.38 recovery design and tests](docs/releases/v10/V10_38_SYSTEM_RECOVERY.md).

## Dashboard security boundary

The dashboard now requires operator authentication for API access, with shared legacy routes restricted to owner/admin. Use http://127.0.0.1:5000 only. WebSocket monitoring and new Spotify account linking are temporarily disabled; authenticated polling and existing Spotify connections remain. See [V10.39 audit](docs/releases/v10/V10_39_SECURITY_AUDIT.md).

## Legacy job execution isolation

Legacy queued device actions are disabled pending a per-action authorization redesign. Existing job history remains readable without replay or modification. Interrupted jobs display unknown outcomes; previously queued jobs display quarantined. The old quick-action and emergency queue buttons are disabled, not physical safety controls. Personal tasks, planning and reminder workers are separate. See [V10.40 release notes](docs/releases/v10/V10_40_LEGACY_ISOLATION.md).

## Full regression

Use a disposable clean checkout (not a live JARVIS installation) with no real credentials or runtime data. Run `python -m pytest -q tests` and `python run_browser_tests.py`. CI now discovers the complete Python and JavaScript test collections on Windows and Linux. See [V10.41 verification scope](docs/releases/v10/V10_41_FULL_REGRESSION.md).

## Continuous additive task synchronization

On each laptop with a verified SSH tunnel to the private relay, run `python continuous_sync.py`, authenticate and explicitly authorize sharing current task records. New IDs synchronize automatically; conflicting edits stop the worker and deletions remain local. See [V10.42 design and limitations](docs/releases/v10/V10_42_CONTINUOUS_SYNC.md).

## Agent reasoning modes

In Agent Council choose **Single pass** (one NVIDIA request) or **Specialist + critic** (up to two). Each requires explicit consent; changing mode clears consent. Results show call count and elapsed time, not an accuracy score. General successful answers no longer build a full legacy context snapshot. See [V10.43 evaluation design](docs/releases/v10/V10_43_AGENT_OPTIMIZATION.md).

## Personal memory review

In Memory → Personal Cognitive Memory, acknowledge the displayed fact and filter for facts that need review. Changed values invalidate prior acknowledgments; age-based reminders do not certify truth. See [V10.44 memory architecture](docs/releases/v10/V10_44_MEMORY_ARCHITECTURE.md).

## Dashboard polling optimization

Core status polls every 15 seconds; Spotify polls every 10 seconds during playback or 30 seconds otherwise. These automatic reads pause while hidden or processing a command. Detailed pages refresh on navigation or Global Refresh rather than being rebuilt every six seconds. See [V10.45 performance design](docs/releases/v10/V10_45_PERFORMANCE.md).

## Responsive workspace shell

Desktop layouts use a left workspace rail; narrower or shorter viewports use a collapsible launcher. Focus console hides the decorative hero/status footer without clearing a conversation. Narrow screens allow vertical scrolling to keep controls reachable. See [V10.46 interface design](docs/releases/v10/V10_46_INTERFACE.md).

## Deployment readiness and recovery rehearsal

Run `python -m pip check` and `python deployment.py check` before deployment. The local backup/verify/stage utility snapshots supported personal SQLite stores into private directories outside the repository; no live restore. See [V10.47 deployment acceptance](docs/releases/v10/V10_47_DEPLOYMENT.md).

## V11.0 release candidate

Run `python launcher.py --version` or `python launcher.py release` for the canonical release identity. The supported dashboard entry point validates conservative startup flags before runtime imports and remains localhost-only. The status UI accurately reports polling, not active WebSocket service. See [V11.0 RC1 acceptance](docs/releases/v11/V11_0_RC1.md); a release candidate is not a production certification.

## RC2 operational acceptance

The local login endpoint limits credential checks to eight per rolling minute per dashboard process, with a single check in flight. A disposable CLI HTTP acceptance check runs in Windows/Linux CI. See [RC2 acceptance](docs/releases/v11/V11_0_RC2.md). Local login limits are not a production authentication service.

## RC3 session reliability

Stop all old JARVIS processes before upgrading. Existing accounts and PINs remain; sign in again because old JSON session tokens are no longer accepted. Dashboard sessions now use transactional SQLite with token digests and credential-change checks. See [RC3 release notes](docs/releases/v11/V11_0_RC3.md). Do not downgrade into the old JSON session implementation.

## Electronics Intelligence Workbench

Open Electronics lab to identify parts from an approved NVIDIA image, confirm ESP32 hardware, select a conditional project, copy a starter Arduino sketch and prepare a local debugging draft from serial output. The first recipes support confirmed ESP32-C3 SuperMini/ESP32-CAM serial diagnostics and an explicitly gated C3 unloaded servo center test. No automatic firmware execution. See [workbench design and limitations](docs/releases/v11/V11_1_ELECTRONICS.md).

## Repository layout

Historical release notes live under `docs/releases/`; superseded setup notes and hotfix documents live under `docs/archive/`. Start with the [documentation index](docs/README.md) or [repository structure guide](docs/REPOSITORY_STRUCTURE.md). The first two Python package migrations group 27 modules under `jarvis/`, including authentication helpers, intelligence and memory implementations, guidance, release metadata, temporal perception and the dashboard boundary. Remaining runtime modules and existing CLI entry points stay at the root during the staged migration.

## Documentation

| Guide | Purpose |
|---|---|
| [Installation](docs/INSTALLATION.md) | First-run configuration, providers and troubleshooting |
| [Architecture](docs/ARCHITECTURE.md) | Modules, boundaries and data flow |
| [Commands](docs/COMMANDS.md) | Memory, conversation and reasoning examples |
| [Changelog](CHANGELOG.md) | Release history and previous release notes |
| [Roadmap](ROADMAP.md) | Planned work, not implemented promises |
| [Security](SECURITY.md) | Privacy, threat boundaries and reporting |
| [Contributing](CONTRIBUTING.md) | Development, testing and pull requests |
| [Acknowledgments](docs/ACKNOWLEDGMENTS.md) | Architectural references and attribution |

## Testing

```cmd
python -m pip install pytest
python -m pytest -q tests
```

The automated unit tests use synthetic data and mocked providers. Actual Windows hardware and live API availability require separate verification. See [V10.24 release notes](docs/releases/v10/V10_24_AGENT_COUNCIL.md) , [V10.25 release notes](docs/releases/v10/V10_25_OFFLINE_INTELLIGENCE.md) , [V10.26 release notes](docs/releases/v10/V10_26_SYSTEM_DIAGNOSTICS.md) , [V10.27 release notes](docs/releases/v10/V10_27_KNOWLEDGE_GRAPH.md) , [V10.28 release notes](docs/releases/v10/V10_28_SEMANTIC_RETRIEVAL.md) , [V10.29 release notes](docs/releases/v10/V10_29_INTELLIGENT_PLANNING.md), [V10.30 release notes](docs/releases/v10/V10_30_BACKGROUND_REMINDERS.md), [V10.31 release notes](docs/releases/v10/V10_31_REMINDER_RELIABILITY.md), [V10.32 release notes](docs/releases/v10/V10_32_SERVICE_MANAGEMENT.md), [V10.33 release notes](docs/releases/v10/V10_33_DAILY_BRIEFING.md), [V10.34 release notes](docs/releases/v10/V10_34_CONTEXT_GUIDANCE.md), [V10.35 release notes](docs/releases/v10/V10_35_DEVICE_SYNC.md), [V10.36 release notes](docs/releases/v10/V10_36_SERVER_RELAY.md), [V10.37 release notes](docs/releases/v10/V10_37_PROACTIVE_INTELLIGENCE.md) and [V10.38 release notes](docs/releases/v10/V10_38_SYSTEM_RECOVERY.md). Optional NVIDIA GPU telemetry: `python -m pip install nvidia-ml-py`. Optional hand tracking: `python setup_hand_tracking.py` (requires Node.js/npm). Run the optional browser simulations with `node tests/test_voice_ui.cjs`, `node tests/test_hand_tracking.cjs`, `node tests/test_gesture_interface.cjs`, `node tests/test_spatial_interface.cjs` `node tests/test_multimodal_ui.cjs` `node tests/test_telemetry_ui.cjs` and `node tests/test_workspace_profiles_ui.cjs`.

## Licensing

Public visibility is not an open-source license. No redistribution or modification license has been selected for this repository. Third-party dependencies retain their respective licenses. NVIDIA, JARVIS and other names are used descriptively; this project is not affiliated with their rights holders.
