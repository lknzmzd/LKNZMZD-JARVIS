from __future__ import annotations

import re
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from runtime_health import collect_runtime_health, summarize_runtime_health
from jarvis.memory.semantic_memory import search_memory, semantic_memory_summary
from skill_registry import registry_summary, search_skills
from jarvis.intelligence.tool_intelligence import recommend_tools, search_tools, tool_intelligence_status
from jarvis.intelligence.model_router import choose_model
from security_guardrails import evaluate_command, guardrail_summary
from jarvis.memory.knowledge_engine import answer_question, knowledge_status, search_knowledge


@dataclass
class IntentResult:
    intent: str
    confidence: float
    route: str
    canonical_command: str
    entities: dict[str, Any]
    reason: str
    needs_confirmation: bool = False
    risk: str = "low"

    def as_dict(self) -> dict[str, Any]:
        return {
            "intent": self.intent,
            "confidence": round(float(self.confidence), 3),
            "route": self.route,
            "canonical_command": self.canonical_command,
            "entities": self.entities,
            "reason": self.reason,
            "needs_confirmation": self.needs_confirmation,
            "risk": self.risk,
        }


TYPO_REPLACEMENTS = {
    "pay music": "play music",
    "pla music": "play music",
    "ply music": "play music",
    "spoitfy": "spotify",
    "spotfy": "spotify",
    "camara": "camera",
    "camra": "camera",
    "screeen": "screen",
    "securty": "security",
    "memmory": "memory",
    "remeber": "remember",
    "rember": "remember",
    "calcuate": "calculate",
    "calcualte": "calculate",
    "routins": "routines",
    "rountines": "routines",
}

POLITE_PREFIX_RE = re.compile(r"^[\s,]*(jarvis|hey jarvis|ok jarvis|please|pls|can you|could you|would you|will you)[:,\s]+", re.I)


def normalize_command(command: str) -> str:
    text = str(command or "").strip()
    text = re.sub(r"\s+", " ", text)
    lowered = text.lower()
    for wrong, right in TYPO_REPLACEMENTS.items():
        lowered = lowered.replace(wrong, right)
    # Keep original capitalization only when no typo changed; commands work better lower-normalized.
    text = lowered.strip() if lowered != text.lower() else text.strip()
    text = POLITE_PREFIX_RE.sub("", text).strip()
    text = re.sub(r"\s+(please|for me)\s*$", "", text, flags=re.I).strip()
    return text


def _clean(text: str) -> str:
    return normalize_command(text).lower().strip(" .!?\t\n\r")


def _contains(text: str, *phrases: str) -> bool:
    return any(p in text for p in phrases)


def _extract_after(command: str, prefixes: list[str]) -> str:
    text = normalize_command(command)
    for prefix in prefixes:
        if text.lower().startswith(prefix.lower()):
            return text[len(prefix):].strip(" .!?")
    return text.strip(" .!?")


def _date_time_answer(command: str) -> str | None:
    text = _clean(command)
    now = datetime.now()
    date_text = f"{now.strftime('%A, %B')} {now.day}, {now.year}"
    time_text = now.strftime("%I:%M:%S %p").lstrip("0")
    asks_date = any(word in text for word in ("date", "day", "today"))
    asks_time = any(word in text for word in ("time", "clock"))
    if asks_date and asks_time:
        return f"Today is {date_text}. The local system time is {time_text}."
    if asks_date:
        return f"Today is {date_text}."
    if asks_time:
        return f"The local system time is {time_text}."
    return None


