from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import Any, Callable

from security_guardrails import evaluate_command, guardrail_summary
from skill_registry import registry_summary, search_skills
from jarvis.intelligence.model_router import choose_model
from workflow_engine import build_workflow, format_workflow, workflow_status
from skills.calculation_tools import calculation_parse_and_run, safe_calculate
from skills.utility_tools import (
    utility_system_info,
    utility_battery_status,
    utility_local_ip,
    utility_generate_password,
    utility_hash_text,
    utility_uuid,
    utility_coin_flip,
    utility_dice_roll,
    utility_random_number,
    utility_now,
    utility_open_website,
    utility_search_web,
    utility_open_path,
)
from skills.file_tools import file_list_folder, file_find, file_summary, file_make_folder, file_write_text, file_organize_preview
from skills.web_info import web_open, web_search, web_wikipedia_summary
from skills.fun_tools import fun_random_fact, fun_random_joke, fun_random_quote, fun_motivate
from skills.knowledge_tools import knowledge_answer, knowledge_search, knowledge_summary


@dataclass
class ToolCandidate:
    name: str
    category: str
    description: str
    score: float
    keywords: list[str]
    safe: bool = True

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ToolSpec:
    name: str
    category: str
    description: str
    keywords: list[str]
    runner: Callable[[str], Any]
    safe: bool = True



def _lower(command: str) -> str:
    return str(command or "").lower().strip()


def _strip_prefix(command: str) -> str:
    text = str(command or "").strip()
    text = re.sub(r"^[\s,]*(jarvis|hey jarvis|ok jarvis)[:,\s]+", "", text, flags=re.I)
    text = re.sub(r"^[\s,]*(please|pls|can you|could you|would you|will you)\s+", "", text, flags=re.I)
    return text.strip()


def _score(text: str, keywords: list[str]) -> float:
    if not text:
        return 0.0
    hits = 0
    for kw in keywords:
        if kw.lower() in text:
            hits += 1
    if hits == 0:
        return 0.0
    return min(1.0, 0.25 + hits / max(3, len(keywords)))


def _arg_after(command: str, prefixes: list[str]) -> str:
    text = _strip_prefix(command)
    for prefix in prefixes:
        if text.lower().startswith(prefix.lower()):
            return text[len(prefix):].strip(" .!?")
    return text.strip(" .!?")


def _looks_like_general_question(command: str) -> bool:
    text = _strip_prefix(command).lower().strip()
    if not text:
        return False
    starts = (
        "who is ", "who was ", "who are ",
        "what is ", "what are ", "what was ",
        "why ", "how ", "when ", "where ",
        "tell me about ", "explain ", "compare ", "summarize ",
    )
    return text.endswith("?") or text.startswith(starts)


def _looks_like_translation_request(command: str) -> bool:
    text = _strip_prefix(command).lower().strip()
    if not text:
        return False
    if text.startswith(("translate ", "how do you say ", "what is the translation of ")):
        return True
    language_targets = (
        " to russian", " in russian", " to spanish", " in spanish", " to french", " in french",
        " to german", " in german", " to turkish", " in turkish", " to azerbaijani", " in azerbaijani",
        " to arabic", " in arabic", " to chinese", " in chinese", " to japanese", " in japanese",
        " to italian", " in italian", " to portuguese", " in portuguese",
    )
    return "translation" in text or any(target in text for target in language_targets)


def _looks_like_math_question(command: str) -> bool:
    text = _strip_prefix(command).lower().strip()
    if _looks_like_translation_request(command):
        return False
    if any(token in text for token in ("calculate", "calc ", "convert ")):
        return True
    return bool(re.search(r"\bwhat\s+is\s+[-+*/().,%\d\s]+$", text))


def _is_explicit_external_lookup(command: str) -> bool:
    text = _strip_prefix(command).lower()
    return any(token in text for token in ("wikipedia", "wiki ", "search web", "web search", "google ", "search for "))



def _run_calculation(command: str) -> str:
    return calculation_parse_and_run(command) or safe_calculate(command)


