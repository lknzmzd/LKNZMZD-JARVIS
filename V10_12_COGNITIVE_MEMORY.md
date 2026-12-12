# JARVIS Core V10.12 — Cognitive Memory

## Install
Stop JARVIS, back up the entire working installation (including `.env` and `data/`), extract this cumulative overlay into the existing project directory, and replace matching source files. Do not delete `.env`, `data/` or the virtual environment. No additional runtime packages are required. Run `python launcher.py dashboard --host 127.0.0.1 --port 5000`, hard-refresh the browser, and sign in with the existing operator account.

## What changed
- Additive migration of `data/personal_intelligence.sqlite3`: preserve existing operator facts, IDs, history, settings and named conversations. Previous values before installing this version cannot be reconstructed.
- Keep up to ten prior values per updated fact with their recorded/superseded timestamps. Duplicate saves do not create new revisions. New fact IDs are not reused after deletion within this version. All deletes through the personal facts store also delete its revisions via SQLite trigger.
- Explicit single-valued profile fields and relationships. A subject/relation pair has one current object; another save supersedes its value. This is not a general multi-valued graph database. Exact endpoint graph traversal expands at most two hops / 20 edges. No inference or automatic background extraction.
- Ranked local lexical retrieval; no embeddings, external search, network calls or automatic inclusion of personal facts in cloud prompts. Provenance is operator-reported, not independently verified. Existing location recall remains unchanged.
- Memory page: signed-in personal facts list, search, history and confirmed forget; old shared memory is separately labeled. New data stays in the existing personal SQLite store.
- Rename and delete named conversations. Main conversation is protected; existing global `clear conversation history confirm` command still works. Deleting a conversation does not remove personal facts. New history writes check conversation existence inside a write transaction, preventing deleted conversations being resurrected by an in-flight reply.
- Per-conversation pause for prior-cloud-history context. It cannot enable global sharing by itself. Current cloud questions and globally approved response style may still be sent. It does not retroactively revoke in-flight requests or prevent local conversation history storage. Use Local Ollama Only for explicit local inference if installed.

## Commands (Auto / Commands, signed in)
```
Where is my screwdriver?
Remember that I left my screwdriver on the table.
Remember that I left my screwdriver in the drawer.
Show personal memory
Fact history: 2
Remember profile: project | JARVIS
What is my project?
Profile: project
Remember relation: JARVIS | uses | Nemotron
Remember relation: Nemotron | developed by | NVIDIA
Memory graph: JARVIS
Search memory: Nemotron
Pause cloud context for this conversation
Conversation privacy status
Resume cloud context for this conversation
```
Use the actual fact ID shown by your installation. Profile questions without an exact saved field follow the existing routing; use `profile:` for an explicitly local lookup. To delete use the Memory page Forget button or `forget fact: ID`. Old values, backup copies, provider copies and legacy logs outside the personal database are not securely erased by this operation.

## Scope and known limitations
This is the first staged release from the multi-repository comparison; it is not a V11 merger. No third-party code or dependencies copied into the runtime. No continuous desktop observation, unrestricted command execution, autonomous self-modification, automatic fact extraction, live voice overhaul, cross-provider agent orchestration, embeddings or document RAG. Existing legacy shared and hardware routes have not received a full security audit. Keep the server on localhost. Personal records and revisions are not encrypted; new revisions are retained until overwritten by the ten-revision limit or deletion. Do not store credentials or sensitive workplace material. Cloud opt-ins, text/vision providers, operator PINs and existing settings are unchanged. Privacy heuristics are not comprehensive DLP.

## Verification
86 Python tests (73 previous + 13 new), Python compile check, JS syntax check, Chromium mock-API dashboard checks at 1600x900, 1366x768, 1024x600 and 390x844, and new mocked UI checks for rename/delete/history/forget and HTML safety. Full Flask end-to-end testing was not possible because Flask/flask-sock are unavailable in the build environment. Live NVIDIA, Windows hardware, and actual user database migration must be verified on the user's computer. Tests use synthetic data, not a live operator database or external AI API.

## Rollback
Stop the server and restore the backed-up installation and database together if needed. The migration is additive, but restoring older source alone can cause new relation/profile records to display differently and can bypass V10.12 revision rules. Do not discard new data without exporting/backing it up first.
