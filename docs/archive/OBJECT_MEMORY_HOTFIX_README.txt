JARVIS V10.9 — Local Object Location Recall Hotfix
Base: V10.9 + Operator Identity + NVIDIA Camera + Vision Reliability Hotfix 2.

Stop JARVIS, back up dashboard.py and agent_brain.py, and extract the ZIP into
its existing project directory. Replace matching files. No new dependencies,
API keys or .env changes. Do not remove data/ or existing notes.
Restart with python launcher.py dashboard --host 127.0.0.1 --port 5000

Test: Where is my screwdriver?
If the old note is present in data/memory.json, the hotfix reads it directly.
If no location is saved, repeat: JARVIS, remember that I left my screwdriver on the table.
Then ask again and restart to verify persistence. Correct the location with
Remember that I left my screwdriver in the drawer.

This patch only handles narrowly formatted object-location statements and questions.
It uses the legacy shared local notes file, not a new database or an authenticated
per-operator store. Keep the dashboard on loopback; do not expose it to other users.
No automatic visual memory, live tracking, general chat history, or cloud context.
Saved locations are user-reported, not verified current locations. A corrupt file
is reported rather than overwritten by this route. Legacy notes and logs remain
as before; this is not a comprehensive privacy or concurrency remediation.

Validation: 15 memory tests (including fresh-process recall and extracted exact
entry-point functions), 24 existing mocked NVIDIA tests, 3 existing core tests.
Full Flask/Windows end-to-end testing and real API calls not performed here.
