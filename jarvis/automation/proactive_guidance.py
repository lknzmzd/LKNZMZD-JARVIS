"""Redacted proactive signals derived from an authenticated local briefing."""
from jarvis.automation.context_guidance import recommend

SOURCES = {"upcoming": "tasks", "checkpoint": "plans", "ready": "plans",
           "delivery": "worker", "heartbeat": "worker", "stopping": "worker",
           "worker": "worker", "disk": "disk"}


def proactive_snapshot(briefing):
    context = recommend(briefing, limit=10)
    # Due-task notifications already have their own channel. Do not return titles,
    # reasons, identifiers, disk values, counts from task records or plan contents.
    return {"signals": [{"code": item["code"], "severity": item["severity"]}
                        for item in context["recommendations"] if item["code"] in SOURCES],
            "unavailable": context["unavailable"]}
