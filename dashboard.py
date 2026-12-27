# Validate CLI startup before importing modules that capture configuration.
if __name__ == "__main__":
    from dashboard_startup import bootstrap_dashboard
    bootstrap_dashboard()

import argparse
from jarvis.runtime.release_info import release_info
from jarvis.auth.login_gate import LoginGate, LoginBusy
from jarvis.auth.auth_session_store import SessionCapacity
import sqlite3
login_gate = LoginGate()
import json
import os
import platform
import re
import time
import urllib.parse
import webbrowser
from queue import Queue, Empty
from threading import Thread, Event
from datetime import datetime
from flask import Flask, jsonify, request, render_template, redirect, has_request_context, Response

from state import load_state, set_mode, set_active_project
from memory import load_memory, list_tasks
from jarvis.memory.object_location_memory import answer_object_location
from personal_intelligence import operator_scope, personal_command, scope_active, usage_report, validate_conversation, conversations, create_conversation, conversation_turns, manage_conversation, personal_facts, personal_fact_history, personal_forget, personal_review
from autonomy import start_autonomy, stop_autonomy, autonomy_status, get_autonomy_events
from hardware import (
    connect_hardware,
    disconnect_hardware,
    servo_move,
    led_set,
    hardware_status,
)
from events import read_events, clear_events, emit_event, replay_timeline
from devices import (
    door_unlock,
    door_lock,
    lights_on,
    lights_off,
    observer_focus,
    observer_idle,
    observer_blink,
)
from skills.room_map import room_map_summary
from skills.security import (
    security_enable,
    security_disable,
    security_get_status,
    security_clear_alerts,
    security_mode_summary,
)
from skills.occupancy import (
    occupancy_update,
    occupancy_status,
    occupancy_is_room_occupied,
    occupancy_notes,
    occupancy_summary,
)
from skills.behavior import (
    behavior_run,
    behavior_get_status,
    behavior_run_idle,
    behavior_run_focus,
    behavior_run_alert,
    behavior_run_scan,
)
from skills.routines import (
    routines_status,
    routines_enable,
    routines_disable,
    routines_run_now,
    routines_active_now,
)
from skills.policy import (
    policy_status,
    policy_enable,
    policy_disable,
    policy_check,
)
from skills.explanations import (
    explain_last_action,
    explain_last_blocked_action,
    explain_action,
    show_audit_log,
    clear_audit,
)
from skills.recovery import (
    recovery_status,
    recovery_enable,
    recovery_disable,
    recovery_recent,
)
from skills.identity import (
    identity_list,
    identity_add,
    identity_activate,
    identity_deactivate,
    identity_check_permission,
)
from skills.session_presence import (
    session_start,
    session_touch,
    session_end,
    session_set_active,
    session_active_user,
    session_last_operator,
    session_present_users,
    session_status,
)
from skills.preferences import (
    preferences_list,
    preferences_show,
    preferences_set,
    preferences_active,
    preferences_apply_for_active_user,
)
from skills.habits import (
    habits_status,
    habits_enable,
    habits_disable,
    habits_enable_auto_apply,
    habits_disable_auto_apply,
    habits_show_all,
    habits_show_user,
    habits_show_active,
    habits_promote_user,
)
from skills.context_adaptation import (
    context_adaptation_status,
    context_adaptation_enable,
    context_adaptation_disable,
    context_adaptation_enable_auto_apply,
    context_adaptation_disable_auto_apply,
    context_adaptation_show_all,
    context_adaptation_show_active,
    context_adaptation_show_user,
    context_adaptation_promote_user,
)
from skills.decision_fusion import (
    fusion_status,
    fusion_show_full,
    fusion_show_mode,
    fusion_show_lighting,
    fusion_show_observer,
)
from skills.action_graph import (
    graph_build,
    graph_show,
    graph_execute,
    graph_last_execution,
    graph_build_and_execute,
)
from device_policy import policy_summary
from recovery_engine import recovery_summary
from identity_manager import list_identities, get_identity_role
from session_manager import session_summary, get_present_users, get_active_user
from preferences import list_preferences, get_active_user_preferences
from habit_learning import list_habits, get_active_user_learned_preferences
from context_adaptation import list_context_adaptation
from jarvis.intelligence.decision_fusion import build_fused_decision
from action_graph import build_execution_graph_from_fusion
from runtime_health import collect_runtime_health, summarize_runtime_health
from monitor_overview import build_monitor_overview
from job_queue import list_jobs, get_job, job_summary, JobHistoryUnavailable, NOTICE as JOB_QUEUE_NOTICE
from camera_registry import list_cameras
from operator_controls import authorize_action, operator_capabilities, current_operator, capabilities_for_role
from approval_manager import list_approvals, request_approval, approve_request, reject_request, approval_summary
from websocket_support import Sock, sock_is_available
from camera_capture import capture_snapshot
from operator_auth import login_operator, logout_operator, get_session, list_operator_accounts, session_summary as auth_session_summary
from jarvis.intelligence.agent_brain import brain_status, think
from jarvis.memory.semantic_memory import remember_fact, search_memory, semantic_memory_summary, recent_memory
from skill_registry import registry_summary
from router import route_command_to_text
from jarvis.intelligence.tool_intelligence import (
    tool_intelligence_status,
    recommend_tools,
    search_tools,
    execute_best_tool,
    format_tool_result,
    catalog as tool_intelligence_catalog,
)
from jarvis.intelligence.model_router import model_router_status, choose_model
from workflow_engine import build_workflow, workflow_status, format_workflow
from security_guardrails import guardrail_summary, evaluate_command
from jarvis.intelligence.intelligence_engine import (
    analyze_command,
    build_task_plan as build_intelligence_task_plan,
    direct_answer as intelligence_direct_answer,
    format_analysis as format_intelligence_analysis,
    intelligence_status,
    rewrite_command,
    suggest_next_actions,
)
from jarvis.memory.knowledge_engine import answer_question, search_knowledge, knowledge_status, format_knowledge_hits, add_local_knowledge
from skills.system_control import (
    system_open_camera,
    system_close_camera,
    system_camera_status,
    system_take_screenshot,
    system_describe_screen,
    system_describe_camera,
    system_ask_camera,
)
from spotify_control import (
    spotify_auth_url,
    handle_spotify_callback,
    spotify_status,
    spotify_devices,
    play_spotify_query,
    spotify_control,
    spotify_volume,
    clear_spotify_tokens,
)

try:
    from voice import listen as voice_listen, speak as voice_speak, voice_status as base_voice_status
except Exception:
    voice_listen = None
    voice_speak = None
    base_voice_status = None


app = Flask(__name__)
sock = None  # Disabled pending authenticated WebSocket redesign.
from jarvis.web.dashboard_boundary import install_boundary
install_boundary(app, get_session)


def _body() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _query(name: str, default: str = "") -> str:
    return str(request.args.get(name, default)).strip()


def _body_value(name: str, default=None):
    return _body().get(name, default)



def _dashboard_voice_status() -> dict:
    """Return a dashboard-friendly voice status payload."""
    status = {
        "tts_available": False,
        "stt_available": False,
        "microphones": [],
        "microphone_count": 0,
        "ready": False,
        "engine_error": None,
        "note": None,
    }
    try:
        if base_voice_status is not None:
            raw = base_voice_status()
            if isinstance(raw, dict):
                status.update(raw)
    except Exception as exc:
        status["engine_error"] = str(exc)

    try:
        import speech_recognition as sr
        microphones = sr.Microphone.list_microphone_names()
        status["microphones"] = microphones
        status["microphone_count"] = len(microphones)
    except Exception as exc:
        status["microphone_error"] = str(exc)
        if "PyAudio" in str(exc):
            status["note"] = "PyAudio is required for microphone capture. Install PyAudio inside the Jarvis virtual environment."

    status["ready"] = bool(status.get("stt_available") and voice_listen is not None)
    return status


def _run_dashboard_command(command: str, *, source: str = "dashboard") -> dict:
    """Shared command path for typed and voice dashboard commands.

    Important routing rule: general questions should use the Jarvis brain/OpenAI path
    before web/Wikipedia tools. Tools are for explicit utility actions such as
    calculate, open website, search web, list files, and so on.
    """
    local_memory = answer_object_location(command)
    if local_memory is not None:
        return {"command": command, "result": local_memory, "route": "local_object_memory", "intelligence": {"intent": "object_location_memory"}}

    analysis = analyze_command(command, include_memory=False)
    _emit_dashboard_event("command.run", {"command": command, "source": source, "intelligence": analysis.get("intent")})

    direct = _direct_dashboard_answer(command)
    if direct:
        _emit_dashboard_event("command.direct_answer", {"command": command, "source": source, "result": direct})
        return {"command": command, "result": direct, "route": "dashboard_direct", "intelligence": analysis.get("intent")}

    action_result = _device_action_answer(command)
    if action_result:
        _emit_dashboard_event("command.action_executed", {"command": command, "source": source, "result": str(action_result)})
        return {"command": command, "result": action_result, "route": "dashboard_action", "intelligence": analysis.get("intent")}

    if _should_use_brain_before_tools(command, analysis):
        brain_result = think(command)
        _emit_dashboard_event(
            "command.brain_answer",
            {"command": command, "source": source, "result": str(brain_result), "reason": "general_question_before_tools"},
        )
        return {"command": command, "result": brain_result, "route": "brain_question", "intelligence": analysis.get("intent")}

    tool_result = execute_best_tool(command)
    if tool_result.get("ok"):
        formatted = format_tool_result(tool_result)
        if _tool_result_needs_brain_fallback(command, formatted):
            brain_result = think(command)
            _emit_dashboard_event(
                "command.tool_to_brain_fallback",
                {"command": command, "source": source, "tool_result": formatted, "result": str(brain_result)},
            )
            return {"command": command, "result": brain_result, "route": "brain_after_tool_failure", "tool": tool_result, "intelligence": analysis.get("intent")}
        _emit_dashboard_event("command.tool_intelligence", {"command": command, "source": source, "result": formatted})
        return {"command": command, "result": formatted, "route": "tool_intelligence", "tool": tool_result, "intelligence": analysis.get("intent")}

    route_name, result = _try_router(command)
    if route_name != "router_unmatched":
        if _tool_result_needs_brain_fallback(command, str(result)):
            brain_result = think(command)
            _emit_dashboard_event(
                "command.router_to_brain_fallback",
                {"command": command, "source": source, "router_result": str(result), "result": str(brain_result)},
            )
            return {"command": command, "result": brain_result, "route": "brain_after_router_tool_failure", "intelligence": analysis.get("intent")}
        return {"command": command, "result": result, "route": route_name, "intelligence": analysis.get("intent")}

    brain_result = think(command)
    _emit_dashboard_event(
        "command.brain_fallback",
        {"command": command, "source": source, "router_result": str(result), "result": str(brain_result)},
    )
    return {"command": command, "result": brain_result, "route": "brain_fallback", "intelligence": analysis.get("intent")}


