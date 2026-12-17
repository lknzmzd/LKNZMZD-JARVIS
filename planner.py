import re
from jarvis.intelligence.ai_planner import generate_ai_plan


def split_into_steps(command: str) -> list[str]:
    text = command.strip()

    replacements = [
        (" and then ", " | "),
        (" then ", " | "),
        (" after that ", " | "),
        (" after that,", " | "),
        ("; ", " | "),
        (", then ", " | "),
    ]

    for old, new in replacements:
        text = text.replace(old, new)

    parts = [part.strip() for part in text.split("|") if part.strip()]
    return parts if parts else [command.strip()]


def _looks_like_translation_request(text: str) -> bool:
    s = str(text or "").lower().strip()
    if not s:
        return False
    prefixes = (
        "translate ",
        "can you translate ",
        "could you translate ",
        "please translate ",
        "how do you say ",
        "what is the translation of ",
        "translate this ",
    )
    contains = (
        " translate ",
        "translation",
        " in russian",
        " to russian",
        " in spanish",
        " to spanish",
        " in french",
        " to french",
        " in german",
        " to german",
        " in turkish",
        " to turkish",
        " in azerbaijani",
        " to azerbaijani",
        " in arabic",
        " to arabic",
        " in chinese",
        " to chinese",
        " in japanese",
        " to japanese",
        " in italian",
        " to italian",
        " in portuguese",
        " to portuguese",
    )
    return s.startswith(prefixes) or any(token in s for token in contains)


