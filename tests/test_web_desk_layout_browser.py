"""Browser regression for the Desk add-widget flow and bounded results."""

import json
import socket
import tempfile
import threading
import time
import unittest
from datetime import date
from pathlib import Path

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
            source.write_text(
                f'[ ] E "{title}" at:{day}T18:00\n'
                + "".join(f'[ ] T "Desk sample {index}"\n' for index in range(30)),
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
                        self.assertAlmostEqual(
                            free_height, search.bounding_box()["height"], delta=1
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
                    finally:
                        browser.close()
                finally:
                    server.should_exit = True
                    thread.join(timeout=5)
