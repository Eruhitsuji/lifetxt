// Exercise the shipped Planner handlers without requiring a browser installation.
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import vm from "node:vm";

class Element {
  constructor(tag = "div") { this.tag = tag; this.children = []; this.value = ""; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  get childElementCount() { return this.children.length; }
  setAttribute(name, value) { this[name] = value; }
  focus() {}
  addEventListener() {}
  querySelector() { return null; }
}
const nodes = new Map(), storage = new Map();
const get = id => {
  if (!nodes.has(id)) nodes.set(id, new Element());
  return nodes.get(id);
};
const sandbox = {
  document: {readyState: "loading", getElementById: get, createElement: tag => new Element(tag), addEventListener() {}},
  location: {search: "?lang=ja"}, navigator: {language: "ja"}, URLSearchParams,
  localStorage: {getItem: key => storage.get(key) || null, setItem: (key, value) => storage.set(key, value)},
};
const source = await readFile(new URL("../lifetxt/web_planner.js", import.meta.url), "utf8");
const instrumented = source.replace(/\}\)\(\);\s*$/, `globalThis.probe = {
  focusCandidates, renderDailyFocus, readDailyFocus, writeDailyFocus, dailyFocusKey,
  setContext(workspace, day, scope = "") {
    focusWorkspace = workspace; today = date = day; scopeArea = scope; scopeView = "";
    view = "day"; loadGeneration++;
  }
};})();`);
assert.notEqual(instrumented, source);
vm.createContext(sandbox);
vm.runInContext(instrumented, sandbox);
const p = sandbox.probe;
const tasks = Array.from({length: 4}, (_, i) => ({
  type: "T", title: "Task " + i, source: "life.txt", line: i + 1, details: {id: ["t" + i]},
}));
const day = {next_actions: tasks.map(item => ({...item, kind: "T"}))};
p.setContext("workspace", "2031-02-03");
assert.equal(p.focusCandidates(day, {items: tasks}).size, 4);
assert.equal(p.focusCandidates(day, {items: [...tasks, {...tasks[0], line: 99}]}).size, 3);
assert.equal(p.focusCandidates(day, {items: tasks.map(i => ({...i, details: {}}))}).size, 0);
p.renderDailyFocus(day, {items: tasks}, 1);
for (let i = 0; i < 4; i++) {
  get("daily-focus-select").value = JSON.stringify(["life.txt", "t" + i]);
  get("daily-focus-form").onsubmit({preventDefault() {}});
}
assert.equal(get("daily-focus-items").childElementCount, 3);
assert.equal(get("daily-focus-add").disabled, true);
const savedKey = p.dailyFocusKey();
assert.equal(JSON.parse(storage.get(savedKey)).length, 3);
p.setContext("workspace", "2031-02-04");
assert.notEqual(p.dailyFocusKey(), savedKey);
p.setContext("workspace", "2031-02-03", "work");
assert.notEqual(p.dailyFocusKey(), savedKey);
p.setContext("workspace", "2031-02-03");
p.renderDailyFocus({next_actions: day.next_actions.slice(1)}, {items: tasks}, 4);
assert.equal(get("daily-focus-items").childElementCount, 2);
assert.equal(JSON.parse(storage.get(savedKey)).length, 2);
sandbox.localStorage.setItem = () => { throw Error("storage denied"); };
p.setContext("", "2031-02-03");
p.renderDailyFocus(day, {items: tasks}, 5);
get("daily-focus-select").value = JSON.stringify(["life.txt", "t0"]);
get("daily-focus-form").onsubmit({preventDefault() {}});
assert.equal(get("daily-focus-items").childElementCount, 1);
assert.match(get("daily-focus-status").textContent, /保存できません/);
