from __future__ import annotations

import time
import uuid
from typing import Any, Dict, List

from jarvis.intelligence.decision_fusion import build_fused_decision
from devices import (
    lights_on,
    lights_off,
    observer_idle,
    observer_focus,
    observer_alert,
    observer_scan,
)
from state import set_mode
from audit_log import add_audit_entry
from events import emit_event


def _now_ts() -> float:
    return time.time()


def _now_iso() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())


def _node(
    node_id: str,
    action: str,
    params: Dict[str, Any] | None = None,
    depends_on: List[str] | None = None,
) -> Dict[str, Any]:
    return {
        "id": node_id,
        "action": action,
        "params": params or {},
        "depends_on": depends_on or [],
    }


def _graph_summary_counts(trace: List[Dict[str, Any]]) -> Dict[str, int]:
    return {
        "success_count": len([x for x in trace if x["status"] == "ok"]),
        "failure_count": len([x for x in trace if x["status"] == "failed"]),
        "skipped_count": len([x for x in trace if x["status"] == "skipped"]),
    }


def build_execution_graph_from_fusion() -> Dict[str, Any]:
    fused = build_fused_decision()

    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, str]] = []

    mode_value = fused.get("mode", {}).get("value")
    if mode_value:
        nodes.append(
            _node(
                node_id="mode_1",
                action="set_mode",
                params={"mode": mode_value},
            )
        )

    lighting_value = fused.get("lighting", {}).get("value")
    if lighting_value and lighting_value != "blocked":
        light_action = "lights_on"
        if lighting_value in {"off", "sleep", "night_off"}:
            light_action = "lights_off"

        nodes.append(
            _node(
                node_id="lighting_1",
                action=light_action,
                params={"lighting": lighting_value},
            )
        )

    observer_value = fused.get("observer_behavior", {}).get("value")
    observer_depends = ["mode_1"] if mode_value else []

    if observer_value:
        nodes.append(
            _node(
                node_id="observer_1",
                action=observer_value,
                params={},
                depends_on=observer_depends,
            )
        )

    for node in nodes:
        for dep in node["depends_on"]:
            edges.append({"from": dep, "to": node["id"]})

    graph = {
        "graph_id": str(uuid.uuid4()),
        "created_at_ts": _now_ts(),
        "created_at": _now_iso(),
        "active_user": fused.get("active_user"),
        "context": fused.get("context", {}),
        "fused_decision": fused,
        "nodes": nodes,
        "edges": edges,
        "node_count": len(nodes),
    }

    add_audit_entry(
        "action_graph",
        "build_execution_graph",
        "executed",
        "built execution graph from fused decision",
        graph,
    )

    emit_event(
        "action_graph.built",
        {
            "graph_id": graph["graph_id"],
            "active_user": graph["active_user"],
            "node_count": graph["node_count"],
            "nodes": graph["nodes"],
            "edges": graph["edges"],
        },
        source="action_graph",
    )

    return graph


def summarize_execution_graph(graph: Dict[str, Any]) -> str:
    nodes = graph.get("nodes", [])
    if not nodes:
        return "Execution graph is empty."

    parts = []
    for node in nodes:
        dep_text = f" depends_on={node['depends_on']}" if node.get("depends_on") else ""
        parts.append(f"{node['id']}:{node['action']}{dep_text}")

    return "Execution graph: " + " | ".join(parts)


def _execute_node(node: Dict[str, Any]) -> Dict[str, Any]:
    action = node["action"]
    params = node.get("params", {})

    if action == "set_mode":
        mode = params.get("mode", "normal")
        set_mode(mode)
        return {"ok": True, "result": f"mode set to {mode}"}

    if action == "lights_on":
        return {"ok": True, "result": lights_on()}

    if action == "lights_off":
        return {"ok": True, "result": lights_off()}

    if action == "observer_idle":
        return {"ok": True, "result": observer_idle()}

    if action == "observer_focus":
        return {"ok": True, "result": observer_focus()}

    if action == "observer_alert":
        return {"ok": True, "result": observer_alert(manual_override=True)}

    if action == "observer_scan":
        return {"ok": True, "result": observer_scan(manual_override=True)}

    return {"ok": False, "result": f"unknown node action: {action}"}


