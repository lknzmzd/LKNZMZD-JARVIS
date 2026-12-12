# Upgrade Notes

## What changed from v9

1. Added `semantic_memory.py`
   - Local token-vector memory search
   - Persistent `data/semantic_memory.json`
   - Commands: `remember insight ...`, `search memory ...`, `semantic memory summary`

2. Added `agent_brain.py`
   - Builds runtime context from state, health, skills, and memory
   - Uses OpenAI when configured
   - Falls back to useful offline responses when no API key exists
   - Commands: `brain status`, `ask jarvis ...`, `think about ...`

3. Added `skill_registry.py`
   - Scans `skills/*.py`
   - Counts callable functions
   - Command: `skill registry`

4. Added safer `storage.py`
   - Atomic JSON writes
   - Thread-safe locks
   - Best-effort backups under `data/backups/`

5. Added diagnostics
   - `python launcher.py doctor`
   - expanded `python smoke_test.py`

6. Added dashboard APIs
   - `/api/brain/status`
   - `/api/brain/think`
   - `/api/memory/semantic`
   - `/api/skills/registry`

7. Cleaned dependencies
   - `requirements.txt` is now core/cross-platform
   - optional OS/audio/vision packages moved to `requirements-optional.txt`

## Why this is better

The assistant now has a real upgrade path: it can know its capabilities, remember facts semantically, produce context-aware answers, and degrade safely when cloud AI, audio, camera, or hardware packages are missing.
