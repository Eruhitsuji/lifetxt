// Shared text-only rendering for the game page and Desk widgets.
(function (root) {
  "use strict";
  const words = {
    ja: {enable: "ゲーム機能を有効にしてください。", open: "ゲームページ", level: "レベル", xp: "経験値",
      quests: "今日のクエスト", empty: "対象のクエストはありません。", task: "タスク", habit: "習慣",
      first: "初めての達成", tasks5: "タスク5件", habits7: "習慣7回", level5: "レベル5", earned: "取得済み",
      locked: "未取得", history: "経験値履歴", noHistory: "対象の完了記録はありません。", focus: "ポモドーロ・集中管理"},
    en: {enable: "Enable game features to see this widget.", open: "Game page", level: "Level", xp: "Experience",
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
  function progress(model, config, lang) {
    const t = words[lang] || words.en, box = el("div");
    box.append(el("strong", t.level + " " + model.level), el("p", model.xp + " XP"));
    const meter = el("progress");
    meter.max = config.level; meter.value = model.remainder;
    meter.setAttribute("aria-label", t.xp);
    box.append(meter, el("small", model.remainder + " / " + config.level + " XP"));
    return box;
  }
  function quests(model, lang, limit = Infinity) {
    const t = words[lang] || words.en, box = el("div");
    if (!model.quests.length) return el("p", t.empty);
    const list = el("ul");
    for (const q of model.quests.slice(0, limit)) {
      const row = el("li", t[q.kind] + " · ");
      row.append(q.item.id ? link(q.item.title, "/?id=" + encodeURIComponent(q.item.id) + "&lang=" + lang)
        : el("span", q.item.title));
      list.append(row);
    }
    box.append(list);
    return box;
  }
  function achievements(model, lang) {
    const t = words[lang] || words.en, list = el("ul");
    for (const a of model.achievements) list.append(el("li", t[a.id] + " · " + (a.earned ? t.earned : t.locked)));
    return list;
  }
  function history(model, lang) {
    const t = words[lang] || words.en, list = el("ul");
    for (const e of model.events) list.append(el("li", e.date + " · " + e.title + " · +" + e.xp + " XP"));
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
  function skills(model, config, lang) {
    const t = extra[lang] || extra.en, box = el("div");
    if (!model.skills.length) return el("p", t.none);
    for (const s of model.skills) {
      const row = el("details"), title = el("summary", s.name + " · " + words[lang].level + " " + s.level + " · " + s.xp + " XP");
      row.append(title);
      const list = el("ul");
      for (const m of s.matches) list.append(el("li", m.date + " · " + m.id + " · +" + m.xp + " XP · " + t[m.reason] + ": " + m.value));
      row.append(list); box.append(row);
    }
    return box;
  }
  function goals(model, lang) {
    const t = extra[lang] || extra.en, box = el("div");
    if (!model.goals.length) return el("p", t.none);
    for (const g of model.goals) {
      const row = el("details");
      const percent = g.total ? Math.floor(100 * g.done / g.total) : null;
      row.append(el("summary", g.title + " · " + (percent === null ? "—" : percent + "%") + " · " + g.done + "/" + g.total));
      row.append(el("p", t.basis));
      const list = el("ul");
      for (const task of g.tasks) list.append(el("li", (task.done ? "✓ " : "○ ") + task.title + " (" + task.id + ")"));
      row.append(list);
      if (g.missing.length) row.append(el("p", t.missing + ": " + g.missing.join(", ")));
      box.append(row);
    }
    return box;
  }
  function weekly(model, lang) {
    const t = extra[lang] || extra.en, w = model.weekly, box = el("div");
    if (!w) return el("p", t.none);
    box.append(el("p", w.start + " – " + w.end));
    for (const [name, value, target] of [[words[lang].xp, w.xp, w.xpTarget], [t.tasks, w.tasks, w.taskTarget]]) {
      const label = el("label", name + " · " + value + " / " + target);
      const meter = el("progress"); meter.max = target; meter.value = Math.min(value, target);
      label.append(meter); box.append(label);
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
    const t = extra[lang] || extra.en, box = el("div");
    if (!model.rewards.length) return el("p", t.none);
    for (const r of model.rewards) {
      const row = el("p", r.name + " · " + r.threshold + " XP · ");
      if (r.claimedAt) row.append(el("span", t.claimed + " " + r.claimedAt));
      else if (r.available && onClaim) {
        const button = el("button", t.claim); button.type = "button"; button.onclick = () => onClaim(r.id, row); row.append(button);
      } else row.append(el("span", r.available ? t.claim : t.locked));
      box.append(row);
    }
    return box;
  }
  root.LifeGameView = {words, extra, el, link, progress, quests, achievements, history, skills, goals, weekly, avatar, rewards};
})(globalThis);
