from __future__ import annotations

import argparse
import re
import time
import uuid

try:
    import keyboard
except Exception:
    keyboard = None

from audit_log import add_audit_entry
from events import emit_event
from memory import set_last_command, set_last_response
from planner import make_plan
from router import route_step
from runtime_health import collect_runtime_health, summarize_runtime_health
from state import set_camera_open, set_last_command_id
from vision import camera_is_open, close_camera
from voice import listen, speak, voice_status

WAKE_WORDS = ["jarvis", "hey jarvis", "okay jarvis"]


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def extract(text: str):
    t = normalize(text)

    for w in WAKE_WORDS:
        if t == w:
            return ""
        if t.startswith(w + " "):
            return t[len(w):].strip()

    return None


def respond(text: str):
    print("Jarvis:", text)
    speak(text)
    set_last_response(text)

    emit_event(
        "jarvis.response",
        {"text": text},
        source="main"
    )


def cleanup():
    camera_was_open = camera_is_open()

    if camera_was_open:
        close_camera()

    set_camera_open(False)

    emit_event(
        "jarvis.cleanup",
        {"camera_closed": camera_was_open},
        source="main"
    )


def build_execution_context(command: str, plan):
    command_id = str(uuid.uuid4())

    return {
        "command_id": command_id,
        "original_command": command,
        "plan": plan,
        "step_results": [],
        "outputs": {},
        "state": {
            "camera": None,
            "hardware": None,
        },
        "last_result": None,
        "errors": [],
        "status": "running",
        "started_at": time.time(),
        "finished_at": None,
    }


def get_step_meta(step: dict):
    step_number = step.get("step_number", 0)
    step_text = step.get("text", "")
    step_type = step.get("type", "unknown")
    step_action = step.get("action", step_text)
    output_key = step.get("output_key")
    depends_on = step.get("depends_on", [])
    continue_on_error = step.get("continue_on_error", False)

    return (
        step_number,
        step_text,
        step_type,
        step_action,
        output_key,
        depends_on,
        continue_on_error,
    )


def update_context_from_result(context: dict, step: dict, result):
    step_text = str(step.get("text", ""))
    step_type = str(step.get("type", "unknown"))
    output_key = step.get("output_key")

    context["last_result"] = result

    lower_text = step_text.lower()

    if step_type == "state_check":
        if "camera" in lower_text:
            context["state"]["camera"] = result
            context["outputs"]["camera_state"] = result

        if "hardware" in lower_text:
            context["state"]["hardware"] = result
            context["outputs"]["hardware_state"] = result

    if output_key:
        context["outputs"][output_key] = result

    action_name = str(step.get("action", "")).lower()

    if action_name in {"connect_hardware", "hardware_status", "ping_hardware"}:
        context["state"]["hardware"] = result
        context["outputs"]["hardware_state"] = result

    if action_name in {"enable_security", "security_status", "security_summary"}:
        context["outputs"]["security_state"] = result

    if action_name in {"enable_autonomy", "disable_autonomy", "autonomy_status"}:
        context["outputs"]["autonomy_state"] = result


def should_skip_step(step: dict, context: dict):
    (
        step_number,
        step_text,
        step_type,
        step_action,
        output_key,
        depends_on,
        continue_on_error,
    ) = get_step_meta(step)

    lower_text = step_text.lower()
    lower_action = str(step_action).lower()

    camera_state = context["state"].get("camera")

    if lower_text == "open camera" and camera_state == "open":
        return True, "camera already open"

    if lower_action == "open_camera" and camera_state == "open":
        return True, "camera already open"

    skip_if = step.get("skip_if")
    if isinstance(skip_if, dict):
        for key, expected_value in skip_if.items():
            actual_value = context["outputs"].get(key)
            if actual_value == expected_value:
                return True, f"{key} already {expected_value}"

    return False, None


def get_unmet_dependencies(step: dict, context: dict):
    depends_on = step.get("depends_on", [])
    if not isinstance(depends_on, list):
        return []

    unmet = []
    for dep in depends_on:
        if dep not in context["outputs"]:
            unmet.append(dep)

    return unmet


