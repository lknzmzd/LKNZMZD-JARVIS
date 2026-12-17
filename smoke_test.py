from __future__ import annotations

import importlib
import traceback

MODULES = [
    "assistant",
    "voice",
    "vision",
    "planner",
    "router",
    "main",
    "dashboard",
    "monitor_overview",
    "job_queue",
    "operator_controls",
    "approval_manager",
    "websocket_support",
    "operator_auth",
    "camera_capture",
    "storage",
    "jarvis.memory.semantic_memory",
    "skill_registry",
    "jarvis.intelligence.agent_brain",
    "jarvis.intelligence.tool_intelligence",
    "jarvis.intelligence.model_router",
    "workflow_engine",
    "security_guardrails",
    "jarvis.intelligence.intelligence_engine",
    "skills.intelligence_tools",
    "jarvis.memory.knowledge_engine",
    "skills.knowledge_tools",
    "skills.utility_tools",
    "skills.calculation_tools",
    "skills.file_tools",
    "skills.web_info",
    "json_store",
    "bootstrap",
    "memory_index",
    "plugin_registry",
    "jarvis.memory.execution_memory",
    "agent_runtime",
    "jarvis_config",
    "safe_executor",
    "hardware_v2",
    "skills.agent_runtime_tools",
    "skills.fun_tools",
]


