# V10.14 — Intelligent Tool Orchestration (candidate)

## Scope

A deliberately bounded, deterministic local workflow engine integrated into the authenticated Auto / commands dashboard route. The existing reasoning, vision, memory, approval and hardware modules remain unchanged. This is not a general autonomous agent or a security audit of the legacy execution paths.

- Preview validates the complete sequence without invoking any tool.
- Explicit run validates before execution and supports at most six steps and 600 characters.
- Local tools: time, system (platform and Python), project disk capacity, battery (optional psutil), and bounded arithmetic.
- Arithmetic permits basic numeric operations, excludes exponentiation and arbitrary Python, and supports $prev only for consecutive calculations.
- Steps report status and elapsed time; after a failure, later steps are skipped.
- No cloud calls, automatic replay, camera access, shell commands, or state-changing actions on this new route.
- The authenticated session is supplied by the existing dashboard session verifier, not by a client-supplied operator name.

## Local verification

The V10.13 public archive was used as the local test baseline; its dashboard blob matched the GitHub baseline. The 88 existing tests and 19 new workflow test cases passed (107 total). Python compilation of changed modules passed. The full Flask server and Windows hardware were not tested in this environment because optional/runtime dependencies were missing. The existing legacy router and approval pathways still require separate hardening.

## Windows acceptance

Sign in, select Auto / commands, then enter:

    tool workflow help
    tool workflow plan: system; disk; time
    tool workflow run: system; disk; time
    tool workflow run: calculate 17*19; calculate $prev/2; time
    tool workflow run: calculate 1/0; time
    tool workflow run: time; unknown

Expect preview only, measured local output, 323 then 161.5, skipped steps after failure, and complete rejection of unknown tools. Sign out and confirm workflows require login. Verify ordinary text chat and previously saved facts still work. Do not test unsafe hardware commands.

No configuration or personal data migration is required. Review the branch and test before merging into main.
