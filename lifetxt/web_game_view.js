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
  root.LifeGameView = {words, el, link, progress, quests, achievements, history};
})(globalThis);
