// Shared text-only rendering for the game page and Desk widgets.
(function (root) {
  "use strict";
  const words = {
    ja: {enable: "クエスト機能を有効にしてください。", open: "クエストページ", level: "レベル", xp: "経験値",
      quests: "今日のクエスト", empty: "対象のクエストはありません。", task: "タスク", habit: "習慣",
      first: "初めての達成", tasks5: "タスク5件", habits7: "習慣7回", level5: "レベル5", earned: "取得済み",
      locked: "未取得", history: "経験値履歴", noHistory: "対象の完了記録はありません。", focus: "ポモドーロ・集中管理"},
    en: {enable: "Enable quest features to see this widget.", open: "Quest page", level: "Level", xp: "Experience",
      quests: "Today's quests", empty: "No matching quests.", task: "Task", habit: "Habit",
      first: "First completion", tasks5: "Five tasks", habits7: "Seven habit days", level5: "Level 5", earned: "Earned",
      locked: "Locked", history: "Experience history", noHistory: "No dated completions.", focus: "Pomodoro and focus"}
  };
  function el(tag, text) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function link(text, href) { const a = el("a", text); a.href = href; return a; }
  function itemLink(text, id, lang, onItem) {
    if (!id) return el("span", text);
    const a = link(text, "/?id=" + encodeURIComponent(id) + "&lang=" + lang);
    a.className = "game-item-link";
    if (onItem) a.addEventListener("click", event => {
      if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      if (onItem(id)) event.preventDefault();
    });
    return a;
  }
  const icons = {
    progress: "M4 17l5-5 4 3 7-10M15 5h5v5",
    quests: "M5 5h14v15H5zM8 10l2 2 5-5M8 16h8",
    weekly: "M4 7h16v13H4zM4 11h16M8 4v5M16 4v5",
    skills: "M12 3l3 6 6 3-6 3-3 6-3-6-6-3 6-3z",
    goals: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10zM12 11v2",
    rewards: "M4 10h16v10H4zM3 7h18v3H3zM12 7v13M12 7c-8 0-6-6-2-3l2 3c8 0 6-6 2-3z"
  };
  function icon(kind) {
    const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 24 24"); svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS(ns, "path");
    path.setAttribute("d", icons[kind] || icons.progress); path.setAttribute("fill", "none");
    path.setAttribute("stroke", "currentColor"); path.setAttribute("stroke-width", "1.7");
    path.setAttribute("stroke-linecap", "round"); path.setAttribute("stroke-linejoin", "round");
    svg.append(path); return svg;
  }
  function card(kind) {
    const box = el("div"); box.className = "game-card"; box.dataset.kind = kind; return box;
  }
  function badge(kind) {
    const node = el("span"); node.className = "game-icon"; node.append(icon(kind)); return node;
  }
  function meter(value, max, label) {
    const bar = el("progress"); bar.max = max; bar.value = Math.min(value, max);
    bar.setAttribute("aria-label", label); return bar;
  }
  function progress(model, config, lang) {
    const t = words[lang] || words.en, box = card("progress"), ring = el("div");
    ring.className = "game-ring";
    ring.style.setProperty("--game-fraction", String(model.remainder / config.level));
    ring.setAttribute("aria-hidden", "true");
    const center = el("span", String(model.level)); center.className = "game-ring-number"; ring.append(center);
    const info = el("div"); info.className = "game-ring-info";
    info.append(el("strong", t.level + " " + model.level), el("p", model.xp + " XP"),
      meter(model.remainder, config.level, t.xp), el("small", model.remainder + " / " + config.level + " XP"));
    const hero = el("div"); hero.className = "game-hero"; hero.append(ring, info); box.append(hero);
    return box;
  }
  function quests(model, lang, limit = Infinity, onItem) {
    const t = words[lang] || words.en, box = card("quests");
    if (!model.quests.length) { box.append(el("p", t.empty)); return box; }
    const list = el("ul"); list.className = "game-list";
    for (const q of model.quests.slice(0, limit)) {
      const row = el("li"), body = el("div"); row.className = "game-row";
      body.append(el("small", t[q.kind]), itemLink(q.item.title, q.item.id, lang, onItem));
      row.append(badge("quests"), body); list.append(row);
    }
    box.append(list); return box;
  }
  function achievements(model, lang) {
    const t = words[lang] || words.en, list = el("ul");
    for (const a of model.achievements) list.append(el("li", t[a.id] + " · " + (a.earned ? t.earned : t.locked)));
    return list;
  }
  function history(model, lang, onItem) {
    const t = words[lang] || words.en, list = el("ul");
    for (const e of model.events) {
      const row = el("li"); row.append(el("span", e.date + " · "), itemLink(e.title, e.id, lang, onItem), el("span", " · +" + e.xp + " XP")); list.append(row);
    }
    return model.events.length ? list : el("p", t.noHistory);
  }
  const extra = {
    ja: {skills: "分野別の成長", goals: "目標の進捗", weekly: "週間クエスト", rewards: "自分への報酬",
      none: "設定されていません。", tasks: "完了タスク", missing: "未解決または循環する参照",
      basis: "集計対象のタスク", claim: "取得する", claimed: "取得済み", locked: "未達成",
      project: "プロジェクト", tag: "タグ", week: "今週", avatar: "アバター"},
    en: {skills: "Growth by area", goals: "Goal progress", weekly: "Weekly quests", rewards: "Personal rewards",
      none: "Nothing configured.", tasks: "Completed tasks", missing: "Unresolved or cyclic references",
      basis: "Included tasks", claim: "Claim", claimed: "Claimed", locked: "Locked",
      project: "Project", tag: "Tag", week: "This week", avatar: "Avatar"}
  };
  function skills(model, config, lang, onItem) {
    const t = extra[lang] || extra.en, box = card("skills");
    if (!model.skills.length) { box.append(el("p", t.none)); return box; }
    for (const s of model.skills) {
      const row = el("details"), title = el("summary", s.name + " · " + words[lang].level + " " + s.level + " · " + s.xp + " XP");
      row.className = "game-detail"; row.append(title, meter(s.xp % config.level, config.level, words[lang].xp));
      const list = el("ul"); list.className = "game-evidence";
      for (const m of s.matches) {
        const entry = el("li"); entry.append(el("span", m.date + " · "), itemLink(m.id, m.id, lang, onItem),
          el("span", " · +" + m.xp + " XP · " + t[m.reason] + ": " + m.value)); list.append(entry);
      }
      row.append(list); box.append(row);
    }
    return box;
  }
  function goals(model, lang, onItem) {
    const t = extra[lang] || extra.en, box = card("goals");
    if (!model.goals.length) { box.append(el("p", t.none)); return box; }
    for (const g of model.goals) {
      const row = el("details"); row.className = "game-detail";
      const percent = g.total ? Math.floor(100 * g.done / g.total) : null;
      row.append(el("summary", g.title + " · " + (percent === null ? "—" : percent + "%") + " · " + g.done + "/" + g.total));
      if (g.total) row.append(meter(g.done, g.total, g.title));
      const goal = el("p"); goal.append(itemLink(g.title, g.id, lang, onItem)); row.append(goal, el("p", t.basis));
      const list = el("ul"); list.className = "game-evidence";
      for (const task of g.tasks) {
        const entry = el("li"); entry.append(el("span", task.done ? "✓ " : "○ "), itemLink(task.title, task.id, lang, onItem),
          el("small", " (" + task.id + ")")); list.append(entry);
      }
      row.append(list);
      if (g.missing.length) row.append(el("p", t.missing + ": " + g.missing.join(", ")));
      box.append(row);
    }
    return box;
  }
  function weekly(model, lang) {
    const t = extra[lang] || extra.en, w = model.weekly, box = card("weekly");
    if (!w) { box.append(el("p", t.none)); return box; }
    const date = el("small", w.start + " – " + w.end); date.className = "game-date"; box.append(date);
    for (const [name, value, target] of [[words[lang].xp, w.xp, w.xpTarget], [t.tasks, w.tasks, w.taskTarget]]) {
      const label = el("div"), heading = el("div"); label.className = "game-metric"; heading.className = "game-metric-label";
      heading.append(el("span", name), el("strong", value + " / " + target));
      label.append(heading, meter(value, target, name)); box.append(label);
    }
    return box;
  }
  function avatar(name, lang) {
    const t = extra[lang] || extra.en;
    if (name === "none") return el("span");
    const node = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    node.setAttribute("viewBox", "0 0 64 64"); node.setAttribute("width", "64"); node.setAttribute("height", "64");
    node.setAttribute("role", "img"); node.setAttribute("aria-label", t.avatar + " · " + name);
    const shape = document.createElementNS(node.namespaceURI, "path");
    shape.setAttribute("d", {sprout: "M32 58V30C8 32 8 9 8 9S31 8 32 30C34 8 56 8 56 8S57 32 32 34",
      star: "M32 4L39 23L60 24L43 37L49 58L32 45L15 58L21 37L4 24L25 23Z",
      moon: "M47 5A27 27 0 1 0 59 47A23 23 0 0 1 47 5Z"}[name] || "");
    shape.setAttribute("fill", {sprout: "#49a66b", star: "#e6ab35", moon: "#819ce0"}[name] || "currentColor");
    node.append(shape); return node;
  }
  function rewards(model, lang, onClaim) {
    const t = extra[lang] || extra.en, box = card("rewards");
    if (!model.rewards.length) { box.append(el("p", t.none)); return box; }
    for (const r of model.rewards) {
      const row = el("div"), body = el("div"); row.className = "game-row";
      body.append(el("strong", r.name), el("small", r.threshold + " XP"));
      row.append(badge("rewards"), body);
      if (r.claimedAt) row.append(el("small", t.claimed + " " + r.claimedAt));
      else if (r.available && onClaim) {
        const button = el("button", t.claim); button.type = "button"; button.onclick = () => onClaim(r.id, row); row.append(button);
      } else row.append(el("small", r.available ? t.claim : t.locked));
      box.append(row);
    }
    return box;
  }
  root.LifeGameView = {words, extra, el, link, itemLink, progress, quests, achievements, history, skills, goals, weekly, avatar, rewards};
})(globalThis);
