"""Quick capture dialog action behavior."""
import shutil
import subprocess
import unittest
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[1] / "lifetxt/web_desk.js").read_text("utf-8")


@unittest.skipUnless(shutil.which("node"), "Node.js unavailable")
class DeskCaptureDialogTests(unittest.TestCase):
    def test_action_opens_existing_dialog_only_when_writable(self):
        start = SCRIPT.index("  function renderQuickActions()")
        end = SCRIPT.index("  function taskRow(", start)
        code = SCRIPT[start:end] + r"""
const assert = require("node:assert/strict");
let writable = true, opened = 0;
const layout = {widgetOptions: {capture: {captureButtons: {mood: false, journal: false}}}};
const captureButtonEnabled = key => layout.widgetOptions.capture.captureButtons[key] !== false;
const controls = {"capture-expand": {}, "capture-form": {toggleAttribute(key, value) { this[key] = value; }}};
const t = {captureDialog: "Add in dialog", recordMood: "Mood", recordJournal: "Journal"};
const box = {replaceChildren(...children) { this.children = children; }};
const $ = id => id === "capture-actions" ? box : controls[id];
const resumableTask = () => null;
const workspaceButton = (label, action) => ({label, action, setAttribute(key, value) { this[key] = value; }});
const openPostItemDialog = () => opened++;
const prefillCapture = () => { throw Error("Quick draft must remain untouched"); };
renderQuickActions();
const add = box.children.find(button => button.label === t.captureDialog);
assert.equal(add["aria-haspopup"], "dialog");
add.action();
assert.equal(opened, 1);
assert.equal(box.children.length, 1);
layout.widgetOptions.capture.captureButtons = {expand: false, submit: false, newItem: false, mood: false, journal: false, resume: false};
renderQuickActions();
assert.equal(controls["capture-expand"].hidden, true);
assert.equal(controls["capture-form"]["data-hide-submit"], true);
assert.equal(box.children.length, 0);
assert.equal(box.hidden, true);
writable = false;
renderQuickActions();
assert.equal(box.children.length, 0);
assert.equal(box.hidden, true);
"""
        result = subprocess.run(
            ["node", "-"], input=code, text=True, capture_output=True, timeout=15
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_expanded_capture_restores_the_same_form(self):
        start = SCRIPT.index("  function initCaptureDialog()")
        end = SCRIPT.index("  async function refreshDesk", start)
        code = SCRIPT[start:end] + r"""
const assert = require("node:assert/strict");
const t = {captureExpand: "Expand"};
let writable = true, pending = false, restored = false, moved = false, focused = 0;
const dialog = {open: false, handlers: {}, addEventListener(k, f) {this.handlers[k] = f;},
  showModal() {this.open = true;}, close() {this.open = false; this.handlers.close();}};
const opener = {focus() {focused++;}}, input = {value: "draft", focus() {focused++;}};
const form = {before(home) { home.replaceWith = (f, p) => {assert.equal(f, form); assert.equal(p, preview); restored = true;}; }};
const preview = {}, close = {}, body = {append(f, p) {assert.equal(f, form); assert.equal(p, preview); moved = true;}};
const nodes = {"capture-dialog": dialog, "capture-form": form, "capture-preview": preview,
  "capture-expand": opener, "capture-text": input, "capture-dialog-close": close, "capture-dialog-body": body};
const $ = id => nodes[id];
const document = {createComment() {return {};}};
initCaptureDialog();
opener.onclick();
assert.equal(dialog.open, true);
assert.equal(moved, true);
assert.equal(input.value, "draft");
pending = true;
close.onclick();
assert.equal(dialog.open, true);
pending = false;
close.onclick();
assert.equal(restored, true);
assert.equal(input.value, "draft");
assert.equal(focused, 2);
"""
        result = subprocess.run(
            ["node", "-"], input=code, text=True, capture_output=True, timeout=15
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_button_preferences_round_trip_and_ignore_unknown_values(self):
        constants = SCRIPT[SCRIPT.index("  const CAPTURE_BUTTONS ="):].splitlines()[0]
        constants += "\n" + SCRIPT[SCRIPT.index("  const WIDGET_SURFACES ="):].splitlines()[0]
        start = SCRIPT.index("  function readWidgetOptions(")
        end = SCRIPT.index("  function readLayout(", start)
        code = constants + "\n" + SCRIPT[start:end] + r"""
const assert = require("node:assert/strict");
const readWidgetTitle = () => "";
const WIDGET_ACCENTS = [], WIDGET_INSETS = [], POST_ITEM_KINDS = [];
const widgetType = name => name;
assert.equal(readWidgetOptions({}, "capture"), null);
assert.deepEqual(readWidgetOptions({captureButtons: {mood: false, journal: false, expand: true, unknown: false}}, "capture"),
  {captureButtons: {mood: false, journal: false}});
assert.equal(readWidgetOptions({captureButtons: {mood: "false"}}, "capture"), null);
assert.equal(readWidgetOptions({captureButtons: {mood: false}}, "tasks"), null);
"""
        result = subprocess.run(
            ["node", "-"], input=code, text=True, capture_output=True, timeout=15
        )
        self.assertEqual(result.returncode, 0, result.stderr)
