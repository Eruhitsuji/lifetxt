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
const t = {captureDialog: "Add in dialog", recordMood: "Mood", recordJournal: "Journal"};
const box = {replaceChildren(...children) { this.children = children; }};
const $ = () => box;
const resumableTask = () => null;
const workspaceButton = (label, action) => ({label, action, setAttribute(key, value) { this[key] = value; }});
const openPostItemDialog = () => opened++;
const prefillCapture = () => { throw Error("Quick draft must remain untouched"); };
renderQuickActions();
const add = box.children.find(button => button.label === t.captureDialog);
assert.equal(add["aria-haspopup"], "dialog");
add.action();
assert.equal(opened, 1);
writable = false;
renderQuickActions();
assert.equal(box.children.length, 0);
assert.equal(box.hidden, true);
"""
        result = subprocess.run(
            ["node", "-"], input=code, text=True, capture_output=True, timeout=15
        )
        self.assertEqual(result.returncode, 0, result.stderr)
