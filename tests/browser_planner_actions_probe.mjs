import {spawn} from "node:child_process";
import {mkdtemp, readFile, rm} from "node:fs/promises";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import assert from "node:assert/strict";

const [browserPath, htmlPath] = process.argv.slice(2);
const html = await readFile(htmlPath);
const requests = [];
const tasks=[{id:'short',title:'Short'},{id:'long',title:'長いタイトル'.repeat(60)}].map((item,i)=>({...item,type:'T',status:'[ ]',line:i+1,source:'fixture.txt',editable:true,details:{due:['2031-02-03']}}));
const habitCue = '<img src=x onerror="document.body.dataset.injected=1">';
const habitMinimum = 'ReviewOneWord'.repeat(24);
const habits = [
  {id: 'guided', details: {habit_cue: [habitCue], habit_minimum: [habitMinimum], done: ['2031-02-02'], habit_minimum_done: ['2031-02-02']}},
  {id: 'cue-only', details: {habit_cue: ['After breakfast'], habit_minimum: ['  ']}},
  {id: 'minimum-only', details: {habit_minimum: ['One word']}},
  {id: 'plain', details: {habit_rest: ['2031-02-02']}},
  {id: 'timed', details: {habit_minimum: ['One word'], done: ['2031-02-03T23:50:00-08:00'], habit_rest: ['2031-02-03']}},
  {id: 'rested', details: {habit_rest: ['2031-02-03']}},
].map((item, index) => ({
  ...item, title: item.id, type: 'H', status: '[ ]', line: index + 3,
  source: 'fixture.txt', editable: true,
}));
let readOnly = false;
let focusScenario = false;
let focusBlocked = false;
const focusTasks = Array.from({length: 4}, (_, i) => ({
  id: "focus-" + i, title: "Focus " + i, type: "T", status: "[ ]",
  line: i + 50, source: "fixture.txt", editable: true, details: {id: ["focus-" + i]},
}));
let habitReviewScenario = "";
const habitReviewRows = [
  {id:"restart", details:{habit_minimum:["Read a word"], done:["2031-02-03T09:00:00Z"]}, days:["02","03","04","05","05","06","07"]},
  {id:"rested-last", details:{done:["2031-02-03"], habit_minimum_done:["2031-02-03"], habit_rest:["2031-02-04"]}, days:["03","04","05","07"]},
  {id:"not-planned-today", details:{}, days:["04","06"]},
].map((row, index) => ({
  ...row, title:row.id, line:20+index, type:"H", source:index === 0 ? null : "fixture.txt", status:"[ ]", editable:true,
  details:{repeat:["daily"], ...row.details},
}));
const source = "a".repeat(64);
const revision = "b".repeat(64);
const suggestedTask = {...tasks[0], details: {...tasks[0].details, do: ["2031-02-03T08:00+09:00"], est: ["30m"]}};
const server = http.createServer((request,response)=>{
  requests.push({url:request.url,method:request.method});
  const url=new URL(request.url,'http://localhost');
  let result={items:[]};
  if(url.pathname==='/api/config')result={today:habitReviewScenario ? '2031-02-05' : '2031-02-03',web:{language:'en'}};
  if(url.pathname==='/api/health')result={read_only:readOnly,writable_path:'fixture.txt'};
  if(url.pathname==='/api/command-center')result=focusScenario
    ? {next_actions:focusTasks.filter((_,i)=>!focusBlocked||i!==1).map(i=>({...i,kind:'T'}))}
    : {due_today:tasks.map(i=>({...i,kind:'T'}))};
  if (url.pathname === '/api/items') {
    const kind = url.searchParams.get('type');
    result = {items: kind === 'T' ? (focusScenario ? focusTasks : tasks) : kind === 'H' ? (habitReviewScenario ? habitReviewRows : habits) : []};
  }
  if(url.pathname==='/api/agenda')result={records:[{type:'E',title:'Event',status:'[ ]'}]};
  if (url.pathname === "/api/agenda" && url.searchParams.get("type") === "H") {
    if (habitReviewScenario === "error") {
      response.writeHead(503).end("{}");
      return;
    }
    result = {records: habitReviewRows.map(({line, source, days}) => ({
      line, ...(source ? {source} : {}), type:"H",
      matches: days.map(day => ({key:"repeat:on", start:"2031-02-" + day})),
    }))};
  }
  if(url.pathname==='/api/notes')result={items:[],total:0,has_more:false};
  if (url.pathname === "/api/items/id/short") result = {item: suggestedTask};
  if (url.pathname === "/api/daily-flow") {
    result = {
      schema: "daily-flow-lite-v1", date: url.searchParams.get("date"), timezone: "Asia/Tokyo",
      completeness: {state: "complete", occupancy: "certified", inventory: "complete"},
      source_revision: {sources: [{source, revision, basis: "source_snapshot"}]},
      timeline: [{
        item: {id: suggestedTask.id, title: suggestedTask.title, kind: "T", source},
        kind: "candidate", start: "2031-02-03T09:00:00+09:00", end: "2031-02-03T09:30:00+09:00",
      }], diagnostics: [], unplaced: [], instants: [],
    };
  }
  response.writeHead(200, {
    "content-type": url.pathname.startsWith('/api/') ? 'application/json' : 'text/html; charset=utf-8',
    etag: '"' + revision + '"',
  });
  response.end(url.pathname.startsWith('/api/')?JSON.stringify(result):html);
});
await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
const port = server.address().port;
const profile = await mkdtemp(path.join(os.tmpdir(), "lifetxt-planner-actions-"));
const browser = spawn(browserPath, [
  "--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run",
  "--no-default-browser-check", "--remote-debugging-address=127.0.0.1",
  "--remote-debugging-port=0", `--user-data-dir=${profile}`, "about:blank",
], {stdio: "ignore"});

