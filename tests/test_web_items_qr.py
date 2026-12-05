"""Check the shipped QR codec and selected native record serialization."""

import shutil
import subprocess
import unittest
from importlib import resources

from lifetxt import webapp
from lifetxt.parser import parse_text


_JS_CHECK = r"""
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const elements = new Map();
const el = id => {
  if (!elements.has(id)) elements.set(id, {addEventListener() {}});
  return elements.get(id);
};
let previews = 0;
let confirm = false;
let pendingCamera;
let stopped = 0;
const context = {
  TextEncoder, TextDecoder, Uint8ClampedArray, clearTimeout,
  document: {getElementById: el, addEventListener() {}},
  window: {addEventListener() {}, confirm: () => confirm},
  t: text => text,
  itemBulkKey: item => item.line + "|" + (item.source || ""),
  bulkSavePending: false,
  previewBulkInput: async () => { previews++; },
  navigator: {mediaDevices: {getUserMedia: () => new Promise(resolve => { pendingCamera = resolve; })}},
};
for (const file of process.argv.slice(1)) vm.runInNewContext(fs.readFileSync(file, "utf8"), context);

function roundTrip(text) {
  const canvas = {
    getContext() {
      this.pixels = new Uint8ClampedArray(this.width * this.height * 4);
      return {
        fillStyle: "#fff",
        fillRect: (x, y, w, h) => {
          const color = this.ctx.fillStyle === "#fff" ? 255 : 0;
          for (let row = y; row < y + h; row++) {
            for (let col = x; col < x + w; col++) {
              this.pixels.set([color, color, color, 255], (row * this.width + col) * 4);
            }
          }
        },
      };
    },
  };
  const getContext = canvas.getContext;
  canvas.getContext = () => canvas.ctx = getContext.call(canvas);
  context.drawItemsQr(canvas, text);
  const qr = context.jsQR(canvas.pixels, canvas.width, canvas.height);
  assert.ok(qr);
  assert.equal(context.decodeLifeQrText(qr.binaryData), text);
  return qr;
}

async function main() {
  const note = '[N] N "議事録 📝" tag:仕事 tag:会議\n| 一行目\n| 二行目';
  const task = '[ ] T "資料を提出" parent:meeting';
  const items = [
    {line: 1, source: "a", text: '[ ] T hidden'},
    {line: 1, source: "b", text: note},
    {line: 2, source: "b", text: '  [ ] T "資料を提出"', selection_text: task},
  ];
  const selected = context.selectedItemsNativeText(items, new Set(["1|b", "2|b"]));
  assert.equal(selected.text, note + "\n" + task + "\n");
  assert.equal(selected.count, 2);
  assert.equal(context.selectedItemsNativeText(items, new Set(["1|b", "3|b"])), null);
  assert.equal(context.selectedItemsNativeText([{...items[0], generated: true}], new Set(["1|a"])), null);
  const qr = roundTrip(selected.text);
  const full = "[ ] T " + "a".repeat(593) + "\n";
  assert.equal(new TextEncoder().encode(full).length, 600);
  roundTrip(full);
  assert.throws(() => context.drawItemsQr({}, full + "x"), {name:"RangeError"});
  assert.equal(context.decodeLifeQrText(new TextEncoder().encode("https://example.org")), null);
  assert.equal(context.decodeLifeQrText([0xff, 0xfc]), null);

  const input = el("bulk-input-text");
  input.value = "edited";
  await context.applyBulkQr(qr, "original");
  assert.equal(input.value, "edited");
  assert.equal(previews, 0);
  await context.applyBulkQr(qr, "edited");
  assert.equal(input.value, "edited", "declining preserves the draft");
  confirm = true;
  await context.applyBulkQr(qr, "edited");
  assert.equal(input.value, selected.text);
  assert.equal(previews, 1);

  const camera = context.startBulkQrCamera();
  context.stopBulkQrCamera();
  pendingCamera({getTracks: () => [{stop() { stopped++; }}]});
  await camera;
  assert.equal(stopped, 1, "a stream received after close must be released");
  assert.equal(el("bulk-qr-video").srcObject, null);
}
main().catch(error => { console.error(error); process.exitCode = 1; });
"""


class WebItemsQrTests(unittest.TestCase):
    def test_selection_carries_inferred_parent_and_multiline_body(self):
        items, _ = parse_text(
            '[ ] T "Parent" id:parent\n'
            '  [ ] T "子タスク" tag:仕事 tag:会議\n'
            "  | 見出し\n"
            "  |  次の行\n"
        )
        child = items[1]
        row = webapp.api_item(child)
        self.assertTrue(row["text"].startswith("  [ ]"))
        self.assertTrue(row["selection_text"].startswith("[ ]"))
        selected, _ = parse_text(row["selection_text"], check_references=False)
        self.assertEqual(selected[0].details, child.details)
        self.assertEqual(selected[0].details["parent"], ["parent"])
        self.assertNotIn("selection_text", webapp.api_item(items[0]))

    @unittest.skipUnless(shutil.which("node"), "node is required for the QR codec")
    def test_web_qr_round_trip_capacity_and_import_guards(self):
        package = resources.files("lifetxt")
        paths = [
            str(package.joinpath(name))
            for name in ("web_assets_js_qr_vendor.js", "web_assets_js_qr.js")
        ]
        proc = subprocess.run(
            ["node", "-e", _JS_CHECK, *paths],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