def _run_password(command: str) -> str:
    m = re.search(r"(\d+)", command)
    length = int(m.group(1)) if m else 20
    return utility_generate_password(length)


def _run_hash(command: str) -> str:
    text = _arg_after(command, ["hash ", "sha256 ", "hash text "])
    alg = "sha256"
    for candidate in ("md5", "sha1", "sha224", "sha256", "sha384", "sha512"):
        if candidate in command.lower():
            alg = candidate
            text = re.sub(candidate, "", text, flags=re.I).strip()
            break
    return utility_hash_text(text, alg)


def _run_open_site(command: str) -> str:
    target = _arg_after(command, ["open website ", "open site ", "visit ", "open "])
    return utility_open_website(target)


def _run_search(command: str) -> str:
    query = _arg_after(command, ["search web for ", "google ", "search for ", "web search ", "search "])
    return utility_search_web(query)


def _run_wiki(command: str) -> str:
    topic = _arg_after(command, ["wiki ", "wikipedia ", "summarize wikipedia ", "what is ", "who is "])
    return web_wikipedia_summary(topic)


def _run_open_path(command: str) -> str:
    path = _arg_after(command, ["open path ", "open folder ", "open file "])
    return utility_open_path(path)


def _run_file_list(command: str) -> str:
    path = _arg_after(command, ["list folder ", "show folder ", "list files in ", "show files in "])
    return file_list_folder(path or ".")


def _run_file_find(command: str) -> str:
    query = _arg_after(command, ["find file ", "search file ", "find files named "])
    return file_find(query, ".")


def _run_file_summary(command: str) -> Any:
    path = _arg_after(command, ["file summary ", "folder summary ", "inspect file ", "inspect folder "])
    return file_summary(path)


def _run_make_folder(command: str) -> str:
    path = _arg_after(command, ["make folder ", "create folder ", "mkdir "])
    return file_make_folder(path)


def _run_write_note(command: str) -> str:
    text = _arg_after(command, ["write note ", "append note ", "save note "])
    return file_write_text("data/operator_notes.txt", text, append=True)


def _run_organize_preview(command: str) -> Any:
    path = _arg_after(command, ["organize preview ", "preview organize folder ", "organize folder preview ", "organize files in "])
    return file_organize_preview(path or ".")


def _run_dice(command: str) -> str:
    m = re.search(r"(\d+)d(\d+)", command.lower())
    if m:
        return utility_dice_roll(int(m.group(2)), int(m.group(1)))
    m2 = re.search(r"(\d+)", command)
    return utility_dice_roll(int(m2.group(1)) if m2 else 6, 1)


def _run_random_number(command: str) -> str:
    nums = [int(x) for x in re.findall(r"-?\d+", command)]
    if len(nums) >= 2:
        return utility_random_number(nums[0], nums[1])
    return utility_random_number(1, nums[0] if nums else 100)




def _run_knowledge_answer(command: str) -> str:
    query = _arg_after(command, [
        "answer knowledge ", "knowledge answer ", "ask knowledge ", "local answer ",
        "explain ", "what is ", "who is ", "how do i ", "how to ", "why ", "what ", "tell me about "
    ])
    return knowledge_answer(query or command)


def _run_knowledge_search(command: str) -> str:
    query = _arg_after(command, ["search knowledge ", "knowledge search ", "search local knowledge ", "find knowledge "])
    return knowledge_search(query or command)

def _run_workflow(command: str) -> str:
    target = _arg_after(command, ["build workflow for ", "plan workflow for ", "workflow "])
    return format_workflow(build_workflow(target or command))