def classify_intent(command: str) -> IntentResult:
    raw = str(command or "").strip()
    normalized = normalize_command(raw)
    text = normalized.lower().strip()
    guard = evaluate_command(normalized)

    if not text:
        return IntentResult("empty", 1.0, "none", "", {}, "No command was provided.")

    if not guard.allowed:
        return IntentResult("blocked", 1.0, "guardrail", normalized, {}, guard.reason, True, guard.risk)

    greetings = {"hi", "hello", "hey", "yo", "hello jarvis", "hey jarvis", "hi jarvis", "good morning", "good afternoon", "good evening"}
    if text.strip(" .!?") in greetings:
        return IntentResult("greeting", 0.99, "direct", normalized, {}, "Small conversational greeting.")

    if text.strip(" .!?") in {"thanks", "thank you", "ok", "okay", "cool", "nice"}:
        return IntentResult("acknowledgement", 0.98, "direct", normalized, {}, "Acknowledgement phrase.")

    if _date_time_answer(normalized):
        return IntentResult("datetime", 0.98, "direct", normalized, {}, "Local date/time question.")

    if text in {"help", "commands", "what can i type", "what can you do", "what can you do right now", "capabilities"} or text.startswith("ask jarvis what can you do"):
        return IntentResult("capabilities", 0.96, "brain", "ask jarvis what can you do right now?", {}, "Capability/status question.")

    if _contains(text, "spotify", "play music", "listen to", "pause music", "resume music", "next song", "previous song", "skip song"):
        query = _extract_after(normalized, ["play ", "listen to ", "search spotify for ", "find "])
        query = re.sub(r"\s+(on|in|with)\s+spotify\b", "", query, flags=re.I).strip()
        return IntentResult("music", 0.93, "action", normalized, {"query": query, "provider": "spotify"}, "Music/Spotify playback intent.")

    if _contains(text, "camera", "webcam", "look around", "check around", "what do you see", "describe what you see"):
        return IntentResult("vision", 0.90, "action", normalized, {"target": "camera"}, "Camera or visual inspection intent.")

    if _contains(text, "screen", "screenshot", "desktop") and _contains(text, "describe", "see", "look", "capture", "take"):
        return IntentResult("screen", 0.90, "action", normalized, {"target": "screen"}, "Screen inspection or screenshot intent.")

    if _contains(text, "turn on lights", "lights on", "turn off lights", "lights off", "unlock door", "lock door", "start autonomy", "stop autonomy", "run routines", "arm home", "arm away", "arm night", "disarm"):
        return IntentResult("device_action", 0.90, "action", normalized, {}, "Direct Jarvis device/operator action.", needs_confirmation=("unlock door" in text or "open door" in text), risk="medium" if ("unlock door" in text or "open door" in text) else "low")

    if _contains(text, "remember ", "remember fact", "remember insight", "save memory"):
        fact = re.sub(r"^(remember|remember fact|remember insight|save memory)\s+", "", normalized, flags=re.I).strip()
        return IntentResult("memory_write", 0.92, "router", f"remember insight {fact}" if fact else normalized, {"text": fact}, "Memory write intent.")

    if _contains(text, "search memory", "recall memory", "semantic memory", "what do you remember"):
        query = _extract_after(normalized, ["search memory ", "recall memory ", "semantic memory "])
        return IntentResult("memory_search", 0.90, "router", f"search memory {query}" if query else normalized, {"query": query}, "Memory search intent.")

    if _contains(text, "calculate", "calc ", "convert ", "generate password", "random password", "roll d", "roll dice", "coin flip", "random fact", "tell me a joke", "quote", "system info", "battery", "local ip", "open website", "search web", "wikipedia", "wiki ", "list files", "find file", "file summary"):
        recs = recommend_tools(normalized, limit=1)
        return IntentResult("tool", 0.88 if recs else 0.65, "tool", normalized, {"top_tool": recs[0] if recs else None}, "Utility/tool execution intent.")

    if _contains(text, "build workflow", "plan workflow", "make a plan", "break this down", "steps to"):
        return IntentResult("workflow", 0.85, "workflow", normalized, {}, "Workflow/planning intent.")

    if _contains(text, "knowledge status", "knowledge summary", "search knowledge", "local knowledge"):
        return IntentResult("knowledge", 0.92, "knowledge", normalized, {}, "Local knowledge pack query.")

    if text.endswith("?") or text.startswith(("ask jarvis", "explain", "analyze", "compare", "summarize", "write", "why", "how", "what", "who", "when", "where", "tell me about")):
        local = answer_question(normalized)
        if local.get("answered") and float(local.get("confidence", 0)) >= 0.30:
            return IntentResult("knowledge_answer", min(0.95, float(local.get("confidence", 0)) + 0.15), "knowledge", normalized, {"title": local.get("title"), "category": local.get("category")}, "Matched V10.7 local knowledge pack.")
        return IntentResult("question", 0.78, "brain", normalized, {}, "General reasoning/question intent.")

    recs = recommend_tools(normalized, limit=1)
    if recs and recs[0].get("score", 0) >= 0.35:
        return IntentResult("tool", float(recs[0].get("score", 0)), "tool", normalized, {"top_tool": recs[0]}, "Matched tool keywords.")

    return IntentResult("general", 0.45, "brain", normalized, {}, "Fallback general request.")


