from events import emit_event
from audit_log import add_audit_entry
from device_policy import (
    policy_summary,
    set_policy_enabled,
    evaluate_policy,
    get_policy_rules,
)


def _emit_policy_event(event_type: str, payload: dict, level: str = "info"):
    emit_event(
        event_type,
        payload,
        source="policy",
        level=level,
    )


def _audit_policy(action: str, result: str, explanation: str, context: dict | None = None, severity: str = "info"):
    add_audit_entry(
        "policy",
        action,
        result,
        explanation,
        context or {},
        severity=severity,
    )


def policy_status():
    summary = policy_summary()
    context = summary.get("context", {})
    rules = summary.get("rules", {})

    active_routines = context.get("active_routines", [])
    active_routines_text = ", ".join(active_routines) if active_routines else "none"

    enabled_rule_count = len([name for name, value in rules.items() if value])

    return (
        f"Policy enabled={summary.get('enabled')} | "
        f"security_mode={context.get('security_mode')} | "
        f"quiet_hours={context.get('quiet_hours_now')} | "
        f"active_routines={active_routines_text} | "
        f"enabled_rules={enabled_rule_count}"
    )


def policy_enable():
    enabled = set_policy_enabled(True)

    payload = {
        "enabled": enabled,
        "summary": policy_summary(),
    }

    _emit_policy_event("policy.enabled", payload)
    _audit_policy(
        action="enable_policy",
        result="executed",
        explanation="device policy enabled",
        context=payload,
    )

    return "Device policy enabled."


def policy_disable():
    enabled = set_policy_enabled(False)

    payload = {
        "enabled": enabled,
        "summary": policy_summary(),
    }

    _emit_policy_event("policy.disabled", payload)
    _audit_policy(
        action="disable_policy",
        result="executed",
        explanation="device policy disabled",
        context=payload,
        severity="warning",
    )

    return "Device policy disabled."


def policy_check(
    action_name: str,
    identity_name: str | None = None,
    manual_override: bool = False,
):
    action_name = str(action_name).strip()
    if not action_name:
        return "Action name is missing."

    result = evaluate_policy(
        action_name=action_name,
        manual_override=manual_override,
        identity_name=identity_name,
    )

    payload = {
        "action_name": action_name,
        "identity_name": identity_name,
        "manual_override": manual_override,
        "allowed": result.get("allowed"),
        "reason": result.get("reason"),
        "matched_rule": result.get("matched_rule"),
        "policy_enabled": result.get("policy_enabled"),
        "context": result.get("context"),
    }

    _emit_policy_event(
        "policy.checked",
        payload,
        level="info" if result.get("allowed", False) else "warning",
    )

    _audit_policy(
        action=action_name,
        result="allowed" if result.get("allowed", False) else "blocked",
        explanation=result.get("reason", "policy check completed"),
        context=payload,
        severity="info" if result.get("allowed", False) else "warning",
    )

    return (
        f"Policy check for {action_name}: allowed={result.get('allowed')} | "
        f"reason={result.get('reason')} | "
        f"matched_rule={result.get('matched_rule')} | "
        f"policy_enabled={result.get('policy_enabled')}"
    )


def policy_rules_summary():
    rules = get_policy_rules()
    if not rules:
        return "No policy rules configured."

    parts = []
    for name, enabled in sorted(rules.items()):
        parts.append(f"{name}={enabled}")

    return "Policy rules: " + " | ".join(parts)