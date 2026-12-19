"""Game projection, packaged pages, and compatibility with existing records."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("node"), "Node.js unavailable")
class GameProjectionTests(unittest.TestCase):
    def test_projection_and_settings(self):
        script = r"""
const assert = require("node:assert/strict");
require(process.argv[1]);
const game = globalThis.LifeGame;
const store = new Map();
globalThis.localStorage = {
  getItem: key => store.get(key) ?? null,
  setItem: (key, value) => store.set(key, value)
};
assert.equal(game.read().enabled, false);
assert.throws(() => game.save({enabled: true, scope: "person"}));
game.save({enabled: true, scope: "unassigned", task: 15, habit: 10, level: 100});
const item = (id, type, status, details) => ({id, type, status, title: id, details});
const records = [
  item("a", "T", "[x]", {done: ["2026-12-18"]}),
  item("b", "T", "[ ]", {due: ["2026-12-19"]}),
  item("c", "T", "[x]", {due: ["2026-12-18"]}),
  item("d", "T", "[x]", {done: ["2026-12-20"]}),
  item("h", "H", "[ ]", {done: ["2026-12-17", "2026-12-17", "2026-12-18", "2026-12-19"],
    habit_minimum_done: ["2026-12-18"], habit_rest: ["2026-12-19"]}),
  item("other", "T", "[x]", {done: ["2026-12-18"], assignee: ["alice"]}),
  item("dup", "T", "[x]", {done: ["2026-12-18"]}),
  item("dup", "T", "[x]", {done: ["2026-12-18"]}),
  item("", "T", "[x]", {done: ["2026-12-18"]}),
  item("bad", "T", "[x]", {done: ["2026-02-30"]}),
  item("event", "E", "[x]", {done: ["2026-12-18"]})
];
const config = game.read(), date = "2026-12-19";
const result = game.project(records, config, date);
assert.equal(result.xp, 30);
assert.equal(result.level, 1);
assert.equal(result.events.length, 3);
assert.deepEqual(result.quests.map(q => q.item.id), ["b"]);
assert.deepEqual(game.project(records, config, date), result);
records[0].status = "[ ]";
assert.equal(game.project(records, config, date).xp, 15);
assert.equal(game.project(records, {...config, enabled: false}, date).xp, 0);
assert.equal(game.project(records, {...config, scope: "person", person: "alice"}, date).xp, 15);
assert.equal(game.project(records, {...config, task: 50, level: 10}, date).level, 2);
assert.equal(game.day("2024-02-29"), "2024-02-29");
assert.equal(game.day("2025-02-29"), "");
assert.equal(game.settings({task: -1, level: 1e9}).task, 15);
"""
        run = subprocess.run(
            ["node", "-e", script, str(ROOT / "lifetxt/web_game_model.js")],
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(run.returncode, 0, run.stderr)


class GamePageTests(unittest.TestCase):
    def test_packaged_assets_and_desk_widgets(self):
        from lifetxt.web_assets import DESK_HTML_PAGE, GAME_HTML_PAGE

        for marker in ("__GAME_JS__", "__GAME_CSS__"):
            self.assertNotIn(marker, GAME_HTML_PAGE)
        self.assertIn("globalThis", GAME_HTML_PAGE)
        self.assertIn('id="gameprogress-zone"', DESK_HTML_PAGE)
        self.assertIn('id="gamequests-zone"', DESK_HTML_PAGE)
        self.assertIn("LifeGame.project", DESK_HTML_PAGE)

    def test_route_and_read_only_data(self):
        try:
            from fastapi.testclient import TestClient
        except ImportError:
            self.skipTest("Web extras unavailable")
        from lifetxt import bootstrap_legacy_surfaces

        bootstrap_legacy_surfaces()
        from lifetxt.webapp import create_app

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory, "life.txt")
            original = '[x] T "Example" id:task1 done:2026-12-18\n'
            path.write_text(original, encoding="utf-8")
            with TestClient(create_app([os.fspath(path)], read_only=True)) as client:
                response = client.get("/game?lang=ja")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["cache-control"], "no-store")
                self.assertIn('<html lang="ja">', response.text)
                self.assertEqual(client.get("/api/items?type=T,H").status_code, 200)
            self.assertEqual(path.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
