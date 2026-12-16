# Example commands

Use Auto / Commands mode while signed in for local memory actions.

```text
Who am I?
Remember that I prefer concise answers.
Recall: concise
Show personal memory
Personal memory status
Remember that I left my screwdriver on the table.
Where is my screwdriver?
Remember that I left my screwdriver in the drawer.
Fact history: 2
Remember profile: project | JARVIS
Profile: project
Remember relation: JARVIS | uses | Nemotron
Memory graph: JARVIS
Search memory: Nemotron
```

Use the actual fact ID shown by your installation. `forget fact: ID` deletes a personal fact and its stored revisions, not all external copies. Saved locations are last reported, not live tracked locations.

Optional cloud conversation context and response style (each requires explicit enablement):

```text
enable conversation history
enable cloud conversation context
enable response preferences
response preference status
pause cloud context for this conversation
conversation privacy status
disable response preferences
```

Cloud Chat Only streams eligible text responses without hardware actions. Local Ollama Only requires a configured local model. For camera descriptions use an explicit camera question after configuring and consenting to vision; avoid confidential material.

## Local tool workflows (V10.14 candidate)

Sign in and select Auto / commands. Use explicit commands:

```text
tool workflow help
tool workflow plan: system; disk; time
tool workflow run: system; disk; time
tool workflow run: calculate 17*19; calculate $prev/2; time
tool workflow run: calculate 1/0; time
```

Preview never invokes tools. Run validates all steps before starting; a failed step skips remaining steps. `$prev` references only the immediately preceding calculation. Maximum six steps. Battery requires optional psutil and OS support. This workflow path never sends input to cloud providers or invokes hardware, camera, file changes or shell commands. Existing command paths are separate and have not undergone a complete security audit.

## Dashboard voice dictation (V10.15 candidate)

Sign in, choose a voice language, and click **DICTATE**. Read the cloud audio notice and consent to a single capture. Review the resulting transcript in the input, then send it manually. Dictation never submits a command automatically. Use **Read / stop** to play the latest displayed reply with a matching browser-reported local voice. No cloud playback fallback. Local Ollama mode disables dictation; typed local chat is unaffected. Browser capture may use its speech provider; the optional Python fallback sends audio to Google. Do not dictate confidential information. Language availability varies. See [voice release notes](releases/v10/V10_15_VOICE_INTELLIGENCE.md).

## Hand tracking (V10.16 candidate)

Run `python setup_hand_tracking.py` once with Node.js/npm installed, then restart the dashboard. Sign in, open **Hand tracking**, click **Start camera**, and grant camera permission. Show one or two hands; pinch detection is a visual indicator, not an action. Stop the camera or close the dialog when finished. Tracking is separate from NVIDIA vision and sends no frames to the server through this module. See [release notes](releases/v10/V10_16_COCKPIT_HAND_TRACKING.md).

## Gesture Interface (V10.17 candidate)

Sign in, open **Gesture interface**, start the camera, and click **Enable gestures** separately. One visible hand controls the dedicated surface. With thumb and index apart, hover a target, then pinch and hold until selected; release before selecting again. Rotate Left/Right moves the core by 30 degrees; Reset restores it. Pinch and drag the floating core to move it. Chats and Status open existing panels and stop the camera. Stop Tracking releases the camera. No command execution or OS pointer control is available from gestures. Tracking and the previous assets are local; see [gesture release notes](releases/v10/V10_17_GESTURE_INTERFACE.md).

## Spatial workspace (V10.18 candidate)

Sign in, open **Spatial workspace**, start the camera and enable gestures. Pinch and drag any floating panel to move it. Click or keyboard-activate a panel to focus it. Optionally click **Enable two-hand resize**, show both hands with thumb and index separated briefly, pinch both and hold, then move hands apart or together. Release both to rearm. **Reset layout** restores panel positions and sizes. These controls do not submit commands. See [spatial release notes](releases/v10/V10_18_SPATIAL_WORKSPACE.md).

