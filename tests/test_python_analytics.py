"""Phase 3 Python API: Core parity, isolation, temporal and mutation contracts."""

import codecs
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest import mock

import lifetxt
from lifetxt.agenda import agenda_records, parse_agenda_range
from lifetxt.nextaction import next_action_items
from lifetxt.priority_matrix import matrix_rows
from lifetxt.review import build_review
from lifetxt.stats import build_stats
from lifetxt.timezone_policy import current_timezone_name, timezone_context


TEXT = """#! timezone: Asia/Tokyo
[ ] T "Open work" id:a project:other due:2027-01-05 importance:high priority:high
[ ] T "Blocked work" id:b project:work depends_on:a due:2027-01-05
[x] T "Completed work" id:c project:work done:2027-01-05
[ ] E Meeting id:e from:2027-01-05T00:00Z to:2027-01-05T01:00Z
[ ] E Repeating id:r from:2027-01-04T11:00 to:2027-01-04T12:00 repeat:daily
[ ] H Reading id:h done:2027-01-04 done:2027-01-05
[N] J Journal id:j on:2027-01-05 mood:good
"""
FIRST, LAST = date(2027, 1, 4), date(2027, 1, 6)


class PythonAnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.items, diagnostics = lifetxt.parse_text(TEXT)
        self.assertFalse([d for d in diagnostics if d.severity == "error"])

    def test_agenda_repeat_and_shared_range(self):
        with timezone_context("Asia/Tokyo"):
            first, last = parse_agenda_range("2027-01-04", "2027-01-06")
            expected = agenda_records(self.items, first, last)
        actual = lifetxt.get_agenda(self.items, FIRST, LAST, timezone="Asia/Tokyo")
        self.assertEqual(actual, expected)
        repeated = next(row for row in actual if row.get("source_id") == "r")
        self.assertGreaterEqual(len(repeated["matches"]), 3)

    def test_agenda_instant_boundaries_and_time_context(self):
        # 00:00Z is 09:00 Asia/Tokyo, so a mixed-offset range is valid even
        # when the runner/host uses another timezone.
        with timezone_context("UTC"):
            results = lifetxt.get_agenda(
                self.items,
                "2027-01-05T08:30",
                "2027-01-05T01:30Z",
                timezone="Asia/Tokyo",
                open_only=True,
            )
            self.assertEqual(current_timezone_name(), "UTC")
        self.assertIn("e", [row.get("source_id") for row in results])
        excluded = lifetxt.get_agenda(
            self.items, "2027-01-05T10:00", "2027-01-05T10:01", timezone="Asia/Tokyo"
        )
        self.assertNotIn("e", [row.get("source_id") for row in excluded])
        with self.assertRaises(ValueError):
            lifetxt.get_agenda(
                self.items,
                "2027-03-14T02:30",
                "2027-03-14T04:00",
                timezone="America/New_York",
            )
        with self.assertRaises(ValueError):
            lifetxt.get_agenda(self.items, LAST, FIRST, timezone="UTC")
        with self.assertRaises(ValueError):
            lifetxt.get_agenda(self.items, FIRST, LAST, timezone="Not/AZone")

    def test_next_actions_use_whole_snapshot_blockers(self):
        actual = lifetxt.get_next_actions(iter(self.items), limit=3)
        expected = next_action_items(self.items, limit=3)
        self.assertEqual(actual, expected)
        self.assertNotIn("b", [item.details["id"][0] for item in actual])
        self.assertEqual(lifetxt.get_next_actions(self.items, project="work"), [])
        with self.assertRaises(ValueError):
            lifetxt.get_next_actions(self.items, limit=0)

    def test_statistics_habit_and_review_parity(self):
        stats = lifetxt.get_stats(iter(self.items), FIRST, LAST, group="weekly")
        self.assertEqual(stats, build_stats(self.items, FIRST, LAST, "weekly"))
        self.assertEqual(
            lifetxt.get_habit_stats(self.items, FIRST, LAST, group="weekly"),
            stats["habits"],
        )
        summary = lifetxt.get_habit_stats(self.items, FIRST, date(2027, 1, 5))
        self.assertEqual(summary[0]["streak"], 2)
        review = lifetxt.get_review(
            self.items, FIRST, LAST, reference_date=LAST, timezone="UTC"
        )
        self.assertEqual(review, build_review(self.items, FIRST, LAST, today=LAST))
        self.assertEqual(review["completed_tasks"], 1)
        for options in (
            ("2027-01-06", "2027-01-04", "daily"),
            ("2027-01-01", "2027-01-05", "bad"),
            ("2027-02-30", "2027-03-05", "daily"),
            ("1900-01-01", "2027-01-05", "daily"),
        ):
            with self.subTest(options=options), self.assertRaises(ValueError):
                lifetxt.get_stats(self.items, options[0], options[1], group=options[2])

    def test_priority_matrix_reference_is_explicit(self):
        reference = datetime(2027, 1, 5, 8)
        with timezone_context("Asia/Tokyo"):
            expected = matrix_rows(self.items, reference, include_priority=True)
        actual = lifetxt.get_priority_matrix(
            self.items,
            reference_time=reference,
            timezone="Asia/Tokyo",
            include_priority=True,
        )
        self.assertEqual(actual, expected)
        self.assertEqual(actual["Q1"][0]["title"], "Open work")
        with self.assertRaises(ValueError):
            lifetxt.get_priority_matrix(self.items, reference_time="invalid")

    def test_report_sections_models_and_renderers(self):
        sections = [
            {"type": kind}
            for kind in (
                "review",
                "stats",
                "agenda",
                "next-actions",
                "project-health",
                "health",
                "priority-matrix",
                "planning",
                "recent",
            )
        ]
        kwargs = dict(
            period="weekly",
            anchor_date="2027-01-05",
            timezone="Asia/Tokyo",
            generated_at="2027-01-05T18:00Z",
            sections=sections,
            compare="previous",
        )
        model = lifetxt.build_report(iter(self.items), **kwargs)
        self.assertEqual(model, lifetxt.build_report(self.items, **kwargs))
        self.assertEqual(model["timezone"], "Asia/Tokyo")
        self.assertEqual(model["generated_at"], "2027-01-06T03:00:00+09:00")
        self.assertEqual(model["period_start"], "2027-01-04")
        self.assertEqual(model["period_end"], "2027-01-10")
        self.assertEqual(
            [row["type"] for row in model["sections"]], [s["type"] for s in sections]
        )
        self.assertEqual(model["compare"], "previous")
        stats = next(row for row in model["sections"] if row["type"] == "stats")
        self.assertEqual(
            stats["data"],
            build_stats(self.items, date(2027, 1, 4), date(2027, 1, 10), "daily"),
        )
        self.assertIn("compare", stats)
        self.assertEqual(json.loads(lifetxt.render_report(model, "json")), model)
        self.assertIn("Statistics", lifetxt.render_report(model, "markdown"))
        self.assertIn("<html", lifetxt.render_report(model, "html").lower())
        with self.assertRaises(lifetxt.ReportError):
            lifetxt.render_report(model, "pdf")

    def test_report_scope_and_privacy_boundary(self):
        # No report provider may read a configured inbox or invoke the
        # command-center path. Core external-audience restrictions still apply.
        with mock.patch(
            "lifetxt.command_center.inbox_summary",
            side_effect=AssertionError("inbox read"),
        ):
            model = lifetxt.build_report(
                self.items,
                audience="external",
                anchor_date="2027-01-05",
                generated_at="2027-01-05T08:00Z",
                timezone="UTC",
            )
            self.assertEqual([r["type"] for r in model["sections"]], ["stats"])
            self.assertNotIn("Open work", lifetxt.render_report(model, "json"))
            for kind in ("inbox", "command-center"):
                with self.assertRaises(lifetxt.ReportError):
                    lifetxt.build_report(self.items, sections=[{"type": kind}])
            with self.assertRaises(lifetxt.ReportError):
                lifetxt.build_report(
                    self.items, audience="external", sections=[{"type": "agenda"}]
                )
        scoped = lifetxt.build_report(
            self.items,
            period="daily",
            anchor_date="2027-01-05",
            scope={"project": "work"},
            sections=[{"type": "stats"}],
        )
        self.assertEqual(scoped["sections"][0]["data"]["tasks"]["total"], 2)
        for kwargs in (
            {"period": "yearly"},
            {"compare": "future"},
            {"audience": "public"},
            {"sections": [{"type": "stats", "group": "hourly"}]},
            {"sections": [{"type": "agenda", "path": "/untrusted"}]},
            {"scope": {"project": [1]}},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(lifetxt.ReportError):
                lifetxt.build_report(self.items, **kwargs)

    def test_cold_optional_and_legacy_import_isolation(self):
        script = """
import sys
from lifetxt import *
items, _ = parse_text('[ ] T A id:a due:2027-01-05')
get_agenda(items, '2027-01-05', '2027-01-05', timezone='UTC')
get_stats(items, '2027-01-05', '2027-01-05')
get_priority_matrix(items, reference_time='2027-01-05T08:00Z', timezone='UTC')
for kind in ('review','stats','agenda','next-actions','project-health','health','priority-matrix','planning','recent'):
    render_report(build_report(items, sections=[{'type':kind}], timezone='UTC', generated_at='2027-01-05T08:00Z'))
for name in ('lifetxt.cli','lifetxt.webapp','lifetxt._legacy_bootstrap','lifetxt.surface_runtime','lifetxt.remote_client','fastapi','uvicorn'):
    assert name not in sys.modules, name
"""
        subprocess.run([sys.executable, "-c", script], check=True)


class LifeFileAnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "life.txt"
        self.path.write_bytes(codecs.BOM_UTF8 + TEXT.replace("\n", "\r\n").encode())
        self.life = lifetxt.LifeFile(self.path)

    def test_snapshot_analytics_and_file_timezone(self):
        before = self.path.read_bytes()
        revision = self.life.revision
        with mock.patch(
            "lifetxt.python_api.read_text_snapshot",
            side_effect=AssertionError("re-read"),
        ):
            rows = self.life.agenda("2027-01-05T08:30", "2027-01-05T09:30")
            self.assertIn("e", [r.get("source_id") for r in rows])
            self.assertTrue(self.life.next_actions())
            self.assertEqual(
                self.life.habit_stats(FIRST, LAST),
                self.life.stats(FIRST, LAST)["habits"],
            )
            self.assertEqual(self.life.review(FIRST, LAST)["completed_tasks"], 1)
            self.assertIn(
                "Q1", self.life.priority_matrix(reference_time="2027-01-05T08:00")
            )
            model = self.life.report_model(generated_at="2027-01-05T18:00Z")
            self.assertEqual(model["timezone"], "Asia/Tokyo")
            self.assertIn(
                "Statistics", self.life.report(generated_at="2027-01-05T18:00Z")
            )
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.life.revision, revision)

    def test_habit_append_duplicate_and_conflict(self):
        stale = lifetxt.LifeFile(self.path)
        habit = self.life.log_habit("h", LAST)
        self.assertEqual(habit.status, "[ ]")
        self.assertEqual(
            habit.details["done"], ["2027-01-04", "2027-01-05", "2027-01-06"]
        )
        self.assertEqual(self.life.habit_stats(FIRST, LAST)[0]["streak"], 3)
        after = self.path.read_bytes()
        self.assertTrue(after.startswith(codecs.BOM_UTF8))
        self.assertNotIn(b"\n", after.replace(b"\r\n", b""))
        for target, day in (("h", LAST), ("a", LAST), ("unknown", LAST), ("h", "bad")):
            with self.assertRaises(ValueError):
                self.life.log_habit(target, day)
            self.assertEqual(self.path.read_bytes(), after)
        with self.assertRaises(lifetxt.MutationConflict):
            stale.log_habit("h", "2027-01-07")
        self.assertEqual(self.path.read_bytes(), after)

    def test_strict_reads_refuse_invalid_document(self):
        self.path.write_text("[ ] T A id:a\n[ ] T B id:a\n", encoding="utf-8")
        self.life.reload()
        with self.assertRaises(lifetxt.LifeFileError):
            self.life.stats(FIRST, LAST)
        with self.assertRaises(lifetxt.LifeFileError):
            self.life.report()


if __name__ == "__main__":
    unittest.main()
