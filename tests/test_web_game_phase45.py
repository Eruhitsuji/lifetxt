"""Regression coverage for optional game areas, goals and rewards."""

import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("node"), "Node.js unavailable")
class GameAdvancedTests(unittest.TestCase):
    def test_projection_and_scope_storage(self):
        script = r"""
const assert = require("node:assert/strict");
require(process.argv[1]);
const g = globalThis.LifeGame, store = new Map();
globalThis.localStorage = {
  getItem: key => store.get(key) ?? null,
  setItem: (key, value) => store.set(key, value)
};
const config = {enabled: true, scope: "unassigned", task: 15, habit: 10, level: 10};
const item = (id, type, status, details = {}) => ({id, type, status, title: id, details});
const items = [
  item("goal", "N", "[N]", {depends_on: ["a"]}),
  item("a", "T", "[x]", {parent: ["goal"], done: ["2026-12-15"], project: ["P"], tag: ["tag"]}),
  item("b", "T", "[ ]", {parent: ["goal"], depends_on: ["a", "missing"]}),
  item("c", "T", "[x]", {blocks: ["b"], done: ["2026-12-13"], tag: ["tag"]}),
  item("h", "H", "[ ]", {done: ["2026-12-19"], tag: ["tag"]}),
  item("private", "T", "[x]", {owner: ["alice"], done: ["2026-12-19"], parent: ["goal"]})
];
const advanced = {skills: [
  {name: "Project", projects: ["P"]},
  {name: "Tag", tags: ["tag"]}
], goals: ["goal"], weeklyXp: 30, weeklyTasks: 2,
  rewards: [{id: "r", name: "Tea", threshold: 35}], avatar: "star"};
const m = g.project(items, config, "2026-12-19", advanced);
assert.equal(m.xp, 40);
assert.deepEqual(m.skills.map(s => s.xp), [15, 25]);
assert.equal(m.skills[0].matches[0].reason, "project");
assert.equal(m.skills[0].level, 2);
assert.deepEqual([m.goals[0].done, m.goals[0].total], [2, 3]);
assert.deepEqual(m.goals[0].missing, ["missing"]);
assert.deepEqual(m.weekly, {start: "2026-12-14", end: "2026-12-20", xp: 25, tasks: 1, xpTarget: 30, taskTarget: 2});
assert.equal(m.rewards[0].available, true);
assert.equal(m.avatar, "star");
const overlap = g.project(items, config, "2026-12-19", {...advanced,
  skills: [{name: "First", tags: ["tag"]}, {name: "Second", projects: ["P"]}]});
assert.deepEqual(overlap.skills.map(s => s.xp), [40, 0]);
items[1].status = "[ ]";
assert.equal(g.project(items, config, "2026-12-19", advanced).rewards[0].available, false);
items[1].details.depends_on = ["goal"];
assert.ok(g.project(items, config, "2026-12-19", advanced).goals[0].missing.includes("goal"));
assert.equal(g.project(items, {...config, enabled: false}, "2026-12-19", advanced).goals.length, 0);
g.saveAdvanced(config, advanced);
assert.equal(g.readAdvanced(config).skills.length, 2);
assert.equal(g.readAdvanced({...config, scope: "person", person: "alice"}).skills.length, 0);
assert.equal(g.readAdvanced({...config, scope: "all"}).rewards.length, 0);
assert.equal(g.advanced({skills: [{name: "A"}, {name: "A"}], weeklyXp: -1}).skills.length, 1);
assert.equal(g.advanced({weeklyXp: -1}).weeklyXp, 100);
assert.equal(g.project([], config, "2027-01-03", advanced).weekly.start, "2026-12-28");
"""
        result = subprocess.run(
            ["node", "-e", script, str(ROOT / "lifetxt/web_game_model.js")],
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_authenticated_storage_isolation(self):
        script = r"""
const assert = require("node:assert/strict"), fs = require("node:fs"), vm = require("node:vm");
const source = fs.readFileSync(process.argv[1], "utf8"), store = new Map();
const storage = {getItem: key => store.get(key) ?? null, setItem: (key, value) => store.set(key, value)};
async function session(id, workspace, status = 200) {
  const context = vm.createContext({window: {}, localStorage: storage,
    fetch: async () => ({status, ok: status === 200, json: async () => ({principal: {id}, workspace})})});
  vm.runInContext(source, context);
  const game = context.LifeGame;
  const ready = await game.ready();
  return {game, ready};
}
(async () => {
  const a = await session("alice", "one");
  const config = a.game.save({enabled: true, scope: "person", person: "alice"});
  a.game.saveAdvanced(config, {skills: [{name: "Private"}]});
  const b = await session("bob", "one"), c = await session("alice", "two");
  assert.equal(b.game.read().enabled, false);
  assert.equal(c.game.readAdvanced(config).skills.length, 0);
  const again = await session("alice", "one");
  assert.equal(again.game.readAdvanced(config).skills[0].name, "Private");
  const denied = await session("", "", 401);
  assert.equal(denied.ready, false);
  assert.throws(() => denied.game.save(config));
  const legacy = await session("", "", 404);
  assert.equal(legacy.ready, true);
  assert.equal(legacy.game.read().enabled, false);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
        result = subprocess.run(
            ["node", "-e", script, str(ROOT / "lifetxt/web_game_model.js")],
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
