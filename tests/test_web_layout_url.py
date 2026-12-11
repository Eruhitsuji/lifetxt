"""Exercise the shared layout URL codec as shipped on both Web pages."""

import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from lifetxt.web_assets import DESK_HTML_PAGE, PLANNER_HTML_PAGE


DESK_LAYOUT_START = "  // ---- Layout:"


@unittest.skipUnless(shutil.which("node"), "Node.js unavailable")
class LayoutUrlTests(unittest.TestCase):
    def test_versioned_layout_round_trips_without_losing_url_context(self):
        for surface, page in (("desk", DESK_HTML_PAGE), ("planner", PLANNER_HTML_PAGE)):
            with self.subTest(surface=surface):
                codec = re.search(r"const layoutUrl = \{.*?\n\};", page, re.S).group()
                source = (
                    codec
                    + "\n"
                    + r"""
const assert = require("node:assert/strict");
const location = {href: "https://example.test/desk?lang=en&preset=tasks&keep=1&keep=2#calendar"};
const state = {retained: true};
const history = {
  state,
  replaceState(passedState, title, url) {
    assert.equal(passedState, state);
    location.href = String(url);
  },
};
const layout = {cols: [["clock"], ["tasks"]], hidden: [], split: 65};
assert.equal(layoutUrl.write(layout), true);
const url = new URL(location.href);
assert.equal(url.pathname, "/desk");
assert.equal(url.hash, "#calendar");
assert.equal(url.searchParams.get("lang"), "en");
assert.equal(url.searchParams.get("preset"), "tasks");
assert.deepEqual(url.searchParams.getAll("keep"), ["1", "2"]);
assert.deepEqual(layoutUrl.read(url.searchParams), {v: 1, ...layout});
layoutUrl.write({...layout, split: 60});
assert.equal(new URL(location.href).searchParams.getAll("layout").length, 1);

for (const values of [
  [], ["{"], ["null"], ["[]"], ['{"v":2}'],
  ['{"v":1}', '{"v":1}'],
  [JSON.stringify({v: 1, ignored: "x".repeat(2048)})],
]) {
  const params = new URLSearchParams(values.map(value => ["layout", value]));
  assert.equal(layoutUrl.read(params), null);
}
const before = location.href;
assert.equal(layoutUrl.write({...layout, ignored: "x".repeat(9530)}, 6144, 8000), false);
assert.equal(layoutUrl.write({...layout, ignored: "お".repeat(1100)}, 6144, 8000), false);
assert.equal(location.href, before);
const longer = new URLSearchParams({layout: JSON.stringify({v: 1, ignored: "x".repeat(2200)})});
assert.equal(layoutUrl.read(longer), null);
assert.equal(layoutUrl.read(longer, 6144).ignored.length, 2200);
"""
                )
                with tempfile.TemporaryDirectory() as directory:
                    path = Path(directory) / "layout-test.cjs"
                    path.write_text(source, encoding="utf-8")
                    run = subprocess.run(
                        ["node", str(path)],
                        capture_output=True,
                        encoding="utf-8",
                        timeout=10,
                    )
                self.assertEqual(run.returncode, 0, run.stderr)

    def test_desk_legacy_layouts_keep_their_columns_and_hide_new_widgets(self):
        script = (
            Path(__file__).resolve().parents[1] / "lifetxt/web_desk.js"
        ).read_text(encoding="utf-8")
        settings = script[
            script.index(DESK_LAYOUT_START) : script.index("  let layout =")
        ]
        resize_start = script.index("  function setColumnCount")
        resize_end = script.index("\n  }\n", resize_start) + len("\n  }\n")
        resize = script[resize_start:resize_end]
        code = (
            settings
            + resize
            + r"""
const assert = require("node:assert/strict");
const legacy = {
  cols: [["clock", "status", "next", "calendar"], ["tasks", "capture"]],
  hidden: [], ratio: "right", font: "m", split: 62, heights: {tasks: 240},
  fonts: {clock: "l"},
};
const expanded = readLayout(legacy);
assert.deepEqual(expanded.cols, [legacy.cols[0], [...legacy.cols[1], ...EXTRAS]]);
assert.deepEqual(expanded.hidden, EXTRAS);
assert.ok(expanded.hidden.includes("commands"));
for (const widget of RECORD_WIDGET_NAMES) assert.ok(expanded.hidden.includes(widget), widget);
assert.equal(expanded.deadlineHorizon, undefined);
assert.equal(expanded.calendarView, undefined);
assert.equal(expanded.summaryView, undefined);
assert.equal(expanded.habitWeeks, undefined);
assert.equal(expanded.moodDays, undefined);
const cockpit = {calendarView: "clock", summaryView: "rings", habitWeeks: 52, moodDays: 90};
for (const [key, value] of Object.entries(cockpit)) {
  assert.equal(readLayout({...legacy, [key]: value})[key], value);
  assert.equal(readLayout({...legacy, [key]: {"unexpected": value}})[key], undefined);
}
assert.ok(expanded.hidden.includes("mood"));
assert.equal(PRESETS["life-dashboard"].calendarView, "clock");
assert.equal(PRESETS["life-dashboard"].habitWeeks, 4);
assert.equal(PRESETS.analytics.summaryView, "projects");

for (const value of [7, 14, 30, 90]) {
  assert.equal(readLayout({...legacy, deadlineHorizon: value}).deadlineHorizon, value);
}
for (const value of [0, -7, 13, "14", 91, {days: 14}]) {
  assert.equal(readLayout({...legacy, deadlineHorizon: value}).deadlineHorizon, undefined);
}
const copied = {...legacy, cols: [[...legacy.cols[0], "calendar~0123456789ab", "habits~0123456789ab"], legacy.cols[1]],
  copyViews: {"calendar~0123456789ab": {calendarView: "clock", calendarSeries: "recorded", calendarHours: "bogus"},
    "habits~0123456789ab": {habitWeeks: 4}, "calendar": {calendarView: "clock"}, "tasks~0123456789ab": {calendarView: "clock"}}};
assert.deepEqual(readLayout(copied).copyViews,
  {"calendar~0123456789ab": {calendarView: "clock", calendarSeries: "recorded"}, "habits~0123456789ab": {habitWeeks: 4}});
const viewed = readLayout(copied);
assert.equal(viewOf(viewed, "calendar~0123456789ab", "calendarView"), "clock");
assert.equal(viewOf(viewed, "calendar", "calendarView"), undefined);
setView(viewed, "habits~0123456789ab", "habitWeeks", undefined);
assert.equal(viewOf({...viewed, habitWeeks: 12}, "habits~0123456789ab", "habitWeeks"), undefined);

const customized = readLayout({...legacy, widgetOptions: {
  "tasks": {title: "  Work notes  ", accent: "purple", inset: "roomy", postType: "J"},
  "postitem": {postType: "J"},
  "clock": {title: "x".repeat(49), accent: "url(invalid)", inset: "none"},
  "status": {title: "two\nlines"},
  "unknown": {title: "Ignored"},
}});
assert.deepEqual(customized.widgetOptions, {
  tasks: {title: "Work notes", accent: "purple", inset: "roomy"},
  postitem: {postType: "J"},
});
assert.deepEqual(readLayout(JSON.parse(JSON.stringify(customized))), customized);
assert.equal(expanded.widgetOptions, undefined);
assert.equal(expanded.split, 62);
assert.deepEqual(expanded.heights, {tasks: 240});
assert.deepEqual(expanded.fonts, {clock: "l"});

setColumnCount(expanded, 1);
assert.equal(expanded.cols.length, 1);
assert.equal(expanded.split, null);
assert.deepEqual(expanded.cols[0], [...legacy.cols.flat(), ...EXTRAS]);
setColumnCount(expanded, 4);
assert.deepEqual(readLayout(expanded), expanded);
assert.equal(expanded.cols.length, 4);
assert.equal(readLayout({...expanded, cols: [...expanded.cols, []]}), null);
assert.equal(readLayout({...expanded, cols: [expanded.cols[0].slice(1)]}), null);
for (const [key, value] of Object.entries(PRESETS)) {
  assert.deepEqual(readLayout(value), value, key);
}
"""
        )
        run = subprocess.run(
            ["node", "-"],
            input=code,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
        )
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_desk_layout_url_excludes_private_clock_settings(self):
        script = (
            Path(__file__).resolve().parents[1] / "lifetxt/web_desk.js"
        ).read_text(encoding="utf-8")
        start = script.index("  function shareableLayout")
        helper = script[start : script.index("  function saveLayout", start)]
        check = """
const assert = require("node:assert/strict");
const layout = {cols: [["clock"], ["tasks"]], split: 64,
  clock: {countdowns: [{label: "Private", target: "2030-06-01T14:00"}], style: "analog"}};
assert.deepEqual(shareableLayout(layout), {cols: layout.cols, split: 64});
assert.equal(layout.clock.countdowns[0].label, "Private");
"""
        result = subprocess.run(
            ["node", "-"],
            input=helper + check,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_desk_copies_have_independent_settings_and_wide_tracks(self):
        script = (
            Path(__file__).resolve().parents[1] / "lifetxt/web_desk.js"
        ).read_text(encoding="utf-8")
        settings = script[
            script.index(DESK_LAYOUT_START) : script.index("  let layout =")
        ]
        grid = script[
            script.index("  function widgetFlow") : script.index(
                "  const landscapeWidths"
            )
        ]
        code = (
            settings
            + grid
            + r"""
const assert = require("node:assert/strict");
const first = "timer~000000000001", second = "timer~000000000002";
const layout = copyLayout(PRESETS.standard);
layout.cols[0].unshift(first);
layout.cols[1].unshift(second);
layout.heights[first] = 420;
layout.densities[second] = "compact";
layout.spans[first] = 2;
assert.deepEqual(readLayout(layout), layout);
assert.equal(readLayout({...layout, cols: [[...layout.cols[0], first], layout.cols[1]]}), null);
assert.equal(readLayout({...layout, cols: [[...layout.cols[0], "invalid~000000000003"], layout.cols[1]]}), null);
layout.widths = [40, 35, 25];
assert.equal(Object.hasOwn(readLayout(layout), "widths"), false);
layout.cols.push([]);
assert.deepEqual(readLayout(layout).widths, [40, 35, 25]);
assert.equal(Object.hasOwn(readLayout({...layout, widths: [60, 34, 6]}), "widths"), false);
assert.equal(Object.hasOwn(readLayout({...layout, widths: [40, 35, 30]}), "widths"), false);
assert.deepEqual(adjustTrackWidth([25, 25, 25, 25], 2, 55), [15, 15, 55, 15]);
assert.deepEqual(adjustTrackWidth([15, 15, 55, 15], 2, 25), [25, 25, 25, 25]);
const adjusted = adjustTrackWidth([33, 34, 33], 1, 41);
assert.equal(adjusted[1], 41);
assert.equal(adjusted.reduce((sum, n) => sum + n, 0), 100);
const heights = {clock: 50, tasks: 400, [first]: 200, [second]: 60, capture: 60, calendar: 200};
const visible = [["clock", first], ["tasks"], [second, "capture"], ["calendar"]];
const wide = widgetFlow(visible, {[first]: 2}, 4, 16, name => heights[name]);
assert.deepEqual(wide[first], {first: 0, count: 4, start: 0, span: 2, top: 416});
assert.equal(wide.capture.top, 76);
assert.equal(wide.calendar.top, 0);
const wrapped = widgetFlow(visible, {[first]: 2}, 2, 16, name => heights[name]);
assert.equal(wrapped[second].top, 632);
assert.equal(wrapped.calendar.top, wrapped[second].top);
assert.deepEqual(flowDimensions(wrapped[second], [25, 25, 35, 15], 16), {
  left: "calc(0% + 0px)", width: "calc(70% + -11.2px)",
});
const mobile = widgetFlow(visible, {[first]: 4}, 1, 12, name => heights[name]);
assert.equal(mobile[first].top, 62);
assert.equal(mobile[first].span, 1);
assert.equal(mobile.tasks.top, 274);
"""
        )
        run = subprocess.run(
            ["node", "-"],
            input=code,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
        )
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_desk_free_positions_keep_gaps_and_normalize_shared_settings(self):
        script = (
            Path(__file__).resolve().parents[1] / "lifetxt/web_desk.js"
        ).read_text(encoding="utf-8")
        sections = (
            (DESK_LAYOUT_START, "  let layout ="),
            ("  function freeWidgetPositions", "  function mountFreeLayout"),
        )
        code = (
            "".join(
                script[script.index(start) : script.index(end)]
                for start, end in sections
            )
            + r"""
const assert = require("node:assert/strict");
const settings = copyLayout(PRESETS.standard);
settings.free = {
  clock: {x: 1, y: 143, w: 3},
  tasks: {x: 7, y: 960, w: 10},
  calendar: {x: 0, y: 112, w: 5},
  bogus: {x: 0, y: 0, w: 12},
};
const saved = readLayout({...settings, freeWidth: 1600,
  free: {...settings.free, clock: {...settings.free.clock, h: 144}}});
assert.equal(saved.freeWidth, 1600);
assert.deepEqual(freeCanvasGeometry(960, saved.freeWidth, 20), {scale: .6, left: 0, width: 960, track: 81});
assert.deepEqual(freeCanvasGeometry(1600, saved.freeWidth, 20), {scale: 1, left: 0, width: 1600, track: 135});
assert.deepEqual(saved.free, {
  clock: {x: 1, y: 144, w: 3, h: 144},
  calendar: {x: 0, y: 112, w: 5},
  tasks: {x: 7, y: 960, w: 5},
});
assert.deepEqual(readLayout(saved), saved);
const positions = freeWidgetPositions(["calendar", "clock", "tasks"], saved.free,
  {calendar: 160, clock: 85, tasks: 120}, 16);
assert.equal(positions.calendar.y, 112);
assert.equal(positions.clock.y, 288);
assert.equal(positions.tasks.y, 960);
"""
        )
        run = subprocess.run(
            ["node", "-"],
            input=code,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
        )
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_desk_uses_full_controls_until_a_tile_is_small(self):
        script = (
            Path(__file__).resolve().parents[1] / "lifetxt/web_desk.js"
        ).read_text(encoding="utf-8")
        policy = script[
            script.index("  function widgetDisplayMode") : script.index(
                "  function currentSplit"
            )
        ]
        code = (
            policy
            + r"""
const assert = require("node:assert/strict");
assert.equal(widgetDisplayMode(undefined, "calendar", 185, 420), "compact");
assert.equal(widgetDisplayMode(undefined, "calendar", 150, 250), "compact");
assert.equal(widgetDisplayMode(undefined, "calendar", 150, 100), "summary");
assert.equal(widgetDisplayMode(undefined, "calendar", 500, 90), "summary");
assert.equal(widgetDisplayMode(undefined, "calendar", 245, 250, "s"), "summary");
assert.equal(widgetDisplayMode(undefined, "clock", 120, 56), "summary");
assert.equal(widgetDisplayMode(undefined, "tasks", 110, 300), "summary");
assert.equal(widgetDisplayMode("full", "tasks", 95, 80), "full");
assert.equal(widgetDisplayMode("summary", "calendar", 440, 300), "summary");
assert.equal(widgetDisplayMode(undefined, "calendar", 340, 270), "full");
assert.equal(summaryLineCount(72, "tasks"), 2);
assert.equal(summaryLineCount(180, "tasks", 3), 3);
assert.equal(summaryLineCount(72, "timer", 5), 1);
assert.equal(summaryLineCount(200, "timer", 2), 2);
"""
        )
        run = subprocess.run(
            ["node", "-"],
            input=code,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
        )
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_desk_grid_thins_subpixel_guides_without_changing_snap_coordinates(self):
        script = (
            Path(__file__).resolve().parents[1] / "lifetxt/web_desk.js"
        ).read_text(encoding="utf-8")
        step = script[
            script.index("  function previewGuideStep") : script.index(
                "  let previewScale ="
            )
        ]
        code = (
            step
            + r"""
const assert = require("node:assert/strict");
assert.equal(previewGuideStep(0), 0);
assert.equal(previewGuideStep(8), 8);
assert.equal(previewGuideStep(3), 9);
assert.equal(previewGuideStep(1.5), 7.5);
"""
        )
        run = subprocess.run(
            ["node", "-"],
            input=code,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
        )
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_desk_preview_projects_fixed_and_automatic_bounds_at_one_scale(self):
        script = (
            Path(__file__).resolve().parents[1] / "lifetxt/web_desk.js"
        ).read_text(encoding="utf-8")
        project = script[
            script.index("  function projectWidget") : script.index(
                "  let previewScale"
            )
        ]
        code = (
            project
            + r"""
const assert = require("node:assert/strict");
const frame = {left: 16, top: 60};
assert.deepEqual(projectWidget({left: 16, top: 90, width: 450, height: 72}, frame, .5, 0),
  {left: 0, top: 15, width: 225, height: 36});
assert.deepEqual(projectWidget({left: 482, top: -32, width: 434, height: 480}, frame, .5, 120),
  {left: 233, top: 14, width: 217, height: 240});
"""
        )
        run = subprocess.run(
            ["node", "-"],
            input=code,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
        )
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_desk_preview_arrows_follow_visible_geometry(self):
        script = (
            Path(__file__).resolve().parents[1] / "lifetxt/web_desk.js"
        ).read_text(encoding="utf-8")
        navigation = script[
            script.index("  function nextPreviewTile") : script.index(
                "  let previewScale"
            )
        ]
        code = (
            navigation
            + r"""
const assert = require("node:assert/strict");
const current = {left: 100, right: 200, top: 100, bottom: 160};
const candidates = [
  ["below", {left: 100, right: 200, top: 220, bottom: 260}],
  ["diagonal", {left: 204, right: 242, top: 162, bottom: 182}],
  ["right", {left: 250, right: 300, top: 125, bottom: 150}],
  ["left", {left: 25, right: 90, top: 60, bottom: 130}],
];
assert.equal(nextPreviewTile(current, candidates, "ArrowRight"), "right");
assert.equal(nextPreviewTile(current, candidates, "ArrowLeft"), "left");
assert.equal(nextPreviewTile(current, candidates, "ArrowDown"), "below");
assert.equal(nextPreviewTile(current, candidates, "ArrowUp"), "left");
assert.equal(nextPreviewTile(current, candidates.slice(0, 3), "ArrowUp"), "");
const tall = {left: 250, right: 300, top: 100, bottom: 800};
assert.equal(nextPreviewTile(tall, [
  ["calendar", {left: 100, right: 200, top: 360, bottom: 800}],
  ["clock", current],
], "ArrowLeft"), "clock");
"""
        )
        run = subprocess.run(
            ["node", "-"],
            input=code,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
        )
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_desk_sizes_and_fill_preserve_fixed_and_unrelated_heights(self):
        script = (
            Path(__file__).resolve().parents[1] / "lifetxt/web_desk.js"
        ).read_text(encoding="utf-8")
        sections = (
            (DESK_LAYOUT_START, "  let layout ="),
            ("  function widgetHeight", "  function sizeZone"),
            ("  function widgetFlow", "  const landscapeWidths"),
            ("  function fillFlowHeights", "  function mountFlow"),
        )
        code = (
            "".join(
                script[script.index(start) : script.index(end)]
                for start, end in sections
            )
            + r"""
const assert = require("node:assert/strict");
const source = copyLayout(PRESETS.standard);
assert.equal(fillsHeight(source, "calendar"), true);
assert.equal(fillsHeight(source, "tasks"), true);
const growth = readLayout({...source, heightGrowth: {tasks: "none", search: "fill", next: false}});
assert.deepEqual(growth.heightGrowth, {tasks: "none", search: "fill"});
const anchored = readLayout({...source,
  stackPosition: {clock: "top", capture: "bottom", next: "middle", unknown: "top"},
  collapseToFit: {tasks: true, calendar: false, capture: "true", unknown: true}});
assert.deepEqual(anchored.stackPosition, {clock: "top", capture: "bottom"});
assert.deepEqual(anchored.collapseToFit, {tasks: true});
assert.deepEqual(copyLayout(anchored).stackPosition, anchored.stackPosition);
assert.deepEqual(copyLayout(anchored).collapseToFit, anchored.collapseToFit);
assert.equal(fillsHeight(growth, "tasks"), false);
assert.equal(fillsHeight(growth, "search"), true);
assert.equal(fillsHeight({...growth, heights: {search: 300}}, "search"), false);
assert.equal(fillsHeight({...growth, autoHeight: false}, "search"), false);
assert.equal(fillsHeight({...growth, densities: {search: "summary"}}, "search"), true);
const fixed = readLayout({...source, autoHeight: false});
assert.equal(fixed.autoHeight, false);
assert.equal(copyLayout(fixed).autoHeight, false);
assert.equal(fillsHeight(fixed, "tasks"), false);
setWidgetSize(fixed, "clock", "fill", 0);
assert.equal(fillsHeight(fixed, "clock"), false);
assert.equal(Object.hasOwn(readLayout({...source, autoHeight: "false"}), "autoHeight"), false);
assert.equal(Object.hasOwn(readLayout({...source, autoHeight: true}), "autoHeight"), false);
source.densities.tasks = "summary";
assert.equal(readLayout(source).densities.tasks, "summary");
assert.equal(fillsHeight(source, "tasks"), false);
assert.equal(fillsHeight(source, "clock"), false);
setWidgetSize(source, "calendar", "l", 0);
assert.equal(source.spans.calendar, 2);
assert.equal(widgetHeight(readLayout(source), "calendar"), 364);
assert.equal(fillsHeight(source, "calendar"), false);
setWidgetHeight(source, "calendar", 276);
assert.equal(widgetHeight(readLayout(source), "calendar"), 276);
assert.equal(readLayout(source).sizes.calendar, "l");
setWidgetSize(source, "calendar", "m", 0);
assert.equal(widgetHeight(readLayout(source), "calendar"), 276);
assert.equal(readLayout(source).sizes.calendar, "m");
setWidgetHeight(source, "calendar", NaN);
assert.equal(widgetHeight(readLayout(source), "calendar"), 272);
setWidgetSize(source, "calendar", "auto", 0);
assert.equal(source.spans.calendar, undefined);
assert.equal(fillsHeight(source, "calendar"), true);
setWidgetSize(source, "clock", "fill", 0);
assert.equal(fillsHeight(readLayout(source), "clock"), true);
assert.equal(Object.hasOwn(readLayout({...source, sizes: {clock: "constructor"}}), "sizes"), false);
assert.equal(readLayout({...source, heights: {clock: 320}}).sizes.clock, "fill");
const rows = readLayout({...source, summaryRows: {clock: 2, tasks: 9, calendar: "3", capture: 0}});
assert.deepEqual(rows.summaryRows, {clock: 2});
assert.deepEqual(copyLayout(rows).summaryRows, {clock: 2});

const cols = [["clock", "calendar"], ["tasks", "capture"], ["next"]];
const heights = {clock: 100, calendar: 200, tasks: 220, capture: 70, next: 52};
const independent = fillFlowHeights(cols, {}, 3, 16, heights, 650, ["calendar", "tasks"]);
assert.deepEqual(independent, {clock: 100, calendar: 534, tasks: 564, capture: 70, next: 52});
const spans = {clock: 2};
const linked = fillFlowHeights(cols, spans, 3, 16, heights, 650, ["calendar", "tasks"]);
const positions = widgetFlow(cols, spans, 3, 16, name => linked[name]);
assert.equal(positions.calendar.top + linked.calendar, 650);
assert.equal(positions.capture.top + linked.capture, 650);
assert.equal(positions.next.top, 0);
assert.deepEqual(fillFlowHeights(cols, {}, 3, 16, heights, 200, ["calendar", "tasks"]), heights);
const shared = fillFlowHeights([["clock", "calendar"]], {}, 1, 16, heights, 650, ["clock", "calendar"]);
assert.equal(shared.clock - heights.clock, shared.calendar - heights.calendar);
const folded = fillFlowHeights([["clock"], ["calendar"], ["tasks"]], {}, 2, 16, heights, 650, ["clock"]);
assert.equal(folded.clock, 414);
assert.equal(widgetFlow([["clock"], ["calendar"], ["tasks"]], {}, 2, 16,
  name => folded[name]).tasks.top + heights.tasks, 650);
const placed = {clock: {x: 0, y: 0, w: 4, height: 100}, calendar: {x: 0, y: 300, w: 4, height: 200},
  tasks: {x: 4, y: 0, w: 4, height: 120}};
fillFreeHeights(placed, ["clock", "calendar"], 700, 16);
assert.deepEqual(Object.values(placed).map(spot => spot.height), [284, 400, 120]);
"""
        )
        run = subprocess.run(
            ["node", "-"],
            input=code,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
        )
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_saved_search_slots_preserve_previous_desk_layouts(self):
        script = (
            Path(__file__).resolve().parents[1] / "lifetxt/web_desk.js"
        ).read_text(encoding="utf-8")
        start = script.index(DESK_LAYOUT_START)
        settings = script[start : script.index("  let layout =", start)]
        code = (
            settings
            + r"""
const assert = require("node:assert/strict");
const old = readLayout({
  cols: [["clock", "status", "next", "calendar"], [
    "tasks", "capture", "habits", "messages", "deadlines", "summary", "search", "attention", "scratch",
  ]],
  hidden: ["habits", "messages", "deadlines", "summary"],
  ratio: "left", font: "s", heights: {search: 180},
});
assert.deepEqual(old.cols[1].slice(-3), SAVED_SEARCH_SLOTS);
assert.deepEqual(old.hidden.slice(-3), SAVED_SEARCH_SLOTS);
assert.equal(old.hidden.includes("search"), false);
assert.deepEqual(old.heights, {search: 200});
assert.deepEqual(old.densities, {});
assert.deepEqual(old.spans, {});

old.hidden = old.hidden.filter(name => name !== "search2");
old.cols[1] = old.cols[1].filter(name => name !== "search2");
old.cols[0].push("search2");
old.heights.search2 = 250;
old.fonts.search2 = "l";
old.densities.search2 = "compact";
old.spans.search2 = 2;
assert.deepEqual(readLayout(old), old);
assert.deepEqual(readLayout({...old, spans: {search2: 9, tasks: 2, unknown: 4}}).spans, {search2: 2});
"""
        )
        run = subprocess.run(
            ["node", "-"],
            input=code,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10,
        )
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_desk_card_view_is_opt_in_and_survives_share_and_copies(self):
        script = (
            Path(__file__).resolve().parents[1] / "lifetxt/web_desk.js"
        ).read_text(encoding="utf-8")
        settings = script[
            script.index(DESK_LAYOUT_START) : script.index("  let layout =")
        ]
        code = (
            settings
            + r"""
const assert = require("node:assert/strict");
const standard = readLayout(copyLayout(PRESETS.standard));
assert.equal(Object.hasOwn(standard, "views"), false);
const layout = copyLayout(PRESETS.standard);
layout.views = {tasks: "cards", search1: "cards", clock: "cards", calendar: "list", search2: "board", notes: "board"};
const read = readLayout(layout);
assert.deepEqual(read.views, {tasks: "cards", search1: "cards", search2: "board"});
assert.deepEqual(readLayout(JSON.parse(JSON.stringify(read))).views, read.views);
assert.deepEqual(copyLayout(read).views, read.views);
"""
        )
        run = subprocess.run(
            ["node", "-"],
            input=code,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
