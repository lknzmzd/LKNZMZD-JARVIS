from __future__ import annotations

from typing import Callable, Dict, List, Optional, Union, Any

from planner import make_plan
from events import emit_event
from jarvis.intelligence.agent_brain import brain_status, think
from jarvis.memory.semantic_memory import remember_fact, search_memory, semantic_memory_summary, format_memory_results
from skill_registry import format_registry, registry_summary
from jarvis.intelligence.tool_intelligence import (
    run_tool_intelligence,
    tool_intelligence_status,
    recommend_tools,
    search_tools,
    execute_best_tool,
    format_tool_result,
)
from jarvis.intelligence.model_router import model_router_status
from workflow_engine import build_workflow, format_workflow, workflow_status
from jarvis.intelligence.intelligence_engine import (
    analyze_command,
    build_task_plan,
    direct_answer,
    format_analysis,
    intelligence_status,
    rewrite_command,
    smart_offline_answer,
    suggest_next_actions,
)
from jarvis.memory.knowledge_engine import answer_question, search_knowledge, knowledge_status, format_knowledge_hits

from state import get_mode, set_mode, get_active_project, set_active_project
from memory import (
    remember_note,
    get_notes,
    clear_notes,
    get_last_command,
    get_last_response,
    get_last_screenshot,
)
from jarvis.memory.knowledge import list_knowledge, clear_knowledge, save_qa_pair
from hardware import connect_hardware, disconnect_hardware, hardware_status, ping_hardware
from autonomy import start_autonomy, stop_autonomy, autonomy_status
from devices import (
    door_unlock,
    door_lock,
    lights_on,
    lights_off,
    observer_idle,
    observer_focus,
    observer_alert,
    observer_scan,
    observer_blink,
)
from skills.door_access import (
    door_list_known_people,
    door_remember_person,
    door_who_is_known,
    door_recognize_from_camera,
    door_manual_authorize,
    door_unlock_for_authorized_name,
    door_lock_now,
)
from skills.security import (
    security_enable,
    security_disable,
    security_get_status,
    security_list_alerts,
    security_clear_alerts,
    security_check_repeated_failed_access,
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
    identity_show,
    identity_add,
    identity_activate,
    identity_deactivate,
    identity_check_permission,
    identity_role_permissions,
)
from skills.session_presence import (
    session_start,
    session_touch,
    session_end,
    session_set_active,
    session_active_user,
    session_last_operator,
    session_present_users,
    session_show,
    session_status,
)
from skills.preferences import (
    preferences_list,
    preferences_show,
    preferences_set,
    preferences_active,
    preferences_apply_for_active_user,
)
from skills.presence_monitor import (
    presence_scan_camera,
    presence_scan_all_cameras,
    presence_recent,
    presence_by_zone,
    presence_by_camera,
)
from skills.room_map import (
    room_map_summary,
    room_map_describe_zone,
    room_map_object_heatmap,
    room_map_zone_heatmap,
    room_map_object_usual_location,
    room_map_list_heatmap_objects,
    room_map_list_heatmap_zones,
)
from skills.tracked_objects import (
    tracked_list,
    tracked_where_is,
    tracked_history,
    tracked_confidence,
    tracked_likely_location,
    tracked_movement,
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

Handler = Callable[[str], Optional[str]]
ActionHandler = Callable[[Dict[str, object]], Optional[str]]


def normalize_command_text(command: str) -> str:
    return str(command).strip()


def build_step_from_legacy(step_text: str, step_type: str) -> Dict[str, object]:
    return {
        "step_number": 0,
        "text": normalize_command_text(step_text),
        "type": step_type or "general",
        "action": None,
        "args": {},
        "output_key": None,
        "continue_on_error": False,
        "depends_on": [],
        "skip_if": None,
    }


def normalize_step_input(
    step_or_text: Union[Dict[str, object], str],
    step_type: Optional[str] = None,
) -> Dict[str, object]:
    if isinstance(step_or_text, dict):
        step = dict(step_or_text)
        step["text"] = normalize_command_text(str(step.get("text", "")))
        if not step.get("type"):
            step["type"] = step_type or "general"
        if "args" not in step or not isinstance(step.get("args"), dict):
            step["args"] = {}
        if "depends_on" not in step or not isinstance(step.get("depends_on"), list):
            step["depends_on"] = []
        return step

    return build_step_from_legacy(str(step_or_text), step_type or "general")


def _step_text(step: Dict[str, object]) -> str:
    return str(step.get("text", "")).strip()


def _step_action(step: Dict[str, object]) -> str:
    value = step.get("action")
    return str(value).strip().lower() if value else ""


def _step_args(step: Dict[str, object]) -> Dict[str, Any]:
    args = step.get("args", {})
    return dict(args) if isinstance(args, dict) else {}


def _arg_str(args: Dict[str, Any], key: str, default: str = "") -> str:
    value = args.get(key, default)
    return str(value).strip()


def _arg_bool(args: Dict[str, Any], key: str, default: bool = False) -> bool:
    value = args.get(key, default)
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"true", "1", "yes", "on"}


def _emit_router_event(event_type: str, payload: dict, level: str = "info"):
    emit_event(
        event_type,
        payload,
        source="router",
        level=level,
    )


# -----------------------------
# Text handlers
# -----------------------------

def handle_mode_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if t.startswith("switch to "):
        mode = t.replace("switch to ", "").replace(" mode", "").strip()
        set_mode(mode)
        return f"Mode set to {mode}."

    if t.startswith("set mode to "):
        mode = t.replace("set mode to ", "").replace(" mode", "").strip()
        set_mode(mode)
        return f"Mode set to {mode}."

    if "current mode" in t or "what mode are you in" in t:
        return f"Current mode is {get_mode()}."

    return None


def handle_project_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if t.startswith("set active project to "):
        project = command[len("set active project to "):].strip()
        if not project:
            return "Project name is missing."
        set_active_project(project)
        return f"Active project set to {project}."

    if t.startswith("switch to project "):
        project = command[len("switch to project "):].strip()
        if not project:
            return "Project name is missing."
        set_active_project(project)
        return f"Active project set to {project}."

    if "current project" in t or "what is my active project" in t:
        project = get_active_project()
        return f"Active project is {project}." if project else "No active project."

    return None


