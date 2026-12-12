from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent
SKILLS_DIR = PROJECT_ROOT / 'skills'


def _functions_from_file(path: Path) -> list[str]:
    try:
        tree = ast.parse(path.read_text(encoding='utf-8'))
    except Exception:
        return []
    return [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and not node.name.startswith('_')]


def discover_skills() -> list[dict[str, Any]]:
    if not SKILLS_DIR.exists():
        return []
    items = []
    for path in sorted(SKILLS_DIR.glob('*.py')):
        if path.name.startswith('__'):
            continue
        functions = _functions_from_file(path)
        items.append({
            'name': path.stem,
            'file': str(path.relative_to(PROJECT_ROOT)),
            'function_count': len(functions),
            'functions': functions[:50],
        })
    return items


def registry_summary() -> dict[str, Any]:
    skills = discover_skills()
    return {
        'skill_count': len(skills),
        'function_count': sum(s['function_count'] for s in skills),
        'skills': skills,
    }


def format_registry() -> str:
    summary = registry_summary()
    if not summary['skills']:
        return 'No skills discovered.'
    parts = [f"{s['name']}({s['function_count']})" for s in summary['skills']]
    return f"Skill registry: {summary['skill_count']} modules, {summary['function_count']} callable functions. " + ', '.join(parts)



def search_skills(query: str, limit: int = 20) -> list[dict[str, Any]]:
    """Search discovered skill modules/functions by name."""
    q = str(query or '').strip().lower()
    if not q:
        return discover_skills()[:limit]
    matches = []
    for skill in discover_skills():
        hay = f"{skill.get('name', '')} {' '.join(skill.get('functions', []))}".lower()
        if q in hay:
            matches.append(skill)
            continue
        terms = [term for term in q.split() if term]
        if terms and all(term in hay for term in terms):
            matches.append(skill)
    return matches[:limit]


def registry_by_category() -> dict[str, list[dict[str, Any]]]:
    """Group skills using simple module-name families for dashboard display."""
    groups: dict[str, list[dict[str, Any]]] = {}
    for skill in discover_skills():
        name = skill.get('name', '')
        if any(x in name for x in ('room', 'tracked', 'presence', 'occupancy', 'person')):
            category = 'perception_room'
        elif any(x in name for x in ('security', 'policy', 'identity', 'door')):
            category = 'security_identity'
        elif any(x in name for x in ('intelligence', 'routine', 'behavior', 'habit', 'context', 'decision', 'action')):
            category = 'automation_intelligence'
        elif any(x in name for x in ('utility', 'file', 'web', 'calculation', 'fun', 'knowledge')):
            category = 'utility_expansion'
        elif any(x in name for x in ('coding', 'research', 'productivity')):
            category = 'assistant_productivity'
        else:
            category = 'other'
        groups.setdefault(category, []).append(skill)
    return groups
