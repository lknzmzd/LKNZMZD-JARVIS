# V10.46 — Unified Interface & UX (candidate)

V10.45 full regression run 49491919835 and the subsequent camera diagnostic commit workflow 49497056723 passed. This change is based on the later main commit and preserves its camera diagnostic.

## Design

Existing fixed-height overrides and a crowded dock compete for console space. A final shell stylesheet unifies these rules without replacing the cockpit, spatial workspace, telemetry, profiles or authentication. On desktop (at least 1100×600 CSS pixels), the workspace is a left rail. Other sizes use a collapsible launcher, initially closed. Navigation closes it on small screens; Escape restores focus to its toggle. Active navigation exposes aria-current. Focus console is an optional tab-local layout toggle, reset on operator change, not a persisted profile or AI mode. Narrow or very short viewports allow vertical scrolling instead of clipping the command form. The original spatial gesture allowlist and explicit camera activation are unchanged.

References: [WCAG reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow), [reduced motion](https://www.w3.org/WAI/WCAG22/Techniques/css/C39.html). These are design guidance, not a compliance certification. The stylesheet respects reduced motion for major decorative animations and adds visible keyboard focus. No claim that every legacy page conforms at 320 CSS pixels.

## Verification

Run node tests/test_workspace_shell.cjs and the full CI workflow in a disposable clone. The new controller suite uses fake DOM nodes to check desktop/narrow transitions, launcher collapse, focus restoration, focus mode and reset. The browser layout smoke is separate, with synthetic local assets and no real credentials, devices or network. No production dependencies. Actual user browser, zoom, gesture/camera use and every detailed page still need acceptance. On smaller screens scrolling is deliberate; the desktop console remains bounded.

The Linux `workspace-layout` CI job installs test-only Playwright/Chromium and runs `python run_workspace_layout_check.py` against the real rendered template and styles at 1440×900, 1280×720, 390×844, 320×640 and 800×480. All operational JS is disabled except the shell controller; all non-fixture network requests are blocked. It checks sidebar position, launcher keyboard behavior, command controls in focus mode, horizontal bounds and reduced motion. This does not cover live authentication or navigation rendering. Inspect the job result before claiming browser acceptance.

## Narrow-screen validation correction

Run 49657464398 passed both reliability jobs and the first three Chromium viewports. At 320×640, automatic edge scrolling left the textarea bottom at 641.015625 CSS pixels (the permitted boundary was 641). The short-viewport case was not reached. Small-screen controls now have a scroll margin; the smoke test explicitly centers them on scrollable layouts and retains the original full-control viewport assertions, plus a center-point hit test to detect obscuration. No viewport was removed. The corrected workflow must pass before this issue can be called resolved.
