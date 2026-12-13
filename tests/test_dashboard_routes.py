"""Static guard: fail before Flask import on duplicate literal route registration."""
import ast
from pathlib import Path


def test_dashboard_literal_routes():
    path = Path(__file__).resolve().parents[1] / "dashboard.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    endpoints, routes = set(), set()
    for function in tree.body:
        if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        decorators = [d for d in function.decorator_list
                      if isinstance(d, ast.Call) and isinstance(d.func, ast.Attribute)
                      and isinstance(d.func.value, ast.Name) and d.func.value.id == "app"
                      and d.func.attr == "route"]
        if not decorators:
            continue
        assert function.name not in endpoints, f"Duplicate endpoint: {function.name}"
        endpoints.add(function.name)
        for decorator in decorators:
            if not decorator.args or not isinstance(decorator.args[0], ast.Constant):
                continue
            url = decorator.args[0].value
            methods = next((ast.literal_eval(k.value) for k in decorator.keywords
                            if k.arg == "methods"), ["GET"])
            for method in methods:
                pair = (method.upper(), url)
                assert pair not in routes, f"Overlapping literal route: {pair}"
                routes.add(pair)
    assert ("GET", "/api/system/diagnostics") in routes
    assert ("GET", "/api/system/host-diagnostics") in routes
    assert ("GET", "/api/knowledge-graph") in routes
    assert ("GET", "/api/personal/briefing") in routes
    assert ("GET", "/api/personal/proactive") in routes
