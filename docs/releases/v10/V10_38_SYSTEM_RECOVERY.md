# V10.38 — Automated System Recovery (candidate)

## Audit and architecture decision

The legacy recovery_engine can repeat primary actions and run configured fallbacks; job_queue includes hardware/security actions and persists running jobs without crash reconciliation. The safe_executor does not establish that every legacy path is audited. Do not extend these mechanisms to autonomous hardware, security or job recovery. The new isolated supervisor launches only the V10.36 loopback relay. No changes to authentication, device actions, tasks, personal stores or existing relay transport.

Research:
- AWS Builders' Library: [Timeouts, retries and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) and [Making retries safe](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/). Apply bounded jittered retries to process starts, not replay of application requests.
- Microsoft Azure [Circuit Breaker](https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker). Apply a terminal restart budget/manual intervention rather than claiming a full half-open circuit breaker.
- [systemd.service](https://freedesktop.org/software/systemd/man/latest/systemd.service.html): distinguish intentional stops and failures, delay and limit restarts. Prefer native service managers for unattended production deployment; this is a portable foreground alternative.
- [Python 3.12 subprocess](https://docs.python.org/3.12/library/subprocess.html): retain the child process handle; use bounded waits and explicit termination, not shell commands or PID scanning.

## Operation

On the trusted server, after setting up the V10.36 relay token and dependencies, stop the old relay and run:

```sh
python relay_supervisor.py --port 8765
```

This replaces the normal serve command while the supervisor is running. It never creates or rotates a token. The relay continues listening on 127.0.0.1 only. Use SSH tunnels as before. Stop the foreground supervisor with Ctrl+C; POSIX SIGTERM is also handled. It waits on its own child, terminates it on stop, and escalates to killing that child only if needed. Windows termination can be abrupt. Normal exit or recognized interruption exit codes never trigger restart. A failed launch or a nonzero unexpected exit in under 10 seconds requires manual review. Other unexpected exits receive at most three restarts per invocation: delays of 2–3, 4–5 and 8–9 seconds. The budget does not reset automatically; stop or restart the supervisor manually only after investigation. JSON lifecycle events go to stdout; child logs are separate and inherited.

## Limits and failure modes

- This supervises process exit, not responsiveness or readiness. A hung child will not be restarted automatically.
- If the supervisor itself is forcibly killed or the machine loses power, no recovery or child cleanup is guaranteed. Do not run alongside another service manager or another relay on the same port.
- The 10-second startup threshold is a conservative heuristic, not evidence of a transient fault.
- No request replay, automatic import, database repair, hardware control, credential changes, arbitrary commands or remote recovery endpoints.
- The mailbox may contain a committed upload whose response was lost during a crash. Check relay status before retrying. Do not assume restart proves storage integrity.
- This is not a Windows Service, boot-start daemon or high-availability deployment. No live server deployment in this release.

## Verification

Run python -m pytest -q tests/test_relay_supervisor.py. Local Linux/Python 3.13 tests: 20 passed, including synthetic real subprocess exit, restart, stop and POSIX SIGTERM cleanup; restart budget, startup floor, backoff cancellation, invalid ports and fixed command tested. These are supervisor tests, not actual Waitress service integration. Windows/Python 3.12, live relay and full repository regression remain unverified until separately executed. Test-only source blob: c1547b6e84f355481129462f4323f6e2fe3c4a73; supervisor blob: bf7e3a69cc14ef787bb27595510227c90d7925f9.
