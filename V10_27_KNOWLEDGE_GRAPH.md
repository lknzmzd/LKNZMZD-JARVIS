# V10.27 — Personal Knowledge Graph (candidate)

## Startup regression fixed

V10.26 introduced a second function named api_system_diagnostics and a second GET /api/system/diagnostics registration. Flask normally rejects the duplicate endpoint during startup. The original System page route and response contract are retained. The new authenticated diagnostics dialog now uses GET /api/system/host-diagnostics and api_host_diagnostics. A static route-registration test is included.

## Local knowledge graph

The new Knowledge graph dialog builds a live projection of the signed-in operator's current memory records (up to 500), indexed document names (up to 20) and task titles/status (up to 100). Existing explicit relationship, profile and last-reported-location facts are represented as source-backed edges with their fact ID. Normalized matching of structured endpoint labels groups equal text; this does not prove that the labels refer to the same real-world entity. General facts remain individual nodes. No model-based entity extraction, semantic inference, document-content scan or chat-history ingestion.

The searchable node explorer supports selecting connected nodes and inspecting their evidence. Results and neighbor lists show up to 80 entries at a time; use filtering to narrow the node list. This is a list-based graph explorer, not a free-form visual canvas.

Operators can explicitly approve related to, supports, references or depends on links between two existing records. These are operator assertions, not verified evidence. The graph store holds IDs, predicates and fingerprints rather than copying source text. A changed fact revision, changed label or removed record makes the link stale; task status changes alone do not invalidate it. Stale links are excluded from active edges and can be removed. Deleting a link does not modify its source data. Up to 100 manual links per operator, including stale links. Source snapshots span separate local databases and are not globally atomic; refresh to see updates.

The authenticated graph API accepts only bounded, validated link fields and derives identity from the verified session. The local database data/knowledge_graph.sqlite3 is Git-ignored and not separately encrypted. No automatic AI/cloud upload, tool invocation, task execution or writes to personal memory, documents or tasks. The UI clears on closing, operator or page changes; late responses are discarded.

## Acceptance

Stop JARVIS, fetch and switch to feature/v10.27-knowledge-graph and launch the dashboard from the repository. No new dependencies are needed beyond previous requirements. Hard-refresh and sign in. First verify startup, the System page and Diagnostics dialog. Then open Knowledge graph. Create a harmless personal relation via the existing remember relation command, index a test document, and create a test task. Refresh the graph, navigate the fact's source-backed relationships, approve a manual link, restart and verify persistence. Modify/delete a referenced source and verify the link becomes stale; remove it. Verify another operator cannot access the first operator's records.

## Verification

18 Python tests passed on local copies matching the exact committed knowledge_graph.py and tests/test_knowledge_graph.py Git blob hashes. Tests use actual SQLite link storage and injected source records, not the full Flask app. 15 graph UI, 14 diagnostics UI and 21 telemetry UI assertions passed in V8 against the committed scripts using mocked browser interfaces. Static inspection of the full committed dashboard identified 204 distinct literal route/method pairs and no duplicate top-level functions. All 320 prior HTML IDs are retained (334 unique total). The added Python AST route test and full Flask startup, real Windows rendering, actual source adapter integration and full current-branch regression suite remain to be run.

Reproduce with:
```
python -m pytest -q tests/test_knowledge_graph.py tests/test_dashboard_routes.py
node tests/test_knowledge_graph_ui.cjs
node tests/test_system_diagnostics_ui.cjs
node tests/test_telemetry_ui.cjs
```
