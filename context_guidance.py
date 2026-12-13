"""Explicit, local context guidance over a verified operator's briefing.

Rules only: never execute actions, infer location/occupancy or call a provider.
"""
MODES = ("balanced", "focus", "planning", "maintenance")


def recommend(briefing, mode="balanced", *, limit=5):
    if mode not in MODES:
        raise ValueError("Invalid context mode.")
    tasks, plans, worker, disk = (briefing[k] for k in ("tasks", "plans", "worker", "disk"))
    candidates = []
    missing = [k for k in ("tasks", "plans", "worker", "disk") if not briefing[k]["available"]]

    def add(code, category, severity, title, reason, target=None):
        candidates.append(dict(code=code, category=category, severity=severity,
                               title=title, reason=reason, target=target))

    if tasks["available"]:
        if tasks["due_count"]:
            task = tasks["due"][0]
            add("due", "focus", "high" if task["priority"] == "high" else "normal",
                "Review due tasks", f'{tasks["due_count"]} due; first by priority is {task["priority"]}.', task["title"])
        if tasks["upcoming_count"]:
            task = tasks["upcoming"][0]
            add("upcoming", "focus", "normal", "Prepare upcoming tasks",
                f'{tasks["upcoming_count"]} pending within 24 hours.', task["title"])
    if plans["available"]:
        checkpoints = [p for p in plans["active"] if p["review_required"]]
        ready = [p for p in plans["active"] if p["ready"]]
        if checkpoints:
            add("checkpoint", "planning", "normal", "Review plan checkpoints",
                f'{plans["checkpoint_count"]} checkpoints need explicit review.', checkpoints[0]["goal"])
        if ready:
            add("ready", "planning", "normal", "Continue an active plan",
                "A plan has a ready step with prerequisites satisfied.", ready[0]["goal"])
    if worker["available"]:
        if worker["failed"] or worker["reserved"]:
            add("delivery", "maintenance", "high", "Check reminder delivery",
                f'{worker["failed"]} failed and {worker["reserved"]} unconfirmed current attempts.')
        if worker["state"] == "stale":
            add("heartbeat", "maintenance", "high", "Inspect reminder worker", "Worker heartbeat is stale.")
        elif worker["state"] == "running" and worker["stop_requested"]:
            add("stopping", "maintenance", "normal", "Check pending shutdown", "A graceful stop was requested.")
        elif worker["state"] == "stopped" and tasks["available"] and (tasks["due_count"] or tasks["upcoming_count"]):
            add("worker", "maintenance", "normal", "Consider starting reminders",
                "The optional desktop worker is stopped and tasks are due or upcoming.")
    if disk["available"] and disk["total_bytes"] > 0:
        free, total = disk["free_bytes"], disk["total_bytes"]
        if free < 1024**3 or free / total < 0.05:
            add("disk", "maintenance", "high", "Check project disk capacity",
                "Free space is below 1 GiB or 5% of the project volume.")
    # Critical maintenance and high-priority due tasks remain visible in every mode.
    # Otherwise prefer the explicitly selected context; stable sort preserves rule order.
    candidates.sort(key=lambda c: (c["severity"] != "high",
                                  mode != "balanced" and c["category"] != mode))
    return dict(mode=mode, recommendations=candidates[:limit], total=len(candidates),
                unavailable=missing)
