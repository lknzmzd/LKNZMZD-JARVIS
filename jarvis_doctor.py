from __future__ import annotations

import json
import sys

from jarvis.intelligence.agent_brain import brain_status
from runtime_health import collect_runtime_health, summarize_runtime_health
from jarvis.memory.semantic_memory import semantic_memory_summary
from skill_registry import registry_summary


def main() -> int:
    health = collect_runtime_health()
    report = {
        'health': summarize_runtime_health(health),
        'details': health,
        'brain': brain_status(),
        'semantic_memory': semantic_memory_summary(),
        'skills': registry_summary(),
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report['health'].get('ok') else 1


if __name__ == '__main__':
    raise SystemExit(main())
