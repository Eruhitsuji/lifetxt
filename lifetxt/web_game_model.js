// Shared, deterministic game projection. No records or awards are written here.
(function (root) {
  "use strict";
  const key = "lifetxt-game-settings-v1";
  const defaults = {enabled: false, scope: "unassigned", person: "", task: 15, habit: 10, level: 100};
  const integer = (value, fallback, max) => Number.isInteger(value) && value >= 1 && value <= max ? value : fallback;
  function settings(raw) {
    raw = raw && typeof raw === "object" ? raw : {};
    return {enabled: raw.enabled === true, scope: ["unassigned", "person", "all"].includes(raw.scope) ? raw.scope : "unassigned",
      person: typeof raw.person === "string" ? raw.person.trim().slice(0, 100) : "",
      task: integer(raw.task, 15, 1000), habit: integer(raw.habit, 10, 1000), level: integer(raw.level, 100, 10000)};
  }
  function read() {
    try { return settings(JSON.parse(localStorage.getItem(key))); } catch (_) { return settings(); }
  }
  function save(value) {
    const normalized = settings(value);
    if (normalized.enabled && normalized.scope === "person" && !normalized.person) throw new Error("person");
    localStorage.setItem(key, JSON.stringify(normalized));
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
  function project(items, raw, date = today()) {
    const config = settings(raw), events = [], quests = [];
    if (!config.enabled || !day(date)) return {events, quests, xp: 0, level: 1, remainder: 0, achievements: []};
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
    return {events, quests, xp, level, remainder: xp % config.level, achievements};
  }
  root.LifeGame = {key, settings, read, save, day, today, project};
})(globalThis);
