# Multi-repository comparison — V10.12

Basis: seven uploaded snapshots (six new archives plus OpenJarvis). Source review was selective; upstream applications were not installed, executed or benchmarked. Repository identity was confirmed through top-level README/LICENSE and relevant source files. GitHub connector also resolved Dodaios/Dodaios on main. The release is independently implemented in Python/SQLite/vanilla JS; no upstream code is vendored. No claim is made about current star counts or upstream feature quality.

| Repository / uploaded archive | Concrete inspected source | Decision |
|---|---|---|
| OpenJarvis / OpenJarvis-main.zip | src/openjarvis/memory/__init__.py; src/openjarvis/cli/memory_cmd.py; frontend/src/lib/store.tool-call-repair.test.ts | Keep existing local-first architecture; use persistent typed facts and conversation management. No automatic extraction or full RAG yet. |
| Dodaios / Dodaios-main.zip | docs/adr/0044-personal-memory-vault.md; conductor/core/store.py; dodaios/board/evaluator.py | Adopt atomic facts, retained previous values, provenance and per-chat prior-context opt-out. Reuse existing SQLite rather than creating a parallel memory vault. Defer autonomous multi-agent execution and self-improvement. |
| Spidey007-Arch/jarvis / jarvis-main.zip | backend/jarvis_backend/memory.py; backend/jarvis_backend/permissions.py | Adopt typed single-valued profile fields, supersession, user-controlled deletion and ranked lexical retrieval. Permission categories are useful for later executor review; do not broaden computer privileges in this release. |
| isair/jarvis / jarvis-main (1).zip | src/jarvis/memory/graph.py; src/desktop_app/diary_dialog.py; README.md | Adopt explicit graph relations and bounded traversal. No ambient microphone/diary capture or graph inference. The snapshot has a custom Jarvis AI Assistant License; no upstream code copied. |
| OpenDex / jarvis-main (2).zip | src/main/agent/permissions.ts; src/skills/tool-registry.ts | Inspect timeout-bound approvals and tool-specific UI. Keep existing JARVIS HUD and permissions unchanged; defer voice/permission subsystem redesign. |
| leon-ai/leon / leon-develop.zip | server/src/built-in-command/commands/skill-command/skill-command-helpers.ts; server/src/built-in-command/commands/skill-command/skill-command.ts | Adopt narrow named command interfaces as an architectural pattern; no Leon plugin runtime or arbitrary external skill installation. Future skills should expose typed capabilities and explicit enable/disable policies. |
| SrDarkoll/JARVIS / JARVIS-master.zip | src/backend/modules/memory/hybrid_search.py; src/backend/modules/memory/models.py; README.md | Adopt local ranked search and bounded graph expansion, not full hybrid embeddings/RRF or Gemini live voice. |

## Next priorities
1. V10.13 — model capability/health routing and measured failure handling. Keep actual provider status distinct from router predictions.
2. V10.14 — typed skill contracts and scoped permissions with an independent executor audit. Never enable broad auto-approval.
3. V10.15 — document retrieval and evidence-grounded answers (local first).
4. V10.16 — bounded agent plan/review workflow, explicitly approved execution only.
5. Later — voice interruption, explicit visual observation, scheduled tasks, controlled evaluation/self-improvement.

This scope intentionally avoids merging six disparate frameworks or asserting that upstream applications are secure. Future version numbers are proposed, not implemented.
