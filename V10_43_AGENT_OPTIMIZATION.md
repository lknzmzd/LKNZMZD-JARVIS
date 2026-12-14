# V10.43 — Agent Intelligence Optimization (candidate)

V10.42 completed its full Windows/Linux regression (49394061044). This release changes bounded orchestration, not model weights or provider defaults.

## Research and design

OpenAI [evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices) recommends task-specific continuous evaluation. NVIDIA [evaluation methodology](https://docs.nvidia.com/nemo/guardrails/latest/evaluation/evaluation-methodology) distinguishes policy compliance from operational metrics including calls and latency. These are design references, not new dependencies.

- Agent Council offers explicit single-pass (one call) or specialist/critic (at most two calls, default). Existing API callers omitting mode retain two-stage behavior. No automatic escalation, provider fallback or new tool privileges.
- Changing mode invalidates consent. The review remains same-model critique, not independent evidence. Local heuristic privacy checks run before first invocation and before resending generated drafts. Blocked critique returns an unreviewed draft; the filter is not comprehensive DLP.
- Result metadata reports selected mode, allowed call count, attempted invocations and elapsed milliseconds. Calls are application-level attempts, not proof of provider billing or model accuracy.
- General-answer agent no longer builds the full runtime/memory/tool/knowledge context snapshot on every cloud/local answer. Only fallback collects the limited runtime summary and, for unscoped non-private questions, shared memory hits. Scoped/private fallback suppresses shared semantic-memory results. Existing deterministic local answers, local knowledge, provider consent rules and explicitly requested diagnostic context remain. Legacy local knowledge and unscoped auto-memory behavior still need separate audit.

## Evaluation

Synthetic pytest cases test single-pass budgets, invalid modes, privacy checks, review refusal, successful general-answer call budget and fallback isolation. UI simulations verify mode changes invalidate consent and the selected mode is transmitted. Run python -m pytest -q tests/test_agent_council.py tests/test_agent_optimization.py and node tests/test_agent_council_ui.cjs in a disposable clone. Full CI runs both OSes.

The one-call mode has a 50% lower maximum application call count than two-call review. Actual latency, token costs and factual accuracy depend on the prompt and provider; no live NVIDIA benchmark or improved accuracy is claimed. No live provider calls during tests. A future benchmark should use curated questions, reference answers, independent grading and measured latency/token budgets; do not use confidential prompts.
