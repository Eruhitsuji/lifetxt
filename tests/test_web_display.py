"""Contract tests for the compact always-on display surface."""

import datetime
import tempfile
import socket
import threading
import time
import unittest
from pathlib import Path


class DisplaySnapshotTests(unittest.TestCase):
    def test_snapshot_is_bounded_and_revision_ignores_evaluation_timestamp(self):
        from lifetxt.display_snapshot import build_display_snapshot
        from lifetxt.parser import parse_text

        rows = [f'[ ] T "Task {index}" due:2026-12-31' for index in range(12)]
        rows.extend(
            [
                '[ ] E "Future event" on:2026-12-27 at:10:00',
                '[x] E "Completed event" on:2026-12-27 at:11:00',
                '[ ] S "Focus" state:focus from:2026-12-26T08:00',
            ]
        )
        items, diagnostics = parse_text("\n".join(rows) + "\n")
        self.assertFalse([d for d in diagnostics if d.severity == "error"])
        first = datetime.datetime(2026, 12, 26, 9, 0, tzinfo=datetime.timezone.utc)
        later = first + datetime.timedelta(seconds=19)

        snapshot = build_display_snapshot(items, {}, first, "UTC", task_limit=50)
        repeated = build_display_snapshot(items, {}, later, "UTC", task_limit=50)

        self.assertEqual(8, len(snapshot["tasks"]))
        self.assertEqual("Future event", snapshot["next_event"]["title"])
        self.assertEqual(["focus"], [row["state"] for row in snapshot["statuses"]])
        self.assertEqual(snapshot["revision"], repeated["revision"])
        self.assertNotEqual(snapshot["evaluated_at"], repeated["evaluated_at"])
        self.assertNotIn("source", snapshot["tasks"][0])
        self.assertNotIn("line", snapshot["tasks"][0])

    def test_snapshot_revision_changes_when_displayed_data_changes(self):
        from lifetxt.display_snapshot import build_display_snapshot
        from lifetxt.parser import parse_text

        now = datetime.datetime(2026, 12, 26, 9, 0, tzinfo=datetime.timezone.utc)
        before, _ = parse_text('[ ] T "Before"\n')
        after, _ = parse_text('[ ] T "After"\n')
        first = build_display_snapshot(before, {}, now, "UTC")
        second = build_display_snapshot(after, {}, now, "UTC")
        self.assertNotEqual(first["revision"], second["revision"])


class DisplayApiTests(unittest.TestCase):
    def _client(self, path, config=None):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest(f"FastAPI test client is unavailable: {exc}")
        from lifetxt import bootstrap_legacy_surfaces

        bootstrap_legacy_surfaces()
        from lifetxt.webapp import create_app

        return TestClient(
            create_app([str(path)], writable_path=str(path), config=config or {})
        )

    def test_snapshot_route_returns_small_bounded_private_projection(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "life.txt")
            path.write_text('[ ] T "Visible task"\n', encoding="utf-8")
            response = self._client(path).get("/api/display/v1/snapshot?limit=8")

            self.assertEqual(200, response.status_code)
            self.assertIn("no-store", response.headers["cache-control"])
            data = response.json()
            self.assertEqual(1, data["version"])
            self.assertRegex(data["revision"], r"^display-v1-[0-9a-f]{64}$")
            self.assertEqual(
                ["Visible task"], [task["title"] for task in data["tasks"]]
            )
            self.assertLess(len(response.content), 2048)

    def test_snapshot_route_enforces_bounds_and_existing_bearer_auth(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "life.txt")
            path.write_text("[ ] T Private\n", encoding="utf-8")
            client = self._client(path, {"api": {"token": "local-test-token"}})

            unauthorized = client.get("/api/display/v1/snapshot")
            invalid = client.get(
                "/api/display/v1/snapshot?limit=999",
                headers={"Authorization": "Bearer local-test-token"},
            )
            authorized = client.get(
                "/api/display/v1/snapshot?limit=8",
                headers={"Authorization": "Bearer local-test-token"},
            )

            self.assertEqual(401, unauthorized.status_code)
            self.assertEqual(400, invalid.status_code)
            self.assertEqual(200, authorized.status_code)
            self.assertNotIn("Private", unauthorized.text)

    def test_snapshot_route_uses_configured_defaults_and_accepts_url_overrides(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "life.txt")
            path.write_text('[ ] T "One"\n[ ] T "Two"\n', encoding="utf-8")
            client = self._client(
                path, {"web": {"display": {"task_limit": 1, "horizon_days": 2}}}
            )

            configured = client.get("/api/display/v1/snapshot")
            overridden = client.get("/api/display/v1/snapshot?limit=2&horizon=3")

            self.assertEqual(200, configured.status_code)
            self.assertEqual(1, len(configured.json()["tasks"]))
            self.assertEqual(200, overridden.status_code)
            self.assertEqual(2, len(overridden.json()["tasks"]))

    def test_invalid_scope_and_input_diagnostics_do_not_disclose_private_details(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "private-workspace-name.txt")
            path.write_text("[ ] T Valid\n", encoding="utf-8")
            client = self._client(path)

            invalid_scope = client.get("/api/display/v1/snapshot?area=secret-area-name")
            path.write_text("NOT A VALID ITEM\n", encoding="utf-8")
            unavailable = client.get("/api/display/v1/snapshot")

            self.assertEqual(400, invalid_scope.status_code)
            self.assertEqual(503, unavailable.status_code)
            for response in (invalid_scope, unavailable):
                self.assertNotIn("secret-area-name", response.text)
                self.assertNotIn("private-workspace-name", response.text)

    def test_display_page_is_self_contained_and_does_not_load_full_desk_assets(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "life.txt")
            path.write_text("", encoding="utf-8")
            response = self._client(path).get("/display?lang=ja")

            self.assertEqual(200, response.status_code)
            self.assertIn('<html lang="ja">', response.text)
            self.assertIn("/api/display/v1/snapshot", response.text)
            self.assertIn("replaceChildren", response.text)
            self.assertNotIn("web_desk.js", response.text)
            self.assertNotIn("web_desk.css", response.text)
            self.assertNotIn("/assets/", response.text)

    def test_display_page_injects_bounded_url_overrides_and_fit_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "life.txt")
            path.write_text("", encoding="utf-8")
            response = self._client(path).get(
                "/display?show=title,tasks&title=%3Cscript%3E&refresh=120&limit=2&horizon=3&scroll=fit"
            )

            self.assertEqual(200, response.status_code)
            self.assertIn('"elements":["title","tasks"]', response.text)
            self.assertIn('"refresh_seconds":120', response.text)
            self.assertIn('"task_limit":2', response.text)
            self.assertIn('"horizon_days":3', response.text)
            self.assertIn('"scroll_mode":"fit"', response.text)
            self.assertIn("body[data-scroll-mode=\"fit\"]", response.text)
            self.assertIn("\\u003cscript\\u003e", response.text)
            self.assertEqual(1, response.text.count("<script>"))

            invalid = self._client(path).get("/display?show=untrusted")
            self.assertEqual(400, invalid.status_code)


