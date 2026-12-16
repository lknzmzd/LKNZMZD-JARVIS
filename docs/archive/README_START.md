# Current public installation guide

See [README.md](../../README.md) and [Installation](../INSTALLATION.md) for the V10.13 public edition. The following earlier notes are historical.

# JARVIS Core V10.12 — Cognitive Memory

Read **V10_12_COGNITIVE_MEMORY.md** for installation and acceptance tests; **REPOSITORY_COMPARISON_V10_12.md** records the source comparison. Preserve `.env` and `data/`.

# JARVIS Core V10.11 — Adaptive Intelligence

Read **V10_11_ADAPTIVE_INTELLIGENCE.md** first. Cumulative overlay, fixed viewport chat dashboard, authenticated conversations and opt-in preferences. Preserve `.env` and `data/`.

# JARVIS Core V10.10 — Personal Intelligence

Read **V10_10_OPENJARVIS_INTEGRATION.md** for the cumulative upgrade, operator PIN setup, memory commands, optional local inference, privacy limits and rollback. Existing V10.9 notes follow for reference.

# JARVIS Core V10.9 — NVIDIA upgrade

For the V10.8.5 → V10.9 overlay, API setup and validation, read **V10_9_NVIDIA_UPGRADE.md** first. The original guide follows for reference.

# JARVIS Core V10 Operator Console

This upgraded build keeps your v9 mission-control system and adds a stronger local-first brain layer:

- Semantic memory with local similarity search
- Skill registry that discovers all modules in `skills/`
- Agent brain context builder with offline fallback and OpenAI mode when configured
- New API endpoints for brain, semantic memory, and skill registry
- Safer cross-platform install split into core and optional packages
- Doctor diagnostics and expanded smoke tests
- Atomic JSON storage helper with automatic backups

## 1) Install core dependencies

```bash
python install.py
```

Or manually:

```bash
pip install -r requirements.txt
```

Optional voice, vision, desktop-control, and hardware packages are in:

```bash
pip install -r requirements-optional.txt
```

## 2) Configure environment

Copy `.env.example` to `.env` and add your key only if you want cloud brain mode:

```bash
OPENAI_API_KEY=your_key_here
JARVIS_TEXT_MODEL=gpt-4.1-mini
JARVIS_VISION_MODEL=gpt-4.1-mini
```

Without an API key, Jarvis still runs in offline operator mode.

## 3) Run diagnostics

```bash
python launcher.py health
python launcher.py doctor
python smoke_test.py
```

## 4) Run text mode

```bash
python launcher.py text
```

Try commands:

```text
remember insight The operator prefers short direct answers
search memory operator answers
skill registry
brain status
ask jarvis what can you do right now?
```

## 5) Run dashboard

```bash
python launcher.py dashboard --host 127.0.0.1 --port 5000
```

Useful endpoints:

- `/api/health`
- `/api/brain/status`
- `/api/brain/think`
- `/api/memory/semantic`
- `/api/skills/registry`
- `/api/monitor/overview`
- `/api/jobs`
- `/api/approvals`

## 6) New architecture

The upgraded project is still simple to run, but the internals now separate concerns better:

- `planner.py` builds structured steps
- `router.py` routes steps to skills/actions
- `agent_brain.py` creates a context-aware reasoning layer
- `semantic_memory.py` stores searchable long-term memory
- `skill_registry.py` discovers local capabilities
- `storage.py` centralizes safer atomic JSON persistence
- `dashboard.py` exposes operator APIs and mission-control UI

## 7) Recommended next upgrades

This zip is ready to run as a stronger v10 base. The next major leap would be adding:

- local LLM runtime through Ollama or llama.cpp
- streaming STT/TTS
- Playwright browser-control agent
- desktop-control sandbox permissions
- vector DB backend such as Qdrant when memory grows large
- WebSocket-first UI updates instead of polling fallback

Keep the system modular. Do not turn it into one giant script.
