(function () {
  "use strict";
  const $ = id => document.getElementById(id);
  const lang = document.documentElement.lang === "ja" ? "ja" : "en";
  const ja = lang === "ja", t = LifeGameView.words[lang];
  const labels = ja ? {
    title: "クエスト", settings: "設定", enable: "クエスト機能を有効にする", scope: "集計対象",
    unassigned: "担当者のない項目", person: "指定した担当者・所有者", all: "閲覧可能な全項目",
    personLabel: "担当者名", task: "タスク XP", habit: "習慣 XP", level: "レベルごとの XP",
    save: "保存", progress: "成長", achievements: "実績", refresh: "更新", desk: "Desk を開く",
    note: "設定はこのブラウザーに保存されます。配点を変えると過去の記録も再集計します。ID と完了日がある記録を対象とします。",
    quests: "今日のクエスト", questNote: "期限が今日以前のタスクと、今日の実施・休息が未記録の習慣を表示します。",
    focusNote: "既存の Desk の集中画面で時間設定、開始、一時停止、再開、休憩を操作できます。",
    focusLink: "集中画面を開く", saved: "保存しました。", failed: "設定を保存できませんでした。担当者名とブラウザーの保存設定を確認してください。",
    loadFailed: "記録を読み込めませんでした。更新してください。"
  } : {
    title: "Quests", settings: "Settings", enable: "Enable quest features", scope: "Scope",
    unassigned: "Unassigned records", person: "Selected person", all: "All visible records", personLabel: "Person name",
    task: "Task XP", habit: "Habit XP", level: "XP per level", save: "Save", progress: "Progress",
    achievements: "Achievements", refresh: "Refresh", desk: "Open Desk",
    note: "Settings are stored in this browser. Changing points recalculates past records. Records need an ID and completion date.",
    quests: "Today's quests", questNote: "Shows tasks due today or earlier and habits without a completion or rest record today.",
    focusNote: "Use the existing Desk focus screen to set lengths, start, pause, resume and take breaks.",
    focusLink: "Open focus screen", saved: "Saved.", failed: "Could not save settings. Check the person name and browser storage.",
    loadFailed: "Could not load records. Please refresh."
  };
  document.title = "life.txt " + labels.title;
  for (const [id, value] of Object.entries({title: labels.title, "settings-title": labels.settings,
    "enable-label": labels.enable, "scope-label": labels.scope, "person-label": labels.personLabel,
    "task-label": labels.task, "habit-label": labels.habit, "level-label": labels.level, save: labels.save,
    "settings-note": labels.note, "progress-title": labels.progress, "quests-title": labels.quests,
    "quest-note": labels.questNote, "achievements-title": labels.achievements, "history-title": t.history,
    "focus-title": t.focus, "focus-note": labels.focusNote, refresh: labels.refresh})) $(id).textContent = value;
  $("subtitle").textContent = ja ? "日々の達成、目標、成長をひと目で確認できます。" : "Your daily progress, goals and growth at a glance.";
  for (const option of $("scope").options) option.textContent = labels[option.value];
  const query = "?lang=" + lang;
  $("navigation").append(LifeGameView.link(ja ? "トップへ戻る" : "Back to top", "/" + query),
    LifeGameView.link(labels.desk, "/desk" + query),
    LifeGameView.link(ja ? "クエスト用 Desk プリセット" : "Quest Desk preset", "/desk" + query + "&preset=game"));
  $("focus-link").append(LifeGameView.link(labels.focusLink, "/desk" + query + "&preset=focus#focuswork-zone"));
  function formFrom(config) {
    $("enabled").checked = config.enabled;
    for (const key of ["scope", "person", "task", "habit", "level"]) $(key).value = config[key];
    $("person").disabled = config.scope !== "person";
  }
  $("scope").onchange = () => { $("person").disabled = $("scope").value !== "person"; };
  const dialog = $("game-item-dialog");
  $("game-item-close").textContent = ja ? "閉じる" : "Close";
  $("game-item-close").onclick = () => dialog.close();
  function openItem(id) {
    if (typeof dialog.showModal !== "function") return false;
    const config = LifeGame.read();
    const matches = records.filter(item => String(item.id) === id && LifeGame.inScope(item, config));
    if (matches.length !== 1) return false;
    const item = matches[0], body = $("game-item-body"), actions = $("game-item-actions");
    $("game-item-title").textContent = item.title || id;
    body.replaceChildren(); actions.replaceChildren();
    const list = document.createElement("dl");
    const fields = [[ja ? "種類" : "Type", item.type], [ja ? "状態" : "Status", item.status],
      ...Object.entries(item.details || {}).map(([key, value]) => [key, Array.isArray(value) ? value.join(", ") : String(value)])];
    for (const [key, value] of fields) {
      if (!value) continue;
      const row = document.createElement("div"), term = document.createElement("dt"), detail = document.createElement("dd");
      term.textContent = key;
      if (key === "url" && /^https?:\/\//i.test(value)) {
        try {
          const url = new URL(value);
          if (["http:", "https:"].includes(url.protocol)) {
            const a = LifeGameView.link(value, url.href); a.target = "_blank"; a.rel = "noopener noreferrer"; detail.append(a);
          } else detail.textContent = value;
        } catch (_) { detail.textContent = value; }
      } else detail.textContent = value;
      row.append(term, detail); list.append(row);
    }
    body.append(list);
    const editor = LifeGameView.link(ja ? "通常の画面で開く" : "Open in full interface", "/?id=" + encodeURIComponent(id) + "&lang=" + lang);
    editor.className = "game-nav-link"; actions.append(editor);
    dialog.showModal(); return true;
  }
  for (const a of document.querySelectorAll("#navigation a, #focus-link a")) a.classList.add("game-nav-link");
  const extra = ja ? {
    advanced: "詳細設定", note: "集計対象ごとにこのブラウザーに保存します。記録自体は変更しません。",
    skills: "分野別の成長", skillNote: "プロジェクトまたはタグの完全一致を上から評価します。各記録は最初の一致分野にのみ加点されます。複数値はカンマ区切りです。",
    skill: "分野名", projects: "プロジェクト", tags: "タグ", addSkill: "分野を追加", remove: "削除", up: "上へ", down: "下へ",
    goals: "目標の進捗", goalNote: "既存のタスクまたはノートを選択します。子項目と依存タスクを一度ずつ数え、未解決参照を表示します。",
    goal: "目標にする項目", addGoal: "目標に追加", weekly: "週間クエスト", weeklyXp: "週間 XP 目標", weeklyTasks: "週間タスク目標",
    rewards: "自分への報酬", rewardNote: "累積 XP が閾値に達したら手動で取得できます。XP は消費しません。取得記録はこのブラウザーに保存します。",
    rewardName: "報酬名", threshold: "必要 XP", addReward: "報酬を追加", avatar: "アバター", none: "なし", sprout: "芽", star: "星", moon: "月",
    invalid: "名前や入力値を確認してください。", save: "詳細設定を保存"
  } : {
    advanced: "Advanced settings", note: "Stored in this browser separately for each scope. Records are unchanged.",
    skills: "Growth by area", skillNote: "Projects and tags match exactly, in order. Each record awards points to the first matching area only. Separate values with commas.",
    skill: "Area name", projects: "Projects", tags: "Tags", addSkill: "Add area", remove: "Remove", up: "Move up", down: "Move down",
    goals: "Goal progress", goalNote: "Select an existing task or note. Child and dependency tasks count once; unresolved references are shown.",
    goal: "Goal record", addGoal: "Add goal", weekly: "Weekly quests", weeklyXp: "Weekly XP target", weeklyTasks: "Weekly task target",
    rewards: "Personal rewards", rewardNote: "Claim manually after reaching the total XP threshold. XP is not spent. Claims are stored in this browser.",
    rewardName: "Reward name", threshold: "Required XP", addReward: "Add reward", avatar: "Avatar", none: "None", sprout: "Sprout", star: "Star", moon: "Moon",
    invalid: "Check the names and values.", save: "Save advanced settings"
  };
  for (const [id, value] of Object.entries({"advanced-title": extra.advanced, "advanced-note": extra.note,
    "skills-title": extra.skills, "skills-legend": extra.skills, "skills-note": extra.skillNote, "add-skill": extra.addSkill,
    "goals-title": extra.goals, "goals-legend": extra.goals, "goals-note": extra.goalNote, "goal-label": extra.goal,
    "add-goal": extra.addGoal, "weekly-title": extra.weekly, "weekly-legend": extra.weekly,
    "weekly-xp-label": extra.weeklyXp, "weekly-tasks-label": extra.weeklyTasks, "rewards-title": extra.rewards,
    "rewards-legend": extra.rewards, "rewards-note": extra.rewardNote, "reward-name-label": extra.rewardName,
    "reward-threshold-label": extra.threshold, "add-reward": extra.addReward, "avatar-label": extra.avatar,
    "advanced-save": extra.save})) $(id).textContent = value;
  for (const name of ["none", "sprout", "star", "moon"]) {
    const option = document.createElement("option"); option.value = name; option.textContent = extra[name];
    $("avatar-select").append(option);
  }
  const make = LifeGameView.el;
  function button(text, action) {
    const b = make("button", text); b.type = "button"; b.onclick = action; return b;
  }
  let draft = LifeGame.advanced(), records = [], draftScope = "";
  const split = s => s.split(",").map(x => x.trim()).filter(Boolean);
  function skillRows() {
    return [...$("skill-editor").children].map(row => ({
      name: row.querySelector("[data-field=name]").value,
      projects: split(row.querySelector("[data-field=projects]").value),
      tags: split(row.querySelector("[data-field=tags]").value)
    }));
  }
  function drawSkills() {
    $("skill-editor").replaceChildren();
    draft.skills.forEach((skill, index) => {
      const row = make("div");
      for (const [field, label, value] of [["name", extra.skill, skill.name], ["projects", extra.projects, skill.projects.join(", ")],
        ["tags", extra.tags, skill.tags.join(", ")]]) {
        const l = make("label", label), input = make("input"); input.dataset.field = field; input.value = value;
        input.maxLength = field === "name" ? 100 : 3000; l.append(input); row.append(l);
      }
      const move = delta => {
        draft.skills = skillRows(); const to = index + delta;
        [draft.skills[index], draft.skills[to]] = [draft.skills[to], draft.skills[index]]; drawSkills();
      };
      const up = button(extra.up, () => move(-1)), down = button(extra.down, () => move(1));
      up.disabled = index === 0; down.disabled = index === draft.skills.length - 1;
      row.append(up, down, button(extra.remove, () => { draft.skills = skillRows(); draft.skills.splice(index, 1); drawSkills(); }));
      $("skill-editor").append(row);
    });
    $("add-skill").disabled = draft.skills.length >= 30;
  }
  function drawGoals() {
    $("goal-editor").replaceChildren();
    for (const id of draft.goals) {
      const item = records.find(i => String(i.id) === id && LifeGame.inScope(i, LifeGame.read())), row = make("li", (item ? item.title + " · " : "") + id + " ");
      row.append(button(extra.remove, () => { draft.goals = draft.goals.filter(x => x !== id); drawGoals(); }));
      $("goal-editor").append(row);
    }
    $("add-goal").disabled = !$("goal-select").value || draft.goals.length >= 30;
  }
  function goalOptions() {
    const select = $("goal-select"); select.replaceChildren();
    const config = LifeGame.read(), counts = new Map();
    for (const i of records) if (i.id) counts.set(String(i.id), (counts.get(String(i.id)) || 0) + 1);
    for (const i of records) {
      if (!i.id || counts.get(String(i.id)) !== 1 || !["T", "N"].includes(i.type) || !LifeGame.inScope(i, config)) continue;
      const option = make("option", i.title + " · " + i.id); option.value = String(i.id); select.append(option);
    }
    drawGoals();
  }
  function drawRewards() {
    $("reward-editor").replaceChildren();
    for (const r of draft.rewards) {
      const row = make("li", r.name + " · " + r.threshold + " XP ");
      row.append(button(extra.remove, () => { draft.rewards = draft.rewards.filter(x => x.id !== r.id); drawRewards(); }));
      $("reward-editor").append(row);
    }
    $("add-reward").disabled = draft.rewards.length >= 30;
  }
  function advancedForm(config) {
    draft = LifeGame.readAdvanced(config); draftScope = LifeGame.advancedKey(config);
    $("weekly-xp").value = draft.weeklyXp; $("weekly-tasks").value = draft.weeklyTasks;
    $("avatar-select").value = draft.avatar; drawSkills(); drawRewards(); goalOptions();
  }
  $("add-skill").onclick = () => { draft.skills = skillRows(); draft.skills.push({name: "", projects: [], tags: []}); drawSkills(); };
  $("add-goal").onclick = () => {
    const id = $("goal-select").value;
    if (id && !draft.goals.includes(id) && draft.goals.length < 30) draft.goals.push(id);
    drawGoals();
  };
  $("add-reward").onclick = () => {
    const name = $("reward-name").value.trim(), threshold = Number($("reward-threshold").value);
    if (!name || !Number.isInteger(threshold) || threshold < 1 || threshold > 1000000) {
      $("advanced-status").textContent = extra.invalid; return;
    }
    let id = Date.now().toString(36);
    while (draft.rewards.some(r => r.id === id)) id += "x";
    draft.rewards.push({id, name, threshold, claimedAt: ""}); $("reward-name").value = ""; drawRewards();
  };
  $("advanced-settings").onsubmit = event => {
    event.preventDefault();
    try {
      const skills = skillRows();
      if (skills.some(s => !s.name.trim()) || new Set(skills.map(s => s.name.trim())).size !== skills.length) throw new Error("name");
      const config = LifeGame.read();
      if (draftScope !== LifeGame.advancedKey(config)) throw new Error("scope");
      LifeGame.saveAdvanced(config, {...draft, skills, weeklyXp: Number($("weekly-xp").value),
        weeklyTasks: Number($("weekly-tasks").value), avatar: $("avatar-select").value});
      $("advanced-status").textContent = labels.saved; advancedForm(config); render();
    } catch (_) { $("advanced-status").textContent = extra.invalid; }
  };
  function claim(id) {
    try {
      const config = LifeGame.read(), current = LifeGame.readAdvanced(config);
      const reward = current.rewards.find(r => r.id === id);
      if (!reward || reward.claimedAt || !lastModel || lastModel.xp < reward.threshold) return;
      reward.claimedAt = LifeGame.today(); LifeGame.saveAdvanced(config, current);
      draft.rewards = current.rewards; drawRewards(); render(true);
    } catch (_) { $("advanced-status").textContent = labels.failed; }
  }
  let lastModel = null;
  let generation = 0;
  async function render(celebrate = false) {
    const token = ++generation, config = LifeGame.read();
    lastModel = null;
    $("content").hidden = !config.enabled;
    if (!config.enabled) { records = []; lastModel = null; if (dialog.open) dialog.close(); return; }
    if (draftScope !== LifeGame.advancedKey(config)) { records = []; advancedForm(config); }
    try {
      const responses = await Promise.all(["/api/items?type=T,H,N", "/api/config"]
        .map(path => fetch(path, {cache: "no-store"})));
      if (responses.some(response => !response.ok)) throw new Error("load");
      const [data, workspace] = await Promise.all(responses.map(response => response.json()));
      if (token !== generation) return;
      records = data.items || []; goalOptions();
      const model = LifeGame.project(records, config, workspace.today, LifeGame.readAdvanced(config));
      lastModel = model;
      $("weekly").replaceChildren(LifeGameView.weekly(model, lang));
      $("skills").replaceChildren(LifeGameView.skills(model, config, lang, openItem));
      $("goals").replaceChildren(LifeGameView.goals(model, lang, openItem));
      $("rewards").replaceChildren(LifeGameView.rewards(model, lang, claim));
      const avatar = LifeGameView.avatar(model.avatar, lang);
      if (celebrate) avatar.classList.add("game-celebrate");
      $("avatar-display").replaceChildren(avatar);
      $("progress").replaceChildren(LifeGameView.progress(model, config, lang));
      $("quests").replaceChildren(LifeGameView.quests(model, lang, Infinity, openItem));
      $("achievements").replaceChildren(LifeGameView.achievements(model, lang));
      $("history").replaceChildren(LifeGameView.history(model, lang, openItem));
    } catch (_) {
      if (token !== generation) return;
      for (const id of ["progress", "quests", "achievements", "history", "weekly", "skills", "goals", "rewards"]) $(id).textContent = labels.loadFailed;
    }
  }
  $("settings").onsubmit = event => {
    event.preventDefault();
    try {
      LifeGame.save({enabled: $("enabled").checked, scope: $("scope").value, person: $("person").value,
        task: Number($("task").value), habit: Number($("habit").value), level: Number($("level").value)});
      $("status").textContent = labels.saved;
      render();
    } catch (_) { $("status").textContent = labels.failed; }
  };
  $("refresh").onclick = () => render();
  window.addEventListener("storage", event => {
    if (event.key === null || event.key.startsWith(LifeGame.key) || event.key.startsWith(LifeGame.advancedPrefix)) {
      formFrom(LifeGame.read()); advancedForm(LifeGame.read()); render();
    }
  });
  LifeGame.ready().then(() => { formFrom(LifeGame.read()); render(); });
})();