def should_stop_execution(step: dict, step_result: dict):
    continue_on_error = step.get("continue_on_error", False)

    if step_result["status"] == "error" and not continue_on_error:
        return True

    if step_result["status"] == "blocked" and not continue_on_error:
        return True

    return False


def record_step_result(
    context: dict,
    step: dict,
    status: str,
    result=None,
    error: str = None,
    skipped_reason: str = None,
    started_at: float = None,
    finished_at: float = None,
):
    (
        step_number,
        step_text,
        step_type,
        step_action,
        output_key,
        depends_on,
        continue_on_error,
    ) = get_step_meta(step)

    if started_at is None:
        started_at = time.time()
    if finished_at is None:
        finished_at = time.time()

    duration_ms = int((finished_at - started_at) * 1000)

    record = {
        "step_number": step_number,
        "step_text": step_text,
        "step_type": step_type,
        "step_action": step_action,
        "status": status,
        "result": result,
        "error": error,
        "skipped_reason": skipped_reason,
        "depends_on": depends_on,
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_ms": duration_ms,
    }

    context["step_results"].append(record)

    if status == "error" and error:
        context["errors"].append({
            "step_number": step_number,
            "step_text": step_text,
            "error": error,
        })

    return record


def run_step(step: dict, context: dict):
    (
        step_number,
        step_text,
        step_type,
        step_action,
        output_key,
        depends_on,
        continue_on_error,
    ) = get_step_meta(step)

    print(f"[PLAN] Step {step_number}: {step_text} ({step_type})")

    emit_event(
        "jarvis.step_started",
        {
            "command_id": context["command_id"],
            "step_number": step_number,
            "step_text": step_text,
            "step_type": step_type,
            "step_action": step_action,
            "depends_on": depends_on,
        },
        source="main",
        command_id=context["command_id"],
    )

    unmet_dependencies = get_unmet_dependencies(step, context)
    if unmet_dependencies:
        reason = f"unmet dependencies: {unmet_dependencies}"

        record = record_step_result(
            context=context,
            step=step,
            status="skipped",
            result=f"skipped: {reason}",
            skipped_reason=reason,
        )

        emit_event(
            "jarvis.step_skipped",
            {
                "command_id": context["command_id"],
                "step_number": step_number,
                "step_text": step_text,
                "step_type": step_type,
                "step_action": step_action,
                "reason": reason,
            },
            source="main",
            command_id=context["command_id"],
            level="warning",
        )

        return record

    skip, reason = should_skip_step(step, context)
    if skip:
        result = f"skipped: {reason}"

        record = record_step_result(
            context=context,
            step=step,
            status="skipped",
            result=result,
            skipped_reason=reason,
        )

        emit_event(
            "jarvis.step_skipped",
            {
                "command_id": context["command_id"],
                "step_number": step_number,
                "step_text": step_text,
                "step_type": step_type,
                "step_action": step_action,
                "reason": reason,
            },
            source="main",
            command_id=context["command_id"],
        )

        return record

    started_at = time.time()

    try:
        result = route_step(step)
        finished_at = time.time()

        result_text = str(result).lower() if result is not None else ""
        if any(marker in result_text for marker in ["blocked by policy", "not allowed", "denied"]):
            record = record_step_result(
                context=context,
                step=step,
                status="blocked",
                result=result,
                started_at=started_at,
                finished_at=finished_at,
            )

            emit_event(
                "jarvis.step_finished",
                {
                    "command_id": context["command_id"],
                    "step_number": step_number,
                    "step_text": step_text,
                    "step_type": step_type,
                    "step_action": step_action,
                    "status": "blocked",
                    "result": result,
                    "duration_ms": record["duration_ms"],
                },
                source="main",
                command_id=context["command_id"],
                level="warning",
            )

            return record

        update_context_from_result(context, step, result)

        record = record_step_result(
            context=context,
            step=step,
            status="success",
            result=result,
            started_at=started_at,
            finished_at=finished_at,
        )

        emit_event(
            "jarvis.step_finished",
            {
                "command_id": context["command_id"],
                "step_number": step_number,
                "step_text": step_text,
                "step_type": step_type,
                "step_action": step_action,
                "status": "success",
                "result": result,
                "duration_ms": record["duration_ms"],
            },
            source="main",
            command_id=context["command_id"],
        )

        return record

    except Exception as e:
        finished_at = time.time()
        error_text = str(e)

        record = record_step_result(
            context=context,
            step=step,
            status="error",
            result=None,
            error=error_text,
            started_at=started_at,
            finished_at=finished_at,
        )

        emit_event(
            "jarvis.step_finished",
            {
                "command_id": context["command_id"],
                "step_number": step_number,
                "step_text": step_text,
                "step_type": step_type,
                "step_action": step_action,
                "status": "error",
                "error": error_text,
                "duration_ms": record["duration_ms"],
            },
            source="main",
            command_id=context["command_id"],
            level="error"
        )

        return record


