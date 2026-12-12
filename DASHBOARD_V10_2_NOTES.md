# JARVIS Core V10.2 Futuristic Dashboard Upgrade

This build upgrades the operator dashboard UI to a more cinematic, futuristic J.A.R.V.I.S-style HUD.

## Changed files

- `templates/dashboard.html`
- `static/dashboard.css`
- `static/dashboard.js`
- `dashboard.py`

## New dashboard features

- Futuristic neon HUD layout inspired by the provided references.
- Central holographic Jarvis core orb with animated CSS rings and particles.
- Active agent strip.
- Left-side system, temperature, performance, and network panels.
- Right-side alerts, quick actions, task queue, and assistant module panels.
- Bottom telemetry dock.
- Camera matrix, memory snapshot, approvals, and timeline panels.
- Command console connected to a new backend endpoint: `POST /api/command`.
- Existing dashboard APIs and operator login flow are preserved.

## New API endpoint

```http
POST /api/command
Content-Type: application/json

{"command":"ask jarvis what can you do right now?"}
```

The endpoint routes commands through `router.route_command_to_text()` and returns the response as JSON.

## How to run

```powershell
python launcher.py dashboard --host 127.0.0.1 --port 5000
```

Then open:

```text
http://127.0.0.1:5000
```
