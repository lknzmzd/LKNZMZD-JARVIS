# Jarvis Core V10.5 — Tool Intelligence + Utility Skill Expansion

This upgrade ports the best ideas from the uploaded multi-project archive into the current Jarvis architecture without copying old incompatible project code directly.

## Main additions

- Tool-intelligence layer for selecting practical tools from natural commands
- Local/hybrid model router status layer
- Lightweight workflow planner
- Local guardrails for risky commands and sensitive paths
- Expanded utility skill set
- Dashboard Tools page upgrades
- Smoke tests for the new capability layer

## New commands to test

```text
calculate 18 * 24
generate password 20
roll d20
coin flip
random fact
tell me a joke
search web for Python Flask
open website spotify.com
system info
battery status
local ip
list files
find file dashboard
build workflow for brain status and then skill registry
tool intelligence status
recommend tools for convert 10 miles to km
model router status
```

## Files changed

Replace these files/folders only if applying manually:

```text
agent_brain.py
ai_planner.py
dashboard.py
planner.py
router.py
skill_registry.py
smoke_test.py
static/dashboard.js
templates/dashboard.html
.env.example
```

New files:

```text
tool_intelligence.py
model_router.py
workflow_engine.py
security_guardrails.py
skills/utility_tools.py
skills/calculation_tools.py
skills/file_tools.py
skills/web_info.py
skills/fun_tools.py
data/facts.json
data/jokes.json
data/quotes.json
```

## New APIs

```text
/api/tool-intelligence/status
/api/tool-intelligence/recommend?q=...
/api/tools/search?q=...
/api/tools/run
/api/model-router/status
/api/workflow/status
/api/workflow/build
/api/guardrails/status
```