def classify_step(step: str) -> str:
    s = step.lower().strip()

    if any(x in s for x in [
        "agent runtime",
        "runtime spine",
        "dry run agent",
        "plan agent",
        "run agent",
        "execute agent",
        "recent agent executions",
        "execution history",
        "last execution",
        "bootstrap status",
        "safe executor status",
        "config status",
        "search all memory",
        "memory index",
        "indexed memory",
        "plugins",
        "plugin list",
        "run plugin",
    ]):
        return "agent_runtime"

    if any(x in s for x in [
        "build execution graph",
        "show execution graph",
        "execute execution graph",
        "show execution trace",
        "build and execute graph",
        "fusion status",
        "show fused decision",
        "show fused mode",
        "show fused lighting",
        "show fused observer",
    ]):
        return "decision_fusion"

    if any(x in s for x in [
        "context adaptation status",
        "enable context adaptation",
        "disable context adaptation",
        "enable contextual auto apply",
        "disable contextual auto apply",
        "show context adaptation",
        "show active contextual preferences",
        "show contextual preferences",
        "promote contextual preferences",
    ]):
        return "context_adaptation"

    if any(x in s for x in [
        "habit status",
        "enable habit learning",
        "disable habit learning",
        "enable adaptive auto apply",
        "disable adaptive auto apply",
        "show habits",
        "show learned habits",
        "show active learned habits",
        "promote learned preferences",
    ]):
        return "habits"

    if any(x in s for x in [
        "list preferences",
        "show preferences",
        "active preferences",
        "apply preferences",
        "set preference",
        "user preferences",
    ]):
        return "preferences"

    if any(x in s for x in [
        "start session",
        "end session",
        "set active user",
        "active user",
        "last operator",
        "present users",
        "session status",
        "show session",
        "touch session",
    ]):
        return "session_presence"

    if any(x in s for x in [
        "list identities",
        "show identity",
        "add identity",
        "deactivate identity",
        "activate identity",
        "check permission",
        "role permissions",
        "identity permissions",
    ]):
        return "identity"

    if any(x in s for x in [
        "recovery status",
        "enable recovery",
        "disable recovery",
        "recovery log",
        "self healing",
        "fallback layer",
    ]):
        return "recovery"

    if any(x in s for x in [
        "why did",
        "why was",
        "explain last action",
        "explain last blocked action",
        "show audit log",
        "clear audit log",
        "explain action",
    ]):
        return "explanations"

    if any(x in s for x in [
        "policy status",
        "enable policy",
        "disable policy",
        "policy check",
        "device policy",
    ]):
        return "policy"

    if any(x in s for x in [
        "routines status",
        "routine status",
        "enable routines",
        "disable routines",
        "run routines",
        "run routine",
        "active routines",
        "schedule status",
    ]):
        return "routines"

    if any(x in s for x in [
        "behavior run",
        "run behavior",
        "behavior status",
        "recommended behavior",
        "observer behavior",
        "manual behavior idle",
        "manual behavior focus",
        "manual behavior alert",
        "manual behavior scan",
    ]):
        return "behavior"

    if any(x in s for x in [
        "occupancy update",
        "update room state",
        "room state",
        "room occupied",
        "is room occupied",
        "occupancy status",
        "occupancy summary",
        "room notes",
    ]):
        return "occupancy"

    if any(x in s for x in [
        "unlock door",
        "lock door",
        "lock the door",
        "authorize",
        "remember person",
        "who do you know",
        "list known people",
        "check door camera",
        "recognize from door camera",
    ]):
        return "door"

    if any(x in s for x in [
        "enable security",
        "arm security",
        "disable security",
        "disarm security",
        "security status",
        "security mode",
        "security alerts",
        "show security alerts",
        "clear security alerts",
        "check failed access",
        "security summary",
    ]):
        return "security"

    if any(x in s for x in [
        "turn on lights",
        "turn off lights",
        "lights on",
        "lights off",
    ]):
        return "lighting"

    if any(x in s for x in [
        "start autonomy",
        "enable autonomy",
        "stop autonomy",
        "disable autonomy",
        "autonomy status",
    ]):
        return "autonomy"

    if any(x in s for x in [
        "connect hardware",
        "disconnect hardware",
        "hardware status",
        "ping hardware",
    ]):
        return "hardware"

    if any(x in s for x in [
        "switch to ",
        "set mode to ",
        "current mode",
        "what mode are you in",
    ]):
        return "mode"

    if any(x in s for x in [
        "set active project to ",
        "switch to project ",
        "current project",
        "what is my active project",
    ]):
        return "project"

    if _looks_like_translation_request(s):
        return "brain"

    if any(x in s for x in [
        "intelligence status",
        "analyze command",
        "explain command",
        "rewrite command",
        "fix command",
        "suggest next",
        "next action",
        "what should i do next",
        "plan task",
        "smart plan",
    ]):
        return "intelligence"

    if any(x in s for x in [
        "tool intelligence",
        "recommend tool",
        "recommend tools",
        "search tools",
        "tool status",
        "model router",
        "workflow status",
        "build workflow",
        "plan workflow",
    ]):
        return "tool_intelligence"

    if any(x in s for x in [
        "calculate ", "calc ", "convert ", "random password", "generate password",
        "system info", "battery", "local ip", "ip address", "roll dice", "coin flip",
        "random number", "uuid", "hash ", "sha256", "md5",
    ]):
        return "utility"

    if any(x in s for x in [
        "open website", "open site", "visit ", "search web", "google ", "web search",
        "wikipedia", "wiki ", "open folder", "open file", "open path",
        "list folder", "list files", "find file", "file summary", "folder summary",
        "make folder", "create folder", "write note", "organize preview",
        "tell me a joke", "random joke", "random fact", "quote", "motivate",
    ]):
        return "utility"

    if (
        s.startswith("ask jarvis ")
        or s.startswith("think about ")
        or s.startswith((
            "who is ", "who was ", "who are ",
            "what is ", "what are ", "what was ",
            "why ", "how ", "when ", "where ",
            "tell me about ", "explain ", "compare ", "summarize ",
        ))
        or s in {"what can you do", "what can you do right now", "help", "help me"}
        or s.endswith("?")
    ):
        if re.search(r"^what\s+is\s+[-+*/().,%\d\s]+$", s):
            return "utility"
        return "brain"

    if any(x in s for x in [
        "knowledge status",
        "knowledge summary",
        "search knowledge",
        "local knowledge",
        "answer knowledge",
        "ask knowledge",
    ]):
        return "knowledge"

    if any(x in s for x in [
        "semantic memory",
        "recall memory",
        "search memory",
        "remember insight",
        "remember fact",
        "brain status",
        "jarvis brain",
        "skill registry",
        "list skills",
        "what skills",
    ]):
        return "memory"

    return "general"


