# JARVIS Core V10.10 — Personal Intelligence

## Upgrade and verification

Cumulative source overlay based on the V10.9 NVIDIA upgrade, operator-identity hotfix,
NVIDIA camera hotfix, vision reliability hotfix 2 and local object-memory hotfix.
Back up the installed folder, stop the server, extract this ZIP into the existing
folder containing launcher.py, and replace matching source files. Keep .env, data/,
.venv/ and custom files. The archive intentionally excludes those directories and
any keys, saved memory, camera images, generated test data and Python caches.
No new package is required for core functions. Start with:

```
python launcher.py dashboard --host 127.0.0.1 --port 5000
```

Open http://127.0.0.1:5000. The Tools Console now includes Personal Intelligence
and AI Usage panels. If necessary use Ctrl+F5 to reload changed JS.

## Operator access and memory

The existing operator account system uses demo PINs and historically exposed tokens
in summary endpoints. Token fields are now omitted from the auth summary. The
new database uses the verified operator token, not a JSON body operator name.
An expired token fails closed. The console clears on account switches, and late
typed/browser-voice answers are discarded when the token changes.
This is not a full application security audit: the legacy endpoints, default
credentials, hardware authorization, shared audit logs, browser storage and lack of
TLS/at-rest encryption remain relevant. Keep the application loopback-only.

Before storing personal facts, rotate demo PINs on every account you use, and
any other accessible account. Stop JARVIS and run:

```
python set_operator_pin.py
```

Enter the existing account name and a new unique strong PIN/passphrase twice.
The script does not change .env or create an account. It uses salted PBKDF2 for
the updated credential, preserves other credentials and invalidates that account's
existing sessions. Legacy hashes remain supported for accounts not yet rotated.
Run it separately for each account, then restart and use Operator Login.
Do not store secrets or confidential workplace data. A PIN is not encryption.

In the main dashboard console, while signed in:

```
Remember that I left my screwdriver on the table.
Where is my screwdriver?
Remember that I left my screwdriver in the drawer.
Where is my screwdriver?
Remember that I prefer concise answers.
Recall: concise
Show personal memory
Forget fact: 1
Personal memory status
```

Use the actual ID shown by the list, not necessarily 1. Stored facts are local,
user-reported and limited to 500 per operator. Object location updates replace
the last location for an exact object name. General notes deduplicate case-insensitively
and use deterministic keyword search, not embeddings or an LLM. No automatic import
of legacy shared notes: re-save facts while signed in. Unsigned object memory remains
on the previous shared JSON path for compatibility. The new database is created at
`data/personal_intelligence.sqlite3`. No legacy data is erased.

## Conversation history and follow-up reasoning

Both history and cloud context sharing default OFF. Use:

```
enable conversation history
chat: Explain recursion in two sentences.
conversation history
enable cloud conversation context
chat: Give me one Python example of that.
```

The first command stores eligible successful general cloud-chat turns locally,
not all tool, local knowledge, voice, or vision results. The second opt-in permits
up to four recent eligible turns (bounded combined prompt length) to be sent to
the configured cloud text provider, including configured OpenAI fallback. The
privacy check is heuristic, not data-loss prevention. Use `chat:` to bypass
legacy tool and camera classification for pure text conversations. Ordinary
general brain answers also use this path when applicable. Explicit personal
facts and camera images are not attached. History is capped at 200 eligible turns
per operator, not full automatic life memory. No embeddings, automatic summaries,
autonomous actions or persistent cross-channel agent scheduling were added.

```
disable cloud conversation context
disable conversation history
clear conversation history confirm
clear personal memory confirm
```

Clearing history disables both options. Clearing facts deletes only the new
operator's facts. Neither erases legacy notes, earlier logs, backups or provider
copies. The database is plaintext local SQLite. Treat it as sensitive and protect
OS access. The new explicit personal commands avoid legacy dashboard event logging;
signed-in general brain paths avoid new semantic-conversation duplicates and redact
several shared dashboard chat events. Other legacy paths and preexisting logs are
not comprehensively audited. In-flight requests may have already transmitted data.

## Optional local inference

This does not install Ollama or download a model. Install a supported local Ollama
server yourself, configure it to disable cloud/remote models, download a local
model suitable for your hardware, and set `JARVIS_OLLAMA_MODEL` in the existing .env
using its installed tag (`ollama list`). Restart JARVIS. Use `local chat: Explain
recursion`. JARVIS uses only http://127.0.0.1:11434, checks installed model tags,
rejects obvious remote/cloud tags, disables HTTP proxies and redirects, and never
falls back to NVIDIA/OpenAI for this command. A separately configured Ollama server
could still forward traffic; enforce offline mode/network isolation if privacy is
critical. This is explicit local chat, not automatic local-first selection or a
replacement for Nemotron. Hardware performance and live Ollama are unverified.

## Actual AI usage

`AI usage` or Tools Console shows per-model attempts, successful attempts, mean
elapsed time and reported input/output tokens when available. Coverage: ask_text
attempts (including fallback attempts), NVIDIA camera requests after image
validation, and explicit local Ollama calls. No raw prompts, responses, pictures
or API keys are stored in the usage table. Last 5,000 records retained. This is not
billing-grade accounting, GPU/energy monitoring, or complete instrumentation of
legacy OpenAI vision and legacy planners. The dashboard's original simulated
system metrics are unchanged.

## OpenJarvis reference review

Reviewed the supplied OpenJarvis-main archive, including README.md, docs/user-guide/
memory.md, docs/user-guide/telemetry.md, src/openjarvis/sessions/session.py and
src/openjarvis/engine/ollama.py. The project describes a local-first framework,
SQLite-backed session history, pluggable memory retrieval, multiple inference engines,
measured telemetry/traces, and tool-based agents. This overlay independently
implements a small subset of those patterns using the existing JARVIS interfaces.
No OpenJarvis source code was copied, no OpenJarvis dependency or installer is run.
OpenJarvis is Apache-2.0 licensed; upstream reference:
https://github.com/open-jarvis/OpenJarvis . The uploaded repository is not bundled.

Deferred: full automatic engine routing, learned policies, FTS5/vector document RAG,
autonomous agents, scheduled tasks, connector authentication, energy measurements,
model training and arbitrary tool execution. Existing NVIDIA models, system-control
skills, security routines, dashboard design and hardware configuration are retained.

## Test scope and rollback

Run `python -m pip install pytest` if needed, then `python -m pytest -q tests`.
Tests use temporary databases and mocked provider requests where relevant. Some
existing regression tests write legacy test notes to data/; run the suite on a backup
or clean extracted test copy rather than a live personal installation. The entire
Flask server and live Windows camera/Ollama were not exercised in the build environment;
API tests isolate exact command wrapper code. Re-run the live NVIDIA tests on your PC
only if desired, without sending real workplace images. Restore the backed-up source
if anything fails; preserve .env and data unless you deliberately want to restore
an earlier data backup. If you rotate a PIN, the old V10.9 auth code does not understand
the new hash: restore the old auth file from your backup for a full rollback, or retain
updated operator_auth.py. Existing credentials and model configuration are not changed
by extracting the ZIP.
