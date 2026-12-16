# Jarvis Core V10.1 Hotfix

Fixes natural-language brain routing in text mode.

## Fixed

- `ask jarvis ...` now routes directly to the brain layer.
- Direct questions ending in `?` now route to the brain layer.
- The AI planner no longer rewrites simple questions into unroutable abstract steps.
- Cloud OpenAI errors now fall back to local brain mode instead of crashing the answer path.

## Test

Run:

```powershell
python launcher.py text
```

Then type:

```text
ask jarvis what can you do right now?
```

You should get an actual Jarvis answer, not `No router match`.
