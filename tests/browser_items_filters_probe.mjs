import {spawn} from "node:child_process";
import {mkdtemp, readFile, rm} from "node:fs/promises";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import assert from "node:assert/strict";

const [browserPath, htmlPath] = process.argv.slice(2);
const html = await readFile(htmlPath);
const requests = [];
const task = {type: "T", status: "[ ]", line: 1, title: "Example task", source: "life.txt", details: {}};
const server = http.createServer((request, response) => {
  requests.push({url: request.url, method: request.method});
  response.writeHead(200, {"content-type": request.url.startsWith("/api/") ? "application/json" : "text/html; charset=utf-8"});
  const payload = {
    items: [task], diagnostics: [], records: [],
    views: [{name: "Example view"}],
    areas: [{name: "Example area", task_done: 0, task_total: 0}],
  };
  response.end(request.url.startsWith("/api/") ? JSON.stringify(payload) : html);
});
await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
const port = server.address().port;
const profile = await mkdtemp(path.join(os.tmpdir(), "lifetxt-items-filters-"));
const browser = spawn(browserPath, [
  "--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run",
  "--no-default-browser-check", "--remote-debugging-port=0", `--user-data-dir=${profile}`,
  "about:blank",
], {stdio: "ignore"});

const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
async function devtoolsPort() {
  const file = path.join(profile, "DevToolsActivePort");
  for (let attempt = 0; attempt < 100; attempt += 1) {
    try { return Number((await readFile(file, "utf8")).split("\n", 1)[0]); }
    catch { await delay(100); }
  }
  throw new Error("Chrome did not publish its DevTools port");
}

let nextId = 0;
const pending = new Map();
let socket;
function command(method, params = {}) {
  const id = ++nextId;
  socket.send(JSON.stringify({id, method, params}));
  return new Promise((resolve, reject) => pending.set(id, {resolve, reject}));
}

