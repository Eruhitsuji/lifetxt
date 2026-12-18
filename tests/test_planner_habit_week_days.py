"""Check the Planner's weekly habit day classification and labels."""

import shutil
import subprocess
import unittest
from pathlib import Path


@unittest.skipUnless(shutil.which("node"), "Node.js unavailable")
class PlannerHabitWeekDaysTests(unittest.TestCase):
    def test_week_day_outcomes(self):
        result = subprocess.run(
            ["node", str(Path(__file__).with_name("planner_habit_week_probe.mjs"))],
            capture_output=True,
            text=True,
            timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
