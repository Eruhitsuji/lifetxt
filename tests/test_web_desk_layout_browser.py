"""Browser regression for the Desk add-widget flow and bounded results."""

import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path

from tests.test_web_planner_browser import browser_path


class DeskLayoutBrowserTests(unittest.TestCase):
    def test_catalog_search_and_height_follow_viewport(self):
        try:
            import uvicorn
            from playwright.sync_api import expect, sync_playwright
        except ImportError:
            self.skipTest("Optional Web/Playwright dependencies unavailable")
        from lifetxt import bootstrap_legacy_surfaces

        bootstrap_legacy_surfaces()
        from lifetxt.webapp import create_app

        with (
            sync_playwright() as playwright,
            tempfile.TemporaryDirectory() as directory,
        ):
            executable = browser_path() or playwright.chromium.executable_path
            if not Path(executable).is_file():
                self.skipTest("Optional Chromium unavailable")
            source = Path(directory, "desk.txt")
            source.write_text(
                "".join(f'[ ] T "Desk sample {index}"\n' for index in range(30)),
                encoding="utf-8",
            )
            app = create_app(paths=[str(source)], read_only=True)
            server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
            with socket.socket() as listener:
                listener.bind(("127.0.0.1", 0))
                port = listener.getsockname()[1]
                thread = threading.Thread(
                    target=server.run, kwargs={"sockets": [listener]}, daemon=True
                )
                thread.start()
                try:
                    deadline = time.monotonic() + 10
                    while not server.started and time.monotonic() < deadline:
                        time.sleep(0.01)
                    self.assertTrue(server.started)
                    browser = playwright.chromium.launch(
                        executable_path=executable,
                        headless=True,
                        args=["--no-sandbox"],
                    )
                    try:
                        page = browser.new_page(viewport={"width": 1440, "height": 900})
                        page.goto(f"http://127.0.0.1:{port}/desk?lang=en")
                        expect(page.locator("#desk-refresh")).to_be_enabled()
                        search = page.locator("#search-zone")
                        expect(search).to_be_hidden()

                        page.keyboard.press("/")
                        expect(page.locator("#desk-command-reference")).to_contain_text(
                            "/search"
                        )
                        command = page.locator("#desk-command-input")
                        command.fill("/f Desk sample")
                        command.press("Enter")
                        expect(page.locator("#search")).to_contain_text("Desk sample 0")
                        page.locator("#desk-expanded-close").click()
                        expect(search).to_be_hidden()
                        self.assertIsNone(
                            page.evaluate("localStorage.getItem('desk-layout')")
                        )

                        page.keyboard.press("Control+k")
                        command.fill("/delete yes")
                        command.press("Enter")
                        expect(page.locator("#desk-command-error")).to_contain_text(
                            "read-only", ignore_case=True
                        )
                        page.locator("#desk-command-close").click()

                        page.locator("#layout-open").click()
                        editor = page.locator("#layout-content")
                        editor.locator('[data-key="add-widget"]').click()
                        editor.locator('[data-key="widget-query"]').fill("search")
                        editor.locator('[data-key="widget-destination"]').select_option(
                            "0"
                        )
                        editor.locator('[data-key="pick-search"]').click()
                        expect(editor.locator('[data-key="search"]')).to_be_focused()
                        page.locator("#layout-close").click()
                        tall = search.evaluate(
                            "element => element.getBoundingClientRect().height"
                        )

                        def query(keyword):
                            search.locator('input[name="q"]').fill(keyword)
                            search.locator('button[type="submit"]').click()

                        query("no such item")
                        expect(page.locator("#search")).to_contain_text(
                            "No matching items."
                        )
                        self.assertAlmostEqual(
                            tall, search.bounding_box()["height"], delta=1
                        )
                        query("Desk sample")
                        expect(page.locator("#search")).to_contain_text(
                            "Desk sample 29"
                        )
                        self.assertAlmostEqual(
                            tall, search.bounding_box()["height"], delta=1
                        )
                        self.assertTrue(
                            search.locator(".zb").evaluate(
                                "element => element.scrollHeight > element.clientHeight"
                            )
                        )
                        page.set_viewport_size({"width": 1440, "height": 510})
                        page.wait_for_function(
                            "initial => document.getElementById('search-zone').offsetHeight < initial",
                            arg=tall - 20,
                        )
                    finally:
                        browser.close()
                finally:
                    server.should_exit = True
                    thread.join(timeout=5)
