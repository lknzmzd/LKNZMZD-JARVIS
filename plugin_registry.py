from __future__ import annotations

import importlib
import inspect
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
PLUGIN_FILE = DATA / "plugins.json"

@dataclass
class PluginSpec:
    name: str
    module: str
    function: str
    description: str = ""
    risk: str = "low"
    enabled: bool = True
    source: str = "local"


def _default_plugins() -> List[Dict[str, Any]]:
    return [
        asdict(PluginSpec("memory_search", "memory_index", "search_memory", "Search local Jarvis memory.", "low")),
        asdict(PluginSpec("health", "runtime_health", "collect_runtime_health", "Collect runtime health status.", "low")),
        asdict(PluginSpec("jobs", "job_queue", "job_summary", "Show job queue summary.", "low")),
        asdict(PluginSpec("security_status", "skills.security", "security_get_status", "Read security state.", "low")),
        asdict(PluginSpec("room_summary", "skills.room_map", "room_map_summary", "Summarize known room map.", "low")),
    ]


def ensure_plugin_file() -> None:
    DATA.mkdir(exist_ok=True)
    if not PLUGIN_FILE.exists():
        PLUGIN_FILE.write_text(json.dumps(_default_plugins(), indent=2), encoding="utf-8")


def list_plugins(enabled_only: bool = False) -> List[Dict[str, Any]]:
    ensure_plugin_file()
    try:
        plugins = json.loads(PLUGIN_FILE.read_text(encoding="utf-8"))
    except Exception:
        plugins = _default_plugins()
    if enabled_only:
        plugins = [p for p in plugins if p.get("enabled", True)]
    return plugins


def save_plugins(plugins: List[Dict[str, Any]]) -> None:
    DATA.mkdir(exist_ok=True)
    PLUGIN_FILE.write_text(json.dumps(plugins, indent=2, ensure_ascii=False), encoding="utf-8")


def register_plugin(spec: Dict[str, Any]) -> Dict[str, Any]:
    plugins = list_plugins(False)
    name = str(spec.get("name") or "").strip()
    if not name:
        return {"ok": False, "error": "Plugin name is required."}
    plugins = [p for p in plugins if p.get("name") != name]
    item = {**asdict(PluginSpec(name=name, module="", function="")), **spec}
    plugins.append(item)
    save_plugins(plugins)
    return {"ok": True, "plugin": item}


def _load_callable(module_name: str, function_name: str) -> Callable[..., Any]:
    module = importlib.import_module(module_name)
    fn = getattr(module, function_name)
    if not callable(fn):
        raise TypeError(f"{module_name}.{function_name} is not callable")
    return fn


def run_plugin(name: str, args: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    args = args or {}
    matches = [p for p in list_plugins(True) if p.get("name") == name]
    if not matches:
        return {"ok": False, "error": f"Plugin not found or disabled: {name}"}
    spec = matches[0]
    try:
        fn = _load_callable(str(spec["module"]), str(spec["function"]))
        signature = inspect.signature(fn)
        if len(signature.parameters) == 0:
            result = fn()
        elif any(p.kind == p.VAR_KEYWORD for p in signature.parameters.values()):
            result = fn(**args)
        else:
            accepted = {k: v for k, v in args.items() if k in signature.parameters}
            result = fn(**accepted)
        return {"ok": True, "plugin": name, "risk": spec.get("risk", "low"), "result": result}
    except Exception as exc:
        return {"ok": False, "plugin": name, "error": str(exc)}


def plugin_catalog_text() -> str:
    rows = []
    for p in list_plugins(False):
        status = "enabled" if p.get("enabled", True) else "disabled"
        rows.append(f"- {p.get('name')} [{status}/{p.get('risk','low')}]: {p.get('description','')}")
    return "\n".join(rows)
