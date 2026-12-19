"""Optional browser coverage for game settings, Desk and existing Pomodoro."""

import json
import re
import socket
import tempfile
import threading
import time
import unittest
from datetime import date
from pathlib import Path
from urllib.parse import urlencode

from tests.test_web_planner_browser import browser_path


class GameBrowserTests(unittest.TestCase):
    def test_game_and_desk_share_settings(self):
        try:
            import uvicorn
            from playwright.sync_api import expect, sync_playwright
            import fastapi  # noqa: F401
        except ImportError:
            self.skipTest("Web and Playwright dependencies unavailable")
        executable = browser_path()
        if not executable or not Path(executable).is_file():
            self.skipTest("Chromium unavailable")
        if (
            executable == "/usr/bin/chromium"
            and not Path("/usr/lib/chromium/chromium").is_file()
        ):
            self.skipTest("Chromium launcher has no installed browser")
        from lifetxt import bootstrap_legacy_surfaces

        bootstrap_legacy_surfaces()
        from lifetxt.webapp import create_app

        with (
            tempfile.TemporaryDirectory() as directory,
            sync_playwright() as playwright,
        ):
            source = Path(directory, "life.txt")
            day = date.today().isoformat()
            source.write_text(
                f'[x] T "Completed" id:t1 done:{day}\n'
                f'[ ] T "Today task" id:t2 due:{day}\n'
                f'[ ] H "Read" id:h1 done:{day}\n',
                encoding="utf-8",
            )
            app = create_app(
                [str(source)], read_only=True, config={"web": {"timezone": "UTC"}}
            )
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
                        executable_path=executable, headless=True, args=["--no-sandbox"]
                    )
                    try:
                        page = browser.new_page()
                        errors = []
                        page.on("pageerror", lambda error: errors.append(str(error)))
                        base = f"http://127.0.0.1:{port}"
                        page.goto(base + "/?lang=ja")
                        page.locator("#nav-more-summary").click()
                        page.locator('#nav-more a[href="/game"]').click()
                        expect(page).to_have_url(re.compile(r"/game(?:\?|$)"))
                        page.goto(base + "/game?lang=ja")
                        expect(page.locator("#title")).to_have_text("クエスト")
                        expect(page.get_by_role("link", name="トップへ戻る")).to_have_attribute("href", "/?lang=ja")
                        expect(page.locator("#content")).to_be_hidden()
                        page.locator("#enabled").check()
                        page.locator("#save").click()
                        expect(page.locator("#progress")).to_contain_text("25 XP")
                        for selector in ("#add-skill", "#add-goal", "#add-reward"):
                            self.assertTrue(page.locator(selector).evaluate(
                                "button => button.getBoundingClientRect().width < "
                                "button.closest('fieldset').getBoundingClientRect().width * 0.8"
                            ))
                        self.assertTrue(page.locator("#advanced-save").evaluate("""button => {
                          const style = getComputedStyle(button);
                          const expected = ['lineHeight', 'paddingTop', 'paddingBottom',
                            'borderTopWidth', 'borderBottomWidth']
                            .reduce((sum, key) => sum + parseFloat(style[key]), 0);
                          return button.getBoundingClientRect().height <= expected + 2;
                        }"""))
                        expect(page.locator("#quests")).to_contain_text("Today task")
                        page.locator("#add-skill").click()
                        page.locator('[data-field="name"]').fill("Reading")
                        page.locator('[data-field="tags"]').fill("study")
                        page.locator("#goal-select").select_option("t2")
                        page.locator("#add-goal").click()
                        page.locator("#weekly-xp").fill("20")
                        page.locator("#reward-name").fill("Tea")
                        page.locator("#reward-threshold").fill("20")
                        page.locator("#add-reward").click()
                        page.locator("#avatar-select").select_option("star")
                        page.locator("#advanced-save").click()
                        expect(page.locator("#goals")).to_contain_text("Today task")
                        page.locator("#goals summary").first.click()
                        page.locator("#goals .game-item-link").first.click()
                        expect(page.locator("#game-item-title")).to_have_text("Today task")
                        page.locator("#game-item-close").click()
                        expect(page.locator("#weekly")).to_contain_text("25 / 20")
                        expect(page.locator("#avatar-display svg")).to_be_visible()
                        page.locator("#rewards button").click()
                        expect(page.locator("#rewards")).to_contain_text("取得済み")
                        page.locator("#quests a").first.click()
                        expect(page.locator("#game-item-dialog")).to_be_visible()
                        expect(page.locator("#game-item-title")).to_have_text("Today task")
                        expect(page.locator("#game-item-body")).to_contain_text(day)
                        expect(page.locator("#game-item-actions a")).to_have_attribute(
                            "href", "/?id=t2&lang=ja"
                        )
                        page.locator("#game-item-close").click()
                        expect(page.locator("#game-item-dialog")).to_be_hidden()
                        expect(page).to_have_url(re.compile(r"/game\?lang=ja"))
                        desk_script = (
                            Path(__file__).resolve().parents[1] / "lifetxt/web_desk.js"
                        ).read_text(encoding="utf-8")
                        catalog = desk_script[
                            desk_script.index(
                                "  const RECORD_WIDGETS ="
                            ) : desk_script.index("  const RATIOS =")
                        ]
                        blocks = page.evaluate(
                            "source => new Function(source + ';return BLOCKS')()",
                            catalog,
                        )
                        layout = {
                            "v": 1,
                            "cols": [blocks],
                            "hidden": [
                                b
                                for b in blocks
                                if b not in ("gameprogress", "gamequests", "gameweekly", "gamegoals", "gameskills")
                            ],
                            "ratio": "balanced",
                            "font": "m",
                        }
                        page.goto(
                            base
                            + "/desk?"
                            + urlencode({"lang": "ja", "layout": json.dumps(layout)})
                        )
                        expect(page.locator("#gameprogress")).to_contain_text("25 XP")
                        expect(page.locator("#gameweekly")).to_contain_text("25 / 20")
                        expect(page.locator("#gamegoals")).to_contain_text("Today task")
                        expect(page.locator("#gameskills")).to_contain_text("Reading")
                        page.locator("#gamequests .game-item-link").first.click()
                        expect(page.locator("#detail-dialog")).to_be_visible()
                        expect(page.locator("#detail-heading")).to_have_text("Today task")
                        page.locator("#detail-close").click()
                        expect(page.locator("#detail-dialog")).to_be_hidden()
                        page.goto(base + "/desk?lang=ja&preset=game")
                        expect(page.locator("#open-game")).to_have_count(0)
                        expect(page.locator("#gameprogress .game-ring")).to_be_visible()
                        expect(page.locator("#gameprogress .game-widget-link")).to_have_attribute(
                            "href", "/game?lang=ja"
                        )
                        expect(page.locator("#gameweekly .game-metric").first).to_be_visible()
                        expect(page.locator("#gamegoals")).to_contain_text("Today task")
                        self.assertTrue(page.locator("#focuswork-zone").is_visible())
                        self.assertTrue(page.locator("#tasks-zone").is_visible())
                        page.set_viewport_size({"width": 390, "height": 844})
                        page.goto(base + "/game?lang=en")
                        expect(page.locator("#progress .game-ring")).to_be_visible()
                        expect(page.locator("#weekly")).to_contain_text("25 / 20")
                        self.assertTrue(page.evaluate(
                            "document.documentElement.scrollWidth <= window.innerWidth"
                        ))
                        page.locator("#quests .game-item-link").first.press("Enter")
                        expect(page.locator("#game-item-dialog")).to_be_visible()
                        page.keyboard.press("Escape")
                        expect(page.locator("#game-item-dialog")).to_be_hidden()
                        expect(page.get_by_role("link", name="Quest Desk preset")).to_have_attribute(
                            "href", "/desk?lang=en&preset=game"
                        )
                        page.set_viewport_size({"width": 1280, "height": 800})
                        page.goto(base + "/desk?lang=ja&preset=focus")
                        expect(page.locator("#desk-pomo-primary")).to_be_visible()
                        page.locator("#desk-pomo-primary").click()
                        expect(page.locator("#desk-pomo-status")).to_contain_text(
                            "計測中"
                        )
                        page.locator("#desk-pomo-primary").click()
                        expect(page.locator("#desk-pomo-status")).to_contain_text(
                            "一時停止"
                        )
                        self.assertEqual(errors, [])
                    finally:
                        browser.close()
                finally:
                    server.should_exit = True
                    thread.join(timeout=10)
