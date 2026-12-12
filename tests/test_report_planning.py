import datetime
import json
import unittest
from unittest import mock

from lifetxt import report_v2
from tests.test_report_v2_cli import _run, _TempWorkspace


FIXTURE = """\
[ ] E "All-day event" on:2026-08-26 project:work
[ ] E "Timed meeting" on:2026-08-26 at:15:00 project:work loc:Room3 attendee:alice attendee:bob
[ ] E "Retreat" from:2026-08-25T22:00 to:2026-08-27T10:00 project:work
[ ] R "Daily reminder" at:2026-08-26T09:30 repeat:daily project:work
[ ] E "Just outside" at:2026-08-29T00:00 project:work
[-] E "Cancelled event" on:2026-08-26 project:work
[ ] E "Outside scope" on:2026-08-26 project:personal
[/] T "Write report" id:T-1 do:2026-08-26 due:2026-08-28 priority:A progress:50% project:work est:2h elapsed:45m assignee:alice note:PRIVATE_NOTE
[ ] T "Overdue work" due:2026-08-25 project:work
[ ] T "Recurring invoice" due:2026-08-25 repeat:daily project:work
[ ] T "Work with a fixed deadline" do:2026-08-25 repeat:daily due:2026-08-28 project:work
[ ] D "Local deadline today" due:2026-08-25T16:00Z project:work
[ ] T "Blocked task" depends_on:OUTSTANDING project:work
[ ] T "Ready task" depends_on:FINISHED project:work
[ ] T "Unfinished prerequisite" id:OUTSTANDING project:personal
[x] T "Completed prerequisite" id:FINISHED done:2026-08-24 project:personal
[?] T "Waiting task" project:work
[>] T "Deferred task" project:work
[x] T "Finished task" done:2026-08-24 project:work
[x] T "Completed earlier" done:2026-08-23 project:work
"""


class ReportPlanningTests(unittest.TestCase):
    def _config(self, workspace, **changes):
        with open(workspace.life_path, "w", encoding="utf-8") as handle:
            handle.write("#! timezone: Asia/Tokyo\n" + FIXTURE)
        profile = {
            "period": "weekly",
            "format": "json",
            "scope": {"project": "work"},
            "sections": [{"type": "planning", "horizon_days": 3}],
            "email": {"to": "reports@example.com", "layout": "structured"},
        }
        return workspace.write_config({"weekly": dict(profile, **changes)})

    def test_structured_snapshot_preserves_dates_scope_and_task_states(self):
        with _TempWorkspace() as ws:
            config = self._config(ws, compare="previous")
            output, code = _run(["preview", "weekly", "--date", "2026-08-26"], config)
        self.assertEqual(code, 0)
        model = json.loads(output)
        section = model["sections"][0]
        data = section["data"]
        self.assertNotIn("compare", section)
        self.assertEqual(
            (data["reference_date"], data["through"], data["timezone"]),
            ("2026-08-26", "2026-08-28", "Asia/Tokyo"),
        )
        groups = data["groups"]
        meetings = [
            row for row in groups["appointments"] if row["title"] == "Timed meeting"
        ]
        self.assertEqual(
            [(row["start"], row["time_key"]) for row in meetings],
            [("2026-08-26T15:00", "at")],
        )
        self.assertEqual(meetings[0]["loc"], ["Room3"])
        self.assertEqual(meetings[0]["attendee"], ["alice", "bob"])
        all_day = next(
            row for row in groups["appointments"] if row["title"] == "All-day event"
        )
        self.assertEqual(all_day["start"], "2026-08-26")
        self.assertEqual(
            [row["start"] for row in groups["appointments"] if row.get("recurring")],
            ["2026-08-26T09:30", "2026-08-27T09:30", "2026-08-28T09:30"],
        )
        self.assertEqual(groups["appointments"][0]["title"], "Retreat")
        self.assertEqual(groups["appointments"][0]["end"], "2026-08-27T10:00")
        self.assertEqual(groups["planned_work"][0]["start"], "2026-08-26")
        upcoming = groups["upcoming_deadlines"]
        self.assertTrue(
            any(
                row["title"] == "Write report" and row["start"] == "2026-08-28"
                for row in upcoming
            )
        )
        self.assertTrue(
            any(
                row["title"] == "Work with a fixed deadline"
                and row["start"] == "2026-08-28"
                for row in upcoming
            )
        )
        self.assertEqual(
            {row["title"] for row in groups["due_today"]},
            {"Local deadline today", "Recurring invoice"},
        )
        self.assertEqual([row["title"] for row in groups["overdue"]], ["Overdue work"])
        self.assertEqual(groups["in_progress"][0]["progress"], ["50%"])
        self.assertEqual(groups["in_progress"][0]["est"], ["2h"])
        self.assertEqual(groups["in_progress"][0]["elapsed"], ["45m"])
        self.assertEqual(groups["in_progress"][0]["assignee"], ["alice"])
        self.assertEqual([row["title"] for row in groups["blocked"]], ["Blocked task"])
        self.assertEqual(
            [row["title"] for row in groups["parked"]],
            ["Waiting task", "Deferred task"],
        )
        next_titles = [row["title"] for row in groups["next_actions"]]
        self.assertIn("Ready task", next_titles)
        self.assertNotIn("Blocked task", next_titles)
        self.assertEqual(
            [row["title"] for row in groups["completed"]], ["Finished task"]
        )
        for private in (
            "PRIVATE_NOTE",
            "prerequisite",
            "Outside scope",
            "Cancelled event",
            "Just outside",
            ws.life_path,
        ):
            self.assertNotIn(private, output)

    def test_scheduled_previous_email_keeps_live_window_and_reports_truncation(self):
        sections = [{"type": "planning", "horizon_days": 4, "limit": 1}]
        with _TempWorkspace() as ws:
            config = self._config(ws, sections=sections)
            with (
                mock.patch(
                    "lifetxt.report_cli.timezone_today",
                    return_value=datetime.date(2026, 8, 24),
                ),
                mock.patch("smtplib.SMTP") as smtp,
            ):
                output, code = _run(
                    ["send", "weekly", "--previous", "--dry-run"], config
                )
                html, html_code = _run(
                    ["preview", "weekly", "--previous", "--format", "html"], config
                )
        self.assertEqual((code, html_code), (0, 0))
        smtp.assert_not_called()
        self.assertIn("weekly | 2026-08-17 - 2026-08-23", output)
        self.assertIn("Planning dates: 2026-08-24 through 2026-08-27", output)
        self.assertIn("Completions: 2026-08-17 through 2026-08-23", output)
        self.assertIn('T [x] "Completed earlier"', output)
        self.assertNotIn('T [x] "Finished task"', output)
        self.assertIn("Events and reminders (5)", output)
        self.assertIn("4 more omitted.", output)
        self.assertIn("Planning dates: 2026-08-24 through 2026-08-27", html)

    def test_config_rejects_planning_for_external_or_unusable_options(self):
        for options in (
            {"limit": True},
            {"limit": 101},
            {"horizon_days": 0},
            {"horizon_days": 91},
            {"unknown": 1},
        ):
            with (
                self.subTest(options=options),
                self.assertRaises(report_v2.ReportError),
            ):
                report_v2.validate_sections([{"type": "planning", **options}])
        with self.assertRaisesRegex(report_v2.ReportError, "audience=external"):
            report_v2.validate_sections([{"type": "planning"}], audience="external")
