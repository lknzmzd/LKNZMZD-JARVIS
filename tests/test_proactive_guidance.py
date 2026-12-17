from jarvis.automation.proactive_guidance import proactive_snapshot


def test_redacted_signals_and_existing_due_channel():
    b = dict(tasks=dict(available=True, due_count=1, upcoming_count=1,
                        due=[dict(title="SECRET", priority="high")],
                        upcoming=[dict(title="PRIVATE", priority="normal")]),
             plans=dict(available=True, checkpoint_count=1,
                        active=[dict(goal="PRIVATE PLAN", ready=1, review_required=1)]),
             worker=dict(available=True, failed=1, reserved=1, state="stale", stop_requested=False),
             disk=dict(available=True, free_bytes=1, total_bytes=10000000000))
    result = proactive_snapshot(b)
    assert {s["code"] for s in result["signals"]} == {"upcoming", "checkpoint", "ready", "delivery", "heartbeat", "disk"}
    assert all(set(s) == {"code", "severity"} for s in result["signals"])
    assert "PRIVATE" not in str(result) and "SECRET" not in str(result)


def test_partial_context():
    b = dict(tasks=dict(available=False), plans=dict(available=False),
             worker=dict(available=False), disk=dict(available=True, free_bytes=1, total_bytes=10))
    result = proactive_snapshot(b)
    assert result["signals"] == [{"code": "disk", "severity": "high"}]
    assert result["unavailable"] == ["tasks", "plans", "worker"]


def test_empty_context():
    b = dict(tasks=dict(available=False), plans=dict(available=False),
             worker=dict(available=False), disk=dict(available=False))
    result = proactive_snapshot(b)
    assert not result["signals"] and len(result["unavailable"]) == 4
