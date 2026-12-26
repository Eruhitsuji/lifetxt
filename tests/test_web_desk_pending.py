"""Node-driven tests for the Desk loading and pending-write behavior (#1821)."""

import json
import shutil
import subprocess
import unittest
from importlib import resources

SCRIPT = resources.files("lifetxt").joinpath("web_desk.js").read_text("utf-8")


def _between(start, end):
    begin = SCRIPT.index(start)
    return SCRIPT[begin : SCRIPT.index(end, begin)]


@unittest.skipUnless(shutil.which("node"), "node is not available")
class DeskWidgetRenderingTests(unittest.TestCase):
    def test_task_hierarchy_preserves_visible_entries_with_ambiguous_relationships(
        self,
    ):
        scenario = """
const assert = require("node:assert/strict");
const entry = (title, id, parent, section) => ({title, section, item: {id, details: {parent}}});
const child = entry("child", "c", ["missing", "p"], 0);
const grandchild = entry("grandchild", "g", "c", 0);
const parent = entry("parent", "p", [], 1);
const entries = [child, grandchild, parent];
assert.equal(taskHierarchy(entries, false), entries);
assert.deepEqual(taskHierarchy(entries, true).map(({title, depth, section}) => [title, depth, section]),
  [["parent", 0, 1], ["child", 1, 1], ["grandchild", 2, 1]]);
const malformed = [
  entry("cycle A", "a", "b", 0), entry("cycle B", "b", "a", 0),
  entry("first", "dup", [], 0), entry("second", "dup", [], 0),
  entry("ambiguous child", "x", "dup", 0), entry("self", "s", "s", 0),
];
const result = taskHierarchy(malformed, true);
assert.equal(new Set(result.map(row => row.title)).size, malformed.length);
assert.equal(result.find(row => row.title === "ambiguous child").depth, 0);
assert.equal(result.find(row => row.title === "self").depth, 0);
"""
        result = subprocess.run(
            ["node", "-"],
            input=_between("  function taskHierarchy", "  function indentTask")
            + scenario,
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_fill_renders_widgets_independently_of_the_layout_editor(self):
        code = (
            _between("  function fill(name", "  function renderHabits")
            + """
const assert = require("node:assert/strict");
const box = {scrollTop: 25, replaceChildren(...rows) {
  this.rows = rows;
  this.scrollTop = 0;
}};
const $ = name => name === "habits" ? box : null;
const emptyMessage = title => ({title});
const layout = {};
fill("habits", [{title: "Read"}], "No habits.");
assert.deepEqual(box.rows, [{title: "Read"}]);
assert.equal(box.scrollTop, 25);
fill("habits", [], "No habits.");
assert.deepEqual(box.rows, [{title: "No habits."}]);
assert.equal(box.scrollTop, 25);
"""
        )
        result = subprocess.run(
            ["node", "-"],
            input=code,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


@unittest.skipUnless(shutil.which("node"), "node is not available")
class DeskPendingTests(unittest.TestCase):
    def run_node(self, body):
        code = (
            "let pending = false, order = [], fresh = true;\n"
            "const t = {busy: 'busy', saving: 'saving', saved: 'saved', staleView: 'stale'};\n"
            "const say = text => order.push(text);\n"
            "const load = async () => { order.push('load:' + pending); return fresh; };\n"
            + _between("function busy()", "\n  function responseRevision")
            + _between("async function mutate(action)", "const putBody")
            + "(async () => {\n"
            + body
            + "\nconsole.log(JSON.stringify(order));\n})();"
        )
        result = subprocess.run(
            ["node", "-e", code],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_write_stays_pending_until_the_screen_is_refreshed(self):
        order = self.run_node(
            "const first = mutate(async () => 'ok');\n"
            "await mutate(async () => { order.push('second ran'); });\n"
            "await first; order.push('pending:' + pending);"
        )
        self.assertEqual(order, ["saving", "busy", "load:true", "ok", "pending:false"])

    def test_failed_write_reloads_once_and_is_not_retried(self):
        order = self.run_node(
            "await mutate(async () => { order.push('write'); throw Error('conflict'); });"
        )
        self.assertEqual(order, ["saving", "write", "load:true", "conflict"])

    def test_failed_refresh_is_reported_with_the_save_result(self):
        order = self.run_node("fresh = false; await mutate(async () => 1);")
        self.assertEqual(order[-1], "saved stale")


@unittest.skipUnless(shutil.which("node"), "node is not available")
class DeskRefreshTests(unittest.TestCase):
    def test_manual_and_automatic_refresh_share_the_same_request(self):
        setup = """
const assert = require("node:assert/strict");
const options = [0, 15000, 30000, 60000, 300000].map(value => ({value: String(value)}));
const interval = {options, setAttribute() {}};
const button = {setAttribute() {}, removeAttribute() {}};
const $ = id => id === "desk-refresh" ? button : interval;
const document = {visibilityState: "visible"};
let timer = null, saved = "invalid", releaseConfig, configs = 0, loads = 0, pending = false;
const DEFAULT_REFRESH_MS = 60000, einkProfile = false, urlRefreshMs = () => null, location = {search: ""};
let refreshMs = DEFAULT_REFRESH_MS, refreshTimer = null, refreshing = null, nextDateCheck = 0;
const localStorage = {getItem: () => saved, setItem: (_key, value) => {saved = value;}};
const setInterval = (callback, ms) => (timer = {callback, ms});
const clearInterval = () => {timer = null;};
const diagnostics = [];
const t = {loading: "loading", refreshed: "refreshed", refreshFailed: "failed"};
const say = message => diagnostics.push(message);
const busy = () => say("busy");
const syncConfig = () => {configs++; return new Promise(resolve => {releaseConfig = resolve;});};
const load = async () => {loads++; return true;};
"""
        scenario = """
(async () => {
  initRefresh();
  scheduleRefresh();
  assert.equal(interval.value, "60000");
  assert.equal(timer.ms, 60000);
  interval.value = "15000";
  interval.onchange();
  assert.equal(saved, "15000");
  assert.equal(timer.ms, 15000);
  document.visibilityState = "hidden";
  scheduleRefresh();
  assert.equal(timer, null);
  document.visibilityState = "visible";
  scheduleRefresh();
  timer.callback();
  const manual = button.onclick();
  assert.equal(configs, 1);
  releaseConfig();
  await manual;
  assert.equal(loads, 1);
  assert.deepEqual(diagnostics, ["loading", "refreshed"]);

  interval.value = "0";
  interval.onchange();
  assert.equal(timer, null);
  initRefresh();
  assert.equal(interval.value, "0");
  const last = button.onclick();
  assert.equal(configs, 2);
  releaseConfig();
  await last;
  assert.equal(loads, 2);

  const inFlight = button.onclick();
  pending = true;
  await button.onclick();
  releaseConfig();
  await inFlight;
  assert.equal(loads, 2);
  assert.equal(diagnostics.at(-1), "busy");
})().catch(error => {console.error(error); process.exitCode = 1;});
"""
        result = subprocess.run(
            ["node"],
            input=(
                setup
                + _between("async function refreshDesk", "function syncTimers")
                + scenario
            ),
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


class DeskLoadingCopyTests(unittest.TestCase):
    def test_unloaded_calendar_is_not_presented_as_empty(self):
        update_next = _between("function updateNext(d)", "// ---- Tasks ----")
        self.assertLess(update_next.index("t.loading"), update_next.index("t.noNext"))
        timeline = _between("function renderTimeline(", "function updateNext")
        self.assertLess(timeline.index("t.loading"), timeline.index("t.noEvents"))


@unittest.skipUnless(shutil.which("node"), "node is not available")
class DeskCalendarAndClockTests(unittest.TestCase):
    def test_agenda_ranges_and_countdown_migration(self):
        clock = (
            resources.files("lifetxt").joinpath("web_desk_clock.js").read_text("utf-8")
        )
        scenario = """
const assert = require("node:assert/strict");
const lang = "en";
const isoDay = d => d.toISOString().slice(0, 10);
const rows = [
  ["All day", {key: "on", start: "2030-06-01T00:00", end: "2030-06-01T23:59:59"}],
  ["Continues", {key: "from/to", start: "2030-05-31T23:00", end: "2030-06-02T06:00"}],
  ["Ends at midnight", {key: "from/to", start: "2030-05-31T21:00", end: "2030-06-01T00:00"}],
  ["Timed", {key: "from/to", start: "2030-06-01T14:00+02:00", end: "2030-06-01T15:00+02:00"}],
  ["Point", {key: "from/to", start: "2030-06-01T15:00"}],
].map(([title, match]) => ({type: "E", title, matches: [match]}));
const items = dayMatches(rows, "2030-06-01", 0);
const get = title => items.find(row => row.title === title);
assert.equal(items.length, 4);
assert.equal(get("All day").allDay, true);
assert.equal(get("Continues").later, true);
assert.equal(get("Continues").time, "");
assert.equal(get("Timed").time, "12:00");
assert.equal(eventPhase(get("Timed"), "2030-06-01T11:59:59"), "upcoming");
assert.equal(eventPhase(get("Timed"), "2030-06-01T12:00:00"), "ongoing");
assert.equal(eventPhase(get("Timed"), "2030-06-01T13:00:00"), "past");
assert.equal(eventPhase(get("Point"), "2030-06-01T15:00:00"), "past");
const task = (title, key, time, status = "[ ]") => ({
  type: "T", title, status, matches: [{key, start: "2030-06-01T" + time}]
});
const planned = dayMatches([
  task("Finished", "at", "09:00", "[x]"),
  task("Canceled", "at", "09:01", "[-]"),
  task("Deadline", "due", "09:02"),
  task("Reminder metadata", "notify_at", "09:03"),
  task("Completion history", "done", "09:04"),
  {type: "H", title: "Habit", matches: [{key: "at", start: "2030-06-01T09:05"}]},
  task("Scheduled", "at", "09:06"),
  task("Work", "do", "10:00"),
  task("Deferred", "moved_to", "11:00", "[>]"),
  {type: "T", title: "Anchored", matches: [
    {key: "on", start: "2030-06-01T00:00", end: "2030-06-01T23:59:59"},
    {key: "at", start: "2030-06-01T19:00+09:00"}
  ]}
], "2030-06-01");
assert.deepEqual(planned.map(row => row.title),
  ["Finished", "Canceled", "Deadline", "Scheduled", "Anchored", "Work", "Deferred"]);
assert.equal(nextDeskEvent(planned, "08:50").title, "Scheduled");
assert.equal(nextDeskEvent(planned, "10:59").title, "Deferred");
assert.equal(calendarEntryLabel(planned[2]), "Deadline");
assert.equal(dayGraphIntervals(planned, "2030-06-01").intervals.length, 7);
const eastern = new Intl.DateTimeFormat("en-CA", {timeZone: "America/New_York",
  year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit",
  minute: "2-digit", second: "2-digit", hourCycle: "h23"});
const transition = {
  type: "S", status: "[N]", title: "Crosses the spring transition",
  matches: [{key: "from/to", start: "2024-03-10T06:30Z", end: "2024-03-10T07:15Z"}],
};
const [status] = dayMatches([transition], "2024-03-10", -300, true, eastern);
assert.equal(status.time, "01:30");
assert.equal(status.endTime, "03:15");
assert.equal(dayMatches([{...transition, details: {person: ["other"]}}], "2024-03-10", 0, true, eastern).length, 0);
const night = dayGraphIntervals([{start: "2024-03-09T23:30:00", end: "2024-03-10T08:00:00"},
  {start: "2024-03-10T06:00:00", end: "2024-03-10T12:00:00"},
  {start: "2024-03-10T12:00:00", end: "2024-03-10T12:00:00"}], "2024-03-10");
assert.deepEqual({...night, intervals: night.intervals.map(({event, ...range}) => range)}, {lanes: 2, intervals: [
  {start: 0, end: 480, lane: 0}, {start: 360, end: 720, lane: 1}, {start: 720, end: 720, lane: 0},
]});
const clipped = dayGraphIntervals(night.intervals.map(entry => entry.event), "2024-03-10", [480, 720]);
assert.deepEqual(clipped.intervals.map(({start, end}) => ({start, end})), [{start: 480, end: 720}]);
assert.equal(clipped.intervals[0].event, night.intervals[1].event);
const leap = DeskClock.progress(new Date("2024-02-29T12:00:00Z"));
assert.equal(leap.month, 28.5 / 29);
assert.equal(leap.quarter, 59.5 / 91);
assert.equal(DeskClock.progress(new Date("2024-10-01T00:00:00Z")).quarter, 0);
assert.equal(DeskClock.progress(new Date("2024-12-31T12:00:00Z")).quarter, 91.5 / 92);
assert.deepEqual(DeskClock.read({progress: ["quarter", "month", "bad"]}).progress, ["month", "quarter"]);


const old = DeskClock.read({target: "2030-06-01T14:00", label: "Legacy"});
assert.deepEqual(old.countdowns, [{target: "2030-06-01T14:00", label: "Legacy"}]);
assert.deepEqual(DeskClock.read(old), old);
assert.equal(old.timeMode, "standard");
assert.equal(old.secondStyle, "small");
const customClock = DeskClock.read({timeMode: "custom", timeFormat: "[UTC] H:mm Z", marks: "minutes", numbers: "all"});
assert.equal(customClock.timeFormat, "[UTC] H:mm Z");
assert.deepEqual(DeskClock.read(customClock), customClock);
assert.equal(DeskClock.read({timeFormat: "[no hour]", secondStyle: "invalid"}).timeFormat, "HH:mm:ss");
assert.equal(DeskClock.read({secondStyle: "invalid"}).secondStyle, "small");
assert.equal(DeskClock.read({countdowns: Array(10).fill({target: "invalid"})}).countdowns.length, 6);
assert.equal(DeskClock.read({countdowns: [], target: "2030-06-01T14:00"}).countdowns.length, 0);
"""
        result = subprocess.run(
            ["node", "-"],
            input=(
                clock
                + _between("  const clockPart", "  function nowLine")
                + _between("  const DAY_HOURS", "  function svgShape")
                + _between("  function addDays", "  function load()")
                + scenario
            ),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


@unittest.skipUnless(shutil.which("node"), "node is not available")
class DeskWorkspaceTests(unittest.TestCase):
    def test_free_slots_skip_overnight_and_second_precision_busy_ranges(self):
        scenario = """
const assert = require("node:assert/strict");
const day = "2030-06-01";
assert.deepEqual(freeSlots([
  {kind: "E", key: "from/to", record: {status: "[N]"}, start: "2030-05-31T23:30:00", end: day + "T09:00:30"},
  {kind: "E", key: "from/to", record: {status: "[N]"}, start: day + "T11:00:00", end: day + "T12:00:00"},
  {kind: "E", key: "due", record: {status: "[N]"}, start: day + "T09:00:00", end: day + "T10:00:00"},
  {kind: "E", key: "from/to", record: {status: "[-]"}, start: day + "T09:00:00", end: day + "T10:00:00"},
  {kind: "T", key: "from/to", record: {status: "[ ]"}, start: day + "T09:00:00", end: day + "T10:00:00"},
  {kind: "R", start: day + "T10:00:00", end: day + "T20:00:00"},
], day, 500), [[541, 571], [720, 750]]);
assert.deepEqual(freeSlots([
  {kind: "E", key: "on", record: {status: "[N]"}, allDay: true, start: day + "T00:00:00", end: day + "T23:59:59"},
], day), [[0, 30]]);
assert.deepEqual(freeSlots([
  {kind: "E", key: "from/to", record: {status: "[ ]"}, allDay: true, start: day + "T00:00:00", end: day + "T23:59:59"},
], day), []);
assert.deepEqual(freeSlots([], day, 1430), []);
assert.deepEqual(freeSlots([], day, 1398), [[1410, 1440]]);
"""
        result = subprocess.run(
            ["node", "-"],
            input=(
                _between("  const calendarBusyKeys ", "  const calendarMatchLabels ")
                + _between("  function freeSlots(", "  function appendFreeSlots(")
                + scenario
            ),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_spanning_widget_closes_gap_and_fits_the_viewport(self):
        scenario = """
const assert = require("node:assert/strict");
const columns = [["clock", "next", "calendar"], ["tasks", "capture"]];
const spans = {calendar: 2}, gap = 10;
const natural = {clock: 100, next: 50, calendar: 500, tasks: 600, capture: 60};
const floors = {tasks: 140, calendar: 168};
const bottom = h => {
  const p = widgetFlow(columns, spans, 2, gap, id => h[id]);
  return Math.max(...Object.keys(h).map(id => p[id].top + h[id]));
};
const balanced = balanceFlowHeights(columns, spans, 2, gap, natural, ["tasks", "calendar"], floors);
assert.equal(balanced.tasks, 140);
assert.equal(widgetFlow(columns, spans, 2, gap, id => balanced[id]).calendar.top, 220);
const shrunk = shrinkFlowHeights(columns, spans, 2, gap, natural, 700, ["tasks", "calendar"], floors);
assert.ok(bottom(shrunk) <= 701, String(bottom(shrunk)));
assert.ok(shrunk.tasks >= 140 && shrunk.calendar >= 168);
"""
        result = subprocess.run(
            ["node", "-"],
            input=(
                _between("  function widgetFlow(", "  function flowDimensions(")
                + _between(
                    "  function shrinkFlowHeights(", "  function freeWidgetPositions("
                )
                + scenario
            ),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_deadline_project_hue_is_stable_and_distinct(self):
        scenario = """
const assert = require("node:assert/strict");
assert.equal(projectHue("work"), projectHue("work"));
assert.notEqual(projectHue("work"), projectHue("home"));
for (const name of ["", "仕事", "work"]) {
  const hue = projectHue(name);
  assert.ok(Number.isInteger(hue) && hue >= 40 && hue < 320);
}
"""
        result = subprocess.run(
            ["node", "-"],
            input=_between(
                "  function projectHue(", "  function renderDeadlineTimeline("
            )
            + scenario,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def _run(self, code):
        result = subprocess.run(
            ["node", "-"],
            input=code,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_completed_deadlines_are_limited_to_the_window(self):
        self._run(
            _between("  function completedDeadlineRefs(", "  function renderDeadlines(")
            + """
const assert = require("node:assert/strict");
const list = {items: [
  {title: "done in window", status: "[x]", details: {due: ["2026-12-06T09:00"], project: ["work"]}},
  {title: "done later", status: "[x]", details: {due: "2027-02-01"}},
  {title: "open", status: "[ ]", details: {due: "2026-12-06"}},
  {title: "no due", status: "[x]", details: {}},
]};
const refs = completedDeadlineRefs(list, "2026-12-05", "2026-12-19");
assert.deepEqual(refs.map(r => [r.title, r.due, r.project, r.done]), [["done in window", "2026-12-06", "work", true]]);
assert.deepEqual(completedDeadlineRefs(null, "a", "b"), []);
"""
        )

    def test_resume_only_offers_the_stopped_open_task(self):
        self._run(
            """
const assert = require("node:assert/strict");
const store = {};
globalThis.localStorage = {getItem: k => store[k] ?? null, setItem: (k, v) => { store[k] = String(v); }};
let items = [{id: "a", title: "A", status: "[ ]", editable: true}, {id: "b", title: "B", status: "[x]", editable: true}];
const pathFor = () => "life.txt";
const mutate = () => {}, saveWithUndo = () => {}, putBody = () => "{}";
"""
            + _between("  const RESUME_KEY", "  function prefillCapture(")
            + """
assert.equal(resumableTask(), null);
store[RESUME_KEY] = JSON.stringify({id: "a"});
assert.equal(resumableTask().title, "A");
store[RESUME_KEY] = JSON.stringify({id: "b"});
assert.equal(resumableTask(), null);
store[RESUME_KEY] = "{broken";
assert.equal(resumableTask(), null);
toggleStart({id: "c", title: "C", status: "[/]"});
assert.equal(JSON.parse(store[RESUME_KEY]).id, "c");
"""
        )


@unittest.skipUnless(shutil.which("node"), "node is not available")
class DeskElapsedTimingTests(unittest.TestCase):
    def test_countdown_and_stopwatch_advance_independently(self):
        script = _between("  const elapsedDefaults", "  const elapsedWidgets")
        scenario = """
const assert = require("node:assert/strict");
const state = readElapsedWidget({minutes: 1, seconds: 15, mode: "stopwatch",
  countdown: {runningAt: 1000, value: 75000}, stopwatch: {runningAt: 2000, value: 5000}});
assert.equal(state.mode, "stopwatch");
assert.equal(state.sound, false);
assert.equal(readElapsedWidget({sound: true}).sound, true);
assert.equal(readElapsedWidget({sound: "true"}).sound, false);
assert.equal(elapsedValue(state, "countdown", 4000), 72000);
assert.equal(elapsedValue(state, "stopwatch", 4000), 7000);
const pad = n => String(n).padStart(2, "0");
assert.equal(formatElapsed(0, "stopwatch"), "00:00:00.000");
assert.equal(formatElapsed(elapsedValue(state, "stopwatch", 4123), "stopwatch"), "00:00:07.123");
assert.equal(formatElapsed(3661007, "stopwatch"), "01:01:01.007");
assert.equal(formatElapsed(1001, "countdown"), "00:00:02");
assert.equal(elapsedValue(state, "countdown", 100000), 0);
assert.equal(elapsedValue(readElapsedWidget({minutes: 0, seconds: 15}), "countdown", 100000), 15000);
assert.equal(elapsedValue(readElapsedWidget({stopwatch: {runningAt: null, value: 12345}}),
  "stopwatch", 100000), 12345);
"""
        result = subprocess.run(
            ["node", "-"],
            input=script + scenario,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


@unittest.skipUnless(shutil.which("node"), "node is not available")
class DeskPhaseTwoTests(unittest.TestCase):
    def _run(self, script):
        result = subprocess.run(["node", "-"], input=script, capture_output=True, text=True,
                                encoding="utf-8", timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_mood_buckets_group_journals_and_keep_gaps(self):
        script = _between("  const MOOD_SCORES", "  function moodEntryLine") + """
const assert = require("node:assert/strict");
const j = (on, mood, energy) => ({details: {on: [on], ...(mood ? {mood: [mood]} : {}), ...(energy ? {energy: [energy]} : {})}});
const items = [j("2026-12-01", "good", "high"), j("2026-12-02", "bad"), j("2026-12-09", null, "low"), j("2026-11-01", "great")];
const days = moodBuckets(items, "day", "2026-12-01", "2026-12-03");
assert.deepEqual(days.map(b => [b.key, b.mood, b.energy]), [["2026-12-01", 3, 3], ["2026-12-02", 1, null], ["2026-12-03", null, null]]);
const weeks = moodBuckets(items, "week", "2026-12-01", "2026-12-10");
assert.deepEqual(weeks.map(b => [b.key, b.mood, b.energy]), [["2026-11-30", 2, 3], ["2026-12-07", null, 1]]);
assert.equal(weeks[0].items.length, 2);
const months = moodBuckets(items, "month", "2026-11-01", "2026-12-31");
assert.deepEqual(months.map(b => [b.key, b.mood]), [["2026-11", 4], ["2026-12", 2]]);
assert.equal(moodScore(["2.5"], MOOD_SCORES), 2.5);
assert.equal(moodScore(["?"], MOOD_SCORES), null);
"""
        self._run(script)

    def test_project_focus_picks_next_action_and_nearest_deadline(self):
        script = _between("  const openDeskTask", "  const activeDeskHabit") + _between(
            "  function projectFocus", "  function projectFocusText") + """
const assert = require("node:assert/strict");
const task = (title, status, due) => ({title, status, details: due ? {due: [due]} : {}});
const tasks = [task("undated", "[ ]"), task("later", "[ ]", "2026-12-20"), task("sooner", "[ ]", "2026-12-08"),
  task("done", "[x]", "2026-12-01"), task("doing", "[/]")];
let focus = projectFocus(tasks);
assert.equal(focus.next.title, "doing");
assert.equal(focus.nearest, "2026-12-08");
focus = projectFocus(tasks.slice(0, 4));
assert.equal(focus.next.title, "sooner");
assert.deepEqual(projectFocus([task("x", "[x]")]), {next: null, nearest: null});
"""
        self._run(script)

    def test_focus_session_line_records_sessions_of_at_least_one_minute(self):
        script = "const FOCUS_MIN_MINUTES = 1; const t = {focusSessionTitle: \"Focus\"};\n" + _between(
            "  function focusSessionLine", "  function recordFocusSession") + """
const assert = require("node:assert/strict");
const end = new Date("2026-12-05T10:30:00Z");
assert.equal(focusSessionLine({title: "Write", source: "task", minutes: 25.4, end, parent: "t1", project: "Book"}),
  '[N] N "Write" record:focus_session on:2026-12-05 from:2026-12-05T10:05 to:2026-12-05T10:30 elapsed:25m source:task parent:t1 project:"Book"');
assert.equal(focusSessionLine({source: "pomodoro", minutes: 0.5, end}), null);
const short = focusSessionLine({source: "pomodoro", minutes: 1, end});
assert.ok(short.startsWith('[N] N "Focus" ') && short.endsWith("source:pomodoro"));
"""
        self._run(script)

    def test_time_balance_lets_later_records_win_and_splits_days(self):
        script = "const t = {balanceNoState: \"-\"};\n" + _between(
            "  function moodBucketKey", "  // Every period between") + _between(
            "  function deskWallStamp", "  const calendarScheduleKeys") + _between(
            "  function balanceMinute", "  const durationText") + """
const assert = require("node:assert/strict");
const s = (state, from, to) => ({details: {state: [state], from: [from], ...(to ? {to: [to]} : {})}});
const items = [s("work", "2026-12-01T22:00", "2026-12-02T03:00"), s("break", "2026-12-02T01:00", "2026-12-02T02:00")];
const now = Date.parse("2026-12-03T00:00:00Z") / 60000;
const days = timeBalance(items, "2026-12-01", "2026-12-02", now);
assert.deepEqual(days.map(d => [d.key, {...d.states}, d.unrecorded]), [
  ["2026-12-01", {work: 120}, 1320], ["2026-12-02", {work: 120, break: 60}, 1260]]);
const weeks = timeBalance(items, "2026-12-01", "2026-12-02", now, "week");
assert.deepEqual(weeks.map(w => [w.key, w.states.work, w.total]), [["2026-11-30", 240, 2880]]);
const open = timeBalance([s("work", "2026-12-02T23:00")], "2026-12-02", "2026-12-02", Date.parse("2026-12-02T23:30:00Z") / 60000);
assert.deepEqual([open[0].states.work, open[0].total], [30, 1410]);
const zone = new Intl.DateTimeFormat("en-CA", {timeZone: "Asia/Tokyo", year: "numeric", month: "2-digit",
  day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23"});
const zoned = timeBalance([s("constructor", "2026-12-01T14:30:00Z", "2026-12-01T15:30:00Z")],
  "2026-12-01", "2026-12-02", now, "day", 540, zone);
assert.deepEqual(zoned.map(day => [day.states.constructor, day.unrecorded]), [[30, 1410], [30, 1410]]);
"""
        self._run(script)

    def test_life_calendar_weeks_and_share_strips_birth_date(self):
        script = _between("  function lifeWeeks", "  function renderLifeCalendar") + _between(
            "  function shareableLayout", "  const DESK_LAYOUT_URL_LIMIT") + """
const assert = require("node:assert/strict");
assert.deepEqual(lifeWeeks("2000-01-01", 80, "2000-01-15"), {total: 4160, lived: 2});
assert.equal(lifeWeeks("", 80, "2026-12-05"), null);
assert.equal(lifeWeeks("2030-01-01", 80, "2026-12-05"), null);
const shared = shareableLayout({cols: [["a"]], lifeBirth: "2000-01-01", lifeYears: 90});
assert.deepEqual(shared, {cols: [["a"]]});
"""
        self._run(script)


if __name__ == "__main__":
    unittest.main()