def _extract_after_prefix(step_text: str, prefix: str) -> str:
    s = step_text.strip()
    if s.lower().startswith(prefix.lower()):
        return s[len(prefix):].strip()
    return ""


def infer_action(step_text: str, step_type: str) -> str:
    s = step_text.lower().strip()

    if step_type == "mode":
        if "current mode" in s or "what mode are you in" in s:
            return "get_mode"
        return "set_mode"

    if step_type == "project":
        if "current project" in s or "what is my active project" in s:
            return "get_active_project"
        return "set_active_project"

    if step_type == "intelligence":
        if "intelligence status" in s:
            return "intelligence_status"
        if "rewrite command" in s or "fix command" in s:
            return "intelligence_rewrite"
        if "suggest next" in s or "next action" in s or "what should i do next" in s:
            return "intelligence_suggest"
        if "plan task" in s or "smart plan" in s:
            return "intelligence_plan"
        return "intelligence_analyze"

    if step_type == "tool_intelligence":
        if "tool status" in s or "tool intelligence" in s:
            return "tool_intelligence_status"
        if "recommend tool" in s or "recommend tools" in s:
            return "recommend_tools"
        if "search tools" in s:
            return "search_tools"
        if "model router" in s:
            return "model_router_status"
        if "workflow status" in s:
            return "workflow_status"
        if "build workflow" in s or "plan workflow" in s:
            return "build_workflow"
        return "tool_intelligence_execute"

    if step_type == "utility":
        return "tool_intelligence_execute"


    if step_type == "agent_runtime":
        if "agent runtime" in s or "runtime spine" in s:
            return "agent_runtime_status"
        if "search all memory" in s or "memory index" in s or "indexed memory" in s:
            return "memory_index_search"
        if "plugin list" in s or s == "plugins" or s == "plugin registry":
            return "plugin_list"
        if "run plugin" in s:
            return "plugin_run"
        if "dry run agent" in s or "plan agent" in s:
            return "agent_plan"
        if "run agent" in s or "execute agent" in s:
            return "agent_execute"
        return "agent_runtime_status"

    if step_type == "brain":
        return "brain_think"

    if step_type == "knowledge":
        if "knowledge status" in s or "knowledge summary" in s:
            return "knowledge_status"
        if "search knowledge" in s or "local knowledge" in s:
            return "knowledge_search"
        return "knowledge_answer"

    if step_type == "memory":
        if "brain status" in s or "jarvis brain" in s:
            return "brain_status"
        if "skill registry" in s or "list skills" in s or "what skills" in s:
            return "skill_registry"
        if "recall memory" in s or "search memory" in s or "semantic memory" in s:
            return "search_semantic_memory"
        if "remember insight" in s or "remember fact" in s:
            return "remember_semantic_fact"
        return "memory_command"

    if step_type == "door":
        if "unlock door" in s:
            return "unlock_door"
        if "lock" in s:
            return "lock_door"
        if "authorize" in s:
            return "authorize_person"
        if "remember person" in s:
            return "remember_person"
        if "list known people" in s or "who do you know" in s:
            return "list_known_people"
        if "check door camera" in s or "recognize from door camera" in s:
            return "check_door_camera"
        if "show known person" in s:
            return "show_known_person"
        return "door_command"

    if step_type == "security":
        if "clear security alerts" in s:
            return "clear_security_alerts"
        if "show security alerts" in s or "security alerts" in s:
            return "security_alerts"
        if "security status" in s or "security mode" in s:
            return "security_status"
        if "security summary" in s:
            return "security_summary"
        if "check failed access" in s:
            return "check_failed_access"
        if "enable security" in s or "arm security" in s:
            return "enable_security"
        if "disable security" in s or "disarm security" in s:
            return "disable_security"
        return "security_command"

    if step_type == "lighting":
        if "turn on lights" in s or "lights on" in s:
            return "lights_on"
        if "turn off lights" in s or "lights off" in s:
            return "lights_off"
        return "lighting_command"

    if step_type == "autonomy":
        if "start autonomy" in s or "enable autonomy" in s:
            return "start_autonomy"
        if "stop autonomy" in s or "disable autonomy" in s:
            return "stop_autonomy"
        if "autonomy status" in s:
            return "autonomy_status"
        return "autonomy_command"

    if step_type == "hardware":
        if "connect hardware" in s:
            return "connect_hardware"
        if "disconnect hardware" in s:
            return "disconnect_hardware"
        if "hardware status" in s:
            return "hardware_status"
        if "ping hardware" in s:
            return "ping_hardware"
        return "hardware_command"

    if step_type == "occupancy":
        if "update room state" in s or "occupancy update" in s:
            return "occupancy_update"
        if "occupancy summary" in s:
            return "occupancy_summary"
        if "room notes" in s:
            return "room_notes"
        if "occupancy status" in s or "room state" in s:
            return "occupancy_status"
        if "is room occupied" in s or "room occupied" in s:
            return "room_occupied"
        return "occupancy_command"

    if step_type == "behavior":
        if "manual behavior idle" in s:
            return "behavior_idle"
        if "manual behavior focus" in s:
            return "behavior_focus"
        if "manual behavior alert" in s:
            return "behavior_alert"
        if "manual behavior scan" in s:
            return "behavior_scan"
        if "recommended behavior" in s or "behavior status" in s:
            return "behavior_status"
        if "run behavior" in s or "behavior run" in s or "observer behavior" in s:
            return "run_behavior"
        return "behavior_command"

    if step_type == "routines":
        if "enable routines" in s:
            return "enable_routines"
        if "disable routines" in s:
            return "disable_routines"
        if "run routines" in s or "run routine" in s:
            return "run_routines"
        if "active routines" in s:
            return "active_routines"
        if "schedule status" in s or "routine status" in s or "routines status" in s:
            return "routines_status"
        return "routines_command"

    if step_type == "policy":
        if "enable policy" in s:
            return "enable_policy"
        if "disable policy" in s:
            return "disable_policy"
        if "policy status" in s or "device policy" in s:
            return "policy_status"
        if "policy check" in s:
            return "policy_check"
        return "policy_command"

    if step_type == "explanations":
        if "show audit log" in s:
            return "show_audit_log"
        if "clear audit log" in s:
            return "clear_audit_log"
        if "explain last action" in s:
            return "explain_last_action"
        if "explain last blocked action" in s or "why was that blocked" in s:
            return "explain_last_blocked"
        if "why did" in s or "why was" in s or "explain action" in s:
            return "explain_action"
        return "explanations_command"

    if step_type == "recovery":
        if "enable recovery" in s:
            return "enable_recovery"
        if "disable recovery" in s:
            return "disable_recovery"
        if "recovery status" in s or "self healing" in s or "fallback layer" in s:
            return "recovery_status"
        if "recovery log" in s:
            return "recovery_log"
        return "recovery_command"

    if step_type == "identity":
        if "list identities" in s:
            return "list_identities"
        if "show identity" in s:
            return "show_identity"
        if "add identity" in s:
            return "add_identity"
        if "deactivate identity" in s:
            return "deactivate_identity"
        if "activate identity" in s:
            return "activate_identity"
        if "check permission" in s:
            return "check_permission"
        if "role permissions" in s or "identity permissions" in s:
            return "role_permissions"
        return "identity_command"

    if step_type == "session_presence":
        if "start session" in s:
            return "start_session"
        if "end session" in s:
            return "end_session"
        if "touch session" in s:
            return "touch_session"
        if "set active user" in s:
            return "set_active_user"
        if "session status" in s:
            return "session_status"
        if "show session" in s:
            return "show_session"
        if "present users" in s:
            return "present_users"
        if "last operator" in s:
            return "last_operator"
        if "active user" in s:
            return "active_user"
        return "session_command"

    if step_type == "preferences":
        if "list preferences" in s or "user preferences" in s:
            return "list_preferences"
        if "show preferences" in s:
            return "show_preferences"
        if "active preferences" in s:
            return "active_preferences"
        if "apply preferences" in s:
            return "apply_preferences"
        if "set preference" in s:
            return "set_preference"
        return "preferences_command"

    if step_type == "habits":
        if "habit status" in s:
            return "habit_status"
        if "enable habit learning" in s:
            return "enable_habit_learning"
        if "disable habit learning" in s:
            return "disable_habit_learning"
        if "enable adaptive auto apply" in s:
            return "enable_habit_auto_apply"
        if "disable adaptive auto apply" in s:
            return "disable_habit_auto_apply"
        if "show active learned habits" in s:
            return "show_active_habits"
        if "show learned habits" in s:
            return "show_user_habits"
        if "show habits" in s:
            return "show_habits"
        if "promote learned preferences" in s:
            return "promote_learned_preferences"
        return "habits_command"

    if step_type == "context_adaptation":
        if "context adaptation status" in s:
            return "context_adaptation_status"
        if "enable context adaptation" in s:
            return "enable_context_adaptation"
        if "disable context adaptation" in s:
            return "disable_context_adaptation"
        if "enable contextual auto apply" in s:
            return "enable_contextual_auto_apply"
        if "disable contextual auto apply" in s:
            return "disable_contextual_auto_apply"
        if "show active contextual preferences" in s:
            return "show_active_contextual_preferences"
        if "show contextual preferences" in s:
            return "show_contextual_preferences"
        if "show context adaptation" in s:
            return "show_context_adaptation"
        if "promote contextual preferences" in s:
            return "promote_contextual_preferences"
        return "context_adaptation_command"

    if step_type == "decision_fusion":
        if "fusion status" in s:
            return "fusion_status"
        if "show fused decision" in s:
            return "show_fused_decision"
        if "show fused mode" in s:
            return "show_fused_mode"
        if "show fused lighting" in s:
            return "show_fused_lighting"
        if "show fused observer" in s:
            return "show_fused_observer"
        if "build and execute graph" in s:
            return "build_and_execute_graph"
        if "build execution graph" in s:
            return "build_execution_graph"
        if "show execution graph" in s:
            return "show_execution_graph"
        if "execute execution graph" in s:
            return "execute_execution_graph"
        if "show execution trace" in s:
            return "show_execution_trace"
        return "decision_fusion_command"

    return "general_command"