def handle_memory_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "brain status" in t or "jarvis brain" in t:
        return str(brain_status())

    if "skill registry" in t or "list skills" in t or "what skills" in t:
        return format_registry()

    if t.startswith("remember insight ") or t.startswith("remember fact "):
        note = command.split(" ", 2)[2].strip() if len(command.split(" ", 2)) >= 3 else ""
        if not note:
            return "There is nothing to remember."
        item = remember_fact(note, source="operator", tags=["operator"], importance=0.65)
        return f"Semantic memory saved: {item['text']}"

    if t.startswith("recall memory ") or t.startswith("search memory ") or t.startswith("semantic memory "):
        query = command.split(" ", 2)[2].strip() if len(command.split(" ", 2)) >= 3 else command
        return format_memory_results(search_memory(query, limit=5, min_score=0.01))

    if "semantic memory summary" in t:
        return str(semantic_memory_summary())

    if t.startswith("remember that "):
        note = command[len("remember that "):].strip()
        if not note:
            return "There is nothing to remember."
        remember_note(note)
        return f"I will remember that {note}"

    if t.startswith("remember "):
        note = command[len("remember "):].strip()
        if " on " in t:
            return None
        if not note:
            return "There is nothing to remember."
        remember_note(note)
        return f"I will remember that {note}"

    if "show memory" in t or "what do you remember" in t:
        notes = get_notes()
        if not notes:
            return "Memory is empty."
        return "Memory: " + " | ".join(notes)

    if "clear memory" in t or "forget everything" in t:
        clear_notes()
        return "Memory cleared."

    if "what was my last command" in t:
        last_cmd = get_last_command()
        return f"Last command was: {last_cmd}" if last_cmd else "No last command found."

    if "what was your last response" in t:
        last_resp = get_last_response()
        return f"Last response was: {last_resp}" if last_resp else "No last response found."

    if "what was my last screenshot" in t or "where is my last screenshot" in t:
        shot = get_last_screenshot()
        return f"Last screenshot: {shot}" if shot else "No screenshot found."

    return None


def handle_knowledge_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "list knowledge" in t or "show knowledge" in t:
        items = list_knowledge()
        if not items:
            return "Knowledge base is empty."
        return "Knowledge entries: " + " | ".join(
            f"Q={item['question']} / A={item['answer']}" for item in items
        )

    if "clear knowledge" in t:
        clear_knowledge()
        return "Knowledge cleared."

    if t.startswith("learn this:"):
        content = command[len("learn this:"):].strip()
        if "answer:" not in content.lower():
            return "Use this format: learn this: question answer: answer"
        lower = content.lower()
        idx = lower.find("answer:")
        q = content[:idx].strip()
        a = content[idx + len("answer:"):].strip()
        if not q or not a:
            return "Question or answer is missing."
        save_qa_pair(q, a)
        return "Knowledge saved."

    return None


def handle_hardware_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "connect hardware" in t:
        return connect_hardware()

    if "disconnect hardware" in t:
        return disconnect_hardware()

    if "hardware status" in t:
        return str(hardware_status())

    if "ping hardware" in t:
        return ping_hardware()

    return None


def handle_autonomy_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "start autonomy" in t or "enable autonomy" in t:
        return start_autonomy()

    if "stop autonomy" in t or "disable autonomy" in t:
        return stop_autonomy()

    if "autonomy status" in t:
        return autonomy_status()

    return None


def handle_door_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "list known people" in t or "who do you know" in t:
        return door_list_known_people()

    if t.startswith("remember person "):
        name = command[len("remember person "):].strip()
        if not name:
            return "Person name is missing."
        return door_remember_person(name)

    if t.startswith("unlock door for "):
        name = command[len("unlock door for "):].strip()
        if not name:
            return "Person name is missing."
        return door_unlock_for_authorized_name(name)

    if t.startswith("authorize "):
        name = command[len("authorize "):].strip()
        if not name:
            return "Person name is missing."
        return door_manual_authorize(name)

    if t.startswith("show known person "):
        name = command[len("show known person "):].strip()
        if not name:
            return "Person name is missing."
        return door_who_is_known(name)

    if "recognize from door camera" in t or "check door camera" in t:
        result = door_recognize_from_camera()
        return str(result)

    if t == "unlock door":
        return door_unlock()

    if "lock door" in t or "lock the door" in t:
        return door_lock_now()

    return None


def handle_security_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "arm security away" in t or "enable security away" in t:
        return security_enable("armed_away")

    if "arm security night" in t or "enable security night" in t:
        return security_enable("armed_night")

    if "arm security" in t or "enable security" in t:
        return security_enable("armed_home")

    if "disable security" in t or "disarm security" in t:
        return security_disable()

    if "security status" in t or "security mode" in t:
        return security_get_status()

    if "security alerts" in t or "show security alerts" in t:
        return security_list_alerts()

    if "clear security alerts" in t:
        return security_clear_alerts()

    if "check failed access" in t:
        return security_check_repeated_failed_access()

    if "security summary" in t:
        return security_mode_summary()

    return None


def handle_lighting_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "turn on lights" in t or "lights on" in t:
        return lights_on()

    if "turn off lights" in t or "lights off" in t:
        return lights_off()

    if "focus lights" in t:
        return "Lighting focus preference recorded."

    if "sleep lights" in t:
        return "Lighting sleep preference recorded."

    return None


def handle_behavior_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "run behavior" in t or "behavior run" in t or "observer behavior" in t:
        return behavior_run()

    if "behavior status" in t or "recommended behavior" in t:
        return behavior_get_status()

    if "manual behavior idle" in t:
        return behavior_run_idle()

    if "manual behavior focus" in t:
        return behavior_run_focus()

    if "manual behavior alert" in t:
        return behavior_run_alert()

    if "manual behavior scan" in t:
        return behavior_run_scan()

    if "observer idle" in t:
        return observer_idle()

    if "observer focus" in t:
        return observer_focus()

    if "observer alert" in t:
        return observer_alert(manual_override=True)

    if "observer scan" in t:
        return observer_scan(manual_override=True)

    if "observer blink" in t:
        return observer_blink()

    return None


def handle_routines_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "routines status" in t or "routine status" in t or "schedule status" in t:
        return routines_status()

    if "enable routines" in t:
        return routines_enable()

    if "disable routines" in t:
        return routines_disable()

    if "run routines" in t or "run routine" in t:
        return routines_run_now()

    if "active routines" in t:
        return routines_active_now()

    return None


def handle_policy_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "policy status" in t or "device policy" in t:
        return policy_status()

    if "enable policy" in t:
        return policy_enable()

    if "disable policy" in t:
        return policy_disable()

    if t.startswith("policy check "):
        action_name = command[len("policy check "):].strip()
        return policy_check(action_name) if action_name else "Action name is missing."

    return None


def handle_explanations_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "explain last action" in t:
        return explain_last_action()

    if "explain last blocked action" in t or "why was that blocked" in t:
        return explain_last_blocked_action()

    if "show audit log" in t:
        return show_audit_log()

    if "clear audit log" in t:
        return clear_audit()

    if t.startswith("explain action "):
        action_name = command[len("explain action "):].strip()
        return explain_action(action_name) if action_name else "Action name is missing."

    if t.startswith("why did ") or t.startswith("why was "):
        return explain_last_action()

    return None


def handle_recovery_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "recovery status" in t or "self healing" in t or "fallback layer" in t:
        return recovery_status()

    if "enable recovery" in t:
        return recovery_enable()

    if "disable recovery" in t:
        return recovery_disable()

    if "recovery log" in t:
        return recovery_recent()

    return None