TOOL_SPECS: list[ToolSpec] = [
    ToolSpec("calculation.solve", "calculation", "Safe calculator and arithmetic expression evaluator.", ["calculate", "calc", "+", "-", "*", "/"], _run_calculation),
    ToolSpec("calculation.convert", "calculation", "Unit conversion for temperature, length, mass, speed, and BMI.", ["convert", " to ", "celsius", "fahrenheit", "kg", "cm", "miles", "feet", "mph", "bmi"], _run_calculation),
    ToolSpec("utility.system_info", "system", "Read OS/Python/platform information.", ["system info", "computer info", "machine info", "os info"], lambda c: utility_system_info()),
    ToolSpec("utility.battery", "system", "Read battery status when supported.", ["battery", "power level", "charging"], lambda c: utility_battery_status()),
    ToolSpec("utility.local_ip", "network", "Show hostname and local IP address.", ["local ip", "ip address", "hostname", "network info"], lambda c: utility_local_ip()),
    ToolSpec("utility.password", "utility", "Generate a secure random password.", ["password", "generate password", "random password"], _run_password),
    ToolSpec("utility.hash", "utility", "Hash text with SHA/MD5 algorithms.", ["hash", "sha256", "sha512", "md5"], _run_hash),
    ToolSpec("utility.uuid", "utility", "Generate a UUID.", ["uuid", "guid", "unique id"], lambda c: utility_uuid()),
    ToolSpec("utility.now", "utility", "Show local date and time.", ["date", "time", "today", "clock"], lambda c: utility_now()),
    ToolSpec("web.open", "web", "Open a website in the browser.", ["open website", "open site", "visit", "open google", "open youtube"], _run_open_site),
    ToolSpec("web.search", "web", "Open a browser web search.", ["search web", "google", "search for", "web search"], _run_search),
    ToolSpec("web.wikipedia", "web", "Fetch a Wikipedia summary when internet is available. Explicit wiki/wikipedia requests only.", ["wikipedia", "wiki"], _run_wiki),
    ToolSpec("file.list", "file", "List files in a folder.", ["list folder", "show folder", "list files", "show files"], _run_file_list),
    ToolSpec("file.find", "file", "Find files by name under the project folder.", ["find file", "search file", "find files"], _run_file_find),
    ToolSpec("file.summary", "file", "Summarize one file or folder.", ["file summary", "folder summary", "inspect file", "inspect folder"], _run_file_summary),
    ToolSpec("file.mkdir", "file", "Create a folder in an allowed workspace.", ["make folder", "create folder", "mkdir"], _run_make_folder),
    ToolSpec("file.write_note", "file", "Append an operator note into data/operator_notes.txt.", ["write note", "append note", "save note"], _run_write_note),
    ToolSpec("file.organize_preview", "file", "Preview file organization by extension without moving files.", ["organize preview", "preview organize", "organize files"], _run_organize_preview),
    ToolSpec("fun.fact", "fun", "Return a local random tech fact.", ["random fact", "fact", "tell me a fact"], lambda c: fun_random_fact()),
    ToolSpec("fun.joke", "fun", "Return a local random joke.", ["joke", "tell me a joke", "make me laugh"], lambda c: fun_random_joke()),
    ToolSpec("fun.quote", "fun", "Return a local quote.", ["quote", "motivate", "motivation"], lambda c: fun_random_quote()),
    ToolSpec("fun.coin", "fun", "Flip a coin.", ["coin flip", "flip coin", "heads or tails"], lambda c: utility_coin_flip()),
    ToolSpec("fun.dice", "fun", "Roll dice, including NdS format.", ["roll dice", "dice", "d6", "d20"], _run_dice),
    ToolSpec("fun.random_number", "fun", "Pick a random number.", ["random number", "pick a number"], _run_random_number),
    ToolSpec("knowledge.answer", "knowledge", "Answer from the V10.7 local knowledge pack.", ["what is", "who is", "how do", "explain", "tell me about", "knowledge answer", "local answer"], _run_knowledge_answer),
    ToolSpec("knowledge.search", "knowledge", "Search the V10.7 local knowledge pack.", ["search knowledge", "knowledge search", "find knowledge", "local knowledge"], _run_knowledge_search),
    ToolSpec("knowledge.status", "knowledge", "Show local knowledge pack status.", ["knowledge status", "knowledge summary", "knowledge categories"], lambda c: knowledge_summary()),
    ToolSpec("workflow.plan", "workflow", "Build an executable-looking workflow from a command.", ["workflow", "build workflow", "plan workflow", "execution plan"], _run_workflow),
]