def _verified_personal_session():
    # Never accept an operator name from the JSON body or active-user heuristic.
    token = request.headers.get("X-Operator-Token", "").strip() if has_request_context() else ""
    if not token:
        return None
    session = get_session(token)
    if not session or not session.get("name"):
        raise PermissionError("Operator session expired. Sign in again.")
    return session


def _run_personal_dashboard_command(command: str, *, source: str = "dashboard") -> dict:
    try:
        session = _verified_personal_session()
        conversation = validate_conversation(session, request.headers.get("X-Conversation-ID", "main") if has_request_context() else "main")
    except PermissionError:
        return {"command": command, "result": "Operator session expired. Sign in again; no command was executed.", "route": "auth_required"}
    from tool_orchestration import dispatch_workflow
    workflow = dispatch_workflow(command, authenticated=bool(session and session.get("name")))
    if workflow is not None:
        return {"command": command, **workflow}
    with operator_scope(session, conversation):
        result = personal_command(command)
        if result is not None:
            return {"command": command, "result": result, "route": "personal_intelligence", "intelligence": "local_personal"}
        return _run_dashboard_command(command, source=source)


def _looks_like_general_question(command: str) -> bool:
    text = _strip_assistant_prefixes(command).strip().lower()
    if not text:
        return False
    question_starts = (
        "who is ", "who was ", "who are ",
        "what is ", "what are ", "what was ",
        "why ", "how ", "when ", "where ",
        "tell me about ", "explain ", "compare ", "summarize ",
    )
    return text.endswith("?") or text.startswith(question_starts)


def _looks_like_translation_request(command: str) -> bool:
    text = _strip_assistant_prefixes(command).lower().strip()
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
    text = _strip_assistant_prefixes(command).lower()
    if _looks_like_translation_request(command):
        return False
    if any(token in text for token in ("calculate", "calc ", "convert ", "percent", "percentage")):
        return True
    return bool(re.search(r"\bwhat\s+is\s+[-+*/().,%\d\s]+$", text))


def _is_explicit_tool_or_web_request(command: str) -> bool:
    text = _strip_assistant_prefixes(command).lower()
    explicit_tokens = (
        "search web", "web search", "google ", "open website", "open site", "visit ",
        "wikipedia", "wiki ", "open folder", "open file", "open path",
        "list files", "list folder", "find file", "file summary", "folder summary",
        "generate password", "random password", "hash ", "sha256", "md5",
        "roll dice", "roll d", "coin flip", "random number", "uuid",
        "random fact", "tell me a joke", "random joke", "quote", "motivate",
    )
    return any(token in text for token in explicit_tokens) or _looks_like_math_question(command)


def _should_use_brain_before_tools(command: str, analysis: dict | None = None) -> bool:
    intent = (analysis or {}).get("intent") or {}
    intent_name = str(intent.get("intent", "")).lower()
    route = str(intent.get("route", "")).lower()
    if _looks_like_translation_request(command):
        return True
    if _is_explicit_tool_or_web_request(command):
        return False
    if intent_name in {"question", "knowledge_answer", "capabilities", "general", "translation"} or route == "brain":
        return True
    return _looks_like_general_question(command)


def _tool_result_needs_brain_fallback(command: str, result_text: str) -> bool:
    if not (_looks_like_general_question(command) or _looks_like_translation_request(command)):
        return False
    text = str(result_text or "").lower()
    bad_markers = (
        "wikipedia", "http error 403", "forbidden", "opened web search",
        "could not fetch", "no local knowledge answer found", "no confident",
    )
    return any(marker in text for marker in bad_markers)

