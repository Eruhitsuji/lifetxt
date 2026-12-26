"""Tests for the Web UI slash commands and the shared command catalog."""

import os
import re
import shutil
import subprocess
import tempfile
import unittest

from lifetxt.tui_app import COMMANDS, COMMANDS_BY_NAME
from lifetxt.web_assets import DESK_HTML_PAGE
from lifetxt.webapp import HTML_PAGE, WEB_COMMAND_NOTES, WEB_COMMANDS

SCRIPT = "\n".join(re.findall(r"<script>(.*?)</script>", HTML_PAGE, re.S))


def _handler_block():
    match = re.search(r"const WEB_COMMAND_HANDLERS = \{(.*?)\n    \};", SCRIPT, re.S)
    assert match, "WEB_COMMAND_HANDLERS block not found in the page"
    return match.group(1)


@unittest.skipUnless(shutil.which("node"), "Node.js unavailable")
class CommandPaletteNavigationTests(unittest.TestCase):
    def _run_palette(self, scenario):
        def extract(start, end):
            offset = SCRIPT.index(start)
            return SCRIPT[offset : SCRIPT.index(end, offset)]

        source = "\n".join(
            (
                extract("const UI_STRINGS = {", "const I18N_PATTERNS"),
                extract("function fuzzyMatch(", "const CMDK_ACTIONS"),
                extract("const CMDK_ACTIONS = [", "let COMMAND_CATALOG"),
                extract("function renderCmdk(", "function _cmdkMoveFocus("),
                extract("function _drawerIdFor(", "function syncDrawerUrlForItem("),
                extract(
                    "async function openItemByLine(", "function syncDrawerFromUrl("
                ),
            )
        )
        harness = (
            r"""
const assert = require("node:assert/strict");
const noop = () => {};
const newItem = noop, refreshAll = noop, toggleDarkMode = noop;
const toggleDisplayMode = noop, toggleKioskMode = noop, toggleAgendaBlocked = noop;
const openUndoHistoryModal = noop, jumpToLine = noop, openHelpModal = noop;
const appConfig = {ids: {key: "ref"}}, currentItems = [], location = {};
const RECENT_ITEMS_STORAGE_KEY = "lifetxt_recent_items";
let storedHistory = "[]";
const localStorage = {
  getItem: () => storedHistory,
  setItem: (key, value) => { storedHistory = value; },
};
const list = {appendChild: noop};
const document = {getElementById: () => list,
                  createElement: () => ({addEventListener: noop})};
const escapeHtml = text => text;
let _cmdkIndex, _cmdkEntries, workspace, japanese = false;
const t = label => japanese ? UI_STRINGS.ja[label] || label : label;
const switchWorkspace = view => { workspace = view; };
"""
            + source
            + scenario
        )
        # UI_STRINGS exceeds the Windows command-line limit, so run from a file.
        with tempfile.TemporaryDirectory() as tmp:
            script = os.path.join(tmp, "harness.js")
            with open(script, "w", encoding="utf-8") as handle:
                handle.write(harness)
            result = subprocess.run(
                ["node", script],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=10,
            )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_bilingual_workspace_search_runs_the_existing_navigation_paths(self):
        self._run_palette(
            r"""
for (const [en, ja, destination] of [
  ["Today", "今日", "today"],
  ["Priority Matrix", "優先度マトリクス", "matrix"],
  ["Server", "サーバー", "server"],
  ["Personal Context", "パーソナルコンテキスト", "context"],
  ["Procedures", "手順書", "/procedures"],
  ["Planner", "プランナー", "/planner"],
  ["Quick Capture", "クイックキャプチャ", "/capture"],
  ["State", "クイックステータス", "/state"],
]) {
  for (const localized of [false, true]) {
    japanese = localized;
    for (const query of [en, ja]) {
      renderCmdk(query);
      const entry = _cmdkEntries.find(item => item.label === t("Go to " + en));
      assert.ok(entry, query);
      workspace = null;
      location.href = null;
      entry.run();
      assert.equal(workspace || location.href, destination);
    }
  }
}
"""
        )

    def test_action_synonyms_find_existing_actions_in_japanese_and_english(self):
        self._run_palette(
            r"""
for (const [query, expected] of [
  ["バックアップ", "Go to Server"],
  ["backup", "Go to Server"],
  ["集中", "Go to Focus"],
  ["concentrate", "Go to Focus"],
  ["振り返り", "Go to Review"],
  ["statistics", "Go to Stats"],
  ["クイック追加", "Go to Quick Capture"],
]) {
  renderCmdk(query);
  assert.ok(_cmdkEntries.some(entry => entry.label === t(expected)), query);
}
"""
        )

    def test_palette_shows_only_declared_action_shortcuts(self):
        self._run_palette(
            r"""
renderCmdk("");
const actions = Object.fromEntries(_cmdkEntries
  .filter(entry => entry.section === "Actions")
  .map(entry => [entry.label, entry.hint]));
assert.equal(actions["New item"], "N");
assert.equal(actions["Toggle quick-add bar"], "Q");
assert.equal(actions["Refresh all"], "R");
assert.equal(actions["Toggle dark mode"], "D");
assert.equal(actions["Toggle fullscreen"], "F");
assert.equal(actions["Go to Planner"], "");
"""
        )

    def test_recent_history_reopens_the_current_record_by_exact_id(self):
        self._run_palette(
            r"""
const requests = [], opened = [], selected = [], errors = [];
const target = {id: "2", title: "Renamed", line: 8, source: "secondary.txt", type: "T"};
const neighboring = {title: "Different record", line: 2, source: "primary.txt"};
const openDrawer = (item, mode) => opened.push([item, mode]);
const selectItem = item => selected.push(item);
const showToast = (message, kind) => errors.push([message, kind]);
const api = async (url, options) => {
  requests.push([url, options]);
  if (url === "/api/items/id/2") return {item: target};
  if (url === "/api/items/2") return {item: neighboring};
  throw Object.assign(new Error("missing"), {status: 404});
};
storedHistory = JSON.stringify([
  {key: "2", line: 2, source: "secondary.txt", title: "Original", type: "T"},
  {key: "primary.txt:3:No ID", line: 3, source: "primary.txt", title: "No ID"},
  {id: "deleted", title: "Deleted"},
  null,
]);
// A filtered list contains a different record at the old line.
currentItems.push(neighboring);
(async () => {
  renderCmdk("");
  const entries = _cmdkEntries.filter(row => row.section === "Recently Opened");
  assert.deepEqual(entries.map(row => row.hint), ["2", "deleted"]);
  await entries[0].run();
  await entries[1].run();
  assert.deepEqual(opened, [[target, "push"]]);
  assert.deepEqual(selected, [target]);
  assert.deepEqual(requests, [
    ["/api/items/id/2", {cache: "no-store"}],
    ["/api/items/id/deleted", {cache: "no-store"}],
  ]);
  assert.deepEqual(errors, [['No record found for id "deleted".', "error"]]);

  rememberRecentItem(neighboring);
  assert.equal(JSON.parse(storedHistory).length, 4);
  rememberRecentItem({...target, id: undefined, details: {ref: ["2"]}});
  assert.deepEqual(JSON.parse(storedHistory), [
    {id: "2", title: "Renamed", type: "T"},
    {id: "deleted", title: "Deleted"},
  ]);
  await openItemById("2", "none");
  await openItemByLine(2);
  assert.deepEqual(opened.slice(1), [[target, "none"], [neighboring, "push"]]);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
        )


class CommandCatalogTests(unittest.TestCase):
    """The catalog is derived from the TUI registry, so the two cannot drift."""

    def _client(self, content="[ ] T A id:t1 project:work\n"):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest("FastAPI test client is unavailable: %s" % exc)
        from lifetxt.webapp import create_app

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, "life.txt")
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        config = {"timer": {"state_file": os.path.join(tmp.name, "timer.json")}}
        try:
            return TestClient(
                create_app([path], writable_path=path, config=config)
            ), path
        except Exception as exc:
            self.skipTest("FastAPI test client could not start: %s" % exc)

    def test_catalog_lists_every_tui_command(self):
        client, _path = self._client()

        payload = client.get("/api/commands").json()

        self.assertEqual(len(COMMANDS), payload["count"])
        self.assertEqual(
            sorted(c.name for c in COMMANDS),
            sorted(row["name"] for row in payload["commands"]),
        )

    def test_exact_item_route_follows_numeric_id_after_line_moves(self):
        client, path = self._client('[ ] T "Original" id:2\n')
        self.assertEqual(client.get("/api/items/id/2").json()["item"]["line"], 1)

        with open(path, "w", encoding="utf-8") as handle:
            handle.write('[ ] T "Different"\n[ ] T "Other"\n[ ] T "Renamed" id:2\n')

        self.assertEqual(client.get("/api/items/2").json()["item"]["title"], "Other")
        reopened = client.get("/api/items/id/2").json()["item"]
        self.assertEqual((reopened["title"], reopened["line"]), ("Renamed", 3))

        with open(path, "w", encoding="utf-8") as handle:
            handle.write('[ ] T "Different"\n[ ] T "Other"\n')
        self.assertEqual(client.get("/api/items/id/2").status_code, 404)

    def test_catalog_carries_alias_usage_and_summary(self):
        client, _path = self._client()

        rows = {
            row["name"]: row for row in client.get("/api/commands").json()["commands"]
        }

        done = rows["done"]
        self.assertEqual(COMMANDS_BY_NAME["done"].summary, done["summary"])
        self.assertEqual(COMMANDS_BY_NAME["done"].usage, done["usage"])
        self.assertEqual("d", done["alias"])

    def test_terminal_only_commands_are_marked_with_a_reason(self):
        client, _path = self._client()

        rows = {
            row["name"]: row for row in client.get("/api/commands").json()["commands"]
        }

        self.assertFalse(rows["edit"]["web"])
        self.assertTrue(rows["edit"]["note"], "an unsupported command must explain why")
        self.assertTrue(rows["done"]["web"])

    def test_web_commands_are_all_real_commands(self):
        unknown = WEB_COMMANDS - set(COMMANDS_BY_NAME)

        self.assertEqual(set(), unknown)

    def test_every_note_refers_to_a_real_command(self):
        unknown = set(WEB_COMMAND_NOTES) - set(COMMANDS_BY_NAME)

        self.assertEqual(set(), unknown)


class BrowserHandlerTests(unittest.TestCase):
    """The page must actually implement what the catalog advertises."""

    def test_every_supported_command_has_a_browser_handler(self):
        handlers = set(re.findall(r"^      ([a-z_]+): async", _handler_block(), re.M))

        self.assertEqual(
            set(), WEB_COMMANDS - handlers, "advertised but not implemented"
        )
        self.assertEqual(
            set(), handlers - WEB_COMMANDS, "implemented but not advertised"
        )

    def test_handlers_only_call_functions_that_exist(self):
        # A typo here is a ReferenceError the moment the command runs, which
        # brace-counting and syntax checks do not catch.
        block = _handler_block()
        called = set(re.findall(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\s*\(", block))
        builtins = {
            "String",
            "Array",
            "JSON",
            "Error",
            "Number",
            "Object",
            "Boolean",
            "Set",
            "Map",
            "if",
            "for",
            "while",
            "switch",
            "catch",
            "return",
            "async",
            "await",
            "function",
            "parseInt",
            "parseFloat",
            "isNaN",
            "encodeURIComponent",
            "decodeURIComponent",
            "setTimeout",
            "clearTimeout",
            "console",
            "fetch",
            "Date",
            "Math",
            "RegExp",
            "split",
        }
        missing = []
        for name in sorted(called - builtins):
            declared = (
                re.search(r"\bfunction\s+%s\b" % re.escape(name), SCRIPT)
                or re.search(r"\b(?:const|let|var)\s+%s\b" % re.escape(name), SCRIPT)
                or re.search(r"\.%s\s*\(" % re.escape(name), SCRIPT)
                or re.search(r"\b%s\s*[:=]\s*(?:async\s*)?\(" % re.escape(name), SCRIPT)
            )
            if not declared:
                missing.append(name)

        self.assertEqual([], missing, "handlers reference undefined functions")

    def test_command_state_variables_are_declared(self):
        for name in (
            "COMMAND_CATALOG",
            "bulkSelectedLines",
            "currentItems",
            "selectedItem",
        ):
            self.assertTrue(
                re.search(r"\b(?:const|let|var)\s+%s\b" % name, SCRIPT), name
            )

    def test_palette_renders_commands_and_loads_the_catalog(self):
        for probe in (
            "runWebCommand",
            "renderCmdkCommands",
            "loadCommandCatalog",
            '"/api/commands"',
            "Type / for commands",
        ):
            self.assertIn(probe, HTML_PAGE, probe)

    def test_help_table_documents_the_slash_entry_point(self):
        self.assertIn("Ctrl+K then /", HTML_PAGE)

    def test_page_javascript_braces_and_parens_balance(self):
        self.assertEqual(SCRIPT.count("{"), SCRIPT.count("}"))
        self.assertEqual(SCRIPT.count("("), SCRIPT.count(")"))


class DeskCommandParityTests(unittest.TestCase):
    def test_desk_handles_every_web_command(self):
        handlers = DESK_HTML_PAGE.split("async function runDeskCommand", 1)[1].split(
            "function setShareView", 1
        )[0]
        self.assertEqual(WEB_COMMANDS, set(re.findall(r'case "([a-z]+)":', handlers)))
        self.assertIn('api("/api/commands")', DESK_HTML_PAGE)

    @unittest.skipUnless(shutil.which("node"), "Node.js unavailable")
    def test_desk_resolves_shared_aliases_and_preserves_search_terms(self):
        script = DESK_HTML_PAGE.split("function parseDeskCommand", 1)[1].split(
            "function renderDeskCommandCatalog", 1
        )[0]
        code = (
            "function parseDeskCommand"
            + script
            + r"""
const assert = require("node:assert/strict");
const catalog = [
  {name: "search", alias: "f", web: true},
  {name: "done", alias: "d", web: true},
  {name: "edit", alias: "e", web: false},
];
assert.deepEqual(parseDeskCommand("Alpha beta", catalog), {name: "search", arg: "Alpha beta"});
assert.deepEqual(parseDeskCommand("/F Alpha beta", catalog), {name: "search", arg: "Alpha beta", terminalOnly: false});
assert.equal(parseDeskCommand("/srch tag:home", catalog).name, "search");
assert.equal(parseDeskCommand("/d", catalog).name, "done");
assert.equal(parseDeskCommand("/e", catalog).terminalOnly, true);
assert.equal(parseDeskCommand("/", catalog).name, "");
"""
        )
        result = subprocess.run(
            ["node", "-"], input=code, text=True, capture_output=True, timeout=10
        )
        self.assertEqual(0, result.returncode, result.stderr)

    @unittest.skipUnless(shutil.which("node"), "Node.js unavailable")
    def test_desk_command_batch_stops_at_conflict_without_upgrading_snapshot(self):
        script = DESK_HTML_PAGE.split("async function updateCommandItems", 1)[1].split(
            "function commandDetailChange", 1
        )[0]
        code = (
            "async function updateCommandItems"
            + script
            + r"""
const assert = require("node:assert/strict");
const targets = [{line: 2}, {line: 3}, {line: 1}];
let commandTarget = null, commandItem = null, commandMarks = [...targets];
let searchQuery = null;
const recordRevisions = new Map(targets.map(item => [item, '"before"']));
const isEditable = item => targets.includes(item);
const requireCommandWrite = () => {};
const $ = () => ({close() {}});
const mutate = run => run();
const pathFor = item => "/api/items/" + item.line;
const itemRef = item => item;
const sameRef = (left, right) => left === right;
const t = {commandPartial: "partial", noRevision: "missing revision"};
const fmt = (label, args) => label + ":" + args.n + ":" + args.error;
const called = [];
async function api(path, options) {
  called.push([path, options.expectedRevision]);
  if (called.length === 2) throw Error("conflict");
  const result = {};
  recordRevisions.set(result, '"after-own-write"');
  return result;
}
(async () => {
  await assert.rejects(updateCommandItems(() => ({}), {remove: true}), /partial:1:conflict/);
  assert.deepEqual(called, [
    ["/api/items/3", '"before"'],
    ["/api/items/2", '"after-own-write"'],
  ]);
  assert.equal(commandMarks.length, 0);
  commandMarks = [...targets];
  recordRevisions.set(targets[0], '"newer"');
  await assert.rejects(updateCommandItems(() => ({}), {remove: true}), /missing revision/);
  assert.equal(called.length, 2);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
        )
        result = subprocess.run(
            ["node", "-"], input=code, text=True, capture_output=True, timeout=10
        )
        self.assertEqual(0, result.returncode, result.stderr)


class CommandBackingEndpointTests(unittest.TestCase):
    """Every endpoint a browser command calls must exist and behave."""

    def _client(self):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest("FastAPI test client is unavailable: %s" % exc)
        from lifetxt.webapp import create_app

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, "life.txt")
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("[ ] T Write_Report id:t1 project:work\n[ ] T Second id:t2\n")
        config = {"timer": {"state_file": os.path.join(tmp.name, "timer.json")}}
        try:
            return TestClient(
                create_app([path], writable_path=path, config=config)
            ), path
        except Exception as exc:
            self.skipTest("FastAPI test client could not start: %s" % exc)

    def test_due_command_can_resolve_a_date_token(self):
        # /due relies on this; without it the browser would write "undefined".
        client, _path = self._client()

        response = client.post("/api/shorthand/parse", json={"date": "+3d"})

        self.assertEqual(200, response.status_code)
        self.assertRegex(response.json()["date"], r"^\d{4}-\d{2}-\d{2}$")

    def test_due_command_rejects_an_invalid_date_token(self):
        client, _path = self._client()

        response = client.post("/api/shorthand/parse", json={"date": "notadate"})

        self.assertEqual(400, response.status_code)

    def test_parse_without_a_date_still_returns_the_token_reference(self):
        client, _path = self._client()

        payload = client.post(
            "/api/shorthand/parse", json={"text": "Buy milk @home"}
        ).json()

        self.assertNotIn("date", payload)
        self.assertTrue(payload["date_tokens"])
        self.assertEqual(["home"], payload["details"]["project"])

    def test_add_command_endpoint(self):
        client, _path = self._client()

        response = client.post("/api/items/capture", json={"text": "From command @web"})

        self.assertEqual(201, response.status_code)
        self.assertIn("project:web", response.json()["line"])

    def test_state_command_endpoint(self):
        client, _path = self._client()

        self.assertEqual(
            201, client.post("/api/status", json={"state": "busy"}).status_code
        )

    def test_done_and_delete_command_endpoints(self):
        client, path = self._client()

        updated = client.put(
            "/api/items/1",
            json={
                "status": "[x]",
                "type": "T",
                "title": "Write_Report",
                "details": {"id": ["t1"]},
            },
        )
        deleted = client.delete("/api/items/2")

        self.assertEqual(200, updated.status_code)
        self.assertEqual(200, deleted.status_code)
        with open(path, "r", encoding="utf-8") as handle:
            content = handle.read()
        self.assertIn("[x] T Write_Report", content)
        self.assertNotIn("Second", content)


class TimerEndpointTests(unittest.TestCase):
    """`/timer` in the browser needs Web API endpoints the CLI already had."""

    def _client(self):
        try:
            from fastapi.testclient import TestClient
        except Exception as exc:
            self.skipTest("FastAPI test client is unavailable: %s" % exc)
        from lifetxt.webapp import create_app

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, "life.txt")
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write("[ ] T A id:t1\n[ ] T B id:t2\n")
        config = {"timer": {"state_file": os.path.join(tmp.name, "timer.json")}}
        try:
            return TestClient(
                create_app([path], writable_path=path, config=config)
            ), path
        except Exception as exc:
            self.skipTest("FastAPI test client could not start: %s" % exc)

    def _read(self, path):
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read()

    def test_idle_then_start_then_stop(self):
        client, path = self._client()

        self.assertFalse(client.get("/api/timer").json()["running"])

        started = client.post("/api/timer", json={"action": "start", "id": "t1"})
        self.assertEqual(200, started.status_code)
        self.assertTrue(client.get("/api/timer").json()["running"])

        stopped = client.post("/api/timer", json={"action": "stop"})
        self.assertEqual(200, stopped.status_code)
        self.assertTrue(stopped.json()["elapsed_written"])
        self.assertIn("elapsed:", self._read(path))

    def test_second_start_conflicts(self):
        client, _path = self._client()
        client.post("/api/timer", json={"action": "start", "id": "t1"})

        response = client.post("/api/timer", json={"action": "start", "id": "t2"})

        self.assertEqual(409, response.status_code)

    def test_cancel_discards_without_writing_elapsed(self):
        client, path = self._client()
        client.post("/api/timer", json={"action": "start", "id": "t1"})

        response = client.post("/api/timer", json={"action": "cancel"})

        self.assertFalse(response.json()["elapsed_written"])
        self.assertNotIn("elapsed:", self._read(path))
        self.assertFalse(client.get("/api/timer").json()["running"])

    def test_stop_without_a_timer_conflicts(self):
        client, _path = self._client()

        self.assertEqual(
            409, client.post("/api/timer", json={"action": "stop"}).status_code
        )

    def test_start_requires_an_id(self):
        client, _path = self._client()

        self.assertEqual(
            400, client.post("/api/timer", json={"action": "start"}).status_code
        )

    def test_unknown_action_is_rejected(self):
        client, _path = self._client()

        self.assertEqual(
            400, client.post("/api/timer", json={"action": "explode"}).status_code
        )

    def test_timer_endpoints_do_not_write_to_stdout(self):
        # The timer helpers print for CLI use; a server must stay quiet.
        import io as _io
        from contextlib import redirect_stdout

        client, _path = self._client()
        buffer = _io.StringIO()
        with redirect_stdout(buffer):
            client.post("/api/timer", json={"action": "start", "id": "t1"})
            client.post("/api/timer", json={"action": "stop"})

        self.assertEqual("", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