def infer_args(step_text: str, step_type: str, action: str) -> dict:
    if step_type == "agent_runtime":
        text = step_text.strip()
        lowered = text.lower()
        if action == "agent_plan":
            for prefix in ("dry run agent ", "plan agent "):
                if lowered.startswith(prefix):
                    return {"command": text[len(prefix):].strip()}
            return {"command": text}
        if action == "agent_execute":
            approved = "approved" in lowered
            for prefix in ("run agent approved ", "execute agent approved ", "run agent ", "execute agent "):
                if lowered.startswith(prefix):
                    return {"command": text[len(prefix):].strip(), "approved": approved}
            return {"command": text, "approved": approved}
        if action == "memory_index_search":
            for prefix in ("search all memory ", "memory index search ", "search indexed memory ", "memory index context "):
                if lowered.startswith(prefix):
                    return {"query": text[len(prefix):].strip()}
            return {"query": text}
        if action == "plugin_run":
            if lowered.startswith("run plugin "):
                return {"name": text[len("run plugin "):].strip()}
            return {"name": text}

    s = step_text.strip()
    lower = s.lower()

    args = {
        "raw_text": step_text,
        "domain": step_type,
    }

    if action in {"tool_intelligence_execute", "recommend_tools", "search_tools", "build_workflow", "model_router_status", "workflow_status", "tool_intelligence_status", "intelligence_status", "intelligence_analyze", "intelligence_rewrite", "intelligence_suggest", "intelligence_plan"}:
        args["command"] = s
        args["query"] = s
        return args

    if action == "brain_think":
        value = _extract_after_prefix(s, "ask jarvis ") or _extract_after_prefix(s, "think about ")
        args["query"] = value or s
        return args

    if action == "set_mode":
        mode = _extract_after_prefix(s, "switch to ")
        if not mode:
            mode = _extract_after_prefix(s, "set mode to ")
        mode = mode.replace(" mode", "").strip()
        if mode:
            args["mode"] = mode
        return args

    if action == "set_active_project":
        project = _extract_after_prefix(s, "set active project to ")
        if not project:
            project = _extract_after_prefix(s, "switch to project ")
        if project:
            args["project"] = project
        return args

    if action == "remember_semantic_fact":
        value = _extract_after_prefix(s, "remember insight ") or _extract_after_prefix(s, "remember fact ")
        args["text"] = value or s
        args["tags"] = ["operator"]
        return args

    if action == "search_semantic_memory":
        value = _extract_after_prefix(s, "recall memory ") or _extract_after_prefix(s, "search memory ") or _extract_after_prefix(s, "semantic memory ")
        args["query"] = value or s
        args["limit"] = 5
        return args

    if action in {"authorize_person", "remember_person", "activate_identity", "deactivate_identity", "start_session", "touch_session", "end_session", "set_active_user", "show_session", "show_identity", "show_preferences", "show_user_habits", "promote_learned_preferences"}:
        prefixes = [
            "authorize ",
            "remember person ",
            "activate identity ",
            "deactivate identity ",
            "start session ",
            "touch session ",
            "end session ",
            "set active user ",
            "show session ",
            "show identity ",
            "show preferences ",
            "show learned habits ",
            "promote learned preferences ",
        ]
        for prefix in prefixes:
            value = _extract_after_prefix(s, prefix)
            if value:
                args["name"] = value
                return args
        return args

    if action == "unlock_door":
        value = _extract_after_prefix(s, "unlock door for ")
        if value:
            args["name"] = value
        return args

    if action == "enable_security":
        if "away" in lower:
            args["mode"] = "armed_away"
        elif "night" in lower:
            args["mode"] = "armed_night"
        else:
            args["mode"] = "armed_home"
        return args

    if action == "policy_check":
        value = _extract_after_prefix(s, "policy check ")
        if value:
            args["action_name"] = value
        return args

    if action == "check_permission":
        value = _extract_after_prefix(s, "check permission ")
        if " for " in value:
            permission_name, identity_name = value.split(" for ", 1)
            args["permission_name"] = permission_name.strip()
            args["identity_name"] = identity_name.strip()
        return args

    if action == "role_permissions":
        value = _extract_after_prefix(s, "role permissions ")
        if value:
            args["role"] = value
        return args

    if action == "set_preference":
        value = _extract_after_prefix(s, "set preference ")
        if " for " in value and " to " in value:
            field_part, remainder = value.split(" for ", 1)
            name_part, value_part = remainder.split(" to ", 1)
            args["field"] = field_part.strip()
            args["name"] = name_part.strip()
            args["value"] = value_part.strip()
        return args

    if action in {"scan_camera"}:
        if "room camera" in lower:
            args["camera_name"] = "room_camera"
        elif "door camera" in lower:
            args["camera_name"] = "door_camera"
        elif "desk camera" in lower:
            args["camera_name"] = "desk_camera"
        return args

    if action in {"recent_presence", "presence_by_zone", "presence_by_camera"}:
        args["hours"] = 3.0
        return args

    if action in {"describe_zone", "zone_heatmap"}:
        prefix = "describe zone " if action == "describe_zone" else "zone heatmap "
        value = _extract_after_prefix(s, prefix)
        if value:
            args["zone"] = value
        return args

    if action in {"object_heatmap", "usual_location"}:
        prefix = "heatmap for " if action == "object_heatmap" else "usual location "
        value = _extract_after_prefix(s, prefix)
        if value:
            args["object_name"] = value
        return args

    if action in {"where_is_tracked", "tracked_history", "tracked_confidence", "tracked_likely_location", "tracked_movement"}:
        prefixes = {
            "where_is_tracked": "where is tracked ",
            "tracked_history": "tracked history ",
            "tracked_confidence": "tracked confidence ",
            "tracked_likely_location": "tracked likely location ",
            "tracked_movement": "tracked movement ",
        }
        value = _extract_after_prefix(s, prefixes[action])
        if value:
            args["name"] = value
        return args

    if action == "add_identity":
        value = _extract_after_prefix(s, "add identity ")
        if " as " in value:
            name, role = value.split(" as ", 1)
            args["name"] = name.strip()
            args["role"] = role.strip()
        return args

    if action == "explain_action":
        value = _extract_after_prefix(s, "explain action ")
        if value:
            args["action_name"] = value
        return args

    return args


