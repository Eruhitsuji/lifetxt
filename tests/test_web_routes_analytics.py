import os
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch


try:
    from fastapi.testclient import TestClient
except Exception:
    TestClient = None


@unittest.skipIf(TestClient is None, "web extras unavailable")
class AnalyticsRouteTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.temp_dir.name, "life.txt")
        Path(self.path).write_text(
            "[x] T Finished done:2026-06-10 project:work elapsed:30m\n"
            "[ ] T Open project:work\n"
            "[x] H Exercise done:2026-06-10\n"
            "[N] J Journal on:2026-06-10 mood:good\n",
            encoding="utf-8",
        )
        from lifetxt.webapp import create_app

        self.client = TestClient(create_app([self.path], writable_path=self.path))

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_analytics_routes_keep_paths_and_get_methods(self):
        routes = {
            (route.path, method)
            for route in self.client.app.routes
            for method in getattr(route, "methods", set())
        }
        expected = {
            ("/api/chart/tasks", "GET"),
            ("/api/chart/habits", "GET"),
            ("/api/chart/mood", "GET"),
            ("/api/chart/elapsed", "GET"),
            ("/api/chart/habits-heatmap", "GET"),
            ("/api/stats/summary", "GET"),
        }
        self.assertTrue(expected.issubset(routes))

    def test_analytics_payloads_keep_representative_shapes(self):
        query = "?from=2026-06-10&to=2026-06-10"
        responses = {
            path: self.client.get(path + query)
            for path in (
                "/api/chart/tasks",
                "/api/chart/habits",
                "/api/chart/mood",
                "/api/chart/elapsed",
                "/api/chart/habits-heatmap",
                "/api/stats/summary",
            )
        }
        self.assertTrue(
            all(response.status_code == 200 for response in responses.values())
        )
        self.assertEqual(
            {"labels", "datasets", "range"}, set(responses["/api/chart/tasks"].json())
        )
        self.assertEqual(
            {"labels", "datasets", "range"}, set(responses["/api/chart/habits"].json())
        )
        self.assertEqual(
            {"labels", "datasets", "mood_scale", "counts", "range"},
            set(responses["/api/chart/mood"].json()),
        )
        self.assertEqual(
            {"labels", "datasets", "range"}, set(responses["/api/chart/elapsed"].json())
        )
        self.assertEqual(
            {"habits", "range"}, set(responses["/api/chart/habits-heatmap"].json())
        )
        self.assertEqual(
            {"total", "by_type", "by_status", "focus_sessions", "by_project", "range"},
            set(responses["/api/stats/summary"].json()),
        )

    def test_summary_counts_only_recorded_focus_sessions_in_the_selected_period(self):
        Path(self.path).write_text(
            '[N] N "Task timer" record:focus_session source:task on:2026-06-11 elapsed:25m elapsed:15m\n'
            '[N] N "Pomodoro" record:focus_session source:pomodoro on:2026-06-10 elapsed:25m\n'
            '[N] N "Custom" record:focus_session source:custom on:2026-06-10 elapsed:12m\n'
            '[N] N "No source" record:focus_session on:2026-06-10 elapsed:10m\n'
            '[N] N "Zero" record:focus_session source:task on:2026-06-10 elapsed:0m\n'
            '[N] N "Invalid" record:focus_session source:task on:2026-06-10 elapsed:unknown\n'
            '[N] N "Outside" record:focus_session source:task on:2026-06-12 elapsed:99m\n'
            '[x] T "Task total is not a session" done:2026-06-10 elapsed:99m\n',
            encoding="utf-8",
        )
        response = self.client.get(
            "/api/stats/summary",
            params={"from": "2026-06-10", "to": "2026-06-11"},
        )
        self.assertEqual(200, response.status_code, response.text)
        focus = response.json()["focus_sessions"]
        self.assertEqual(
            {
                "count": 4,
                "total_minutes": 87,
                "average_minutes": 21.8,
                "longest_minutes": 40,
                "by_source": [
                    {"source": "task", "count": 1, "total_minutes": 40},
                    {"source": "pomodoro", "count": 1, "total_minutes": 25},
                    {"source": "custom", "count": 1, "total_minutes": 12},
                    {"source": "(other)", "count": 1, "total_minutes": 10},
                ],
            },
            focus,
        )

    def test_summary_focus_session_statistics_are_empty_without_valid_sessions(self):
        Path(self.path).write_text(
            '[N] N "Zero" record:focus_session source:task on:2026-06-10 elapsed:0m\n'
            '[N] N "Invalid" record:focus_session source:task on:2026-06-10 elapsed:nope\n',
            encoding="utf-8",
        )
        focus = self.client.get("/api/stats/summary").json()["focus_sessions"]
        self.assertEqual(
            {
                "count": 0,
                "total_minutes": 0,
                "average_minutes": 0,
                "longest_minutes": 0,
                "by_source": [],
            },
            focus,
        )

    def test_summary_uses_the_stats_date_rule_for_all_breakdowns(self):
        Path(self.path).write_text(
            "[x] T Finished due:2026-04-01 done:2026-06-10 project:work\n"
            "[ ] T Scheduled do:2026-06-11 project:home\n"
            "[ ] T Undated project:work\n"
            "[x] T Old due:2026-06-10 done:2026-04-01 project:work\n"
            "[N] J Journal on:2026-06-11\n"
            "[x] H Later done:2026-07-11\n",
            encoding="utf-8",
        )
        route = "/api/stats/summary"
        response = self.client.get(
            route, params={"from": "2026-06-10", "to": "2026-06-11"}
        )
        self.assertEqual(200, response.status_code)
        result = response.json()
        self.assertEqual({"from": "2026-06-10", "to": "2026-06-11"}, result["range"])
        self.assertEqual(4, result["total"])
        self.assertEqual({"T": 3, "J": 1}, result["by_type"])
        self.assertEqual({"[x]": 1, "[ ]": 2, "[N]": 1}, result["by_status"])
        projects = {
            row["project"]: (row["done"], row["total"]) for row in result["by_project"]
        }
        self.assertEqual({"work": (1, 2), "home": (0, 1)}, projects)

        # Existing project filtering only narrows the project breakdown.
        project = self.client.get(
            route, params={"to": "2026-06-11", "project": "work"}
        ).json()
        self.assertEqual(4, project["total"])
        self.assertEqual(result["by_type"], project["by_type"])
        self.assertEqual(["work"], [row["project"] for row in project["by_project"]])
        self.assertEqual(2, project["by_project"][0]["total"])

        with patch("lifetxt.stats.timezone_today", return_value=date(2026, 6, 11)):
            from_only = self.client.get(route, params={"from": "2026-06-10"})
        self.assertEqual(200, from_only.status_code)
        self.assertEqual(result, from_only.json())

        # The date-less request still powers the Dashboard and All control.
        full = self.client.get(route).json()
        self.assertEqual(6, full["total"])
        self.assertEqual({"T": 4, "J": 1, "H": 1}, full["by_type"])
        self.assertEqual({"[x]": 3, "[ ]": 2, "[N]": 1}, full["by_status"])

    def test_common_period_clips_week_and_month_buckets_and_all_chart_sources(self):
        Path(self.path).write_text(
            "[x] T Before done:2024-01-28 elapsed:1m\n"
            "[x] T Start done:2024-01-29 elapsed:2m\n"
            "[x] T End done:2024-02-02 elapsed:3m\n"
            "[x] T After done:2024-02-03 elapsed:4m\n"
            "[ ] H Exercise done:2024-01-28 done:2024-01-29 done:2024-02-02 done:2024-02-03\n"
            "[N] J Mood on:2024-01-29 mood:good\n"
            "[N] J Later on:2024-02-03 mood:bad\n",
            encoding="utf-8",
        )
        period = {"from": "2024-01-29", "to": "2024-02-02"}
        for group, labels, counts in (
            (
                "daily",
                ["2024-01-29", "2024-01-30", "2024-01-31", "2024-02-01", "2024-02-02"],
                [1, 0, 0, 0, 1],
            ),
            ("weekly", ["2024-01-29/2024-02-02"], [2]),
            ("monthly", ["2024-01-29/2024-01-31", "2024-02-01/2024-02-02"], [1, 1]),
        ):
            for chart in ("tasks", "habits", "mood"):
                with self.subTest(group=group, chart=chart):
                    result = self.client.get(
                        "/api/chart/" + chart, params={**period, "group": group}
                    ).json()
                    self.assertEqual({**period, "group": group}, result["range"])
                    self.assertEqual(labels, result["labels"])
                    if chart != "mood":
                        self.assertEqual(counts, result["datasets"][0]["data"])
                    else:
                        self.assertEqual({"good": 1}, result["counts"])
        elapsed = self.client.get("/api/chart/elapsed", params=period).json()
        self.assertEqual(period, elapsed["range"])
        self.assertEqual([5], elapsed["datasets"][0]["data"])
        heatmap = self.client.get("/api/chart/habits-heatmap", params=period).json()
        self.assertEqual(period, heatmap["range"])
        self.assertEqual(
            {"2024-01-29": 1, "2024-02-02": 1}, heatmap["habits"][0]["dates"]
        )
        summary = self.client.get("/api/stats/summary", params=period).json()
        self.assertEqual(period, summary["range"])
        self.assertEqual(2, summary["by_type"]["T"])

    def test_read_only_and_bearer_auth_still_apply_to_analytics_routes(self):
        from lifetxt.webapp import create_app

        read_only = TestClient(
            create_app([self.path], writable_path=self.path, read_only=True)
        )
        self.assertEqual(200, read_only.get("/api/chart/tasks").status_code)

        protected = TestClient(
            create_app(
                [self.path],
                writable_path=self.path,
                config={"api": {"token": "test-token"}},
            )
        )
        self.assertEqual(401, protected.get("/api/chart/tasks").status_code)
        self.assertEqual(
            200,
            protected.get(
                "/api/chart/tasks", headers={"Authorization": "Bearer test-token"}
            ).status_code,
        )

    def test_workspace_date_and_undated_rules_match_the_stats_period_examples(self):
        from lifetxt.webapp import create_app

        Path(self.path).write_text(
            "[x] T Finished done:2026-06-10T23:30:00Z project:work elapsed:30m\n"
            "[ ] T Undated project:work elapsed:15m\n"
            "[x] H Exercise done:2026-06-10T23:30:00Z\n"
            "[N] J Journal created:2026-06-10T23:30:00Z mood:good\n"
            '[N] N "Focus" record:focus_session source:task on:2026-06-10T23:30:00Z elapsed:20m project:work\n',
            encoding="utf-8",
        )
        client = TestClient(
            create_app(
                [self.path],
                writable_path=self.path,
                config={"defaults": {"timezone": "Asia/Tokyo"}},
            )
        )

        def get(path, day):
            response = client.get(path, params={"from": day, "to": day})
            self.assertEqual(200, response.status_code, response.text)
            return response.json()

        for day, count, minutes in (("2026-06-10", 0, 15), ("2026-06-11", 1, 45)):
            with self.subTest(day=day):
                tasks = get("/api/chart/tasks", day)["datasets"]
                self.assertEqual([[count], [count], [0]], [d["data"] for d in tasks])
                habits = get("/api/chart/habits", day)["datasets"]
                self.assertEqual([count], habits[0]["data"])
                heatmap = get("/api/chart/habits-heatmap", day)["habits"]
                self.assertEqual({day: 1} if count else {}, heatmap[0]["dates"])
                mood = get("/api/chart/mood", day)
                self.assertEqual({"good": 1} if count else {}, mood["counts"])
                elapsed = get("/api/chart/elapsed", day)
                self.assertEqual(["work"], elapsed["labels"])
                self.assertEqual([minutes], elapsed["datasets"][0]["data"])
                summary = get("/api/stats/summary", day)
                self.assertEqual(5 if count else 1, summary["total"])
                self.assertEqual(2 if count else 1, summary["by_type"]["T"])
                focus = summary["focus_sessions"]
                self.assertEqual(count, focus["count"])
                self.assertEqual(20 if count else 0, focus["total_minutes"])

    def test_elapsed_grouping_counts_timer_records_once_and_keeps_pomodoros(self):
        from lifetxt.webapp import create_app

        Path(self.path).write_text(
            '[x] T "Timer task" id:timer-task done:2026-06-10 project:work elapsed:60m\n'
            '[N] N "Timer history" record:focus_session source:task parent:timer-task on:2026-06-10 project:work elapsed:30m\n'
            '[N] N "Pomodoro" record:focus_session source:pomodoro parent:timer-task on:2026-06-10 project:work elapsed:25m\n'
            '[x] T "Research" done:2026-06-11 project:research elapsed:45m\n'
            '[N] N "Undated time" project:work elapsed:10m\n'
            '[N] N "Undated without time" project:other\n',
            encoding="utf-8",
        )
        client = TestClient(create_app([self.path], writable_path=self.path))
        query = {"from": "2026-06-10", "to": "2026-06-11", "group": "daily"}
        response = client.get("/api/chart/elapsed", params=query)
        self.assertEqual(200, response.status_code, response.text)
        data = response.json()
        self.assertEqual(
            ["2026-06-10", "2026-06-11", "Undated"], data["labels"]
        )
        datasets = {row["label"]: row["data"] for row in data["datasets"]}
        self.assertEqual([85, 0, 10], datasets["work"])
        self.assertEqual([0, 45, 0], datasets["research"])
        self.assertNotIn("other", datasets)

        # Omitting group keeps the existing project-total payload shape while
        # removing the duplicate task-timer history entry.
        legacy = client.get(
            "/api/chart/elapsed", params={"from": "2026-06-10", "to": "2026-06-11"}
        ).json()
        self.assertEqual(["work", "research"], legacy["labels"])
        self.assertEqual([95, 45], legacy["datasets"][0]["data"])

        weekly = client.get(
            "/api/chart/elapsed",
            params={"from": "2026-06-10", "to": "2026-06-25", "group": "weekly"},
        ).json()
        self.assertEqual(
            [
                "2026-06-10/2026-06-16",
                "2026-06-17/2026-06-23",
                "2026-06-24/2026-06-25",
                "Undated",
            ],
            weekly["labels"],
        )
        monthly = client.get(
            "/api/chart/elapsed",
            params={"from": "2026-06-10", "to": "2026-07-02", "group": "monthly"},
        ).json()
        self.assertEqual(
            ["2026-06-10/2026-06-30", "2026-07-01/2026-07-02", "Undated"],
            monthly["labels"],
        )

    def test_workspace_midnight_defaults_and_local_dates(self):
        from lifetxt.timezone_policy import clock_context
        from lifetxt.webapp import create_app

        Path(self.path).write_text(
            "[ ] T Dates on:2026-06-10\n"
            "[ ] T Local on:2026-06-10T23:59:00\n"
            "[ ] T Before on:2026-06-10T14:59:59Z\n"
            "[ ] T At_midnight on:2026-06-10T15:00:00Z\n",
            encoding="utf-8",
        )
        client = TestClient(
            create_app(
                [self.path],
                writable_path=self.path,
                config={"defaults": {"timezone": "Asia/Tokyo"}},
            )
        )
        with clock_context(datetime(2026, 6, 10, 23, 30, tzinfo=timezone.utc)):
            response = client.get("/api/chart/tasks", params={"from": "2026-06-10"})
        self.assertEqual(200, response.status_code, response.text)
        chart = response.json()
        self.assertEqual(["2026-06-10", "2026-06-11"], chart["labels"])
        self.assertEqual([3, 1], chart["datasets"][1]["data"])


if __name__ == "__main__":
    unittest.main()
