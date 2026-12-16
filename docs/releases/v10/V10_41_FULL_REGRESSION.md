# V10.41 — Full Regression & Stabilization (candidate)

V10.40 reliability workflow 49275461010 completed successfully on Windows and Linux. It covered a selected 13 Python modules and two controller suites, not the entire repository. The repository contained 32 Python test modules and 15 controller suites before V10.41.

## Changes

- Full Python discovery via pytest and all test_*.cjs controller scripts via run_browser_tests.py, on Python 3.12 Windows/Linux runners. A JavaScript failure does not stop remaining suites; Python test failures do not skip the controller step.
- CI uses clean ephemeral checkouts, offline provider default, empty AI keys, simulation enabled and physical hardware/camera/voice disabled. Individual provider tests may explicitly override configuration using synthetic credentials and mocks.
- Added real Flask application integration tests for rendering, static assets, local operator login/logout, owner/guest separation, task mutation authorization, briefing data, proactive redaction and quarantined queue endpoints.
- Isolated legacy upgraded-core memory tests from the normal semantic memory file.

## Run locally

Use a separate disposable clone with no runtime data, credentials, devices or live services. Install requirements and pytest, then run:

```sh
python -m pytest -q tests
python run_browser_tests.py
```

Do not run the full legacy suite against your operational data directory. Some existing tests use project-relative or absolute paths and have not yet been individually certified for production-data isolation.

## Release gate

Check both OS workflow conclusions and actual test logs before claiming all tests pass. No physical hardware, actual camera, live cloud providers, interactive Windows browser, SSH or server deployment is certified by these tests. The controller scripts simulate UI behavior; Flask test client does not launch a live browser. Full CI is a release-candidate validation step, not a comprehensive security review. Fix failing tests without weakening expected safety semantics before adding new features.
