"""Exercise the shared layout URL codec as shipped on both Web pages."""

import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from lifetxt.web_assets import DESK_HTML_PAGE, PLANNER_HTML_PAGE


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
layoutUrl.write(layout);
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
            script.index("  const INFORMATION") : script.index("  let layout =")
        ]
        resize_start = script.index("  function setColumnCount")
        resize = script[
            resize_start : script.index("  function renderLayoutDialog", resize_start)
        ]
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
