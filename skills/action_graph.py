from action_graph import (
    build_execution_graph_from_fusion,
    summarize_execution_graph,
    execute_execution_graph,
    execution_trace_summary,
)

_LAST_GRAPH = None
_LAST_EXECUTION = None


def graph_build():
    global _LAST_GRAPH
    _LAST_GRAPH = build_execution_graph_from_fusion()
    return summarize_execution_graph(_LAST_GRAPH)


def graph_show():
    global _LAST_GRAPH
    if not _LAST_GRAPH:
        _LAST_GRAPH = build_execution_graph_from_fusion()
    return str(_LAST_GRAPH)


def graph_execute():
    global _LAST_GRAPH, _LAST_EXECUTION
    if not _LAST_GRAPH:
        _LAST_GRAPH = build_execution_graph_from_fusion()
    _LAST_EXECUTION = execute_execution_graph(_LAST_GRAPH)
    return execution_trace_summary(_LAST_EXECUTION)


def graph_last_execution():
    global _LAST_EXECUTION
    if not _LAST_EXECUTION:
        return "No execution trace available yet."
    return str(_LAST_EXECUTION)


def graph_build_and_execute():
    global _LAST_GRAPH, _LAST_EXECUTION
    _LAST_GRAPH = build_execution_graph_from_fusion()
    _LAST_EXECUTION = execute_execution_graph(_LAST_GRAPH)
    return (
        summarize_execution_graph(_LAST_GRAPH)
        + " || "
        + execution_trace_summary(_LAST_EXECUTION)
    )