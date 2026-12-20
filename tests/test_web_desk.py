import os
import tempfile
import unittest

try:
    from fastapi.testclient import TestClient
except Exception:  # pragma: no cover
    TestClient = None


@unittest.skipIf(TestClient is None, "Web extras not installed")
class DeskPageTests(unittest.TestCase):
    def setUp(self):
        from lifetxt import bootstrap_legacy_surfaces

        bootstrap_legacy_surfaces()
        from lifetxt.webapp import create_app

        self.dir = tempfile.TemporaryDirectory()
        path = os.path.join(self.dir.name, "life.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write('[ ] T "a"\n')
            f.write(
                '[ ] T "Repeat" id:repeat-1 due:2026-01-01 repeat:daily repeat_base:done done:2026-01-01\n'
            )
        self.client = TestClient(create_app([path]))

    def tearDown(self):
        self.client.close()
        self.dir.cleanup()

    def test_page_is_no_store_and_scroll_free(self):
        r = self.client.get("/desk")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["cache-control"], "no-store")
        self.assertIn("overflow:hidden", r.text.replace(" ", ""))
        self.assertIn("detail-dialog", r.text)
        self.assertNotIn("__DESK_", r.text)

    def test_relationship_map_widget_is_served_and_wired(self):
        r = self.client.get("/desk")
        self.assertIn('id="relations-zone"', r.text)
        self.assertIn('"relations"', r.text)
        self.assertIn("renderRelations", r.text)
        self.assertIn("desk-relation-map", r.text)
        self.assertIn('id="activity-zone"', r.text)
        self.assertIn("renderActivity", r.text)

    def test_stylesheet_supports_forced_colors(self):
        from pathlib import Path

        css = (Path(__file__).resolve().parents[1] / "lifetxt" / "web_desk.css").read_text(
            encoding="utf-8"
        )
        self.assertIn("@media (forced-colors: active)", css)
        self.assertIn("Highlight", css)

    def test_week_toggle_present(self):
        r = self.client.get("/desk")
        self.assertIn('id="mode-week"', r.text)
        self.assertIn("aria-pressed", r.text)

    def test_language_uses_url_then_workspace_then_english(self):
        for configured, query, expected in (
            ("", "", "en"),
            (" JA ", "", "ja"),
            ("ja", "?lang=EN", "en"),
            ("en", "?lang=ja", "ja"),
            ("ja", "?lang=", "ja"),
            ("ja", "?lang=fr", "en"),
            ("fr", "", "en"),
        ):
            with self.subTest(configured=configured, query=query):
                self.client.app.state.config = {"web": {"language": configured}}
                response = self.client.get(
                    "/desk" + query, headers={"Accept-Language": "ja-JP"}
                )
                self.assertEqual(response.status_code, 200)
                self.assertIn(f'<html lang="{expected}">', response.text)

    def test_month_toggle_present(self):
        self.assertIn('id="mode-month"', self.client.get("/desk").text)

    def test_detail_actions_container_present(self):
        self.assertIn('id="detail-actions"', self.client.get("/desk").text)

    def test_event_edit_copy_present(self):
        self.assertIn("badRange", self.client.get("/desk").text)

    def test_event_move_copy_present(self):
        self.assertIn("evDate", self.client.get("/desk").text)

    def test_event_at_edit_present(self):
        self.assertIn("detail-date", self.client.get("/desk").text)

    def complete_repeat(self, **payload):
        revision = self.read_revision()
        return self.client.post(
            "/api/items/id/repeat-1/complete",
            headers={"If-Match": revision},
            json=payload,
        )

    def read_revision(self):
        response = self.client.get("/api/revision")
        self.assertEqual(response.status_code, 200, response.text)
        return response.headers["ETag"]

    def test_repeat_completion_preserves_selected_timestamp(self):
        result = self.complete_repeat(done_at="2026-01-06T13:27:42")
        self.assertEqual(result.status_code, 200, result.text)
        data = result.json()
        self.assertEqual(data["item"]["details"]["done"], ["2026-01-06T13:27:42"])
        self.assertEqual(data["next"]["details"]["due"], ["2026-01-07"])
        self.assertNotIn("done", data["next"]["details"])

    def test_repeat_completion_keeps_legacy_date_behavior(self):
        result = self.complete_repeat(date="2026-01-06")
        self.assertEqual(result.status_code, 200, result.text)
        data = result.json()
        self.assertEqual(data["item"]["details"]["done"], ["2026-01-01"])
        self.assertEqual(data["next"]["details"]["due"], ["2026-01-07"])

    def test_invalid_completion_timestamp_does_not_complete(self):
        for value in (None, "2026-01-06", "2026-01-06T13:27Z", "2026-02-30T13:27"):
            with self.subTest(value=value):
                self.assertEqual(self.complete_repeat(done_at=value).status_code, 400)
        self.assertEqual(
            self.client.get("/api/items/id/repeat-1").json()["item"]["status"], "[ ]"
        )

    def test_status_card_present(self):
        self.assertIn('id="status-card"', self.client.get("/desk").text)

    def test_fullscreen_toggle_present(self):
        self.assertIn('id="fullscreen-toggle"', self.client.get("/desk").text)

    def test_layout_settings_present(self):
        text = self.client.get("/desk").text
        self.assertIn('id="layout-open"', text)
        self.assertIn('id="layout-dialog"', text)
        for name in (
            "clock",
            "status",
            "next",
            "calendar",
            "tasks",
            "capture",
            "habits",
            "messages",
            "deadlines",
            "summary",
        ):
            self.assertEqual(text.count(f'id="{name}-zone"'), 1, name)

    def test_resize_controls_present(self):
        text = self.client.get("/desk").text
        self.assertIn('id="col-splitter"', text)
        self.assertIn('role="separator"', text)
        self.assertIn("row-splitter", text)
        self.assertIn('size.dataset.key = name + "-font"', text)

    def test_information_block_sources_work(self):
        text = self.client.get("/desk").text
        for part in (
            "/api/items?type=H",
            "/api/notes?limit=5",
            "&horizon=",
            "&person=self",
        ):
            self.assertIn(part, text)
        for url in (
            "/api/items?type=H",
            "/api/notes?limit=5",
            "/api/command-center?person=self&horizon=14",
        ):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_clock_settings_present(self):
        text = self.client.get("/desk").text
        for element in (
            "clock-open",
            "desk-settings-layout",
            "desk-appearance-content",
            "desk-alert-content",
            "clock-content",
            "clock-zones",
            "clock-bars",
            "clock-countdown",
            "clock-next",
        ):
            self.assertEqual(text.count(f'id="{element}"'), 1, element)
        self.assertEqual(text.count('id="clock-heading"'), 1)
        self.assertIn('localStorage.getItem("desk-clock")', text)
        self.assertLess(text.index("const DeskClock"), text.index("DeskClock.create"))

    def test_daily_operation_controls_present_once(self):
        text = self.client.get("/desk").text
        for element in (
            "desk-scope",
            "desk-alerts-open",
            "desk-alerts",
            "desk-undo",
            "scope-note",
        ):
            self.assertEqual(text.count(f'id="{element}"'), 1, element)

    def test_alerts_are_off_by_default_and_hidden_titles_in_share_view(self):
        text = self.client.get("/desk").text
        self.assertIn(
            "let alerts = {events: false, leads: [10], pomodoro: false, ",
            text,
        )
        self.assertIn(
            'return $("desk").hasAttribute("data-private") ? kind : kind', text
        )
        self.assertEqual(
            self.client.get("/api/notifications?limit=20").status_code, 200
        )

    def test_undo_of_a_completion_is_refused_after_another_update(self):
        item = self.client.get("/api/items?type=T").json()["items"][0]
        before = {key: item[key] for key in ("status", "type", "title", "details")}
        url = f"/api/items/{item['line']}"

        def put(body, revision):
            return self.client.put(url, headers={"If-Match": revision}, json=body)

        revision = self.read_revision()
        saved = put({**before, "status": "[x]"}, revision)
        self.assertEqual(saved.status_code, 200, saved.text)
        token = saved.headers["ETag"]
        later = put({**before, "title": "changed"}, token)
        self.assertEqual(later.status_code, 200, later.text)
        stale = put(before, token)
        self.assertEqual(stale.status_code, 409, stale.text)
        self.assertEqual(
            self.client.get("/api/items?type=T").json()["items"][0]["title"], "changed"
        )

    def test_scope_sources_work(self):
        for url in (
            "/api/areas",
            "/api/saved-views",
            "/api/agenda?area=(unassigned)",
            "/api/command-center?area=(unassigned)",
            "/api/notes?limit=5&area=(unassigned)",
        ):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_widget_disclosures_and_progress_are_served(self):
        text = self.client.get("/desk").text
        self.assertIn('<details class="calendar-links widget-disclosure">', text)
        self.assertIn('id="desk-search-filters"', text)
        self.assertIn('id="search-filter-count"', text)
        self.assertIn('id="desk-pomodoro-progress"', text)
        self.assertIn('class="saved-search-criteria"', text)

    def test_manifest(self):
        r = self.client.get("/desk.webmanifest")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["start_url"], "/desk")


if __name__ == "__main__":
    unittest.main()
