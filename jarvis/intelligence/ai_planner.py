import json
from assistant import ask_jarvis
from jarvis.intelligence.ai_privacy import classify_privacy


VALID_TYPES = {
    "state_check",
    "robotics",
    "door",
    "lighting",
    "room_memory",
    "vision",
    "desktop",
    "memory",
    "task",
    "mode",
    "project",
    "knowledge",
    "autonomy",
    "hardware",
    "events",
    "coding",
    "research",
    "general",
    "utility",
    "tool_intelligence",
    "intelligence",
}


def _sanitize_plan(raw_plan):
    """
    Make sure the AI-produced plan is always usable.
    """
    if not isinstance(raw_plan, list):
        return [{"step": str(raw_plan), "type": "general"}]

    safe_plan = []

    for item in raw_plan:
        if not isinstance(item, dict):
            safe_plan.append({"step": str(item), "type": "general"})
            continue

        step_text = str(item.get("step", "")).strip()
        step_type = str(item.get("type", "general")).strip().lower()

        if not step_text:
            continue

        if step_type not in VALID_TYPES:
            step_type = "general"

        safe_plan.append({
            "step": step_text,
            "type": step_type,
        })

    if not safe_plan:
        return [{"step": "unknown request", "type": "general"}]

    return safe_plan


def generate_ai_plan(command: str):
    if classify_privacy(command)["private"]:
        return [{"step": command, "type": "general"}]
    prompt = f"""
You are a planning engine for an embedded AI assistant.

Convert the user's command into a short ordered JSON array of execution steps.

Allowed step types:
state_check, robotics, door, lighting, room_memory, vision, desktop, memory,
task, mode, project, knowledge, autonomy, hardware, events, coding, research, utility, tool_intelligence, intelligence, general

Return ONLY valid JSON.
Do not add markdown.
Do not explain anything.

Example:
[
  {{"step": "open camera", "type": "vision"}},
  {{"step": "is there a person", "type": "vision"}}
]

User command:
{command}
"""

    try:
        response = ask_jarvis(prompt)
        parsed = json.loads(response)
        return _sanitize_plan(parsed)
    except Exception:
        return [{"step": command, "type": "general"}]