def run() -> int:
    failures = []

    for name in MODULES:
        try:
            importlib.import_module(name)
            print(f"[OK] import {name}")
        except Exception as exc:
            if name == "dashboard" and ("flask" in str(exc).lower() or "flask_sock" in str(exc).lower()):
                print(f"[DEGRADED] import {name}: {exc}")
                continue
            failures.append((name, str(exc)))
            print(f"[FAIL] import {name}: {exc}")
            traceback.print_exc()

    try:
        from monitor_overview import build_monitor_overview
        from job_queue import job_summary
        from operator_controls import operator_capabilities
        from approval_manager import approval_summary
        from operator_auth import list_operator_accounts
        from events import replay_timeline
        from jarvis.memory.semantic_memory import semantic_memory_summary, remember_fact, search_memory
        from skill_registry import registry_summary
        from jarvis.intelligence.agent_brain import brain_status
        from planner import make_plan
        from router import route_command_to_text
        from jarvis.intelligence.tool_intelligence import tool_intelligence_status, execute_best_tool, recommend_tools
        from jarvis.intelligence.model_router import choose_model
        from workflow_engine import build_workflow
        from jarvis.intelligence.intelligence_engine import analyze_command, rewrite_command, suggest_next_actions, intelligence_status
        from jarvis.memory.knowledge_engine import answer_question, search_knowledge, knowledge_status
        from skills.knowledge_tools import knowledge_answer
        from bootstrap import bootstrap_status, ensure_runtime_files
        from memory_index import search_memory as search_memory_index, build_memory_context
        from plugin_registry import list_plugins, run_plugin
        from agent_runtime import execute_agent_command, summarize_agent_result
        from jarvis.memory.execution_memory import execution_summary
        from safe_executor import execute_action, ExecutionContext
        from jarvis_config import startup_summary
        from jarvis.intelligence.model_router import classify_privacy, model_policy
        overview = build_monitor_overview()
        summary = job_summary()
        caps = operator_capabilities()
        approvals = approval_summary()
        operators = list_operator_accounts()
        timeline = replay_timeline(limit=20)
        memory_item = remember_fact("Smoke test confirms semantic memory is writable.", source="smoke_test", tags=["diagnostic"], importance=0.1)
        memory_hits = search_memory("semantic memory writable", limit=3, min_score=0.01)
        skill_summary = registry_summary()
        brain = brain_status()
        brain_plan = make_plan("ask jarvis what can you do right now?")
        brain_route = route_command_to_text("ask jarvis what can you do right now?")
        biography_plan = make_plan("who is Charles Dickens")
        biography_tool = execute_best_tool("who is Charles Dickens")
        translation_plan = make_plan("can you translate hello how are you to Russian")
        translation_tool = execute_best_tool("can you translate hello how are you to Russian")
        tool_status = tool_intelligence_status()
        calc_result = execute_best_tool("calculate 18 * 24")
        password_result = execute_best_tool("generate password 12")
        recs = recommend_tools("open website example.com", limit=3)
        model_choice = choose_model("analyze this problem")
        workflow = build_workflow("brain status and then skill registry")
        intelligence = intelligence_status()
        analyzed = analyze_command("pay music on spoitfy")
        rewritten = rewrite_command("pay music on spoitfy")
        suggestions = suggest_next_actions("open camera and describe what you see")
        knowledge = knowledge_status()
        rag_answer = answer_question("What is RAG?")
        flask_answer = knowledge_answer("What is Flask?")
        knowledge_hits = search_knowledge("No router match", limit=3)
        boot = ensure_runtime_files()
        boot_status = bootstrap_status()
        indexed_hits = search_memory_index("semantic memory", limit=3)
        indexed_context = build_memory_context("semantic memory", limit=3)
        plugins = list_plugins(False)
        health_plugin = run_plugin("health")
        agent_plan = execute_agent_command("brain status and then skill registry", dry_run=True, source="smoke_test")
        agent_summary = summarize_agent_result(agent_plan)
        executor_sample = execute_action("status_check", lambda: "ok", ctx=ExecutionContext(source="smoke_test"))
        cfg = startup_summary()
        privacy = classify_privacy("check camera and security status")
        policy = model_policy()
        execution_stats = execution_summary(limit=20)
        if not brain_plan or brain_plan[0].get("action") != "brain_think":
            raise RuntimeError(f"ask jarvis route did not create brain_think plan: {brain_plan}")
        if "No router match" in brain_route:
            raise RuntimeError(f"ask jarvis route still unmatched: {brain_route}")
        if not biography_plan or biography_plan[0].get("action") != "brain_think":
            raise RuntimeError(f"general biography question should route to brain_think, got: {biography_plan}")
        if biography_tool.get("ok") or biography_tool.get("route_hint") != "brain":
            raise RuntimeError(f"general biography question should not use Wikipedia/tool path: {biography_tool}")
        if not translation_plan or translation_plan[0].get("action") != "brain_think":
            raise RuntimeError(f"translation should route to brain_think/OpenAI, got: {translation_plan}")
        if translation_tool.get("ok") or translation_tool.get("route_hint") != "brain":
            raise RuntimeError(f"translation should not use calculation.convert/tool path: {translation_tool}")
        if not calc_result.get("ok") or "432" not in str(calc_result.get("result")):
            raise RuntimeError(f"tool intelligence calculation failed: {calc_result}")
        if not password_result.get("ok"):
            raise RuntimeError(f"tool intelligence password failed: {password_result}")
        if not recs:
            raise RuntimeError("tool recommendation returned no candidates")
        if not workflow.get("steps"):
            raise RuntimeError(f"workflow planner failed: {workflow}")
        if analyzed.get("intent", {}).get("intent") != "music":
            raise RuntimeError(f"intelligence did not classify Spotify typo as music: {analyzed}")
        if "spotify" not in rewritten.get("rewritten", "").lower():
            raise RuntimeError(f"intelligence rewrite failed: {rewritten}")
        if not suggestions:
            raise RuntimeError("intelligence suggestions returned empty list")
        if knowledge.get("entries", 0) < 100:
            raise RuntimeError(f"knowledge pack too small: {knowledge}")
        if not rag_answer.get("answered") or "retrieval" not in str(rag_answer.get("answer", "")).lower():
            raise RuntimeError(f"knowledge answer failed for RAG: {rag_answer}")
        if "flask" not in flask_answer.lower():
            raise RuntimeError(f"knowledge skill failed for Flask: {flask_answer}")
        if not knowledge_hits:
            raise RuntimeError("knowledge search returned no hits")
        if not boot.get("ok") or not boot_status.get("ok"):
            raise RuntimeError(f"bootstrap failed: {boot} / {boot_status}")
        if not indexed_hits or not indexed_context:
            raise RuntimeError("memory index returned no hits/context")
        if not plugins:
            raise RuntimeError("plugin registry returned no plugins")
        if not health_plugin.get("ok"):
            raise RuntimeError(f"health plugin failed: {health_plugin}")
        if agent_plan.get("status") != "planned":
            raise RuntimeError(f"agent dry-run failed: {agent_plan}")
        if not executor_sample.allowed:
            raise RuntimeError(f"safe executor sample blocked unexpectedly: {executor_sample.to_dict()}")
        if "simulation_mode" not in cfg:
            raise RuntimeError(f"jarvis config missing simulation_mode: {cfg}")
        if not privacy.get("private") or not policy.get("local_first"):
            raise RuntimeError(f"model router privacy policy failed: {privacy} / {policy}")
        print(f"[OK] monitor overview topbar keys: {sorted(overview.get('topbar', {}).keys())}")
        print(f"[OK] camera count: {len(overview.get('cameras', []))}")
        print(f"[OK] job summary keys: {sorted(summary.keys())}")
        print(f"[OK] operator capability keys: {sorted(caps.keys())}")
        print(f"[OK] approval summary keys: {sorted(approvals.keys())}")
        print(f"[OK] operator accounts: {len(operators)}")
        print(f"[OK] replay buckets: {len(timeline.get('buckets', []))}")
        print(f"[OK] semantic memory id: {memory_item.get('id')} hits={len(memory_hits)} count={semantic_memory_summary().get('count')}")
        print(f"[OK] skill registry: {skill_summary.get('skill_count')} modules / {skill_summary.get('function_count')} functions")
        print(f"[OK] brain status keys: {sorted(brain.keys())}")
        print("[OK] ask jarvis routes to brain_think")
        print("[OK] general biography questions route to brain/OpenAI before Wikipedia")
        print("[OK] translation requests route to brain/OpenAI before calculation.convert")
        print(f"[OK] tool intelligence: {tool_status.get('tool_intelligence_tools')} V10.7 tools")
        print(f"[OK] tool calculation result: {calc_result.get('result')}")
        print(f"[OK] model router selection: {model_choice.get('route')}")
        print(f"[OK] workflow steps: {len(workflow.get('steps', []))}")
        print(f"[OK] intelligence engine: {intelligence.get('version')} intent={analyzed.get('intent', {}).get('intent')}")
        print(f"[OK] intelligence rewrite: {rewritten.get('rewritten')}")
        print(f"[OK] knowledge pack: {knowledge.get('entries')} entries / {len(knowledge.get('categories', {}))} categories")
        print(f"[OK] knowledge answer: {rag_answer.get('title')} confidence={rag_answer.get('confidence')}")
        print(f"[OK] bootstrap files: {len(boot_status.get('files', {}))}")
        print(f"[OK] memory index hits: {len(indexed_hits)}")
        print(f"[OK] plugin registry: {len(plugins)} plugins; health ok={health_plugin.get('ok')}")
        print(f"[OK] agent runtime dry-run: {agent_summary.splitlines()[0] if agent_summary else agent_plan.get('status')}")
        print(f"[OK] safe executor: simulated={executor_sample.simulated} allowed={executor_sample.allowed}")
        print(f"[OK] config: simulation_mode={cfg.get('simulation_mode')} hardware_enabled={cfg.get('hardware_enabled')}")
        print(f"[OK] model privacy route: private={privacy.get('private')} local_first={policy.get('local_first')}")
        print(f"[OK] execution memory sample: {execution_stats.get('total_sampled')} records")
    except Exception as exc:
        failures.append(("v9_runtime", str(exc)))
        print(f"[FAIL] v9 runtime checks: {exc}")
        traceback.print_exc()

    if failures:
        print("\nSmoke test completed with failures:")
        for name, error in failures:
            print(f"- {name}: {error}")
        return 1

    print("\nSmoke test passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