def _parse_int(value, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _local_datetime_answer(command: str) -> str | None:
    """Answer time/date questions locally so the dashboard never returns stale dates."""
    text = command.lower().strip()
    now = datetime.now()
    date_text = f"{now.strftime('%A, %B')} {now.day}, {now.year}"
    time_text = now.strftime('%I:%M:%S %p').lstrip('0')

    date_words = ("date", "day", "today")
    time_words = ("time", "clock")

    asks_date = any(word in text for word in date_words)
    asks_time = any(word in text for word in time_words)

    if asks_date and asks_time:
        return f"Today is {date_text}. The local system time is {time_text}."
    if asks_date:
        return f"Today is {date_text}."
    if asks_time:
        return f"The local system time is {time_text}."
    return None


def _direct_dashboard_answer(command: str) -> str | None:
    """Handle small conversational commands before planner/router execution."""
    text = command.lower().strip()
    cleaned = text.strip(" .!?\t\n\r")

    # Operator identity comes only from the verified browser session, never the LLM.
    identity_query = re.sub(r"\s+", " ", cleaned.replace("’", "'"))
    if identity_query in {
        "who am i", "what is my name", "what's my name", "do you know who i am",
        "who is logged in", "who is the current operator", "who am i jarvis",
        "jarvis, who am i", "jarvis who am i", "ask jarvis who am i",
    }:
        try:
            token = request.headers.get("X-Operator-Token", "").strip() if has_request_context() else ""
            session = get_session(token) if token else None
        except Exception:
            return "I could not verify your operator session. Please sign in again."
        if not session or not session.get("name"):
            return "No authenticated operator is signed in. Use Operator Login to identify yourself."
        name = session["name"]
        role = session.get("role") or "unknown"
        return f"You are signed in as {name} (role: {role})."

    smart_direct = intelligence_direct_answer(command)
    if smart_direct:
        return smart_direct

    date_answer = _local_datetime_answer(command)
    if date_answer:
        return date_answer

    greetings = {
        "hi",
        "hello",
        "hey",
        "yo",
        "jarvis",
        "hello jarvis",
        "hey jarvis",
        "hi jarvis",
        "good morning",
        "good afternoon",
        "good evening",
    }
    if cleaned in greetings:
        return (
            "Hello. Jarvis dashboard control is online. "
            "You can ask questions, search memory, open the Tools page, check Security, "
            "or run commands such as skill registry, brain status, security status, and run routines."
        )

    if cleaned in {"thanks", "thank you", "ok", "okay"}:
        return "Acknowledged."

    if cleaned in {"help", "commands", "what can i type"}:
        return (
            "Try: brain status, skill registry, security status, show memory, "
            "search memory Jarvis, run routines, what time is it, or ask jarvis what can you do right now?"
        )

    return None




def _strip_assistant_prefixes(command: str) -> str:
    """Turn polite natural requests into executable router/action text."""
    text = command.strip()
    text = re.sub(r"^[\s,]*(jarvis|hey jarvis|ok jarvis)[:,\s]+", "", text, flags=re.I)
    text = re.sub(r"^[\s,]*(please|pls)\s+", "", text, flags=re.I)
    text = re.sub(r"^[\s,]*(can you|could you|would you|will you)\s+", "", text, flags=re.I)
    text = re.sub(r"\s+(please|for me)\s*$", "", text, flags=re.I)
    return text.strip()


def _clean_music_query(text: str) -> str:
    query = _strip_assistant_prefixes(text)
    query = re.sub(r"^(play|listen to|search spotify for|search for|find|open)\s+", "", query, flags=re.I).strip()
    query = re.sub(r"\s+(on|in|with)\s+spotify\b", "", query, flags=re.I).strip()
    query = re.sub(r"\b(music|song|track|playlist)\b", "", query, flags=re.I).strip()
    query = re.sub(r"\s+", " ", query).strip(" .!?\t\n\r")
    return query


def _open_url_safely(url: str) -> bool:
    try:
        return bool(webbrowser.open(url))
    except Exception:
        return False


def _spotify_action_answer(command: str) -> str | None:
    """Run Spotify actions through the direct Spotify API when connected."""
    text = command.lower().strip()
    normalized = _strip_assistant_prefixes(command).lower()
    music_intent = any(token in text for token in (
        "spotify",
        "play music",
        "listen to",
        "play song",
        "play track",
        "pause music",
        "resume music",
        "next song",
        "previous song",
        "skip song",
    ))
    if not music_intent:
        return None

    if any(token in normalized for token in ("pause music", "pause spotify", "stop music", "stop spotify")):
        result = spotify_control("pause")
        return result.get("message") or json.dumps(result)
    if any(token in normalized for token in ("resume music", "resume spotify", "continue music")):
        result = spotify_control("resume")
        return result.get("message") or json.dumps(result)
    if any(token in normalized for token in ("next song", "skip song", "next track", "spotify next")):
        result = spotify_control("next")
        return result.get("message") or json.dumps(result)
    if any(token in normalized for token in ("previous song", "prev song", "previous track", "spotify previous")):
        result = spotify_control("previous")
        return result.get("message") or json.dumps(result)

    query = _clean_music_query(command)
    if query.lower() in {"spotify", "music", "some music"}:
        query = ""
    result = play_spotify_query(query)
    if result.get("ok"):
        return result.get("message") or "Spotify command completed."
    message = result.get("message") or result.get("error") or "Spotify command failed."
    if result.get("auth_url"):
        return f"{message} Use the LINK button in the music controls, or open: {result['auth_url']}"
    return str(message)



def _camera_is_open_hint() -> bool:
    try:
        return "open" in str(system_camera_status()).lower()
    except Exception:
        return False


def _is_visual_camera_question(command: str) -> bool:
    """Detect follow-up visual questions that should use the camera, not web search."""
    text = _strip_assistant_prefixes(command).lower().strip()
    if not text:
        return False

    # Explicit camera/screen language is handled separately, but still counts here.
    explicit_visual = (
        "camera", "cam", "webcam", "what do you see", "look around", "check around",
        "describe what", "describe me", "look at me", "scan room", "scan around",
    )
    if any(token in text for token in explicit_visual):
        return True

    # Referential follow-ups after a camera description, e.g. "what is he holding?"
    visual_references = (
        "holding", "in his hand", "in her hand", "in my hand", "in their hand",
        "hand", "wearing", "shirt", "clothes", "beard", "hair", "face", "person",
        "man", "woman", "boy", "girl", "behind him", "behind her", "behind me",
        "on the table", "in the room", "object", "thing", "item", "color is it",
        "what color", "who is visible", "who do you see", "what am i", "what is he",
        "what is she", "what is this", "what is that", "what do i have", "do you see",
    )
    question_terms = ("what", "who", "where", "which", "can you tell", "tell me", "describe", "is he", "is she", "am i")
    return any(q in text for q in question_terms) and any(v in text for v in visual_references)


def _answer_camera_question(command: str) -> str:
    """Open/capture camera if needed and answer the operator's visual question."""
    parts: list[str] = []
    if not _camera_is_open_hint():
        try:
            parts.append(str(system_open_camera()))
        except Exception as exc:
            parts.append(f"Camera open failed: {exc}")
    try:
        parts.append(str(system_ask_camera(command)))
    except Exception as exc:
        parts.append(f"Camera vision failed: {exc}")
    return " | ".join(part for part in parts if part)

def _camera_action_answer(command: str) -> str | None:
    text = command.lower().strip()
    normalized = _strip_assistant_prefixes(command).lower()
    asks_camera = any(token in normalized for token in ("camera", "cam", "webcam", "look around", "check around", "what do you see"))
    asks_screen = any(token in normalized for token in ("screen", "desktop", "screenshot"))
    visual_followup = _is_visual_camera_question(command)

    if asks_screen and any(token in normalized for token in ("describe", "what do you see", "look at", "check")):
        try:
            return system_describe_screen()
        except Exception as exc:
            return f"I tried to inspect the screen, but screen vision failed: {exc}"

    if "take screenshot" in normalized or "capture screenshot" in normalized:
        try:
            return system_take_screenshot()
        except Exception as exc:
            return f"I tried to take a screenshot, but it failed: {exc}"

    # IMPORTANT: targeted visual follow-up questions must stay in the vision path.
    # Example: after a camera description, "what is he holding in his hand?" should
    # re-check the camera frame, not route to Wikipedia/web search.
    if visual_followup and not asks_screen:
        return _answer_camera_question(command)

    if not asks_camera:
        return None

    if any(token in normalized for token in ("close camera", "turn off camera", "stop camera")):
        try:
            return system_close_camera()
        except Exception as exc:
            return f"I tried to close the camera, but it failed: {exc}"

    wants_description = any(token in normalized for token in (
        "describe", "what do you see", "check around", "look around", "see around", "scan",
        "tell me", "what is", "what's", "holding", "hand", "wearing", "who is", "person",
    ))
    wants_open = any(token in normalized for token in ("open", "turn on", "start", "enable", "check", "look", "scan"))

    parts: list[str] = []
    if wants_open or wants_description:
        try:
            parts.append(str(system_open_camera()))
        except Exception as exc:
            parts.append(f"Camera open failed: {exc}")

    if wants_description:
        try:
            parts.append(str(system_ask_camera(command)))
        except Exception as exc:
            parts.append(f"Camera description failed: {exc}")

    if not parts:
        try:
            return system_camera_status()
        except Exception as exc:
            return f"Camera status failed: {exc}"

    return " | ".join(part for part in parts if part)

def _device_action_answer(command: str) -> str | None:
    """Handle direct physical/dashboard actions before falling back to chat."""
    normalized = _strip_assistant_prefixes(command).lower()

    camera_result = _camera_action_answer(command)
    if camera_result:
        return camera_result

    spotify_result = _spotify_action_answer(command)
    if spotify_result:
        return spotify_result

    if any(token in normalized for token in ("lights on", "turn on lights", "turn the lights on")):
        return lights_on()
    if any(token in normalized for token in ("lights off", "turn off lights", "turn the lights off")):
        return lights_off()
    if any(token in normalized for token in ("unlock door", "open door")):
        return door_unlock()
    if any(token in normalized for token in ("lock door", "close door")):
        return door_lock()
    if any(token in normalized for token in ("start autonomy", "enable autonomy")):
        return start_autonomy()
    if any(token in normalized for token in ("stop autonomy", "disable autonomy")):
        return stop_autonomy()
    if "run routines" in normalized or "start routines" in normalized or "morning brief" in normalized or "brief me" in normalized:
        return routines_run_now()
    if "arm home" in normalized or "arm security home" in normalized:
        return security_enable("armed_home")
    if "arm away" in normalized or "arm security away" in normalized:
        return security_enable("armed_away")
    if "arm night" in normalized or "arm security night" in normalized:
        return security_enable("armed_night")
    if "disarm" in normalized or "disable security" in normalized:
        return security_disable()
    if "observer focus" in normalized:
        return observer_focus()
    if "observer idle" in normalized:
        return observer_idle()
    if "observer blink" in normalized:
        return observer_blink()
    return None


def _try_router(command: str) -> tuple[str, object]:
    """Run the router on original and normalized text before brain fallback."""
    result = route_command_to_text(command)
    if not _route_needs_brain_fallback(result):
        return "router", result

    normalized = _strip_assistant_prefixes(command)
    if normalized and normalized != command:
        normalized_result = route_command_to_text(normalized)
        if not _route_needs_brain_fallback(normalized_result):
            return "router_normalized", normalized_result

    return "router_unmatched", result

def _route_needs_brain_fallback(result: object) -> bool:
    text = str(result or "").lower()
    return (
        "no router match" in text
        or "router_step_unmatched" in text
        or "no route" in text
        or "unmatched" in text
    )


def _emit_dashboard_event(action: str, payload: dict | None = None, level: str = "info"):
    # Keep route/audit metadata without duplicating signed-in chat text in shared events.
    if scope_active() and action in {"command.run", "command.brain_answer", "command.brain_fallback", "command.direct_answer", "command.tool_to_brain_fallback", "command.router_to_brain_fallback"}:
        payload = {k:v for k,v in (payload or {}).items() if k in {"source","intelligence","reason","error"}}
    emit_event(
        "dashboard.action",
        {
            "action": action,
            "method": request.method,
            "path": request.path,
            "payload": payload or {},
        },
        source="dashboard",
        level=level,
    )


def _ok(**payload):
    response = {"ok": True}
    response.update(payload)
    return jsonify(response)


def _error(message: str, status_code: int = 400, **payload):
    response = {"ok": False, "error": message}
    response.update(payload)
    return jsonify(response), status_code




def _operator_from_request() -> dict:
    body = _body()
    token = str(request.headers.get("X-Operator-Token", "")).strip()
    session = get_session(token) if token else None
    if session:
        return {"name": session.get("name"), "role": session.get("role"), "token": token, "authenticated": True}
    return {"name": None, "role": "unknown", "token": None, "authenticated": False}


def _run_action(action_name: str, fn, *args, **kwargs):
    try:
        _emit_dashboard_event(action_name, {"args": list(args), "kwargs": kwargs})
        result = fn(*args, **kwargs)
        return _ok(result=result)
    except Exception as exc:
        _emit_dashboard_event(action_name, {"error": str(exc)}, level="error")
        return _error(str(exc), status_code=500)


@app.route("/api/health")
def api_health():
    health = collect_runtime_health()
    summary = summarize_runtime_health(health)
    return _ok(summary=summary, details=health, release=release_info())


@app.route("/api/personal/conversations", methods=["GET", "POST"])
def api_personal_conversations():
    try:
        session = _verified_personal_session()
        if request.method == 'POST':
            return _ok(conversation=create_conversation(session, _body_value('title','New conversation')))
        return _ok(items=conversations(session))
    except PermissionError:
        return _error('Sign in to manage conversations.', status_code=401)
    except ValueError as exc:
        return _error(str(exc), status_code=400)


@app.route("/api/personal/conversations/<conversation>/turns")
def api_conversation_turns(conversation):
    try:
        return _ok(items=conversation_turns(_verified_personal_session(), conversation))
    except PermissionError:
        return _error('Conversation unavailable. Sign in with the correct account.', status_code=403)


@app.route("/api/personal/conversations/<conversation>", methods=["PATCH", "DELETE"])
def api_manage_conversation(conversation):
    try:
        return _ok(conversation=manage_conversation(_verified_personal_session(),conversation,title=_body_value('title'),delete=request.method=='DELETE'))
    except PermissionError:
        return _error('Conversation unavailable or protected.',status_code=403)
    except ValueError as exc:
        return _error(str(exc),status_code=400)


@app.route("/api/personal/facts")
def api_personal_facts():
    try:
        mode=request.args.get('review','all')
        if mode not in ('all','needed'):
            return _error('Invalid memory review filter.',status_code=400)
        return _ok(items=personal_facts(_verified_personal_session(),request.args.get('q','')[:300],include_review=True,review_only=mode=='needed'))
    except PermissionError:
        return _error('Sign in to view personal facts.',status_code=401)


@app.route("/api/personal/facts/<int:identifier>", methods=["GET", "DELETE"])
def api_personal_fact(identifier):
    try:
        session=_verified_personal_session()
        if identifier>999999999999: return _error('Fact unavailable.',status_code=404)
        if request.method=='DELETE':
            if not personal_forget(session,identifier): return _error('Fact unavailable.',status_code=404)
            return _ok(deleted=True)
        return _ok(fact=personal_fact_history(session,identifier))
    except PermissionError:
        return _error('Fact unavailable.',status_code=403)


@app.route("/api/personal/facts/<int:identifier>/review", methods=["POST"])
def api_personal_fact_review(identifier):
    import sqlite3
    from jarvis.memory.memory_review import ReviewConflict
    try:
        session=_verified_personal_session()
        if not session:
            return _error('Sign in to review personal facts.',status_code=401)
        if request.content_length is None or request.content_length>1024:
            return _error('Review payload exceeds limit.',status_code=413)
        body=_body()
        if set(body)!={'version'}:
            return _error('Invalid review payload.',status_code=400)
        return _ok(review=personal_review(session,identifier,body['version']))
    except PermissionError:
        return _error('Sign in to review personal facts.',status_code=401)
    except LookupError:
        return _error('Fact unavailable.',status_code=404)
    except ReviewConflict as exc:
        return _error(str(exc),status_code=409)
    except ValueError as exc:
        return _error(str(exc),status_code=400)
    except (sqlite3.Error,OSError):
        return _error('Local memory unavailable.',status_code=503)


@app.route("/api/personal/status")
def api_personal_status():
    try:
        session = _verified_personal_session()
    except PermissionError:
        return _error("Operator session expired. Sign in again.", status_code=401)
    with operator_scope(session):
        return _ok(status=personal_command('personal memory status'))


@app.route("/api/ai/usage")
def api_ai_usage():
    return _ok(report=personal_command('ai usage'))


@app.after_request
def _personal_no_cache(response):
    if request.path.startswith("/api/personal/") or request.path in {"/api/command", "/api/brain/think", "/api/voice/listen", "/api/personal/status", "/api/auth/login", "/api/auth/session"}:
        response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/api/brain/status")
def api_brain_status():
    return _ok(status=brain_status())


@app.route("/api/brain/think", methods=["POST"])
def api_brain_think():
    query = str(_body_value("query", "")).strip()
    if not query:
        return _error("Missing query", status_code=400)
    try:
        session = _verified_personal_session()
    except PermissionError:
        return _error("Operator session expired. Sign in again.", status_code=401)
    with operator_scope(session):
        result = personal_command(query)
        return _ok(answer=result if result is not None else think(query))


@app.route("/api/memory/semantic")
def api_semantic_memory():
    query = _query("q", "")
    if query:
        return _ok(items=search_memory(query, limit=_parse_int(_query("limit", 10), 10)))
    return _ok(summary=semantic_memory_summary(), recent=recent_memory(_parse_int(_query("limit", 10), 10)))


@app.route("/api/memory/semantic", methods=["POST"])
def api_semantic_memory_add():
    text = str(_body_value("text", "")).strip()
    if not text:
        return _error("Missing text", status_code=400)
    tags = _body_value("tags", [])
    if not isinstance(tags, list):
        tags = []
    return _ok(item=remember_fact(text, source="dashboard", tags=tags, importance=float(_body_value("importance", 0.5))))


@app.route("/api/skills/registry")
def api_skills_registry():
    return _ok(registry=registry_summary())


@app.route("/api/memory/search")
def api_memory_search_alias():
    query = _query("q", "")
    limit = _parse_int(_query("limit", 20), 20)
    if not query:
        return _error("Missing q query parameter", status_code=400)
    try:
        return _ok(items=search_memory(query, limit=limit), query=query)
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/memory/save", methods=["POST"])
def api_memory_save_alias():
    text = str(_body_value("text", "")).strip()
    if not text:
        return _error("Missing text", status_code=400)
    tags = _body_value("tags", [])
    if isinstance(tags, str):
        tags = [tag.strip() for tag in tags.split(",") if tag.strip()]
    if not isinstance(tags, list):
        tags = []
    try:
        item = remember_fact(
            text,
            source=str(_body_value("source", "dashboard")).strip() or "dashboard",
            tags=tags,
            importance=float(_body_value("importance", 0.5)),
        )
        return _ok(item=item)
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/hardware/status")
def api_hardware_status():
    try:
        return _ok(status=hardware_status())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/system/diagnostics")
def api_system_diagnostics():
    try:
        health = collect_runtime_health()
        return _ok(
            health={"summary": summarize_runtime_health(health), "details": health},
            brain=brain_status(),
            knowledge=knowledge_status(),
            monitor=build_monitor_overview(),
            status={
                "state": load_state(),
                "memory": load_memory(),
                "tasks": list_tasks(),
                "autonomy": autonomy_status(),
                "hardware": hardware_status(),
            },
            jobs=job_summary(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/network/status")
def api_network_status():
    try:
        return _ok(
            websocket={"available": False, "mode": "polling", "package_available": sock_is_available()},
            auth_sessions=auth_session_summary(),
            operator_sessions=session_summary(),
            active_user=get_active_user(),
            present_users=get_present_users(),
            recent_events=read_events(limit=30),
            autonomy_events=get_autonomy_events(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/config/summary")
def api_config_summary():
    try:
        return _ok(
            state=load_state(),
            active_user=get_active_user(),
            present_users=get_present_users(),
            preferences=list_preferences(),
            active_user_preferences=get_active_user_preferences(),
            operators=list_operator_accounts(),
            identities=list_identities(),
            policy=policy_summary(),
            recovery=recovery_summary(),
            capabilities=operator_capabilities(get_active_user()),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/spotify/auth-url")
def api_spotify_auth_url():
    try:
        return _ok(**spotify_auth_url())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/spotify/login")
def api_spotify_login():
    try:
        auth = spotify_auth_url()
        if not auth.get("ok"):
            return _error("Spotify is not configured", status_code=400, details=auth)
        return redirect(auth["auth_url"])
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/spotify/callback")
def api_spotify_callback():
    code = _query("code", "")
    state = _query("state", "")
    error = _query("error", "")
    if error:
        return f"<h2>Spotify connection failed</h2><p>{error}</p>", 400
    if not code:
        return "<h2>Spotify connection failed</h2><p>Missing authorization code.</p>", 400
    result = handle_spotify_callback(code, state)
    if not result.get("ok"):
        return f"<h2>Spotify connection failed</h2><pre>{json.dumps(result, indent=2)}</pre>", 400
    return """
    <!doctype html><title>Spotify Connected</title>
    <body style='background:#020811;color:#48f5ff;font-family:Consolas;padding:30px'>
      <h2>Spotify connected to Jarvis.</h2>
      <p>You can close this tab and return to the Jarvis dashboard.</p>
      <script>setTimeout(()=>window.close(), 1200)</script>
    </body>
    """


@app.route("/api/spotify/status")
def api_spotify_status():
    try:
        return _ok(status=spotify_status())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/spotify/devices")
def api_spotify_devices():
    try:
        return _ok(**spotify_devices())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/spotify/play", methods=["POST"])
def api_spotify_play():
    try:
        query = str(_body_value("query", "")).strip()
        return _ok(result=play_spotify_query(query))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/spotify/control", methods=["POST"])
def api_spotify_control():
    try:
        action = str(_body_value("action", "")).strip()
        if not action:
            return _error("Missing action", status_code=400)
        return _ok(result=spotify_control(action))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/spotify/volume", methods=["POST"])
def api_spotify_volume():
    try:
        return _ok(result=spotify_volume(_parse_int(_body_value("volume", 50), 50)))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/spotify/logout", methods=["POST"])
def api_spotify_logout():
    try:
        return _ok(result=clear_spotify_tokens())
    except Exception as exc:
        return _error(str(exc), status_code=500)



@app.route("/api/knowledge/status")
def api_knowledge_status():
    try:
        return _ok(status=knowledge_status())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/knowledge/search")
def api_knowledge_search():
    try:
        query = _query("q", "") or _query("query", "")
        limit = _parse_int(_query("limit", 8), 8)
        if not query:
            return _error("Missing q query parameter", status_code=400)
        hits = search_knowledge(query, limit=limit)
        return _ok(query=query, items=hits, text=format_knowledge_hits(hits))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/knowledge/answer", methods=["GET", "POST"])
def api_knowledge_answer():
    try:
        query = str(_body_value("question", "") or _body_value("query", "") or _query("q", "") or _query("question", "")).strip()
        if not query:
            return _error("Missing question", status_code=400)
        return _ok(query=query, result=answer_question(query))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/knowledge/add", methods=["POST"])
def api_knowledge_add():
    try:
        question = str(_body_value("question", "")).strip()
        answer = str(_body_value("answer", "")).strip()
        category = str(_body_value("category", "operator_added")).strip() or "operator_added"
        if not question or not answer:
            return _error("Missing question or answer", status_code=400)
        return _ok(item=add_local_knowledge(question, answer, category))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/intelligence/status")
def api_intelligence_status():
    try:
        return _ok(status=intelligence_status())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/intelligence/analyze", methods=["GET", "POST"])
def api_intelligence_analyze():
    try:
        command = str(_body_value("command", "") or _query("q", "") or _query("command", "")).strip()
        if not command:
            return _error("Missing command", status_code=400)
        analysis = analyze_command(command)
        return _ok(command=command, analysis=analysis, text=format_intelligence_analysis(analysis))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/intelligence/rewrite", methods=["POST"])
def api_intelligence_rewrite():
    try:
        command = str(_body_value("command", "")).strip()
        if not command:
            return _error("Missing command", status_code=400)
        return _ok(**rewrite_command(command))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/intelligence/suggest", methods=["GET", "POST"])
def api_intelligence_suggest():
    try:
        command = str(_body_value("command", "") or _query("q", "") or "").strip()
        return _ok(command=command, suggestions=suggest_next_actions(command))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/intelligence/plan", methods=["POST"])
def api_intelligence_plan():
    try:
        command = str(_body_value("command", "")).strip()
        if not command:
            return _error("Missing command", status_code=400)
        return _ok(plan=build_intelligence_task_plan(command))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/tool-intelligence/status")
def api_tool_intelligence_status():
    try:
        return _ok(status=tool_intelligence_status(), catalog=tool_intelligence_catalog())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/tool-intelligence/recommend")
def api_tool_intelligence_recommend():
    try:
        query = _query("q", "") or _query("command", "")
        return _ok(query=query, recommendations=recommend_tools(query, limit=_parse_int(_query("limit", 8), 8)))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/tools/search")
def api_tools_search():
    try:
        query = _query("q", "")
        return _ok(**search_tools(query, limit=_parse_int(_query("limit", 20), 20)))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/tools/run", methods=["POST"])
def api_tools_run():
    command = str(_body_value("command", "")).strip()
    if not command:
        return _error("Missing command", status_code=400)
    try:
        result = execute_best_tool(command)
        return _ok(command=command, **result)
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/model-router/status")
def api_model_router_status():
    try:
        query = _query("q", "")
        return _ok(status=model_router_status(query), selection=choose_model(query))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/workflow/status")
def api_workflow_status():
    try:
        return _ok(status=workflow_status())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/workflow/build", methods=["POST"])
def api_workflow_build():
    command = str(_body_value("command", "")).strip()
    if not command:
        return _error("Missing command", status_code=400)
    try:
        wf = build_workflow(command)
        return _ok(workflow=wf, text=format_workflow(wf))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/guardrails/status")
def api_guardrails_status():
    try:
        command = _query("command", "")
        payload = {"summary": guardrail_summary()}
        if command:
            payload["evaluation"] = evaluate_command(command).as_dict()
        return _ok(**payload)
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/chat/stream", methods=["POST"])
def api_chat_stream():
    """Explicit reasoning only; never invokes legacy tools or camera."""
    prompt=str(_body_value('question','')).strip()
    if not prompt or len(prompt)>8000:
        return _error('Question must contain 1–8000 characters.',status_code=400)
    try:
        session=_verified_personal_session()
        conversation=validate_conversation(session,request.headers.get('X-Conversation-ID','main'))
    except PermissionError:
        return _error('Operator session or conversation unavailable.',status_code=403)
    queue=Queue();cancelled=Event()
    def worker():
        from assistant import text_stream
        def emit(delta):
            if cancelled.is_set():
                raise RuntimeError('Client disconnected')
            queue.put({'type':'delta','text':delta})
        try:
            with operator_scope(session,conversation), text_stream(emit):
                answer=personal_command('chat: '+prompt)
                queue.put({'type':'done','text':answer or 'Cloud chat unavailable.'})
        except Exception:
            queue.put({'type':'done','text':'Cloud chat failed; no automatic replay was attempted.'})
        finally:
            queue.put(None)
    def generate():
        Thread(target=worker,daemon=True).start()
        try:
            while True:
                try:
                    item=queue.get(timeout=10)
                except Empty:
                    yield ': heartbeat\n\n';continue
                if item is None:return
                yield 'data: '+json.dumps(item,ensure_ascii=True)+'\n\n'
        finally:
            cancelled.set()
    return Response(generate(),mimetype='text/event-stream',headers={'Cache-Control':'no-store','X-Accel-Buffering':'no'})


@app.route("/api/command", methods=["POST"])
def api_command():
    command = str(_body_value("command", "")).strip()
    if not command:
        return _error("Missing command", status_code=400)
    try:
        return _ok(**_run_personal_dashboard_command(command, source="dashboard"))
    except Exception as exc:
        # Do not replay a failed command or send it to cloud on an unexpected error.
        _emit_dashboard_event("command.run", {"error": type(exc).__name__}, level="error")
        return _error("Command failed; no automatic replay was attempted.", status_code=500)


@app.route("/api/council", methods=["GET", "POST"])
def api_agent_council():
    from jarvis.intelligence.agent_council import configuration, run_council, Busy, ROLES, MODES

    def authorized():
        try:
            return bool(_verified_personal_session())
        except PermissionError:
            return False

    if not authorized():
        return _error("Sign in to use the agent council.", status_code=401)
    try:
        if request.method == "GET":
            payload = dict(model=configuration(), roles=list(ROLES), max_calls=2, modes=MODES)
        else:
            if request.content_length is None or request.content_length > 16384:
                return _error("Council request exceeds limit.", status_code=413)
            payload = dict(result=run_council(_body(), authorized=authorized))
    except PermissionError:
        return _error("Operator session ended or configuration changed.", status_code=401)
    except Busy as exc:
        return _error(str(exc), status_code=409)
    except ValueError as exc:
        return _error(str(exc), status_code=400)
    except Exception:
        return _error("Specialist response unavailable or blocked by privacy policy.", status_code=502)
    response = _ok(**payload)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/api/personal/plans", methods=["GET", "POST", "PATCH"])
def api_personal_plans():
    from personal_plans import plans, Conflict
    import sqlite3
    try:
        session = _verified_personal_session()
    except PermissionError:
        session = None
    if not session:
        return _error("Sign in to manage personal plans.", status_code=401)
    try:
        if request.method != "GET":
            if request.content_length is None or request.content_length > 32768:
                return _error("Plan payload exceeds limit.", status_code=413)
            body = _body()
            if request.method == "POST":
                plans.create(session, body)
            else:
                plans.change(session, body)
        response = _ok(plans=plans.snapshot(session))
        response.headers["Cache-Control"] = "no-store"
        return response
    except Conflict as exc:
        return _error(str(exc), status_code=409)
    except LookupError:
        return _error("Plan not found.", status_code=404)
    except ValueError as exc:
        return _error(str(exc), status_code=400)
    except (sqlite3.Error, OSError):
        return _error("Local plan storage unavailable.", status_code=503)


@app.route("/api/personal/bench", methods=["GET", "POST", "DELETE"])
def api_personal_bench():
    from jarvis.memory import bench_log
    try:
        session = _verified_personal_session()
        if request.method in ("POST", "DELETE"):
            if request.content_length is None or request.content_length > 65536:
                return _error("Bench note exceeds limit.", status_code=413)
            if request.method == "POST":
                bench_log.save(session, _body())
            else:
                bench_log.remove(session, _body())
        return _ok(notes=bench_log.notes(session))
    except PermissionError:
        return _error("Sign in to open your notebook.", status_code=401)
    except LookupError:
        return _error("Note not found.", status_code=404)
    except ValueError as exc:
        return _error(str(exc), status_code=400)
    except (sqlite3.Error, OSError):
        return _error("Local notebook unavailable.", status_code=503)


@app.route("/api/personal/workshop", methods=["GET", "POST"])
def api_workshop():
    from jarvis.memory import project_parts
    try:
        session = _verified_personal_session()
        if request.method == "POST":
            if request.content_length is None or request.content_length > 16384:
                return _error("Workshop entry exceeds limit.", status_code=413)
            data = project_parts.update(session, _body())
        else:
            data = project_parts.snapshot(session)
        return _ok(**data)
    except PermissionError:
        return _error("Workshop access required.", status_code=403)
    except project_parts.Conflict as exc:
        return _error(str(exc), status_code=409)
    except LookupError:
        return _error("Record not found.", status_code=404)
    except ValueError as exc:
        return _error(str(exc), status_code=400)
    except (sqlite3.Error, OSError):
        return _error("Local workshop unavailable.", status_code=503)


@app.route("/api/personal/search", methods=["POST"])
def api_personal_search():
    from jarvis.memory.workspace_search import search_workspace
    if request.content_length is None or request.content_length > 4096:
        return _error("Search payload exceeds limit.", status_code=413)
    body = _body()
    if set(body) != {"query"}:
        return _error("A search query is required.", status_code=400)
    try:
        session = _verified_personal_session()
        result = search_workspace(session, body["query"])
        if _verified_personal_session() != session:
            raise PermissionError
        return _ok(**result)
    except PermissionError:
        return _error("Sign in to search your workspace.", status_code=401)
    except ValueError as exc:
        return _error(str(exc), status_code=400)


@app.route("/api/personal/briefing", methods=["GET"])
def api_personal_briefing():
    from daily_briefing import build_briefing
    try:
        session = _verified_personal_session()
    except PermissionError:
        session = None
    if not session:
        return _error("Sign in to view your briefing.", status_code=401)
    from jarvis.automation.context_guidance import MODES, recommend
    mode = request.args.get("mode", "balanced")
    if mode not in MODES:
        return _error("Invalid context mode.", status_code=400)
    briefing = build_briefing(session)
    briefing["context"] = recommend(briefing, mode)
    response = _ok(briefing=briefing)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/api/personal/proactive", methods=["GET"])
def api_personal_proactive():
    from daily_briefing import build_briefing
    from jarvis.automation.proactive_guidance import proactive_snapshot
    try:
        session = _verified_personal_session()
    except PermissionError:
        session = None
    if not session:
        return _error("Sign in to view proactive guidance.", status_code=401)
    response = _ok(proactive=proactive_snapshot(build_briefing(session)))
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/api/personal/tasks", methods=["GET", "POST", "PATCH"])
def api_personal_tasks():
    from personal_tasks import store, Conflict
    import sqlite3
    try:
        session = _verified_personal_session()
    except PermissionError:
        session = None
    if not session:
        return _error("Sign in to manage personal tasks.", status_code=401)
    try:
        if request.method != "GET":
            if request.content_length is None or request.content_length > 4096:
                return _error("Task payload exceeds limit.", status_code=413)
            body = _body()
            if request.method == "POST":
                store.create(session, body)
            else:
                store.change(session, body)
        from reminder_monitor import ReminderMonitor
        snapshot = store.snapshot(session)
        try:
            snapshot["desktop_worker"] = ReminderMonitor(tasks=store).status(session)
        except (sqlite3.Error, OSError):
            snapshot["desktop_worker"] = {"state": "unavailable"}
        response = _ok(**snapshot)
        response.headers["Cache-Control"] = "no-store"
        return response
    except Conflict as exc:
        return _error(str(exc), status_code=409)
    except LookupError:
        return _error("Task not found.", status_code=404)
    except ValueError as exc:
        return _error(str(exc), status_code=400)
    except (sqlite3.Error, OSError):
        return _error("Local task storage unavailable.", status_code=503)


@app.get("/api/bench/access")
def api_bench_access():
    """Session gate only. No serial port or command is exposed by Flask."""
    try:
        session = _verified_personal_session()
    except PermissionError:
        session = None
    if not session:
        return _error("Sign in to use the USB bench.", status_code=401)
    if session.get("role") not in {"owner", "admin"}:
        return _error("The USB bench requires an owner or admin.", status_code=403)
    response = _ok(live=app.config.get("BENCH_USB") is True, profile="C3M1")
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/api/offline", methods=["GET", "POST"])
def api_offline_workspace():
    from jarvis.intelligence.offline_workspace import discover, generate, Busy
    from jarvis.memory.hybrid_retrieval import HybridLimit

    def session_or_none():
        try:
            return _verified_personal_session()
        except PermissionError:
            return None

    session = session_or_none()
    if not session:
        return _error("Sign in to use offline intelligence.", status_code=401)

    def authorized():
        current = session_or_none()
        return bool(current and current.get("name") == session.get("name"))

    try:
        if request.method == "GET":
            payload = dict(inventory=discover())
        else:
            if request.content_length is None or request.content_length > 8192:
                return _error("Local request exceeds limit.", status_code=413)
            payload = dict(result=generate(_body(), session=session, authorized=authorized))
        if not authorized():
            return _error("Operator session ended.", status_code=401)
    except PermissionError:
        return _error("Operator session or local-only setting changed.", status_code=401)
    except Busy as exc:
        return _error(str(exc), status_code=409)
    except HybridLimit as exc:
        return _error(str(exc), status_code=400)
    except ValueError:
        return _error("Check the installed model, question and local-only setup.")
    except Exception:
        return _error("Local Ollama or document storage unavailable. No cloud fallback was attempted.", status_code=503)
    response = _ok(**payload)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/api/documents", methods=["GET", "POST", "DELETE"])
@app.route("/api/documents/<operation>", methods=["POST"])
def api_document_library(operation=None):
    from document_library import library, preview, answer, MAX_FILE
    import sqlite3
    try:
        session = _verified_personal_session()
    except PermissionError:
        session = None
    if not session:
        return _error("Sign in to use the document library.", status_code=401)
    try:
        if operation is None and request.method == "GET":
            payload = dict(items=library.list(session))
        elif operation is None and request.method == "POST":
            if request.content_length is None or request.content_length > MAX_FILE + 65536:
                return _error("Document upload exceeds 5 MiB limit.", status_code=413)
            upload = request.files.get("document")
            if upload is None:
                return _error("Choose one document.")
            try:
                item = library.add(session, upload.filename, upload.stream.read(MAX_FILE+1))
            except ImportError:
                return _error("Install document parser dependencies from requirements.txt.", status_code=503)
            except ValueError:
                raise
            except (OSError, sqlite3.Error):
                raise
            except Exception:
                return _error("Could not extract this document. Check its format and text layer.")
            payload = dict(item=item)
        else:
            if request.content_length is None or request.content_length > 8192:
                return _error("Document request exceeds limit.", status_code=413)
            body = _body()
            if operation is None and request.method == "DELETE":
                if set(body) != {"id"} or not isinstance(body["id"], str) or len(body["id"]) != 32:
                    return _error("Invalid document ID.")
                if not library.remove(session, body["id"]):
                    return _error("Document not found.", status_code=404)
                payload = dict(removed=True)
            elif operation == "search" and set(body) == {"question"}:
                payload = dict(preview=preview(library,session,body["question"]))
            elif operation == "answer":
                try:
                    payload = answer(library,session,body)
                except RuntimeError:
                    return _error("NVIDIA answer unavailable or privacy filter blocked the request.", status_code=502)
            else:
                return _error("Unknown document operation.", status_code=400)
    except ValueError as exc:
        # Parser exceptions can contain private text; only return a generic validation message.
        return _error("Document request rejected: check format, limits, duplicates or search preview.")
    except (sqlite3.Error, OSError):
        return _error("Local document storage unavailable.", status_code=503)
    response = _ok(**payload)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/api/workspace/profiles", methods=["GET", "PUT"])
def api_workspace_profiles():
    from workspace_profiles import store, Conflict
    import sqlite3
    try:
        session = _verified_personal_session()
    except PermissionError:
        session = None
    if not session:
        return _error("Sign in to manage workspace profiles.", status_code=401)
    try:
        if request.method == "GET":
            value = store.read(session)
        else:
            if request.content_length is None or request.content_length > 32768:
                return _error("Workspace payload must be at most 32 KiB.", status_code=413)
            body = _body()
            if set(body) != {"revision", "active", "profiles"}:
                return _error("Invalid workspace fields.")
            value = store.write(session, body["revision"], {"active": body["active"], "profiles": body["profiles"]})
    except Conflict as exc:
        return _error(str(exc), status_code=409)
    except ValueError as exc:
        return _error(str(exc) if request.method == "PUT" else "Saved workspace data is invalid.", status_code=400)
    except (sqlite3.Error, OSError):
        return _error("Local workspace storage unavailable.", status_code=503)
    response = _ok(workspace=value)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/api/system/telemetry")
def api_system_telemetry():
    from system_telemetry import collector
    try:
        session = _verified_personal_session()
    except PermissionError:
        session = None
    if not session:
        return _error("Sign in before viewing host telemetry.", status_code=401)
    from system_diagnostics import monitor
    sample = collector.snapshot()
    response = _ok(telemetry=sample, diagnostics=monitor.observe(sample))
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/api/knowledge-graph", methods=["GET", "POST", "DELETE"])
def api_knowledge_graph():
    from jarvis.memory.knowledge_graph import graph
    import sqlite3
    try:
        session = _verified_personal_session()
    except PermissionError:
        session = None
    if not session:
        return _error("Sign in to view your knowledge graph.", status_code=401)
    try:
        if request.method != "GET":
            if request.content_length is None or request.content_length > 4096:
                return _error("Graph payload exceeds limit.", status_code=413)
            body = _body()
            if request.method == "POST":
                graph.add(session, body)
            elif set(body) != {"id"}:
                return _error("Invalid link fields.")
            elif not graph.remove(session, body["id"]):
                return _error("Link unavailable.", status_code=404)
        response = _ok(graph=graph.snapshot(session))
        response.headers["Cache-Control"] = "no-store"
        return response
    except ValueError as exc:
        return _error(str(exc), status_code=400)
    except (sqlite3.Error, OSError):
        return _error("Local knowledge storage unavailable.", status_code=503)


@app.route("/api/system/host-diagnostics")
def api_host_diagnostics():
    from system_telemetry import collector
    from system_diagnostics import monitor, local_service_check
    from multimodal import diagnostics as provider_diagnostics
    try:
        session = _verified_personal_session()
    except PermissionError:
        session = None
    if not session:
        return _error("Sign in to view system diagnostics.", status_code=401)
    host = monitor.observe(collector.snapshot())
    try:
        providers = provider_diagnostics()
    except Exception:
        providers = {"text": "Provider status unavailable."}
    response = _ok(diagnostics=host, providers=providers,
                   local_service=local_service_check())
    response.headers["Cache-Control"] = "no-store"
    return response


@app.route("/api/vision/image/config")
def api_image_analysis_config():
    from multimodal import configuration, diagnostics
    try:
        session = _verified_personal_session()
    except PermissionError:
        session = None
    if not session:
        return _error("Sign in before using image analysis.", status_code=401)
    return _ok(configuration=configuration(), diagnostics=diagnostics())


@app.route("/api/vision/image/analyze", methods=["POST"])
def api_image_analysis():
    from multimodal import MAX_BODY, analyze_image
    try:
        session = _verified_personal_session()
    except PermissionError:
        session = None
    if not session:
        return _error("Sign in before using image analysis.", status_code=401)
    if request.content_length is None or request.content_length > MAX_BODY:
        return _error("Image request exceeds the supported size.", status_code=413)
    if not request.is_json:
        return _error("Expected JSON.", status_code=415)
    payload, status = analyze_image(_body(), authenticated=True)
    if status != 200:
        return _error(payload["error"], status_code=status)
    try:
        current = _verified_personal_session()
    except PermissionError:
        current = None
    if not current or current.get("name") != session.get("name"):
        return _error("Operator session expired; image response discarded.", status_code=401)
    return _ok(**payload)


@app.route("/api/voice/status")
def api_voice_status():
    try:
        return _ok(status=_dashboard_voice_status())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/voice/listen", methods=["POST"])
def api_voice_listen():
    # This endpoint is dictation only. Transcripts must be reviewed and sent separately.
    from voice_dictation import dictate
    try:
        session = _verified_personal_session()
    except PermissionError:
        return _error('Operator session expired. Sign in again.', status_code=401)
    payload, status = dictate(_body(), authenticated=bool(session and session.get('name')))
    if status != 200:
        return _error(payload['error'], status_code=status)
    try:
        current = _verified_personal_session()
    except PermissionError:
        current = None
    if not current or current.get('name') != session.get('name'):
        return _error('Operator session changed; transcript discarded.', status_code=401)
    return _ok(**payload)


@app.route("/api/bootstrap/status")
def api_bootstrap_status():
    try:
        from bootstrap import bootstrap_status
        return _ok(status=bootstrap_status())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/bootstrap/ensure", methods=["POST"])
def api_bootstrap_ensure():
    try:
        from bootstrap import ensure_runtime_files
        return _ok(result=ensure_runtime_files())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/config/status")
def api_config_status():
    try:
        from jarvis_config import startup_summary
        return _ok(config=startup_summary())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/safe-executor/status")
def api_safe_executor_status():
    try:
        from skills.agent_runtime_tools import safe_executor_status
        return _ok(status=safe_executor_status())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/memory-index/search")
def api_memory_index_search():
    try:
        from memory_index import search_memory as search_index, build_memory_context
        query = _query("q", "")
        limit = _parse_int(_query("limit", 8), 8)
        return _ok(query=query, hits=search_index(query, limit=limit), context=build_memory_context(query, limit=min(limit, 5)))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/plugins/list")
def api_plugins_list():
    try:
        from plugin_registry import list_plugins
        enabled_only = _query("enabled", "false").lower() in {"1", "true", "yes", "on"}
        return _ok(items=list_plugins(enabled_only=enabled_only))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/plugins/run", methods=["POST"])
def api_plugins_run():
    try:
        from plugin_registry import run_plugin
        body = _body()
        name = str(body.get("name") or "").strip()
        args = body.get("args") if isinstance(body.get("args"), dict) else {}
        if not name:
            return _error("Missing plugin name", status_code=400)
        return _ok(result=run_plugin(name, args=args))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/agent-runtime/status")
def api_agent_runtime_status():
    try:
        from skills.agent_runtime_tools import agent_runtime_status
        return _ok(status=agent_runtime_status())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/agent-runtime/plan", methods=["POST"])
def api_agent_runtime_plan():
    try:
        from agent_runtime import execute_agent_command
        command = str(_body_value("command", "")).strip()
        if not command:
            return _error("Missing command", status_code=400)
        return _ok(result=execute_agent_command(command, dry_run=True, source="dashboard"))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/agent-runtime/execute", methods=["POST"])
def api_agent_runtime_execute():
    try:
        from agent_runtime import execute_agent_command
        command = str(_body_value("command", "")).strip()
        approved = bool(_body_value("approved", False))
        dry_run_value = _body().get("dry_run", None)
        dry_run = None if dry_run_value is None else bool(dry_run_value)
        if not command:
            return _error("Missing command", status_code=400)
        return _ok(result=execute_agent_command(command, dry_run=dry_run, approved=approved, source="dashboard"))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/executions/recent")
def api_executions_recent():
    try:
        from jarvis.memory.execution_memory import execution_summary, recent_executions
        limit = _parse_int(_query("limit", 25), 25)
        return _ok(items=recent_executions(limit=limit), summary=execution_summary(limit=max(limit, 100)))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/")
def home():
    return render_template("dashboard.html", release=release_info())


@app.route("/api/release")
def api_release_info():
    return _ok(release=release_info())


@app.route("/api/monitor/overview")
def api_monitor_overview():
    try:
        return _ok(overview=build_monitor_overview(), jobs=job_summary())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/jobs")
def api_jobs():
    try:
        return _ok(items=list_jobs(limit=_parse_int(_query("limit", 100), 100)), summary=job_summary())
    except JobHistoryUnavailable:
        return _error("Legacy job history unavailable; original retained.", status_code=503)
    except (TypeError, ValueError):
        return _error("Invalid history query.", status_code=400)


@app.route("/api/jobs/<job_id>")
def api_job_get(job_id: str):
    try:
        job = get_job(job_id)
    except JobHistoryUnavailable:
        return _error("Legacy job history unavailable; original retained.", status_code=503)
    if not job:
        return _error("Job not found", status_code=404)
    return _ok(job=job)


@app.route("/api/jobs/enqueue", methods=["POST"])
@app.route("/api/jobs/<job_id>/cancel", methods=["POST"])
@app.route("/api/emergency/stop", methods=["POST"])
@app.route("/api/emergency/lockdown", methods=["POST"])
def api_legacy_job_disabled(job_id=None):
    return _error(JOB_QUEUE_NOTICE, status_code=503)


@app.route("/api/status")
def api_status():
    try:
        return _ok(
            state=load_state(),
            memory=load_memory(),
            tasks=list_tasks(),
            autonomy=autonomy_status(),
            hardware=hardware_status(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/events")
def api_events():
    try:
        return _ok(items=read_events(limit=50))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/events/clear", methods=["POST"])
def api_events_clear():
    return _run_action("events.clear", clear_events)


@app.route("/api/autonomy/log")
def api_autonomy_log():
    try:
        return _ok(items=get_autonomy_events())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/mode", methods=["POST"])
def api_mode():
    mode = str(_body_value("mode", "normal")).strip() or "normal"
    try:
        set_mode(mode)
        _emit_dashboard_event("mode.set", {"mode": mode})
        return _ok(mode=mode)
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/project", methods=["POST"])
def api_project():
    project = _body_value("project")
    try:
        set_active_project(project)
        _emit_dashboard_event("project.set", {"project": project})
        return _ok(project=project)
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/autonomy/start", methods=["POST"])
def api_autonomy_start():
    return _run_action("autonomy.start", start_autonomy)


@app.route("/api/autonomy/stop", methods=["POST"])
def api_autonomy_stop():
    return _run_action("autonomy.stop", stop_autonomy)


@app.route("/api/hardware/connect", methods=["POST"])
def api_hardware_connect():
    return _run_action("hardware.connect", connect_hardware)


@app.route("/api/hardware/disconnect", methods=["POST"])
def api_hardware_disconnect():
    return _run_action("hardware.disconnect", disconnect_hardware)


@app.route("/api/hardware/servo", methods=["POST"])
def api_hardware_servo():
    servo_id = _parse_int(_body_value("servo_id", 0), 0)
    angle = _parse_int(_body_value("angle", 90), 90)
    return _run_action("hardware.servo_move", servo_move, servo_id, angle)


@app.route("/api/hardware/led/on", methods=["POST"])
def api_hardware_led_on():
    return _run_action("hardware.led_on", led_set, "on")


@app.route("/api/hardware/led/off", methods=["POST"])
def api_hardware_led_off():
    return _run_action("hardware.led_off", led_set, "off")


@app.route("/api/hardware/observer/focus", methods=["POST"])
def api_hardware_observer_focus():
    return _run_action("hardware.observer_focus", observer_focus)


@app.route("/api/hardware/observer/idle", methods=["POST"])
def api_hardware_observer_idle():
    return _run_action("hardware.observer_idle", observer_idle)


@app.route("/api/hardware/observer/blink", methods=["POST"])
def api_hardware_observer_blink():
    return _run_action("hardware.observer_blink", observer_blink)


@app.route("/api/door/unlock", methods=["POST"])
def api_door_unlock():
    return _run_action("door.unlock", door_unlock)


@app.route("/api/door/lock", methods=["POST"])
def api_door_lock():
    return _run_action("door.lock", door_lock)


@app.route("/api/lights/on", methods=["POST"])
def api_lights_on():
    return _run_action("lights.on", lights_on)


@app.route("/api/lights/off", methods=["POST"])
def api_lights_off():
    return _run_action("lights.off", lights_off)


@app.route("/api/room-map/summary")
def api_room_map_summary():
    try:
        return _ok(result=room_map_summary())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/security/status")
def api_security_status():
    try:
        return _ok(
            summary=security_get_status(),
            mode_summary=security_mode_summary(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/security/enable/home", methods=["POST"])
def api_security_enable_home():
    return _run_action("security.enable_home", security_enable, "armed_home")


@app.route("/api/security/enable/away", methods=["POST"])
def api_security_enable_away():
    return _run_action("security.enable_away", security_enable, "armed_away")


@app.route("/api/security/enable/night", methods=["POST"])
def api_security_enable_night():
    return _run_action("security.enable_night", security_enable, "armed_night")


@app.route("/api/security/disable", methods=["POST"])
def api_security_disable():
    return _run_action("security.disable", security_disable)


@app.route("/api/security/alerts/clear", methods=["POST"])
def api_security_alerts_clear():
    return _run_action("security.alerts_clear", security_clear_alerts)


@app.route("/api/routines/status")
def api_routines_status():
    try:
        return _ok(
            summary=routines_status(),
            active=routines_active_now(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/routines/enable", methods=["POST"])
def api_routines_enable():
    return _run_action("routines.enable", routines_enable)


@app.route("/api/routines/disable", methods=["POST"])
def api_routines_disable():
    return _run_action("routines.disable", routines_disable)


@app.route("/api/routines/run", methods=["POST"])
def api_routines_run():
    return _run_action("routines.run", routines_run_now)


@app.route("/api/behavior/status")
def api_behavior_status():
    try:
        return _ok(result=behavior_get_status())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/behavior/run", methods=["POST"])
def api_behavior_run():
    return _run_action("behavior.run", behavior_run)


@app.route("/api/behavior/idle", methods=["POST"])
def api_behavior_idle():
    return _run_action("behavior.idle", behavior_run_idle)


@app.route("/api/behavior/focus", methods=["POST"])
def api_behavior_focus():
    return _run_action("behavior.focus", behavior_run_focus)


@app.route("/api/behavior/alert", methods=["POST"])
def api_behavior_alert():
    return _run_action("behavior.alert", behavior_run_alert)


@app.route("/api/behavior/scan", methods=["POST"])
def api_behavior_scan():
    return _run_action("behavior.scan", behavior_run_scan)


@app.route("/api/occupancy/status")
def api_occupancy_status():
    try:
        return _ok(
            status=occupancy_status(),
            occupied=occupancy_is_room_occupied(),
            notes=occupancy_notes(),
            summary=occupancy_summary(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/occupancy/update", methods=["POST"])
def api_occupancy_update():
    return _run_action("occupancy.update", occupancy_update)


@app.route("/api/policy/status")
def api_policy_status():
    try:
        return _ok(
            summary_text=policy_status(),
            summary_structured=policy_summary(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/policy/enable", methods=["POST"])
def api_policy_enable():
    return _run_action("policy.enable", policy_enable)


@app.route("/api/policy/disable", methods=["POST"])
def api_policy_disable():
    return _run_action("policy.disable", policy_disable)


@app.route("/api/policy/check")
def api_policy_check():
    action = _query("action", "")
    try:
        return _ok(result=policy_check(action), action=action)
    except Exception as exc:
        return _error(str(exc), status_code=500, action=action)


@app.route("/api/governance/summary")
def api_governance_summary():
    try:
        return _ok(
            policy=policy_summary(),
            security={
                "summary": security_get_status(),
                "mode_summary": security_mode_summary(),
            },
            routines={
                "summary": routines_status(),
                "active": routines_active_now(),
            },
            behavior={
                "status": behavior_get_status(),
            },
            occupancy={
                "status": occupancy_status(),
                "occupied": occupancy_is_room_occupied(),
                "notes": occupancy_notes(),
                "summary": occupancy_summary(),
            },
            recovery=recovery_summary(),
            identities=list_identities(),
            sessions=session_summary(),
            preferences=list_preferences(),
            habits=list_habits(),
            context_adaptation=list_context_adaptation(),
            fusion=build_fused_decision(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/audit/last-action")
def api_audit_last_action():
    try:
        return _ok(result=explain_last_action())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/audit/last-blocked")
def api_audit_last_blocked():
    try:
        return _ok(result=explain_last_blocked_action())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/audit/explain")
def api_audit_explain():
    action = _query("action", "")
    try:
        return _ok(result=explain_action(action), action=action)
    except Exception as exc:
        return _error(str(exc), status_code=500, action=action)


@app.route("/api/audit/log")
def api_audit_log():
    try:
        return _ok(result=show_audit_log())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/audit/clear", methods=["POST"])
def api_audit_clear():
    return _run_action("audit.clear", clear_audit)


@app.route("/api/recovery/status")
def api_recovery_status():
    try:
        return _ok(result=recovery_status())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/recovery/log")
def api_recovery_log():
    try:
        return _ok(result=recovery_recent())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/recovery/enable", methods=["POST"])
def api_recovery_enable():
    return _run_action("recovery.enable", recovery_enable)


@app.route("/api/recovery/disable", methods=["POST"])
def api_recovery_disable():
    return _run_action("recovery.disable", recovery_disable)


@app.route("/api/identity/list")
def api_identity_list():
    try:
        return _ok(result=identity_list(), items=list_identities())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/identity/add", methods=["POST"])
def api_identity_add():
    name = str(_body_value("name", "")).strip()
    role = str(_body_value("role", "")).strip()

    if not name or not role:
        return _error("name and role are required")

    return _run_action("identity.add", identity_add, name, role)


@app.route("/api/identity/activate", methods=["POST"])
def api_identity_activate():
    name = str(_body_value("name", "")).strip()
    if not name:
        return _error("name is required")
    return _run_action("identity.activate", identity_activate, name)


@app.route("/api/identity/deactivate", methods=["POST"])
def api_identity_deactivate():
    name = str(_body_value("name", "")).strip()
    if not name:
        return _error("name is required")
    return _run_action("identity.deactivate", identity_deactivate, name)


@app.route("/api/identity/permission")
def api_identity_permission():
    name = _query("name", "")
    permission = _query("permission", "")

    if not name or not permission:
        return _error("name and permission are required")

    try:
        return _ok(result=identity_check_permission(name, permission))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/session/status")
def api_session_status():
    try:
        return _ok(
            result=session_status(),
            summary=session_summary(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/session/active-user")
def api_session_active_user():
    try:
        return _ok(
            active_user=get_active_user(),
            result=session_active_user(),
            last_operator=session_last_operator(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/session/present-users")
def api_session_present_users():
    try:
        return _ok(
            result=session_present_users(),
            items=get_present_users(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/session/start", methods=["POST"])
def api_session_start():
    name = str(_body_value("name", "")).strip()
    if not name:
        return _error("name is required")
    return _run_action("session.start", session_start, name)


@app.route("/api/session/touch", methods=["POST"])
def api_session_touch():
    name = str(_body_value("name", "")).strip()
    if not name:
        return _error("name is required")
    return _run_action("session.touch", session_touch, name)


@app.route("/api/session/end", methods=["POST"])
def api_session_end():
    name = str(_body_value("name", "")).strip()
    if not name:
        return _error("name is required")
    return _run_action("session.end", session_end, name)


@app.route("/api/session/set-active", methods=["POST"])
def api_session_set_active():
    name = str(_body_value("name", "")).strip()
    if not name:
        return _error("name is required")
    return _run_action("session.set_active", session_set_active, name)


@app.route("/api/preferences/list")
def api_preferences_list():
    try:
        return _ok(
            result=preferences_list(),
            items=list_preferences(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/preferences/show")
def api_preferences_show():
    name = _query("name", "")
    if not name:
        return _error("name is required")
    try:
        return _ok(result=preferences_show(name))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/preferences/active")
def api_preferences_active():
    try:
        return _ok(
            result=preferences_active(),
            active_user_preferences=get_active_user_preferences(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/preferences/set", methods=["POST"])
def api_preferences_set():
    name = str(_body_value("name", "")).strip()
    field = str(_body_value("field", "")).strip()
    value = str(_body_value("value", "")).strip()

    if not name or not field or not value:
        return _error("name, field, and value are required")

    return _run_action("preferences.set", preferences_set, name, field, value)


@app.route("/api/preferences/apply-active", methods=["POST"])
def api_preferences_apply_active():
    return _run_action("preferences.apply_active", preferences_apply_for_active_user)


@app.route("/api/habits/status")
def api_habits_status():
    try:
        return _ok(result=habits_status())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/habits/enable", methods=["POST"])
def api_habits_enable():
    return _run_action("habits.enable", habits_enable)


@app.route("/api/habits/disable", methods=["POST"])
def api_habits_disable():
    return _run_action("habits.disable", habits_disable)


@app.route("/api/habits/enable-auto-apply", methods=["POST"])
def api_habits_enable_auto_apply():
    return _run_action("habits.enable_auto_apply", habits_enable_auto_apply)


@app.route("/api/habits/disable-auto-apply", methods=["POST"])
def api_habits_disable_auto_apply():
    return _run_action("habits.disable_auto_apply", habits_disable_auto_apply)


@app.route("/api/habits/all")
def api_habits_all():
    try:
        return _ok(
            result=habits_show_all(),
            items=list_habits(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/habits/active")
def api_habits_active():
    try:
        return _ok(
            result=habits_show_active(),
            active_learned_preferences=get_active_user_learned_preferences(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/habits/user")
def api_habits_user():
    name = _query("name", "")
    if not name:
        return _error("name is required")
    try:
        return _ok(result=habits_show_user(name))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/habits/promote", methods=["POST"])
def api_habits_promote():
    name = str(_body_value("name", "")).strip()
    if not name:
        return _error("name is required")
    return _run_action("habits.promote", habits_promote_user, name)


@app.route("/api/context/status")
def api_context_status():
    try:
        return _ok(result=context_adaptation_status())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/context/enable", methods=["POST"])
def api_context_enable():
    return _run_action("context.enable", context_adaptation_enable)


@app.route("/api/context/disable", methods=["POST"])
def api_context_disable():
    return _run_action("context.disable", context_adaptation_disable)


@app.route("/api/context/enable-auto-apply", methods=["POST"])
def api_context_enable_auto_apply():
    return _run_action("context.enable_auto_apply", context_adaptation_enable_auto_apply)


@app.route("/api/context/disable-auto-apply", methods=["POST"])
def api_context_disable_auto_apply():
    return _run_action("context.disable_auto_apply", context_adaptation_disable_auto_apply)


@app.route("/api/context/all")
def api_context_all():
    try:
        return _ok(
            result=context_adaptation_show_all(),
            items=list_context_adaptation(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/context/active")
def api_context_active():
    try:
        return _ok(result=context_adaptation_show_active())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/context/user")
def api_context_user():
    name = _query("name", "")
    if not name:
        return _error("name is required")
    try:
        return _ok(result=context_adaptation_show_user(name))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/context/promote", methods=["POST"])
def api_context_promote():
    name = str(_body_value("name", "")).strip()
    if not name:
        return _error("name is required")
    return _run_action("context.promote", context_adaptation_promote_user, name)


@app.route("/api/fusion/status")
def api_fusion_status():
    try:
        return _ok(result=fusion_status())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/fusion/full")
def api_fusion_full():
    try:
        return _ok(
            result=fusion_show_full(),
            items=build_fused_decision(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/fusion/mode")
def api_fusion_mode():
    try:
        return _ok(result=fusion_show_mode())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/fusion/lighting")
def api_fusion_lighting():
    try:
        return _ok(result=fusion_show_lighting())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/fusion/observer")
def api_fusion_observer():
    try:
        return _ok(result=fusion_show_observer())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/graph/build", methods=["POST"])
def api_graph_build():
    try:
        _emit_dashboard_event("graph.build")
        return _ok(
            result=graph_build(),
            graph=build_execution_graph_from_fusion(),
        )
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/graph/show")
def api_graph_show():
    try:
        return _ok(result=graph_show())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/graph/execute", methods=["POST"])
def api_graph_execute():
    return _run_action("graph.execute", graph_execute)


@app.route("/api/graph/trace")
def api_graph_trace():
    try:
        return _ok(result=graph_last_execution())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/graph/build-and-execute", methods=["POST"])
def api_graph_build_and_execute():
    return _run_action("graph.build_and_execute", graph_build_and_execute)




@app.route("/api/auth/operators")
def api_auth_operators():
    return _ok(items=[{"name": item["name"], "role": item["role"]} for item in list_operator_accounts()])


@app.route("/api/auth/login", methods=["POST"])
def api_auth_login():
    if request.content_length is None or request.content_length > 4096:
        return _error("Login payload exceeds limit.", status_code=413)
    name_value = _body_value("name", "")
    pin = _body_value("pin", "")
    if not isinstance(name_value, str) or not isinstance(pin, str):
        return _error("name and pin must be text")
    name = name_value.strip()
    if not name or len(name) > 128 or not pin or len(pin) > 128:
        return _error("name and a PIN/passphrase of at most 128 characters are required")
    try:
        with login_gate.admit():
            session = login_operator(name, pin)
    except LoginBusy as exc:
        response = jsonify(ok=False,error=str(exc))
        response.headers["Retry-After"] = str(exc.retry_after)
        return response, 429
    except (SessionCapacity,sqlite3.Error,OSError):
        return _error("Local session storage unavailable or at capacity.",status_code=503)
    if not session:
        return _error("Invalid credentials", status_code=403)
    return _ok(session=session, capabilities=operator_capabilities(session.get("name")))


@app.route("/api/auth/logout", methods=["POST"])
def api_auth_logout():
    token = str(request.headers.get("X-Operator-Token", "")).strip()
    if not token:
        return _error("Missing operator token", status_code=400)
    try:
        if not logout_operator(token):
            return _error("Session not found", status_code=404)
    except (sqlite3.Error,OSError):
        return _error("Session storage unavailable.",status_code=503)
    return _ok(logged_out=True)


@app.route("/api/auth/session")
def api_auth_session():
    token = str(request.headers.get("X-Operator-Token", "")).strip()
    session = get_session(token) if token else None
    if not session:
        return _error("Sign in required.",status_code=401)
    # This endpoint reports only the requesting session; owner/admin can inspect
    # aggregate status through the existing restricted network endpoint.
    return _ok(session=session)


@app.route("/api/events/replay")
def api_events_replay():
    try:
        limit = _parse_int(_query("limit", 200), 200)
        group_by = _query("group_by", "minute") or "minute"
        return _ok(timeline=replay_timeline(limit=limit, group_by=group_by))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/cameras/<camera_name>/capture", methods=["POST"])
def api_camera_capture(camera_name: str):
    try:
        return _ok(camera=capture_snapshot(camera_name))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/operator/capabilities")
def api_operator_capabilities():
    try:
        operator = _operator_from_request()
        name = _query("name", "") or operator.get("name") or None
        return _ok(result=operator_capabilities(name))
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/operator/activate", methods=["POST"])
def api_operator_activate():
    name = str(_body_value("name", "")).strip()
    if not name:
        return _error("name is required")
    try:
        session_start(name)
        session_set_active(name)
        return _ok(operator=current_operator(), capabilities=operator_capabilities(name), auth_summary=auth_session_summary())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/approvals")
def api_approvals():
    try:
        status = _query("status", "") or None
        return _ok(items=list_approvals(status=status, limit=_parse_int(_query("limit", 100), 100)), summary=approval_summary())
    except Exception as exc:
        return _error(str(exc), status_code=500)


@app.route("/api/approvals/<approval_id>/approve", methods=["POST"])
def api_approve(approval_id: str):
    operator = _operator_from_request()
    if capabilities_for_role(operator.get("role", "unknown")).get("direct") is None:
        return _error("Unable to resolve operator", status_code=400)
    if operator.get("role") not in {"owner", "admin"}:
        return _error("Only owner/admin can approve", status_code=403)
    item = approve_request(approval_id, approver=operator.get("name") or operator.get("role"), note=str(_body_value("note", "")).strip())
    if not item:
        return _error("Approval not found", status_code=404)
    return _ok(approval=item)


@app.route("/api/approvals/<approval_id>/reject", methods=["POST"])
def api_reject(approval_id: str):
    operator = _operator_from_request()
    if operator.get("role") not in {"owner", "admin"}:
        return _error("Only owner/admin can reject", status_code=403)
    item = reject_request(approval_id, approver=operator.get("name") or operator.get("role"), note=str(_body_value("note", "")).strip())
    if not item:
        return _error("Approval not found", status_code=404)
    return _ok(approval=item)


@app.route("/api/cameras")
def api_cameras():
    try:
        items = list_cameras()
        tiles = []
        for camera in items:
            tiles.append({
                "name": camera.get("name"),
                "label": camera.get("label") or camera.get("name"),
                "zone": camera.get("zone"),
                "enabled": bool(camera.get("enabled", True)),
                "stream_url": camera.get("stream_url"),
                "snapshot_url": camera.get("snapshot_url"),
                "type": camera.get("type"),
                "notes": camera.get("notes"),
                "capture_mode": camera.get("capture_mode"),
                "last_capture_at_iso": camera.get("last_capture_at_iso"),
            })
        return _ok(items=tiles)
    except Exception as exc:
        return _error(str(exc), status_code=500)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Jarvis dashboard")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--open-browser", action="store_true")
    parser.add_argument("--bench-usb", action="store_true", help="Offer browser USB access for the C3M1 RGB bench only")
    args = parser.parse_args()
    if args.host not in ("127.0.0.1", "localhost") or args.debug:
        parser.error("Dashboard is localhost-only; debug mode is disabled.")
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a local dashboard port from 1024 to 65535.")
    app.config["BENCH_USB"] = args.bench_usb
    if args.open_browser:
        from werkzeug.serving import make_server
        # Bind successfully before opening an operator login in the default browser.
        with make_server("127.0.0.1", args.port, app, threaded=True) as server:
            url = f"http://127.0.0.1:{server.server_port}/"
            print(f"JARVIS is listening on {url} (Ctrl+C to stop).", flush=True)
            Thread(target=webbrowser.open, args=(url,), daemon=True).start()
            server.serve_forever()
    else:
        app.run(host="127.0.0.1", port=args.port, debug=False, use_reloader=False)
