"""Browser regressions for Kiosk rows and scroll controls (#1455, #1715)."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from lifetxt.web_assets import HTML_PAGE


@unittest.skipUnless(
    shutil.which("node") and os.path.isfile(os.environ.get("LIFETXT_BROWSER_BIN", "")),
    "Node and LIFETXT_BROWSER_BIN required",
)
class KioskLayoutTests(unittest.TestCase):
    def _run_probe(self, scenario):
        with tempfile.TemporaryDirectory() as directory:
            html = Path(directory) / "page.html"
            html.write_text(HTML_PAGE, encoding="utf-8")
            result = subprocess.run(
                [
                    "node",
                    str(Path(__file__).with_name("browser_kiosk_layout_probe.mjs")),
                    os.environ["LIFETXT_BROWSER_BIN"],
                    str(html),
                    scenario,
                ],
                capture_output=True,
                text=True,
                timeout=90,
            )
        self.assertEqual(0, result.returncode, result.stderr)
        return json.loads(result.stdout)

    def test_long_cards_fit_and_last_row_is_reachable(self):
        report = self._run_probe("layout")
        self.assertEqual(24, len(report["viewports"]))

    def test_scroll_controls_pause_motion_without_pausing_refresh(self):
        report = self._run_probe("scroll-controls")
        self.assertEqual(
            [{"width": 1280, "lang": "en"}, {"width": 320, "lang": "ja"}],
            report["scrollControls"],
        )

    def test_paused_refresh_keeps_the_visible_card_in_place(self):
        self._run_probe("paused-refresh")