def direct_answer(command: str) -> str | None:
    result = classify_intent(command)
    text = _clean(command)
    if result.intent == "greeting":
        return (
            "Hello. Jarvis intelligence layer is online. I can reason, use memory, choose tools, run dashboard actions, "
            "control Spotify, inspect camera/screen, and route commands through the operator console."
        )
    if result.intent == "acknowledgement":
        return "Acknowledged."
    if result.intent == "datetime":
        return _date_time_answer(command)
    if result.intent == "knowledge_answer":
        local = answer_question(command)
        if local.get('answered'):
            return str(local.get('answer'))
    if result.intent == "knowledge" and ('status' in text or 'summary' in text):
        status = knowledge_status()
        return f"Local knowledge pack has {status.get('entries')} entries across {len(status.get('categories', {}))} categories."
    if result.intent == "blocked":
        return f"Blocked by Jarvis guardrails: {result.reason} Recommendation: use a safer dry-run or a specific approved tool."
    return None


def analyze_command(command: str, include_memory: bool = True) -> dict[str, Any]:
    intent = classify_intent(command)
    memory_hits = search_memory(command, limit=5, min_score=0.01) if include_memory and str(command).strip() else []
    tool_recs = recommend_tools(intent.canonical_command or command, limit=7)
    skill_recs = search_skills(command, limit=8)
    return {
        "version": "10.7",
        "command": command,
        "normalized": normalize_command(command),
        "intent": intent.as_dict(),
        "direct_answer": direct_answer(command),
        "memory_hits": memory_hits,
        "semantic_memory": semantic_memory_summary(),
        "tool_recommendations": tool_recs,
        "skill_recommendations": skill_recs,
        "model_route": choose_model(command),
        "guardrail": evaluate_command(command).as_dict(),
        "runtime": summarize_runtime_health(collect_runtime_health()),
        "knowledge": {"status": knowledge_status(), "hits": search_knowledge(command, limit=5)},
    }


def rewrite_command(command: str) -> dict[str, Any]:
    intent = classify_intent(command)
    rewritten = intent.canonical_command
    if intent.intent == "music" and "spotify" not in rewritten.lower():
        rewritten = f"play {intent.entities.get('query', '').strip()} on Spotify".strip()
    if intent.intent == "vision" and "camera" not in rewritten.lower():
        rewritten = "open camera and describe what you see"
    return {
        "original": command,
        "normalized": normalize_command(command),
        "rewritten": rewritten,
        "intent": intent.as_dict(),
    }


def build_task_plan(command: str) -> dict[str, Any]:
    analysis = analyze_command(command, include_memory=False)
    intent = analysis["intent"]
    route = intent["route"]
    canonical = intent["canonical_command"] or normalize_command(command)
    steps: list[dict[str, Any]] = []

    steps.append({"step": 1, "name": "understand_intent", "action": "classify_intent", "detail": intent})
    if route == "action":
        steps.append({"step": 2, "name": "execute_action", "action": canonical, "detail": "Run direct dashboard/device action."})
        steps.append({"step": 3, "name": "verify_result", "action": "status_check", "detail": "Confirm action result and report back."})
    elif route == "tool":
        top = (analysis.get("tool_recommendations") or [{}])[0]
        steps.append({"step": 2, "name": "select_tool", "action": top.get("name", "tool_intelligence"), "detail": top})
        steps.append({"step": 3, "name": "execute_tool", "action": canonical, "detail": "Run selected safe tool."})
    elif route == "brain":
        steps.append({"step": 2, "name": "retrieve_context", "action": "semantic_memory_search", "detail": "Use relevant memory and runtime context."})
        steps.append({"step": 3, "name": "answer", "action": "brain_think", "detail": canonical})
    else:
        steps.append({"step": 2, "name": "route", "action": route, "detail": canonical})

    return {"version": "10.7", "command": command, "steps": steps, "status": "planned"}


