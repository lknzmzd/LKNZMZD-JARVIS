"""Authenticated browser acceptance. Only run inside a disposable dashboard."""
from pathlib import Path


def check_browser(origin, password, screenshots=None):
    from playwright.sync_api import sync_playwright, expect
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
        page.set_default_timeout(30000)
        expect.set_options(timeout=20000)
        errors = []
        calls = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda r: calls.append(r.url))
        page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin+"/") else route.abort())
        def shot(name):
            if screenshots:
                page.screenshot(path=str(Path(screenshots)/(name+".png")))
        def send(command):
            page.locator("#command-input").fill(command)
            page.locator("#command-form button[type=submit]").click()
        def login(name):
            page.locator("#operator-name").fill(name)
            page.locator("#operator-pin").fill(password)
            page.locator("#login-submit").click()
            expect(page.locator("#terminal")).to_contain_text("How can I help?", timeout=30000)
        try:
            page.goto(origin+"/", wait_until="load")
            expect(page.locator("#login-overlay")).to_be_visible()
            shot("login")
            login("accept-owner")
            expect(page.locator("#agenda-list")).to_contain_text("Synthetic acceptance task")
            send("Xatırlat sabah saat 09:00 sənədləri yoxla")
            expect(page.locator("#reminder-title")).to_have_value("sənədləri yoxla")
            assert page.locator("#reminder-date").input_value().endswith("T09:00")
            page.locator('[data-close-dialog="reminder-editor"]').click()
            send("Remind me in 30 minutes to review the design")
            expect(page.locator("#reminder-title")).to_have_value("review the design")
            page.locator("#reminder-save").click()
            expect(page.locator("#agenda-list")).to_contain_text("review the design")
            page.locator(".j-task-title",has_text="review the design").click()
            page.locator("#reminder-title").fill("Review the circuit design")
            page.locator("#reminder-save").click()
            expect(page.locator("#agenda-list")).to_contain_text("Review the circuit design")
            send("/today")
            expect(page.locator("#terminal")).to_contain_text("Review the circuit design")
            shot("workspace")
            send("/find circuit")
            expect(page.locator("#workspace-hits")).to_contain_text("Review the circuit design")
            shot("search")
            page.keyboard.press("Escape")
            expect(page.locator("#workspace-search")).not_to_be_visible()
            send("/plan Circuit review\nCheck layout\n! Confirm measurements")
            expect(page.locator("#plan-steps")).to_have_value("- | Check layout\n1 | ! Confirm measurements")
            page.locator("#plan-create").click()
            expect(page.locator("#plan-detail")).to_contain_text("Circuit review")
            page.keyboard.press("Escape")
            page.locator('button[aria-label="Complete Review the circuit design"]').click()
            expect(page.locator("#agenda-count")).to_contain_text("1 pending")
            page.locator("#open-electronics").click()
            page.locator("#bench-notebook summary").first.click()
            expect(page.locator("#bench-status")).to_contain_text("0 of 50")
            page.locator("#electronics-board").select_option("c3")
            page.locator("#electronics-board-confirmed").check()
            page.locator("#bench-label").fill("Test board")
            page.locator("#bench-reference").fill("Reference 1")
            page.locator("#bench-save").click()
            expect(page.locator("#bench-list")).to_contain_text("Test board")
            page.locator("#bench-list summary").click()
            page.once("dialog",lambda dialog:dialog.accept())
            page.get_by_role("button", name="Load as unconfirmed").click()
            expect(page.locator("#electronics-board-confirmed")).not_to_be_checked()
            expect(page.locator("#electronics-serial")).to_be_disabled()
            page.keyboard.press("Escape")
            page.set_viewport_size({"width":390,"height":844})
            shot("mobile")
            page.locator('#j-shortcuts [data-intent="remind"]').click()
            expect(page.locator("#reminder-editor")).to_be_visible()
            assert page.locator("#reminder-editor").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
            page.keyboard.press("Escape")
            with page.expect_navigation(wait_until="load"):
                page.locator("#logout-btn").click()
            expect(page.locator("#login-overlay")).to_be_visible()
            login("accept-guest")
            page.keyboard.press("Control+k")
            page.locator("#workspace-keywords").fill("circuit")
            page.locator("#workspace-query button").click()
            expect(page.locator("#workspace-hint")).to_contain_text("No matches")
            assert not page.locator("#workspace-hits").inner_text()
            assert not any('/api/command' in url or '/api/chat/stream' in url or not url.startswith(origin+'/') for url in calls)
            assert not errors, errors
            print("Authenticated command center acceptance passed.",flush=True)
        except Exception:
            shot("failure")
            print(errors, page.locator("body").inner_text()[:1000],flush=True)
            raise
        finally:
            browser.close()
