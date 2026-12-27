# Changelog

### V11.2 Alpha 1 — Voice Sessions and USB Bench

Adds bounded voice sessions, interruptible local playback, optional local model follow-ups, board telemetry, an RGB simulator and opt-in USB control for the ESP32-C3-DevKitM-1. Includes manufacturer links, Arduino sketch downloads and a four-target compile check. See [setup and limitations](README.md#voice-sessions-and-usb-bench).

### V11.1 Alpha 3 — Project Briefings and Parts Planner

Ask for a project briefing, follow up on a matching task, and find bench notes through local search. Added operator-specific inventory, batch planning, combined shortages and CSV export. See [the workflow and rollback steps](README.md#project-briefings-and-parts-planning).

### V11.1 Alpha 2 — Personal Command Center

Added a local daily briefing, multilingual reminders with editable preview, task editing with revision checks, plan drafts and private workspace search. Updated the console, sign-in screen and measured status displays. See [release notes](docs/releases/v11/V11_1_COMMAND_CENTER.md).

### Python package migration — phase 2 (V11.1 Alpha 1)

Moved 15 intelligence and memory implementation modules, updated direct and dynamic imports, preserved the knowledge-pack project root, and extended structural regression tests. Existing launchers and data paths remain unchanged. The memory-index plugin remains at its existing path pending review of persisted plugin registrations. Full CI is the validation gate.

### Python package migration — phase 1 (V11.1 Alpha 1)

Relocated twelve implementation modules into seven responsibility-based packages. Updated imports, smoke checks and disposable process acceptance source copying. Added package-location and stale-import regression tests. No feature or release-version change; existing CLI and runtime data paths are unchanged. Further migration is gated on full CI.

### Repository organization (V11.1 Alpha 1; documentation only)

Moved historical release notes and superseded guides into `docs/releases/` and `docs/archive/`, with a documentation index and updated internal links. No application version, runtime module or user-data path changed.

## V11.1 Alpha 1 — Electronics Intelligence Workbench

Added electronics-specific image prompt, temporary confirmed-component checklist, conditional project suggestions, local Arduino test templates and serial-output troubleshooting drafts. No automatic flashing or device execution. [Design and limits](docs/releases/v11/V11_1_ELECTRONICS.md).

## V11.0 RC3 — Session Reliability & Release Hardening

Transactional local dashboard sessions, token digests, credential-change revocation, per-account capacity and private session responses. Existing credentials retained; old session tokens invalidated. [Release notes](docs/releases/v11/V11_0_RC3.md).

## V11.0 RC2 — Integration & Operational Acceptance

Bounded dashboard login admission and payload size, plus disposable real-process HTTP acceptance on Windows and Linux. [Acceptance](docs/releases/v11/V11_0_RC2.md).

## V11.0 RC1 — Unified JARVIS Intelligence Platform

Consolidated the validated V10 milestones into a release-candidate baseline. Canonical release identity, consistent launcher working directory, pre-import dashboard startup guard and truthful polling status. Added startup and real API regression coverage. [Acceptance and known limitations](docs/releases/v11/V11_0_RC1.md).

## V10.47 — Deployment Readiness & Acceptance (candidate)

Added read-only configuration readiness checks, bounded personal SQLite snapshots, digest/integrity verification and non-overwriting recovery staging, with regression tests and an acceptance checklist. [Design and limits](docs/releases/v10/V10_47_DEPLOYMENT.md).

## V10.46 — Unified Interface & UX (candidate)

Added responsive left workspace rail, collapsible launcher, console focus mode, active-navigation accessibility, reduced-motion styles and layout regression tests. [Interface design](docs/releases/v10/V10_46_INTERFACE.md).

## V10.45 — Performance & Resource Optimization (candidate)

Added tab-local single-flight read coordination, visibility/busy gating, slower adaptive core/Spotify polling and explicit detailed-page refresh. Deterministic polling budget tests added. [Performance design](docs/releases/v10/V10_45_PERFORMANCE.md).

## V10.44 — Advanced Memory Architecture (candidate)

Added operator-scoped revision-aware memory acknowledgments, review freshness and a review queue, with logical cleanup and real API regression tests. [Design and limits](docs/releases/v10/V10_44_MEMORY_ARCHITECTURE.md).

## V10.43 — Agent Intelligence Optimization (candidate)

Added explicit single-pass and specialist/critic reasoning budgets, mode-specific consent, privacy preflight and call/elapsed metrics. Removed unnecessary full-context construction from general answers; scoped fallback suppresses shared semantic-memory hits. Added deterministic evaluations. [Design](docs/releases/v10/V10_43_AGENT_OPTIMIZATION.md).

## V10.42 — Continuous Additive Multi-Device Sync (candidate)

Added explicit foreground two-way additive task synchronization over the encrypted relay, transactional conflict detection, deletion receipts and bounded network retries. No edit/deletion propagation. [Design and limits](docs/releases/v10/V10_42_CONTINUOUS_SYNC.md).

## V10.41 — Full Regression & Stabilization (candidate)

Expanded CI to all Python and JavaScript controller suites, added real Flask dashboard integration checks, and isolated legacy semantic-memory tests. [Verification scope](docs/releases/v10/V10_41_FULL_REGRESSION.md).

## V10.40 — Legacy Execution Isolation (candidate)

Removed legacy job dispatch and worker startup paths; preserved a bounded read-only archive with explicit uncertain outcomes and quarantined queue entries. Disabled legacy queue controls and endpoints. [Design and limits](docs/releases/v10/V10_40_LEGACY_ISOLATION.md).

## V10.39 — Security & Architecture Audit (candidate)

Added localhost request perimeter, authenticated legacy API access, owner/admin restriction, role revalidation, response headers, polling-only monitoring and temporary Spotify linking quarantine. [Audit and acceptance](docs/releases/v10/V10_39_SECURITY_AUDIT.md).

## V10.38 — Automated System Recovery (candidate)

Added isolated foreground relay crash supervisor with bounded jittered restarts, intentional-stop handling and fail-closed startup/restart limits. 20 local supervisor tests passed. [Research, design and limitations](docs/releases/v10/V10_38_SYSTEM_RECOVERY.md).

## V10.37 — Proactive Intelligence (candidate)

Added opt-in session-local proactive signal polling, guidance badge and generic maintenance alerts with consecutive evidence, cooldown and recovery deduplication. [Release notes](docs/releases/v10/V10_37_PROACTIVE_INTELLIGENCE.md).

## V10.36 — Central Server Integration (candidate)

Added a separate token-authenticated, loopback-only encrypted bundle mailbox with SSH tunnel transport, conditional replacement and digest-checked download. No live sync or server deployment. [Release notes](docs/releases/v10/V10_36_SERVER_RELAY.md).

## V10.35 — Secure Multi-Device Sync Foundation (candidate)

Added authenticated encrypted task transfer with preview, non-overwriting imports and operator scoping. No network synchronization. [Release notes](docs/releases/v10/V10_35_DEVICE_SYNC.md).

## V10.34 — Context-Aware Intelligence (candidate)

Added explicit local context modes and bounded, explainable recommendations over the operator briefing. No automatic execution or cloud sharing. [Release notes](docs/releases/v10/V10_34_CONTEXT_GUIDANCE.md).

## V10.33 — Personal Daily Briefing (candidate)

Added an authenticated on-demand Tasks briefing with rolling 24-hour priorities, active plan checkpoints, reminder health and project volume free space. [Release notes](docs/releases/v10/V10_33_DAILY_BRIEFING.md).

## V10.32 — Background Service Management (candidate)

Added authenticated local reminder status and graceful stop commands, scoped to the current operator and leased worker. [Release notes](docs/releases/v10/V10_32_SERVICE_MANAGEMENT.md).

## V10.31 — Reminder Delivery Reliability (candidate)

Added durable, bounded retries for explicit desktop notification failures. [Release notes](docs/releases/v10/V10_31_REMINDER_RELIABILITY.md).

## V10.30 — Background Task Service (candidate)

Added a manually started authenticated desktop reminder worker, durable per-occurrence notification reservations, lease recovery and dashboard heartbeat status. No unattended OS service, native Windows toast or command execution. [Release notes](docs/releases/v10/V10_30_BACKGROUND_REMINDERS.md).

## V10.29 — Intelligent Planning Engine (candidate)

Added a local operator-owned planning workspace under Tasks, with validated acyclic step dependencies, explicit plan and checkpoint approval, manual completion, revision conflict protection and progress reset on revision. No automatic execution or cloud calls. [Release notes](docs/releases/v10/V10_29_INTELLIGENT_PLANNING.md).

## V10.28 — Semantic Retrieval Engine (candidate)

Added explicit local-only Ollama embedding retrieval, hybrid cosine/keyword ranking and ranked source references for document and personal memory answers. Bounded on-demand computation; no persistent vector index or cloud fallback. Python execution and live model acceptance remain pending. [Release notes](docs/releases/v10/V10_28_SEMANTIC_RETRIEVAL.md).

## V10.27 — Personal Knowledge Graph (candidate)

Fixed the V10.26 duplicate Flask diagnostics endpoint. Added a local operator-scoped graph projection of current memory, indexed document names and tasks, evidence navigation, explicitly approved links, and stale-link detection. [Release notes](docs/releases/v10/V10_27_KNOWLEDGE_GRAPH.md).

## V10.26 — Intelligent System Diagnostics (candidate)

Added read-only host resource warnings with consecutive-sample thresholds, recovery hysteresis, bounded process-local transition history and explicit local provider/service checks. No cloud probes or automatic repairs. [Release notes](docs/releases/v10/V10_26_SYSTEM_DIAGNOSTICS.md).

## V10.25 — Offline Intelligence (candidate)

Added the authenticated Offline AI workspace with installed local Ollama model discovery, RAM/file-size hints, local text and document generation and inference metrics. Retains the V10.24 Agent Council. Requires independent Ollama local-only configuration. [Release notes](docs/releases/v10/V10_25_OFFLINE_INTELLIGENCE.md).

## V10.24 — Multi-Agent Intelligence (candidate)

Added the authenticated Agent council: Engineering, Research analysis and Planning specialist roles, a fixed Critic review stage, explicit two-call NVIDIA consent, bounded results and partial-failure handling. No tool dispatch or independent fact verification. [Release notes](docs/releases/v10/V10_24_AGENT_COUNCIL.md).

## V10.23 — Autonomous Task Management (candidate)

Added authenticated local task persistence, deadlines, priority, fixed-interval recurrence, due reminder polling, completion/snooze/cancellation history and revision conflict protection. No autonomous command execution. [Release notes](docs/releases/v10/V10_23_TASK_MANAGEMENT.md).

## V10.22 — Document Intelligence & RAG (candidate)

Added a local per-operator document library, bounded PDF/DOCX/TXT/Markdown extraction, keyword-ranked source previews, explicit NVIDIA answer consent, deletion and session cleanup. [Release notes](docs/releases/v10/V10_22_DOCUMENT_INTELLIGENCE.md).

## V10.21 — Persistent Spatial Workspace (candidate)

Added eight named local profiles per operator, normalized spatial geometry and stacking, saved core rotation, compact/standard cockpit density, active-profile restoration, revision conflict protection and session cleanup. [Release notes](docs/releases/v10/V10_21_PERSISTENT_WORKSPACE.md).

## V10.20 — Real System Telemetry (candidate)

Replaced synthetic host CPU/GPU/RAM, disk, temperature and network readings with authenticated local psutil and optional NVML measurements. Added bounded sample history, stale/session cleanup, detailed system metrics and categorical runtime file checks. Unsupported sensors show N/A. [Release notes](docs/releases/v10/V10_20_REAL_TELEMETRY.md).

## V10.19 — Multimodal Intelligence (candidate)

Added explicit image-plus-text analysis, local preview, authenticated per-request consent, approved NVIDIA provider/model binding, local provider diagnostics, and an editable local follow-up draft. No automatic uploads, memory ingestion or command execution. [Release notes](docs/releases/v10/V10_19_MULTIMODAL_INTELLIGENCE.md).

## V10.18 — Spatial Intelligence & Interactive Windows (candidate)

Added three independently movable floating panels, focus and layering, separately enabled two-hand resizing, bounded geometry and layout reset. Reuses local hand tracking, without backend or command permission changes. [Release notes](docs/releases/v10/V10_18_SPATIAL_WORKSPACE.md).

## V10.17 — Gesture Interface (candidate)

Added explicit gesture enablement, mirrored cursor, deliberate one-shot pinch selection, bounded hologram dragging, synchronized core rotation, safe navigation shortcuts, and tracking-loss resets. Reuses V10.16 local hand assets. [Release notes](docs/releases/v10/V10_17_GESTURE_INTERFACE.md).

## V10.16 — Cockpit, Login & Hand Tracking (candidate)

Reorganized navigation and status dialogs, constrained the primary dashboard to the viewport, scaled the reactor, improved operator login and added opt-in local hand landmarks. [Release notes](docs/releases/v10/V10_16_COCKPIT_HAND_TRACKING.md).

## V10.15 — Voice Intelligence (candidate)

Replaced dashboard microphone auto-execution with authenticated, consent-gated dictation and editable drafts. Added language selection, bounded Python capture, stale transcript protection and explicit local-only browser voice playback. Legacy CLI voice mode is unchanged. [Release notes](docs/releases/v10/V10_15_VOICE_INTELLIGENCE.md).

## V10.14 — Intelligent Tool Orchestration (candidate)

Added explicit authenticated local workflows with full-plan validation, preview-only mode, bounded arithmetic and numeric result chaining, per-step outcomes and stop-on-failure. No cloud or physical actions in the new workflow engine. Existing legacy execution paths are unchanged. [Release notes](docs/releases/v10/V10_14_TOOL_ORCHESTRATION.md).

## V10.13 — HUD Command Center

Responsive command center, consolidated AI status, quick actions and embedded conversation console. Operations retained. [Release notes](docs/releases/v10/V10_13_HUD_COMMAND_CENTER.md).

## Public repository preparation (V10.13 baseline)

Added documentation, repository exclusions, generic example identities and local first-run owner creation. Removed built-in demo accounts and disabled legacy unsalted PIN login. No live credentials or runtime data included.

## V10.12 — Cognitive Memory

Fact revisions, profile fields, bounded relationships, ranked lexical search, conversation rename/delete and per-chat context pause. [Release notes](docs/releases/v10/V10_12_COGNITIVE_MEMORY.md).

## V10.11 — Adaptive Intelligence

Fixed-height chat workspace, named conversations, response-style opt-in, formatted messages and explicit cloud streaming. [Release notes](docs/releases/v10/V10_11_ADAPTIVE_INTELLIGENCE.md).

## V10.10 — Personal Intelligence

SQLite operator memory, optional cloud history/context, local Ollama and measured AI usage. [Release notes](docs/releases/v10/V10_10_OPENJARVIS_INTEGRATION.md).

## V10.9 — NVIDIA integration

Nemotron reasoning, optional fallback, vision hotfixes, operator identity and local object recall. [Release notes](docs/releases/v10/V10_9_NVIDIA_UPGRADE.md), [vision recovery](docs/archive/VISION_RECOVERY_README.txt), [object memory](docs/archive/OBJECT_MEMORY_HOTFIX_README.txt).

Earlier notes: [V10.8.5](docs/releases/v10/V10_8_5_SMART_QA_OPENAI_ROUTING_NOTES.md), [V10.8](docs/releases/v10/V10_8_FUSION_PACK_INTEGRATION_NOTES.md), [V10.7](docs/releases/v10/V10_7_MORE_INTELLIGENCE_KNOWLEDGE_NOTES.md), [V10.6](docs/releases/v10/V10_6_MORE_INTELLIGENCE_NOTES.md), [V10.5](docs/releases/v10/V10_5_TOOL_INTELLIGENCE_NOTES.md), [V10.2](docs/archive/DASHBOARD_V10_2.md), [V10.1](docs/archive/HOTFIX_V10_1.md).