## Image analysis (V10.19 candidate)

Sign in, select Auto / commands or Cloud Chat, open **Image analysis**, choose a non-confidential JPEG/PNG, type a question, review the configured NVIDIA model, approve that image and question, then click Analyze. No automatic cloud submission or chat/memory storage. The optional follow-up creates an editable Local Ollama draft; Ollama must be configured. Diagnostics show local configuration and last recorded outcomes, not a live connection check. See [release notes](releases/v10/V10_19_MULTIMODAL_INTELLIGENCE.md).

## Real host telemetry (V10.20 candidate)

Install updated requirements, sign in, and open **System → Measured host telemetry**. Main and Operations readouts use host measurements; CPU and network rates need two samples. Optional NVIDIA GPU index 0 metrics require `python -m pip install nvidia-ml-py` and compatible drivers. Unsupported sensors display N/A. The read-only collector does not send these metrics to cloud or save them to memory. See [release notes](releases/v10/V10_20_REAL_TELEMETRY.md).

## Persistent spatial workspace (V10.21 candidate)

Sign in, open **Spatial workspace**, arrange the floating panels, choose dashboard density, name a profile, and click **Save current layout**. Up to eight profiles per operator are stored in the private local SQLite database. Use **Load & activate** to restore a profile or **Delete** to remove it. Only explicit saves persist gesture changes. The active profile restores after sign-in; geometry restores when the spatial dialog opens. See [release notes](releases/v10/V10_21_PERSISTENT_WORKSPACE.md).

## Document intelligence (V10.22 candidate)

Install the updated requirements. Sign in, open **Documents**, choose a trusted supported file, and click **Index locally**. Enter a question and click **Search locally** to retrieve source excerpts. Review the excerpts and NVIDIA model, explicitly approve their upload, then click **Ask NVIDIA with sources** for a generated answer. Search remains local and does not require NVIDIA. See [release notes](releases/v10/V10_22_DOCUMENT_INTELLIGENCE.md) for limits and privacy boundaries.

## Personal task management (V10.23 candidate)

Sign in, open **Tasks**, enter a title, deadline, priority and recurrence, then click **Create reminder**. The signed-in visible dashboard checks for due tasks every ten seconds. Complete, delay, cancel or delete tasks using the explicit controls. Recurring tasks advance on completion. No task description is dispatched as a command. See [release notes](releases/v10/V10_23_TASK_MANAGEMENT.md).

## Agent council (V10.24 candidate)

Sign in, open **Agent council**, choose a specialist, enter a non-confidential question, review the configured NVIDIA model and approve up to two requests. Click **Run specialist + critic**. The specialist draft and same-model critic review are shown separately; a failed review leaves an explicitly unreviewed draft. Local mode blocks cloud runs. No agent can execute commands or browse through this interface. See [release notes](releases/v10/V10_24_AGENT_COUNCIL.md).

## Offline AI workspace (V10.25 candidate)

Install and configure Ollama locally, disable its cloud features, and set `JARVIS_OLLAMA_LOCAL_ONLY=1` in your private .env. Restart JARVIS, sign in, open **Offline AI**, discover installed models and select Local reasoning or Local document answer. No cloud fallback in this workspace. See [setup and limitations](releases/v10/V10_25_OFFLINE_INTELLIGENCE.md).

## Intelligent system diagnostics (V10.26 candidate)

Sign in and open **Diagnostics** to review measured host warnings and recent transitions. Click **Refresh local checks** to inspect redacted provider configuration, last recorded outcomes and the local Ollama port. No cloud requests or system changes are performed. See [release notes](releases/v10/V10_26_SYSTEM_DIAGNOSTICS.md) for thresholds and limitations.

## Personal knowledge graph (V10.27 candidate)

