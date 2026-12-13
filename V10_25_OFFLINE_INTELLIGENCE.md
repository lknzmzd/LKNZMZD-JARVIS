# V10.25 — Offline Intelligence (candidate)

The V10.25 branch was originally developed from V10.23. It now includes merged V10.24 (PR #11) through a conflict-resolution merge. Both the Agent Council and Offline AI workspaces are retained. The dashboard version label identifies the V10.25 candidate; full application regression and live provider tests remain pending.

## Offline AI workspace

Sign in and open **Offline AI**. Discover models already installed in Ollama, select one, and choose Local reasoning or Local document answer. The selector does not change the existing JARVIS_OLLAMA_MODEL setting. Model download, removal, and service startup remain manual. The existing main-console local chat route is unchanged.

- The new workspace only connects to http://127.0.0.1:11434 using HTTPX with environment proxies and redirects disabled. No NVIDIA/OpenAI fallback, tools, or action dispatch. Ollama must be trusted and independently configured to disable its own cloud features.
- Local inventory uses /api/tags, filters obvious cloud/remote entries and zero-size models, and rechecks the selected model and /api/show before generation. Metadata filtering is not proof of offline execution. The operator must disable Ollama cloud features and explicitly attest to that configuration with JARVIS_OLLAMA_LOCAL_ONLY=1. The setting does not configure or inspect the Ollama process.
- File-size and available host RAM hints are approximate screening only, not GPU/VRAM benchmarks or guarantees that a model fits.
- Chat sends only the typed question and static instructions. Document mode retrieves up to three excerpts from the verified operator's local document index and displays the actual sources. No matching sources means no generation. No automatic memory or conversation history ingestion. Model citations are not independently validated.
- Authenticated API, session rechecks before and after generation, process-local concurrency lock, 1,000-character questions, 4,096-token context and 768 generated-token limit, bounded JSON response size, no retries. Incomplete answers fail instead of being presented as complete. Output is capped to 6,000 characters, with clipping disclosed.
- Measured request elapsed time and generation tokens/second (if supplied by Ollama) are displayed. Results are not persisted by this module. Ollama itself may keep logs. Closing the workspace discards late results but cannot guarantee cancellation of accepted inference.
- No new Python dependencies. Existing document parsers are needed for importing PDF/DOCX.

## Windows setup

1. Install Ollama from https://ollama.com/download and manually download an appropriate local model while online. Choose a small model first. Verify installed models with `ollama list`.
2. Disable Ollama cloud features using its documented configuration: set `"disable_ollama_cloud": true` in the Ollama server.json configuration (preserve other settings), or set OLLAMA_NO_CLOUD=1 in the Ollama server process environment. Restart Ollama. See https://github.com/ollama/ollama/blob/main/docs/faq.mdx. For sensitive data, independently verify network isolation.
3. Add `JARVIS_OLLAMA_LOCAL_ONLY=1` to your private JARVIS .env only after disabling cloud features. Restart JARVIS from the repository directory. Never commit .env or private data.
4. Sign in, open Offline AI, discover models and test a harmless local question. Index a non-confidential TXT document using Documents and test Local document answer. Verify with internet disconnected. Stop Ollama and verify a local error rather than cloud fallback.
5. The existing console Local Ollama mode uses JARVIS_OLLAMA_MODEL; the new workspace is independently selected. The Agent Council remains a separate cloud advisory workspace; local council collaboration is not implemented.

## Verification

- 13 Python tests passed on byte-identical copies of the published module and test file (Git blob hashes matched), using HTTPX MockTransport. Tests verify model discovery, exact local payloads, rejection of remote/missing models, document context, lock release, session revocation and no proxy/redirect configuration.
- 13 mocked UI assertions passed in V8 against the committed JavaScript, covering gating, exact model selection, source rendering, measured metrics display, and late-response isolation.
- Reproduce with `python -m pytest -q tests/test_offline_workspace.py` and `node tests/test_offline_workspace_ui.cjs`.

Direct download from GitHub failed DNS in the execution container. No real Ollama model, actual Windows browser, full Flask integration or full regression suite has been exercised. Offline inference is conditional on a genuinely local installed model and the independently configured Ollama service; it is not a verified air-gap guarantee. Offline agent collaboration, automatic model management, and persistent conversation integration are not implemented in this candidate.
