import re

from memory import (
    remember_note,
    get_notes,
    clear_notes,
    get_last_command,
    get_last_response,
    get_last_screenshot,
    add_task,
    list_tasks,
    mark_task_done,
    clear_tasks,
)
from state import get_last_task, set_last_task


def productivity_handle_memory(command: str):
    t = command.lower().strip()

    if t.startswith("remember that "):
        note = command[14:].strip()
        if note:
            remember_note(note)
            return f"I will remember that {note}"
        return "There is nothing to remember."

    if t.startswith("remember "):
        note = command[9:].strip()
        if note:
            remember_note(note)
            return f"I will remember that {note}"
        return "There is nothing to remember."

    if "what do you remember" in t or "show memory" in t:
        notes = get_notes()
        if not notes:
            return "I do not remember anything yet."
        return "Here is what I remember: " + " | ".join(notes)

    if "clear memory" in t or "forget everything" in t:
        clear_notes()
        return "Memory cleared."

    if "what was my last command" in t:
        last_command = get_last_command()
        if not last_command:
            return "I do not have a last command yet."
        return f"Your last command was: {last_command}"

    if "what was your last response" in t:
        last_response = get_last_response()
        if not last_response:
            return "I do not have a last response yet."
        return f"My last response was: {last_response}"

    if "what was my last screenshot" in t or "where is my last screenshot" in t:
        last_screenshot = get_last_screenshot()
        if not last_screenshot:
            return "There is no saved screenshot yet."
        return f"Your last screenshot was saved as {last_screenshot}"

    return None


def productivity_handle_tasks(command: str):
    t = command.lower().strip()

    if t.startswith("add task "):
        task_text = command[len("add task "):].strip()
        if not task_text:
            return "Task text is missing."
        task_id = add_task(task_text)
        set_last_task(task_text)
        return f"Task {task_id} added: {task_text}"

    if "show tasks" in t or "list tasks" in t:
        tasks = list_tasks()
        if not tasks:
            return "There are no tasks."
        parts = []
        for task in tasks:
            status = "done" if task["done"] else "pending"
            parts.append(f"{task['id']}: {task['text']} [{status}]")
        return "Tasks: " + " | ".join(parts)

    if t.startswith("mark task "):
        match = re.search(r"mark task (\d+) done", t)
        if match:
            task_id = int(match.group(1))
            if mark_task_done(task_id):
                return f"Task {task_id} marked done."
            return "Task not found."
        return "Use this format: mark task 1 done"

    if "clear tasks" in t:
        clear_tasks()
        return "All tasks cleared."

    if "what was my last task" in t:
        last_task = get_last_task()
        if not last_task:
            return "There is no last task yet."
        return f"Your last task was {last_task}"

    return None