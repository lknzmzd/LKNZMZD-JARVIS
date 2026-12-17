"""Keep the migrated modules canonical and reject accidental flat imports."""
import ast
from pathlib import Path
import importlib.util
import pytest

ROOT = Path(__file__).resolve().parents[1]
MOVED = {
    "login_gate": "auth",
    "auth_session_store": "auth",
    "cognitive_memory": "memory",
    "memory_review": "memory",
    "context_guidance": "automation",
    "proactive_guidance": "automation",
    "release_info": "runtime",
    "ai_privacy": "intelligence",
    "model_router": "intelligence",
    "dashboard_boundary": "web",
    "decision_fusion": "intelligence",
    "temporal_intelligence": "perception"
}


@pytest.mark.parametrize("name,group", sorted(MOVED.items()))
def test_canonical_package_location(name, group):
    assert not (ROOT / (name + ".py")).exists()
    expected = ROOT / "jarvis" / group / (name + ".py")
    assert expected.is_file()
    spec = importlib.util.find_spec("jarvis." + group + "." + name)
    assert spec is not None
    assert Path(spec.origin).resolve() == expected.resolve()


def test_no_legacy_imports():
    paths = list(ROOT.glob("*.py"))
    for folder in ("jarvis", "skills", "tests", "verification"):
        paths.extend((ROOT / folder).rglob("*.py"))
    errors = []
    for path in paths:
        parsed = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        for node in ast.walk(parsed):
            if isinstance(node, ast.Import):
                stale = [alias.name for alias in node.names if alias.name.split(".")[0] in MOVED]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                stale = [node.module] if node.module and node.module.split(".")[0] in MOVED else []
            else:
                stale = []
            if stale:
                errors.append(f"{path.relative_to(ROOT)}:{node.lineno}: {', '.join(stale)}")
    assert not errors, "Legacy imports:\n" + "\n".join(errors)
