"""Regression coverage for the mobile Desk scroll boundary."""

import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path

from tests.test_web_planner_browser import browser_path


class DeskMobileScrollTests(unittest.TestCase):
    def test_viewport_resize_keeps_a_bottom_column_at_bottom_only(self):
        try:
            import uvicorn
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("Optional Web/Playwright dependencies unavailable")
        from lifetxt import bootstrap_legacy_surfaces

        bootstrap_legacy_surfaces()
        from lifetxt.webapp import create_app

        with sync_playwright() as playwright, tempfile.TemporaryDirectory() as directory:
            executable = browser_path() or playwright.chromium.executable_path
            if not Path(executable).is_file():
                self.skipTest("Optional Chromium unavailable")
            source = Path(directory, "desk.txt")
            source.write_text('[ ] T "Mobile scroll sample"\\n', encoding="utf-8")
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
                        page = browser.new_page(
                            viewport={"width": 390, "height": 844}, has_touch=True
                        )
                        page.goto(f"http://127.0.0.1:{port}/desk")
                        page.wait_for_function(
                            "document.body.dataset.deskMode === 'mobile'"
                        )
                        page.wait_for_function(
                            "() => document.querySelector('#cols .col')"
                        )
                        page.evaluate(
                            """() => {
                                const col = document.querySelector("#cols .col");
                                const filler = document.createElement("div");
                                filler.style.blockSize = "1400px";
                                col.append(filler);
                                col.scrollTop = col.scrollHeight;
                            }"""
                        )
                        page.set_viewport_size({"width": 390, "height": 700})
                        page.wait_for_function(
                            """() => {
                                const col = document.querySelector("#cols .col");
                                return col.scrollHeight - col.clientHeight - col.scrollTop <= 1;
                            }"""
                        )
                        page.evaluate(
                            'document.querySelector("#cols .col").scrollTop = 0'
                        )
                        page.set_viewport_size({"width": 390, "height": 844})
                        page.wait_for_timeout(100)
                        self.assertEqual(
                            page.locator("#cols .col").evaluate("el => el.scrollTop"), 0
                        )
                    finally:
                        browser.close()
                finally:
                    server.should_exit = True
                    thread.join(5)


if __name__ == "__main__":
    unittest.main()
