import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import vm from "node:vm";

class Element {
  constructor(tag) { this.tag = tag; this.children = []; this.dataset = {}; this.classList = {add() {}}; }
  append(...nodes) { this.children.push(...nodes); }
  addEventListener() {}
}
const sandbox = {
  document: {readyState: "loading", getElementById: () => new Element(), createElement: tag => new Element(tag), addEventListener() {}},
  location: {search: "?lang=ja"}, navigator: {language: "ja"}, URLSearchParams, Intl,
};
const source = await readFile(new URL("../lifetxt/web_planner.js", import.meta.url), "utf8");
const instrumented = source.replace(/\}\)\(\);\s*$/, `globalThis.probe = {
  habitWeekDays, appendHabitWeekDays, setToday(value) {today = value;}
};})();`);
assert.notEqual(instrumented, source);
vm.createContext(sandbox);
vm.runInContext(instrumented, sandbox);
const p = sandbox.probe;
p.setToday("2031-02-05");
const item = {details: {done: ["2031-02-03T09:00", "2031-02-04"], habit_minimum_done: ["2031-02-04"], habit_rest: ["2031-02-05"]}};
const start = "2031-02-03";
const planned = ["2031-02-03", "2031-02-04", "2031-02-05", "2031-02-06", "2031-02-07"];
assert.equal(JSON.stringify(p.habitWeekDays(item, start, planned).map(x => x.outcome)),
  JSON.stringify(["usual", "minimum", "rest", "pending", "pending", "off", "off"]));
p.setToday("2031-02-07");
assert.equal(p.habitWeekDays(item, start, planned)[3].outcome, "missed");
const content = new Element("div");
p.appendHabitWeekDays({firstElementChild: content, classList: {add() {}}}, item, start, planned);
const cells = content.children[0].children;
assert.equal(cells.length, 7);
assert.equal(cells[0].children[0].dateTime, start);
assert.equal(cells[0].children[1].textContent, "通常版");
assert.equal(cells[3].children[1].textContent, "未記録");
assert.equal(cells[6].children[1].textContent, "予定なし");
