"""Browser regressions for Desk layout, results, and touch navigation."""

import json
import socket
import tempfile
import threading
import time
import unittest
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

from tests.test_web_planner_browser import browser_path


class DeskLayoutBrowserTests(unittest.TestCase):
    def test_catalog_search_and_height_follow_viewport(self):
        try:
            import uvicorn
            from playwright.sync_api import expect, sync_playwright
        except ImportError:
            self.skipTest("Optional Web/Playwright dependencies unavailable")
        from lifetxt import bootstrap_legacy_surfaces

        bootstrap_legacy_surfaces()
        from lifetxt.webapp import create_app

        with (
            sync_playwright() as playwright,
            tempfile.TemporaryDirectory() as directory,
        ):
            executable = browser_path() or playwright.chromium.executable_path
            if not Path(executable).is_file():
                self.skipTest("Optional Chromium unavailable")
            source = Path(directory, "desk.txt")
            day = date.today().isoformat()
            title = "Quarterly planning " + "LongUnbrokenTitle" * 12
            description = "Agenda with context and follow-up notes. " * 90
            due_dates = {
                "Earlier milestone": -1,
                "Today milestone": 0,
                "First <b>launch</b>": 7,
                "Second milestone": 7,
                "Next month milestone": 30,
                "Beyond timeline": 91,
            }
            source.write_text(
                f'[ ] E "{title}" at:{day}T18:00 description:"{description.strip()}"\n'
                + "".join(f'[ ] T "Desk sample {index}"\n' for index in range(30))
                + f'[ ] T "Linked task" due:{date.fromisoformat(day) + timedelta(days=91)}\n'
                + f'[ ] H "Desk habit" done:{day}\n'
                + f'[N] S "Overnight" from:{date.fromisoformat(day) - timedelta(days=1)}T23:30 to:{day}T02:00 person:self state:working\n'
                + f'[N] S "Break" from:{day}T00:30 to:{day}T01:00 person:self state:away\n'
                + "".join(
                    f'[ ] D "{label}" due:{date.fromisoformat(day) + timedelta(days=offset)}\n'
                    for label, offset in due_dates.items()
                ),
                encoding="utf-8",
            )
            app = create_app(paths=[str(source)], read_only=True)
            server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
            with socket.socket() as listener:
                listener.bind(("127.0.0.1", 0))
                port = listener.getsockname()[1]
                thread = threading.Thread(
                    target=server.run, kwargs={"sockets": [listener]}, daemon=True
                )
                thread.start()
                try:
                    deadline = time.monotonic() + 10
                    while not server.started and time.monotonic() < deadline:
                        time.sleep(0.01)
                    self.assertTrue(server.started)
                    browser = playwright.chromium.launch(
                        executable_path=executable,
                        headless=True,
                        args=["--no-sandbox"],
                    )
                    try:
                        page = browser.new_page(viewport={"width": 1440, "height": 900})

                        def noon(route):
                            response = route.fetch()
                            config = response.json()
                            config.update(
                                today=day, current_datetime=f"{day}T12:00:00+00:00"
                            )
                            route.fulfill(response=response, json=config)

                        self.check_shared_refresh_requests(browser, port, noon, source, day)
                        self.check_record_widgets(browser, port, noon, source, day)
                        self.check_independent_widget_copies(browser, port, noon)
                        self.check_calendar_view_recovery(
                            browser, port, noon, day, title
                        )
                        self.check_resize_focus(browser, port)
                        self.check_clock_controls(browser, port, noon)
                        self.check_layout_portability(browser, port, noon)
                        self.check_widget_customization(browser, port)
                        self.check_rotation(browser, port)
                        self.check_date_cards(browser, port, noon, day, title)
                        self.check_anchored_stacks(browser, port)
                        self.check_always_fold(browser, port)
                        self.check_spanning_widget_fills_bottom(browser, port)
                        self.check_move_across_columns(browser, port)
                        self.check_responsive_presets(browser, port, noon)
                        self.check_deadline_horizon(browser, port, noon, day)
                        self.check_mobile_scroll_boundary(browser, port)
                        page.route("**/api/config", noon)
                        page.goto(f"http://127.0.0.1:{port}/desk?lang=en")
                        expect(page.locator("#desk-refresh")).to_be_enabled()
                        search = page.locator("#search-zone")
                        expect(search).to_be_hidden()

                        next_event = page.locator("#next-event")
                        expect(next_event).to_be_enabled()
                        expect(page.locator("#next-title")).to_have_text(
                            "18:00 " + title
                        )
                        expect(next_event).to_have_attribute("title", "18:00 " + title)
                        self.assertTrue(
                            next_event.evaluate(
                                "el => el.offsetHeight > el.parentElement.clientHeight "
                                "&& el.parentElement.scrollWidth === el.parentElement.clientWidth"
                            )
                        )
                        next_event.focus()
                        next_event.press("Enter")
                        expect(page.locator("#detail-heading")).to_have_text(title)
                        desktop_dialog = page.locator("#detail-dialog").bounding_box()
                        self.assertAlmostEqual(
                            desktop_dialog["x"] + desktop_dialog["width"] / 2,
                            720,
                            delta=1,
                        )
                        page.locator("#detail-close").click()

                        page.keyboard.press("/")
                        expect(page.locator("#desk-command-reference")).to_contain_text(
                            "/search"
                        )
                        command = page.locator("#desk-command-input")
                        command.fill("/f Desk sample")
                        command.press("Enter")
                        expect(page.locator("#search")).to_contain_text("Desk sample 0")
                        page.locator("#desk-expanded-close").click()
                        expect(search).to_be_hidden()
                        self.assertIsNone(
                            page.evaluate("localStorage.getItem('desk-layout')")
                        )

                        page.keyboard.press("Control+k")
                        command.fill("/delete yes")
                        command.press("Enter")
                        expect(page.locator("#desk-command-error")).to_contain_text(
                            "read-only", ignore_case=True
                        )
                        page.locator("#desk-command-close").click()

                        page.locator("#layout-open").click()
                        editor = page.locator("#layout-content")
                        editor.locator('[data-key="add-widget"]').click()
                        editor.locator('[data-key="widget-query"]').fill("search")
                        editor.locator('[data-key="widget-destination"]').select_option(
                            "0"
                        )
                        editor.locator('[data-key="pick-search"]').click()
                        expect(editor.locator('[data-key="search"]')).to_be_focused()
                        page.locator("#layout-close").click()
                        tall = search.evaluate(
                            "element => element.getBoundingClientRect().height"
                        )

                        def query(keyword):
                            search.locator('input[name="q"]').fill(keyword)
                            search.locator('button[type="submit"]').click()

                        query("no such item")
                        expect(page.locator("#search")).to_contain_text(
                            "No matching items."
                        )
                        self.assertAlmostEqual(
                            tall, search.bounding_box()["height"], delta=1
                        )
                        query("Desk sample")
                        expect(page.locator("#search")).to_contain_text(
                            "Desk sample 29"
                        )
                        self.assertAlmostEqual(
                            tall, search.bounding_box()["height"], delta=1
                        )
                        self.assertTrue(
                            search.locator(".zb").evaluate(
                                "element => element.scrollHeight > element.clientHeight"
                            )
                        )
                        page.locator("#layout-open").click()
                        editor.locator('[data-key="tasks"]').click()
                        growth = editor.locator('[data-key="tasks-height-growth"]')
                        growth.select_option("none")
                        expect(page.locator("#tasks-zone")).not_to_have_attribute(
                            "data-fill-height", ""
                        )
                        growth.select_option("")
                        expect(page.locator("#tasks-zone")).to_have_attribute(
                            "data-fill-height", ""
                        )
                        editor.locator('[data-key="add-widget"]').click()
                        editor.locator('[data-key="widget-query"]').fill("commands")
                        editor.locator('[data-key="pick-commands"]').click()
                        growth = editor.locator('[data-key="commands-height-growth"]')
                        growth.select_option("fill")
                        expect(page.locator("#commands-zone")).to_have_attribute(
                            "data-fill-height", ""
                        )
                        growth.select_option("none")
                        page.locator("#layout-close").click()
                        inline_command = page.locator(
                            '#commands-zone input[name="command"]'
                        )
                        page.locator("#commands-zone [data-command-list]").click()
                        expect(page.locator("#desk-command-reference")).to_contain_text(
                            "/search"
                        )
                        page.locator("#desk-command-close").click()
                        inline_command.fill("/f Desk sample")
                        inline_command.press("Enter")
                        expect(page.locator("#search")).to_contain_text("Desk sample 0")
                        page.locator("#desk-expanded-close").click()
                        inline_command.fill("/delete yes")
                        inline_command.press("Enter")
                        expect(page.locator("#desk-command-error")).to_contain_text(
                            "read-only", ignore_case=True
                        )
                        page.locator("#desk-command-close").click()

                        page.set_viewport_size({"width": 1440, "height": 510})
                        page.wait_for_function(
                            "initial => document.getElementById('search-zone').offsetHeight < initial",
                            arg=tall - 20,
                        )

                        page.locator("#layout-open").click()
                        editor.locator('[data-key="section-setup"]').click()
                        height = editor.locator('[data-key="auto-height"]')
                        expect(height).to_have_value("on")
                        height.select_option("off")
                        expect(page.locator("#cols")).to_have_attribute(
                            "data-fixed-heights", ""
                        )
                        fixed_height = search.bounding_box()["height"]
                        self.assertGreater(fixed_height, tall - 2)
                        page.locator("#layout-close").click()

                        page.set_viewport_size({"width": 1200, "height": 740})
                        self.assertAlmostEqual(
                            fixed_height, search.bounding_box()["height"], delta=1
                        )
                        fullscreen = page.locator("#fullscreen-toggle")
                        if fullscreen.is_visible():
                            fullscreen.click()
                            expect(fullscreen).to_have_attribute("aria-pressed", "true")
                            self.assertAlmostEqual(
                                fixed_height, search.bounding_box()["height"], delta=1
                            )
                            fullscreen.click()
                            expect(fullscreen).to_have_attribute(
                                "aria-pressed", "false"
                            )
                        page.reload()
                        expect(page.locator("#cols")).to_have_attribute(
                            "data-fixed-heights", ""
                        )
                        page.locator("#layout-open").click()
                        editor.locator('[data-key="placement"]').select_option("free")
                        page.locator("#layout-close").click()
                        canvas = page.locator("#cols")
                        expect(canvas).to_have_attribute("data-free-layout", "")
                        free_height = search.bounding_box()["height"]
                        page.set_viewport_size({"width": 1000, "height": 375})
                        self.assertAlmostEqual(
                            free_height, search.bounding_box()["height"], delta=1
                        )
                        page.set_viewport_size({"width": 390, "height": 690})
                        expect(canvas).not_to_have_attribute("data-free-layout", "")
                        self.assertGreaterEqual(
                            search.bounding_box()["height"], free_height - 1
                        )

                        page.locator("#layout-open").click()
                        editor.locator('[data-key="share"]').click()
                        shared = browser.new_page(
                            viewport={"width": 1440, "height": 900}
                        )
                        shared.goto(page.url)
                        expect(shared.locator("#commands-zone")).to_be_visible()
                        expect(shared.locator("#commands-zone")).not_to_have_attribute(
                            "data-fill-height", ""
                        )
                        expect(shared.locator("#cols")).to_have_attribute(
                            "data-fixed-heights", ""
                        )
                        expect(shared.locator("#cols")).to_have_attribute(
                            "data-free-layout", ""
                        )
                        self.assertAlmostEqual(
                            free_height,
                            shared.locator("#search-zone").bounding_box()["height"],
                            delta=1,
                        )

                        shared.locator("#layout-open").click()
                        shared_editor = shared.locator("#layout-content")

                        def field(key):
                            return shared_editor.locator(f'[data-key="{key}"]')

                        field("search").click()
                        field("search-size").select_option("m")
                        field("search-height").fill("243")
                        field("search-height").dispatch_event("change")
                        expect(field("search-height")).to_have_value("243")
                        expect(field("search-size")).to_have_value("m")
                        field("search-height-up").click()
                        expect(field("search-height")).to_have_value("251")
                        field("search-height-reset").click()
                        expect(field("search-height")).to_have_value("")
                        expect(field("search-size")).to_have_value("m")
                        field("search-density").select_option("summary")
                        field("search-summary-rows").select_option("1")
                        shared.locator("#layout-close").click()
                        summary = shared.locator("#search-zone .desk-widget-summary")
                        expect(
                            summary.locator(".layout-card-content > span")
                        ).to_have_count(1)
                        summary.locator("button").first.click()
                        expect(
                            shared.locator('#search-form input[name="q"]')
                        ).to_be_focused()
                        shared.locator("#desk-expanded-close").click()
                        shared.reload()
                        expect(shared.locator("#search-zone")).to_have_attribute(
                            "data-widget-display", "summary"
                        )
                        expect(
                            summary.locator(".layout-card-content > span")
                        ).to_have_count(1)

                        shared.locator("#layout-open").click()
                        field("search").click()
                        field("search-density").select_option("standard")
                        field("search-free-w").fill("1")
                        field("search-free-w").dispatch_event("change")
                        expect(shared.locator("#search-zone")).to_have_attribute(
                            "data-widget-display", "summary"
                        )
                        field("search-free-w").fill("4")
                        field("search-free-w").dispatch_event("change")
                        expect(shared.locator("#search-zone")).to_have_attribute(
                            "data-widget-display", "full"
                        )
                        field("search-height").fill("243")
                        field("search-height").dispatch_event("change")
                        field("search-copy").click()
                        duplicate = shared_editor.locator(
                            '[data-preview-widget^="search~"]'
                        )
                        name = duplicate.get_attribute("data-preview-widget")
                        expect(field(f"{name}-height")).to_have_value("243")
                        expect(field(f"{name}-size")).to_have_value("m")
                        expect(field(f"{name}-summary-rows")).to_have_value("1")

                        short = browser.new_page(
                            viewport={"width": 1100, "height": 510}
                        )
                        settings = page.evaluate(
                            """() => {
                                const saved = JSON.parse(localStorage.getItem("desk-layout"));
                                delete saved.autoHeight;
                                delete saved.free;
                                saved.hidden = saved.cols.flat().filter(id => id !== "commands");
                                saved.heightGrowth = {commands: "fill"};
                                return saved;
                            }"""
                        )
                        short.add_init_script(
                            "localStorage.setItem('desk-layout', "
                            + json.dumps(json.dumps(settings))
                            + ")"
                        )
                        short.goto(f"http://127.0.0.1:{port}/desk?lang=en")
                        expect(short.locator("#commands-zone")).to_have_attribute(
                            "data-explicit-fill", ""
                        )
                        short.wait_for_function(
                            """() => {
                                const canvas = document.getElementById('cols');
                                const tile = document.getElementById('commands-zone');
                                return Math.abs(tile.offsetHeight - canvas.clientHeight) < 5;
                            }"""
                        )
                        desktop = browser.new_page(
                            viewport={"width": 844, "height": 390}
                        )
                        desktop.goto(f"http://127.0.0.1:{port}/desk?lang=en")
                        expect(desktop.locator("#desk-refresh")).to_be_enabled()
                        expect(desktop.locator("#desk-jump")).to_be_hidden()
                        self.assertGreater(
                            desktop.locator("#tasks-zone").bounding_box()["x"],
                            desktop.locator("#calendar-zone").bounding_box()["x"],
                        )
                        self.check_phone(browser, port, noon, title)
                        self.check_preview_gestures(browser, port)
                    finally:
                        browser.close()
                finally:
                    server.should_exit = True
                    thread.join(timeout=5)

    def check_date_cards(self, browser, port, noon, day, event_title):
        from playwright.sync_api import expect

        url = f"http://127.0.0.1:{port}/desk?lang=en"
        page = browser.new_page(viewport={"width": 1440, "height": 960})
        copy = "datecountdown~000000000001"
        deadline = "datecountdown~000000000002"
        saved = {
            "cols": [
                ["clock", "status", "next", "calendar", "period"],
                ["tasks", "capture", "datecountdown", copy, deadline],
            ],
            "hidden": [],
            "ratio": "balanced",
            "font": "m",
            "densities": {copy: "graph"},
            "dateCards": {
                "period": {"start": day + "T08:00", "end": day + "T16:00"},
                "datecountdown": {"end": day + "T17:00"},
                copy: {"source": "event"},
                deadline: {"source": "deadline"},
            },
        }
        failed = False

        def route_agenda(route):
            if (
                failed
                and day
                + "&to="
                + (date.fromisoformat(day) + timedelta(days=30)).isoformat()
                in route.request.url
            ):
                route.fulfill(status=503, json={"detail": "Temporary failure"})
            else:
                route.continue_()

        try:
            page.route("**/api/config", noon)
            page.route("**/api/agenda?*", route_agenda)

            held = []

            def slow_items(route):
                # Keep the failing refresh in flight so the retry below must not just join it.
                if failed:
                    held.append(route)
                    return
                route.continue_()

            page.route("**/api/items?*", slow_items)
            page.add_init_script(
                f"if (!localStorage.getItem('desk-layout')) localStorage.setItem('desk-layout', {json.dumps(json.dumps(saved))})"
            )
            page.goto(url)
            expect(page.locator("#desk-refresh")).to_be_enabled()
            expect(page.locator("#period-zone progress")).to_have_js_property(
                "value", 50
            )
            expect(page.locator("#datecountdown-zone")).to_contain_text(
                "05:00 remaining"
            )
            event_tile = page.locator(f'[id="{copy}-zone"]')
            expect(event_tile.locator(".desk-mini-label")).to_contain_text(event_title)
            expect(page.locator(f'[id="{deadline}-zone"]')).to_contain_text(
                "Today milestone"
            )
            failed = True
            page.locator("#desk-refresh").click()
            while not held:
                page.wait_for_timeout(50)
            failed = False
            page.locator("#desk-refresh").click()
            for route in held:
                route.continue_()
            expect(event_tile.locator(".desk-mini-label")).to_contain_text(event_title)
            page.locator("#layout-open").click()
            page.locator('[data-preview-widget="period"] .layout-tile-title').click()
            field = page.locator('[data-key="period-date-end"]')
            field.fill(day + "T07:00")
            field.dispatch_event("change")
            expect(page.locator("#period-zone")).to_contain_text("End must be later")
            field.fill(day + "T10:00")
            field.dispatch_event("change")
            expect(page.locator("#period-zone progress")).to_have_js_property(
                "value", 100
            )
            field.fill(day + "T16:00")
            field.dispatch_event("change")
            page.locator('[data-key="jump-save"]').click()
            page.locator("#desk-backup-clock").check()
            with page.expect_download() as download:
                page.locator('[data-key="export-backup"]').click()
            backup = json.loads(download.value.path().read_text(encoding="utf-8"))
            self.assertIn("end", backup["dateCards"]["period"])
            self.assertNotIn("period", backup["design"]["layout"]["dateCards"])
            page.locator('[data-key="share"]').click()
            shared = page.url
            phone = browser.new_page(
                viewport={"width": 390, "height": 844}, has_touch=True
            )
            try:
                phone.route("**/api/config", noon)
                phone.goto(shared.replace("lang=en", "lang=ja"))
                expect(phone.locator("#desk-refresh")).to_be_enabled()
                expect(phone.locator("#period-zone")).to_contain_text("日時を設定")
                expect(
                    phone.locator(f'[id="{copy}-zone"] .desk-mini-label')
                ).to_contain_text(event_title)
                phone.locator("#layout-open").tap()
                phone.locator('[data-key="jump-save"]').tap()
                phone.locator("#desk-layout-file").set_input_files(
                    {
                        "name": "date-backup.json",
                        "mimeType": "application/json",
                        "buffer": json.dumps(backup).encode(),
                    }
                )
                expect(phone.locator('[data-key="apply-json"]')).to_be_enabled()
                phone.locator('[data-key="apply-json"]').tap()
                expect(phone.locator("#period-zone progress")).to_have_js_property(
                    "value", 50
                )
            finally:
                phone.close()
        finally:
            page.close()

    def check_clock_controls(self, browser, port, noon):
        from playwright.sync_api import expect

        page = browser.new_page(viewport={"width": 390, "height": 740}, has_touch=True)
        try:
            page.route("**/api/config", noon)
            page.goto(f"http://127.0.0.1:{port}/desk?lang=en&preset=clock")
            expect(page.locator("#desk-refresh")).to_be_enabled()
            page.locator("#layout-open").click()
            page.locator("#clock-open").click()
            panel = page.locator("#clock-content")
            preview = panel.locator(".clock-preview")
            panel.locator('[data-key="date"]').select_option("custom")
            pattern_date = panel.locator('[data-key="format"]')
            pattern_date.fill("YYYY-MM-DD|ddd")
            pattern_date.press("Tab")
            panel.locator('[data-key="dateBreak"]').select_option("always")
            expect(panel.locator(".clock-date br")).to_have_count(1)
            panel.locator('[data-key="color-default-hour"]').uncheck()
            panel.locator('[data-key="color-hour"]').fill("#123456")
            panel.locator('[data-key="color-hour"]').press("Tab")
            expect(preview.locator(".clock-part-hour")).to_have_css("color", "rgb(18, 52, 86)")
            expect(page.locator("#clock .clock-part-hour")).to_have_css("color", "rgb(18, 52, 86)")
            panel.get_by_role("button", name="Reset clock").click()
            panel.get_by_label("Seconds style").select_option("inline")
            expect(preview).to_contain_text("12:00:")
            panel.get_by_label("Hour format").select_option("12")
            panel.get_by_label("AM/PM position").select_option("before")
            expect(preview).to_contain_text("PM12:00:")

            time_mode = panel.locator('[data-key="timeMode"]')
            time_mode.select_option("custom")
            pattern = panel.get_by_label("Custom time format")
            pattern.fill("[Local time] HH:mm")
            pattern.press("Tab")
            expect(preview).to_have_text("Local time 12:00")
            pattern.fill("[invalid]")
            pattern.press("Tab")
            expect(panel.get_by_role("alert")).to_contain_text("not valid")
            expect(preview).to_have_text("Local time 12:00")
            pattern.fill("[" + "ABCDEFGHIJ" * 8 + "] HH:mm")
            pattern.press("Tab")
            page.locator("#layout-close").click()
            face = page.locator("#clock")
            expect(face).to_contain_text("ABCDEFGHIJ" * 8)
            self.assertTrue(face.evaluate("el => el.scrollWidth <= el.clientWidth"))
            page.reload()
            expect(face).to_contain_text("ABCDEFGHIJ" * 8)

            page.locator("#layout-open").click()
            page.locator("#clock-open").click()
            style = panel.locator('[data-key="style"]')
            style.select_option("analog")
            panel.get_by_label("Dial markings").select_option("minutes")
            panel.get_by_label("Dial numbers").select_option("quarters")
            expect(preview.locator(".mark")).to_have_count(60)
            expect(face.locator(".dial-number")).to_have_text(["12", "9", "6", "3"])
            panel.get_by_role("checkbox", name="Show seconds", exact=True).uncheck()
            expect(face.locator(".second")).to_have_count(0)
            panel.get_by_role("button", name="Reset clock").click()
            expect(style).to_have_value("digital")
            expect(time_mode).to_have_value("standard")
        finally:
            page.close()

    def check_widget_customization(self, browser, port):
        from playwright.sync_api import expect

        url = f"http://127.0.0.1:{port}/desk?lang=en"
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        phone = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True)

        def key(name):
            return page.locator(f'[data-key="{name}"]')

        def choose(name):
            page.locator(f'[data-preview-widget="{name}"] .layout-tile-title').click()
            key(f"section-{name}-customization").click()

        try:
            page.goto(url)
            expect(page.locator("#desk-refresh")).to_be_enabled()
            page.locator("#layout-open").click()
            choose("tasks")
            key("tasks-title").fill("Work & <desk>")
            key("tasks-title").dispatch_event("change")
            key("tasks-accent").select_option("purple")
            key("tasks-inset").select_option("roomy")
            expect(page.locator("#tasks-heading")).to_have_text("Work & <desk>")
            expect(page.locator('[data-preview-widget="tasks"]')).to_have_attribute(
                "data-widget-accent", "purple"
            )
            expect(page.locator("#tasks-zone")).to_have_attribute(
                "data-widget-inset", "roomy"
            )

            choose("clock")
            key("clock-title").fill("Workspace time")
            key("clock-title").dispatch_event("change")
            expect(page.locator("#clock-zone > h2")).to_have_text("Workspace time")
            expect(page.locator("#clock-heading")).to_have_text("Desk")

            key("add-widget").click()
            page.locator("#layout-widget-query").fill("Item posting")
            key("pick-postitem").click()
            key("section-postitem-customization").click()
            key("postitem-postType").select_option("J")
            key("postitem-title").fill("Daily journal")
            key("postitem-title").dispatch_event("change")
            key("postitem-copy").click()
            copy = page.locator('[data-preview-widget^="postitem~"]').get_attribute(
                "data-preview-widget"
            )
            key(f"section-{copy}-customization").click()
            expect(key(f"{copy}-postType")).to_have_value("J")
            key(f"{copy}-postType").select_option("T")
            key(f"{copy}-title").fill("New task")
            key(f"{copy}-title").dispatch_event("change")
            expect(page.locator("#postitem-heading")).to_have_text("Daily journal")
            expect(page.locator(f'[id="{copy}-zone"] h2')).to_have_text("New task")
            key("jump-save").click()
            with page.expect_download() as json_file:
                key("export-json").click()
            exported = json.loads(Path(json_file.value.path()).read_text(encoding="utf-8"))
            self.assertEqual(exported["widgetOptions"]["postitem"]["postType"], "J")
            self.assertEqual(exported["widgetOptions"][copy], {"title": "New task"})
            key("share").click()
            phone.goto(page.url)
            expect(phone.locator("#desk-refresh")).to_be_enabled()
            expect(phone.locator("#tasks-heading")).to_have_text("Work & <desk>")
            expect(phone.locator("#tasks-zone")).to_have_attribute(
                "data-widget-accent", "purple"
            )
            phone.locator("#desk-jump-widgets").tap()
            expect(
                phone.get_by_role("button", name="Go to Work & <desk>", exact=True)
            ).to_be_visible()
            phone.locator("#layout-close").tap()
            phone.locator("#desk-more").tap()
            phone.locator("#desk-privacy").tap()
            expect(phone.locator("#clock-zone > h2")).to_be_hidden()

            page.locator("#layout-close").click()
            page.locator("#layout-open").click()
            choose("tasks")
            key("tasks-reset-customization").click()
            expect(page.locator("#tasks-heading")).to_have_text("Tasks")
            expect(page.locator("#tasks-zone")).not_to_have_attribute(
                "data-widget-accent", "purple"
            )
            expect(page.locator("#tasks-zone")).not_to_have_attribute(
                "data-widget-inset", "roomy"
            )
        finally:
            phone.close()
            page.close()

    def check_rotation(self, browser, port):
        from playwright.sync_api import expect

        page = browser.new_page(viewport={"width": 1440, "height": 900})
        url = f"http://127.0.0.1:{port}/desk?lang=en"
        panel = page.locator("#rotation-zone")
        current = panel.locator(".desk-rotation-open")

        def key(name):
            return page.locator(f'[data-key="{name}"]')

        def set_interval(name, value):
            field = key(f"{name}-seconds")
            field.fill(str(value))
            field.dispatch_event("change")

        try:
            page.clock.install()
            page.goto(url)
            expect(page.locator("#desk-refresh")).to_be_enabled()
            expect(panel).to_be_hidden()
            page.locator("#layout-open").click()
            key("add-widget").click()
            key("pick-rotation").click()
            expect(panel).to_contain_text("Choose widgets to rotate")
            expect(key("rotation-seconds")).to_have_value("30")
            key("rotation-target-clock").check()
            key("rotation-target-tasks").check()
            set_interval("rotation", 1)
            expect(key("rotation-seconds")).to_have_value("5")
            key("rotation-copy").click()
            copy = page.locator('[data-preview-widget^="rotation~"]').get_attribute(
                "data-preview-widget"
            )
            expect(key(f"{copy}-target-clock")).to_be_checked()
            set_interval(copy, 999)
            expect(key(f"{copy}-seconds")).to_have_value("300")
            key(f"{copy}-target-tasks").uncheck()
            key("jump-save").click()
            with page.expect_download() as download:
                key("export-design").click()
            design = json.loads(download.value.path().read_text(encoding="utf-8"))
            settings = design["layout"]["widgetOptions"]
            self.assertEqual(
                settings["rotation"], {"targets": ["clock", "tasks"], "seconds": 5}
            )
            self.assertEqual(settings[copy], {"targets": ["clock"], "seconds": 300})
            page.locator("#layout-close").click()
            page.mouse.move(0, 0)
            page.reload()
            expect(current).to_have_text("Clock")
            expect(panel.locator(".clock-time")).to_be_visible()
            page.clock.fast_forward(5000)
            expect(current).to_have_text("Tasks")
            expect(panel.locator(".clock-time")).to_have_count(0)
            expect(panel.locator(".widget-copy-content")).to_contain_text("Desk sample")
            copy_panel = page.locator(f'[id="{copy}-zone"]')
            expect(copy_panel.locator(".desk-rotation-open")).to_have_text("Clock")
            panel.hover()
            page.clock.fast_forward(5000)
            expect(current).to_have_text("Tasks")
            previous = panel.get_by_role("button", name="Previous widget")
            previous.click()
            page.mouse.move(0, 0)
            page.clock.fast_forward(5000)
            expect(current).to_have_text("Clock")
            page.locator("#layout-open").focus()
            page.emulate_media(reduced_motion="reduce")
            page.clock.fast_forward(5000)
            expect(current).to_have_text("Clock")
            panel.get_by_role("button", name="Next widget").click()
            expect(current).to_have_text("Tasks")
            page.mouse.move(0, 0)
            page.locator("#layout-open").focus()
            page.emulate_media(reduced_motion="no-preference")
            page.evaluate("""() => {
                Object.defineProperty(document, "hidden", {value: true, configurable: true});
                document.dispatchEvent(new Event("visibilitychange"));
            }""")
            page.clock.fast_forward(5000)
            expect(current).to_have_text("Tasks")
            page.evaluate("""() => {
                delete document.hidden;
                document.dispatchEvent(new Event("visibilitychange"));
            }""")
            page.clock.fast_forward(5000)
            expect(current).to_have_text("Clock")
            page.locator("#layout-open").click()
            key("share").click()
            shared = page.url
            page.goto(shared.replace("lang=en", "lang=ja"))
            expect(panel.locator("h2")).to_have_text("ローテーション")
            expect(panel.get_by_role("button", name="次のウィジェットへ")).to_be_visible()
            page.goto(shared)
            page.locator("#layout-open").click()
            key("clock").click()
            key("clock-hide").click()
            expect(current).to_have_text("Tasks")
            expect(copy_panel).to_contain_text("Choose widgets to rotate")
            key("tasks").click()
            key("tasks-hide").click()
            expect(panel).to_contain_text("Choose widgets to rotate")

            # A shared layout may refer to a deleted copy or try to nest rotations.
            layout = json.loads(parse_qs(urlsplit(shared).query)["layout"][0])
            layout["widgetOptions"]["rotation"]["targets"] = [
                "rotation", copy, "clock~000000000001", "clock", "clock"
            ]
            page.goto(url + "&layout=" + quote(json.dumps(layout)))
            expect(current).to_have_text("Clock")
            expect(panel.get_by_role("button", name="Next widget")).to_be_disabled()

            # Virtual targets let an unplaced type rotate without adding a tile.
            layout["widgetOptions"]["rotation"]["targets"] = ["virtual-search", "virtual-timer"]
            page.goto(url + "&layout=" + quote(json.dumps(layout)))
            expect(current).to_contain_text("additional")
            expect(panel.locator(".widget-copy-content")).to_be_visible()
            page.locator("#rotation-zone").get_by_role("button", name="Next widget").click()
            expect(current).to_contain_text("Timer")
            page.locator("#layout-open").click()
            key("rotation").click()
            expect(key("rotation-target-virtual-search")).to_be_checked()
            expect(key("rotation-target-virtual-timer")).to_be_checked()
            key("rotation-target-down-0").click()
            expect(panel).to_have_attribute("data-rotation-target", "virtual-timer")
            key("rotation-target-up-1").click()
            expect(panel).to_have_attribute("data-rotation-target", "virtual-timer")
            page.get_by_text("Additional target appearance").nth(0).click()
            title = key("rotation-target-title-0")
            title.fill("Daily search")
            title.dispatch_event("change")
            key("rotation-add-virtual-search").click()
            row = page.locator(".desk-rotation-target-row").nth(2)
            row.locator("summary").click()
            duplicate_title = key("rotation-target-title-2")
            duplicate_title.fill("Second search")
            duplicate_title.dispatch_event("change")
            page.locator("#layout-close").click()
            next_widget = page.locator("#rotation-zone").get_by_role("button", name="Next widget")
            for _ in range(3):
                if current.inner_text() == "Daily search":
                    break
                next_widget.click()
            expect(current).to_have_text("Daily search")
            for _ in range(3):
                if current.inner_text() == "Second search":
                    break
                next_widget.click()
            expect(current).to_have_text("Second search")
            current.click()
            expect(page.locator("#desk-expanded-dialog")).to_be_visible()
            expect(page.locator("#desk-expanded-dialog #search-zone")).to_be_visible()
            page.locator("#desk-expanded-close").click()

            # Interactive controls in the projection proxy to the live widget.
            layout["widgetOptions"]["rotation"]["targets"] = ["virtual-timer"]
            page.goto(url + "&layout=" + quote(json.dumps(layout)))
            expect(panel.get_by_role("button", name="Stopwatch")).to_be_visible()
            panel.locator('input[type="number"]').first.click()
            expect(page.locator("#desk-expanded-dialog #timer-zone")).to_be_visible()
            expect(page.locator("#desk-expanded-dialog #desk-elapsed-minutes")).to_be_focused()

            # Quick capture remains disabled while this browser fixture is read-only.
            layout["widgetOptions"]["rotation"]["targets"] = ["virtual-capture"]
            page.goto(url + "&layout=" + quote(json.dumps(layout)))
            expect(panel.get_by_role("button", name="Expand quick input")).to_be_disabled()
            expect(panel.locator("textarea")).to_be_disabled()
        finally:
            page.close()

    def check_layout_portability(self, browser, port, noon):
        from playwright.sync_api import expect

        url = f"http://127.0.0.1:{port}/desk?lang=en"
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        try:
            page.route("**/api/config", noon)
            page.goto(url + "&preset=triage")
            expect(page.locator("#desk-refresh")).to_be_enabled()
            page.locator("#layout-open").click()
            page.locator('[data-preview-widget="deadlines"] .layout-tile-title').click()
            page.locator('[data-key="deadlines-view"]').select_option("timeline")
            page.locator('[data-key="deadlines-range"]').select_option("7")
            page.locator('[data-key="deadlines-copy"]').click()
            copied = page.locator('[data-preview-widget^="deadlines~"]')
            key = copied.get_attribute("data-preview-widget")
            page.locator(f'[data-key="{key}-range"]').select_option("90")
            page.locator('[data-key="share"]').click()
            shared = page.url
            original = page.locator("#deadlines")
            duplicate = page.locator(f'[id="{key}"]')
            expect(original).not_to_contain_text("Next month milestone")
            expect(duplicate).to_contain_text("Next month milestone")
            page.goto(shared)
            expect(duplicate).to_contain_text("Next month milestone")
            expect(original).not_to_contain_text("Next month milestone")

            page.locator("#layout-open").click()
            page.locator('[data-key="jump-save"]').click()
            with page.expect_download() as download:
                page.locator('[data-key="export-json"]').click()
            payload = json.loads(download.value.path().read_text(encoding="utf-8"))
            self.assertEqual(payload["v"], 1)
            self.assertEqual(payload["deadlineCopies"][key], 90)
            self.assertNotIn("clock", payload)
            file = page.locator("#desk-layout-file")
            apply = page.locator('[data-key="apply-json"]')
            file.set_input_files(
                {
                    "name": "invalid.json",
                    "mimeType": "application/json",
                    "buffer": b'{"v":2}',
                }
            )
            expect(apply).to_be_disabled()
            file.set_input_files(
                {
                    "name": "desk.json",
                    "mimeType": "application/json",
                    "buffer": json.dumps(payload).encode(),
                }
            )
            expect(apply).to_be_enabled()
            apply.click()
            self.assertNotIn("layout=", page.url)
            self.assertNotIn("preset=", page.url)
            page.locator('[data-key="jump-save"]').click()
            page.locator("#layout-name").fill("Deadline review")
            page.locator('[data-key="save-profile"]').click()
            page.locator('[data-key="startup-mobile"]').select_option("Deadline review")
            page.evaluate("""() => {
                localStorage.setItem('desk-theme', 'dark');
                localStorage.setItem('desk-clock', JSON.stringify({
                  timeMode: 'custom', timeFormat: 'HH[ hours] mm',
                  zones: ['Asia/Tokyo'], countdowns: [{target: '2030-01-01T12:00', label: 'Private reminder'}]
                }));
                localStorage.setItem('desk-saved-searches', JSON.stringify({
                  search1: {title: 'Private filter', values: {q: 'Desk sample'}}
                }));
                const profiles = JSON.parse(localStorage.getItem('desk-named-layouts'));
                const alternate = structuredClone(profiles[0].layout);
                const extra = 'deadlines~000000000009';
                alternate.cols[0].push(extra);
                alternate.deadlineCopies[extra] = 30;
                alternate.heights[extra] = 248;
                alternate.alwaysFold = {status: true};
                profiles.push({name: 'Alternate layout', layout: alternate});
                localStorage.setItem('desk-named-layouts', JSON.stringify(profiles));
                localStorage.setItem('desk-folded-widgets', JSON.stringify({desktop: ['tasks', extra]}));
                localStorage.setItem('desk-layout-editor', JSON.stringify('list'));
                localStorage.setItem('desk-preview-guides', JSON.stringify({vertical: false, horizontal: true}));
            }""")
            page.reload()
            expect(page.locator("#desk-refresh")).to_be_enabled()
            page.locator("#layout-open").click()
            page.locator('[data-key="jump-save"]').click()
            with page.expect_download() as design_download:
                page.locator('[data-key="export-design"]').click()
            design = json.loads(
                design_download.value.path().read_text(encoding="utf-8")
            )
            self.assertEqual(design["v"], 2)
            self.assertEqual(design["theme"], "dark")
            self.assertEqual(design["layout"]["clock"]["timeMode"], "custom")
            self.assertEqual(design["layout"]["clock"]["timeFormat"], "HH[ hours] mm")
            self.assertNotIn("countdowns", design["layout"]["clock"])
            self.assertEqual(design["editor"], {"view": "list", "guides": {"vertical": False, "horizontal": True}})
            self.assertEqual([entry["name"] for entry in design["profiles"]], ["Alternate layout"])
            extra = "deadlines~000000000009"
            self.assertEqual(design["profiles"][0]["layout"]["heights"][extra], 248)
            backup_button = page.locator('[data-key="export-backup"]')
            with page.expect_download() as default_download:
                backup_button.click()
            defaults = json.loads(
                default_download.value.path().read_text(encoding="utf-8")
            )
            self.assertNotIn("clock", defaults)
            self.assertNotIn("searches", defaults)
            page.locator("#desk-backup-clock").check()
            page.locator("#desk-backup-search").check()
            with page.expect_download() as backup_download:
                backup_button.click()
            backup = json.loads(
                backup_download.value.path().read_text(encoding="utf-8")
            )
            self.assertEqual(backup["clock"]["zones"], ["Asia/Tokyo"])
            self.assertEqual(backup["searches"]["search1"]["title"], "Private filter")
            clean = browser.new_page(viewport={"width": 1440, "height": 900})
            try:
                clean.goto(url)
                expect(clean.locator("#desk-refresh")).to_be_enabled()
                clean.locator("#layout-open").click()
                clean.locator('[data-key="jump-save"]').click()
                paste = clean.locator('[data-key="design-paste"]')
                paste.fill("not json")
                clean.locator('[data-key="read-pasted"]').click()
                expect(clean.locator('[data-key="apply-json"]')).to_be_disabled()
                paste.fill(json.dumps(design))
                clean.locator('[data-key="read-pasted"]').click()
                expect(clean.locator('[data-key="apply-json"]')).to_be_enabled()
                clean.locator("#desk-layout-file").set_input_files(
                    {
                        "name": "design.json",
                        "mimeType": "application/json",
                        "buffer": json.dumps(design).encode(),
                    }
                )
                expect(clean.locator('[data-key="apply-json"]')).to_be_enabled()
                expect(clean.locator("p[role=status]").filter(has_text="1 additional saved layouts")).to_be_visible()
                clean.locator('[data-key="apply-json"]').click()
                expect(clean.locator('[data-key="list"]')).to_have_attribute("aria-pressed", "true")
                expect(clean.locator("html")).to_have_attribute("data-theme", "dark")
                expect(clean.locator("#clock")).to_contain_text(" hours ")
                expect(clean.locator("#tasks-zone")).to_have_attribute(
                    "data-folded", ""
                )
                clean.locator("#layout-close").click()
                clean.locator("#desk-profiles").select_option("Alternate layout")
                expect(clean.locator(f'[id="{extra}-zone"]')).to_have_attribute("data-folded", "")
                expect(clean.locator("#status-zone")).to_have_attribute("data-folded", "")
                clean.set_viewport_size({"width": 390, "height": 844})
                clean.goto(url)
                expect(clean.locator(f'[id="{key}"]')).to_be_visible()
                clean.set_viewport_size({"width": 1440, "height": 900})
                clean.goto(url)
                expect(clean.locator("#desk-refresh")).to_be_enabled()
                clean.locator("#layout-open").click()
                clean.locator('[data-key="jump-save"]').click()
                del backup["design"]["profiles"]
                del backup["design"]["editor"]
                clean.locator("#desk-layout-file").set_input_files(
                    {
                        "name": "backup.json",
                        "mimeType": "application/json",
                        "buffer": json.dumps(backup).encode(),
                    }
                )
                expect(
                    clean.locator("p[role=status]").filter(has_text="Private filter")
                ).to_be_visible()
                clean.locator('[data-key="apply-json"]').click()
                settings = clean.evaluate(
                    "JSON.parse(localStorage.getItem('desk-layout')).clock"
                )
                self.assertEqual(settings["countdowns"][0]["label"], "Private reminder")
                self.assertEqual(
                    clean.evaluate(
                        "JSON.parse(localStorage.getItem('desk-saved-searches')).search1.title"
                    ),
                    "Private filter",
                )

            finally:
                clean.close()
            page.evaluate("localStorage.removeItem('desk-layout')")
            page.set_viewport_size({"width": 390, "height": 844})
            page.goto(url)
            expect(page.locator("body")).to_have_attribute("data-desk-mode", "mobile")
            expect(duplicate).to_contain_text("Next month milestone")
            page.goto(url + "&preset=standard")
            expect(duplicate).to_have_count(0)
        finally:
            page.close()

    def check_calendar_view_recovery(self, browser, port, noon, day, event_title):
        from playwright.sync_api import expect

        page = browser.new_page(viewport={"width": 1440, "height": 900})
        failing = False

        def request(route):
            url = route.request.url
            if failing and ("/api/agenda?" in url or "/api/items?type=T" in url):
                route.fulfill(status=503, json={"detail": "Temporarily unavailable"})
            else:
                route.continue_()

        try:
            page.route("**/api/**", request)
            page.route("**/api/config", noon)
            page.goto(f"http://127.0.0.1:{port}/desk?lang=en&preset=overview")
            refresh = page.locator("#desk-refresh")
            expect(refresh).to_be_enabled()
            calendar = page.locator("#calendar-zone")
            timeline = page.locator("#timeline")
            expect(timeline).to_contain_text(event_title)
            day_input = page.locator("#desk-date")
            failing = True
            refresh.click()
            expect(calendar.locator("[data-failed]")).to_be_visible()
            expect(timeline).to_contain_text(event_title)
            first_date = (date.fromisoformat(day) + timedelta(days=91)).isoformat()
            old_view = day_input.evaluate(
                """(el, wanted) => {
                    el.value = wanted;
                    el.dispatchEvent(new Event('change', {bubbles: true}));
                    return document.getElementById('timeline').textContent;
                }""",
                first_date,
            )
            self.assertNotIn(event_title, old_view)
            expect(timeline).to_contain_text("Could not load")
            failing = False
            calendar.locator(".desk-panel-refresh button").click()
            expect(timeline).to_contain_text("Beyond timeline")

            calendar.locator(".calendar-links summary").click()
            page.locator("#desk-link-tasks").check()
            page.locator("#desk-link-deadlines").check()
            tasks, deadlines = page.locator("#tasks"), page.locator("#deadlines")
            expect(tasks).to_contain_text("Linked task")
            expect(deadlines).to_contain_text("Beyond timeline")
            failing = True
            day_input.fill((date.fromisoformat(day) + timedelta(days=92)).isoformat())
            day_input.dispatch_event("change")
            expect(tasks).to_contain_text("Could not load")
            expect(deadlines).to_contain_text("Could not load")
            failing = False
            refresh.click()
            expect(tasks).not_to_contain_text("Could not load")
            expect(deadlines).not_to_contain_text("Could not load")
        finally:
            page.close()

    def check_resize_focus(self, browser, port):
        from playwright.sync_api import expect

        page = browser.new_page(viewport={"width": 1440, "height": 900})
        try:
            page.goto(f"http://127.0.0.1:{port}/desk?lang=en&preset=workday")
            expect(page.locator("#desk-refresh")).to_be_enabled()
            search = page.locator('#search-form input[name="q"]')
            search.fill("an unfinished search")
            page.set_viewport_size({"width": 390, "height": 844})
            expect(page.locator("body")).to_have_attribute("data-desk-mode", "mobile")
            expect(search).to_be_focused()
            expect(search).to_be_in_viewport()
            expect(search).to_have_value("an unfinished search")
            page.locator("#desk-more").click()
            expand = page.locator("#desk-expand")
            expand.focus()
            expand.select_option("search")
            expect(page.locator("#desk-expanded-dialog")).to_be_visible()
            page.keyboard.press("Escape")
            expect(expand).to_be_focused()

            page.set_viewport_size({"width": 1366, "height": 570})
            page.evaluate(
                """localStorage.setItem('desk-layout', JSON.stringify({
                  cols: [['clock', 'search', 'status', 'next', 'calendar'], ['tasks', 'capture', 'commands']],
                  ratio: 'balanced', font: 'm', hidden: ['status', 'next', 'calendar'],
                  heights: {clock: 200, search: 250}, collapseToFit: {search: true}
                }))"""
            )
            page.goto(f"http://127.0.0.1:{port}/desk?lang=en")
            expect(page.locator("#desk-refresh")).to_be_enabled()
            tile = page.locator("#search-zone")
            splitter = page.locator('.row-splitter[data-block="clock"]')
            expect(tile).not_to_have_attribute("data-folded", "")
            for _ in range(6):
                splitter.press("ArrowDown")
            expect(tile).to_have_attribute("data-auto-folded", "")
            expect(splitter).to_be_focused()
            for _ in range(6):
                splitter.press("ArrowUp")
            expect(tile).not_to_have_attribute("data-folded", "")

            expand.focus()
            expand.select_option("commands")
            expanded = page.locator("#desk-expanded-content")
            command = expanded.locator('input[name="command"]')
            command.fill("/search Desk sample 29")
            command.press("Enter")
            expect(expanded.locator("#search")).to_contain_text("Desk sample 29")
            expect(expanded.locator("#commands-zone")).to_have_count(0)
            expect(page.locator("#cols #commands-zone")).to_be_visible()
            page.keyboard.press("Escape")
            expect(expand).to_be_focused()
        finally:
            page.close()

    def check_move_across_columns(self, browser, port):
        """Move up/down continues into the neighbouring column (phones show columns as one list)."""
        from playwright.sync_api import expect

        page = browser.new_page(viewport={"width": 390, "height": 844})
        try:
            page.add_init_script(
                "if (!localStorage.getItem('desk-layout')) localStorage.setItem('desk-layout', "
                + json.dumps(json.dumps({
                    "cols": [["clock", "status", "next"], ["calendar", "tasks", "capture"]],
                    "ratio": "balanced", "font": "m", "hidden": [], "heights": {},
                }))
                + ")"
            )
            page.goto(f"http://127.0.0.1:{port}/desk?lang=en")
            expect(page.locator("#desk-refresh")).to_be_enabled()

            def visible_cols():
                return page.evaluate(
                    """() => { const v = JSON.parse(localStorage.getItem('desk-layout'));
                      return v.cols.map(c => c.filter(n => !v.hidden.includes(n))); }"""
                )

            page.locator("#layout-open").click()
            page.locator('[data-preview-widget="next"] .layout-tile-title').click()
            down = page.locator('[data-key="next-down"]')
            expect(down).to_be_enabled()
            down.click()
            self.assertEqual(visible_cols(), [["clock", "status"], ["next", "calendar", "tasks", "capture"]])
            page.locator('[data-preview-widget="next"] .layout-tile-title').click()
            page.locator('[data-key="next-up"]').click()
            self.assertEqual(visible_cols(), [["clock", "status", "next"], ["calendar", "tasks", "capture"]])
            page.locator('[data-preview-widget="clock"] .layout-tile-title').click()
            expect(page.locator('[data-key="clock-up"]')).to_be_disabled()
        finally:
            page.close()

    def check_spanning_widget_fills_bottom(self, browser, port):
        """#1829: a widget spanning two columns must not leave empty space below the tracks."""
        from playwright.sync_api import expect

        url = f"http://127.0.0.1:{port}/desk?lang=en"
        layouts = (
            [["clock", "status", "next", "review"], ["calendar", "capture"], ["tasks"]],
            [["clock", "status", "next", "review"], ["capture", "calendar"], ["tasks"]],
            [["clock", "status", "next", "review", "capture"], ["calendar"], ["tasks"]],
        )
        for cols in layouts:
            with self.subTest(cols=cols):
                page = browser.new_page(viewport={"width": 1920, "height": 920})
                try:
                    page.add_init_script(
                        "localStorage.setItem('desk-layout', "
                        + json.dumps(json.dumps({
                            "cols": cols, "ratio": "balanced", "font": "m", "hidden": [],
                            "heights": {}, "spans": {"capture": 2},
                            "heightGrowth": {"review": "fill"},
                        }))
                        + ")"
                    )
                    page.goto(url)
                    expect(page.locator("#desk-refresh")).to_be_enabled()
                    page.wait_for_timeout(800)
                    result = page.evaluate(
                        """() => {
                          const box = document.getElementById('cols').getBoundingClientRect();
                          const zones = [...document.querySelectorAll('#cols [id$="-zone"]')]
                            .map(zone => zone.getBoundingClientRect()).filter(r => r.height);
                          const lefts = [...new Set(zones.map(r => Math.round(r.left)))];
                          const bottoms = lefts.map(left => Math.max(...zones
                            .filter(r => r.left <= left + 1 && r.right > left + 1)
                            .map(r => r.bottom - box.top)));
                          return {height: box.height, bottoms};
                        }"""
                    )
                    for bottom in result["bottoms"]:
                        self.assertLessEqual(bottom, result["height"] + 2)
                    self.assertGreaterEqual(
                        min(result["bottoms"]), result["height"] - 24, result
                    )
                finally:
                    page.close()

    def check_always_fold(self, browser, port):
        from playwright.sync_api import expect

        page = browser.new_page(viewport={"width": 1366, "height": 900})

        def gap(page, upper, lower):
            top = page.locator(f"#{upper}-zone").bounding_box()
            bottom = page.locator(f"#{lower}-zone").bounding_box()
            return bottom["y"] - top["y"] - top["height"]

        try:
            page.goto(f"http://127.0.0.1:{port}/desk?lang=en")
            expect(page.locator("#desk-refresh")).to_be_enabled()
            page.locator("#layout-open").click()
            page.locator('[data-preview-widget="status"] .layout-tile-title').click()
            page.locator('[data-key="status-always-fold"]').check()
            page.locator('[data-key="share"]').click()
            shared = page.url
            page.locator("#layout-close").click()
            status = page.locator("#status-zone")
            expect(status).to_have_attribute("data-folded", "")
            self.assertAlmostEqual(gap(page, "clock", "status"), 8, delta=1)
            self.assertAlmostEqual(gap(page, "status", "next"), 8, delta=1)
            status.evaluate("""el => {
                el.style.zoom = 1.45;
                el.style.setProperty('--widget-zoom', '1.45');
            }""")
            self.assertAlmostEqual(gap(page, "status", "next"), 8, delta=1)
            opener = status.get_by_role("button", name="Expand Status")
            opener.press("Enter")
            expect(page.locator("#desk-expanded-content #status-zone")).to_be_visible()
            page.locator("#desk-expanded-close").press("Enter")
            expect(opener).to_be_focused()
            page.reload()
            expect(page.locator("#desk-refresh")).to_be_enabled()
            expect(status).to_have_attribute("data-folded", "")
            phone = browser.new_page(viewport={"width": 390, "height": 844}, has_touch=True)
            try:
                phone.goto(shared)
                expect(phone.locator("#status-zone")).to_have_attribute("data-folded", "")
                self.assertAlmostEqual(gap(phone, "status", "next"), 12, delta=1)
            finally:
                phone.close()
            page.locator("#layout-open").click()
            page.locator('[data-preview-widget="status"] .layout-tile-title').click()
            expect(page.locator("#desk-widget-inspector h3")).to_have_text("Editing Status")
            page.locator('[data-key="status-always-fold"]').uncheck()
            page.locator("#layout-close").click()
            expect(status).not_to_have_attribute("data-folded", "")
        finally:
            page.close()

    def check_anchored_stacks(self, browser, port):
        from playwright.sync_api import expect

        url = f"http://127.0.0.1:{port}/desk?lang=en"
        page = browser.new_page(viewport={"width": 1366, "height": 960})
        try:
            page.add_init_script(
                """if (!localStorage.getItem('desk-layout')) localStorage.setItem('desk-layout', JSON.stringify({
                  cols: [['clock', 'status', 'next', 'calendar', 'search'], ['tasks', 'capture']],
                  ratio: 'balanced', font: 'm', hidden: [], heights: {search: 350, calendar: 280},
                  heightGrowth: {next: 'fill'}
                }))"""
            )
            page.goto(url)
            expect(page.locator("#desk-refresh")).to_be_enabled()
            page.locator("#layout-open").click()
            for name, position in (("clock", "top"), ("status", "bottom")):
                page.locator(
                    f'[data-preview-widget="{name}"] .layout-tile-title'
                ).click()
                page.locator(f'[data-key="{name}-stack-position"]').select_option(
                    position
                )
            page.locator('[data-preview-widget="calendar"] .layout-tile-title').click()
            page.locator('[data-key="calendar-height-growth"]').select_option("fill")
            expect(page.locator('[data-key="calendar-height"]')).to_have_value("")
            page.locator('[data-preview-widget="search"] .layout-tile-title').click()
            page.locator('[data-key="search-collapse-to-fit"]').check()
            page.locator("#layout-close").click()
            top = page.locator("#col-0 .desk-stack-top")
            bottom = page.locator("#col-0 .desk-stack-bottom")
            middle = page.locator("#col-0 .desk-stack-middle")
            expect(top.locator("#clock-zone")).to_be_visible()
            expect(bottom.locator("#status-zone")).to_be_visible()
            self.assertTrue(
                middle.evaluate(
                    """el => {
                        const first = el.querySelector('#calendar-zone');
                        const second = el.querySelector('#next-zone');
                        return first.clientHeight > 168 && second.clientHeight > 48;
                    }"""
                )
            )
            page.set_viewport_size({"width": 1366, "height": 570})
            search = page.locator("#search-zone")
            expect(search).to_have_attribute("data-auto-folded", "")
            self.assertIsNone(
                page.evaluate("localStorage.getItem('desk-folded-widgets')")
            )
            search.get_by_role("button", name="Expand Item search").click()
            expect(search).not_to_have_attribute("data-folded", "")
            anchors = [node.bounding_box()["y"] for node in (top, bottom)]
            middle.evaluate("el => { el.scrollTop = el.scrollHeight; }")
            self.assertGreater(middle.evaluate("el => el.scrollTop"), 0)
            self.assertEqual(
                anchors, [node.bounding_box()["y"] for node in (top, bottom)]
            )
            page.set_viewport_size({"width": 1366, "height": 270})
            left = page.locator("#col-0")
            left.evaluate("el => { el.scrollTop = el.scrollHeight; }")
            self.assertGreater(left.evaluate("el => el.scrollTop"), 0)
            expect(bottom).to_be_in_viewport()
            page.reload()
            expect(search).to_have_attribute("data-auto-folded", "")
            page.set_viewport_size({"width": 1024, "height": 960})
            expect(search).not_to_have_attribute("data-folded", "")
            self.assertAlmostEqual(
                bottom.bounding_box()["y"] + bottom.bounding_box()["height"],
                page.locator("#cols").bounding_box()["y"]
                + page.locator("#cols").bounding_box()["height"],
                delta=5,
            )
            page.locator("#layout-open").click()
            page.locator('[data-key="share"]').click()
            link = page.url
            phone = browser.new_page(
                viewport={"width": 390, "height": 844}, has_touch=True
            )
            try:
                phone.goto(link)
                expect(phone.locator("#desk-refresh")).to_be_enabled()
                expect(phone.locator("#cols .desk-stack")).to_have_count(0)
                expect(phone.locator("#search-zone")).not_to_have_attribute(
                    "data-folded", ""
                )
                phone.set_viewport_size({"width": 1100, "height": 960})
                expect(
                    phone.locator("#col-0 .desk-stack-bottom #status-zone")
                ).to_be_visible()
            finally:
                phone.close()
        finally:
            page.close()

    def check_responsive_presets(self, browser, port, configure_time):
        from playwright.sync_api import expect

        url = f"http://127.0.0.1:{port}/desk?lang=en"
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        try:
            page.route("**/api/config", configure_time)
            for width, height in ((1440, 900), (1366, 768)):
                page.set_viewport_size({"width": width, "height": height})
                for preset in (
                    "standard",
                    "clock",
                    "tasks",
                    "calendar",
                    "workday",
                    "overview",
                    "triage",
                    "notes",
                    "focus",
                    "daily",
                    "life-dashboard",
                    "balance",
                    "analytics",
                    "ambient",
                ):
                    with self.subTest(preset=preset, viewport=(width, height)):
                        page.goto(f"{url}&preset={preset}")
                        expect(page.locator("#desk-refresh")).to_be_enabled()
                        page.wait_for_function(
                            """() => {
                                const board = document.getElementById('cols');
                                return board.scrollWidth <= board.clientWidth + 1
                                  && board.scrollHeight <= board.clientHeight + 1
                                  && [...board.querySelectorAll('.col:not([hidden])')].every(
                                      column => column.scrollHeight <= column.clientHeight + 1);
                            }""",
                            timeout=3000,
                        )
                        capture = page.locator("#capture-zone")
                        if capture.is_visible():
                            expect(capture.locator("#capture-text")).to_be_in_viewport()

            page.set_viewport_size({"width": 1280, "height": 600})
            page.evaluate(
                """() => localStorage.setItem('desk-layout', JSON.stringify({
                  cols: [['calendar', 'clock', 'status'], ['tasks', 'next', 'capture']],
                  ratio: 'balanced', font: 'm',
                  heights: {calendar: 800, tasks: 800, next: 180},
                  autoHeight: false,
                  hidden: ['status', 'capture']
                }))"""
            )
            page.goto(url)
            expect(page.locator("#desk-refresh")).to_be_enabled()
            left, right = (page.locator(f"#col-{i}") for i in range(2))
            left.focus()
            left.press("End")
            page.wait_for_function("document.querySelector('#col-0').scrollTop > 0")
            self.assertEqual(right.evaluate("el => el.scrollTop"), 0)
            right.evaluate("el => { el.scrollTop = el.scrollHeight; }")
            next_event = page.locator("#next-zone")
            expect(next_event).to_be_in_viewport()
            self.assertTrue(
                next_event.evaluate(
                    """el => getComputedStyle(el).backgroundImage.includes('gradient')
                       && el.querySelector('#next-event').offsetHeight >= el.clientHeight"""
                )
            )
            collapse = next_event.get_by_role("button", name="Collapse Next event")
            collapse.press("Enter")
            opener = next_event.get_by_role("button", name="Expand Next event")
            expect(opener).to_be_focused()
            opener.press("Enter")
            expect(next_event).to_be_focused()
            expect(collapse).to_be_visible()
        finally:
            page.close()

        for width, height, mode in (
            (390, 844, "mobile"),
            (834, 1194, "mobile"),
            (1024, 768, "desktop"),
        ):
            with self.subTest(touch=(width, height)):
                touch = browser.new_page(
                    viewport={"width": width, "height": height},
                    has_touch=True,
                    color_scheme="dark",
                )
                try:
                    touch.goto(f"{url}&preset=standard")
                    expect(touch.locator("body")).to_have_attribute(
                        "data-desk-mode", mode
                    )
                    expect(touch.locator("#desk-refresh")).to_be_enabled()
                    capture = touch.locator("#capture-zone")
                    expect(capture.locator("#capture-text")).to_be_visible()
                    self.assertGreaterEqual(
                        capture.locator("#capture-text").bounding_box()["height"], 44
                    )
                    self.assertEqual(
                        touch.locator("#col-0").evaluate(
                            "el => getComputedStyle(el).display"
                        ),
                        "contents" if mode == "mobile" else "flex",
                    )
                finally:
                    touch.close()

    def check_independent_widget_copies(self, browser, port, noon):
        from playwright.sync_api import expect

        clock = "calendar~000000000001"
        timeline = "calendar~000000000002"
        habits = "habits~000000000001"
        summary = "summary~000000000001"
        settings = {
            "cols": [
                ["clock", "status", "next", "calendar", clock, timeline],
                ["tasks", "capture", "habits", habits],
                ["summary", summary, "balance"],
            ],
            "ratio": "balanced",
            "font": "m",
            "hidden": ["clock", "status", "next", "tasks", "capture"],
            "heights": {},
            "habitWeeks": 4,
            "summaryView": "rings",
            "copyViews": {
                clock: {"calendarView": "clock", "calendarSeries": "recorded"},
                timeline: {"calendarView": "timeline", "calendarHours": "afternoon"},
                habits: {"habitWeeks": 12},
                summary: {"summaryView": "numbers"},
            },
        }
        page = browser.new_page(viewport={"width": 1560, "height": 1000})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        url = f"http://127.0.0.1:{port}/desk?lang=en"
        try:
            page.route("**/api/config", noon)
            page.goto(url)
            page.evaluate(
                """settings => localStorage.setItem('desk-layout', JSON.stringify(settings))""",
                settings,
            )
            page.reload()

            def widget(name):
                return page.locator(f'[id="{name}-zone"]')

            def verify_copies():
                expect(widget(clock).locator(".day-graph-clock")).to_have_count(1)
                expect(widget(clock).locator(".day-planned")).to_have_count(0)
                expect(widget(timeline).locator(".day-graph-linear")).to_have_count(1)
                expect(widget(timeline).locator("[data-from='720']")).to_have_count(1)
                expect(widget("calendar").locator(".day-graph-clock")).to_have_count(0)
                expect(
                    widget("habits").locator("[data-habit-day][data-date]")
                ).to_have_count(28)
                expect(
                    widget(habits).locator("[data-habit-day][data-date]")
                ).to_have_count(84)
                expect(widget("summary").locator('[data-view="rings"]')).to_have_count(
                    2
                )
                expect(widget(summary).locator('[data-view="numbers"]')).to_have_count(
                    2
                )

            verify_copies()
            balance = widget("balance").locator(".desk-balance-row").last
            expect(balance.locator('[data-state="working"]')).to_have_attribute(
                "title", "working 1:30"
            )
            expect(balance.locator('[data-state="away"]')).to_have_attribute(
                "title", "away 0:30"
            )
            expect(balance.locator(".unrecorded")).to_have_attribute(
                "title", "Unrecorded 10:00"
            )
            original = (
                widget("calendar")
                .get_by_role("button", name="Show details:", exact=False)
                .first
            )
            original.focus()
            stable = original.evaluate(
                """async el => {
                    for (let i = 0; i < 8; i++) await new Promise(requestAnimationFrame);
                    return el.isConnected && document.activeElement === el;
                }"""
            )
            self.assertTrue(stable)
            page.locator("#layout-open").click()
            expect(page.locator("#layout-dialog")).to_be_visible()
            self.assertEqual(errors, [])
            self.assertEqual(page.locator('[data-key="jump-save"]').count(), 1, errors)
            page.locator('[data-key="jump-save"]').click()
            with page.expect_download() as download:
                page.locator('[data-key="export-json"]').click()
            payload = download.value.path().read_bytes()
            self.assertEqual(json.loads(payload)["copyViews"], settings["copyViews"])
            page.locator('[data-key="share"]').click()
            page.goto(page.url)
            verify_copies()
            page.goto(url + "&preset=standard")
            expect(page.locator("#desk-refresh")).to_be_enabled()
            expect(widget(timeline)).to_have_count(0)
            page.locator("#layout-open").click()
            page.locator('[data-key="jump-save"]').click()
            page.locator("#desk-layout-file").set_input_files(
                {"name": "desk.json", "mimeType": "application/json", "buffer": payload}
            )
            page.locator('[data-key="apply-json"]').click()
            page.locator("#layout-close").click()
            verify_copies()
        finally:
            page.close()

    def check_mobile_scroll_boundary(self, browser, port):
        page = browser.new_page(
            viewport={"width": 390, "height": 844}, has_touch=True
        )
        try:
            page.goto(f"http://127.0.0.1:{port}/desk")
            page.wait_for_function(
                "document.body.dataset.deskMode === 'mobile'"
            )
            page.wait_for_function(
                "() => document.querySelector('#cols .col')"
            )
            page.evaluate(
                """() => {
                    const col = document.querySelector("#cols .col");
                    const filler = document.createElement("div");
                    filler.style.blockSize = "1400px";
                    col.append(filler);
                    col.scrollTop = col.scrollHeight;
                }"""
            )
            page.set_viewport_size({"width": 390, "height": 700})
            page.wait_for_function(
                """() => {
                    const col = document.querySelector("#cols .col");
                    return col.scrollHeight - col.clientHeight - col.scrollTop <= 1;
                }"""
            )
            page.evaluate(
                'document.querySelector("#cols .col").scrollTop = 0'
            )
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(100)
            self.assertEqual(
                page.locator("#cols .col").first.evaluate("el => el.scrollTop"), 0
            )
        finally:
            page.close()

    def check_shared_refresh_requests(self, browser, port, noon, source, day):
        from playwright.sync_api import expect

        page = browser.new_page(viewport={"width": 1440, "height": 900})
        original = source.read_bytes()
        short, long = "deadlines~000000000001", "deadlines~000000000002"
        settings = {
            "cols": [
                ["clock", "status", "next", "calendar", "tasks", "capture", "summary"],
                ["attention", "messages", "inbox"],
                ["deadlines", short, long],
            ],
            "ratio": "balanced",
            "font": "m",
            "hidden": ["clock", "status", "next", "capture"],
            "heights": {},
            "deadlineHorizon": 7,
            "deadlineCopies": {short: 7, long: 90},
        }
        try:
            page.clock.install()
            page.add_init_script(
                "localStorage.setItem('desk-refresh-interval', '15000');"
                "localStorage.setItem('desk-layout', "
                + json.dumps(json.dumps(settings))
                + ")"
            )
            requests = Counter()
            fail_short = False

            def count_request(route):
                query = parse_qs(urlsplit(route.request.url).query)
                key = (query.get("person", [""])[0], query.get("horizon", [""])[0])
                requests[key] += 1
                if fail_short and key == ("", "7"):
                    route.fulfill(status=503, json={"detail": "Temporary outage"})
                else:
                    route.continue_()

            def feedback(name):
                return page.locator(f'[id="{name}-zone"] [data-panel-feedback]')

            page.route("**/api/config", noon)
            page.route("**/api/command-center?*", count_request)
            page.goto(f"http://127.0.0.1:{port}/desk?lang=en")
            refresh = page.locator("#desk-refresh")
            for name in (
                "tasks",
                "summary",
                "inbox",
                "messages",
                "deadlines",
                short,
                long,
            ):
                expect(feedback(name)).to_contain_text("Last updated")
            expected = {("", ""): 1, ("self", ""): 1, ("", "7"): 1, ("", "90"): 1}
            self.assertEqual(requests, expected)

            requests.clear()
            fail_short = True
            page.clock.fast_forward(15_000)
            expect(feedback(short)).to_have_attribute("data-failed", "")
            expect(feedback("deadlines")).to_have_attribute("data-failed", "")
            expect(refresh).not_to_have_attribute("aria-busy", "true")
            expect(feedback(long)).not_to_have_attribute("data-failed", "")
            expect(page.locator(f'[id="{short}"]')).to_contain_text("Today milestone")
            self.assertEqual(requests, expected)

            requests.clear()
            fail_short = False
            page.locator(f'[id="{short}-zone"] .desk-panel-refresh button').click()
            expect(feedback(short)).not_to_have_attribute("data-failed", "")
            expect(feedback("deadlines")).to_have_attribute("data-failed", "")
            self.assertEqual(requests, {("", "7"): 1})

            requests.clear()
            refresh.click()
            expect(feedback("deadlines")).not_to_have_attribute("data-failed", "")
            expect(refresh).not_to_have_attribute("aria-busy", "true")
            self.assertEqual(requests, expected)

            requests.clear()
            with source.open("a", encoding="utf-8") as handle:
                handle.write(f'[ ] D "External deadline" due:{day}\n')
            page.clock.fast_forward(15_000)
            for name in ("deadlines", short, long):
                expect(page.locator(f'[id="{name}"]')).to_contain_text("External deadline")
            expect(refresh).not_to_have_attribute("aria-busy", "true")
            self.assertEqual(requests, expected)
        finally:
            page.close()
            if source.read_bytes() != original:
                source.write_bytes(original)

    def check_record_widgets(self, browser, port, noon, source, day):
        from playwright.sync_api import expect

        tomorrow = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
        too_far = (date.fromisoformat(day) + timedelta(days=7)).isoformat()
        previous = (date.fromisoformat(day) - timedelta(days=1)).isoformat()
        original = source.read_bytes()
        records = {
            "doingtasks": "Queue in progress",
            "deferredtasks": "Queue deferred",
            "pendingtasks": "Queue pending",
            "blockedtasks": "Queue blocked",
            "unscheduledtasks": "Queue unscheduled",
            "undatedtasks": "Queue no deadline",
            "scheduledtasks": "Queue scheduled",
            "donetasks": "Queue finished today",
            "reminders": "Queue reminder",
            "recentnotes": "Queue latest note",
            "notelinks": "Queue link note",
            "recentjournals": "Queue diary",
        }
        settings = {
            "cols": [
                ["clock", "status", "next", "calendar", "tasks", "capture"],
                list(records),
            ],
            "hidden": ["clock", "status", "next", "calendar", "tasks", "capture"],
            "ratio": "balanced",
            "font": "m",
        }
        page = browser.new_page(
            viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
        )
        url = f"http://127.0.0.1:{port}/desk?lang=en"
        calls = Counter()

        def count_request(route):
            request = urlsplit(route.request.url)
            calls[(request.path, request.query)] += 1
            route.continue_()

        try:
            source.write_bytes(
                (
                    '[/] T "Queue in progress" area:queue-area\n'
                    '[>] T "Queue deferred"\n'
                    '[?] T "Queue pending"\n'
                    '[ ] T "Queue prerequisite" id:queue-prerequisite\n'
                    '[ ] T "Queue blocked" depends_on:queue-prerequisite\n'
                    f'[ ] T "Queue unscheduled" due:{tomorrow}\n'
                    '[ ] T "Queue no deadline"\n'
                    f'[ ] T "Queue scheduled" do:{tomorrow}T10:00\n'
                    f'[ ] T "Queue beyond window" do:{too_far}T10:00\n'
                    f'[x] T "Queue finished today" done:{day}T08:00\n'
                    f'[x] T "Queue finished yesterday" done:{previous}T08:00\n'
                    f'[ ] R "Queue reminder" on:{tomorrow} at:14:00\n'
                    f'[-] R "Queue cancelled reminder" at:{tomorrow}T15:00\n'
                    f'[N] N "Queue latest note" updated:{day}T10:00\n'
                    f'[N] N "Queue link note" created:{previous} url:https://example.com/desk\n'
                    '[N] N "Queue unsafe link" url:javascript:alert(1)\n'
                    f'[N] J "Queue diary" on:{day}\n'
                    + "".join(
                        f'[ ] T "Queue excess {number}" do:{too_far}\n'
                        for number in range(35)
                    )
                ).encode()
            )
            page.route("**/api/config", noon)
            page.route(
                "**/api/areas",
                lambda route: route.fulfill(json={"areas": [{"name": "queue-area"}]}),
            )
            page.goto(url)
            expect(page.locator("#desk-refresh")).to_be_enabled()
            for name in records:
                expect(page.locator(f"#{name}-zone")).to_be_hidden()
            page.locator("#layout-open").tap()
            page.locator('[data-key="add-widget"]').tap()
            page.locator("#layout-widget-query").fill("In-progress tasks")
            page.locator('[data-key="pick-doingtasks"]').tap()
            page.locator("#layout-close").tap()
            expect(page.locator("#doingtasks")).to_contain_text("Queue in progress")
            page.reload()
            expect(page.locator("#doingtasks")).to_contain_text("Queue in progress")

            page.route("**/api/items?*", count_request)
            page.route("**/api/agenda?*", count_request)
            page.goto(url + "&layout=" + quote(json.dumps({"v": 1, **settings})))
            expect(page.locator("#desk-refresh")).to_be_enabled()
            for name, title in records.items():
                expect(page.locator(f"#{name}")).to_contain_text(title)
            self.assertEqual(calls[("/api/items", "type=T")], 1)
            self.assertEqual(calls[("/api/items", "type=N,ordinary-notes")], 1)
            week_end = (date.fromisoformat(day) + timedelta(days=6)).isoformat()
            self.assertEqual(calls[("/api/agenda", f"from={day}&to={week_end}")], 1)
            expect(page.locator("#scheduledtasks")).not_to_contain_text(
                "Queue beyond window"
            )
            expect(page.locator("#donetasks")).not_to_contain_text("finished yesterday")
            expect(page.locator("#reminders")).to_contain_text("14:00")
            expect(page.locator("#reminders")).not_to_contain_text("cancelled reminder")
            expect(page.locator("#notelinks")).not_to_contain_text("unsafe link")
            expect(page.locator("#doingtasks .task button")).to_have_count(0)
            expect(page.locator("#undatedtasks .task")).to_have_count(30)
            expect(page.locator("#count-undatedtasks")).to_contain_text("30 / ")

            page.locator("#notelinks .task [role=button]").tap()
            expect(page.locator("#detail-heading")).to_have_text("Queue link note")
            expect(page.locator("#detail-content a")).to_have_attribute(
                "href", "https://example.com/desk"
            )
            page.locator("#detail-close").tap()
            page.locator("#desk-more").tap()
            page.locator("#desk-privacy").tap()
            expect(page.locator("#notelinks-zone")).to_be_hidden()
            page.locator("#desk-privacy").tap()

            scope = page.locator("#desk-scope")
            scope.select_option(label="queue-area")
            expect(page.locator("#notelinks")).to_have_text("No matching records.")
            expect(page.locator("#doingtasks")).to_contain_text("Queue in progress")
            scope.select_option(value="")
            expect(page.locator("#notelinks")).to_contain_text("Queue link note")

            source.write_bytes(original)
            page.locator("#desk-refresh").tap()
            expect(page.locator("#notelinks")).to_have_text("No matching records.")
            expect(page.locator("#count-notelinks")).to_be_hidden()
            page.goto(page.url.replace("lang=en", "lang=ja"))
            expect(page.locator("#doingtasks-heading")).to_have_text("進行中タスク")
            expect(page.locator("#notelinks")).to_have_text(
                "該当する項目はありません。"
            )
        finally:
            page.close()
            source.write_bytes(original)

    def check_deadline_horizon(self, browser, port, noon, day):
        from playwright.sync_api import expect

        url = f"http://127.0.0.1:{port}/desk?lang=en&preset=triage"
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        try:
            page.route("**/api/config", noon)
            page.goto(url)
            widget = page.locator("#deadlines-zone")
            list_body = widget.locator("#deadlines")
            timeline = list_body.locator(".desk-deadline-timeline")
            expect(list_body).to_contain_text("Today milestone")
            expect(timeline).to_have_count(0)
            expect(list_body).not_to_contain_text("Earlier milestone")

            page.locator("#layout-open").click()
            page.locator('[data-preview-widget="deadlines"] .layout-tile-title').click()
            inspector = page.locator("#desk-widget-inspector")
            view = inspector.get_by_label("Deadline view")
            horizon = inspector.get_by_label("Time horizon")
            view.select_option("timeline")
            expect(horizon).to_have_value("14")
            horizon.select_option("7")
            page.locator("#layout-close").click()

            groups = timeline.locator("section")
            date_at_seven = (date.fromisoformat(day) + timedelta(days=7)).isoformat()
            expect(groups).to_have_count(3)
            expect(groups.nth(0).locator("h3")).to_contain_text(day)
            expect(groups.nth(1).locator("h3")).to_have_text(f"{date_at_seven} · 2 due")
            expect(
                groups.nth(1).locator(".desk-deadline-track span")
            ).to_have_attribute("style", "inline-size: 100%;")
            expect(groups.nth(2)).to_have_attribute("data-overdue", "")
            expect(list_body).not_to_contain_text("Next month milestone")
            expect(list_body.locator("b")).to_have_count(0)
            list_body.get_by_role("button", name="First <b>launch</b>").press("Enter")
            expect(page.locator("#detail-heading")).to_have_text("First <b>launch</b>")
            expect(page.locator("#detail-due")).to_have_count(0)
            page.locator("#detail-close").click()

            refresh = widget.locator(".desk-panel-refresh button")
            route = "**/api/command-center?*horizon=7"
            page.route(route, lambda request: request.abort())
            refresh.click()
            expect(widget.locator("[data-panel-feedback]")).to_have_attribute(
                "data-failed", ""
            )
            expect(timeline).to_contain_text("Today milestone")
            page.unroute(route)
            refresh.click()
            expect(widget.locator("[data-panel-feedback]")).not_to_have_attribute(
                "data-failed", ""
            )

            page.locator("#layout-open").click()
            page.locator('[data-key="jump-save"]').click()
            page.locator("#layout-name").fill("Deadline review")
            page.locator('[data-key="save-profile"]').click()
            horizon.select_option("30")
            page.locator('[data-key="saved"]').select_option("Deadline review")
            expect(horizon).to_have_value("7")
            horizon.select_option("30")
            page.locator('[data-key="share"]').click()
            shared = page.url.replace("lang=en", "lang=ja")
            page.locator("#layout-close").click()
            expect(timeline).to_contain_text("Next month milestone")
        finally:
            page.close()

        phone = browser.new_page(
            viewport={"width": 320, "height": 844},
            is_mobile=True,
            has_touch=True,
            color_scheme="dark",
        )
        try:
            phone.route("**/api/config", noon)
            phone.goto(shared)
            timeline = phone.locator("#deadlines .desk-deadline-timeline")
            expect(timeline).to_contain_text("今日から30日先まで")
            expect(timeline).to_contain_text("Next month milestone")
            expect(timeline).not_to_contain_text("Beyond timeline")
            self.assertTrue(timeline.evaluate("el => el.scrollWidth <= el.clientWidth"))
            phone.locator("#desk-more").tap()
            phone.locator("#desk-privacy").tap()
            expect(timeline).to_be_hidden()
            phone.locator("#desk-privacy").tap()
            expect(timeline).to_be_visible()

            phone.locator("#layout-open").tap()
            phone.locator('[data-key="add-widget"]').tap()
            phone.locator('[data-key="widget-query"]').fill("カレンダー")
            phone.locator('[data-key="pick-calendar"]').tap()
            phone.locator("#layout-close").tap()
            phone.locator(".calendar-links summary").tap()
            phone.locator("#desk-link-deadlines").check()
            day_input = phone.locator("#desk-date")
            day_input.fill(date_at_seven)
            expect(timeline.locator("section")).to_have_count(1)
            expect(timeline).to_contain_text("First <b>launch</b>")
            missing = (date.fromisoformat(day) + timedelta(days=8)).isoformat()
            day_input.fill(missing)
            expect(timeline).to_contain_text("この日に締切はありません。")
        finally:
            phone.close()

    def check_phone(self, browser, port, noon, title):
        from playwright.sync_api import expect

        phone = browser.new_context(
            viewport={"width": 390, "height": 844},
            is_mobile=True,
            has_touch=True,
            color_scheme="dark",
        )
        try:
            page = phone.new_page()
            page.add_init_script(
                """(() => {
                    const viewport = new EventTarget();
                    let height, offset = 0, scale = 1;
                    Object.defineProperties(viewport, {
                        height: {get: () => height ?? innerHeight},
                        offsetTop: {get: () => offset},
                        scale: {get: () => scale},
                    });
                    Object.defineProperty(window, 'visualViewport', {value: viewport});
                    window.setTestVisibleViewport = (nextHeight, nextOffset = 0, nextScale = 1) => {
                        height = nextHeight;
                        offset = nextOffset;
                        scale = nextScale;
                        viewport.dispatchEvent(new Event('resize'));
                    };
                })()"""
            )
            page.route("**/api/config", noon)
            page.goto(f"http://127.0.0.1:{port}/desk?lang=ja")
            expect(page.locator("#desk-refresh")).to_be_enabled()
            shortcuts = page.locator("#desk-jump")
            expect(shortcuts).to_have_attribute("aria-label", "ウィジェットへ移動")
            canvas = page.locator("#cols")
            calendar = page.locator("#calendar-zone")
            tasks = page.locator("#tasks-zone")
            expect(page.locator("#timeline .ev").filter(has_text=title)).to_be_visible()
            expect(page.locator("#tasks .task").first).to_be_visible()
            for width in (320, 390, 430):
                with self.subTest(width=width):
                    page.set_viewport_size({"width": width, "height": 844})
                    self.assertTrue(
                        canvas.evaluate(
                            """el => el.scrollWidth === el.clientWidth
                              && el.scrollHeight > el.clientHeight
                              && ['timeline', 'tasks'].every(id => {
                                const list = document.getElementById(id);
                                return list.scrollHeight <= list.clientHeight + 1;
                              })"""
                        )
                    )
                    self.assertTrue(
                        shortcuts.evaluate(
                            """nav => {
                                const dock = nav.getBoundingClientRect();
                                const canvas = document.querySelector('#cols').getBoundingClientRect();
                                return dock.top >= canvas.bottom && dock.bottom > innerHeight - 32
                                    && dock.bottom <= innerHeight
                                    && [...nav.querySelectorAll(':is(a, button):not([hidden])')].every(link => {
                                        const rect = link.getBoundingClientRect();
                                        return rect.width >= 44 && rect.height >= 44
                                            && rect.top >= dock.top && rect.bottom <= dock.bottom;
                                    });
                            }"""
                        )
                    )

            dock_y = shortcuts.bounding_box()["y"]
            canvas.evaluate("el => { el.scrollTop = el.scrollHeight; }")
            self.assertAlmostEqual(shortcuts.bounding_box()["y"], dock_y, delta=1)
            page.locator("#desk-refresh").tap()
            feedback = page.locator("#feedback")
            expect(feedback).to_be_visible()
            status = feedback.bounding_box()
            self.assertLessEqual(status["y"] + status["height"], dock_y)

            shortcuts.locator('a[href="#tasks-zone"]').tap()
            expect(tasks).to_be_focused()
            expect(page.locator("#tasks .tt").first).to_be_in_viewport()
            first_task = page.locator("#tasks .tt").first
            task_title = first_task.inner_text()
            first_task.tap()
            expect(page.locator("#detail-heading")).to_contain_text(
                task_title.splitlines()[0]
            )
            expect(page.locator("#tasks .cb").first).to_be_disabled()
            page.locator("#detail-close").tap()

            shortcuts.locator('a[href="#calendar-zone"]').tap()
            expect(calendar).to_be_focused()
            page.locator("#mode-week").tap()
            expect(page.locator("#mode-week")).to_have_attribute("aria-pressed", "true")
            event = page.locator("#timeline .ev").filter(has_text=title)
            event.focus()
            event.tap()
            expect(page.locator("#detail-heading")).to_have_text(title)
            dialog = page.locator("#detail-dialog")
            detail_body = dialog.locator(".detail-body")
            close = page.locator("#detail-close")
            for width in (320, 390, 430):
                page.set_viewport_size({"width": width, "height": 844})
                rect = dialog.bounding_box()
                self.assertAlmostEqual(rect["x"], 0, delta=1)
                self.assertAlmostEqual(rect["width"], width, delta=1)
                self.assertAlmostEqual(rect["y"] + rect["height"], 844, delta=1)
                self.assertTrue(
                    detail_body.evaluate("el => el.scrollWidth === el.clientWidth")
                )
            page.evaluate("setTestVisibleViewport(280, 31)")
            page.wait_for_function(
                """() => Math.abs(document.querySelector('#detail-dialog')
                    .getBoundingClientRect().bottom - 311) < 1"""
            )
            expect(close).to_be_in_viewport()
            self.assertGreater(
                detail_body.evaluate(
                    "el => { el.scrollTop = el.scrollHeight; return el.scrollTop; }"
                ),
                0,
            )
            expect(close).to_be_in_viewport()
            close_rect = close.bounding_box()
            body_rect = detail_body.bounding_box()
            self.assertGreaterEqual(close_rect["height"], 44)
            self.assertGreaterEqual(
                close_rect["y"], body_rect["y"] + body_rect["height"]
            )
            self.assertAlmostEqual(close_rect["y"] + close_rect["height"], 301, delta=1)
            page.evaluate("setTestVisibleViewport(undefined)")
            close.tap()
            expect(event).to_be_focused()
            event.tap()
            self.assertEqual(detail_body.evaluate("el => el.scrollTop"), 0)
            page.keyboard.press("Escape")
            expect(dialog).to_be_hidden()

            shortcuts.locator('a[href="#capture-zone"]').tap()
            expect(page.locator("#capture-zone")).to_be_focused()
            expect(page.locator("#capture-text")).to_be_in_viewport()
            expect(page.locator("#capture-text")).to_be_disabled()

            page.locator("#layout-open").tap()
            tile = page.locator('[data-preview-widget="tasks"]')
            tile.locator(".layout-tile-title").tap()
            inspector = page.locator("#desk-widget-inspector")
            heading = inspector.locator("h3")
            expect(heading).to_be_focused()
            expect(heading).to_be_in_viewport()
            inspector.locator('[data-key="tasks-density"]').select_option("full")
            inspector.locator('[data-key="jump-preview"]').tap()
            expect(tile.locator(".layout-tile-title")).to_be_focused()
            page.locator("#layout-close").tap()

            page.locator("#desk-more").tap()
            page.locator("#desk-privacy").tap()
            expect(shortcuts).to_be_hidden()
            page.locator("#desk-privacy").tap()
            expect(shortcuts).to_be_visible()

            page.locator("#desk-more").tap()
            saved_layout = page.evaluate("localStorage.getItem('desk-layout')")
            self.assertEqual(json.loads(saved_layout)["densities"]["tasks"], "full")
            calendar_link = shortcuts.locator('a[href="#calendar-zone"]')
            for width, height in ((667, 375), (844, 390), (932, 430), (844, 260)):
                with self.subTest(landscape=(width, height)):
                    page.set_viewport_size({"width": width, "height": height})
                    expect(shortcuts).to_be_visible()
                    expect(page.locator("#desk-more")).to_be_visible()
                    expect(page.locator("#desk-privacy")).to_be_hidden()
                    self.assertAlmostEqual(
                        tasks.bounding_box()["x"], calendar.bounding_box()["x"], delta=1
                    )
                    self.assertTrue(
                        canvas.evaluate(
                            """el => el.scrollWidth === el.clientWidth
                              && el.clientHeight > innerHeight - 100
                              && ['timeline', 'tasks'].every(id => {
                                const list = document.getElementById(id);
                                return list.scrollHeight <= list.clientHeight + 1;
                              })"""
                        )
                    )
                    self.assertAlmostEqual(
                        calendar_link.bounding_box()["y"],
                        page.locator("#desk-refresh").bounding_box()["y"],
                        delta=2,
                    )

            calendar_link.tap()
            expect(calendar).to_be_focused()
            event = page.locator("#timeline .ev").filter(has_text=title)
            event.tap()
            expect(page.locator("#detail-heading")).to_contain_text(
                "Quarterly planning"
            )
            page.locator("#detail-close").tap()

            page.locator("#layout-open").tap()
            expect(page.locator("#layout-content")).to_be_visible()
            page.locator("#layout-close").tap()
            page.locator("#desk-more").tap()
            expect(page.locator("#desk-commands")).to_be_visible()
            page.locator("#desk-privacy").tap()
            expect(shortcuts).to_be_hidden()
            page.locator("#desk-privacy").tap()
            expect(shortcuts).to_be_visible()

            page.set_viewport_size({"width": 390, "height": 844})
            expect(shortcuts).to_be_visible()
            self.assertAlmostEqual(
                tasks.bounding_box()["x"], calendar.bounding_box()["x"], delta=1
            )
            self.assertEqual(
                saved_layout, page.evaluate("localStorage.getItem('desk-layout')")
            )

            page.emulate_media(color_scheme="light")
            page.goto(f"http://127.0.0.1:{port}/desk?lang=en&preset=clock")
            expect(page.locator("#desk-refresh")).to_be_enabled()
            expect(shortcuts.get_by_role("link", name="Calendar")).to_be_visible()
            expect(shortcuts.get_by_role("link", name="Quick add")).to_be_hidden()
            self.check_keyboard_viewport(page, port)
            self.check_single_scroll(page, port)
            self.check_display_modes(page, port)
            self.check_widget_navigation(page, port)
        finally:
            phone.close()

    def check_widget_navigation(self, page, port):
        from playwright.sync_api import expect

        page.set_viewport_size({"width": 320, "height": 640})
        page.goto(f"http://127.0.0.1:{port}/desk?lang=en&preset=workday")
        expect(page.locator("#desk-refresh")).to_be_enabled()
        shortcut = page.locator("#desk-jump-widgets")
        expect(shortcut).to_be_in_viewport()
        panel = page.locator("#desk-widgets-content")
        mode = page.locator("#desk-widgets-display-mode")
        search = page.locator("#search-zone")
        shortcut.tap()
        expect(panel).to_be_visible()
        expect(panel.get_by_role("button", name="Go to Commands")).to_have_count(0)
        widget_filter = panel.get_by_role("searchbox", name="Filter by widget name")
        status = panel.get_by_role("status")
        expect(
            panel.get_by_role("button", name="Go to Tasks", exact=True)
        ).to_be_visible()
        widget_filter.fill("no matching title")
        expect(status).to_have_text("No matching widgets.")
        expect(
            panel.get_by_role("button", name="Go to Tasks", exact=True)
        ).to_have_count(0)
        widget_filter.fill("")
        expect(status).to_be_empty()
        expect(
            panel.get_by_role("button", name="Go to Tasks", exact=True)
        ).to_be_visible()
        widget_filter.fill("  ＩＴＥＭ sear  ")
        expect(
            panel.get_by_role("button", name="Go to Tasks", exact=True)
        ).to_have_count(0)
        expect(widget_filter).to_be_focused()
        panel.get_by_label("Item search", exact=True).check()
        expect(search).to_have_attribute("data-folded", "")
        panel.get_by_role("button", name="Go to Item search", exact=True).tap()
        expect(page.locator("#layout-dialog")).to_be_hidden()
        expect(search).not_to_have_attribute("data-folded", "")
        expect(search).to_be_focused()
        expect(search.locator('input[name="q"]')).to_be_in_viewport()

        shortcut.tap()
        expect(widget_filter).to_have_value("")
        expect(mode).to_have_value("auto")
        widget_filter.fill("Item search")
        mode.focus()
        mode.select_option("desktop")
        expect(mode).to_be_focused()
        expect(widget_filter).to_have_value("Item search")
        expect(
            panel.get_by_role("button", name="Go to Item search", exact=True)
        ).to_be_visible()
        expect(
            panel.get_by_role("button", name="Go to Tasks", exact=True)
        ).to_have_count(0)
        expect(panel.locator("[data-desk-display-current]")).to_have_text(
            "Current display: Desktop"
        )
        page.locator("#layout-close").tap()
        expect(shortcut).to_be_hidden()
        expect(page.locator("#layout-open")).to_be_focused()
        page.locator("#layout-open").tap()
        page.locator("#theme-toggle").tap()
        expect(page.locator("#desk-display-mode")).to_have_value("desktop")
        page.locator("#desk-display-mode").select_option("auto")
        page.locator("#desk-widgets-open").tap()
        expect(mode).to_have_value("auto")
        page.keyboard.press("Escape")
        expect(shortcut).to_be_visible()

        page.set_viewport_size({"width": 1280, "height": 800})
        page.goto(f"http://127.0.0.1:{port}/desk?lang=ja&preset=workday")
        expect(page.locator("body")).to_have_attribute("data-desk-mode", "desktop")
        expect(page.locator("#desk-refresh")).to_be_enabled()
        page.locator("#layout-open").click()
        page.locator("#desk-widgets-open").click()
        panel.get_by_role("searchbox", name="ウィジェット名で絞り込む").fill(
            "アイテム検"
        )
        expect(panel.get_by_role("button", name="アイテム検索へ移動")).to_be_visible()
        expect(panel.get_by_role("button", name="タスクへ移動")).to_have_count(0)

    def check_display_modes(self, page, port):
        from playwright.sync_api import expect

        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(f"http://127.0.0.1:{port}/desk?lang=en")
        expect(page.locator("#desk-refresh")).to_be_enabled()
        body = page.locator("body")
        expect(body).to_have_attribute("data-desk-mode", "mobile")
        raw = page.evaluate("localStorage.getItem('desk-layout')")
        shortcuts = page.locator("#desk-jump")
        calendar = page.locator("#calendar-zone")
        tasks = page.locator("#tasks-zone")
        mode = page.locator("#desk-display-mode")
        widgets = page.locator("#desk-widgets-content")

        def appearance():
            page.locator("#layout-open").tap()
            page.locator("#theme-toggle").tap()

        def close_settings():
            page.locator("#layout-close").tap()

        appearance()
        expect(mode).to_have_value("auto")
        mode.select_option("desktop")
        expect(body).to_have_attribute("data-desk-mode", "desktop")
        expect(shortcuts).to_be_hidden()
        self.assertGreater(tasks.bounding_box()["x"], calendar.bounding_box()["x"])
        self.assertTrue(
            page.evaluate("document.documentElement.scrollWidth === innerWidth")
        )
        close_settings()
        page.reload()
        expect(page.locator("#desk-refresh")).to_be_enabled()
        expect(body).to_have_attribute("data-desk-mode", "desktop")

        appearance()
        page.locator("#desk-widgets-open").tap()
        expanded_height = tasks.bounding_box()["height"]
        widgets.get_by_label("Tasks", exact=True).check()
        expect(tasks).to_have_attribute("data-folded", "")
        self.assertLess(tasks.bounding_box()["height"], expanded_height)
        expect(tasks.locator("#tasks")).to_be_hidden()

        page.locator("#theme-toggle").tap()
        mode.select_option("mobile")
        expect(body).to_have_attribute("data-desk-mode", "mobile")
        expect(tasks).not_to_have_attribute("data-folded", "")
        page.locator("#desk-widgets-open").tap()
        widgets.get_by_label("Calendar", exact=True).check()
        close_settings()
        page.set_viewport_size({"width": 1280, "height": 840})
        page.reload()
        expect(page.locator("#desk-refresh")).to_be_enabled()
        expect(body).to_have_attribute("data-desk-mode", "mobile")
        expect(shortcuts).to_be_visible()
        expect(calendar).to_have_attribute("data-folded", "")
        self.assertAlmostEqual(
            tasks.bounding_box()["x"], calendar.bounding_box()["x"], delta=1
        )
        self.assertTrue(
            page.locator("#cols").evaluate("el => el.scrollWidth === el.clientWidth")
        )
        calendar.get_by_role("button", name="Expand Calendar").tap()
        expect(calendar).not_to_have_attribute("data-folded", "")
        expect(calendar).to_be_focused()
        expect(calendar.locator("#timeline")).to_be_visible()

        appearance()
        mode.select_option("auto")
        close_settings()
        expect(body).to_have_attribute("data-desk-mode", "desktop")
        expect(tasks).to_have_attribute("data-folded", "")
        expect(calendar).not_to_have_attribute("data-folded", "")
        page.set_viewport_size({"width": 320, "height": 640})
        expect(body).to_have_attribute("data-desk-mode", "mobile")
        expect(tasks).not_to_have_attribute("data-folded", "")
        self.assertEqual(raw, page.evaluate("localStorage.getItem('desk-layout')"))
        viewport = page.locator("#cols").bounding_box()
        self.assertGreater(
            viewport["height"],
            480,
            page.evaluate("""() => Object.fromEntries(
                ['#desk', '.toolbar', '#desk-more-controls', '#cols', '#desk-jump']
                    .map(selector => [selector, document.querySelector(selector)
                        .getBoundingClientRect().toJSON()])
            )"""),
        )
        self.assertLessEqual(
            viewport["y"] + viewport["height"], shortcuts.bounding_box()["y"]
        )

    def check_single_scroll(self, page, port):
        from playwright.sync_api import expect

        # A saved two-column layout with short fixed tiles used to require scrolling
        # individual result lists, even when the dashboard itself was stacked.
        page.evaluate(
            """() => {
                const saved = JSON.parse(localStorage.getItem('desk-layout'));
                saved.autoHeight = false;
                saved.heights = {calendar: 150, tasks: 160};
                saved.densities = {status: 'summary'};
                localStorage.setItem('desk-layout', JSON.stringify(saved));
            }"""
        )
        raw = page.evaluate("localStorage.getItem('desk-layout')")
        canvas = page.locator("#cols")
        shortcuts = page.locator("#desk-jump")
        tasks = page.locator("#tasks")
        calendar = page.locator("#timeline")

        for width, height in ((390, 844), (900, 640)):
            with self.subTest(single_scroll=(width, height)):
                page.set_viewport_size({"width": width, "height": height})
                page.goto(f"http://127.0.0.1:{port}/desk?lang=en")
                expect(page.locator("#desk-refresh")).to_be_enabled()
                expect(canvas).to_have_attribute("data-fixed-heights", "")
                expect(page.locator("#status-zone")).to_have_attribute(
                    "data-widget-display", "summary"
                )
                expect(tasks.locator(".task").last).to_be_visible()
                for result in (calendar, tasks):
                    self.assertTrue(
                        result.evaluate(
                            """el => el.scrollHeight <= el.clientHeight + 1
                              && getComputedStyle(el).overflowY === 'visible'"""
                        )
                    )
                self.assertTrue(
                    canvas.evaluate("el => el.scrollWidth === el.clientWidth")
                )
                self.assertAlmostEqual(
                    page.locator("#calendar-zone").bounding_box()["x"],
                    page.locator("#tasks-zone").bounding_box()["x"],
                    delta=1,
                )
                self.assertEqual(
                    raw, page.evaluate("localStorage.getItem('desk-layout')")
                )

                shortcuts.locator('a[href="#tasks-zone"]').tap()
                expect(page.locator("#tasks-zone")).to_be_focused()
                # Leave room to swipe down even if the shortcut could reach the
                # end already. Start the gesture over a task, not empty canvas.
                canvas.evaluate(
                    """el => {
                        const task = el.querySelector('#tasks .task').getBoundingClientRect();
                        el.scrollTop += task.top - el.getBoundingClientRect().top - 180;
                    }"""
                )
                start = tasks.locator(".tt").first.bounding_box()
                begin = canvas.evaluate("el => el.scrollTop")
                touch = page.context.new_cdp_session(page)
                x = start["x"] + 20
                y = start["y"] + start["height"] / 2
                for step in range(7):
                    touch.send(
                        "Input.dispatchTouchEvent",
                        {
                            "type": "touchStart" if step == 0 else "touchMove",
                            "touchPoints": [{"x": x, "y": y - 20 * step}],
                        },
                    )
                touch.send(
                    "Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}
                )
                touch.detach()
                page.wait_for_function(
                    "top => document.getElementById('cols').scrollTop > top + 20",
                    arg=begin,
                    timeout=3000,
                )
                self.assertEqual(tasks.evaluate("el => el.scrollTop"), 0)
                canvas.evaluate("el => { el.scrollTop = el.scrollHeight; }")
                expect(page.locator("#capture-form")).to_be_in_viewport()

        page.locator("#desk-more").tap()
        page.locator("#desk-expand").select_option("tasks")
        expanded = page.locator("#desk-expanded-content")
        expect(expanded).to_be_visible()
        self.assertTrue(
            expanded.evaluate(
                """el => el.scrollHeight > el.clientHeight
                    && el.querySelector('#tasks').scrollHeight <= el.querySelector('#tasks').clientHeight + 1"""
            )
        )
        page.locator("#desk-expanded-close").tap()

    def check_keyboard_viewport(self, page, port):
        from playwright.sync_api import expect

        page.goto(f"http://127.0.0.1:{port}/desk?lang=en&preset=workday")
        expect(page.locator("#desk-refresh")).to_be_enabled()
        field = page.locator('#search-form input[name="q"]')
        shortcuts = page.locator("#desk-jump")
        body = page.locator("body")
        expect(field).to_have_attribute("enterkeyhint", "search")
        expect(page.locator("#capture-text")).to_have_attribute("enterkeyhint", "done")
        field.tap()

        page.evaluate("setTestVisibleViewport(290, 23, 1.5)")
        expect(shortcuts).to_be_visible()
        page.evaluate("setTestVisibleViewport(290, 23)")
        expect(shortcuts).to_be_hidden()
        expect(page.locator("#desk-refresh")).to_be_hidden()
        desk = page.locator("#desk").bounding_box()
        self.assertAlmostEqual(desk["y"], 23, delta=1)
        self.assertAlmostEqual(desk["height"], 290, delta=1)
        expect(field).to_be_focused()
        bounds = field.bounding_box()
        self.assertGreaterEqual(bounds["y"], 23)
        self.assertLessEqual(bounds["y"] + bounds["height"], 313)
        field.fill("Desk sample 29")
        field.press("Enter")
        expect(page.locator("#search")).to_contain_text("Desk sample 29")
        page.evaluate("setTestVisibleViewport(undefined)")
        expect(shortcuts).to_be_visible()
        expect(field).to_have_value("Desk sample 29")

        for width, height, visible in ((390, 844, 245), (844, 390, 175)):
            with self.subTest(keyboard=(width, height)):
                page.set_viewport_size({"width": width, "height": height})
                page.locator("#desk-more").tap()
                page.locator("#desk-commands").tap()
                command = page.locator("#desk-command-input")
                expect(command).to_be_focused()
                expect(command).to_have_attribute("enterkeyhint", "go")
                expect(command).to_have_attribute("autocapitalize", "none")
                command.fill("/search Desk sample")
                page.evaluate("(h) => setTestVisibleViewport(h, 12)", visible)
                expect(body).to_have_attribute("data-desk-keyboard", "")
                dialog = page.locator("#desk-command-dialog").bounding_box()
                self.assertGreaterEqual(dialog["y"], 11)
                self.assertLessEqual(dialog["y"] + dialog["height"], 13 + visible)
                bounds = command.bounding_box()
                self.assertGreaterEqual(bounds["y"], 12)
                self.assertLessEqual(bounds["y"] + bounds["height"], 12 + visible)
                expect(command).to_have_value("/search Desk sample")
                page.locator("#desk-command-close").tap()
                page.evaluate("setTestVisibleViewport(undefined)")
                expect(shortcuts).to_be_visible()

    def check_preview_gestures(self, browser, port):
        from playwright.sync_api import expect

        context = browser.new_context(
            viewport={"width": 1100, "height": 900},
            has_touch=True,
        )
        try:
            page = context.new_page()
            touch = context.new_cdp_session(page)
            page.goto(f"http://127.0.0.1:{port}/desk?lang=en")
            expect(page.locator("#desk-refresh")).to_be_enabled()
            page.locator("#layout-open").tap()
            editor = page.locator("#layout-content")

            def tile(name):
                return editor.locator(f'[data-preview-widget="{name}"]')

            def start(control):
                control.scroll_into_view_if_needed()
                bounds = control.bounding_box()
                return bounds["x"] + bounds["width"] / 2, bounds["y"] + bounds[
                    "height"
                ] / 2

            def gesture(points, *, cancel=False):
                for i, (x, y) in enumerate(points):
                    touch.send(
                        "Input.dispatchTouchEvent",
                        {
                            "type": "touchStart" if i == 0 else "touchMove",
                            "touchPoints": [{"x": x, "y": y, "id": 1}],
                        },
                    )
                touch.send(
                    "Input.dispatchTouchEvent",
                    {
                        "type": "touchCancel" if cancel else "touchEnd",
                        "touchPoints": [],
                    },
                )

            def stored():
                return page.evaluate("JSON.parse(localStorage.getItem('desk-layout'))")

            editor.locator('[data-key="placement"]').select_option("free")
            original = stored()
            grip = tile("clock").locator(".layout-grip")
            grip.tap()
            self.assertEqual(original, stored())
            x, y = start(grip)
            gesture([(x, y), (x + 4, y + 3)])
            self.assertEqual(original, stored())
            gesture([(x, y), (x + 30, y + 28)], cancel=True)
            self.assertEqual(original, stored())
            gesture([(x, y), (5, 5)])
            self.assertEqual(original, stored())

            x, y = start(grip)
            track = editor.locator(".layout-display-grid").evaluate(
                "el => parseFloat(el.style.getPropertyValue('--free-grid-track'))"
            )
            gesture([(x, y), (x + track, y)])
            self.assertAlmostEqual(
                stored()["free"]["clock"]["x"],
                original["free"]["clock"]["x"] + 1,
                delta=0.1,
            )
            self.assertEqual(
                stored()["free"]["clock"]["y"], original["free"]["clock"]["y"]
            )

            editor.locator('[data-key="placement"]').select_option("stacked")
            page.set_viewport_size({"width": 390, "height": 844})
            expect(page.locator("body")).to_have_attribute("data-desk-mode", "mobile")
            handle = tile("clock").locator(".layout-tile-resize")
            original = stored()
            x, y = start(handle)
            gesture([(x, y), (x, y + 24), (x, y)])
            self.assertEqual(original, stored())
            gesture([(x, y), (x, y + 24)], cancel=True)
            self.assertEqual(original, stored())
            expect(tile("clock")).not_to_have_attribute("data-resizing", "")
            handle.evaluate(
                """el => el.addEventListener('pointermove', event => {
                    el.releasePointerCapture(event.pointerId);
                }, {once: true})"""
            )
            gesture([(x, y), (x, y + 12), (x, y + 24)])
            self.assertEqual(original, stored())
            expect(tile("clock")).not_to_have_attribute("data-resizing", "")
            gesture([(x, y), (x, y + 24)])
            self.assertIn("clock", stored()["heights"])

            grip = tile("status").locator(".layout-grip")
            x, y = start(grip)
            target = tile("clock").bounding_box()
            gesture([(x, y), (target["x"] + target["width"] / 2, target["y"] + 10)])
            self.assertEqual(stored()["cols"][0][:2], ["status", "clock"])

            height = stored()["heights"]["clock"]
            clock = tile("clock").locator(".layout-tile-title")
            clock.press("Shift+ArrowDown")
            self.assertAlmostEqual(stored()["heights"]["clock"], height + 16, delta=1)

            x, y = start(handle)
            page.mouse.move(x, y)
            page.mouse.down()
            page.mouse.move(x, y + 18)
            page.mouse.up()
            self.assertGreater(stored()["heights"]["clock"], height + 16)
        finally:
            context.close()
