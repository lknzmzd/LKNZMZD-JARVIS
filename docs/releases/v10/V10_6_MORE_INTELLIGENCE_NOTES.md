# Jarvis Core V10.6 — More Intelligence

V10.6 upgrades Jarvis from simple command routing to an intent-aware local intelligence layer.

## New intelligence features

- Intent classification for natural commands
- Typo repair for common command mistakes, including `pay music` -> `play music`
- Local direct answers for greetings, date/time, acknowledgements, and guardrail blocks
- Memory-aware command analysis
- Tool and skill recommendations per command
- Model-route explanation for local/cloud/vision needs
- Guardrail evaluation attached to command analysis
- Next-action suggestions
- Smart task-plan generation
- Better router fallback for natural text that previously returned `No router match`

## New APIs

- `/api/intelligence/status`
- `/api/intelligence/analyze`
- `/api/intelligence/rewrite`
- `/api/intelligence/suggest`
- `/api/intelligence/plan`

## New commands to test

- `hello`
- `what time is it?`
- `intelligence status`
- `analyze command play music on spotify`
- `rewrite command pay music on spoitfy`
- `suggest next action open camera and describe what you see`
- `plan task check security and run routines`
- `pay music on spoitfy`
- `can you open camera and tell me what you see?`

## Changed files

- `agent_brain.py`
- `ai_planner.py`
- `dashboard.py`
- `model_router.py`
- `planner.py`
- `router.py`
- `skill_registry.py`
- `smoke_test.py`
- `tool_intelligence.py`
- `workflow_engine.py`

## New files

- `intelligence_engine.py`
- `skills/intelligence_tools.py`
- `V10_6_MORE_INTELLIGENCE_NOTES.md`