def infer_output_key(step_text: str, step_type: str, action: str) -> str | None:
    if action in {"hardware_status", "ping_hardware", "connect_hardware"}:
        return "hardware_state"

    if action in {"security_status", "security_summary"}:
        return "security_state"

    if action in {"autonomy_status", "start_autonomy", "stop_autonomy"}:
        return "autonomy_state"

    if action in {"occupancy_status", "occupancy_summary", "room_occupied"}:
        return "room_state"

    if action in {"active_user", "present_users", "session_status", "show_session"}:
        return "session_state"

    if action in {"list_identities", "show_identity", "check_permission"}:
        return "identity_state"

    if action in {"list_preferences", "show_preferences", "active_preferences"}:
        return "preferences_state"

    if action in {"remember_semantic_fact", "search_semantic_memory", "brain_status", "skill_registry"}:
        return "memory_state"

    if action == "brain_think":
        return "brain_response"

    if action in {"habit_status", "show_habits", "show_user_habits", "show_active_habits"}:
        return "habit_state"

    if action in {
        "context_adaptation_status",
        "show_context_adaptation",
        "show_active_contextual_preferences",
        "show_contextual_preferences",
    }:
        return "context_state"

    if action in {
        "fusion_status",
        "show_fused_decision",
        "show_fused_mode",
        "show_fused_lighting",
        "show_fused_observer",
        "build_execution_graph",
        "show_execution_graph",
        "execute_execution_graph",
        "show_execution_trace",
        "build_and_execute_graph",
    }:
        return "fusion_state"

    return None


