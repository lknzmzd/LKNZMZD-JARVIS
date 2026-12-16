"""Canonical release identity; static metadata only, not a health certification."""
VERSION = "11.0.0-rc.3"
DISPLAY_VERSION = "V11.0 RC3"
TITLE = "Unified JARVIS Intelligence Platform"


def release_info():
    return {
        "version": VERSION,
        "display_version": DISPLAY_VERSION,
        "title": TITLE,
        "channel": "release-candidate",
        "production_ready": False,
        "dashboard_transport": "authenticated-polling",
        "dashboard_scope": "localhost-only",
        "legacy_queue_execution": False,
        "task_sync": "opt-in-additive",
    }