let browserError;
browser.once("error", error => { browserError = error; });
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
async function waitForDevToolsPage() {
  const file = path.join(profile, "DevToolsActivePort");
  const deadline = performance.now() + 10_000;
  let lastError;
  while (performance.now() < deadline) {
    if (browserError) throw browserError;
    if (browser.exitCode !== null || browser.signalCode !== null) {
      throw new Error(`Chromium exited before DevTools was ready (${browser.exitCode ?? browser.signalCode})`);
    }
    try {
      // Chromium can expose the port file before its page endpoint is ready.
      const debugPort = Number((await readFile(file, "utf8")).split("\n", 1)[0]);
      if (!Number.isInteger(debugPort) || debugPort < 1 || debugPort > 65_535) {
        throw new Error("DevToolsActivePort does not contain a valid port");
      }
      const remaining = Math.max(1, Math.ceil(deadline - performance.now()));
      const response = await fetch(`http://127.0.0.1:${debugPort}/json/list`, {
        signal: AbortSignal.timeout(Math.min(500, remaining)),
      });
      if (!response.ok) throw new Error(`DevTools returned HTTP ${response.status}`);
      const targets = await response.json();
      const page = targets.find(target => target.type === "page" && target.webSocketDebuggerUrl);
      if (page) return page.webSocketDebuggerUrl;
      throw new Error("DevTools has no page target yet");
    } catch (error) {
      lastError = error;
      await delay(100);
    }
  }
  throw new Error("Timed out waiting for the Chromium DevTools page", {cause: lastError});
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
  socket = new WebSocket(await waitForDevToolsPage());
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
  const results = [];
  for (const width of [320,390,760,1280]) for(const lang of ['ja','en']) for(const theme of ['light','dark']) {
    await resize(width);
    await command('Emulation.setEmulatedMedia',{features:[{name:'prefers-color-scheme',value:theme}]});
    await command('Page.navigate',{url:`http://127.0.0.1:${port}/planner?lang=${lang}`});
    for(let i=0;i<100;i++){if(await evaluate('document.querySelectorAll("#tasks .card").length===2'))break;await delay(30)}
    await evaluate(`document.querySelector('#flow-heading').focus()`);
    await command('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',text:'\r',windowsVirtualKeyCode:13});
    await command('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
    assert.equal(await evaluate(`document.querySelector('#flow-disclosure').open`),true);
    const form=await evaluate(`(()=>{
      const start=document.querySelector('#flow-start'),end=document.querySelector('#flow-end'),button=document.querySelector('#flow-request');
      const fields=[start,end],rect=e=>e.getBoundingClientRect();
      return {gap:rect(button).top-Math.max(...fields.map(e=>rect(e).bottom)),
        labelGaps:fields.map(e=>rect(e).top-rect(e.previousElementSibling).bottom),
        targets:[...fields,button].map(e=>rect(e).height),
        overflow:document.documentElement.scrollWidth>innerWidth,disabled:button.disabled};
    })()`);
    assert.ok(form.gap>=12,JSON.stringify({width,lang,theme,form}));
    assert.ok(form.labelGaps.every(gap=>gap>=6),JSON.stringify(form));
    assert.ok(form.targets.every(height=>height>=44));
    assert.equal(form.overflow,false);assert.equal(form.disabled,false);
    // Native time controls have multiple segments; Tab through them to submit.
    await evaluate(`document.querySelector('#flow-end').focus()`);
    let reachedSubmit=false;
    for(let step=0;step<6;step++){
      await command('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
      await command('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
      reachedSubmit=await evaluate(`document.activeElement===document.querySelector('#flow-request')`);
      if(reachedSubmit)break;
    }
    assert.equal(reachedSubmit,true,'time input reaches suggestion submit by Tab');
    const result=await evaluate(`(()=>{
      const cards=[...document.querySelectorAll('#tasks .card')];
      const rect=e=>{const r=e.getBoundingClientRect();return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,height:r.height,width:r.width}};
      return {count:cards.length,scrollWidth:document.documentElement.scrollWidth,
        rows:cards.map(c=>({content:rect(c.querySelector('.card-content')),actions:rect(c.querySelector('.card-actions')),buttons:[...c.querySelectorAll('button')].map(rect)})),
        eventButtons:document.querySelectorAll('#schedule .card-actions button').length,
        labels:cards.map(c=>[...c.querySelectorAll('button')].map(b=>b.textContent))};
    })()`);
    assert.equal(result.count,2);
    assert.ok(result.scrollWidth<=width,JSON.stringify({width,lang,theme,result}));
    for(const row of result.rows){
      assert.equal(row.buttons.length,2);
      assert.ok(row.buttons.every(b=>b.height>=44 && b.width>=44));
      assert.ok(width<=480?row.actions.top>=row.content.bottom:row.actions.left>=row.content.right);
    }
    for(let i=0;i<2;i++)assert.ok(Math.abs(result.rows[0].buttons[i].right-result.rows[1].buttons[i].right)<1,'operation columns align');
    assert.equal(result.eventButtons,1);
    const buttons=result.labels[0];
    assert.deepEqual(buttons,lang==='ja'?['完了を記録','詳細']:['Mark done','Details']);
    const habitCards = await evaluate(`[...document.querySelectorAll('#habits .card')].map(card => ({
      paragraphs: [...card.querySelectorAll('.card-content p')].map(p => p.textContent),
      buttons: [...card.querySelectorAll('button')].map(button => button.textContent),
      injected: Boolean(card.querySelector('img')),
      contentFits: card.querySelector('.card-content').scrollWidth <= card.querySelector('.card-content').clientWidth,
    }))`);
    const cue = lang === 'ja' ? 'きっかけ：' : 'Cue: ';
    const minimum = lang === 'ja' ? '最小版：' : 'Minimum version: ';
    const open = lang === 'ja' ? '未記録' : 'Not recorded';
    assert.deepEqual(habitCards.map(card => card.paragraphs), [
      [open, cue + habitCue, minimum + habitMinimum],
      [open, cue + 'After breakfast'],
      [open, minimum + 'One word'],
      [open],
      [lang === 'ja' ? '✓ 完了' : '✓ Done', minimum + 'One word'],
      [lang === 'ja' ? '休みを記録済み' : 'Rest day recorded'],
    ]);
    assert.ok(habitCards.every(card => card.contentFits && !card.injected));
    const minimumButton = lang === 'ja' ? '最小版を記録' : 'Record minimum';
    const restButton = lang === 'ja' ? '今日は休む' : 'Rest today';
    const undoRest = lang === 'ja' ? '休みを取り消す' : 'Undo rest';
    const guidedButtons = [buttons[0], minimumButton, restButton, buttons[1]];
    const basicButtons = [buttons[0], restButton, buttons[1]];
    assert.deepEqual(habitCards.map(card => card.buttons), [
      guidedButtons, basicButtons, guidedButtons, basicButtons, [buttons[1]], [undoRest, buttons[1]],
    ]);
    const focus=await evaluate(`(()=>{const buttons=document.querySelectorAll('#tasks .card button');buttons[0].focus();return document.activeElement===buttons[0]})()`);
    assert.equal(focus,true);
    await command('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
    await command('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
    assert.equal(await evaluate(`document.activeElement===document.querySelectorAll('#tasks .card button')[1]`),true);
    await command('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',text:'\r',windowsVirtualKeyCode:13});
    await command('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
    assert.equal(await evaluate(`document.querySelector('#detail-dialog').open`),true);
    results.push({width,lang,theme,form,...result});
  }
  focusScenario = true;
  const focusUrl = `http://127.0.0.1:${port}/planner?lang=ja`;
  let focusVisit = 0;
  async function openFocus(url = focusUrl) {
    url += "&visit=" + (++focusVisit);
    await command("Page.navigate", {url});
    for (let i = 0; i < 100; i++) {
      if (await evaluate(`location.href === ${JSON.stringify(url)} && !document.querySelector('#daily-focus')?.hidden && document.querySelector('#daily-focus-select')?.options.length > 0`)) return;
      await delay(30);
    }
    throw Error("Daily focus did not load");
  }
  await openFocus();
  assert.equal(await evaluate(`document.querySelector('#daily-focus-heading').textContent`), "今日の重点タスク");
  await evaluate(`for(let i=0;i<3;i++){document.querySelector('#daily-focus-form').requestSubmit()}`);
  assert.equal(await evaluate(`document.querySelectorAll('#daily-focus-items article').length`), 3);
  assert.equal(await evaluate(`document.querySelector('#daily-focus-add').disabled`), true);
  await openFocus();
  assert.equal(await evaluate(`document.querySelectorAll('#daily-focus-items article').length`), 3);
  await evaluate(`document.querySelector('#daily-focus-items article button:last-child')?.focus()`);
  await evaluate(`[...document.querySelectorAll('#daily-focus-items button')].find(b=>b.textContent==='解除').click()`);
  assert.equal(await evaluate(`document.querySelectorAll('#daily-focus-items article').length`), 2);
  focusBlocked = true;
  await openFocus();
  assert.equal(await evaluate(`document.querySelectorAll('#daily-focus-items article').length`), 1);
  await command("Page.navigate", {url: focusUrl + "&date=2031-02-04"});
  for (let i=0;i<100;i++) {
    if (await evaluate(`location.search.includes('2031-02-04') && document.querySelector('#daily-focus')?.hidden`)) break;
    await delay(30);
  }
  assert.equal(await evaluate(`document.querySelector('#daily-focus').hidden`), true);
  assert.equal(requests.filter(r=>r.method !== "GET").length, 0, "focus selection never writes to server");
  focusScenario = false;
  focusBlocked = false;
  for (const [date, status] of [
    ['2031-02-02', 'Minimum version recorded'],
    ['2031-02-04', 'Not recorded'],
  ]) {
    await command('Page.navigate', {url: `http://127.0.0.1:${port}/planner?lang=en&date=${date}`});
    for (let attempt = 0; attempt < 100; attempt += 1) {
      if (await evaluate('document.querySelectorAll("#habits .card").length === 6')) break;
      await delay(30);
    }
    assert.equal(await evaluate(`document.querySelector('#habits .card:first-child p').textContent`), status);
    assert.equal(await evaluate(`document.querySelector('#habits .card:nth-child(4) p').textContent`),
      date === '2031-02-02' ? 'Rest day recorded' : 'Not recorded');
    assert.deepEqual(await evaluate(`[...document.querySelectorAll('#habits .card:nth-child(4) button')].map(button => button.textContent)`), ['Details']);
    assert.deepEqual(await evaluate(`[...document.querySelectorAll('#habits .card:first-child button')].map(button => button.textContent)`), ['Details']);
  }
  async function requestSuggestion() {
    await evaluate(`(() => {
      document.querySelector("#flow-disclosure").open = true;
      document.querySelector("#flow-start").value = "09:00";
      document.querySelector("#flow-end").value = "17:00";
      document.querySelector("#flow-form").requestSubmit();
    })()`);
    for (let attempt = 0; attempt < 100; attempt += 1) {
      if (await evaluate('Boolean(document.querySelector(".flow-candidate"))')) return;
      await delay(30);
    }
    throw Error("Daily Flow did not render");
  }
  await resize(390);
  await command('Page.navigate', {url: `http://127.0.0.1:${port}/planner?lang=ja`});
  for (let attempt = 0; attempt < 100; attempt += 1) {
    if (await evaluate('document.querySelectorAll("#habits .card").length === 6')) break;
    await delay(30);
  }
  await requestSuggestion();
  assert.equal(await evaluate('document.querySelector(".flow-candidate > button").textContent'), "実行予定を確認");
  await evaluate('document.querySelector(".flow-candidate > button").click()');
  for (let attempt = 0; attempt < 100; attempt += 1) {
    if (await evaluate('document.querySelector("#detail-dialog").open')) break;
    await delay(30);
  }
  assert.equal(await evaluate('document.activeElement.id'), "detail-close");
  const preview = await evaluate('document.querySelector("#detail-content").textContent');
  assert.match(preview, /08:00\+09:00/);
  assert.match(preview, /09:00:00\+09:00.*09:30:00\+09:00/);
  await command('Input.dispatchKeyEvent', {type: 'keyDown', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27});
  await command('Input.dispatchKeyEvent', {type: 'keyUp', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27});
  assert.equal(await evaluate('document.querySelector("#detail-dialog").open'), false);

  readOnly = true;
  await command('Page.navigate', {url: `http://127.0.0.1:${port}/planner?lang=en`});
  for (let attempt = 0; attempt < 100; attempt += 1) {
    if (await evaluate('document.querySelectorAll("#habits .card button").length === 6')) break;
    await delay(30);
  }
  assert.deepEqual(await evaluate(`[...document.querySelectorAll('#habits .card:first-child button')].map(button => button.textContent)`), ['Details']);
  assert.ok(await evaluate(`document.querySelector('#habits .card:first-child').textContent.includes('Minimum version: ')`));
  assert.deepEqual(await evaluate(`[...document.querySelectorAll('#habits .card:last-child button')].map(button => button.textContent)`), ['Details']);
  await requestSuggestion();
  assert.equal(await evaluate('document.querySelector(".flow-candidate > button") === null'), true);

  habitReviewScenario = "error";
  await command("Page.navigate", {url: `http://127.0.0.1:${port}/planner?lang=en&date=2031-02-05`});
  async function waitForHabitReview(expression) {
    for (let attempt = 0; attempt < 100; attempt += 1) {
      if (await evaluate(expression)) return;
      await delay(30);
    }
    throw Error("Habit review did not finish: " + expression);
  }
  await waitForHabitReview('document.querySelector("#habit-week-retry")?.hidden === false');
  assert.equal(await evaluate('document.querySelectorAll("#habits .card").length'), 3);
  assert.equal(await evaluate('document.querySelectorAll(".habit-resume").length'), 0);
  habitReviewScenario = "normal";
  await evaluate('document.querySelector("#habit-weekly").open = true; document.querySelector("#habit-week-retry").click()');
  await waitForHabitReview('document.querySelectorAll("#habit-week-items .card").length === 3');
  assert.deepEqual(await evaluate('[...document.querySelectorAll(".habit-resume")].map(n => n.closest(".card").querySelector("strong").textContent)'), ["restart"]);
  const weekCards = '[...document.querySelectorAll("#habit-week-items .card")].map(n => n.textContent)';
  const [restart, rested, nonToday] = await evaluate(weekCards);
  assert.match(restart, /Planned 5.*Usual 1.*Minimum 0.*Rest 0.*Unrecorded 1.*Pending 3/);
  assert.match(rested, /Planned 4.*Usual 0.*Minimum 1.*Rest 1.*Unrecorded 0.*Pending 2/);
  assert.match(nonToday, /Planned 2.*Unrecorded 1.*Pending 1/);
  const plannedRequest = new URL(requests.findLast(r => r.url.includes("type=H") && r.url.startsWith("/api/agenda")).url, "http://localhost");
  assert.equal(plannedRequest.searchParams.get("to"), "2031-02-09");
  await evaluate('document.querySelector("#habit-week-items button").click()');
  assert.equal(await evaluate('document.querySelector("#detail-dialog").open'), true);

  await command("Page.navigate", {url: `http://127.0.0.1:${port}/planner?lang=ja&date=2031-02-05`});
  await waitForHabitReview('document.querySelectorAll("#habit-week-items .card").length === 3');
  assert.match((await evaluate(weekCards))[1], /予定 4.*最小版 1.*休み 1.*記録待ち 2/);
  await evaluate('document.querySelector("#next").click()');
  assert.equal(await evaluate('document.querySelectorAll(".habit-resume").length'), 0);
  await waitForHabitReview('document.querySelectorAll("#habit-week-items .card").length === 3');
  assert.equal(await evaluate('document.querySelectorAll(".habit-resume").length'), 0);
  assert.ok(requests.every(r => r.method === "GET"), "fixture never mutates data");
  process.stdout.write(JSON.stringify({viewports: results}));
} finally {
  if (socket) socket.close();
  if (browser.pid && browser.exitCode === null && browser.signalCode === null) {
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
