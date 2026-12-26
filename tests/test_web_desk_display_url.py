"""Desk short URL display parameters for IoT clients (#2238)."""

import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path

from tests.test_web_planner_browser import browser_path

VISIBLE = """() => [...document.querySelectorAll("section.zone")]
  .filter(el => el.getClientRects().length && !el.hidden)
  .map(el => el.id.replace("-zone", ""))"""


class DeskDisplayUrlTests(unittest.TestCase):
    def test_short_url_parameters(self):
        try:
            import uvicorn
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("Optional Web/Playwright dependencies unavailable")
        from lifetxt import bootstrap_legacy_surfaces

        bootstrap_legacy_surfaces()
        from lifetxt.webapp import create_app

        with sync_playwright() as pw, tempfile.TemporaryDirectory() as d:
            exe = browser_path() or pw.chromium.executable_path
            if not Path(exe).is_file():
                self.skipTest("Optional Chromium unavailable")
            src = Path(d, "desk.txt")
            src.write_text('[ ] T "Sample"\n', encoding="utf-8")
            with socket.socket() as s:
                s.bind(("127.0.0.1", 0))
                port = s.getsockname()[1]
            server = uvicorn.Server(
                uvicorn.Config(
                    create_app(paths=[str(src)], read_only=True),
                    host="127.0.0.1",
                    port=port,
                    log_level="error",
                )
            )
            thread = threading.Thread(target=server.run, daemon=True)
            thread.start()
            while not server.started:
                time.sleep(0.05)
            browser = pw.chromium.launch(executable_path=exe)
            try:
                def open_desk(query):
                    page = browser.new_page(viewport={"width": 1200, "height": 800})
                    errors = []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.goto(f"http://127.0.0.1:{port}/desk?{query}")
                    page.wait_for_timeout(500)
                    self.assertEqual(errors, [], query)
                    return page

                page = open_desk("widgets=clock,tasks&cols=2")
                self.assertEqual(sorted(page.evaluate(VISIBLE)), ["clock", "tasks"])
                page.close()

                page = open_desk("display=clock-only")
                self.assertEqual(page.evaluate(VISIBLE), ["clock"])
                page.close()

                page = open_desk("display=eink-small")
                self.assertEqual(
                    page.evaluate("document.documentElement.dataset.profile"), "eink"
                )
                page.close()

                page = open_desk("widgets=bogus,nonsense&refresh=abc&display=nope")
                self.assertGreaterEqual(len(page.evaluate(VISIBLE)), 3)
                page.close()

                page = open_desk("display=clock-only&refresh=120")
                self.assertEqual(
                    page.evaluate("document.getElementById('desk-refresh-interval').value"),
                    "120000",
                )
                page.close()
            finally:
                browser.close()
                server.should_exit = True
                thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
