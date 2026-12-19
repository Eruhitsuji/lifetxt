"""Desk alert settings and delivery boundaries."""
import shutil
import subprocess
import unittest
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[1] / "lifetxt/web_desk.js").read_text("utf-8")


@unittest.skipUnless(shutil.which("node"), "node is not available")
class DeskAlertTests(unittest.TestCase):
    def test_settings_and_quiet_hours(self):
        start = SCRIPT.index("  const alertSettingsKey")
        end = SCRIPT.index("  function prepareSound", start)
        code = SCRIPT[start:end] + r"""
const assert = require("node:assert/strict");
const hhmm = d => d;
assert.deepEqual(parseAlertLeads("0, 5, 30, 5"), [30, 5, 0]);
for (const v of ["", "1,,2", "-1", "1441", "1.5", "1e2", "1,2,3,4,5,6,7,8,9"])
  assert.equal(parseAlertLeads(v), null);
alerts = readAlerts({events: true, lead: 15, sound: true, system: true});
assert.deepEqual(alerts.leads, [15]);
assert.equal(alertChannel("event", "sound"), true);
assert.equal(alertChannel("reminder", "system"), true);
alerts = readAlerts({leads: [0, 60], channels: {event: {sound: false, system: true}},
  quiet: {enabled: true, start: "22:00", end: "07:00"}});
assert.equal(alertChannel("event", "sound"), false);
assert.equal(alertChannel("event", "system"), true);
assert.equal(alertChannel("reminder", "system"), false);
assert.equal(inAlertQuiet("22:00"), true);
assert.equal(inAlertQuiet("06:59"), true);
assert.equal(inAlertQuiet("07:00"), false);
alerts = readAlerts({quiet: {enabled: true, start: "10:00", end: "12:00"}});
assert.equal(inAlertQuiet("11:00"), true);
assert.equal(inAlertQuiet("12:00"), false);
assert.equal(readAlerts({quiet: {enabled: true, start: "99:00", end: "12:00"}}).quiet.enabled, false);
assert.equal(readAlerts({quiet: {enabled: true, start: "12:00", end: "12:00"}}).quiet.enabled, false);
assert.deepEqual(readAlerts({leads: [-1]}).leads, [10]);
"""
        result = subprocess.run(["node", "-"], input=code, text=True, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)


    def test_event_lead_windows(self):
        start = SCRIPT.index("  function checkAlerts()")
        end = SCRIPT.index("  function renderAlertSettings()", start)
        code = SCRIPT[start:end] + r"""
const assert = require("node:assert/strict");
let now = new Date("2026-12-19T23:30:30Z");
const wallNow = () => now, checkPomodoro = () => {}, checkReminders = () => {};
const alerts = {events: true, reminders: false, leads: [30, 5, 0]};
const loaded = true, calls = [];
const alertEvents = [{time: "00:00", start: "2026-12-20T00:00:00", kind: "E",
  title: "Meeting", record: {id: "meeting"}}];
const raiseAlert = (key, kind, title) => calls.push({key, kind, title});
checkAlerts();
assert.equal(calls.length, 1);
assert.ok(calls[0].key.endsWith(":30"));
now = new Date("2026-12-19T23:55:00Z");
checkAlerts();
assert.ok(calls[1].key.endsWith(":5"));
now = new Date("2026-12-20T00:00:00Z");
checkAlerts();
assert.ok(calls[2].key.endsWith(":0"));
now = new Date("2026-12-20T00:01:00Z");
checkAlerts();
assert.equal(calls.length, 3);
"""
        result = subprocess.run(["node", "-"], input=code, text=True, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)


class DeskAlertBrowserTests(unittest.TestCase):
    def test_settings_persist_and_validate(self):
        try:
            from fastapi.testclient import TestClient
            from playwright.sync_api import expect, sync_playwright
        except ImportError:
            self.skipTest("Web and Playwright dependencies unavailable")
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from urllib.parse import urlsplit
        from tests.test_web_planner_browser import browser_path
        from lifetxt import bootstrap_legacy_surfaces

        executable = browser_path()
        if not executable or not Path(executable).is_file():
            self.skipTest("Chromium unavailable")
        if executable == "/usr/bin/chromium" and not Path("/usr/lib/chromium/chromium").is_file():
            self.skipTest("Chromium launcher has no installed browser")
        bootstrap_legacy_surfaces()
        from lifetxt.webapp import create_app

        with TemporaryDirectory() as directory, sync_playwright() as playwright:
            source = Path(directory, "life.txt")
            source.write_text('[ ] E "Meeting" at:2026-12-19T12:00\n', encoding="utf-8")
            with TestClient(create_app(paths=[str(source)])) as client, playwright.chromium.launch(
                executable_path=executable, headless=True, args=["--no-sandbox"]
            ) as browser:
                page = browser.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))

                def serve(route):
                    url = urlsplit(route.request.url)
                    response = client.get(url.path + ("?" + url.query if url.query else ""))
                    route.fulfill(status=response.status_code, headers=dict(response.headers), body=response.content)

                page.route("http://desk.test/**", serve)
                page.goto("http://desk.test/desk?lang=ja")
                expect(page.locator("#desk-refresh")).to_be_enabled()
                page.locator("#layout-open").click()
                page.locator("#desk-alerts-open").click()
                page.locator("#desk-alert-events").check()
                leads = page.locator("#desk-alert-leads")
                leads.fill("30, 5, 0")
                leads.press("Tab")
                page.locator("#desk-alert-event-sound").check()
                page.locator("#desk-alert-quiet").check()
                page.locator("#desk-alert-quiet-start").fill("23:00")
                page.locator("#desk-alert-quiet-end").fill("06:00")
                page.locator("#desk-alert-quiet-end").press("Tab")
                page.reload()
                expect(page.locator("#desk-refresh")).to_be_enabled()
                page.locator("#layout-open").click()
                page.locator("#desk-alerts-open").click()
                expect(leads).to_have_value("30, 5, 0")
                expect(page.locator("#desk-alert-event-sound")).to_be_checked()
                expect(page.locator("#desk-alert-quiet-start")).to_have_value("23:00")
                leads.fill("9999")
                leads.press("Tab")
                expect(leads).to_have_value("30, 5, 0")
                self.assertEqual(errors, [])
