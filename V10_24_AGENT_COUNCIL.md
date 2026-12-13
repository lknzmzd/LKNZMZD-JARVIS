# V10.24 — Multi-Agent Intelligence (candidate)

## Bounded agent council

Builds on merged V10.23. The new Agent council dialog offers three specialized advisory roles: Engineering (technical analysis, failure modes, verification), Research analysis (analysis of user-supplied information, not web research), and Planning (dependencies, risks, acceptance criteria). A fixed coordinator sends the question to the selected specialist and, if successful, sends the question and bounded draft to a Critic role for review. Both roles use the same configured NVIDIA model, not independently trained models.

- The authenticated GET /api/council route reports eligible NVIDIA configuration, role names and a maximum of two calls, without contacting the provider.
- POST requires a selected role, question up to 2,000 characters, configured model and explicit approval of both requests. Only the question, static role instructions, and then the question plus specialist draft/role are passed to the existing assistant text boundary. No automatic chat history, personal memory, documents, camera images, system telemetry, or task data is added.
- The specialist and critic use the existing NVIDIA-only ask_text path, including its privacy classifier, no fallback and zero SDK retries. The existing text provider token limit remains in effect; displayed draft/review text is bounded to 6,000 characters each. A clipped draft is explicitly marked and the critic sees only that bounded draft.
- A process-wide lock prevents overlapping council runs in one server process. Session and provider eligibility are checked before the specialist and before the critic. A failed specialist stops the run. A failed critic returns a labeled, unreviewed draft rather than retrying. An expired/revoked session suppresses results.
- The browser requires explicit consent on each run, resets approval when role/question changes, blocks runs in Local Ollama mode and clears the dialog on operator, conversation, page or mode changes. Closing the dialog discards late results; it cannot cancel server work or retract sent requests. The server may finish both previously approved stages while the session is still valid.
- No role can invoke tools, dispatch commands, browse, edit files, schedule tasks or control hardware. The route does not persist question or answer text. Existing provider usage metadata may still be recorded. User-supplied confidential content must not be sent.
- A critic pass is not proof of factual accuracy. Shared-model errors and correlated hallucinations remain possible. There is no independent fact checker, web research or multi-provider ensemble in this version.

## Setup

Stop JARVIS, fetch and switch to feature/v10.24-multi-agent. No additional dependencies or API keys are required for an existing NVIDIA installation. Start the dashboard on localhost and hard-refresh. Sign in, open Agent council, select Engineering, enter a harmless synthetic technical question, inspect the model and approve both calls. Verify draft and review appear separately. Change role/question and check consent resets. Test Local Ollama mode (run disabled), close/reopen, and confirm the earlier task and document workspaces still work. Do not send confidential workplace information.

## Verification

- 15 Python unit tests passed using local files with Git hashes matching the published agent_council.py and tests/test_agent_council.py blobs. Tests use mock providers and cover strict approval and role validation, exact payloads, bounded outputs, lock release, provider changes, partial failure and session revocation.
- 15 mocked browser-controller assertions passed in V8 against the committed agent_council.js. Tests cover guest gating, explicit consent, editing, local mode, literal output rendering, partial results, duplicate requests and stale-session cleanup.
- Reproduce with python -m pytest -q tests/test_agent_council.py and node tests/test_agent_council_ui.cjs.

Live NVIDIA requests, full Flask integration, actual Windows browser rendering and the complete current-version regression suite have not been tested for this candidate. This is a fixed two-stage role-based review pipeline, not autonomous multi-agent execution. No new background service or persistence is introduced.
