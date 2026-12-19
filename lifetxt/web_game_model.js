// Shared, deterministic game projection. No records or awards are written here.
(function (root) {
  "use strict";
  const key = "lifetxt-game-settings-v1";
  let identity = typeof window === "undefined" ? "legacy" : null, readyPromise;
  function ready() {
    if (identity !== null) return Promise.resolve(identity !== "blocked");
    if (!readyPromise) readyPromise = fetch("/api/web/v1/browser/session", {cache: "no-store"})
      .then(async response => {
        if (response.status === 404) identity = "legacy";
        else if (response.ok) {
          const session = await response.json(), id = session.principal?.id;
          identity = id ? JSON.stringify([session.workspace || "", String(id)]) : "blocked";
        } else identity = "blocked";
        return identity !== "blocked";
      }).catch(() => { identity = "blocked"; return false; });
    return readyPromise;
  }
  function storageKey(base) {
    if (identity === null || identity === "blocked") throw new Error("session");
    return identity === "legacy" ? base : base + ":" + encodeURIComponent(identity);
  }
  const defaults = {enabled: false, scope: "unassigned", person: "", task: 15, habit: 10, level: 100};
  const integer = (value, fallback, max) => Number.isInteger(value) && value >= 1 && value <= max ? value : fallback;
  function settings(raw) {
    raw = raw && typeof raw === "object" ? raw : {};
    return {enabled: raw.enabled === true, scope: ["unassigned", "person", "all"].includes(raw.scope) ? raw.scope : "unassigned",
      person: typeof raw.person === "string" ? raw.person.trim().slice(0, 100) : "",
      task: integer(raw.task, 15, 1000), habit: integer(raw.habit, 10, 1000), level: integer(raw.level, 100, 10000)};
  }
  function read() {
    try { return settings(JSON.parse(localStorage.getItem(storageKey(key)))); } catch (_) { return settings(); }
  }
  function save(value) {
    const normalized = settings(value);
    if (normalized.enabled && normalized.scope === "person" && !normalized.person) throw new Error("person");
    localStorage.setItem(storageKey(key), JSON.stringify(normalized));
    return normalized;
  }
  function day(value) {
    const s = String(value || "").slice(0, 10);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(s)) return "";
    const d = new Date(s + "T00:00:00Z");
    return Number.isFinite(d.getTime()) && d.toISOString().slice(0, 10) === s ? s : "";
  }
  function today(now = new Date()) {
    const pad = n => String(n).padStart(2, "0");
    return now.getFullYear() + "-" + pad(now.getMonth() + 1) + "-" + pad(now.getDate());
  }
  const values = (item, k) => Array.isArray(item?.details?.[k]) ? item.details[k] : [];
  function inScope(item, config) {
    const people = ["assignee", "owner", "person"].flatMap(k => values(item, k)).map(String);
    if (config.scope === "all") return true;
    if (config.scope === "person") return Boolean(config.person) && people.includes(config.person);
    return people.length === 0;
  }
  const advancedPrefix = "lifetxt-game-advanced-v1:";
  const cleanText = value => typeof value === "string" ? value.trim().slice(0, 100) : "";
  const strings = value => Array.isArray(value) ? [...new Set(value.map(cleanText).filter(Boolean))].slice(0, 30) : [];
  function advanced(raw = {}) {
    raw = raw && typeof raw === "object" ? raw : {};
    const skills = [], rewards = [];
    for (const s of Array.isArray(raw.skills) ? raw.skills.slice(0, 30) : []) {
      const name = cleanText(s?.name);
      if (name && !skills.some(x => x.name === name))
        skills.push({name, projects: strings(s.projects), tags: strings(s.tags)});
    }
    for (const r of Array.isArray(raw.rewards) ? raw.rewards.slice(0, 30) : []) {
      const id = cleanText(r?.id), name = cleanText(r?.name);
      if (id && name && !rewards.some(x => x.id === id))
        rewards.push({id, name, threshold: integer(r.threshold, 100, 1000000), claimedAt: day(r.claimedAt)});
    }
    return {skills, goals: strings(raw.goals), weeklyXp: integer(raw.weeklyXp, 100, 1000000),
      weeklyTasks: integer(raw.weeklyTasks, 3, 10000), rewards,
      avatar: ["none", "sprout", "star", "moon"].includes(raw.avatar) ? raw.avatar : "none"};
  }
  function advancedKey(config) {
    const c = settings(config);
    return storageKey(advancedPrefix + JSON.stringify([c.scope, c.scope === "person" ? c.person : ""]));
  }
  function readAdvanced(config) {
    try { return advanced(JSON.parse(localStorage.getItem(advancedKey(config)))); } catch (_) { return advanced(); }
  }
  function saveAdvanced(config, value) {
    const result = advanced(value);
    localStorage.setItem(advancedKey(config), JSON.stringify(result));
    return result;
  }
  function weekRange(date) {
    const d = new Date(day(date) + "T00:00:00Z");
    const offset = (d.getUTCDay() + 6) % 7;
    d.setUTCDate(d.getUTCDate() - offset);
    const start = d.toISOString().slice(0, 10);
    d.setUTCDate(d.getUTCDate() + 6);
    return {start, end: d.toISOString().slice(0, 10)};
  }
  function goalProgress(id, byId, incoming) {
    const root = byId.get(id), tasks = [], missing = new Set(), visited = new Set(), active = new Set();
    const stack = [{ref: id, exit: false}];
    while (stack.length) {
      const {ref, exit} = stack.pop();
      if (exit) { active.delete(ref); continue; }
      if (active.has(ref)) { missing.add(ref); continue; }
      if (visited.has(ref)) continue;
      const item = byId.get(ref);
      if (!item) { missing.add(ref); continue; }
      visited.add(ref); active.add(ref); stack.push({ref, exit: true});
      if (item.type === "T" && item.status !== "[-]") tasks.push({id: ref, title: item.title, done: item.status === "[x]"});
      for (const next of [...(incoming.get(ref) || []), ...values(item, "depends_on").map(String)])
        stack.push({ref: next, exit: false});
    }
    return {id, title: root?.title || id, tasks, missing: [...missing],
      done: tasks.filter(t => t.done).length, total: tasks.length};
  }
  function extended(selected, events, config, date, raw) {
    const a = advanced(raw), byId = new Map(), duplicates = new Set();
    for (const i of selected) {
      if (!i.id) continue;
      const id = String(i.id);
      if (byId.has(id)) duplicates.add(id);
      else byId.set(id, i);
    }
    for (const id of duplicates) byId.delete(id);
    const incoming = new Map();
    for (const [id, item] of byId) {
      for (const ref of [...values(item, "parent"), ...values(item, "blocks")].map(String)) {
        if (!incoming.has(ref)) incoming.set(ref, []);
        incoming.get(ref).push(id);
      }
    }
    const skills = a.skills.map(s => ({name: s.name, xp: 0, matches: []}));
    for (const e of events) {
      const item = byId.get(e.id);
      if (!item) continue;
      for (let n = 0; n < a.skills.length; n++) {
        const rule = a.skills[n];
        const project = values(item, "project").map(String).find(v => rule.projects.includes(v));
        const tag = values(item, "tag").map(String).find(v => rule.tags.includes(v));
        if (project === undefined && tag === undefined) continue;
        skills[n].xp += e.xp;
        skills[n].matches.push({id: e.id, date: e.date, xp: e.xp,
          reason: project !== undefined ? "project" : "tag", value: project ?? tag});
        break;
      }
    }
    for (const s of skills) s.level = Math.floor(s.xp / config.level) + 1;
    const range = weekRange(date), weekEvents = events.filter(e => e.date >= range.start && e.date <= date);
    const weekly = {...range, xp: weekEvents.reduce((sum, e) => sum + e.xp, 0),
      tasks: weekEvents.filter(e => e.kind === "task").length, xpTarget: a.weeklyXp, taskTarget: a.weeklyTasks};
    const xp = events.reduce((sum, e) => sum + e.xp, 0);
    return {skills, goals: a.goals.map(id => goalProgress(id, byId, incoming)), weekly, avatar: a.avatar,
      rewards: a.rewards.map(r => ({...r, available: xp >= r.threshold}))};
  }
  function project(items, raw, date = today(), advancedSettings = {}) {
    const config = settings(raw), events = [], quests = [];
    if (!config.enabled || !day(date)) return {events, quests, xp: 0, level: 1, remainder: 0, achievements: [], skills: [], goals: [], weekly: null, avatar: "none", rewards: []};
    const selected = (Array.isArray(items) ? items : []).filter(i => i && inScope(i, config));
    const counts = new Map();
    for (const i of selected) if (i.id) counts.set(String(i.id), (counts.get(String(i.id)) || 0) + 1);
    for (const i of selected) {
      const id = String(i.id || ""), done = values(i, "done");
      if (i.type === "T" && i.status === "[x]" && id && counts.get(id) === 1) {
        const d = day(done[0]);
        if (d && d <= date) events.push({id, date: d, title: i.title, kind: "task", xp: config.task});
      }
      if (i.type === "H" && !["[-]", "[N]"].includes(i.status) && id && counts.get(id) === 1) {
        const full = new Set(done.map(day).filter(Boolean));
        const minimum = new Set(values(i, "habit_minimum_done").map(day).filter(Boolean));
        const rest = new Set(values(i, "habit_rest").map(day).filter(Boolean));
        for (const d of new Set([...full, ...minimum])) {
          if (d <= date && !rest.has(d)) events.push({id, date: d, title: i.title, kind: "habit", xp: minimum.has(d) ? Math.max(1, Math.floor(config.habit / 2)) : config.habit});
        }
        if (!full.has(date) && !minimum.has(date) && !rest.has(date)) quests.push({item: i, kind: "habit"});
      }
      if (i.type === "T" && ["[ ]", "[/]", "[?]"].includes(i.status)) {
        const dates = ["due", "at", "on", "from"].flatMap(k => values(i, k)).map(day).filter(Boolean);
        if (dates.some(d => d <= date)) quests.push({item: i, kind: "task"});
      }
    }
    events.sort((a, b) => b.date.localeCompare(a.date) || a.id.localeCompare(b.id));
    quests.sort((a, b) => a.kind.localeCompare(b.kind) || String(a.item.title).localeCompare(String(b.item.title)));
    const xp = events.reduce((n, e) => n + e.xp, 0), level = Math.floor(xp / config.level) + 1;
    const tasks = events.filter(e => e.kind === "task").length, habits = events.filter(e => e.kind === "habit").length;
    const achievements = [
      {id: "first", earned: events.length >= 1},
      {id: "tasks5", earned: tasks >= 5},
      {id: "habits7", earned: habits >= 7},
      {id: "level5", earned: level >= 5}
    ];
    return {events, quests, xp, level, remainder: xp % config.level, achievements,
      ...extended(selected, events, config, date, advancedSettings)};
  }
  root.LifeGame = {key, advancedPrefix, ready, settings, read, save, day, today, inScope, advanced, advancedKey, readAdvanced, saveAdvanced, project};
})(globalThis);
