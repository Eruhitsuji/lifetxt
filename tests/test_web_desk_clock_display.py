"""Desk clock date wrapping and individual colors."""
import shutil
import subprocess
import unittest
from importlib import resources


@unittest.skipUnless(shutil.which("node"), "node is not available")
class DeskClockDisplayTests(unittest.TestCase):
    def test_settings_and_rendering(self):
        clock = resources.files("lifetxt").joinpath("web_desk_clock.js").read_text("utf-8")
        probe = r"""
const assert = require("node:assert/strict");
const settings = DeskClock.read({date: "custom", format: "YYYY-MM-DD|ddd [|]",
  dateBreak: "always", colors: {hour: "#AABBCC", minute: "#123456", second: "url(evil)", period: "#abc"}});
assert.deepEqual(settings.colors, {hour: "#aabbcc", minute: "#123456"});
assert.deepEqual(DeskClock.read(JSON.parse(JSON.stringify(settings))), settings);
assert.equal(DeskClock.read({dateBreak: "bad"}).dateBreak, "auto");
assert.deepEqual(DeskClock.parseFormat("YYYY[|]|DD", true).map(p => p.break ? "break" : p.literal || p.token),
  ["YYYY", "|", "break", "DD"]);
class Node {
  constructor(tag) {
    this.tagName = tag; this.nodeName = tag?.toUpperCase(); this.children = []; this.dataset = {};
    this.style = {setProperty: (k,v) => this.style[k] = v, removeProperty: k => delete this.style[k]};
    this.classList = {add() {}};
  }
  set textContent(v) { this.children = [v]; }
  get textContent() { return this.children.map(x => typeof x === "string" ? x : x.textContent).join(""); }
  replaceChildren(...children) { this.children = children; }
  querySelector() { return this.main ||= new Node("div"); }
  setAttribute() {} removeAttribute() {} toggleAttribute() {}
}
const nodes = new Map();
global.document = {getElementById(id) { if (!nodes.has(id)) nodes.set(id, new Node("div")); return nodes.get(id); },
  createElement(tag) { return new Node(tag); }};
global.localStorage = {getItem() { return JSON.stringify(settings); }};
const view = DeskClock.create({lang: "en", field() {}, nextEvent() { return null; }});
const d = new Date("2026-12-20T14:05:09Z");
view.render(d, d.getTime(), 0);
assert.equal(nodes.get("clock-date").children[1].tagName, "br");
assert.match(nodes.get("clock-date").textContent, /2026-12-20Sun \|/);
assert.equal(nodes.get("clock-zone").main.style["--clock-hour-color"], "#aabbcc");
assert.deepEqual(nodes.get("clock").children.slice(0, 3).map(n => n.tagName), ["span", "span", "span"]);
view.applySettings({...settings, dateBreak: "auto", timeMode: "custom", timeFormat: "HH:mm:ss A"});
view.render(d, d.getTime(), 0);
assert.equal(nodes.get("clock-date").children[1].tagName, "wbr");
assert.equal(nodes.get("clock").children[0].className, "clock-part-hour");
view.applySettings({...settings, dateBreak: "never", colors: {}});
view.render(d, d.getTime(), 0);
assert.equal(nodes.get("clock-date").children.length, 1);
assert.match(nodes.get("clock-date").textContent, /2026-12-20 Sun \|/);
assert.equal(nodes.get("clock-zone").main.style["--clock-hour-color"], undefined);
"""
        result = subprocess.run(
            ["node", "-"], input=clock + probe, text=True, capture_output=True, timeout=15
        )
        self.assertEqual(result.returncode, 0, result.stderr)
