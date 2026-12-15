# V10.45 — Performance & Resource Optimization (candidate)

V10.44 full Windows/Linux workflow 49420210721 completed successfully.

## Audit and changes

Core refresh formerly issued seven parallel HTTP reads every six seconds, followed by detailed page loads. Spotify was polled every 2.2 seconds even when inactive. Neither loop enforced single flight or visibility. Detailed memory pages were rebuilt during review. V10.45 introduces a tab-local read coordinator with independent core and Spotify channels. Automatic refreshes skip when signed out, hidden, processing a command, in flight, or not yet due. Explicit refresh may join an active read; it is not guaranteed to start a new sample. The five-second tick schedules core at 15 seconds, Spotify at 10 seconds while playing and 30 otherwise. Detailed page data loads on navigation or explicit refresh, not on the core poll. Existing dedicated telemetry, reminder and proactive schedules remain unchanged. Core/Spotify responses are gated against token changes and abort; reset aborts outstanding reads. Core/Spotify browser deadlines are 30/45 seconds, not server-side cancellation guarantees. This does not serialize arbitrary explicit detailed-page requests or other API operations. Multiple tabs remain independent.

## Deterministic request budget

In an ideal one-hour visible authenticated session with instantaneous successful reads, no manual refresh or commands: core previously 600 batches × 7 = 4,200 HTTP requests; new 240 × 7 = 1,680 (60% fewer). Spotify formerly approximately 1,636 requests/hour; new 120 idle or 360 playing (approximately 93% or 78% fewer). Combined core/Spotify request count goes from approximately 5,836 to 1,800 idle or 2,040 playing. These are schedule counts, not measured CPU/RAM, server request latency, Spotify upstream calls or battery savings. Actual traffic varies with response durations, interaction, browser scheduling and state. Other background traffic is excluded. No cross-tab or server-side caching of personal responses.

## Verification

Run node tests/test_poll_gate.cjs in a disposable clone. The deterministic scheduler exercises interval boundaries, manual coalescing, independent channels, session changes, timeout invalidation, hidden/busy gating, and simulated one-hour budgets. Full CI discovers the new controller suite automatically. Real browser and CPU/RAM before/after profiling remain separate acceptance checks. Use the same device, provider configuration, page and workload when measuring actual resource usage.
