"""Desk clock presentation and design collection contracts."""

import shutil
import subprocess
import unittest
from importlib import resources

ROOT = resources.files("lifetxt")
DESK = ROOT.joinpath("web_desk.js").read_text("utf-8")
CLOCK = ROOT.joinpath("web_desk_clock.js").read_text("utf-8")


def between(source, start, end):
    offset = source.index(start)
    return source[offset:source.index(end, offset)]


@unittest.skipUnless(shutil.which("node"), "node is not available")
class DeskDesignCollectionTests(unittest.TestCase):
    def run_js(self, source):
        result = subprocess.run(
            ["node", "-"], input=source, text=True, capture_output=True, timeout=15
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_clock_settings_and_next_event(self):
        self.run_js(CLOCK + r"""
const assert = require("node:assert/strict");
const settings = DeskClock.read({arrangement: "reverse", alignment: "center", spacing: "wide",
  faceFont: "mono", faceWeight: "bold", tone: "green", zones: ["Asia/Tokyo"]});
assert.equal(settings.arrangement, "reverse");
assert.equal(settings.faceFont, "mono");
assert.equal(settings.tone, "green");
assert.equal(DeskClock.read({...settings, tone: "url(evil)", spacing: "unknown"}).tone, "auto");
assert.equal(DeskClock.read({...settings, spacing: "unknown"}).spacing, "auto");
assert.deepEqual(DeskClock.read(JSON.parse(JSON.stringify(settings))), settings);
class Node {
  constructor() { this.children = []; this.dataset = {}; this.style = {setProperty() {}}; this.classList = {add() {}}; this.textContent = ""; }
  replaceChildren(...children) { this.children = children; }
  querySelector() { return this.main ||= new Node(); }
  setAttribute() {} removeAttribute() {} toggleAttribute() {}
}
const nodes = new Map();
global.document = {getElementById(id) { if (!nodes.has(id)) nodes.set(id, new Node()); return nodes.get(id); },
  createElement() { return new Node(); }};
global.localStorage = {getItem() { return JSON.stringify({...settings, zones: [], nextEvent: true}); }};
let requested;
const view = DeskClock.create({lang: "en", field() {}, nextEvent(now) {
  requested = now; return {time: "15:30", title: "Meeting"};
}});
const d = new Date("2026-12-20T14:15:00Z");
view.render(d, d.getTime(), 0);
assert.equal(requested, "14:15");
assert.match(nodes.get("clock-next").textContent, /Meeting/);
assert.equal(nodes.get("clock-zone").main.dataset.arrangement, "reverse");
""")

    def test_collection_conflicts_and_capacity(self):
        source = """
const assert = require("node:assert/strict");
const THEMES = ["auto", "dark", "light"], deskDisplayModes = ["auto", "desktop", "mobile"];
const designLayout = value => value && Array.isArray(value.cols) ? {cols: value.cols} : null;
"""
        source += between(DESK, "  function profileAppearance", "  function storedLayouts")
        source += """
const profile = name => ({name, layout: {cols: [["clock"]]}, theme: "dark", display: "mobile"});
const pack = {v: 1, kind: "desk-design-collection", profiles: [profile("A"), profile("B")]};
assert.equal(readDesignCollection(pack).length, 2);
assert.equal(readDesignCollection({...pack, profiles: [profile("A"), profile("A")]}), null);
assert.equal(readDesignCollection({...pack, profiles: [{name: "Bad", layout: {}}]}), null);
assert.equal(readDesignCollection({...pack, v: 2}), null);
const original = [profile("A")], incoming = [profile("A"), profile("B")];
assert.deepEqual(mergeDesignCollection(original, incoming, "rename").map(x => x.name), ["A", "A (2)", "B"]);
assert.deepEqual(mergeDesignCollection(original, incoming, "replace").map(x => x.name), ["A", "B"]);
assert.deepEqual(mergeDesignCollection(original, incoming, "skip").map(x => x.name), ["A", "B"]);
assert.equal(mergeDesignCollection(Array.from({length: 20}, (_, i) => profile(String(i))), incoming, "rename"), null);
assert.equal(original.length, 1);
"""
        self.run_js(source)

    def test_widget_decoration_normalization(self):
        source = """
const assert = require("node:assert/strict");
const WIDGET_ACCENTS = ["blue"], WIDGET_INSETS = ["tight"];
const WIDGET_SURFACES = ["flat", "raised", "outline"], WIDGET_RADII = ["square", "soft", "round"];
const readWidgetTitle = () => null, widgetType = () => "clock", POST_ITEM_KINDS = [];
"""
        source += between(DESK, "  function readWidgetOptions", "  function readLayout")
        source += """
assert.deepEqual(readWidgetOptions({surface: "raised", radius: "round"}, "clock"),
  {surface: "raised", radius: "round"});
assert.equal(readWidgetOptions({surface: "url(evil)", radius: -1}, "clock"), null);
"""
        self.run_js(source)

    def test_rotation_target_order_and_individual_additional_settings_round_trip(self):
        source = """
const assert = require("node:assert/strict");
const BLOCKS = ["clock", "search", "rotation"];
const WIDGET_ACCENTS = ["blue", "red"], WIDGET_INSETS = ["tight", "roomy"];
const WIDGET_SURFACES = ["flat", "raised"], WIDGET_RADII = ["square", "soft"];
const POST_ITEM_KINDS = [];
const widgetType = name => name.split("~")[0];
const clamp = (value, low, high) => Math.min(high, Math.max(low, Math.round(value)));
const rotationInterval = seconds => Number.isFinite(seconds) ? clamp(seconds, 5, 300) : 30;
const readWidgetTitle = value => typeof value === "string" ? value.trim() : "";
const virtualTargetType = name => {
  const match = typeof name === "string" && /^virtual-([a-z0-9]+)(?:-copy-([2-9]|[1-9][0-9]+))?$/.exec(name);
  return match && BLOCKS.includes(match[1]) && match[1] !== "rotation" ? match[1] : null;
};
""" + between(DESK, "  function readWidgetOptions", "  function readLayout") + """
const options = readWidgetOptions({
  targets: ["virtual-search", "clock", "virtual-search-copy-2", "virtual-rotation", "virtual-unknown", "rotation"],
  targetOptions: {
    "virtual-search-copy-2": {title: "Second search", accent: "blue", surface: "raised"},
    "virtual-search": {accent: "invalid"}
  }, seconds: 400
}, "rotation", ["rotation", "clock"]);
assert.deepEqual(options, {
  targets: ["virtual-search", "clock", "virtual-search-copy-2"],
  seconds: 300,
  targetOptions: {"virtual-search-copy-2": {title: "Second search", accent: "blue", surface: "raised"}}
});
""";
        self.run_js(source)
