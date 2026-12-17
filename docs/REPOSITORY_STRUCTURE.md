# Repository structure

## Current layout after package migration phase 2

```text
LKNZMZD-JARVIS/
  .github/            GitHub workflows
  docs/
    README.md         Documentation index
    INSTALLATION.md   Current setup
    ARCHITECTURE.md   Runtime boundaries
    COMMANDS.md       Command reference
    releases/
      v10/            Version 10 notes
      v11/            Version 11 notes
    archive/          Superseded setup/hotfix documents
  jarvis/
    auth/             Login gate and session storage
    automation/       Context and proactive guidance
    intelligence/     Agent brain, council, routing, local inference and tools
    memory/           Knowledge, semantic memory, retrieval and review
    perception/       Temporal observations
    runtime/          Release metadata
    web/              Dashboard request boundary
  skills/             Existing skill implementations
  static/             Browser JavaScript and CSS
  templates/          Flask HTML templates
  tests/              Automated regression suites
  verification/       Existing verification scripts
  launcher.py         Existing CLI
  dashboard.py        Existing local Flask entry point
  main.py             Existing assistant entry point
  ...                 Existing Python runtime modules and utilities
  README.md
  CHANGELOG.md
  ROADMAP.md
  SECURITY.md
  CONTRIBUTING.md
  requirements.txt
```

Twenty-seven implementation modules now live under the package tree. Their internal import paths were updated, including tests and the disposable process acceptance source copier. The old flat imports are intentionally not supported for these internal modules, avoiding duplicate module state. Existing runtime entry points, configuration paths and personal-data locations remain unchanged. Run commands from the repository root as before. Full CI is the validation gate.

## Remaining Python package migration (proposed)

Group by responsibility, not file count. A future target may include:

```text
jarvis/
  intelligence/    Provider adapters, reasoning and planning
  memory/          Cognitive facts, retrieval, knowledge
  auth/            Sessions, permissions, operator identity
  perception/      Camera, vision and spatial awareness
  electronics/     Component inventory, recipes and firmware
  automation/      Tasks, plans, reminders
  sync/            Encrypted transfer and relay
  runtime/         Configuration, telemetry, recovery
  web/             Flask API and startup
scripts/           Explicit maintenance and diagnostic utilities
```

The seven packages in the current layout already exist; the target above describes additional planned contents, not completed migrations. New electronics and synchronization packages are proposed. Move one dependency cluster at a time after mapping imports, dynamic imports, monkeypatch targets, subprocess paths, template/static discovery, project-root calculations, CI source copying and existing CLI commands. Preserve module identity and state directories; avoid sys.path hacks and duplicate global state. Require Windows/Linux full regression, real-process acceptance and Chromium checks after each migration. Do not move or commit private data, credentials, device captures or local models.

Phase 2 moves 15 intelligence and memory modules. The existing knowledge-pack path is preserved explicitly; runtime health keeps the same public status keys while resolving package-qualified imports. `memory_index.py` is intentionally retained at root until persisted plugin registrations can be migrated safely. Other providers, personal storage, devices and CLI modules remain staged for later migration.
