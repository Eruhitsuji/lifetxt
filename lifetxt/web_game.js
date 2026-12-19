(function () {
  "use strict";
  const $ = id => document.getElementById(id);
  const lang = document.documentElement.lang === "ja" ? "ja" : "en";
  const ja = lang === "ja", t = LifeGameView.words[lang];
  const labels = ja ? {
    title: "ゲーム", settings: "設定", enable: "ゲーム機能を有効にする", scope: "集計対象",
    unassigned: "担当者のない項目", person: "指定した担当者・所有者", all: "閲覧可能な全項目",
    personLabel: "担当者名", task: "タスク XP", habit: "習慣 XP", level: "レベルごとの XP",
    save: "保存", progress: "成長", achievements: "実績", refresh: "更新", desk: "Desk を開く",
    note: "設定はこのブラウザーに保存されます。配点を変えると過去の記録も再集計します。ID と完了日がある記録を対象とします。",
    quests: "今日のクエスト", questNote: "期限が今日以前のタスクと、今日の実施・休息が未記録の習慣を表示します。",
    focusNote: "既存の Desk の集中画面で時間設定、開始、一時停止、再開、休憩を操作できます。",
    focusLink: "集中画面を開く", saved: "保存しました。", failed: "設定を保存できませんでした。担当者名とブラウザーの保存設定を確認してください。",
    loadFailed: "記録を読み込めませんでした。更新してください。"
  } : {
    title: "Game", settings: "Settings", enable: "Enable game features", scope: "Scope",
    unassigned: "Unassigned records", person: "Selected person", all: "All visible records", personLabel: "Person name",
    task: "Task XP", habit: "Habit XP", level: "XP per level", save: "Save", progress: "Progress",
    achievements: "Achievements", refresh: "Refresh", desk: "Open Desk",
    note: "Settings are stored in this browser. Changing points recalculates past records. Records need an ID and completion date.",
    quests: "Today's quests", questNote: "Shows tasks due today or earlier and habits without a completion or rest record today.",
    focusNote: "Use the existing Desk focus screen to set lengths, start, pause, resume and take breaks.",
    focusLink: "Open focus screen", saved: "Saved.", failed: "Could not save settings. Check the person name and browser storage.",
    loadFailed: "Could not load records. Please refresh."
  };
  for (const [id, value] of Object.entries({title: labels.title, "settings-title": labels.settings,
    "enable-label": labels.enable, "scope-label": labels.scope, "person-label": labels.personLabel,
    "task-label": labels.task, "habit-label": labels.habit, "level-label": labels.level, save: labels.save,
    "settings-note": labels.note, "progress-title": labels.progress, "quests-title": labels.quests,
    "quest-note": labels.questNote, "achievements-title": labels.achievements, "history-title": t.history,
    "focus-title": t.focus, "focus-note": labels.focusNote, refresh: labels.refresh})) $(id).textContent = value;
  for (const option of $("scope").options) option.textContent = labels[option.value];
  const query = "?lang=" + lang;
  $("navigation").append(LifeGameView.link(labels.desk, "/desk" + query));
  $("focus-link").append(LifeGameView.link(labels.focusLink, "/desk" + query + "&preset=focus#focuswork-zone"));
  function formFrom(config) {
    $("enabled").checked = config.enabled;
    for (const key of ["scope", "person", "task", "habit", "level"]) $(key).value = config[key];
    $("person").disabled = config.scope !== "person";
  }
  $("scope").onchange = () => { $("person").disabled = $("scope").value !== "person"; };
  let generation = 0;
  async function render() {
    const token = ++generation, config = LifeGame.read();
    $("content").hidden = !config.enabled;
    if (!config.enabled) return;
    try {
      const responses = await Promise.all(["/api/items?type=T,H", "/api/config"]
        .map(path => fetch(path, {cache: "no-store"})));
      if (responses.some(response => !response.ok)) throw new Error("load");
      const [data, workspace] = await Promise.all(responses.map(response => response.json()));
      if (token !== generation) return;
      const model = LifeGame.project(data.items, config, workspace.today);
      $("progress").replaceChildren(LifeGameView.progress(model, config, lang));
      $("quests").replaceChildren(LifeGameView.quests(model, lang));
      $("achievements").replaceChildren(LifeGameView.achievements(model, lang));
      $("history").replaceChildren(LifeGameView.history(model, lang));
    } catch (_) {
      if (token !== generation) return;
      for (const id of ["progress", "quests", "achievements", "history"]) $(id).textContent = labels.loadFailed;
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
  $("refresh").onclick = render;
  window.addEventListener("storage", event => {
    if (event.key === LifeGame.key || event.key === null) { formFrom(LifeGame.read()); render(); }
  });
  formFrom(LifeGame.read()); render();
})();
