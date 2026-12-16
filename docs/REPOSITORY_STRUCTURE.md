# Repository structure

## Current layout after documentation cleanup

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

The documentation reorganization is intentionally separate from code relocation. No runtime entry point, module import, configuration path or personal-data location has changed. Run commands from the repository root as before.

## Proposed Python package migration (not implemented)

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

These names are proposed; the directories above are not yet runtime packages. Move one dependency cluster at a time after mapping imports, dynamic imports, monkeypatch targets, subprocess paths, template/static discovery, project-root calculations, CI source copying and existing CLI commands. Preserve module identity and state directories; avoid sys.path hacks and duplicate global state. Require Windows/Linux full regression, real-process acceptance and Chromium checks after each migration. Do not move or commit private data, credentials, device captures or local models.