def infer_continue_on_error(step_text: str, step_type: str, action: str) -> bool:
    non_critical_actions = {
        "get_mode",
        "get_active_project",
        "hardware_status",
        "ping_hardware",
        "security_status",
        "security_summary",
        "occupancy_status",
        "occupancy_summary",
        "room_notes",
        "room_occupied",
        "behavior_status",
        "routines_status",
        "active_routines",
        "policy_status",
        "recovery_status",
        "recovery_log",
        "show_audit_log",
        "fusion_status",
        "show_execution_trace",
        "show_fused_decision",
        "show_fused_mode",
        "show_fused_lighting",
        "show_fused_observer",
        "list_preferences",
        "show_preferences",
        "active_preferences",
        "habit_status",
        "show_habits",
        "show_user_habits",
        "show_active_habits",
        "context_adaptation_status",
        "show_context_adaptation",
        "show_active_contextual_preferences",
        "show_contextual_preferences",
        "list_identities",
        "show_identity",
        "active_user",
        "present_users",
        "session_status",
        "show_session",
        "security_alerts",
        "list_known_people",
        "check_door_camera",
        "room_map_summary",
        "describe_zone",
        "object_heatmap",
        "zone_heatmap",
        "usual_location",
        "list_heatmap_objects",
        "list_heatmap_zones",
        "list_tracked_objects",
        "where_is_tracked",
        "tracked_history",
        "tracked_confidence",
        "tracked_likely_location",
        "tracked_movement",
    }

    return action in non_critical_actions