Sign in, open **Knowledge graph**, filter records and select a node to explore source-backed relationships. Approve a manual relationship between two existing records only if you intend to assert it. Changed or deleted source records invalidate active manual links; remove stale links separately. No document text or cloud model is used. See [release notes](releases/v10/V10_27_KNOWLEDGE_GRAPH.md).

## Hybrid semantic retrieval (V10.28 candidate)

After disabling Ollama cloud features, set `JARVIS_OLLAMA_LOCAL_ONLY=1` and `JARVIS_EMBEDDING_MODEL` to an installed embedding model in your private .env. Open **Offline AI**, select a generative model, and choose **Hybrid document answer** or **Hybrid personal memory answer**. The selected scope is limited to 128 current fragments. Scores are ranking hints, not factual confidence. See [release notes](releases/v10/V10_28_SEMANTIC_RETRIEVAL.md).

## Intelligent planning (V10.29 candidate)

Sign in, open **Tasks → Open planning workspace**, enter a goal and one step per line (`- | Define requirements`, `1 | ! Review requirements`). Create and approve a draft, then manually complete ready steps after satisfying their prerequisites and any checkpoint review. Saving a revision resets approval and progress. See [release notes](releases/v10/V10_29_INTELLIGENT_PLANNING.md).

## Desktop reminder worker (V10.30 candidate)

From the repository, run `python reminder_worker.py`, authenticate locally, and minimize the worker window. It monitors existing personal tasks independently of the dashboard for up to 12 hours. Close the worker to stop. Tasks shows worker status and notification attempt counts. See [setup and limitations](releases/v10/V10_30_BACKGROUND_REMINDERS.md).

## Reminder delivery and service management (V10.31–V10.32 candidates)

Run `python launcher.py reminders`, `python launcher.py reminder-status` or `python launcher.py reminder-stop` and authenticate locally. See [service management](releases/v10/V10_32_SERVICE_MANAGEMENT.md).

## Personal daily briefing (V10.33 candidate)

Sign in, open **Tasks → Daily briefing**. Review due tasks, the next rolling 24 hours, active plan checkpoints, reminder-worker status and project disk space. Click again to refresh. See [release notes](releases/v10/V10_33_DAILY_BRIEFING.md).

## Context-aware intelligence (V10.34 candidate)

In Tasks, choose Balanced, Focus / tasks, Planning or Maintenance and click **Daily briefing & guidance**. Review the reasons and source availability. Suggestions are never executed automatically. See [release notes](releases/v10/V10_34_CONTEXT_GUIDANCE.md).

## Secure task transfer (V10.35 candidate)

Run `python device_sync.py export tasks.jarvis-sync` on the source, then `python device_sync.py preview tasks.jarvis-sync` and `python device_sync.py import tasks.jarvis-sync` on the destination. Authenticate locally and use a separate strong transfer passphrase. See [release notes](releases/v10/V10_35_DEVICE_SYNC.md).

## Central server relay (V10.36 candidate)

On the trusted server, run `python sync_relay.py init-token` then `python sync_relay.py serve`. Connect via a verified SSH tunnel, then use `python relay_client.py status`, `python relay_client.py upload tasks.jarvis-sync` or `python relay_client.py download received.jarvis-sync`. Import separately using device_sync.py. See [server setup](releases/v10/V10_36_SERVER_RELAY.md).

## Proactive intelligence (V10.37 candidate)

Sign in, open Tasks and check Enable proactive guidance for this session. Review the guidance badge and refresh Daily briefing & guidance for details. The feature pauses in hidden tabs and resets on logout or reload. See [release notes](releases/v10/V10_37_PROACTIVE_INTELLIGENCE.md).

## Automated relay recovery (V10.38 candidate)

After V10.36 setup, stop the old relay and run `python relay_supervisor.py --port 8765` on the trusted server. Ctrl+C stops the supervisor; persistent failures require manual review. See [recovery design](releases/v10/V10_38_SYSTEM_RECOVERY.md).

## Dashboard security boundary (V10.39 candidate)

