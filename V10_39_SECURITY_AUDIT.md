# V10.39 — Security & Architecture Audit (candidate)

## Scope and decisions

The previous V10.38 reliability CI run 49177652658 completed successfully. This upgrade introduces a default-authenticated HTTP perimeter, rather than trying to certify every legacy operation. Design references: OWASP Authorization and REST Security Cheat Sheets (https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html and https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html), OWASP WebSocket Security (https://cheatsheetseries.owasp.org/cheatsheets/WebSocket_Security_Cheat_Sheet.html), Flask security considerations (https://flask.palletsprojects.com/en/stable/web-security/).

- Local-only bind, loopback source check, localhost/127.0.0.1 host allowlist, same-origin check, browser fetch metadata checks, no debug/reloader.
- Public shell/static files, local account names/roles (not notes) and JSON login only. All other APIs require a session. Shared legacy routes require owner/admin; a limited explicitly scoped personal endpoint list remains available to other authenticated roles. Other role features may return 403 until individually audited.
- Identity role revalidation at session lookup, no body-selected identity fallback in the dashboard authorization helper.
- Legacy WebSocket monitor disabled, authenticated polling replaces it. Read-only monitor routes and opening the shell no longer start the legacy job worker.
- New Spotify OAuth linking is temporarily disabled until its callback/state lifecycle is redesigned; existing authorized playback remains available to owner/admin. No callback content is rendered by the quarantined endpoint.
- No-store, nosniff, anti-framing, no-referrer headers. Logout reloads dashboard to clear old rendered content.

## Remaining work

No claim of production readiness. Owner/admin legacy actions, approval lifecycle and job execution still need per-action authorization and safe crash semantics. Browser tokens remain in local storage, local JSON session concurrency and credential-change revocation require redesign, login throttling is absent, local stores are not encrypted, and same-host malware is outside this perimeter. Existing background jobs may continue after logout. Some legacy handlers may still use ambient state internally. Do not expose dashboard or relay through public proxies. Actual browser acceptance and live integrations remain pending. The temporary OAuth and WebSocket restrictions are intentional compatibility changes.

## Verification

New Flask fixture tests cover owner/admin versus guest access, missing and invalid credentials, host, source and origin checks, login JSON, quarantined routes and response headers. CI extends the V10.38 workflow with boundary and public setup tests. Run python -m pytest -q tests/test_dashboard_boundary.py tests/test_public_setup.py tests/test_dashboard_routes.py. These fixture tests do not import the actual dashboard; test login, owner task operations, logout, existing Spotify playback and polling in Windows separately. CI results must be checked before further feature development.