def summarize_execution(context: dict):
    step_results = context["step_results"]

    if not step_results:
        return "No steps were executed."

    successful = [s for s in step_results if s["status"] == "success"]
    skipped = [s for s in step_results if s["status"] == "skipped"]
    blocked = [s for s in step_results if s["status"] == "blocked"]
    failed = [s for s in step_results if s["status"] == "error"]

    if len(step_results) == 1:
        first = step_results[0]

        if first["status"] == "success":
            return str(first["result"])

        if first["status"] == "skipped":
            return f"I skipped that step because {first['skipped_reason']}."

        if first["status"] == "blocked":
            return f"I could not do that because {first['result']}"

        return f"I hit an error: {first['error']}"

    parts = []

    if successful:
        success_texts = []
        for item in successful:
            if item["result"] is not None:
                success_texts.append(f"Step {item['step_number']}: {item['result']}")
            else:
                success_texts.append(f"Step {item['step_number']}: success")
        parts.append("Successful steps: " + " | ".join(success_texts))

    if skipped:
        skipped_texts = []
        for item in skipped:
            skipped_texts.append(
                f"Step {item['step_number']}: skipped ({item['skipped_reason']})"
            )
        parts.append("Skipped steps: " + " | ".join(skipped_texts))

    if blocked:
        blocked_texts = []
        for item in blocked:
            blocked_texts.append(
                f"Step {item['step_number']}: blocked ({item['result']})"
            )
        parts.append("Blocked steps: " + " | ".join(blocked_texts))

    if failed:
        failed_texts = []
        for item in failed:
            failed_texts.append(
                f"Step {item['step_number']}: error ({item['error']})"
            )
        parts.append("Failed steps: " + " | ".join(failed_texts))

    if failed and not successful:
        return "Execution failed. " + " || ".join(parts)

    if failed or blocked:
        return "Execution completed with issues. " + " || ".join(parts)

    return "Done. " + " || ".join(parts)


def execute_plan(command: str):
    plan = make_plan(command)
    context = build_execution_context(command, plan)

    set_last_command_id(context["command_id"])

    emit_event(
        "jarvis.plan_created",
        {
            "command_id": context["command_id"],
            "command": command,
            "plan": plan,
        },
        source="main",
        command_id=context["command_id"],
    )

    add_audit_entry(
        "jarvis",
        "plan_created",
        "executed",
        f"plan created for command: {command}",
        {
            "command_id": context["command_id"],
            "command": command,
            "plan": plan,
        },
    )

    for step in plan:
        step_result = run_step(step, context)

        if should_stop_execution(step, step_result):
            if step_result["status"] == "blocked":
                context["status"] = "blocked"
            else:
                context["status"] = "failed"
            break

    if context["status"] == "running":
        if any(item["status"] == "error" for item in context["step_results"]):
            context["status"] = "completed_with_errors"
        elif any(item["status"] == "blocked" for item in context["step_results"]):
            context["status"] = "completed_with_blocks"
        else:
            context["status"] = "completed"

    context["finished_at"] = time.time()

    emit_event(
        "jarvis.execution_finished",
        {
            "command_id": context["command_id"],
            "command": command,
            "status": context["status"],
            "step_count": len(context["step_results"]),
            "error_count": len(context["errors"]),
            "duration_ms": int((context["finished_at"] - context["started_at"]) * 1000),
            "outputs": context["outputs"],
        },
        source="main",
        command_id=context["command_id"],
    )

    add_audit_entry(
        "jarvis",
        "execution_finished",
        "executed" if context["status"] in {"completed", "completed_with_errors", "completed_with_blocks"} else "failed",
        f"execution finished for command: {command}",
        {
            "command_id": context["command_id"],
            "command": command,
            "status": context["status"],
            "step_count": len(context["step_results"]),
            "error_count": len(context["errors"]),
            "outputs": context["outputs"],
        },
        severity="info" if context["status"] == "completed" else "warning",
    )

    return summarize_execution(context)