def infer_skip_if(step_text: str, step_type: str, action: str) -> dict | None:
    if action == "connect_hardware":
        return {"hardware_state": "connected"}

    return None


def infer_depends_on(step_text: str, step_type: str, action: str) -> list[str]:
    depends_on = []

    if action in {"unlock_door", "lock_door"}:
        depends_on.append("hardware_state")

    return depends_on


def build_step(step_text: str, step_number: int) -> dict:
    step_type = classify_step(step_text)
    action = infer_action(step_text, step_type)

    return {
        "step_number": step_number,
        "text": step_text,
        "type": step_type,
        "action": action,
        "args": infer_args(step_text, step_type, action),
        "output_key": infer_output_key(step_text, step_type, action),
        "continue_on_error": infer_continue_on_error(step_text, step_type, action),
        "depends_on": infer_depends_on(step_text, step_type, action),
        "skip_if": infer_skip_if(step_text, step_type, action),
    }


def build_rule_plan(command: str) -> list[dict]:
    steps = split_into_steps(command)
    return [
        build_step(step_text=step, step_number=i)
        for i, step in enumerate(steps, start=1)
    ]


def should_use_ai_planner(command: str, rule_plan: list[dict]) -> bool:
    lowered = command.lower().strip()

    # Direct questions and explicit brain prompts should go straight to the
    # Jarvis brain. Letting the AI planner rewrite them can turn a simple
    # question into abstract steps that no local tool can route.
    if len(rule_plan) == 1 and rule_plan[0].get("action") == "brain_think":
        return False

    complex_markers = [
        "if ",
        "unless ",
        "otherwise ",
        "based on ",
        "depending on ",
        "figure out ",
        "decide ",
        "check whether ",
        "and if ",
    ]

    if any(marker in lowered for marker in complex_markers):
        return True

    if len(rule_plan) >= 3:
        return True

    if all(step["type"] == "general" for step in rule_plan):
        return True

    return False