def _can_execute(node: Dict[str, Any], completed: Dict[str, Dict[str, Any]]) -> tuple[bool, List[str]]:
    unmet = [dep for dep in node.get("depends_on", []) if dep not in completed]
    return len(unmet) == 0, unmet


def execute_execution_graph(graph: Dict[str, Any]) -> Dict[str, Any]:
    nodes = graph.get("nodes", [])
    graph_id = graph.get("graph_id") or str(uuid.uuid4())
    execution_id = str(uuid.uuid4())

    completed: Dict[str, Dict[str, Any]] = {}
    processed_ids = set()
    trace: List[Dict[str, Any]] = []

    pending = [dict(node) for node in nodes]
    progress_made = True

    while pending and progress_made:
        progress_made = False
        remaining = []

        for node in pending:
            node_id = node["id"]

            if node_id in processed_ids:
                continue

            can_run, unmet = _can_execute(node, completed)
            if not can_run:
                remaining.append(node)
                continue

            started_at = _now_ts()

            try:
                result = _execute_node(node)
                finished_at = _now_ts()
                item = {
                    "node_id": node_id,
                    "action": node["action"],
                    "status": "ok" if result["ok"] else "failed",
                    "result": result["result"],
                    "started_at": started_at,
                    "finished_at": finished_at,
                    "duration_ms": int((finished_at - started_at) * 1000),
                }

                if result["ok"]:
                    completed[node_id] = item

                trace.append(item)
                processed_ids.add(node_id)
                progress_made = True

            except Exception as exc:
                finished_at = _now_ts()
                trace.append({
                    "node_id": node_id,
                    "action": node["action"],
                    "status": "failed",
                    "result": str(exc),
                    "started_at": started_at,
                    "finished_at": finished_at,
                    "duration_ms": int((finished_at - started_at) * 1000),
                })
                processed_ids.add(node_id)
                progress_made = True

        pending = remaining

    for node in pending:
        unmet = [dep for dep in node.get("depends_on", []) if dep not in completed]
        trace.append({
            "node_id": node["id"],
            "action": node["action"],
            "status": "skipped",
            "reason": f"unmet dependencies: {unmet}",
            "started_at": None,
            "finished_at": None,
            "duration_ms": 0,
        })
        processed_ids.add(node["id"])

    counts = _graph_summary_counts(trace)

    if counts["failure_count"] > 0:
        overall_status = "failed"
    elif counts["skipped_count"] > 0 and counts["success_count"] > 0:
        overall_status = "partial"
    elif counts["success_count"] > 0:
        overall_status = "success"
    else:
        overall_status = "empty"

    execution = {
        "execution_id": execution_id,
        "graph_id": graph_id,
        "executed_at_ts": _now_ts(),
        "executed_at": _now_iso(),
        "active_user": graph.get("active_user"),
        "trace": trace,
        "overall_status": overall_status,
        "total_nodes": len(nodes),
        "completed_nodes": len([x for x in trace if x["status"] == "ok"]),
        "failed_nodes": len([x for x in trace if x["status"] == "failed"]),
        "skipped_nodes": len([x for x in trace if x["status"] == "skipped"]),
        "success_count": counts["success_count"],
        "failure_count": counts["failure_count"],
        "skipped_count": counts["skipped_count"],
    }

    emit_event(
        "action_graph.executed",
        execution,
        source="action_graph",
    )

    add_audit_entry(
        "action_graph",
        "execute_execution_graph",
        "executed" if overall_status in {"success", "partial"} else "failed",
        "executed action graph",
        execution,
    )

    return execution


def execution_trace_summary(execution: Dict[str, Any]) -> str:
    trace = execution.get("trace", [])
    if not trace:
        return "Execution trace is empty."

    parts = []
    for item in trace:
        result_text = item.get("result", item.get("reason", ""))
        parts.append(f"{item['node_id']}:{item['status']}:{result_text}")

    return "Execution trace: " + " | ".join(parts)