# V10.28 — Semantic Retrieval Engine (candidate)

## Scope

Builds on merged V10.27. Offline AI retains its existing Local reasoning and keyword-based Local document answer modes and adds Hybrid document answer and Hybrid personal memory answer.

- Uses the configured installed local Ollama embedding model through the documented POST /api/embed endpoint on 127.0.0.1:11434. The selected generation model remains separate.
- Requires JARVIS_OLLAMA_LOCAL_ONLY=1 (operator attestation that Ollama cloud features have been disabled) and JARVIS_EMBEDDING_MODEL set to the exact installed model name. Both models must pass the existing local inventory and remote-model checks. JARVIS cannot independently verify Ollama's network isolation.
- Hybrid modes read current operator-owned document fragments or personal memory facts, never legacy shared memory or chat history. The question and all current fragments in the selected scope are sent to the local Ollama service for embedding. No persistent vector database or duplicate text is created.
- Ranking combines 75% nonnegative cosine similarity and 25% keyword coverage. Candidates below cosine 0.35 with no matching keyword are omitted. These are initial ranking heuristics, not calibrated confidence estimates. Up to three results are passed to the existing local generation route, with numbered source references and displayed ranking scores. Memory facts are operator-reported, not independently verified.
- Maximum 128 fragments per selected corpus; each fragment is at most 1,200 characters. Larger scopes fail explicitly rather than silently omit records. Existing keyword retrieval remains available. Embedding batches contain up to eight inputs, with at most 4,096 dimensions per vector, numeric and finite-value validation, count/dimension checks and a 100-second embedding budget checked between requests. Per-request network timeout applies; this is not a hard end-to-end wall-clock guarantee.
- The process-local generation lock remains in force. Session and local-only attestation are rechecked between batches and before generation. No automatic cloud fallback, model download, action dispatch or tool calls. Closing the browser panel cannot guarantee cancellation of accepted inference. The current model may retain its own service logs.

## Setup

Install Ollama and disable its cloud features using its documented configuration. While online, download a compatible embedding model (for example embeddinggemma) and verify its exact installed name with ollama list. Add the following to the existing private JARVIS .env, without replacing other settings:

```dotenv
JARVIS_OLLAMA_LOCAL_ONLY=1
JARVIS_EMBEDDING_MODEL=embeddinggemma:latest
```

Use the actual model name reported by ollama list. Restart JARVIS, sign in, open Offline AI, select an installed **generative** model and choose one of the hybrid modes. Test with a small, non-confidential document library or personal memory set and compare retrieved excerpts with the question. Disconnect external networking if you need to verify offline behavior. No additional Python dependencies beyond the existing requirements are needed.

API reference: https://docs.ollama.com/api/embed

## Verification and release gate

The committed Offline AI JavaScript passed 17 mocked browser-controller assertions (13 prior cases plus four hybrid-mode cases). JavaScript syntax checked, all 334 existing HTML IDs retained, 204 distinct literal route/method pairs and no duplicate top-level Python function names found by static inspection. These checks do not prove Flask startup or Python runtime correctness.

The local Python execution environment was unavailable. The new Python test suite, including temporary SQLite source adapters and mocked complete embedding-to-generation requests, is committed but NOT executed. Run the following in the repository before merging:

```cmd
python -m pytest -q tests/test_hybrid_retrieval.py tests/test_offline_workspace.py tests/test_document_library.py tests/test_dashboard_routes.py
node tests/test_offline_workspace_ui.cjs
python launcher.py dashboard --host 127.0.0.1 --port 5000
```

Live Ollama embeddings, relevance quality, actual Windows rendering, full Flask integration and the complete regression suite remain unverified. The first release intentionally recomputes embeddings on demand rather than introducing a persistent vector index, background indexing, or unverified automatic entity inference.