def normalize_ai_plan(ai_plan) -> list[dict]:
    if not isinstance(ai_plan, list):
        return []

    normalized = []

    for i, item in enumerate(ai_plan, start=1):
        if isinstance(item, dict):
            step_text = item.get("step") or item.get("text") or ""
            step_type = item.get("type")
            action = item.get("action")
            args = item.get("args", {})
            output_key = item.get("output_key")
            continue_on_error = item.get("continue_on_error")
            depends_on = item.get("depends_on")
            skip_if = item.get("skip_if")
        else:
            step_text = str(item).strip()
            step_type = None
            action = None
            args = {}
            output_key = None
            continue_on_error = None
            depends_on = None
            skip_if = None

        if not step_text:
            continue

        final_type = step_type or classify_step(step_text)
        final_action = action or infer_action(step_text, final_type)

        normalized.append({
            "step_number": i,
            "text": step_text,
            "type": final_type,
            "action": final_action,
            "args": args if isinstance(args, dict) and args else infer_args(step_text, final_type, final_action),
            "output_key": output_key if output_key is not None else infer_output_key(step_text, final_type, final_action),
            "continue_on_error": (
                continue_on_error
                if isinstance(continue_on_error, bool)
                else infer_continue_on_error(step_text, final_type, final_action)
            ),
            "depends_on": depends_on if isinstance(depends_on, list) else infer_depends_on(step_text, final_type, final_action),
            "skip_if": skip_if if isinstance(skip_if, dict) else infer_skip_if(step_text, final_type, final_action),
        })

    return normalized


def make_plan(command: str) -> list[dict]:
    original_command = command
    try:
        from jarvis.intelligence.intelligence_engine import rewrite_command
        rewritten = rewrite_command(command).get("rewritten") or command
        # Use repaired commands for common typos only; do not rewrite complex commands away from user intent.
        if rewritten and rewritten != command and any(x in command.lower() for x in ("pay music", "spoitfy", "camara", "remeber", "calcuate")):
            command = rewritten
    except Exception:
        command = original_command

    rule_plan = build_rule_plan(command)

    from jarvis.intelligence.ai_privacy import classify_privacy
    if classify_privacy(command)["private"] or not should_use_ai_planner(command, rule_plan):
        return rule_plan

    try:
        ai_plan = generate_ai_plan(command)
        converted = normalize_ai_plan(ai_plan)
        return converted if converted else rule_plan
    except Exception:
        return rule_plan