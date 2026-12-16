# JARVIS Core V10.11 — Adaptive Intelligence

Cumulative overlay of V10.10. Stop JARVIS and back up your complete project (especially `.env` and `data/`). Extract this ZIP into the existing JARVIS directory; replace matching source files. Do not remove the data directory, `.env`, or your virtual environment. The ZIP does not contain any of those items. No new required dependencies. Start with `python launcher.py dashboard --host 127.0.0.1 --port 5000`, then Ctrl+F5 in the browser. Sign in with your existing operator credentials. Do not reset PINs or NVIDIA keys.

## Workspace
The default page is Chat, inspired by OpenJarvis's `frontend/src/components/Layout.tsx`, `Sidebar/Sidebar.tsx`, `Sidebar/ConversationList.tsx`, `Chat/ChatArea.tsx`, `Chat/InputArea.tsx` and `Chat/MessageBubble.tsx`. This is a native HTML/CSS/JS implementation, not a copy of the React/Tauri frontend. The legacy hologram, agents, alerts, Spotify, quick actions and telemetry are on Operations; system/network/memory/security/tools/config remain accessible. Main window fixed to viewport; chat, sidebar, and non-chat pages scroll internally. Simulated Operations data remains simulated and is labeled. No extra frontend installation.

Chat modes: Auto / commands uses the established local/tool/vision/brain dispatcher; Cloud chat only explicitly uses reasoning without tool or camera actions and streams NVIDIA final-content deltas; Local Ollama only never falls back to the cloud. OpenAI fallback, if already explicitly configured, is nonstreaming and is not attempted after a partial NVIDIA answer. Auto remains nonstreaming. No changes to camera opt-in, model configuration or text API keys. Enter sends; Shift+Enter adds a line. Clear view only clears visible messages, not stored history. Browser microphone uses the selected mode; Python microphone fallback supports Auto only.

## Memory and adaptive preferences
Existing SQLite file is migrated additively: new conversations, conversation-turn mapping and adaptive preference settings tables. Legacy personal turns remain in Main conversation. Conversation lists, history retrieval and requests validate operator identity server-side. Personal facts remain operator-scoped and shared across that operator's conversations. History/cloud context flags remain operator-wide. Maximum 30 named conversations, 200 saved eligible cloud turns per operator, last four eligible turns per selected thread for cloud context. Local/tool/vision messages are not saved to these threads; restoring a thread replaces visible unsaved messages. No rename/delete per conversation in this release; `clear conversation history confirm` clears all personal cloud history across threads and switches history/context off.

Use these commands in **Auto** mode while signed in:
- `Remember that I prefer concise answers` (recognized templates also include detailed answers, short/brief answers, bullet points)
- `enable response preferences` — explicit opt-in; only fixed allowlisted style instructions can be sent, not raw facts. Existing stored notes are not automatically uploaded.
- `response preference status` / `disable response preferences`
- `What did I tell you about my favorite color?` or `recall: favorite color` — local retrieval; object-location commands unchanged.
- `enable conversation history` / `enable cloud conversation context` — existing settings preserved; no automatic enable on migration.
- `AI usage` — actual provider attempt/latency/available token measurements, not simulated telemetry.

Auto general reasoning may use configured loopback Ollama when the cloud is unavailable by configuration or the prompt is classified private, after deterministic local answers. No automatic replay to Ollama after a cloud error. Disable with `JARVIS_AUTO_LOCAL=0` in `.env`. Explicit Local mode remains local-only. The model router status is advisory, actual dispatch uses existing command rules. Privacy classification is heuristic, not a DLP guarantee. Keep confidential data and unauthorized camera images out of external providers. Local-only modes do not constitute a comprehensive audit of legacy endpoints.

## Verification
73 Python tests passed (66 previous, 7 new). Existing provider tests mock network calls. Node syntax and Python compilation passed. Chromium browser checks using mocked API responses verified no document overflow, visible composer at 1600x900, 1366x768, 1024x600 and 390x844, code indentation, literal unsafe HTML, switching conversations, Auto submission, Cloud stream rendering and navigation. The full Flask runtime and authenticated live NVIDIA streaming/Windows hardware were not tested in the build environment (Flask and OpenAI SDK unavailable). `python -m pytest -q` is optional if pytest is installed. `dashboard_browser_check.py` under verification is an optional browser fixture; Playwright and Chromium required, not runtime dependencies.

## Acceptance on Windows
1. Restart, sign in, ask `Where is my screwdriver?` in Auto: drawer should be recalled from existing data.
2. Open Operations; verify original controls, Spotify and alerts. Return to Chat.
3. In Auto enable response preferences, check status, ask a general question.
4. Create two named chats using +. Enable history/cloud context if not already enabled. Explain recursion in one and another topic in the second. Reload each; contexts must remain separate.
5. Choose Cloud chat only and ask for a multiline Python example. Check streaming and code copy. If streaming fails, Auto mode still uses established nonstreaming path; do not re-send a partial response automatically.
6. Choose Auto and test explicit camera description only in an authorized environment. Confirm Super VL remains the configured vision model.

Rollback: stop server, restore backed-up V10.10 source files. New tables are additive; restore the backed-up database too if a byte-for-byte rollback is required (this loses changes made after backup).
