from jarvis.intelligence.decision_fusion import build_fused_decision, fused_decision_summary


def fusion_status():
    return fused_decision_summary()


def fusion_show_full():
    return str(build_fused_decision())


def fusion_show_mode():
    fused = build_fused_decision()
    result = fused["mode"]
    return f"Fused mode: {result['value']} | source={result['source']}"


def fusion_show_lighting():
    fused = build_fused_decision()
    result = fused["lighting"]
    return f"Fused lighting: {result['value']} | source={result['source']}"


def fusion_show_observer():
    fused = build_fused_decision()
    result = fused["observer_behavior"]
    return f"Fused observer behavior: {result['value']} | source={result['source']}"