def suggest_next_actions(command: str = "", limit: int = 6) -> list[dict[str, Any]]:
    runtime = summarize_runtime_health(collect_runtime_health())
    suggestions: list[dict[str, Any]] = []
    if command:
        analysis = analyze_command(command, include_memory=False)
        intent = analysis["intent"]
        suggestions.append({"title": "Run rewritten command", "command": intent["canonical_command"], "reason": f"Detected {intent['intent']} intent with {intent['confidence']} confidence."})
        for rec in analysis.get("tool_recommendations", [])[:3]:
            suggestions.append({"title": f"Use {rec.get('name')}", "command": command, "reason": rec.get("description", "Recommended tool")})
    if runtime.get("voice_ready"):
        suggestions.append({"title": "Test voice loop", "command": "voice status", "reason": "Voice dependencies are ready."})
    if runtime.get("vision_ready"):
        suggestions.append({"title": "Inspect camera", "command": "open camera and describe what you see", "reason": "Vision dependencies are ready."})
    suggestions.extend([
        {"title": "Show intelligence status", "command": "intelligence status", "reason": "Review the V10.7 command intelligence layer."},
        {"title": "Search memory", "command": "search memory Jarvis", "reason": "Check what Jarvis remembers."},
        {"title": "Open tools", "command": "tool intelligence status", "reason": "See available utility and skill tools."},
    ])
    seen = set()
    unique = []
    for item in suggestions:
        key = item.get("command")
        if key not in seen and item.get("command"):
            seen.add(key)
            unique.append(item)
    return unique[:limit]


def intelligence_status() -> dict[str, Any]:
    registry = registry_summary()
    return {
        "version": "10.7",
        "engine": "Jarvis intent intelligence and command reasoning layer",
        "features": [
            "intent classification",
            "typo/command repair",
            "direct local answers",
            "memory-aware analysis",
            "tool recommendations",
            "model routing context",
            "guardrail checks",
            "next-action suggestions",
        ],
        "skill_registry": {"skill_count": registry.get("skill_count"), "function_count": registry.get("function_count")},
        "tool_intelligence": tool_intelligence_status(),
        "guardrails": guardrail_summary(),
        "runtime": summarize_runtime_health(collect_runtime_health()),
        "knowledge": {"status": knowledge_status()},
    }


def format_analysis(analysis: dict[str, Any]) -> str:
    intent = analysis.get("intent", {})
    recs = analysis.get("tool_recommendations", [])[:3]
    memory_hits = analysis.get("memory_hits", [])[:3]
    parts = [
        f"Intent: {intent.get('intent')} ({intent.get('confidence')}) via {intent.get('route')}",
        f"Canonical: {intent.get('canonical_command')}",
        f"Reason: {intent.get('reason')}",
    ]
    if recs:
        parts.append("Tools: " + ", ".join(r.get("name", "") for r in recs))
    if memory_hits:
        parts.append("Memory: " + " | ".join(str(m.get("text", ""))[:100] for m in memory_hits))
    return " | ".join(parts)


def smart_offline_answer(command: str) -> str:
    direct = direct_answer(command)
    if direct:
        return direct
    analysis = analyze_command(command, include_memory=True)
    intent = analysis["intent"]
    if intent["route"] == "action":
        return f"I understand this as an action request: {intent['canonical_command']}. I can execute it from the dashboard command route."
    if intent["route"] == "tool" and analysis.get("tool_recommendations"):
        top = analysis["tool_recommendations"][0]
        return f"I would use {top.get('name')} for this. Canonical command: {intent['canonical_command']}."
    memories = analysis.get("memory_hits") or []
    if memories:
        return "I found related memory: " + " | ".join(m.get("text", "") for m in memories[:3])
    return "I understand the request, but I need either a matching tool/action or cloud reasoning for a richer answer. Try asking for a specific action, tool, memory search, or workflow plan."
