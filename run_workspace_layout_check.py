"""Chromium layout smoke: real template/CSS, isolated shell JS, no live API."""
from pathlib import Path
from urllib.parse import urlsplit
import mimetypes

from flask import Flask, render_template
from jarvis.runtime.release_info import release_info
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
ORIGIN = "http://jarvis-layout.test"
VIEWPORTS = [(1440, 900), (1280, 720), (390, 844), (320, 640), (800, 480)]


def main():
    app = Flask(__name__, template_folder=str(ROOT / "templates"),
                static_folder=str(ROOT / "static"))
    with app.test_request_context("/"):
        html = render_template("dashboard.html", release=release_info())

    def serve(route):
        url = urlsplit(route.request.url)
        if url.scheme != "http" or url.netloc != "jarvis-layout.test":
            return route.abort()
        if url.path == "/":
            return route.fulfill(status=200, content_type="text/html", body=html)
        if not url.path.startswith("/static/"):
            return route.abort()
        path = (ROOT / url.path.lstrip("/")).resolve()
        if not path.is_relative_to(ROOT / "static") or not path.is_file():
            return route.abort()
        # The test deliberately runs only the shell controller. No camera,
        # provider, login, telemetry or other operational scripts are executed.
        if path.suffix == ".js" and path.name != "workspace_shell.js":
            return route.fulfill(status=200, content_type="application/javascript", body="")
        return route.fulfill(status=200, content_type=mimetypes.guess_type(path)[0] or
                             "application/octet-stream", body=path.read_bytes())

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for width, height in VIEWPORTS:
            context = browser.new_context(viewport={"width": width, "height": height},
                                          reduced_motion="reduce", service_workers="block")
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("**/*", serve)
            page.goto(ORIGIN + "/", wait_until="load")
            assert release_info()["display_version"] in page.title()
            toggle = page.locator("#workspace-toggle")
            content = page.locator("#workspace-dock-content")
            focus = page.locator("#console-focus")
            wide = width >= 1100 and height >= 600
            assert content.is_visible() == wide, (width, height, "initial launcher")
            if wide:
                dock = page.locator(".workspace-dock").bounding_box()
                main = page.locator("#main-content").bounding_box()
                assert dock["x"] + dock["width"] <= main["x"] + 1
            else:
                toggle.click()
                assert content.is_visible()
                page.locator('#top-nav [data-page="memory"]').focus()
                page.keyboard.press("Escape")
                assert not content.is_visible()
                assert toggle.evaluate("(el) => el === document.activeElement")
            focus.click()
            assert focus.get_attribute("aria-pressed") == "true"
            assert not page.locator(".hud-hero-grid").is_visible()
            assert not page.locator(".hud-footer-bar").is_visible()
            for selector in ("#command-input", '#command-form button[type="submit"]', "#mic-btn"):
                node = page.locator(selector)
                # Small screens intentionally scroll. Center the control rather
                # than relying on edge alignment and fractional scroll rounding.
                if not wide:
                    node.evaluate("(el) => el.scrollIntoView({block:'center', inline:'nearest', behavior:'instant'})")
                else:
                    node.scroll_into_view_if_needed()
                rect = node.bounding_box()
                assert rect is not None and rect["width"] > 0 and rect["height"] > 0, (width, height, selector)
                assert rect["x"] >= -1 and rect["x"] + rect["width"] <= width + 1, (width, height, selector, rect)
                assert rect["y"] >= -1 and rect["y"] + rect["height"] <= height + 1, (width, height, selector, rect)
                assert node.evaluate("(el) => {const r=el.getBoundingClientRect();const hit=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return hit===el||el.contains(hit);}") , (width, height, selector, "control obscured")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
            assert page.locator(".brand-orb").evaluate("(el) => getComputedStyle(el).animationName") == "none"
            focus.click()
            assert focus.get_attribute("aria-pressed") == "false"
            assert not errors, errors
            context.close()
            print(f"Chromium shell layout: {width}x{height} passed", flush=True)
        browser.close()


if __name__ == "__main__":
    main()
