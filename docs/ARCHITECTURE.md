# Architecture

| Layer | Main modules | Responsibility |
|---|---|---|
| Interface | `dashboard.py`, `templates/`, `static/`, `launcher.py` | HUD, chat, APIs, CLI |
| Reasoning | `assistant.py`, `jarvis/intelligence/agent_brain.py`, `jarvis/intelligence/model_router.py`, `jarvis/intelligence/local_inference.py` | Provider selection, cloud and local inference |
| Personal context | `personal_intelligence.py`, `jarvis/memory/cognitive_memory.py`, `context_adaptation.py` | Scoped facts, revisions, conversation context and approved preferences |
| Legacy knowledge | `memory.py`, `jarvis/memory/semantic_memory.py`, `jarvis/memory/knowledge_engine.py` | Separate shared notes and knowledge |
| Tool execution | `planner.py`, `router.py`, `skills/`, `skill_registry.py` | Command routing and registered skills |
| Safety boundaries | `operator_auth.py`, `permissions.py`, `approval_manager.py`, `safe_executor.py` | Local identity and approval mechanisms; not a complete security perimeter |
| Perception | `camera_capture.py`, `vision.py`, `perception.py` | Optional camera and observation paths |
| Hardware | `hardware.py`, `hardware_v2.py`, `jarvis_config.py` | Simulation and separately configured devices |

Personal facts and eligible chat history reside in `data/personal_intelligence.sqlite3`. Legacy notes and logs reside under `data/`. History storage and automatic cloud context are opt-in. The selected cloud provider receives the current eligible request and, when authorized, bounded conversation context and approved response style. Arbitrary personal facts are not automatically inserted. Cloud vision opt-in is separate. Local storage is not encrypted.

This is a modular monolith, not a distributed multi-agent platform. Dashboard indicators must not be interpreted as measured system telemetry unless explicitly labeled as measured. See the release notes for exact implementation scope.

Package migration phases 1 and 2 move 27 implementation modules under `jarvis/`. See [repository structure](REPOSITORY_STRUCTURE.md) for the exact current layout and remaining migration. The existing top-level launcher and application entry points continue to run from the project root.