def handle_identity_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "list identities" in t:
        return identity_list()

    if t.startswith("show identity "):
        name = command[len("show identity "):].strip()
        return identity_show(name) if name else "Identity name is missing."

    if t.startswith("add identity "):
        rest = command[len("add identity "):].strip()
        if " as " not in rest:
            return "Use this format: add identity John as guest"
        name, role = rest.split(" as ", 1)
        return identity_add(name.strip(), role.strip())

    if t.startswith("activate identity "):
        name = command[len("activate identity "):].strip()
        return identity_activate(name) if name else "Identity name is missing."

    if t.startswith("deactivate identity "):
        name = command[len("deactivate identity "):].strip()
        return identity_deactivate(name) if name else "Identity name is missing."

    if t.startswith("check permission "):
        rest = command[len("check permission "):].strip()
        if " for " not in rest:
            return "Use this format: check permission door_unlock for Jordan"
        permission_name, identity_name = rest.split(" for ", 1)
        return identity_check_permission(identity_name.strip(), permission_name.strip())

    if t.startswith("role permissions "):
        role = command[len("role permissions "):].strip()
        return identity_role_permissions(role) if role else "Role is missing."

    return None


def handle_session_presence_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if t.startswith("start session "):
        name = command[len("start session "):].strip()
        return session_start(name) if name else "Name is missing."

    if t.startswith("touch session "):
        name = command[len("touch session "):].strip()
        return session_touch(name) if name else "Name is missing."

    if t.startswith("end session "):
        name = command[len("end session "):].strip()
        return session_end(name) if name else "Name is missing."

    if t.startswith("set active user "):
        name = command[len("set active user "):].strip()
        return session_set_active(name) if name else "Name is missing."

    if "active user" in t:
        return session_active_user()

    if "last operator" in t:
        return session_last_operator()

    if "present users" in t:
        return session_present_users()

    if "session status" in t:
        return session_status()

    if t.startswith("show session "):
        name = command[len("show session "):].strip()
        return session_show(name) if name else "Name is missing."

    return None


def handle_preferences_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "list preferences" in t or "user preferences" in t:
        return preferences_list()

    if "active preferences" in t:
        return preferences_active()

    if "apply preferences" in t:
        return preferences_apply_for_active_user()

    if t.startswith("show preferences "):
        name = command[len("show preferences "):].strip()
        return preferences_show(name) if name else "Name is missing."

    if t.startswith("set preference "):
        rest = command[len("set preference "):].strip()
        if " for " not in rest or " to " not in rest:
            return "Use this format: set preference mode for Alex to robotics"
        field_part, remainder = rest.split(" for ", 1)
        name_part, value_part = remainder.split(" to ", 1)
        return preferences_set(name_part.strip(), field_part.strip(), value_part.strip())

    return None


def handle_occupancy_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "occupancy update" in t or "update room state" in t:
        return occupancy_update()

    if "occupancy status" in t or "room state" in t:
        return occupancy_status()

    if "is room occupied" in t or "room occupied" in t:
        return occupancy_is_room_occupied()

    if "room notes" in t:
        return occupancy_notes()

    if "occupancy summary" in t:
        return occupancy_summary()

    return None


def handle_presence_monitor_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "scan all cameras" in t or "presence scan all cameras" in t:
        return presence_scan_all_cameras()

    if "scan room camera" in t:
        return presence_scan_camera("room_camera")

    if "scan door camera" in t:
        return presence_scan_camera("door_camera")

    if "scan desk camera" in t:
        return presence_scan_camera("desk_camera")

    if "recent presence" in t:
        return presence_recent(3.0)

    if "presence by zone" in t:
        return presence_by_zone(3.0)

    if "presence by camera" in t:
        return presence_by_camera(3.0)

    return None


def handle_room_map_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "room map" in t and "heatmap" not in t:
        return room_map_summary()

    if t.startswith("describe zone "):
        zone = command[len("describe zone "):].strip()
        return room_map_describe_zone(zone) if zone else "Zone is missing."

    if t.startswith("heatmap for "):
        obj = command[len("heatmap for "):].strip()
        return room_map_object_heatmap(obj) if obj else "Object name is missing."

    if t.startswith("zone heatmap "):
        zone = command[len("zone heatmap "):].strip()
        return room_map_zone_heatmap(zone) if zone else "Zone is missing."

    if t.startswith("usual location "):
        obj = command[len("usual location "):].strip()
        return room_map_object_usual_location(obj) if obj else "Object name is missing."

    if "list heatmap objects" in t:
        return room_map_list_heatmap_objects()

    if "list heatmap zones" in t:
        return room_map_list_heatmap_zones()

    return None


def handle_tracked_objects_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "list tracked objects" in t or "show tracked objects" in t:
        return tracked_list()

    if t.startswith("where is tracked "):
        name = command[len("where is tracked "):].strip()
        return tracked_where_is(name) if name else "Object name is missing."

    if t.startswith("tracked history "):
        name = command[len("tracked history "):].strip()
        return tracked_history(name) if name else "Object name is missing."

    if t.startswith("tracked confidence "):
        name = command[len("tracked confidence "):].strip()
        return tracked_confidence(name) if name else "Object name is missing."

    if t.startswith("tracked likely location "):
        name = command[len("tracked likely location "):].strip()
        return tracked_likely_location(name) if name else "Object name is missing."

    if t.startswith("tracked movement "):
        name = command[len("tracked movement "):].strip()
        return tracked_movement(name) if name else "Object name is missing."

    return None


def handle_habits_command(command: str) -> Optional[str]:
    t = command.lower().strip()

    if "habit status" in t:
        return habits_status()

    if "enable habit learning" in t:
        return habits_enable()

    if "disable habit learning" in t:
        return habits_disable()

    if "enable adaptive auto apply" in t:
        return habits_enable_auto_apply()

    if "disable adaptive auto apply" in t:
        return habits_disable_auto_apply()

    if t == "show habits":
        return habits_show_all()

    if "show active learned habits" in t:
        return habits_show_active()

    if t.startswith("show learned habits "):
        name = command[len("show learned habits "):].strip()
        return habits_show_user(name) if name else "Name is missing."

    if t.startswith("promote learned preferences "):
        name = command[len("promote learned preferences "):].strip()
        return habits_promote_user(name) if name else "Name is missing."

    return None


# -----------------------------
# Structured action handlers
# -----------------------------

def action_get_mode(step: Dict[str, object]) -> Optional[str]:
    return f"Current mode is {get_mode()}."