try {
  const debugPort = await devtoolsPort();
  const targets = await (await fetch(`http://127.0.0.1:${debugPort}/json/list`)).json();
  socket = new WebSocket(targets.find(target => target.type === "page").webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    socket.addEventListener("open", resolve, {once: true});
    socket.addEventListener("error", reject, {once: true});
  });
  socket.addEventListener("message", event => {
    const message = JSON.parse(event.data);
    if (!message.id || !pending.has(message.id)) return;
    const waiter = pending.get(message.id);
    pending.delete(message.id);
    if (message.error) waiter.reject(new Error(message.error.message));
    else waiter.resolve(message.result);
  });
  await command("Page.enable");
  await command("Runtime.enable");

  const evaluate = async expression => {
    const result = await command("Runtime.evaluate", {expression, returnByValue: true, awaitPromise: true});
    if (result.exceptionDetails) throw Error(JSON.stringify(result.exceptionDetails));
    return result.result.value;
  };
  const resize = async width => {
    await command("Emulation.setDeviceMetricsOverride", {width, height: 850, deviceScaleFactor: 1, mobile: false});
    await evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))");
  };
  const key = async name => {
    const code = {Tab: 9, Enter: 13, " ": 32}[name];
    await command("Input.dispatchKeyEvent", {type: "keyDown", key: name, code: name === " " ? "Space" : name, text: name === "Enter" ? "\r" : name === " " ? " " : "", windowsVirtualKeyCode: code});
    await command("Input.dispatchKeyEvent", {type: "keyUp", key: name, windowsVirtualKeyCode: code});
  };
  const state = () => evaluate(`(() => {
    const d = document.getElementById("items-filter-disclosure");
    const ids = ["items-kind-summary", "sort", "order", "group-by", "limit", "saved-view-select", "area-select", "export-select"];
    return {open: d.open, visible: ids.filter(id => document.getElementById(id).checkVisibility()),
      values: [document.getElementById("kind").value, ...ids.slice(1).map(id => document.getElementById(id).value)], url: location.search,
      summaryVisible: d.firstElementChild.checkVisibility()};
  })()`);
  const results = [];
  for (const width of [1280, 681, 680, 390]) {
    await resize(width);
    await command("Page.navigate", {url: `http://127.0.0.1:${port}/?view=items&sort=title&order=desc&kind=T`});
    for (let i = 0; i < 100; i++) {
      if (await evaluate(`document.readyState === "complete" && document.getElementById("sort")?.value === "title"
          && !document.getElementById("saved-view-select").disabled
          && !document.getElementById("area-select").disabled`)) break;
      await delay(25);
    }
    const initial = await state();
    const disclosure = 'document.querySelector("#items-filter-disclosure > summary")';
    assert.equal(initial.open, false, `initial state at ${width}`);
    assert.equal(initial.summaryVisible, true);
    assert.deepEqual(initial.visible, ["items-kind-summary"]);
    await evaluate('document.getElementById("search").focus()');
    await key("Tab");
    assert.equal(await evaluate("document.activeElement.id"), "items-kind-summary");
    await evaluate(`${disclosure}.focus()`);
    await key("Tab");
    assert.equal(await evaluate('!!document.activeElement.closest(".items-controls")'), false);
    await evaluate(`${disclosure}.focus()`);
    await key("Enter");
    assert.equal((await state()).open, true);
    await key(" ");
    assert.equal((await state()).open, false);
    const point = await evaluate(`(() => {const s = ${disclosure}; s.scrollIntoView(); const r = s.getBoundingClientRect(); return {x:r.x+r.width/2,y:r.y+r.height/2};})()`);
    await command("Input.dispatchMouseEvent", {type: "mousePressed", ...point, button: "left", clickCount: 1});
    await command("Input.dispatchMouseEvent", {type: "mouseReleased", ...point, button: "left", clickCount: 1});
    assert.equal((await state()).visible.length, 8);
    for (const id of ["sort", "order", "group-by", "limit", "saved-view-select", "area-select", "export-select"]) {
      await key("Tab");
      assert.equal(await evaluate("document.activeElement.id"), id, `Tab target at ${width}`);
    }
    await evaluate(`${disclosure}.click()`);
    // Existing change handlers must still forward selected values to URL and list API.
    const before = requests.length;
    await evaluate(`document.getElementById("sort").value="time";
      document.getElementById("order").value="asc";
      document.getElementById("items-kind-summary").click();
      document.querySelector('.items-kind-options [value="E"]').click();
      document.getElementById("items-kind-summary").click();`);
    for (let i = 0; i < 100 && !requests.slice(before).some(r => r.url.startsWith("/api/items?")); i++) await delay(25);
    const list = requests.slice(before).find(r => r.url.startsWith("/api/items?"));
    assert.ok(list, "filter change sends list request");
    for (const query of [new URL(list.url, "http://fixture").searchParams, new URLSearchParams((await state()).url)]) {
      assert.equal(query.get("kind"), "T,E"); assert.equal(query.get("sort"), "time"); assert.equal(query.get("order"), "asc");
    }
    const saved = await state();
    await resize(width <= 680 ? 1280 : 390);
    assert.equal((await state()).open, false);
    await resize(width);
    const restored = await state();
    assert.equal(restored.open, false);
    assert.deepEqual(restored.values, saved.values);
    assert.equal(restored.url, saved.url);
    await evaluate(`${disclosure}.click()`);
    await resize(width <= 680 ? 1280 : 390);
    assert.equal((await state()).open, true);
    await resize(width);
    results.push({width, initial, restored});
  }
  const reset = 'document.getElementById("items-clear-filters")';
  const waitFor = async expression => {
    for (let attempt = 0; attempt < 100; attempt++) {
      if (await evaluate(expression)) return;
      await delay(25);
    }
    assert.fail(`Timed out waiting for ${expression}`);
  };
  const open = search => command("Page.navigate", {url: `http://127.0.0.1:${port}/?${search}`});
  const keyboardReset = async () => {
    await evaluate(`${reset}.focus()`);
    await key("Enter");
    assert.equal(await evaluate("document.activeElement.id"), "search");
    assert.equal(await evaluate(`${reset}.hidden`), true);
  };
  await open("view=items&items_layout=board&text=Example&kind=T&open_only=true&status=%5B+%5D&project=work&limit=5&sort=title&lang=ja");
  await waitFor('document.querySelector(".items-board-title")?.textContent === "Example task"');
  assert.equal((await state()).open, false);
  assert.equal(await evaluate('document.querySelector("#items-filter-disclosure > summary").textContent.trim()'), "詳細フィルター");
  assert.equal(await evaluate(`${reset}.textContent.trim()`), "フィルタを解除");
  assert.equal(await evaluate(`${reset}.checkVisibility()`), true);
  const afterFilterRequest = requests.length;
  await keyboardReset();
  await waitFor('!itemsLoading');
  const cleared = new URLSearchParams((await state()).url);
  for (const filter of ["text", "kind", "open_only", "status", "project", "limit"]) {
    assert.equal(cleared.has(filter), false, filter);
  }
  assert.equal(cleared.get("items_layout"), "board");
  assert.equal(cleared.get("sort"), "title");
  assert.equal(await evaluate('document.getElementById("status-filter-bar").firstElementChild.getAttribute("aria-pressed")'), "true");
  const listRequest = requests.slice(afterFilterRequest).find(r => r.url.startsWith("/api/items?"));
  assert.deepEqual([...new URL(listRequest.url, "http://fixture").searchParams.keys()], ["sort", "order"]);

  await resize(1280);
  const blockedButton = 'document.querySelector(\'[data-status="__blocked__"]\')';
  const expectBlocked = async enabled => {
    await waitFor('document.readyState === "complete" && typeof itemsLoading !== "undefined" && !itemsLoading && !!document.querySelector("#items .item, .items-board-title")');
    assert.equal(await evaluate(`new URL(location.href).searchParams.has("blocked")`), enabled);
    assert.equal(await evaluate(`${blockedButton}.getAttribute("aria-pressed")`), String(enabled));
    const request = requests.findLast(r => r.url.startsWith("/api/items?"));
    assert.equal(new URL(request.url, "http://fixture").searchParams.has("blocked"), enabled);
  };
  await open("view=items&lang=en");
  await expectBlocked(false);
  await evaluate(`${blockedButton}.click()`);
  await expectBlocked(true);
  await evaluate(`document.getElementById("search").value = "Example"; loadItems()`);
  await expectBlocked(true);
  await evaluate(`${blockedButton}.click()`);
  await expectBlocked(false);
  await open("view=items&items_layout=board&blocked=true&lang=en");
  await waitFor('!!document.querySelector(".items-board-title")');
  await expectBlocked(true);
  await keyboardReset();
  await expectBlocked(false);
  assert.equal(await evaluate('!!document.querySelector(".items-board-title")'), true);

  await open("view=items&sort=title&lang=en");
  await waitFor('!!document.querySelector("#items .item") && !document.getElementById("saved-view-select").disabled && !document.getElementById("area-select").disabled');
  assert.equal(await evaluate(`${reset}.hidden`), true, "sort alone is not a filter");
  // Hold a scoped response until after the unfiltered result has arrived.
  await evaluate(`const originalItemsApi = api;
    let releaseScope, scopedLoad;
    api = (url, ...args) => url.startsWith("/api/saved-views/") || url.startsWith("/api/areas/")
      ? new Promise(resolve => { releaseScope = resolve; }) : originalItemsApi(url, ...args);`);
  for (const [id, option, apply] of [
    ["saved-view-select", "Example view", "applySavedView"],
    ["area-select", "Example area", "applyArea"],
  ]) {
    await evaluate(`document.getElementById("${id}").value = "${option}";
      scopedLoad = ${apply}("${option}"); void 0;`);
    assert.equal(await evaluate(`${reset}.textContent.trim()`), "Clear filters");
    assert.equal(await evaluate(`${reset}.checkVisibility()`), true);
    await keyboardReset();
    await waitFor('!itemsLoading');
    await evaluate('releaseScope({items: [], open_items: []}); scopedLoad');
    assert.equal(await evaluate(`document.getElementById("${id}").value`), "");
    assert.equal(await evaluate('!!document.querySelector("#items .item")'), true);
  }
  for (const mode of ["display", "kiosk"]) {
    await open(`mode=${mode}&kind=T`);
    await waitFor('!!document.querySelector("#items .item")');
    assert.equal(await evaluate(`${reset}.hidden`), true);
    assert.equal((await state()).summaryVisible, false);
    assert.equal(await evaluate('document.getElementById("items-kind-summary").checkVisibility()'), false);
  }
  assert.ok(requests.every(r => r.method === "GET"), "fixture never mutates data");
  process.stdout.write(JSON.stringify({viewports: results}));
} finally {
  if (socket) socket.close();
  if (browser.exitCode === null) {
    browser.kill("SIGTERM");
    await new Promise(resolve => browser.once("exit", resolve));
  }
  await new Promise(resolve => server.close(resolve));
  for (let attempt = 0; attempt < 20; attempt += 1) {
    try {
      await rm(profile, {recursive: true, force: true, maxRetries: 3, retryDelay: 50});
      break;
    } catch (error) {
      if (attempt === 19) throw error;
      await delay(100);
    }
  }
}
