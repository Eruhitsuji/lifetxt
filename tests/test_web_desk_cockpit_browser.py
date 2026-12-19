"""Exercise the Desk cockpit with data from the registered Web routes."""

import re
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlsplit

from tests.test_web_planner_browser import browser_path


class DeskCockpitBrowserTests(unittest.TestCase):
    def test_language_in_japanese_browser(self):
        try:
            from fastapi.testclient import TestClient
            from playwright.sync_api import expect, sync_playwright
        except ImportError:
            self.skipTest("Optional Web/Playwright dependencies unavailable")

        from lifetxt.webapp import create_app

        with (
            tempfile.TemporaryDirectory() as directory,
            sync_playwright() as playwright,
        ):
            executable = browser_path() or playwright.chromium.executable_path
            if not Path(executable).is_file():
                self.skipTest("Optional Chromium unavailable")
            source = Path(directory, "life.txt")
            source.write_text('[ ] T "Sample task"\n', encoding="utf-8")
            app = create_app(paths=[str(source)])
            with (
                TestClient(app) as client,
                playwright.chromium.launch(
                    executable_path=executable, headless=True, args=["--no-sandbox"]
                ) as browser,
            ):
                page = browser.new_page(locale="ja-JP")

                def serve(route):
                    url = urlsplit(route.request.url)
                    response = client.get(
                        url.path + ("?" + url.query if url.query else "")
                    )
                    route.fulfill(
                        status=response.status_code,
                        headers=dict(response.headers),
                        body=response.content,
                    )

                page.route("http://desk.test/**", serve)
                for config, query, lang, heading in (
                    ({}, "", "en", "Calendar"),
                    ({"web": {"language": "ja"}}, "", "ja", "カレンダー"),
                    ({"web": {"language": "ja"}}, "?lang=en", "en", "Calendar"),
                ):
                    with self.subTest(config=config, query=query):
                        app.state.config = config
                        page.goto("http://desk.test/desk" + query)
                        expect(page.locator("#desk-refresh")).to_be_enabled()
                        expect(page.locator("html")).to_have_attribute("lang", lang)
                        expect(page.locator("#calendar-heading")).to_have_text(heading)
                        expect(page.locator("#open-top")).to_have_attribute(
                            "href", f"/?lang={lang}"
                        )
                        day = page.locator("#desk-date").input_value()
                        expect(page.locator("#open-planner")).to_have_attribute(
                            "href", f"/planner?date={day}&lang={lang}"
                        )

    def test_quick_status_widget(self):
        try:
            from fastapi.testclient import TestClient
            from playwright.sync_api import expect, sync_playwright
        except ImportError:
            self.skipTest("Optional Web/Playwright dependencies unavailable")

        from lifetxt import bootstrap_legacy_surfaces

        bootstrap_legacy_surfaces()
        from lifetxt.webapp import create_app

        with (
            tempfile.TemporaryDirectory() as directory,
            sync_playwright() as playwright,
        ):
            executable = browser_path() or playwright.chromium.executable_path
            if not Path(executable).is_file():
                self.skipTest("Optional Chromium unavailable")
            source = Path(directory, "life.txt")
            source.write_text('[ ] T "Sample task"\n', encoding="utf-8")
            app = create_app(paths=[str(source)], writable_path=str(source))
            with (
                TestClient(app) as client,
                playwright.chromium.launch(
                    executable_path=executable, headless=True, args=["--no-sandbox"]
                ) as browser,
            ):
                phone = browser.new_page(
                    viewport={"width": 390, "height": 844},
                    is_mobile=True,
                    has_touch=True,
                )
                writes = []

                def serve(route):
                    url = urlsplit(route.request.url)
                    headers = {
                        key: value
                        for key, value in route.request.headers.items()
                        if key in {"content-type", "if-match"}
                    }
                    if url.path == "/api/status" and route.request.method == "POST":
                        writes.append(route.request.post_data_json)
                        self.assertTrue(headers.get("if-match"))
                    response = client.request(
                        route.request.method,
                        url.path + ("?" + url.query if url.query else ""),
                        content=route.request.post_data_buffer,
                        headers=headers,
                    )
                    route.fulfill(
                        status=response.status_code,
                        headers=dict(response.headers),
                        body=response.content,
                    )

                phone.route("http://desk.test/**", serve)
                phone.goto("http://desk.test/desk?lang=ja")
                card = phone.locator("#status-card")
                state = card.locator("#status-state")
                dialog = phone.get_by_role("dialog", name="状態を変更")
                select = dialog.get_by_label("状態を選択")
                custom = dialog.get_by_label("カスタム状態")
                title = dialog.get_by_label("活動名（任意）")
                save = dialog.get_by_role("button", name="設定", exact=True)
                end = dialog.get_by_role("button", name="現在の状態を終了")
                feedback = phone.locator("#feedback")
                active_status_path = "/api/status?person=self&active=true"

                expect(card.locator("#status-edit")).to_be_visible()
                expect(state).to_have_text("現在設定なし")
                expect(card.locator("#status-title")).to_be_hidden()
                card.tap()
                expect(select).to_be_focused()
                expect(end).to_have_count(0)
                self.assertEqual(
                    select.locator("option").evaluate_all(
                        "options => options.map(o => o.value)"
                    ),
                    client.get("/api/config").json()["status_states"] + [""],
                )
                select.select_option("focus")
                expect(select.locator("option:checked")).to_have_text("集中")
                expect(custom).to_be_hidden()
                self.assertEqual(writes, [])
                title.fill("Deep work")
                title.press("Enter")
                expect(dialog).to_be_hidden()
                expect(state).to_have_text("集中")
                expect(card.locator("#status-title")).to_have_text("Deep work")
                expect(card.locator("#status-since")).to_contain_text("から")
                expect(feedback).to_have_text("更新しました。")
                self.assertEqual(writes, [{"state": "focus", "title": "Deep work"}])

                card.tap()
                expect(select).to_have_value("focus")
                expect(title).to_have_value("")
                title.fill("Keep the previous title")
                save.click()
                expect(feedback).to_contain_text("すでに同じ状態")
                expect(card.locator("#status-title")).to_have_text("Deep work")

                card.tap()
                select.select_option("")
                expect(custom).to_be_focused()
                expect(custom).to_have_attribute("required", "")
                custom.fill("  ")
                save.click()
                expect(dialog.get_by_role("alert")).to_have_text(
                    "カスタム状態を入力してください。"
                )
                self.assertEqual(len(writes), 2)
                custom.fill("Reading <notes>")
                select.select_option("busy")
                expect(custom).to_be_hidden()
                select.select_option("")
                expect(custom).to_have_value("Reading <notes>")
                # A second activation while the first request is pending must not POST.
                save.evaluate("button => { button.click(); button.click(); }")
                expect(state).to_have_text("Reading <notes>")
                expect(feedback).to_have_text("更新しました。")
                self.assertEqual(len(writes), 3)
                self.assertEqual(writes[-1], {"state": "Reading <notes>"})
                self.assertEqual(
                    len(client.get(active_status_path).json()["records"]), 1
                )

                card.tap()
                expect(custom).to_have_value("Reading <notes>")
                dialog.get_by_label("同じ状態でも再開始する").check()
                title.fill("New session")
                save.click()
                expect(card.locator("#status-title")).to_have_text("New session")
                expect(feedback).to_have_text("更新しました。")
                self.assertTrue(writes[-1]["force"])

                card.tap()
                custom.fill("Draft state")
                title.fill("Draft activity")
                revision = client.get(active_status_path).headers["etag"]
                self.assertEqual(
                    client.post(
                        "/api/status",
                        json={"state": "away"},
                        headers={"If-Match": revision},
                    ).status_code,
                    201,
                )
                save.click()
                expect(dialog.get_by_role("alert")).to_contain_text(
                    "フォームを閉じて開き直し"
                )
                expect(save).to_be_disabled()
                expect(custom).to_have_value("Draft state")
                expect(title).to_have_value("Draft activity")
                expect(state).to_have_text("離席中")
                self.assertEqual(len(writes), 5)
                dialog.get_by_role("button", name="閉じる").click()

                card.tap()
                select.select_option("")
                end.click()  # End works even when the custom field is required and empty.
                expect(state).to_have_text("現在設定なし")
                expect(feedback).to_have_text("状態を終了しました。")
                self.assertEqual(writes[-1], {"end": True})
                self.assertEqual(client.get(active_status_path).json()["records"], [])

                app.state.read_only = True
                phone.goto("http://desk.test/desk?lang=en")
                expect(state).to_have_text("No status")
                expect(card).to_be_disabled()
                expect(card.locator("#status-edit")).to_be_hidden()
                self.assertEqual(len(writes), 6)

                app.state.read_only = False
                with source.open("a", encoding="utf-8") as output:
                    output.write(
                        '[/] S "Availability" from:2024-01-01T23:16 person:self state:available\n'
                    )
                phone.goto("http://desk.test/desk?lang=ja")
                expect(card.locator("#status-since")).to_contain_text("01-01 23:16")
                activity = card.locator("#status-title")
                expect(activity).to_have_text("Availability")
                for width in (390, 360, 320):
                    with self.subTest(width=width):
                        phone.set_viewport_size({"width": width, "height": 844})
                        self.assertTrue(
                            activity.evaluate("""title => {
                                const state = title.previousElementSibling.getBoundingClientRect();
                                const range = document.createRange();
                                range.selectNodeContents(title);
                                const lines = range.getClientRects();
                                return title.getBoundingClientRect().top >= state.bottom &&
                                    lines.length === 1 && lines[0].width <= title.clientWidth;
                            }""")
                        )
                card.tap()
                expect(dialog).to_be_visible()

    def test_preset_visualizations_and_saved_layout(self):
        try:
            from fastapi.testclient import TestClient
            from playwright.sync_api import expect, sync_playwright
        except ImportError:
            self.skipTest("Optional Web/Playwright dependencies unavailable")

        from lifetxt import bootstrap_legacy_surfaces

        bootstrap_legacy_surfaces()
        from lifetxt.webapp import create_app

        day = "2024-02-29"
        with (
            tempfile.TemporaryDirectory() as directory,
            sync_playwright() as playwright,
        ):
            executable = browser_path() or playwright.chromium.executable_path
            if not Path(executable).is_file():
                self.skipTest("Optional Chromium unavailable")
            source = Path(directory, "life.txt")
            source.write_text(
                f"""[N] E "Overnight plan" from:2024-02-28T23:40 to:{day}T06:40
[N] E "Overlapping plan" from:{day}T06:00 to:{day}T07:30
[N] E "All day <b>event</b>" on:{day}
[N] S "Recorded activity" from:{day}T08:00 to:{day}T09:00 person:self state:working
[/] S "Open activity" from:{day}T10:00 person:self state:working
[N] S "Another person's activity" from:{day}T08:00 to:{day}T09:00 person:other state:working
[ ] T "Open task" id:study-task at:{day}T13:30 due:{day} importance:high area:study project:Study url:https://example.test/guide url:http://example.test/other url:javascript:alert(1)
[x] T "Completed task" due:{day} at:{day}T12:30 done:{day} project:Study
[ ] T "Overdue task" due:2024-02-28 project:Study parent:study-task
[ ] H "Reading" done:{day} done:2024-02-28 habit_minimum_done:2024-02-28 habit_rest:2024-02-27
[ ] H "Stretching" habit_rest:{day}
[N] J "First diary" on:2024-02-26 mood:good
[N] J "Second diary" on:2024-02-27 mood:bad
[N] J "Third diary" on:{day} mood:great
[N] N "Focus sample" record:focus_session on:{day} from:{day}T09:00 to:{day}T09:25 elapsed:25m source:pomodoro
""",
                encoding="utf-8",
            )
            with TestClient(create_app(paths=[str(source)])) as client:

                def serve(route):
                    url = urlsplit(route.request.url)
                    path = url.path + ("?" + url.query if url.query else "")
                    response = client.request(
                        route.request.method,
                        path,
                        content=route.request.post_data_buffer,
                        headers={
                            key: value
                            for key, value in route.request.headers.items()
                            if key in {"content-type", "if-match"}
                        },
                    )
                    if url.path == "/api/config":
                        data = response.json()
                        data.update(today=day, current_datetime=day + "T12:00:00+00:00")
                        route.fulfill(status=200, json=data)
                    else:
                        route.fulfill(
                            status=response.status_code,
                            headers=dict(response.headers),
                            body=response.content,
                        )

                browser = playwright.chromium.launch(
                    executable_path=executable, headless=True, args=["--no-sandbox"]
                )
                try:
                    self.check_additional_mini_charts(browser, serve)
                    page = browser.new_page(viewport={"width": 1440, "height": 950})
                    page.route("http://desk.test/**", serve)
                    page.goto("http://desk.test/desk?lang=en&preset=life-dashboard")
                    expect(page.locator("#desk-refresh")).to_be_enabled()

                    calendar = page.locator("#timeline")
                    expect(calendar.locator(".day-graph-clock")).to_be_visible()
                    expect(calendar.locator(".desk-day-time")).to_have_text("Now 12:00")
                    expect(calendar.locator(".day-graph-clock .day-tick")).to_have_count(6)
                    all_day = calendar.locator(".desk-day-rows .desk-result-group")
                    expect(all_day.locator(".sec")).to_have_text("All day · 3")
                    expect(all_day).to_contain_text("All day <b>event</b>")
                    expect(calendar.locator(".day-planned .day-span")).to_have_count(2)
                    expect(calendar.locator(".day-recorded .day-span")).to_have_count(1)
                    expect(calendar.locator(".day-recorded .day-point")).to_have_count(
                        1
                    )
                    expect(calendar).to_contain_text("No end time recorded")
                    expect(calendar).not_to_contain_text("Another person's activity")
                    expect(calendar.locator("b")).to_have_count(0)
                    scheduled = calendar.locator("svg .day-planned .day-point").filter(
                        has_text="Open task"
                    )
                    scheduled.press("Enter")
                    expect(page.locator("#detail-heading")).to_have_text("Open task")
                    expect(page.locator("#detail-content")).to_contain_text("13:30")
                    links = page.locator("#detail-content dd a")
                    expect(links).to_have_count(2)
                    expect(links.first).to_have_attribute(
                        "href", "https://example.test/guide"
                    )
                    expect(links.first).to_have_attribute("target", "_blank")
                    expect(links.first).to_have_attribute("rel", "noopener noreferrer")
                    expect(page.locator("#detail-content")).to_contain_text(
                        "javascript:alert(1)"
                    )
                    expect(
                        page.get_by_role("button", name="Edit", exact=True)
                    ).to_be_visible()
                    page.locator("#detail-close").click()
                    expect(page.locator("#next-title")).to_have_text("13:30 Open task")
                    page.locator("#mode-week").click()
                    grid_task = calendar.locator(".desk-week-event").filter(
                        has_text="13:30 Open task"
                    )
                    expect(grid_task.locator("small")).to_have_text("Task")
                    grid_task.press("Enter")
                    expect(page.locator("#detail-heading")).to_have_text("Open task")
                    page.locator("#detail-close").click()
                    page.locator("#mode-month").click()
                    task_row = calendar.locator(".row").filter(
                        has_text="Open task", has=page.locator(".tm", has_text="13:30")
                    )
                    expect(task_row.locator(".tm")).to_have_text("13:30")
                    expect(task_row.locator("small")).to_have_text("Task")
                    page.locator("#mode-day").click()
                    expect(calendar.locator(".day-graph-clock")).to_be_visible()
                    calendar.get_by_role("button", name="All day <b>event</b>").press(
                        "Enter"
                    )
                    expect(page.locator("#detail-heading")).to_have_text(
                        "All day <b>event</b>"
                    )
                    page.locator("#detail-close").click()

                    series = calendar.locator("#desk-day-series")
                    series.select_option("recorded")
                    expect(series).to_be_focused()
                    expect(calendar.locator(".day-planned")).to_have_count(0)
                    calendar.locator("svg .day-recorded .day-point").click()
                    expect(page.locator("#detail-heading")).to_have_text(
                        "Open activity"
                    )
                    page.locator("#detail-close").click()
                    series.select_option("both")
                    calendar.locator("svg .day-planned .day-segment").first.press(
                        "Enter"
                    )
                    expect(page.locator("#detail-heading")).to_have_text(
                        "Overnight plan"
                    )
                    page.locator("#detail-close").click()

                    progress = page.locator("#summary")
                    expect(progress).to_contain_text("1 / 2 completed")
                    expect(progress).to_contain_text("1 / 1 completed")
                    expect(progress).to_contain_text("1 rest")
                    expect(
                        progress.locator('.desk-progress-card[data-view="rings"]')
                    ).to_have_count(2)

                    history = page.locator(".desk-habit-history")
                    for recorded, state in (
                        (day, "done"),
                        ("2024-02-28", "minimum"),
                        ("2024-02-27", "rest"),
                        ("2024-02-26", "missing"),
                    ):
                        expect(
                            history.locator(f'button[data-date="{recorded}"]')
                        ).to_have_attribute("data-habit-day", state)
                    today = history.locator(f'button[data-date="{day}"]')
                    today.focus()
                    today.press("ArrowLeft")
                    previous = history.locator('button[data-date="2024-02-28"]')
                    expect(previous).to_be_focused()
                    previous.press("Enter")
                    expect(page.locator("#detail-heading")).to_have_text("Reading")
                    expect(page.locator("#detail-content")).to_contain_text("Minimum")
                    page.locator("#detail-close").click()

                    mood = page.locator("#mood")
                    expect(mood.locator(".mood-point")).to_have_count(3)
                    expect(mood.locator(".mood-line")).to_have_count(1)
                    mood.locator("summary").click()
                    mood.get_by_role("button", name=f"{day} · Mood trend 4").click()
                    expect(page.locator("#detail-heading")).to_have_text("Third diary")
                    page.locator("#detail-close").click()

                    page.locator("#layout-open").click()
                    page.locator(
                        '[data-preview-widget="calendar"] .layout-tile-title'
                    ).click()
                    day_view = page.locator('[data-key="calendar-view"]')
                    day_view.select_option("timeline")
                    page.locator(
                        '[data-preview-widget="summary"] .layout-tile-title'
                    ).click()
                    page.locator('[data-key="summary-view"]').select_option("projects")
                    page.locator(
                        '[data-preview-widget="tasks"] .layout-tile-title'
                    ).click()
                    page.locator('[data-key="tasks-view"]').select_option("tree")
                    page.locator('[data-key="share"]').click()
                    shared = page.url.replace("lang=en", "lang=ja")
                    page.locator("#clock-open").click()
                    page.locator('[data-key="bar-month"]').check()
                    page.locator('[data-key="bar-quarter"]').check()
                    page.locator("#layout-close").click()
                    expect(
                        page.locator('#clock-bars [data-bar="month"] .bar-value')
                    ).to_have_text("98%")
                    expect(
                        page.locator('#clock-bars [data-bar="quarter"] .bar-value')
                    ).to_have_text("65%")
                    expect(calendar.locator(".day-graph-linear")).to_be_visible()
                    task_titles = page.locator("#tasks .task .tt")
                    expect(task_titles).to_have_count(2)
                    expect(task_titles.nth(0)).to_contain_text("Open task")
                    expect(
                        page.locator("#tasks .desk-task-child .tt")
                    ).to_contain_text("Overdue task")
                    expect(page.locator("#count-overdue")).to_contain_text("1")
                    hours = calendar.locator("#desk-day-hours")
                    hours.select_option("morning")
                    expect(hours).to_be_focused()
                    expect(
                        calendar.locator("svg .day-planned .day-span").first
                    ).to_have_attribute("x1", "14")
                    expect(calendar.locator(".day-graph-now")).to_have_css(
                        "visibility", "hidden"
                    )
                    hours.select_option("afternoon")
                    expect(
                        calendar.locator("svg .day-planned .day-segment")
                    ).to_have_count(2)
                    expect(
                        calendar.locator("svg .day-planned .day-point").filter(
                            has_text="Open task"
                        )
                    ).to_have_count(1)
                    expect(calendar.locator(".day-graph-now")).to_have_css(
                        "visibility", "visible"
                    )
                    calendar.locator("#desk-day-series").select_option("planned")
                    shared = page.url.replace("lang=en", "lang=ja")
                    project = progress.locator(".desk-progress-card").filter(
                        has_text="Study"
                    )
                    expect(project).to_contain_text("1 / 3 completed")
                    expect(project).to_contain_text("1 overdue")
                    project.locator("summary").click()
                    expect(
                        project.get_by_role("button", name="Open task")
                    ).to_be_visible()

                    page.locator("#layout-open").click()
                    page.locator('[data-key="add-widget"]').click()
                    page.locator('[data-key="pick-matrix"]').click()
                    page.locator('[data-preview-widget="tasks"] .layout-tile-title').click()
                    page.locator('[data-key="tasks-row-view"]').select_option("board")
                    page.locator('[data-key="share"]').click()
                    shared = page.url.replace("lang=en", "lang=ja")
                    page.locator("#layout-close").click()
                    matrix = page.locator("#matrix")
                    urgent = matrix.locator('[data-quadrant="Q1"]')
                    expect(urgent).to_have_text("Important and urgent1")
                    matrix.locator('[data-quadrant="unclassified"]').click()
                    expect(matrix.get_by_role("button", name="Overdue task")).to_be_visible()
                    urgent.press("Enter")
                    matrix.get_by_role("button", name="Open task").click()
                    expect(page.locator("#detail-heading")).to_have_text("Open task")
                    page.locator("#detail-close").click()
                    expect(page.locator("#tasks .desk-board-column")).to_have_count(3)

                    phone = browser.new_page(
                        viewport={"width": 320, "height": 844},
                        is_mobile=True,
                        has_touch=True,
                        color_scheme="dark",
                    )
                    phone.route("http://desk.test/**", serve)
                    phone.goto(shared)
                    expect(phone.locator(".day-graph-linear")).to_be_visible()
                    expect(phone.locator("#matrix-heading")).to_have_text("優先度マトリクス")
                    board = phone.locator("#tasks .desk-board")
                    expect(board.locator(".desk-board-column")).to_have_count(3)
                    self.assertTrue(
                        board.evaluate(
                            """el => {
                              const [first, second] = el.children;
                              return second.offsetTop > first.offsetTop &&
                                el.scrollWidth <= el.clientWidth &&
                                el.parentElement.scrollWidth <= el.parentElement.clientWidth;
                            }"""
                        )
                    )
                    expect(phone.locator("#tasks .desk-task-child")).to_contain_text(
                        "Overdue task"
                    )
                    expect(phone.locator("#desk-day-hours")).to_have_value("afternoon")
                    expect(phone.locator("#desk-day-series")).to_have_value("planned")
                    expect(phone.locator("#summary")).to_contain_text("1 / 3 完了")
                    expect(phone.locator(".desk-habit-history")).to_contain_text(
                        "未記録"
                    )
                    expect(phone.locator("#mood")).to_contain_text("3期間分の記録")
                    self.assertTrue(
                        phone.locator("#cols").evaluate(
                            "el => el.scrollWidth <= el.clientWidth"
                        )
                    )
                    phone.locator("#desk-more").tap()
                    phone.locator("#desk-privacy").tap()
                    expect(phone.locator("#mood-zone")).to_be_hidden()
                    expect(phone.locator(".day-graph-linear")).to_be_hidden()
                    phone.locator("#desk-privacy").tap()
                    expect(phone.locator(".day-graph-linear")).to_be_visible()

                    phone.locator('#desk-jump a[href="#capture-zone"]').tap()
                    input_field = phone.locator("#capture-text")
                    expect(input_field).to_be_in_viewport()
                    input_field.fill("Test quick add from the phone")
                    input_field.press("Enter")
                    expect(input_field).to_have_value("")
                    self.assertIn(
                        "Test quick add from the phone",
                        source.read_text(encoding="utf-8"),
                    )

                    page.goto("http://desk.test/desk?lang=en&preset=focus")
                    expect(page.locator("#desk-refresh")).to_be_enabled()
                    page.keyboard.press("Control+k")
                    page.locator("#desk-command-input").fill("/search Open task")
                    page.locator("#desk-command-input").press("Enter")
                    search = page.locator("#search")
                    search.get_by_role("button", name="Show details: Open task").click()
                    page.get_by_role("button", name="Set as focus task").click()
                    page.locator("#desk-expanded-close").click()
                    expect(page.locator("#desk-focus-target")).to_contain_text(
                        "Open task"
                    )
                    page.locator("#scratch-title").fill("Desk acceptance note")
                    page.locator("#scratch-body").fill(
                        "Recorded while working on Study"
                    )
                    page.locator("#scratch-save").click()
                    expect(page.locator("#scratch-title")).to_have_value("")
                    page.locator("#desk-subtask-title").fill("Desk acceptance child")
                    page.locator("#desk-subtask-form button").click()
                    subtasks = page.locator("#desk-subtasks")
                    expect(subtasks).to_contain_text("Desk acceptance child")
                    child = subtasks.locator(".task", has_text="Desk acceptance child")
                    mark_done = child.get_by_role("button", name="Mark as done")
                    mark_done.click()
                    phone.locator('#desk-jump a[href="#capture-zone"]').tap()
                    phone.locator("#desk-refresh").tap()
                    expect(phone.locator("#desk-refresh")).not_to_have_attribute(
                        "aria-busy", "true"
                    )
                    input_field.fill("Update from another tab")
                    input_field.press("Enter")
                    expect(input_field).to_have_value("")
                    page.get_by_role("button", name="Complete now").click()
                    expect(page.locator("#feedback")).to_contain_text("Data changed")
                    self.assertIn(
                        '[ ] T "Desk acceptance child"',
                        source.read_text(encoding="utf-8"),
                    )
                    mark_done.click()
                    page.get_by_role("button", name="Complete now").click()
                    expect(page.locator("#desk-subtasks")).to_contain_text("[x]")
                    text = source.read_text(encoding="utf-8")
                    self.assertIn('N "Desk acceptance note"', text)
                    self.assertIn('[x] T "Desk acceptance child"', text)
                    page.goto("http://desk.test/desk?lang=en&preset=life-dashboard")
                    expect(page.locator("#desk-refresh")).to_be_enabled()
                    page.locator("#layout-open").click()
                    for name, chart in (
                        ("calendar", "bars"),
                        ("deadlines", "bars"),
                        ("summary", "ring"),
                        ("habits", "bars"),
                        ("mood", "trend"),
                    ):
                        page.locator(
                            f'[data-preview-widget="{name}"] .layout-tile-title'
                        ).click()
                        page.locator(f'[data-key="{name}-density"]').select_option(
                            "graph"
                        )
                        expect(
                            page.locator(
                                f'#{name}-zone .desk-mini-chart[data-chart="{chart}"]'
                            )
                        ).to_be_visible()
                    page.locator("#layout-close").click()
                    mini_mood = page.locator(
                        '#mood-zone .desk-mini-chart[data-chart="trend"]'
                    )
                    expect(mini_mood.locator("circle")).to_have_count(3)
                    expect(mini_mood.locator("line")).to_have_count(1)
                    page.locator("#layout-open").click()
                    page.locator(
                        '[data-preview-widget="summary"] .layout-tile-title'
                    ).click()
                    page.locator('[data-key="summary-view"]').select_option("projects")
                    page.locator('[data-key="summary-project"]').select_option(
                        '"Study"'
                    )
                    expect(
                        page.locator(
                            '#summary-zone .desk-mini-chart[data-chart="meter"]'
                        )
                    ).to_be_visible()
                    expect(
                        page.locator("#summary-zone .desk-mini-label")
                    ).to_contain_text("Study")
                    page.locator("#layout-close").click()
                    page.locator("#calendar-zone .desk-widget-summary button").press(
                        "Enter"
                    )
                    expect(
                        page.locator("#desk-expanded-content .day-graph-clock")
                    ).to_be_visible()
                    page.locator("#desk-expanded-close").click()
                finally:
                    browser.close()

    def check_focus_scroll_owners(self, browser, serve):
        from playwright.sync_api import expect

        page = browser.new_page(viewport={"width": 1100, "height": 510})
        try:
            page.route("http://desk.test/**", serve)
            page.add_init_script("""localStorage.setItem('desk-layout', JSON.stringify({
                cols: [['clock', 'status', 'next', 'calendar', 'tasks', 'capture',
                        'focuswork', 'bookmarks']],
                ratio: 'balanced', font: 'm',
                hidden: ['clock', 'status', 'next', 'calendar', 'tasks', 'capture'],
                heights: {bookmarks: 380}
            }))""")
            page.goto("http://desk.test/desk?lang=en")
            expect(page.locator("#desk-refresh")).to_be_enabled()
            zone = page.locator("#focuswork-zone")
            self.assertLess(zone.bounding_box()["height"], 260)
            self.assertEqual(self.focus_scroll_owners(zone), ["col-0"])
            column = page.locator("#col-0")
            page.locator("#desk-pomodoro").hover()
            page.mouse.wheel(0, 180)
            page.wait_for_function("document.querySelector('#col-0').scrollTop > 0")
            self.assertEqual(zone.locator(".widget-body").evaluate("el => el.scrollTop"), 0)
            page.locator("#desk-focus-choose").focus()
            expect(page.locator("#desk-focus-choose")).to_be_in_viewport()
            page.locator("#desk-expand").select_option("focuswork")
            expect(page.locator("#desk-expanded-content #focuswork-zone")).to_be_visible()
            self.assertEqual(self.focus_scroll_owners(zone), [])
            settings = zone.locator("#desk-pomo-settings")
            settings.press("Enter")
            editor = page.locator("#detail-dialog")
            expect(editor).to_be_visible()
            expect(editor.locator("#detail-heading")).to_have_text("Pomodoro lengths")
            expect(editor.locator("#desk-pomo-length-focus")).to_be_focused()
            editor.press("Escape")
            expect(editor).to_be_hidden()
            expect(settings).to_be_focused()
            expect(page.locator("#desk-expanded-close")).to_be_in_viewport()
            page.locator("#desk-expanded-close").click()
            expect(column.locator("#focuswork-zone")).to_be_visible()
        finally:
            page.close()

    def check_additional_mini_charts(self, browser, serve):
        from playwright.sync_api import expect

        page = browser.new_page(viewport={"width": 320, "height": 740}, has_touch=True)
        try:
            page.route("http://desk.test/**", serve)
            page.add_init_script("""localStorage.setItem('desk-layout', JSON.stringify({
                cols: [['clock', 'status', 'next', 'calendar', 'capture', 'tasks',
                        'matrix', 'balance', 'focushistory', 'lifecalendar']],
                ratio: 'balanced', font: 'm',
                hidden: ['clock', 'status', 'next', 'calendar', 'capture'],
                densities: {tasks: 'graph', matrix: 'graph', balance: 'graph',
                            focushistory: 'graph', lifecalendar: 'graph'},
                lifeBirth: '2000-01-01'
            }));""")
            page.goto("http://desk.test/desk?lang=en")
            expect(page.locator("#desk-refresh")).to_be_enabled()
            for name, chart, label in (
                ("tasks", "bars", "1 Overdue"),
                ("matrix", "bars", "1 Important and urgent"),
                ("balance", "meter", "recorded"),
                ("focushistory", "bars", "0:25"),
                ("lifecalendar", "ring", "weeks"),
            ):
                with self.subTest(widget=name):
                    zone = page.locator(f"#{name}-zone")
                    expect(zone.locator(f'.desk-mini-chart[data-chart="{chart}"]')).to_be_visible()
                    expect(zone.locator(".desk-mini-label")).to_contain_text(label)
                    self.assertTrue(zone.evaluate("el => el.scrollWidth <= el.clientWidth"))
            expect(page.locator("#focushistory-zone .desk-mini-chart > span")).to_have_count(7)
        finally:
            page.close()

    def check_focus_summary_time(self, browser, serve):
        from playwright.sync_api import expect

        page = browser.new_page(viewport={"width": 1100, "height": 750})
        try:
            page.route("http://desk.test/**", serve)
            page.clock.install()
            page.add_init_script("""localStorage.setItem('desk-layout', JSON.stringify({
                cols: [['clock', 'status', 'next', 'calendar', 'tasks', 'capture', 'focuswork']],
                ratio: 'balanced', font: 'm',
                hidden: ['clock', 'status', 'next', 'calendar', 'tasks', 'capture'],
                densities: {focuswork: 'graph'}
            }));
            localStorage.setItem('desk-pomodoro', JSON.stringify({
                phase: 'focus', until: 0, remaining: 10800000, duration: 10800000
            }));""")
            page.goto("http://desk.test/desk?lang=en")
            expect(page.locator("#desk-refresh")).to_be_enabled()
            zone = page.locator("#focuswork-zone")
            summary = zone.locator(".desk-widget-summary")
            time = summary.locator(".focus-summary-time")
            expect(time).to_have_text("180:00")
            ring = summary.locator(".focus-summary-ring")
            expect(ring).to_be_visible()
            expect(time).to_have_css("font-variant-numeric", "tabular-nums")
            expect(summary.locator(".focus-summary-caption")).to_have_text("Paused · Focus")
            zone.evaluate("el => { el.style.maxWidth = '110px'; }")
            self.assertTrue(time.evaluate("""el => {
                const range = document.createRange();
                range.selectNodeContents(el);
                const digits = range.getBoundingClientRect();
                const tile = el.closest('.zone').getBoundingClientRect();
                return digits.right <= tile.right && digits.bottom <= tile.bottom;
            }"""))
            summary.get_by_role("button").press("Enter")
            expect(page.locator("#desk-expanded-dialog")).to_be_visible()
            page.locator("#desk-pomo-primary").press("Enter")
            page.locator("#desk-expanded-close").click()
            page.clock.fast_forward(10_000)
            expect(time).to_have_text(re.compile(r"179:(?:4\d|50)"))
            self.assertGreater(
                ring.evaluate("el => parseFloat(el.style.getPropertyValue('--mini-value'))"), 0
            )
            expect(summary.locator(".focus-summary-caption")).to_have_text("Running · Focus")
        finally:
            page.close()

    @staticmethod
    def focus_scroll_owners(zone):
        return zone.locator("#desk-pomodoro").evaluate("""timer => {
            const owners = [];
            for (let node = timer; node; node = node.parentElement) {
                const styles = getComputedStyle(node);
                if (['scroll', 'auto'].includes(styles.overflowY) &&
                    node.scrollHeight > node.clientHeight + 1) {
                    owners.push(node.id || node.className);
                }
            }
            return owners;
        }""")

    def test_focus_pomodoro_controls(self):
        try:
            from fastapi.testclient import TestClient
            from playwright.sync_api import expect, sync_playwright
        except ImportError:
            self.skipTest("Optional Web/Playwright dependencies unavailable")

        from lifetxt import bootstrap_legacy_surfaces

        bootstrap_legacy_surfaces()
        from lifetxt.webapp import create_app

        with (
            tempfile.TemporaryDirectory() as directory,
            sync_playwright() as playwright,
        ):
            executable = browser_path() or playwright.chromium.executable_path
            if not Path(executable).is_file():
                self.skipTest("Optional Chromium unavailable")
            source = Path(directory, "life.txt")
            source.write_text('[ ] T "Sample task"\n', encoding="utf-8")
            with (
                TestClient(create_app(paths=[str(source)])) as client,
                playwright.chromium.launch(
                    executable_path=executable, headless=True, args=["--no-sandbox"]
                ) as browser,
            ):

                def serve(route):
                    url = urlsplit(route.request.url)
                    response = client.request(
                        route.request.method,
                        url.path + ("?" + url.query if url.query else ""),
                        content=route.request.post_data_buffer,
                        headers={
                            key: value
                            for key, value in route.request.headers.items()
                            if key in {"content-type", "if-match"}
                        },
                    )
                    route.fulfill(
                        status=response.status_code,
                        headers=dict(response.headers),
                        body=response.content,
                    )

                self.check_focus_scroll_owners(browser, serve)
                self.check_focus_summary_time(browser, serve)
                phone = browser.new_page(
                    viewport={"width": 390, "height": 844},
                    is_mobile=True,
                    has_touch=True,
                )
                phone.route("http://desk.test/**", serve)
                phone.clock.install()
                phone.add_init_script(
                    "localStorage.setItem('desk-alerts', JSON.stringify({pomodoro: true}));"
                    "localStorage.setItem('desk-refresh-interval', '0');"
                )
                phone.goto("http://desk.test/desk?lang=ja&preset=focus")
                expect(phone.locator("#desk-refresh")).to_be_enabled()
                primary = phone.locator("#desk-pomo-primary")
                status = phone.locator("#desk-pomo-status")
                timer = phone.locator("#desk-pomodoro")
                meter = phone.locator("#desk-pomodoro-progress")
                stop = phone.locator("#desk-pomo-stop")
                short = phone.locator("#desk-pomo-alternate")
                long = phone.locator("#desk-pomo-long")
                expect(primary).to_have_accessible_name("集中を開始（25分）")
                expect(short).to_have_accessible_name("短い休憩を開始（5分）")
                expect(long).to_have_accessible_name("長い休憩を開始（15分）")
                expect(timer).to_have_attribute("aria-live", "off")
                expect(meter).to_be_hidden()
                zone = phone.locator("#focuswork-zone")
                height = zone.bounding_box()["height"]
                self.assertLess(height, 280)
                expect(zone.locator("#desk-focus-timer")).to_be_hidden()
                expect(zone.locator("#desk-focus-subtasks")).to_be_hidden()
                self.assertEqual(
                    self.focus_scroll_owners(zone),
                    ["cols"],
                )
                settings = phone.locator("#desk-pomo-settings")
                settings.tap()
                editor = phone.locator("#detail-dialog")
                expect(editor).to_be_visible()
                expect(editor.locator("#detail-heading")).to_have_text("ポモドーロの時間設定")
                self.assertAlmostEqual(zone.bounding_box()["height"], height, delta=1)
                length = phone.locator("#desk-pomo-length-focus")
                length.fill("12")
                phone.locator("#detail-close").tap()
                expect(editor).to_be_hidden()
                expect(primary).to_have_accessible_name("集中を開始（25分）")
                settings.tap()
                expect(length).to_have_value("25")
                length.fill("181")
                save = editor.locator("#detail-actions button")
                save.tap()
                expect(editor).to_be_visible()
                self.assertFalse(length.evaluate("input => input.validity.valid"))
                length.fill("1")
                save.tap()
                expect(editor).to_be_hidden()
                expect(primary).to_have_accessible_name("集中を開始（1分）")
                expect(timer).to_have_text("集中 · 01:00")
                primary.press("Enter")
                expect(primary).to_be_focused()
                expect(primary).to_have_text("一時停止")
                expect(status).to_have_text("計測中")
                expect(short).to_be_hidden()
                expect(long).to_be_hidden()
                expect(meter).to_be_visible()
                phone.clock.fast_forward(5000)
                primary.press("Space")
                expect(status).to_have_text("一時停止中")
                frozen = timer.inner_text()
                settings.tap()
                length.fill("2")
                save.tap()
                expect(timer).to_have_text(frozen)
                settings.tap()
                expect(length).to_have_value("2")
                length.fill("1")
                save.tap()
                phone.clock.fast_forward(10000)
                phone.reload()
                expect(phone.locator("#desk-refresh")).to_be_enabled()
                expect(timer).to_have_text(frozen)
                expect(primary).to_have_text("再開")
                primary.tap()
                with phone.expect_response(
                    lambda response: response.url.endswith("/api/items/capture")
                ) as record:
                    phone.clock.fast_forward(61000)
                self.assertTrue(record.value.ok)
                expect(status).to_have_text("集中時間が終了しました")
                expect(phone.locator("#desk-alerts")).to_contain_text(
                    "集中時間が終了しました"
                )
                expect(primary).to_have_accessible_name("短い休憩を開始（5分）")
                expect(stop).to_be_hidden()
                phone.reload()
                expect(phone.locator("#desk-refresh")).to_be_enabled()
                expect(status).to_have_text("集中時間が終了しました")
                primary.tap()
                expect(timer).to_have_text("短い休憩 · 05:00")
                phone.clock.fast_forward(301000)
                expect(status).to_have_text("休憩が終了しました")
                expect(primary).to_have_accessible_name("集中を開始（1分）")
                long.press("Enter")
                expect(primary).to_be_focused()
                stop.press("Enter")
                expect(primary).to_be_focused()
                expect(status).to_have_text("停止しました")
                expect(timer).to_have_text("集中 · 01:00")
                self.assertEqual(
                    source.read_text(encoding="utf-8").count("record:focus_session"), 1
                )
                phone.locator("#layout-open").tap()
                phone.locator('[data-key="add-widget"]').tap()
                phone.locator('[data-key="pick-focushistory"]').tap()
                phone.locator("#layout-close").tap()
                history = phone.locator("#focushistory")
                expect(history).to_contain_text("0:01")
                records = history.get_by_role("button")
                records.press("Enter")
                expect(phone.locator("#detail-dialog")).to_be_visible()
                phone.locator("#detail-close").tap()

                def reject_history(route):
                    route.fulfill(
                        status=503, json={"detail": "Focus history write unavailable"}
                    )

                phone.route("**/api/items/capture", reject_history)
                primary.press("Enter")
                phone.clock.fast_forward(61_000)
                expect(phone.locator("#feedback")).to_contain_text(
                    "Focus history write unavailable"
                )
                expect(records).to_have_count(1)
                self.assertEqual(
                    source.read_text(encoding="utf-8").count("record:focus_session"), 1
                )
                phone.unroute("**/api/items/capture", reject_history)
                phone.evaluate(
                    """localStorage.setItem('desk-pomodoro', JSON.stringify({
                        phase: 'long', until: 0, remaining: 32000
                    }));"""
                )
                phone.goto("http://desk.test/desk?lang=en&preset=focus")
                expect(phone.locator("#desk-refresh")).to_be_enabled()
                expect(primary).to_have_text("Resume")
                expect(status).to_have_text("Paused")
                expect(timer).to_have_text("Long break · 00:32")

    def test_mobile_capture_with_keyboard(self):
        try:
            from fastapi.testclient import TestClient
            from playwright.sync_api import expect, sync_playwright
        except ImportError:
            self.skipTest("Optional Web/Playwright dependencies unavailable")

        from lifetxt import bootstrap_legacy_surfaces

        bootstrap_legacy_surfaces()
        from lifetxt.webapp import create_app

        with (
            tempfile.TemporaryDirectory() as directory,
            sync_playwright() as playwright,
        ):
            executable = browser_path() or playwright.chromium.executable_path
            if not Path(executable).is_file():
                self.skipTest("Optional Chromium unavailable")
            source = Path(directory, "life.txt")
            source.write_text('[ ] T "Sample task"\n', encoding="utf-8")
            with (
                TestClient(create_app(paths=[str(source)])) as client,
                playwright.chromium.launch(
                    executable_path=executable, headless=True, args=["--no-sandbox"]
                ) as browser,
            ):

                def serve(route):
                    url = urlsplit(route.request.url)
                    response = client.request(
                        route.request.method,
                        url.path + ("?" + url.query if url.query else ""),
                        content=route.request.post_data_buffer,
                        headers={
                            key: value
                            for key, value in route.request.headers.items()
                            if key in {"content-type", "if-match"}
                        },
                    )
                    route.fulfill(
                        status=response.status_code,
                        headers=dict(response.headers),
                        body=response.content,
                    )

                phone = browser.new_page(
                    viewport={"width": 390, "height": 844},
                    is_mobile=True,
                    has_touch=True,
                )
                phone.route("http://desk.test/**", serve)
                phone.goto("http://desk.test/desk?lang=ja")
                expect(phone.locator("#desk-refresh")).to_be_enabled()
                phone.locator('#desk-jump a[href="#capture-zone"]').tap()
                input_field = phone.locator("#capture-text")
                form = phone.locator("#capture-form")
                syntax = form.locator("#capture-syntax")
                submit = form.locator("button[type=submit]")
                preview = phone.locator("#capture-preview")
                expect(input_field).to_be_in_viewport()
                expect(input_field).to_have_attribute("autocorrect", "off")
                expect(input_field).to_have_attribute("autocapitalize", "none")
                expect(input_field).to_have_attribute("spellcheck", "false")
                input_field.tap()
                phone.evaluate(
                    """() => {
                        Object.defineProperties(visualViewport, {
                            height: {value: 245, configurable: true},
                            offsetTop: {value: 23, configurable: true}
                        });
                        visualViewport.dispatchEvent(new Event('resize'));
                    }"""
                )
                expect(phone.locator("body")).to_have_attribute(
                    "data-desk-keyboard", ""
                )
                phone.wait_for_function(
                    """() => {
                        const canvas = document.getElementById('cols').getBoundingClientRect();
                        const form = document.getElementById('capture-form').getBoundingClientRect();
                        return form.top >= canvas.top - 1 && form.bottom <= canvas.bottom + 1;
                    }"""
                )
                expect(input_field).to_be_focused()
                with phone.expect_event(
                    "requestfinished",
                    predicate=lambda request: request.url.endswith(
                        "/api/quick/resolve"
                    ),
                ) as rejected_preview:
                    input_field.fill("[ ]")
                # A completed preview round trip must not show unfinished-input errors.
                self.assertFalse(rejected_preview.value.response().ok)
                phone.evaluate("() => new Promise(requestAnimationFrame)")
                expect(preview).to_be_empty()
                input_field.press("Enter")
                expect(preview).to_have_attribute("data-error", "")
                expect(preview).not_to_be_empty()
                expect(input_field).to_have_value("[ ]")

                with phone.expect_response("**/api/quick/resolve"):
                    input_field.fill("Test quick add from the phone ^today")
                expect(preview).to_contain_text("due:")
                expect(preview).not_to_have_attribute("data-error", "")
                self.assertFalse(
                    input_field.evaluate(
                        """el => el.dispatchEvent(new KeyboardEvent('keydown', {
                        key: 'Enter', keyCode: 229, bubbles: true, cancelable: true
                    }))"""
                    )
                )
                captures = []

                def record_capture(request):
                    if request.url.endswith("/api/items/capture"):
                        captures.append(request)

                phone.on("request", record_capture)
                input_field.dispatch_event("compositionstart")
                input_field.press("Enter")
                with phone.expect_response("**/api/quick/resolve"):
                    input_field.dispatch_event("compositionend")
                self.assertEqual(captures, [])
                phone.remove_listener("request", record_capture)
                input_field.press("Enter")
                expect(input_field).to_have_value("")
                self.assertIn(
                    "Test quick add from the phone",
                    source.read_text(encoding="utf-8"),
                )

                syntax.select_option("todo")
                input_field.fill("(A) Capture from todo.txt +Study")
                input_field.press("Enter")
                expect(preview).to_contain_text("Capture from todo.txt")
                expect(submit).to_have_text("追加を確定")
                self.assertNotIn(
                    "Capture from todo.txt", source.read_text(encoding="utf-8")
                )
                submit.tap()
                expect(input_field).to_have_value("")
                self.assertIn(
                    "Capture from todo.txt",
                    source.read_text(encoding="utf-8"),
                )
                phone.evaluate(
                    """() => {
                        delete visualViewport.height;
                        delete visualViewport.offsetTop;
                        visualViewport.dispatchEvent(new Event('resize'));
                    }"""
                )
                expect(phone.locator("#desk-jump")).to_be_visible()

    def test_item_posting_dialog(self):
        try:
            from fastapi.testclient import TestClient
            from playwright.sync_api import expect, sync_playwright
        except ImportError:
            self.skipTest("Optional Web/Playwright dependencies unavailable")

        from lifetxt import bootstrap_legacy_surfaces

        bootstrap_legacy_surfaces()
        from lifetxt.webapp import create_app

        with (
            tempfile.TemporaryDirectory() as directory,
            sync_playwright() as playwright,
        ):
            executable = browser_path() or playwright.chromium.executable_path
            if not Path(executable).is_file():
                self.skipTest("Optional Chromium unavailable")
            source = Path(directory, "life.txt")
            source.write_text('[ ] T "Original task"\n', encoding="utf-8")
            app = create_app(
                paths=[str(source)], config={"web": {"revision_mode": "required"}}
            )
            with (
                TestClient(app) as client,
                playwright.chromium.launch(
                    executable_path=executable, headless=True, args=["--no-sandbox"]
                ) as browser,
            ):
                fault = None
                posts = []

                def serve(route):
                    nonlocal fault
                    request = route.request
                    url = urlsplit(request.url)
                    posting = url.path == "/api/items" and request.method == "POST"
                    if posting:
                        posts.append(request.post_data_json)
                        self.assertTrue(request.headers.get("if-match"))
                        if fault == "concurrent":
                            with source.open("a", encoding="utf-8") as handle:
                                handle.write('[ ] T "Concurrent update"\n')
                    response = client.request(
                        request.method,
                        url.path + ("?" + url.query if url.query else ""),
                        content=request.post_data_buffer,
                        headers={
                            name: value
                            for name, value in request.headers.items()
                            if name in {"content-type", "if-match"}
                        },
                    )
                    if posting and fault == "unknown":
                        self.assertEqual(response.status_code, 201)
                        route.fulfill(status=503, json={"detail": "Response lost"})
                    else:
                        route.fulfill(
                            status=response.status_code,
                            headers=dict(response.headers),
                            body=response.content,
                        )

                page = browser.new_page(
                    viewport={"width": 390, "height": 844},
                    is_mobile=True,
                    has_touch=True,
                )
                page.route("http://desk.test/**", serve)
                page.goto("http://desk.test/desk?lang=ja")
                expect(page.locator("#desk-refresh")).to_be_enabled()
                capture = page.locator("#capture-text")
                capture.fill("Unsent quick draft")
                expand = page.locator("#capture-expand")
                expand.tap()
                capture_dialog = page.locator("#capture-dialog")
                expect(capture_dialog).to_be_visible()
                expect(capture_dialog.locator("#capture-text")).to_have_value("Unsent quick draft")
                capture_dialog.locator("#capture-text").fill("Edited quick draft")
                capture_dialog.locator("#capture-dialog-close").tap()
                expect(capture_dialog).to_be_hidden()
                expect(capture).to_have_value("Edited quick draft")
                expect(expand).to_be_focused()
                capture.fill("Unsent quick draft")
                quick_opener = page.locator("#capture-zone").get_by_role("button", name="ダイアログで新規追加")
                quick_opener.tap()
                dialog = page.locator("#detail-dialog")
                expect(dialog.locator("#post-item-title")).to_be_focused()
                expect(dialog.locator("#post-item-type")).to_have_value("T")
                page.keyboard.press("Escape")
                expect(dialog).to_be_hidden()
                expect(capture).to_have_value("Unsent quick draft")
                expect(quick_opener).to_be_focused()
                zone = page.locator("#postitem-zone")
                expect(zone).to_be_hidden()
                page.locator("#layout-open").tap()
                page.locator('[data-key="add-widget"]').tap()
                page.locator("#layout-widget-query").fill("アイテムの投稿")
                page.locator('[data-key="pick-postitem"]').tap()
                page.locator("#layout-close").tap()
                opener = zone.get_by_role("button", name="新規アイテム")
                opener.tap()
                dialog = page.locator("#detail-dialog")
                title = dialog.locator("#post-item-title")
                form = dialog.locator("#desk-post-item-form")
                type_select = form.locator("#post-item-type")
                status = form.locator("#post-item-status")
                submit = dialog.get_by_role("button", name="投稿", exact=True)
                expect(title).to_be_focused()
                expect(type_select.locator("option")).to_have_count(9)
                expect(status).to_have_value("[ ]")
                page.keyboard.press("Escape")
                expect(dialog).to_be_hidden()
                expect(opener).to_be_focused()
                self.assertEqual(posts, [])

                opener.tap()
                title.fill("Posted task")
                dialog.locator("#post-item-due").fill("2030-01-02")
                dialog.locator("#post-item-project").fill("Desk project")
                dialog.locator("#post-item-tag").fill("planning")
                form.locator("textarea").fill("First line\nSecond line")
                fault = "concurrent"
                with page.expect_response(
                    lambda response: (
                        response.url.endswith("/api/items")
                        and response.request.method == "POST"
                    )
                ) as conflict:
                    submit.tap()
                self.assertEqual(conflict.value.status, 409)
                expect(dialog.locator("#detail-error")).to_contain_text("更新")
                expect(title).to_have_value("Posted task")
                expect(form.locator("textarea")).to_have_value(
                    "First line\nSecond line"
                )
                self.assertNotIn("Posted task", source.read_text(encoding="utf-8"))
                fault = None
                submit.tap()
                expect(dialog).to_be_hidden()
                expect(opener).to_be_focused()
                self.assertEqual(
                    posts[-1]["details"],
                    {
                        "due": ["2030-01-02"],
                        "project": ["Desk project"],
                        "tag": ["planning"],
                        "body": ["First line\nSecond line"],
                    },
                )
                self.assertEqual(
                    source.read_text(encoding="utf-8").count("Posted task"), 1
                )

                opener.tap()
                title.fill("Posted event")
                type_select.select_option("E")
                dialog.locator("#post-item-on").fill("2030-01-03")
                dialog.locator("#post-item-start").fill("15:00")
                dialog.locator("#post-item-end").fill("14:00")
                submit.tap()
                expect(dialog.locator("#detail-error")).not_to_be_empty()
                self.assertEqual(len(posts), 2)
                dialog.locator("#post-item-end").fill("16:00")
                submit.tap()
                expect(dialog).to_be_hidden()
                self.assertEqual(
                    posts[-1]["details"],
                    {"from": ["2030-01-03T15:00"], "to": ["2030-01-03T16:00"]},
                )

                opener.tap()
                title.fill("Posted message")
                type_select.select_option("M")
                expect(dialog.locator("#post-item-sender")).to_have_value("self")
                submit.tap()
                expect(dialog).to_be_visible()
                self.assertEqual(len(posts), 3)
                dialog.locator("#post-item-recipient").fill("teammate")
                submit.tap()
                expect(dialog).to_be_hidden()
                self.assertEqual(
                    posts[-1]["details"],
                    {"sender": ["self"], "recipient": ["teammate"]},
                )

                opener.tap()
                title.fill("Posted status")
                type_select.select_option("S")
                expect(status).to_have_value("[/]")
                dialog.locator("#post-item-state").fill("working")
                dialog.locator("#post-item-from").fill("2030-01-03T14:00")
                submit.tap()
                expect(dialog).to_be_hidden()
                self.assertEqual(
                    posts[-1]["details"],
                    {
                        "state": ["working"],
                        "person": ["self"],
                        "from": ["2030-01-03T14:00"],
                    },
                )

                opener.tap()
                title.fill("Posted note")
                type_select.select_option("N")
                expect(status).to_have_value("[N]")
                fault = "unknown"
                submit.tap()
                expect(dialog.locator("#detail-error")).to_contain_text("投稿結果")
                expect(submit).to_be_disabled()
                expect(title).to_have_value("Posted note")
                title.press("Enter")
                self.assertEqual(len(posts), 6)
                self.assertEqual(
                    source.read_text(encoding="utf-8").count("Posted note"), 1
                )

                page.evaluate("""() => {
                  const layout = JSON.parse(localStorage.getItem("desk-layout"));
                  const copy = "postitem~0123456789ab";
                  layout.cols.at(-1).push(copy);
                  layout.widgetOptions = {postitem: {postType: "J"}, [copy]: {postType: "E"}};
                  localStorage.setItem("desk-layout", JSON.stringify(layout));
                }""")
                page.reload()
                expect(page.locator("#desk-refresh")).to_be_enabled()
                opener.tap()
                expect(type_select).to_have_value("J")
                expect(status).to_have_value("[N]")
                page.keyboard.press("Escape")
                page.locator('[id="postitem~0123456789ab-zone"] [data-post-item]').tap()
                expect(type_select).to_have_value("E")
                expect(status).to_have_value("[ ]")
                page.keyboard.press("Escape")

                app.state.read_only = True
                page.goto("http://desk.test/desk?lang=en")
                expect(page.locator("#desk-refresh")).to_be_enabled()
                expect(zone.get_by_role("heading", name="Item posting")).to_be_visible()
                expect(zone.get_by_role("button", name="New item")).to_be_disabled()
