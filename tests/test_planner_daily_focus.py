"""Daily focus selection and storage behavior in the shipped Planner script."""

import shutil
import subprocess
import unittest
from pathlib import Path


@unittest.skipUnless(shutil.which("node"), "Node.js unavailable")
class PlannerDailyFocusTests(unittest.TestCase):
    def test_daily_focus_handlers(self):
        result = subprocess.run(
            ["node", str(Path(__file__).with_name("planner_daily_focus_probe.mjs"))],
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
