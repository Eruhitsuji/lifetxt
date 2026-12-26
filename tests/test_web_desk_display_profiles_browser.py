"""Desk viewport x profile matrix (#2236)."""

import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path

from tests.test_web_planner_browser import browser_path

VIEWPORTS = [
    (240, 240),
    (320, 240),
    (480, 320),
    (800, 480),
    (390, 844),
    (1280, 720),
    (3840, 2160),
]
PROBE = """() => {
  const bad = [];
  const w = innerWidth, h = innerHeight;
  if (document.documentElement.scrollWidth > w + 1) bad.push("hscroll");
  for (const el of document.querySelectorAll(".toolbar .go")) {
    const r = el.getBoundingClientRect();
    if (r.width && (r.height < 24 || r.right > w + 1)) bad.push("ctl:" + el.textContent.trim());
    if (r.width && el.getClientRects().length > 1) bad.push("wrap:" + el.textContent.trim());
  }
  return bad;
}"""


class DeskDisplayProfileTests(unittest.TestCase):
    def test_matrix(self):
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
                for profile in ("standard", "eink"):
                    for width, height in VIEWPORTS:
                        page = browser.new_page(
                            viewport={"width": width, "height": height}
                        )
                        errors = []
                        page.on("pageerror", lambda e: errors.append(str(e)))
                        page.goto(f"http://127.0.0.1:{port}/desk?profile={profile}")
                        page.wait_for_timeout(400)
                        label = f"{profile} {width}x{height}"
                        self.assertEqual(
                            page.evaluate("document.documentElement.dataset.profile"),
                            profile,
                            label,
                        )
                        self.assertEqual(page.evaluate(PROBE), [], label)
                        self.assertEqual(errors, [], label)
                        if profile == "eink":
                            self.assertEqual(
                                page.locator(".clock-time .sec-part:visible").count(),
                                0,
                                label,
                            )
                        page.close()
            finally:
                browser.close()
                server.should_exit = True
                thread.join(5)


if __name__ == "__main__":
    unittest.main()