def action_set_mode(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    mode = _arg_str(args, "mode")
    if not mode:
        return None
    set_mode(mode)
    return f"Mode set to {mode}."


def action_get_active_project(step: Dict[str, object]) -> Optional[str]:
    project = get_active_project()
    return f"Active project is {project}." if project else "No active project."


def action_set_active_project(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    project = _arg_str(args, "project")
    if not project:
        return None
    set_active_project(project)
    return f"Active project set to {project}."


def action_connect_hardware(step: Dict[str, object]) -> Optional[str]:
    return connect_hardware()


def action_disconnect_hardware(step: Dict[str, object]) -> Optional[str]:
    return disconnect_hardware()


def action_hardware_status(step: Dict[str, object]) -> Optional[str]:
    return str(hardware_status())


def action_ping_hardware(step: Dict[str, object]) -> Optional[str]:
    return ping_hardware()


def action_start_autonomy(step: Dict[str, object]) -> Optional[str]:
    return start_autonomy()


def action_stop_autonomy(step: Dict[str, object]) -> Optional[str]:
    return stop_autonomy()


def action_autonomy_status(step: Dict[str, object]) -> Optional[str]:
    return autonomy_status()


def action_unlock_door(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if name:
        return door_unlock_for_authorized_name(name)
    return door_unlock()


def action_lock_door(step: Dict[str, object]) -> Optional[str]:
    return door_lock_now()


def action_authorize_person(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Person name is missing."
    return door_manual_authorize(name)


def action_remember_person(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Person name is missing."
    return door_remember_person(name)


def action_list_known_people(step: Dict[str, object]) -> Optional[str]:
    return door_list_known_people()


def action_show_known_person(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Person name is missing."
    return door_who_is_known(name)


def action_check_door_camera(step: Dict[str, object]) -> Optional[str]:
    return str(door_recognize_from_camera())


def action_enable_security(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    mode = _arg_str(args, "mode", "armed_home")
    return security_enable(mode)


def action_disable_security(step: Dict[str, object]) -> Optional[str]:
    return security_disable()


def action_security_status(step: Dict[str, object]) -> Optional[str]:
    return security_get_status()


def action_security_alerts(step: Dict[str, object]) -> Optional[str]:
    return security_list_alerts()


def action_clear_security_alerts(step: Dict[str, object]) -> Optional[str]:
    return security_clear_alerts()


def action_check_failed_access(step: Dict[str, object]) -> Optional[str]:
    return security_check_repeated_failed_access()


def action_security_summary(step: Dict[str, object]) -> Optional[str]:
    return security_mode_summary()


def action_lights_on(step: Dict[str, object]) -> Optional[str]:
    return lights_on()


def action_lights_off(step: Dict[str, object]) -> Optional[str]:
    return lights_off()


def action_run_behavior(step: Dict[str, object]) -> Optional[str]:
    return behavior_run()


def action_behavior_status(step: Dict[str, object]) -> Optional[str]:
    return behavior_get_status()


def action_behavior_idle(step: Dict[str, object]) -> Optional[str]:
    return behavior_run_idle()


def action_behavior_focus(step: Dict[str, object]) -> Optional[str]:
    return behavior_run_focus()


def action_behavior_alert(step: Dict[str, object]) -> Optional[str]:
    return behavior_run_alert()


def action_behavior_scan(step: Dict[str, object]) -> Optional[str]:
    return behavior_run_scan()


def action_observer_idle(step: Dict[str, object]) -> Optional[str]:
    return observer_idle()


def action_observer_focus(step: Dict[str, object]) -> Optional[str]:
    return observer_focus()


def action_observer_alert(step: Dict[str, object]) -> Optional[str]:
    return observer_alert(manual_override=True)


def action_observer_scan(step: Dict[str, object]) -> Optional[str]:
    return observer_scan(manual_override=True)


def action_observer_blink(step: Dict[str, object]) -> Optional[str]:
    return observer_blink()


def action_routines_status(step: Dict[str, object]) -> Optional[str]:
    return routines_status()


def action_enable_routines(step: Dict[str, object]) -> Optional[str]:
    return routines_enable()


def action_disable_routines(step: Dict[str, object]) -> Optional[str]:
    return routines_disable()


def action_run_routines(step: Dict[str, object]) -> Optional[str]:
    return routines_run_now()


def action_active_routines(step: Dict[str, object]) -> Optional[str]:
    return routines_active_now()


def action_policy_status(step: Dict[str, object]) -> Optional[str]:
    return policy_status()


def action_enable_policy(step: Dict[str, object]) -> Optional[str]:
    return policy_enable()


def action_disable_policy(step: Dict[str, object]) -> Optional[str]:
    return policy_disable()


def action_policy_check(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    action_name = _arg_str(args, "action_name") or _arg_str(args, "action")
    identity_name = _arg_str(args, "identity_name")
    manual_override = _arg_bool(args, "manual_override", False)

    if not action_name:
        return "Action name is missing."

    if identity_name:
        return policy_check(
            action_name=action_name,
            identity_name=identity_name,
            manual_override=manual_override,
        )

    return policy_check(
        action_name=action_name,
        manual_override=manual_override,
    )


def action_explain_last_action(step: Dict[str, object]) -> Optional[str]:
    return explain_last_action()


def action_explain_last_blocked(step: Dict[str, object]) -> Optional[str]:
    return explain_last_blocked_action()


def action_explain_action(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    action_name = _arg_str(args, "action_name") or _arg_str(args, "action")
    if not action_name:
        return "Action name is missing."
    return explain_action(action_name)


def action_show_audit_log(step: Dict[str, object]) -> Optional[str]:
    return show_audit_log()


def action_clear_audit_log(step: Dict[str, object]) -> Optional[str]:
    return clear_audit()


def action_recovery_status(step: Dict[str, object]) -> Optional[str]:
    return recovery_status()


def action_enable_recovery(step: Dict[str, object]) -> Optional[str]:
    return recovery_enable()


def action_disable_recovery(step: Dict[str, object]) -> Optional[str]:
    return recovery_disable()


def action_recovery_log(step: Dict[str, object]) -> Optional[str]:
    return recovery_recent()


def action_list_identities(step: Dict[str, object]) -> Optional[str]:
    return identity_list()


def action_show_identity(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Identity name is missing."
    return identity_show(name)


def action_add_identity(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    role = _arg_str(args, "role")
    if not name or not role:
        return "Identity name or role is missing."
    return identity_add(name, role)


def action_activate_identity(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Identity name is missing."
    return identity_activate(name)


def action_deactivate_identity(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Identity name is missing."
    return identity_deactivate(name)


def action_check_permission(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "identity_name") or _arg_str(args, "name")
    permission_name = _arg_str(args, "permission_name") or _arg_str(args, "permission")
    if not name or not permission_name:
        return "Identity name or permission name is missing."
    return identity_check_permission(name, permission_name)


def action_role_permissions(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    role = _arg_str(args, "role")
    if not role:
        return "Role is missing."
    return identity_role_permissions(role)


def action_start_session(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Name is missing."
    return session_start(name)


def action_touch_session(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Name is missing."
    return session_touch(name)


def action_end_session(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Name is missing."
    return session_end(name)


def action_set_active_user(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Name is missing."
    return session_set_active(name)


def action_active_user(step: Dict[str, object]) -> Optional[str]:
    return session_active_user()


def action_last_operator(step: Dict[str, object]) -> Optional[str]:
    return session_last_operator()


def action_present_users(step: Dict[str, object]) -> Optional[str]:
    return session_present_users()


def action_session_status(step: Dict[str, object]) -> Optional[str]:
    return session_status()


def action_show_session(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Name is missing."
    return session_show(name)


def action_list_preferences(step: Dict[str, object]) -> Optional[str]:
    return preferences_list()


def action_show_preferences(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Name is missing."
    return preferences_show(name)


def action_active_preferences(step: Dict[str, object]) -> Optional[str]:
    return preferences_active()


def action_apply_preferences(step: Dict[str, object]) -> Optional[str]:
    return preferences_apply_for_active_user()


def action_set_preference(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    field = _arg_str(args, "field")
    value = _arg_str(args, "value")
    if not name or not field or value == "":
        return "Name, field, or value is missing."
    return preferences_set(name, field, value)


def action_occupancy_update(step: Dict[str, object]) -> Optional[str]:
    return occupancy_update()


def action_occupancy_status(step: Dict[str, object]) -> Optional[str]:
    return occupancy_status()


def action_room_occupied(step: Dict[str, object]) -> Optional[str]:
    return occupancy_is_room_occupied()


def action_room_notes(step: Dict[str, object]) -> Optional[str]:
    return occupancy_notes()


def action_occupancy_summary(step: Dict[str, object]) -> Optional[str]:
    return occupancy_summary()


def action_scan_all_cameras(step: Dict[str, object]) -> Optional[str]:
    return presence_scan_all_cameras()


def action_scan_camera(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    camera_name = _arg_str(args, "camera_name") or _arg_str(args, "camera")
    if not camera_name:
        return "Camera name is missing."
    return presence_scan_camera(camera_name)


def action_recent_presence(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    hours_raw = args.get("hours", 3.0)
    try:
        hours = float(hours_raw)
    except (TypeError, ValueError):
        hours = 3.0
    return presence_recent(hours)


def action_presence_by_zone(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    hours_raw = args.get("hours", 3.0)
    try:
        hours = float(hours_raw)
    except (TypeError, ValueError):
        hours = 3.0
    return presence_by_zone(hours)


def action_presence_by_camera(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    hours_raw = args.get("hours", 3.0)
    try:
        hours = float(hours_raw)
    except (TypeError, ValueError):
        hours = 3.0
    return presence_by_camera(hours)


def action_room_map_summary(step: Dict[str, object]) -> Optional[str]:
    return room_map_summary()


def action_describe_zone(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    zone = _arg_str(args, "zone")
    if not zone:
        return "Zone is missing."
    return room_map_describe_zone(zone)


def action_object_heatmap(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    obj = _arg_str(args, "object_name") or _arg_str(args, "name")
    if not obj:
        return "Object name is missing."
    return room_map_object_heatmap(obj)


def action_zone_heatmap(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    zone = _arg_str(args, "zone")
    if not zone:
        return "Zone is missing."
    return room_map_zone_heatmap(zone)


def action_usual_location(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    obj = _arg_str(args, "object_name") or _arg_str(args, "name")
    if not obj:
        return "Object name is missing."
    return room_map_object_usual_location(obj)


def action_list_heatmap_objects(step: Dict[str, object]) -> Optional[str]:
    return room_map_list_heatmap_objects()


def action_list_heatmap_zones(step: Dict[str, object]) -> Optional[str]:
    return room_map_list_heatmap_zones()


def action_list_tracked_objects(step: Dict[str, object]) -> Optional[str]:
    return tracked_list()


def action_where_is_tracked(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Object name is missing."
    return tracked_where_is(name)


def action_tracked_history(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Object name is missing."
    return tracked_history(name)


def action_tracked_confidence(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Object name is missing."
    return tracked_confidence(name)


def action_tracked_likely_location(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Object name is missing."
    return tracked_likely_location(name)


def action_tracked_movement(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Object name is missing."
    return tracked_movement(name)


def action_habit_status(step: Dict[str, object]) -> Optional[str]:
    return habits_status()


def action_enable_habit_learning(step: Dict[str, object]) -> Optional[str]:
    return habits_enable()


def action_disable_habit_learning(step: Dict[str, object]) -> Optional[str]:
    return habits_disable()


def action_enable_habit_auto_apply(step: Dict[str, object]) -> Optional[str]:
    return habits_enable_auto_apply()


def action_disable_habit_auto_apply(step: Dict[str, object]) -> Optional[str]:
    return habits_disable_auto_apply()


def action_show_habits(step: Dict[str, object]) -> Optional[str]:
    return habits_show_all()


def action_show_active_habits(step: Dict[str, object]) -> Optional[str]:
    return habits_show_active()


def action_show_user_habits(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Name is missing."
    return habits_show_user(name)


def action_promote_learned_preferences(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Name is missing."
    return habits_promote_user(name)


def action_context_adaptation_status(step: Dict[str, object]) -> Optional[str]:
    return context_adaptation_status()


def action_enable_context_adaptation(step: Dict[str, object]) -> Optional[str]:
    return context_adaptation_enable()


def action_disable_context_adaptation(step: Dict[str, object]) -> Optional[str]:
    return context_adaptation_disable()


def action_enable_contextual_auto_apply(step: Dict[str, object]) -> Optional[str]:
    return context_adaptation_enable_auto_apply()


def action_disable_contextual_auto_apply(step: Dict[str, object]) -> Optional[str]:
    return context_adaptation_disable_auto_apply()


def action_show_context_adaptation(step: Dict[str, object]) -> Optional[str]:
    return context_adaptation_show_all()


def action_show_active_contextual_preferences(step: Dict[str, object]) -> Optional[str]:
    return context_adaptation_show_active()


def action_show_contextual_preferences(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if name:
        return context_adaptation_show_user(name)
    return context_adaptation_show_all()


def action_promote_contextual_preferences(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    name = _arg_str(args, "name")
    if not name:
        return "Name is missing."
    return context_adaptation_promote_user(name)


def action_fusion_status(step: Dict[str, object]) -> Optional[str]:
    return fusion_status()


def action_show_fused_decision(step: Dict[str, object]) -> Optional[str]:
    return fusion_show_full()


def action_show_fused_mode(step: Dict[str, object]) -> Optional[str]:
    return fusion_show_mode()


def action_show_fused_lighting(step: Dict[str, object]) -> Optional[str]:
    return fusion_show_lighting()


def action_show_fused_observer(step: Dict[str, object]) -> Optional[str]:
    return fusion_show_observer()


def action_build_execution_graph(step: Dict[str, object]) -> Optional[str]:
    return graph_build()


def action_show_execution_graph(step: Dict[str, object]) -> Optional[str]:
    return graph_show()


def action_execute_execution_graph(step: Dict[str, object]) -> Optional[str]:
    return graph_execute()


def action_show_execution_trace(step: Dict[str, object]) -> Optional[str]:
    return graph_last_execution()


def action_build_and_execute_graph(step: Dict[str, object]) -> Optional[str]:
    return graph_build_and_execute()


def action_tool_intelligence_status(step: Dict[str, object]) -> Optional[str]:
    return str(tool_intelligence_status())


def action_tool_intelligence_execute(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    command = _arg_str(args, 'command') or _arg_str(args, 'query') or _step_text(step)
    return run_tool_intelligence(command)


def action_recommend_tools(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    query = _arg_str(args, 'query') or _step_text(step)
    return str(recommend_tools(query, limit=8))


def action_search_tools(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    query = _arg_str(args, 'query') or _step_text(step)
    return str(search_tools(query, limit=15))


def action_model_router_status(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    query = _arg_str(args, 'query') or _step_text(step)
    return str(model_router_status(query))


def action_workflow_status(step: Dict[str, object]) -> Optional[str]:
    return str(workflow_status())


def action_build_workflow(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    query = _arg_str(args, 'query') or _step_text(step)
    return format_workflow(build_workflow(query))



def action_knowledge_status(step: Dict[str, object]) -> Optional[str]:
    return str(knowledge_status())


def action_knowledge_search(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    query = _arg_str(args, 'query') or _step_text(step)
    query = query.replace('search knowledge', '').replace('local knowledge', '').strip() or query
    return format_knowledge_hits(search_knowledge(query, limit=8))


def action_knowledge_answer(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    query = _arg_str(args, 'query') or _step_text(step)
    for prefix in ('answer knowledge', 'knowledge answer', 'ask knowledge'):
        if query.lower().startswith(prefix):
            query = query[len(prefix):].strip()
    result = answer_question(query)
    if result.get('answered'):
        return str(result.get('answer'))
    return result.get('message', 'No local knowledge answer found.')

def action_brain_status(step: Dict[str, object]) -> Optional[str]:
    return str(brain_status())


def action_skill_registry(step: Dict[str, object]) -> Optional[str]:
    return format_registry()


def action_remember_semantic_fact(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    text = _arg_str(args, 'text') or _step_text(step)
    tags = args.get('tags') if isinstance(args.get('tags'), list) else ['operator']
    item = remember_fact(text, source='operator', tags=tags, importance=0.65)
    return f"Semantic memory saved: {item['text']}"


def action_search_semantic_memory(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    query = _arg_str(args, 'query') or _step_text(step)
    limit = int(args.get('limit', 5) or 5)
    return format_memory_results(search_memory(query, limit=limit, min_score=0.01))



def action_intelligence_status(step: Dict[str, object]) -> Optional[str]:
    return str(intelligence_status())


def action_intelligence_analyze(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    query = _arg_str(args, 'query') or _arg_str(args, 'command') or _step_text(step)
    return format_analysis(analyze_command(query))


def action_intelligence_rewrite(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    query = _arg_str(args, 'query') or _arg_str(args, 'command') or _step_text(step)
    return str(rewrite_command(query))


def action_intelligence_suggest(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    query = _arg_str(args, 'query') or _arg_str(args, 'command') or _step_text(step)
    return str(suggest_next_actions(query))


def action_intelligence_plan(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    query = _arg_str(args, 'query') or _arg_str(args, 'command') or _step_text(step)
    return str(build_task_plan(query))

def action_brain_think(step: Dict[str, object]) -> Optional[str]:
    args = _step_args(step)
    query = _arg_str(args, 'query') or _step_text(step)
    return think(query)


def handle_tool_intelligence_command(command: str) -> Optional[str]:
    t = command.lower().strip()
    if t.startswith('tool intelligence status') or t == 'tool status':
        return str(tool_intelligence_status())
    if t.startswith('recommend tool') or t.startswith('recommend tools'):
        return str(recommend_tools(command, limit=8))
    if t.startswith('search tools'):
        return str(search_tools(command.replace('search tools', '', 1).strip(), limit=20))
    if t.startswith('model router'):
        return str(model_router_status(command))
    if t.startswith('workflow status'):
        return str(workflow_status())
    if t.startswith('build workflow') or t.startswith('plan workflow'):
        return format_workflow(build_workflow(command))
    result = execute_best_tool(command)
    if result.get('ok'):
        return format_tool_result(result)
    return None



def handle_agent_runtime_command(command: str) -> Optional[str]:
    """Fusion-pack command spine: plan, risk-check, execute, index memory, and run plugins."""
    t = command.lower().strip()

    if t in {"agent runtime", "agent runtime status", "runtime spine status"}:
        from skills.agent_runtime_tools import agent_runtime_status
        return str(agent_runtime_status())

    if t in {"bootstrap status", "runtime files", "runtime file status"}:
        from skills.agent_runtime_tools import bootstrap_runtime_status
        return bootstrap_runtime_status()

    if t in {"bootstrap runtime", "create runtime files", "ensure runtime files"}:
        from skills.agent_runtime_tools import bootstrap_runtime_files
        return bootstrap_runtime_files()

    if t in {"safe executor status", "executor status", "safety executor status"}:
        from skills.agent_runtime_tools import safe_executor_status
        return str(safe_executor_status())

    if t in {"config status", "jarvis config", "runtime config"}:
        from skills.agent_runtime_tools import config_status
        return config_status()

    if t in {"plugins", "plugin list", "list plugins", "plugin registry"}:
        from skills.agent_runtime_tools import plugin_list
        return plugin_list()

    if t.startswith("run plugin "):
        from skills.agent_runtime_tools import plugin_run
        name = command[len("run plugin "):].strip()
        return plugin_run(name) if name else "Plugin name is missing."

    prefixes = ["search all memory ", "memory index search ", "search indexed memory "]
    if any(t.startswith(prefix) for prefix in prefixes):
        from skills.agent_runtime_tools import memory_index_search
        query = command
        for prefix in prefixes:
            if t.startswith(prefix):
                query = command[len(prefix):].strip()
                break
        return memory_index_search(query or command)

    prefixes = ["memory index context ", "build memory context ", "context from memory "]
    if any(t.startswith(prefix) for prefix in prefixes):
        from skills.agent_runtime_tools import memory_index_context
        query = command
        for prefix in prefixes:
            if t.startswith(prefix):
                query = command[len(prefix):].strip()
                break
        return memory_index_context(query or command)

    if t in {"recent agent executions", "agent executions", "execution history"}:
        from skills.agent_runtime_tools import agent_recent_executions
        return agent_recent_executions()

    if t in {"last agent execution", "last execution"}:
        from skills.agent_runtime_tools import agent_last_execution
        return agent_last_execution()

    if t.startswith("dry run agent ") or t.startswith("plan agent "):
        from skills.agent_runtime_tools import agent_plan
        target = command.split(" ", 3)[3].strip() if len(command.split(" ", 3)) >= 4 else ""
        return agent_plan(target or command)

    if t.startswith("run agent approved ") or t.startswith("execute agent approved "):
        from skills.agent_runtime_tools import agent_execute_approved
        target = command.split("approved ", 1)[1].strip()
        return agent_execute_approved(target or command)

    if t.startswith("run agent ") or t.startswith("execute agent "):
        from skills.agent_runtime_tools import agent_execute
        target = command.split(" ", 2)[2].strip() if len(command.split(" ", 2)) >= 3 else ""
        return agent_execute(target or command)

    return None

def handle_general_command(command: str) -> Optional[str]:
    t = command.lower().strip()
    if t.startswith('ask jarvis '):
        return think(command[len('ask jarvis '):].strip())
    if t.startswith('think about '):
        return think(command[len('think about '):].strip())
    direct = direct_answer(command)
    if direct:
        return direct
    if t.startswith('analyze command') or t.startswith('explain command'):
        return format_analysis(analyze_command(command))
    if t.startswith('rewrite command') or t.startswith('fix command'):
        return str(rewrite_command(command))
    if t.startswith('suggest next') or t == 'what should i do next':
        return str(suggest_next_actions(command))
    if t.startswith('intelligence status'):
        return str(intelligence_status())
    return None


def action_agent_runtime_status(step: Dict[str, object]) -> str:
    from skills.agent_runtime_tools import agent_runtime_status
    return str(agent_runtime_status())


def action_agent_plan(step: Dict[str, object]) -> str:
    from skills.agent_runtime_tools import agent_plan
    args = _step_args(step)
    command = _arg_str(args, "command") or _step_text(step)
    return agent_plan(command)


def action_agent_execute(step: Dict[str, object]) -> str:
    from skills.agent_runtime_tools import agent_execute
    args = _step_args(step)
    command = _arg_str(args, "command") or _step_text(step)
    approved = _arg_bool(args, "approved", False)
    return agent_execute(command, approved=approved)


def action_memory_index_search(step: Dict[str, object]) -> str:
    from skills.agent_runtime_tools import memory_index_search
    args = _step_args(step)
    query = _arg_str(args, "query") or _step_text(step)
    return memory_index_search(query)


def action_plugin_list(step: Dict[str, object]) -> str:
    from skills.agent_runtime_tools import plugin_list
    return plugin_list()


def action_plugin_run(step: Dict[str, object]) -> str:
    from skills.agent_runtime_tools import plugin_run
    args = _step_args(step)
    name = _arg_str(args, "name") or _arg_str(args, "plugin") or _step_text(step)
    return plugin_run(name)


ACTION_HANDLERS: Dict[str, ActionHandler] = {
    "get_mode": action_get_mode,
    "set_mode": action_set_mode,
    "get_active_project": action_get_active_project,
    "set_active_project": action_set_active_project,
    "knowledge_status": action_knowledge_status,
    "knowledge_search": action_knowledge_search,
    "knowledge_answer": action_knowledge_answer,
    "brain_status": action_brain_status,
    "brain_think": action_brain_think,
    "intelligence_status": action_intelligence_status,
    "intelligence_analyze": action_intelligence_analyze,
    "intelligence_rewrite": action_intelligence_rewrite,
    "intelligence_suggest": action_intelligence_suggest,
    "intelligence_plan": action_intelligence_plan,
    "tool_intelligence_status": action_tool_intelligence_status,
    "tool_intelligence_execute": action_tool_intelligence_execute,
    "recommend_tools": action_recommend_tools,
    "search_tools": action_search_tools,
    "model_router_status": action_model_router_status,
    "agent_runtime_status": action_agent_runtime_status,
    "agent_plan": action_agent_plan,
    "agent_execute": action_agent_execute,
    "memory_index_search": action_memory_index_search,
    "plugin_list": action_plugin_list,
    "plugin_run": action_plugin_run,
    "workflow_status": action_workflow_status,
    "build_workflow": action_build_workflow,
    "skill_registry": action_skill_registry,
    "remember_semantic_fact": action_remember_semantic_fact,
    "search_semantic_memory": action_search_semantic_memory,
    "connect_hardware": action_connect_hardware,
    "disconnect_hardware": action_disconnect_hardware,
    "hardware_status": action_hardware_status,
    "ping_hardware": action_ping_hardware,
    "start_autonomy": action_start_autonomy,
    "stop_autonomy": action_stop_autonomy,
    "autonomy_status": action_autonomy_status,
    "unlock_door": action_unlock_door,
    "lock_door": action_lock_door,
    "authorize_person": action_authorize_person,
    "remember_person": action_remember_person,
    "list_known_people": action_list_known_people,
    "show_known_person": action_show_known_person,
    "check_door_camera": action_check_door_camera,
    "enable_security": action_enable_security,
    "disable_security": action_disable_security,
    "security_status": action_security_status,
    "security_alerts": action_security_alerts,
    "clear_security_alerts": action_clear_security_alerts,
    "check_failed_access": action_check_failed_access,
    "security_summary": action_security_summary,
    "lights_on": action_lights_on,
    "lights_off": action_lights_off,
    "run_behavior": action_run_behavior,
    "behavior_status": action_behavior_status,
    "behavior_idle": action_behavior_idle,
    "behavior_focus": action_behavior_focus,
    "behavior_alert": action_behavior_alert,
    "behavior_scan": action_behavior_scan,
    "observer_idle": action_observer_idle,
    "observer_focus": action_observer_focus,
    "observer_alert": action_observer_alert,
    "observer_scan": action_observer_scan,
    "observer_blink": action_observer_blink,
    "routines_status": action_routines_status,
    "enable_routines": action_enable_routines,
    "disable_routines": action_disable_routines,
    "run_routines": action_run_routines,
    "active_routines": action_active_routines,
    "policy_status": action_policy_status,
    "enable_policy": action_enable_policy,
    "disable_policy": action_disable_policy,
    "policy_check": action_policy_check,
    "explain_last_action": action_explain_last_action,
    "explain_last_blocked": action_explain_last_blocked,
    "explain_action": action_explain_action,
    "show_audit_log": action_show_audit_log,
    "clear_audit_log": action_clear_audit_log,
    "recovery_status": action_recovery_status,
    "enable_recovery": action_enable_recovery,
    "disable_recovery": action_disable_recovery,
    "recovery_log": action_recovery_log,
    "list_identities": action_list_identities,
    "show_identity": action_show_identity,
    "add_identity": action_add_identity,
    "activate_identity": action_activate_identity,
    "deactivate_identity": action_deactivate_identity,
    "check_permission": action_check_permission,
    "role_permissions": action_role_permissions,
    "start_session": action_start_session,
    "touch_session": action_touch_session,
    "end_session": action_end_session,
    "set_active_user": action_set_active_user,
    "active_user": action_active_user,
    "last_operator": action_last_operator,
    "present_users": action_present_users,
    "session_status": action_session_status,
    "show_session": action_show_session,
    "list_preferences": action_list_preferences,
    "show_preferences": action_show_preferences,
    "active_preferences": action_active_preferences,
    "apply_preferences": action_apply_preferences,
    "set_preference": action_set_preference,
    "occupancy_update": action_occupancy_update,
    "occupancy_status": action_occupancy_status,
    "room_occupied": action_room_occupied,
    "room_notes": action_room_notes,
    "occupancy_summary": action_occupancy_summary,
    "scan_all_cameras": action_scan_all_cameras,
    "scan_camera": action_scan_camera,
    "recent_presence": action_recent_presence,
    "presence_by_zone": action_presence_by_zone,
    "presence_by_camera": action_presence_by_camera,
    "room_map_summary": action_room_map_summary,
    "describe_zone": action_describe_zone,
    "object_heatmap": action_object_heatmap,
    "zone_heatmap": action_zone_heatmap,
    "usual_location": action_usual_location,
    "list_heatmap_objects": action_list_heatmap_objects,
    "list_heatmap_zones": action_list_heatmap_zones,
    "list_tracked_objects": action_list_tracked_objects,
    "where_is_tracked": action_where_is_tracked,
    "tracked_history": action_tracked_history,
    "tracked_confidence": action_tracked_confidence,
    "tracked_likely_location": action_tracked_likely_location,
    "tracked_movement": action_tracked_movement,
    "habit_status": action_habit_status,
    "enable_habit_learning": action_enable_habit_learning,
    "disable_habit_learning": action_disable_habit_learning,
    "enable_habit_auto_apply": action_enable_habit_auto_apply,
    "disable_habit_auto_apply": action_disable_habit_auto_apply,
    "show_habits": action_show_habits,
    "show_active_habits": action_show_active_habits,
    "show_user_habits": action_show_user_habits,
    "promote_learned_preferences": action_promote_learned_preferences,
    "context_adaptation_status": action_context_adaptation_status,
    "enable_context_adaptation": action_enable_context_adaptation,
    "disable_context_adaptation": action_disable_context_adaptation,
    "enable_contextual_auto_apply": action_enable_contextual_auto_apply,
    "disable_contextual_auto_apply": action_disable_contextual_auto_apply,
    "show_context_adaptation": action_show_context_adaptation,
    "show_active_contextual_preferences": action_show_active_contextual_preferences,
    "show_contextual_preferences": action_show_contextual_preferences,
    "promote_contextual_preferences": action_promote_contextual_preferences,
    "fusion_status": action_fusion_status,
    "show_fused_decision": action_show_fused_decision,
    "show_fused_mode": action_show_fused_mode,
    "show_fused_lighting": action_show_fused_lighting,
    "show_fused_observer": action_show_fused_observer,
    "build_execution_graph": action_build_execution_graph,
    "show_execution_graph": action_show_execution_graph,
    "execute_execution_graph": action_execute_execution_graph,
    "show_execution_trace": action_show_execution_trace,
    "build_and_execute_graph": action_build_and_execute_graph,
}


CATEGORY_HANDLERS: Dict[str, List[Handler]] = {
    "mode": [handle_mode_command],
    "project": [handle_project_command],
    "memory": [handle_memory_command],
    "knowledge": [handle_knowledge_command],
    "hardware": [handle_hardware_command],
    "autonomy": [handle_autonomy_command],
    "door": [handle_door_command],
    "security": [handle_security_command],
    "lighting": [handle_lighting_command],
    "behavior": [handle_behavior_command],
    "routines": [handle_routines_command],
    "policy": [handle_policy_command],
    "explanations": [handle_explanations_command],
    "recovery": [handle_recovery_command],
    "identity": [handle_identity_command],
    "session_presence": [handle_session_presence_command],
    "preferences": [handle_preferences_command],
    "occupancy": [handle_occupancy_command],
    "presence_monitor": [handle_presence_monitor_command],
    "room_map": [handle_room_map_command],
    "tracked_objects": [handle_tracked_objects_command],
    "habits": [handle_habits_command],
    "tool_intelligence": [handle_tool_intelligence_command],
    "agent_runtime": [handle_agent_runtime_command],
    "knowledge": [handle_general_command],
    "intelligence": [handle_general_command],
    "utility": [handle_tool_intelligence_command],
    "general": [handle_general_command],
}

FALLBACK_CHAIN: List[Handler] = [
    handle_mode_command,
    handle_project_command,
    handle_memory_command,
    handle_knowledge_command,
    handle_hardware_command,
    handle_autonomy_command,
    handle_door_command,
    handle_security_command,
    handle_lighting_command,
    handle_behavior_command,
    handle_routines_command,
    handle_policy_command,
    handle_explanations_command,
    handle_recovery_command,
    handle_identity_command,
    handle_session_presence_command,
    handle_preferences_command,
    handle_occupancy_command,
    handle_presence_monitor_command,
    handle_room_map_command,
    handle_tracked_objects_command,
    handle_habits_command,
    handle_agent_runtime_command,
    handle_tool_intelligence_command,
    handle_general_command,
]


def route_step(
    step_or_text: Union[Dict[str, object], str],
    step_type: Optional[str] = None,
) -> str:
    step = normalize_step_input(step_or_text, step_type)

    step_number = step.get("step_number", 0)
    step_text = _step_text(step)
    resolved_type = str(step.get("type", "general"))
    action = _step_action(step)

    _emit_router_event(
        "router.step_received",
        {
            "step_number": step_number,
            "step_text": step_text,
            "step_type": resolved_type,
            "step_action": action,
            "step_args": _step_args(step),
        },
    )

    if action:
        action_handler = ACTION_HANDLERS.get(action)
        if action_handler:
            result = action_handler(step)
            if result:
                _emit_router_event(
                    "router.step_routed",
                    {
                        "step_number": step_number,
                        "step_text": step_text,
                        "step_type": resolved_type,
                        "step_action": action,
                        "router_handler": action_handler.__name__,
                        "routing_mode": "structured_action",
                        "result": result,
                    },
                )
                return result

    handlers = CATEGORY_HANDLERS.get(resolved_type, [])
    for handler in handlers:
        result = handler(step_text)
        if result:
            _emit_router_event(
                "router.step_routed",
                {
                    "step_number": step_number,
                    "step_text": step_text,
                    "step_type": resolved_type,
                    "step_action": action,
                    "router_handler": handler.__name__,
                    "routing_mode": "category_text",
                    "result": result,
                },
            )
            return result

    for handler in FALLBACK_CHAIN:
        result = handler(step_text)
        if result:
            _emit_router_event(
                "router.step_routed",
                {
                    "step_number": step_number,
                    "step_text": step_text,
                    "step_type": resolved_type,
                    "step_action": action,
                    "router_handler": handler.__name__,
                    "routing_mode": "fallback_text",
                    "result": result,
                },
            )
            return result

    smart_direct = direct_answer(step_text)
    if smart_direct:
        _emit_router_event(
            "router.step_routed",
            {
                "step_number": step_number,
                "step_text": step_text,
                "step_type": resolved_type,
                "step_action": action,
                "router_handler": "intelligence_direct_answer",
                "routing_mode": "v10_7_intelligence",
                "result": smart_direct,
            },
        )
        return smart_direct

    if resolved_type == "general":
        smart = smart_offline_answer(step_text)
        if smart and "I understand the request" not in smart:
            _emit_router_event(
                "router.step_routed",
                {
                    "step_number": step_number,
                    "step_text": step_text,
                    "step_type": resolved_type,
                    "step_action": action,
                    "router_handler": "intelligence_smart_fallback",
                    "routing_mode": "v10_7_intelligence",
                    "result": smart,
                },
            )
            return smart

    no_match = f"No router match for: {step_text}"

    _emit_router_event(
        "router.step_unmatched",
        {
            "step_number": step_number,
            "step_text": step_text,
            "step_type": resolved_type,
            "step_action": action,
            "step_args": _step_args(step),
        },
        level="warning",
    )

    return no_match


def route_command(command: str) -> List[str]:
    plans = make_plan(command)

    _emit_router_event(
        "router.command_planned",
        {
            "command": command,
            "steps": plans,
        },
    )

    results: List[str] = []

    for step in plans:
        try:
            result = route_step(step)
        except Exception as exc:
            result = f"Step failed: {step.get('text', '')} | error={exc}"

            _emit_router_event(
                "router.step_failed",
                {
                    "command": command,
                    "step": step,
                    "error": str(exc),
                },
                level="error",
            )

        results.append(result)

    _emit_router_event(
        "router.command_routed",
        {
            "command": command,
            "results": results,
        },
    )

    return results


def route_command_to_text(command: str) -> str:
    results = route_command(command)
    return " | ".join(results)