class DisplayBrowserTests(unittest.TestCase):
    def test_minimal_page_renders_snapshot_and_keeps_assets_local(self):
        try:
            import uvicorn
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("Optional Web/Playwright dependencies unavailable")
        from tests.test_web_planner_browser import browser_path
        from lifetxt import bootstrap_legacy_surfaces
        from lifetxt.webapp import create_app

        bootstrap_legacy_surfaces()
        with (
            sync_playwright() as playwright,
            tempfile.TemporaryDirectory() as directory,
        ):
            executable = browser_path() or playwright.chromium.executable_path
            if not Path(executable).is_file():
                self.skipTest("Optional Chromium unavailable")
            source = Path(directory, "life.txt")
            source.write_text('[ ] T "Browser visible task"\n', encoding="utf-8")
            with socket.socket() as listener:
                listener.bind(("127.0.0.1", 0))
                port = listener.getsockname()[1]
            server = uvicorn.Server(
                uvicorn.Config(
                    create_app(paths=[str(source)], read_only=True),
                    host="127.0.0.1",
                    port=port,
                    log_level="error",
                )
            )
            thread = threading.Thread(target=server.run, daemon=True)
            thread.start()
            while not server.started:
                time.sleep(0.05)
            try:
                browser = playwright.chromium.launch(executable_path=executable)
            except Exception as exc:
                server.should_exit = True
                thread.join(timeout=5)
                self.skipTest(f"Chromium could not start: {exc}")
            try:
                page = browser.new_page(viewport={"width": 800, "height": 600})
                errors = []
                requested = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("request", lambda request: requested.append(request.url))
                page.goto(f"http://127.0.0.1:{port}/display?lang=ja")
                page.locator("#tasks li").first.wait_for()
                self.assertIn(
                    "Browser visible task", page.locator("#tasks").inner_text()
                )
                self.assertIn("次の予定", page.locator("#event-heading").inner_text())
                self.assertNotIn("--:--", page.locator("#clock").inner_text())
                self.assertEqual([], errors)
                self.assertTrue(
                    any("/api/display/v1/snapshot" in url for url in requested)
                )
                self.assertFalse(
                    any("web_desk" in url or "/assets/" in url for url in requested)
                )

                failed_page = browser.new_page()
                failed_page.route(
                    "**/api/display/v1/snapshot**", lambda route: route.abort()
                )
                failed_page.goto(f"http://127.0.0.1:{port}/display?lang=ja")
                failed_page.get_by_text("更新できません", exact=False).wait_for()
            finally:
                browser.close()
                server.should_exit = True
                thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
