"""Canonical release identity; static metadata only, not a health certification."""
VERSION = "11.1.0-alpha.1"
DISPLAY_VERSION = "V11.1 Alpha 1"
TITLE = "Unified JARVIS Intelligence Platform"


def release_info():
    return {
        "version": VERSION,
        "display_version": DISPLAY_VERSION,
        "title": TITLE,
        "channel": "development-preview",
        "production_ready": False,
        "dashboard_transport": "authenticated-polling",
        "dashboard_scope": "localhost-only",
        "legacy_queue_execution": False,
        "task_sync": "opt-in-additive",
    }
