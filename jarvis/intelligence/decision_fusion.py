from typing import Dict, Any, Optional, List

from session_manager import get_active_user
from preferences import get_active_user_preferences
from habit_learning import get_active_user_learned_preferences
from context_adaptation import get_active_user_contextual_preferences
from context_adaptation import current_context_snapshot
from device_policy import evaluate_policy
from audit_log import add_audit_entry
from events import emit_event


def _copy_dict(value: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _safe_value(value: Any) -> Any:
    return value if value not in ("", None) else None


def _resolve_field(
    field_name: str,
    base_pref: Dict[str, Any],
    learned_pref: Dict[str, Any],
    contextual_pref: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Resolution priority:
    1. contextual learned value
    2. general learned value
    3. stored preference
    """
    stored_map = {
        "mode": "preferred_mode",
        "lighting": "preferred_lighting",
        "observer_behavior": "preferred_observer_behavior",
    }

    learned_map = {
        "mode": "learned_mode",
        "lighting": "learned_lighting",
        "observer_behavior": "learned_observer_behavior",
    }

    candidates: List[Dict[str, Any]] = []

    contextual_value = _safe_value(contextual_pref.get(learned_map[field_name]))
    if contextual_value is not None:
        candidates.append({
            "source": "contextual",
            "value": contextual_value,
            "priority": 1,
        })

    learned_value = _safe_value(learned_pref.get(learned_map[field_name]))
    if learned_value is not None:
        candidates.append({
            "source": "habit_learning",
            "value": learned_value,
            "priority": 2,
        })

    stored_value = _safe_value(base_pref.get(stored_map[field_name]))
    if stored_value is not None:
        candidates.append({
            "source": "stored_preference",
            "value": stored_value,
            "priority": 3,
        })

    if candidates:
        selected = sorted(candidates, key=lambda item: item["priority"])[0]
        return {
            "field": field_name,
            "value": selected["value"],
            "source": selected["source"],
            "candidates": candidates,
            "resolved": True,
        }

    return {
        "field": field_name,
        "value": None,
        "source": "none",
        "candidates": [],
        "resolved": False,
    }


def _build_policy_constraints(active_user: Optional[str]) -> Dict[str, Any]:
    checks = {
        "lights_on": evaluate_policy("lights_on", identity_name=active_user),
        "observer_scan": evaluate_policy("observer_scan", identity_name=active_user),
        "observer_alert": evaluate_policy("observer_alert", identity_name=active_user),
        "door_unlock": evaluate_policy("door_unlock", identity_name=active_user),
    }

    blocked_reasons = []
    for result in checks.values():
        if not result.get("allowed", False):
            reason = result.get("reason")
            if reason:
                blocked_reasons.append(reason)

    return {
        "checks": checks,
        "lights_allowed": checks["lights_on"].get("allowed", False),
        "observer_scan_allowed": checks["observer_scan"].get("allowed", False),
        "observer_alert_allowed": checks["observer_alert"].get("allowed", False),
        "door_unlock_allowed": checks["door_unlock"].get("allowed", False),
        "blocked_reasons": blocked_reasons,
    }


def _apply_policy_constraints(fused: Dict[str, Any]) -> Dict[str, Any]:
    active_user = fused.get("active_user")
    constraints = _build_policy_constraints(active_user)
    fused["policy_constraints"] = constraints

    observer_value = fused["observer_behavior"]["value"]

    if observer_value == "observer_scan" and not constraints["observer_scan_allowed"]:
        if constraints["observer_alert_allowed"]:
            fused["observer_behavior"] = {
                "field": "observer_behavior",
                "value": "observer_alert",
                "source": "policy_fallback_from_scan",
                "resolved": True,
                "candidates": fused["observer_behavior"].get("candidates", []),
            }
        else:
            fused["observer_behavior"] = {
                "field": "observer_behavior",
                "value": "observer_idle",
                "source": "policy_fallback_to_idle",
                "resolved": True,
                "candidates": fused["observer_behavior"].get("candidates", []),
            }

    elif observer_value == "observer_alert" and not constraints["observer_alert_allowed"]:
        fused["observer_behavior"] = {
            "field": "observer_behavior",
            "value": "observer_idle",
            "source": "policy_fallback_to_idle",
            "resolved": True,
            "candidates": fused["observer_behavior"].get("candidates", []),
        }

    if fused["lighting"]["value"] and not constraints["lights_allowed"]:
        fused["lighting"] = {
            "field": "lighting",
            "value": "blocked",
            "source": "policy_block",
            "resolved": True,
            "candidates": fused["lighting"].get("candidates", []),
        }

    return fused


def _build_execution_recommendations(fused: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "mode": fused["mode"]["value"],
        "lighting": fused["lighting"]["value"],
        "observer_behavior": fused["observer_behavior"]["value"],
        "door_unlock_allowed": fused["policy_constraints"]["door_unlock_allowed"],
    }


def _calculate_decision_quality(fused: Dict[str, Any]) -> Dict[str, Any]:
    resolved_fields = 0
    policy_blocks = len(fused.get("policy_constraints", {}).get("blocked_reasons", []))

    for key in ["mode", "lighting", "observer_behavior"]:
        if fused.get(key, {}).get("resolved", False):
            resolved_fields += 1

    score = resolved_fields / 3.0

    if policy_blocks > 0:
        score = max(0.0, score - 0.1)

    if score >= 0.9:
        label = "high"
    elif score >= 0.5:
        label = "medium"
    else:
        label = "low"

    return {
        "resolved_fields": resolved_fields,
        "policy_block_count": policy_blocks,
        "score": round(score, 3),
        "label": label,
    }


def build_fused_decision() -> Dict[str, Any]:
    active_user = get_active_user()
    base_pref = _copy_dict(get_active_user_preferences())
    learned_pref = _copy_dict(get_active_user_learned_preferences())
    contextual_pref = _copy_dict(get_active_user_contextual_preferences())
    context = _copy_dict(current_context_snapshot())

    fused = {
        "active_user": active_user,
        "context": context,
        "base_preferences": base_pref,
        "habit_preferences": learned_pref,
        "contextual_preferences": contextual_pref,
        "mode": _resolve_field("mode", base_pref, learned_pref, contextual_pref),
        "lighting": _resolve_field("lighting", base_pref, learned_pref, contextual_pref),
        "observer_behavior": _resolve_field("observer_behavior", base_pref, learned_pref, contextual_pref),
    }

    fused = _apply_policy_constraints(fused)
    fused["execution_recommendations"] = _build_execution_recommendations(fused)
    fused["decision_quality"] = _calculate_decision_quality(fused)

    add_audit_entry(
        "decision_fusion",
        "build_fused_decision",
        "executed",
        f"built fused decision for {active_user}",
        fused
    )

    emit_event(
        "decision_fusion.built",
        {
            "active_user": active_user,
            "mode": fused["mode"],
            "lighting": fused["lighting"],
            "observer_behavior": fused["observer_behavior"],
            "decision_quality": fused["decision_quality"],
            "execution_recommendations": fused["execution_recommendations"],
        },
        source="decision_fusion"
    )

    return fused


def fused_decision_summary() -> str:
    fused = build_fused_decision()

    active_user = fused.get("active_user") or "none"
    mode_value = fused["mode"].get("value") or "none"
    mode_source = fused["mode"].get("source") or "none"
    lighting_value = fused["lighting"].get("value") or "none"
    lighting_source = fused["lighting"].get("source") or "none"
    observer_value = fused["observer_behavior"].get("value") or "none"
    observer_source = fused["observer_behavior"].get("source") or "none"

    return (
        f"Active user={active_user} | "
        f"mode={mode_value} ({mode_source}) | "
        f"lighting={lighting_value} ({lighting_source}) | "
        f"observer={observer_value} ({observer_source}) | "
        f"quality={fused['decision_quality']['label']} ({fused['decision_quality']['score']}) | "
        f"context={fused['context']}"
    )