Use the localhost dashboard and sign in. Shared legacy routes require owner/admin. WebSocket monitoring is replaced with authenticated polling; new Spotify linking is temporarily disabled pending OAuth review. See [audit](releases/v10/V10_39_SECURITY_AUDIT.md).

## Legacy job isolation (V10.40 candidate)

`python launcher.py jobs` shows read-only legacy history and execution availability. The old device-job enqueue, cancellation and emergency queue endpoints are disabled. They are not a physical emergency stop. Personal task reminders are unaffected. See [release notes](releases/v10/V10_40_LEGACY_ISOLATION.md).

## Full regression (V10.41 candidate)

In a disposable clean checkout with no real credentials or data, run `python -m pytest -q tests` and `python run_browser_tests.py`. See [verification scope](releases/v10/V10_41_FULL_REGRESSION.md).

## Continuous additive synchronization (V10.42 candidate)

With the private relay and verified SSH tunnel running, use `python continuous_sync.py` on each laptop. Enter local credentials, relay token and separate transfer passphrase, then type START. Ctrl+C stops the foreground worker. Divergent edits stop synchronization. See [design](releases/v10/V10_42_CONTINUOUS_SYNC.md).

## Agent reasoning modes (V10.43 candidate)

Open Agent Council, choose Single pass (one NVIDIA request) or Specialist + critic (up to two), enter a nonconfidential question and approve the selected mode. Changing the mode resets consent. Call count and elapsed time are reported; same-model review is not independent verification. See [evaluation design](releases/v10/V10_43_AGENT_OPTIMIZATION.md).

## Memory review (V10.44 candidate)

Open Memory → Personal Cognitive Memory. Acknowledge the displayed value or filter for facts needing review. Acknowledgment is not external verification. Changed values require a fresh review; see [memory architecture](releases/v10/V10_44_MEMORY_ARCHITECTURE.md).

## Dashboard polling (V10.45 candidate)

Core status refreshes on a 15-second cadence and Spotify on a 10/30-second cadence while the dashboard is visible and not processing commands. Use Global Refresh or navigate to refresh detailed pages. See [performance design](releases/v10/V10_45_PERFORMANCE.md).

## Workspace shell (V10.46 candidate)

Use the left workspace rail on desktop or Workspace launcher on smaller screens. Focus console toggles the decorative hero and footer; it does not change reasoning mode or permissions. See [interface design](releases/v10/V10_46_INTERFACE.md).

## Deployment readiness (V10.47 candidate)

`python deployment.py check` reports conservative local readiness. `python deployment.py backup DESTINATION`, `verify SOURCE`, and `stage SOURCE DESTINATION` operate on private directories outside Git, with no live restore. Stop services before backup and use encrypted storage. See [deployment acceptance](releases/v10/V10_47_DEPLOYMENT.md).

## V11.0 RC1 release and startup

`python launcher.py --version` prints the canonical version; `python launcher.py release` prints static release metadata. `python launcher.py dashboard` starts the local dashboard only with conservative safety configuration. See [acceptance](releases/v11/V11_0_RC1.md).

## V11.0 RC2 acceptance

`python launcher.py --version` reports 11.0.0-rc.2. Login may return HTTP 429 with Retry-After after the local process budget is exhausted. In a disposable clean clone run `python run_operational_acceptance.py`. See [RC2 acceptance](releases/v11/V11_0_RC2.md).

## V11.0 RC3 sessions

Stop all JARVIS processes, upgrade, and sign in again. The local credential utility continues to revoke sessions for the updated account. See [RC3](releases/v11/V11_0_RC3.md). Do not restore or downgrade to old bearer-token session files.

## Electronics lab (V11.1 Alpha 1)

Open Electronics lab, identify from a photo with explicit upload consent, return to confirm components, generate and copy a test sketch. Compile/upload manually; paste results to prepare a local debugging draft. See [electronics workbench](releases/v11/V11_1_ELECTRONICS.md).
