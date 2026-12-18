import json
import unittest

from tests.test_report_v2_cli import _run, _TempWorkspace


FIXTURE = """\
#! timezone: Asia/Tokyo
[x] T "Finished lately" done:2026-08-25 project:work
[x] T "Finished long ago" done:2026-07-01 project:work
[ ] T "New task" created:2026-08-24 project:work
[ ] T "Edited task" created:2026-06-01 updated:2026-08-26 project:work
[/] T "Quiet work" created:2026-06-01 project:work
[ ] T "Undated task" project:work
[N] N "Thought" on:2026-08-25 project:work
  | Remember the plan changed
[ ] H "Walk" done:2026-08-24 done:2026-08-26 project:work
"""


class ReportRecentTests(unittest.TestCase):
    def _run(self, section, **changes):
        with _TempWorkspace() as ws:
            with open(ws.life_path, "w", encoding="utf-8") as handle:
                handle.write(FIXTURE)
            profile = {"period": "daily", "format": "json", "sections": [section]}
            profile.update(changes)
            config = ws.write_config({"daily": profile})
            return _run(["preview", "daily", "--date", "2026-08-26"], config)

    def test_recent_groups_and_window(self):
        output, code = self._run({"type": "recent", "lookback_days": 7})
        self.assertEqual(code, 0)
        data = json.loads(output)["sections"][0]["data"]
        self.assertEqual(
            (data["window_start"], data["window_end"]), ("2026-08-20", "2026-08-26")
        )
        groups = data["groups"]
        self.assertEqual([r["title"] for r in groups["completed"]], ["Finished lately"])
        self.assertEqual([r["title"] for r in groups["created"]], ["New task"])
        self.assertEqual([r["title"] for r in groups["updated"]], ["Edited task"])
        self.assertEqual([r["title"] for r in groups["stalled"]], ["Quiet work"])
        self.assertEqual(groups["habit_records"][0]["count"], 2)
        self.assertIn("plan changed", groups["notes"][0]["excerpt"])
        self.assertTrue(data["limitations"])

    def test_notes_can_be_disabled_and_markdown_renders(self):
        output, code = self._run(
            {"type": "recent", "include_notes": False}, format="markdown"
        )
        self.assertEqual(code, 0)
        self.assertIn("Finished lately", output)
        self.assertNotIn("plan changed", output)

    def test_invalid_options_rejected(self):
        for section in (
            {"type": "recent", "lookback_days": 0},
            {"type": "recent", "bogus": 1},
            {"type": "recent", "include_notes": "yes"},
        ):
            with self.assertRaises(ValueError):
                self._run(section)


if __name__ == "__main__":
    unittest.main()