def handle_command(cmd: str):
    set_last_command(cmd)

    emit_event(
        "jarvis.command_received",
        {"command": cmd},
        source="main"
    )

    try:
        result = execute_plan(cmd)
        respond(result)
    except Exception as e:
        print(e)
        respond("error while executing plan")
        emit_event(
            "jarvis.execution_error",
            {"error": str(e), "command": cmd},
            source="main",
            level="error"
        )
        add_audit_entry(
            "jarvis",
            "execution_error",
            "failed",
            f"error while executing command: {cmd}",
            {
                "command": cmd,
                "error": str(e),
            },
            severity="error",
        )


def _keyboard_escape_pressed() -> bool:
    if keyboard is None:
        return False
    try:
        return keyboard.is_pressed("esc")
    except Exception:
        return False


def _print_startup_health():
    health = collect_runtime_health()
    summary = summarize_runtime_health(health)
    print("[JARVIS] Runtime summary:", summary)
    print("[JARVIS] Voice status:", voice_status())


def run_voice_loop():
    print("Jarvis Hybrid Planner started")
    print("Say 'stop' any time to quit.")
    if keyboard is not None:
        print("Press ESC any time for emergency stop.")
    speak("Jarvis hybrid planner is online.")

    emit_event(
        "jarvis.started",
        {"mode": "hybrid_planner"},
        source="main"
    )

    try:
        while True:
            if _keyboard_escape_pressed():
                respond("emergency stop")
                emit_event(
                    "jarvis.emergency_stop",
                    {},
                    source="main",
                    level="warning"
                )
                break

            heard = listen()
            if not heard:
                continue

            emit_event(
                "jarvis.heard",
                {"text": heard},
                source="voice"
            )

            t = normalize(heard)

            if t in {"stop", "exit", "quit"}:
                respond("goodbye")
                emit_event(
                    "jarvis.stopped",
                    {"reason": "voice_exit"},
                    source="main"
                )
                break

            cmd = extract(heard)
            if cmd is None:
                continue

            if cmd == "":
                respond("yes")
                continue

            handle_command(cmd)

    finally:
        cleanup()


def run_text_loop():
    print("Jarvis text mode started")
    print("Type commands directly. Type 'exit' to quit.")

    emit_event(
        "jarvis.started",
        {"mode": "text"},
        source="main"
    )

    try:
        while True:
            raw = input("You> ").strip()
            if not raw:
                continue
            if normalize(raw) in {"stop", "exit", "quit"}:
                respond("goodbye")
                emit_event(
                    "jarvis.stopped",
                    {"reason": "text_exit"},
                    source="main"
                )
                break
            handle_command(raw)
    finally:
        cleanup()


def main():
    parser = argparse.ArgumentParser(description="Jarvis main runtime")
    parser.add_argument("--text", action="store_true", help="Run in text-only mode")
    parser.add_argument("--health", action="store_true", help="Print runtime health and exit")
    args = parser.parse_args()

    _print_startup_health()

    if args.health:
        return

    if args.text:
        run_text_loop()
        return

    run_voice_loop()


if __name__ == "__main__":
    main()