def catalog() -> list[dict[str, Any]]:
    return [{"name": spec.name, "category": spec.category, "description": spec.description, "keywords": spec.keywords, "safe": spec.safe} for spec in TOOL_SPECS]


def recommend_tools(command: str, limit: int = 5) -> list[dict[str, Any]]:
    text = _lower(command)
    candidates: list[ToolCandidate] = []
    for spec in TOOL_SPECS:
        score = _score(text, spec.keywords)
        if score > 0:
            candidates.append(ToolCandidate(spec.name, spec.category, spec.description, score, spec.keywords, spec.safe))
    candidates.sort(key=lambda c: c.score, reverse=True)
    return [c.as_dict() for c in candidates[:limit]]


def search_tools(query: str, limit: int = 20) -> dict[str, Any]:
    query = str(query or "").strip().lower()
    local = [item for item in catalog() if not query or query in item["name"].lower() or query in item["description"].lower() or any(query in kw.lower() for kw in item["keywords"])]
    skills = search_skills(query, limit=limit) if query else registry_summary().get("skills", [])[:limit]
    return {"query": query, "v10_5_tools": local[:limit], "skill_registry_matches": skills[:limit]}


def tool_intelligence_status() -> dict[str, Any]:
    registry = registry_summary()
    categories: dict[str, int] = {}
    for spec in TOOL_SPECS:
        categories[spec.category] = categories.get(spec.category, 0) + 1
    return {
        "version": "10.7",
        "tool_intelligence_tools": len(TOOL_SPECS),
        "categories": categories,
        "skill_registry": {"skill_count": registry.get("skill_count"), "function_count": registry.get("function_count")},
        "guardrails": guardrail_summary(),
        "model_router": choose_model("tool intelligence status"),
        "workflow_engine": workflow_status(),
    }


def execute_best_tool(command: str, threshold: float = 0.25) -> dict[str, Any]:
    guard = evaluate_command(command)
    if not guard.allowed:
        return {"ok": False, "matched": False, "blocked": True, "guardrail": guard.as_dict(), "message": guard.reason}

    # General knowledge questions should be answered by agent_brain/OpenAI/local knowledge,
    # not by blindly opening Wikipedia or browser search. Keep tools for explicit tool
    # requests, explicit web lookup, and obvious calculations/conversions.
    if _looks_like_translation_request(command):
        return {
            "ok": False,
            "matched": False,
            "blocked": False,
            "message": "Translation requests should use the Jarvis brain/OpenAI path, not calculation or unit-conversion tools.",
            "route_hint": "brain",
        }

    if _looks_like_general_question(command) and not _looks_like_math_question(command) and not _is_explicit_external_lookup(command):
        return {
            "ok": False,
            "matched": False,
            "blocked": False,
            "message": "General question should use the Jarvis brain/OpenAI path, not utility/web tools.",
            "route_hint": "brain",
        }

    recs = recommend_tools(command, limit=3)
    if not recs or recs[0]["score"] < threshold:
        return {"ok": False, "matched": False, "blocked": False, "recommendations": recs, "message": "No confident V10.7 tool match."}
    name = recs[0]["name"]
    spec = next((item for item in TOOL_SPECS if item.name == name), None)
    if not spec:
        return {"ok": False, "matched": False, "message": "Selected tool is not registered."}
    try:
        result = spec.runner(command)
        return {"ok": True, "matched": True, "tool": name, "category": spec.category, "score": recs[0]["score"], "result": result, "recommendations": recs}
    except Exception as exc:
        return {"ok": False, "matched": True, "tool": name, "error": str(exc), "recommendations": recs}


def format_tool_result(result: dict[str, Any]) -> str:
    if not result.get("ok"):
        return result.get("message") or result.get("error") or "Tool execution failed."
    value = result.get("result")
    if isinstance(value, (dict, list)):
        import json
        value_text = json.dumps(value, indent=2, default=str)
    else:
        value_text = str(value)
    return f"{result.get('tool')} -> {value_text}"


def run_tool_intelligence(command: str) -> str:
    return format_tool_result(execute_best_tool(command))
