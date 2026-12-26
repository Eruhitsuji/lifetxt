(startDesk => {
  const desktop = window.lifetxtDesktopDesk;
  if (desktop) desktop.ready.then(startDesk, startDesk);
  else startDesk();
})(() => {
  "use strict";
  function storeDeskPreference(key, value) {
    localStorage.setItem(key, value);
    window.lifetxtDesktopDesk?.changed(key, value);
  }
  function removeDeskPreference(key) {
    localStorage.removeItem(key);
    window.lifetxtDesktopDesk?.changed(key, null);
  }
  const copy = {
    en: {layout: "Layout", layoutTitle: "Screen layout", layoutPreset: "Preset", layoutCustom: "Custom", presetNames: {standard: "Standard", clock: "Clock", tasks: "Tasks", calendar: "Calendar"}, blockNames: {clock: "Clock", status: "Status", next: "Next event", calendar: "Calendar", tasks: "Tasks", capture: "Quick add", habits: "Habits", messages: "Messages and notes", deadlines: "Upcoming deadlines", summary: "Summary"}, habitsTitle: "Habits", messagesTitle: "Messages and notes", deadlinesTitle: "Upcoming deadlines", summaryTitle: "Summary", habitDone: "Done today", habitOpen: "Not yet", habitCount: "{done} / {total} done", noHabits: "No habits.", messagesHeading: "Messages", notesHeading: "Recent notes", noMessages: "No messages or notes.", noDeadlines: "No deadlines in the next 14 days.", daysToday: "Today", daysLeft: "{n} d left", doneToday: "Done today", openTasks: "Open tasks", noProject: "No project", projectsHeading: "Projects", projectCounts: "{open} open · {overdue} overdue · {done} done today", layoutColumns: ["Left column", "Right column"], layoutUp: "Move up", layoutDown: "Move down", layoutRight: "Move to right column", layoutLeft: "Move to left column", layoutSwap: "Swap columns", layoutReset: "Reset to standard", layoutRatio: "Column width", ratioNames: {balanced: "Balanced", left: "Wider left", right: "Wider right"}, layoutFont: "Text size", fontNames: {s: "Small", m: "Medium", l: "Large"}, layoutShow: "Checked items are shown. Settings are saved in this browser.", layoutBlockFont: "Text size", fontXl: "Extra large", fontDefault: "Default", layoutAuto: "Reset sizes", splitColumns: "Column width (drag or arrow keys, double-click to reset)", splitBlock: "Height of {name} (drag or arrow keys, double-click for automatic)",
      fullscreenOn: "Full screen", fullscreenOff: "Exit full screen", fullscreenFailed: "Could not change full screen mode.", statusNow: "Status", statusNone: "No status", statusChange: "Change status", statusEdit: "Change", statusState: "Status state", statusCustomOption: "Custom…", statusClosed: "Status ended.", statusConflict: "The data changed. Close and reopen this form to review the current status.", statusEnd: "End current status", statusActivity: "Activity (optional)", statusCustom: "Custom status", statusSet: "Set", statusForce: "Restart even if this status is already current", statusSame: "This status is already current; its start and title were kept.", statusRequired: "Enter a custom status.", since: "since {at} · {span}", spanMin: "{m} min", spanHour: "{h} h {m} min",
      refresh: "Refresh", refreshLabel: "Auto-refresh", refreshOff: "Auto-refresh off", refresh15: "Every 15 seconds", refresh30: "Every 30 seconds", refresh60: "Every minute", refresh300: "Every 5 minutes", refreshed: "Screen refreshed.", refreshFailed: "Could not refresh the screen. Try Refresh again.",
      stateNames: ["Available", "Busy", "Focus", "Meeting", "Away", "Offline", "Commuting", "Working", "Sleeping"],
      skip: "Skip to tasks", title: "Desk", reasonToday: "due today", reasonOverdue: "{n} overdue (days)", top: "Top", calendar: "Calendar", planner: "Planner", tasks: "Tasks", captureLabel: "Quick add", capturePlaceholder: "Quick add: title @project !high ^tomorrow", add: "Add", preview: "Preview", confirmCapture: "Confirm capture", editBtn: "Edit", detailsLabel: "Details (key:value per line)", themeAuto: "Theme: auto", themeDark: "Theme: dark", themeLight: "Theme: light", reviewFirst: "Review the mapped fields, then confirm.",
      overdue: "Overdue", dueToday: "Due today", next: "Next actions", allDay: "All day", noEvents: "No events today.", noTasks: "Nothing to do right now.", start: "Start", stop: "Stop",
      markDone: "Mark as done", doneAt: "Completion date and time", completeNow: "Complete now", completeAt: "Complete at selected time", etaMin: "in {n} min", etaHour: "in {h} h {m} min", noNext: "No more events today", loading: "Loading…", loadFailed: "Could not load.", saving: "Saving and refreshing…", busy: "Still saving or refreshing the previous change. Wait, then try again.", staleView: "The screen could not be refreshed; reload the page.", source_resolution_required: "The write file must be one of the files being read. Fix the server configuration and restart the server.", source_membership_changed: "The files being read do not match the configuration. Restart the server with the current configuration.", manifest_unavailable: "The files being read do not match the configuration. Restart the server with the current configuration.", source_unavailable: "A source file cannot be read. Check the files, then preview again.", contextUnavailable: "Could not review the workspace. Check the sources and preview again.",
      captured: "Added.", saved: "Updated.", readonly: "Read-only: changes are disabled.", error: "Could not load: ", conflict: "Data changed, so this was not saved. Check the latest content and try again.", noRevision: "Could not obtain a write revision. Reload and try again.", requestFailed: "Request failed", due: "due {d}",
      modeDay: "Today", modeWeek: "7 days", modeMonth: "Month", save: "Save", evTitle: "Title", evDate: "Date", evStart: "Start", evEnd: "End", badRange: "End must be after start.", requiredFields: "Enter a title, date, and time.", requiredTitle: "Enter a title.", requiredDate: "Choose a date.", dueDate: "Due date", changeDue: "Change due", openInPlanner: "Open in Planner", details: "Details", close: "Close", type: "Type", statusLabel: "Status", when: "When", openDetails: "Show details: "},
    ja: {layout: "画面構成", layoutTitle: "画面構成", layoutPreset: "プリセット", layoutCustom: "カスタム", presetNames: {standard: "標準", clock: "時計中心", tasks: "タスク中心", calendar: "カレンダー中心"}, blockNames: {clock: "時計", status: "状態", next: "次の予定", calendar: "カレンダー", tasks: "タスク", capture: "クイック追加", habits: "習慣", messages: "メッセージ・メモ", deadlines: "今後の締切", summary: "集計"}, habitsTitle: "習慣", messagesTitle: "メッセージ・メモ", deadlinesTitle: "今後の締切", summaryTitle: "集計", habitDone: "今日は完了", habitOpen: "未完了", habitCount: "{done} / {total} 完了", noHabits: "習慣はありません。", messagesHeading: "メッセージ", notesHeading: "最近のメモ", noMessages: "メッセージやメモはありません。", noDeadlines: "14日以内の締切はありません。", daysToday: "今日", daysLeft: "あと{n}日", doneToday: "今日の完了", openTasks: "未完了タスク", noProject: "プロジェクトなし", projectsHeading: "プロジェクト", projectCounts: "未完了 {open} · 期限超過 {overdue} · 今日完了 {done}", layoutColumns: ["左の列", "右の列"], layoutUp: "上へ", layoutDown: "下へ", layoutRight: "右の列へ", layoutLeft: "左の列へ", layoutSwap: "左右を入れ替える", layoutReset: "標準に戻す", layoutRatio: "列の幅", ratioNames: {balanced: "均等", left: "左を広く", right: "右を広く"}, layoutFont: "文字サイズ", fontNames: {s: "小", m: "中", l: "大"}, layoutShow: "チェックした項目を表示します。設定はこのブラウザに保存されます。", layoutBlockFont: "文字サイズ", fontXl: "特大", fontDefault: "全体と同じ", layoutAuto: "大きさを戻す", splitColumns: "列の幅（ドラッグまたは矢印キー、ダブルクリックで戻す）", splitBlock: "{name}の高さ（ドラッグまたは矢印キー、ダブルクリックで自動）",
      fullscreenOn: "全画面", fullscreenOff: "全画面を終了", fullscreenFailed: "全画面表示を切り替えられませんでした。", statusNow: "状態", statusNone: "現在設定なし", statusChange: "状態を変更", statusEdit: "変更", statusState: "状態を選択", statusCustomOption: "カスタム…", statusClosed: "状態を終了しました。", statusConflict: "データが更新されました。フォームを閉じて開き直し、現在の状態を確認してください。", statusEnd: "現在の状態を終了", statusActivity: "活動名（任意）", statusCustom: "カスタム状態", statusSet: "設定", statusForce: "同じ状態でも再開始する", statusSame: "すでに同じ状態です。開始時刻とタイトルは維持しました。", statusRequired: "カスタム状態を入力してください。", since: "{at} から · {span}", spanMin: "{m}分", spanHour: "{h}時間{m}分",
      refresh: "更新", refreshLabel: "自動更新", refreshOff: "自動更新オフ", refresh15: "15秒ごと", refresh30: "30秒ごと", refresh60: "1分ごと", refresh300: "5分ごと", refreshed: "画面を更新しました。", refreshFailed: "画面を更新できませんでした。もう一度お試しください。",
      stateNames: ["対応可能", "取り込み中", "集中", "会議中", "離席中", "オフライン", "移動中", "作業中", "睡眠中"],
      skip: "タスクへ移動", title: "Desk", reasonToday: "今日が期限", reasonOverdue: "{n}日超過", top: "トップ", calendar: "カレンダー", planner: "Planner", tasks: "タスク", captureLabel: "クイック追加", capturePlaceholder: "クイック追加: タイトル @project !高 ^明日", add: "追加", preview: "プレビュー", confirmCapture: "追加を確定", editBtn: "編集", detailsLabel: "詳細 (1行に key:value)", themeAuto: "テーマ: 自動", themeDark: "テーマ: ダーク", themeLight: "テーマ: ライト", reviewFirst: "変換結果を確認して確定してください。",
      overdue: "期限超過", dueToday: "今日", next: "次の一手", allDay: "終日", noEvents: "今日の予定はありません。", noTasks: "今やることはありません。", start: "開始", stop: "停止",
      markDone: "完了にする", doneAt: "完了日時", completeNow: "今すぐ完了", completeAt: "指定した日時で完了", etaMin: "あと {n}分", etaHour: "あと {h}時間{m}分", noNext: "今日の予定はもうありません", loading: "読み込み中…", loadFailed: "読み込めませんでした。", saving: "保存して最新の内容を読み込み中…", busy: "前の変更を保存・反映中です。完了してからもう一度操作してください。", staleView: "画面を更新できませんでした。ページを再読み込みしてください。", source_resolution_required: "書き込み先が読み込み対象のファイルに含まれていません。サーバーの設定を直して再起動してください。", source_membership_changed: "読み込み中のファイル構成が設定と一致しません。現在の設定でサーバーを再起動してください。", manifest_unavailable: "読み込み中のファイル構成が設定と一致しません。現在の設定でサーバーを再起動してください。", source_unavailable: "参照元のファイルを読み取れません。ファイルを確認して、再度プレビューしてください。", contextUnavailable: "ワークスペースを確認できません。参照元を確認して、再度プレビューしてください。",
      captured: "追加しました。", saved: "更新しました。", readonly: "読み取り専用のため変更できません。", error: "読み込めませんでした: ", conflict: "データが更新されていたため保存しませんでした。最新の内容を確認して、もう一度操作してください。", noRevision: "更新用リビジョンを取得できません。再読み込みしてください。", requestFailed: "リクエストに失敗しました", due: "期限 {d}",
      modeDay: "今日", modeWeek: "7日間", modeMonth: "月", save: "保存", evTitle: "タイトル", evDate: "日付", evStart: "開始", evEnd: "終了", badRange: "終了は開始より後にしてください。", requiredFields: "タイトル、日付、時刻を入力してください。", requiredTitle: "タイトルを入力してください。", requiredDate: "日付を選択してください。", dueDate: "期限日", changeDue: "期限を変更", openInPlanner: "Plannerで開く", details: "詳細", close: "閉じる", type: "種類", statusLabel: "状態", when: "日時", openDetails: "詳細を表示: "}
  };
  const $ = id => document.getElementById(id);
  const params = new URLSearchParams(location.search);
  // Low-power / e-paper profile (#2236): ?profile=eink|standard, a saved choice,
  // or a monochrome / slow-refresh display. Presentation and timers only.
  const einkProfile = (() => {
    let saved = null;
    try { saved = localStorage.getItem("desk-profile"); } catch (_) {}
    const display = params.get("display");
    const asked = params.get("profile") || (display === "eink-small" ? "eink" : null) || saved;
    let on = asked === "eink";
    if (!asked) {
      try { on = matchMedia("(monochrome)").matches || matchMedia("(update: slow)").matches; } catch (_) {}
    }
    if (!params.get("display") && (params.get("profile") === "eink" || params.get("profile") === "standard")) {
      try { localStorage.setItem("desk-profile", params.get("profile")); } catch (_) {}
    }
    document.documentElement.dataset.profile = on ? "eink" : "standard";
    return on;
  })();
  const lang = document.documentElement.lang === "ja" ? "ja" : "en";
  const t = copy[lang];
  const widgetCopy = {
    en: {
      savedSearchTitle: "Saved search", savedSearchAdd: "Save as widget", savedSearchName: "Widget name",
      savedSearchRemove: "Remove widget", savedSearchFull: "Three search widgets are already saved. Remove one to add another.",
      savedSearchStoreFailed: "This browser could not save the search.",
      jumpToWidget: "Jump to widget", visualLayout: "Visual layout", listLayout: "List layout", layoutHeight: "Height (px)", layoutDensity: "Density", widgetView: "View", viewList: "List", viewCards: "Cards", viewBoard: "Board", boardTodo: "Not started", boardDoing: "In progress", boardDone: "Done", boardOther: "Other", boardMoved: "Moved {title} to {column}.",
      densityStandard: "Standard (adaptive)", densityFull: "Always show controls", densityCompact: "Compact", densitySummary: "Small tile summary", presetTriage: "Triage", presetNotes: "Notes and search",
      eventOngoing: "In progress", eventContinues: "Continues", eventUntil: "Until {time}", eventNextDay: "Continues after today",
      searchTitle: "Item search", searchText: "Keyword", searchTag: "Tag", searchProject: "Project",
      searchRun: "Search", searchAll: "All", searchPrompt: "Enter a keyword or choose a filter.",
      searchEmpty: "No matching items.", searchLimit: "Showing the first 50 matches. Narrow the search to see more.",
      kinds: ["Task", "Event", "Deadline", "Reminder", "Habit", "Ordinary note", "All notes (N)", "Status", "Message", "Journal"],
      attentionTitle: "Needs attention", attentionFilters: "Attention filters", unread: "Unconfirmed messages",
      unfiled: "Unsorted items", unsortedReason: "No project, due date, or assignee", acknowledge: "Mark confirmed",
      attentionEmpty: "Nothing needs attention in the selected categories.", updated: "Last updated {time}",
      scratchTitle: "Notepad", scratchBody: "Note", scratchSave: "Save as note",
      draftUnavailable: "This browser could not store the draft.",
      columnCount: "Columns", columnNumber: "Column {n}", workday: "Workday", overview: "Overview",
      savedLayouts: "Saved layouts", layoutName: "Layout name", saveLayout: "Save layout",
      removeLayout: "Remove saved layout", layoutSaved: "Layout saved in this browser.",
      layoutRemoved: "Saved layout removed.", layoutStoreFailed: "This browser could not store the layout.",
      layoutStoreFull: "You can save up to 20 layouts.", layoutNameRequired: "Enter a layout name.",
    },
    ja: {
      savedSearchTitle: "保存した検索", savedSearchAdd: "ウィジェットとして保存", savedSearchName: "ウィジェット名",
      savedSearchRemove: "ウィジェットを削除", savedSearchFull: "検索ウィジェットが3件あります。追加するには1件削除してください。",
      savedSearchStoreFailed: "このブラウザーに検索を保存できませんでした。",
      jumpToWidget: "ウィジェットへ移動", visualLayout: "画面を見ながら設定", listLayout: "一覧で設定", layoutHeight: "高さ (px)", layoutDensity: "表示密度", widgetView: "表示形式", viewList: "リスト", viewCards: "カード", viewBoard: "ボード", boardTodo: "未着手", boardDoing: "進行中", boardDone: "完了", boardOther: "その他", boardMoved: "{title}を{column}へ移動しました。",
      densityStandard: "標準（自動調整）", densityFull: "常に操作欄を表示", densityCompact: "コンパクト", densitySummary: "小さな枠向けの要約", presetTriage: "要対応の整理", presetNotes: "メモと検索",
      eventOngoing: "進行中", eventContinues: "継続", eventUntil: "{time} まで", eventNextDay: "翌日以降も継続",
      searchTitle: "アイテム検索", searchText: "キーワード", searchTag: "タグ", searchProject: "プロジェクト",
      searchRun: "検索", searchAll: "すべて", searchPrompt: "キーワードまたは絞り込み条件を指定してください。",
      searchEmpty: "一致するアイテムがありません。", searchLimit: "最初の50件を表示しています。条件を絞り込んでください。",
      kinds: ["タスク", "予定", "締切", "リマインダー", "習慣", "通常ノート", "すべてのノート (N)", "状態", "メッセージ", "日誌"],
      attentionTitle: "要対応", attentionFilters: "要対応の表示条件", unread: "未確認メッセージ",
      unfiled: "未整理アイテム", unsortedReason: "プロジェクト・期限・担当者なし", acknowledge: "確認済みにする",
      attentionEmpty: "選択した条件で対応が必要なアイテムはありません。", updated: "最終更新 {time}",
      scratchTitle: "メモ帳", scratchBody: "本文", scratchSave: "ノートとして保存",
      draftUnavailable: "このブラウザーに下書きを保存できませんでした。",
      columnCount: "列数", columnNumber: "{n}列目", workday: "今日の仕事", overview: "一覧表示",
      savedLayouts: "保存済みレイアウト", layoutName: "レイアウト名", saveLayout: "レイアウトを保存",
      removeLayout: "保存済みレイアウトを削除", layoutSaved: "このブラウザーにレイアウトを保存しました。",
      layoutRemoved: "保存済みレイアウトを削除しました。", layoutStoreFailed: "このブラウザーにレイアウトを保存できませんでした。",
      layoutStoreFull: "保存できるレイアウトは20件までです。", layoutNameRequired: "レイアウト名を入力してください。",
    }
  }[lang];
  Object.assign(t, widgetCopy);
  Object.assign(t, lang === "ja" ? {
    dateLinks: "日付の連動", searchFilters: "絞り込み", noPinned: "ピン留めした項目はありません。",
    noRecent: "最近開いた項目はありません。", matchCount: "{n}件", dayEventCount: "{n}件の予定"
  } : {
    dateLinks: "Linked widgets", searchFilters: "Filters", noPinned: "No pinned items.",
    noRecent: "No recently opened items.", matchCount: "{n} results", dayEventCount: "{n} events"
  });
  Object.assign(t, lang === "ja" ? {
    deskSettings: "設定", clockSettings: "時計", appearance: "外観", automatic: "自動", dark: "ダーク", light: "ライト",
    leftPercent: "左の列の幅 (%)", rightPercent: "右 {n}%",
    editWidget: "{title}の設定", removeWidget: "{title}を非表示", clockInProfile: "時計・テーマ・表示モードも名前付きレイアウトに保存します。",
    settingsLocal: "共有URLには配置・サイズのみを含めます。時計・外観・通知の設定はこのブラウザーに保存します。"
  } : {
    deskSettings: "Settings", clockSettings: "Clock", appearance: "Appearance", automatic: "Auto", dark: "Dark", light: "Light",
    leftPercent: "Left column width (%)", rightPercent: "Right {n}%",
    editWidget: "Edit {title}", removeWidget: "Hide {title}", clockInProfile: "Named layouts also save clock, theme and display mode settings.",
    settingsLocal: "Layout URLs carry placement and sizing. Clock, appearance, and alert settings stay in this browser."
  });
  Object.assign(t, lang === "ja" ? {
    elapsedWidget: "タイマーとストップウォッチ", countdownTimer: "タイマー", stopwatch: "ストップウォッチ",
    minutesLabel: "分", secondsLabel: "秒", resetTimer: "リセット", timerEnded: "設定時間に達しました。",
    timerDurationError: "1秒から23時間59分59秒の範囲で設定してください。",
    pomoSettings: "ポモドーロの時間設定", pomoSettingsButton: "時間設定", pomoStoreFailed: "このブラウザーに時間設定を保存できませんでした。",
    shortBreak: "短い休憩", longBreak: "長い休憩", periodMinutes: "{name}（分）",
    pomoStart: "{name}を開始（{minutes}分）", pomoMinutes: "{minutes}分", pomoRunning: "計測中", pomoPaused: "一時停止中", pomoStopped: "停止しました"
  } : {
    elapsedWidget: "Timer and stopwatch", countdownTimer: "Timer", stopwatch: "Stopwatch",
    minutesLabel: "Minutes", secondsLabel: "Seconds", resetTimer: "Reset", timerEnded: "Time is up.",
    timerDurationError: "Set a duration from 1 second to 23 hours, 59 minutes, 59 seconds.",
    pomoSettings: "Pomodoro lengths", pomoSettingsButton: "Lengths", pomoStoreFailed: "Could not save the lengths in this browser.",
    shortBreak: "Short break", longBreak: "Long break", periodMinutes: "{name} (minutes)",
    pomoStart: "Start {name} ({minutes} min)", pomoMinutes: "{minutes} min", pomoRunning: "Running", pomoPaused: "Paused", pomoStopped: "Stopped"
  });
  Object.assign(t, lang === "ja" ? {
    copyWidget: "同じウィジェットを追加", openWidget: "ウィジェットを操作", timerSound: "終了音",
    layoutLive: "表示プレビュー"
  } : {
    copyWidget: "Add another copy", openWidget: "Open widget controls", timerSound: "Completion sound",
    layoutLive: "Display preview"
  });
  Object.assign(t, lang === "ja" ? {
    widgetColumn: "配置する列", widgetSize: "ウィジェットのサイズ", widgetAuto: "自動", widgetFill: "下まで広げる",
    widgetInspector: "ウィジェット設定", selectWidget: "プレビューでウィジェットを選択してください。",
    editorHint: "カードのつまみをドラッグして移動し、右下のハンドルでサイズを変更できます。",
    resizeWidget: "{title}のサイズ変更（ドラッグまたは矢印キー）", dropAtEnd: "{column}の末尾"
  } : {
    widgetColumn: "Column", widgetSize: "Widget size", widgetAuto: "Automatic", widgetFill: "Fill remaining space",
    widgetInspector: "Widget settings", selectWidget: "Select a widget in the preview.",
    editorHint: "Drag a tile by its grip to move it. Drag the bottom-right handle to resize.",
    resizeWidget: "Resize {title} (drag or use the arrow keys)", dropAtEnd: "End of {column}"
  });
  Object.assign(t, lang === "ja" ? {
    inboxTitle: "受信箱", reviewTitle: "振り返り", inboxPending: "未処理 {n} 件", inboxDeferred: "保留 {n} 件",
    inboxEmpty: "未処理の項目はありません。", openInbox: "Todayの受信箱を開く", openReview: "振り返りを開く",
    reviewPeriod: "集計期間", reviewWeek: "今週", reviewMonth: "今月", reviewCompleted: "完了したタスク",
    reviewOpen: "未完了のタスク", reviewJournals: "日誌", reviewNoCompletions: "期間内に完了したタスクはありません。"
  } : {
    inboxTitle: "Inbox", reviewTitle: "Review", inboxPending: "{n} pending", inboxDeferred: "{n} deferred",
    inboxEmpty: "There are no pending items.", openInbox: "Open inbox in Today", openReview: "Open review",
    reviewPeriod: "Review period", reviewWeek: "This week", reviewMonth: "This month", reviewCompleted: "Completed tasks",
    reviewOpen: "Open tasks", reviewJournals: "Journal entries", reviewNoCompletions: "No tasks were completed in this period."
  });
  Object.assign(t, lang === "ja" ? {
    statsTitle: "統計", openStatistics: "統計を開く", statsTotal: "全アイテム", statsByType: "種類別",
    statsByStatus: "状態別", statsEmpty: "集計対象がありません。", statsStatuses: ["未着手", "進行中", "完了", "中止", "保留", "未定", "ノート"]
  } : {
    statsTitle: "Statistics", openStatistics: "Open statistics", statsTotal: "Total items", statsByType: "By type",
    statsByStatus: "By status", statsEmpty: "No items to count.", statsStatuses: ["Open", "In progress", "Done", "Cancelled", "Deferred", "Tentative", "Note"]
  });
  Object.assign(t, lang === "ja" ? {
    taskView: "タスクの並べ方", taskTree: "親子でまとめる",
    calendarView: "一日の表示", weekGrid: "週の時間グリッド", calendarList: "一覧", dayClock: "24時間時計",
    dayTimeline: "タイムライン", planned: "予定", recorded: "活動実績（自分）",
    noRecorded: "この日の活動記録はありません。", noRecordedEnd: "終了時刻の記録なし",
  } : {
    taskView: "Task order", taskTree: "Group parent and child tasks",
    calendarView: "Day view", weekGrid: "Week time grid", calendarList: "List", dayClock: "24-hour clock",
    dayTimeline: "Timeline", planned: "Scheduled", recorded: "Recorded activity (self)",
    noRecorded: "No activity records for this day.", noRecordedEnd: "No end time recorded",
  });
  Object.assign(t, lang === "ja" ? {
    summaryView: "集計の表示", summaryList: "一覧", dailyRings: "日次進捗（リング）",
    dailyBars: "日次進捗（バー）", dailyNumbers: "日次進捗（数値）", projectProgress: "プロジェクト進捗",
    dueTaskProgress: "今日が期限のタスク", habitProgress: "今日の習慣",
    progressCount: "{done} / {total} 完了", noProgressTargets: "対象なし",
    habitBreakdown: "通常 {done}・最小版 {minimum}・休息 {rest}・未記録 {missing}",
    projectBreakdown: "未完了 {open} · 期限超過 {overdue}",
    projectNextAction: "次: {title}", projectNearestDue: "直近の期限: {date}",
    projectProgressNote: "完了したタスクの割合を表示します。",
  } : {
    summaryView: "Summary view", summaryList: "List", dailyRings: "Daily progress (rings)",
    dailyBars: "Daily progress (bars)", dailyNumbers: "Daily progress (numbers)", projectProgress: "Project progress",
    dueTaskProgress: "Tasks due today", habitProgress: "Habits today",
    progressCount: "{done} / {total} completed", noProgressTargets: "No targets",
    habitBreakdown: "{done} full · {minimum} minimum · {rest} rest · {missing} unrecorded",
    projectBreakdown: "{open} open · {overdue} overdue",
    projectNextAction: "Next: {title}", projectNearestDue: "Nearest deadline: {date}",
    projectProgressNote: "Shows the share of task records marked completed.",
  });
  Object.assign(t, lang === "ja" ? {
    habitHeatmap: "習慣ヒートマップ", habitHistoryRange: "習慣の表示期間", habitWeeksLabel: "{n}週",
    habitHistoryPick: "履歴を見る習慣", habitHistoryNone: "非表示",
    habitDayLabels: {done: "通常完了", minimum: "最小版", rest: "休息", missing: "未記録"},
  } : {
    habitHeatmap: "Habit heatmap", habitHistoryRange: "Habit history range", habitWeeksLabel: "{n} weeks",
    habitHistoryPick: "Habit history", habitHistoryNone: "Hidden",
    habitDayLabels: {done: "Completed", minimum: "Minimum", rest: "Rest", missing: "Unrecorded"},
  });
  Object.assign(t, lang === "ja" ? {
    moodTrend: "気分の推移", moodRange: "気分の表示期間", moodEmpty: "この期間の気分記録はありません。",
    moodScale: "ワークスペース全体の日別平均（1〜4）。未記録の日は空白です。",
    moodDates: "記録のある日を開く", moodRecordedDays: "{n}期間分の記録",
    focusSessionTitle: "集中", moodQuick: "今日の気分を記録", moodEntryTitle: "気分", energyLabel: "エネルギー",
    moodLegend: "実線=気分（1〜4）、点線=エネルギー（低/中/高）", moodUnit: "気分の集計単位",
    moodUnits: {day: "日", week: "週", month: "月"},
    moodValues: {great: "とても良い", good: "良い", ok: "普通", bad: "悪い"},
  } : {
    moodTrend: "Mood trend", moodRange: "Mood date range", moodEmpty: "No mood entries in this period.",
    moodScale: "Daily workspace averages (1–4). Gaps show days without a mood entry.",
    moodDates: "Open recorded periods", moodRecordedDays: "{n} recorded periods",
    focusSessionTitle: "Focus", moodQuick: "Record today's mood", moodEntryTitle: "Mood", energyLabel: "Energy",
    moodLegend: "Solid line: mood (1–4). Dotted line: energy (low/medium/high).", moodUnit: "Mood grouping",
    moodUnits: {day: "Day", week: "Week", month: "Month"},
    moodValues: {great: "Great", good: "Good", ok: "OK", bad: "Bad"},
  });
  Object.assign(t.blockNames, {inbox: t.inboxTitle, review: t.reviewTitle, statistics: t.statsTitle});
  Object.assign(t, lang === "ja" ? {
    placement: "配置方式", stacked: "列に沿って配置", freePlacement: "自由配置",
    freeHint: "空いている場所へドラッグできます。重なる場合は下に移動します。",
    freeNarrow: "この画面幅では列に沿って表示します。",
    freeLeft: "横位置（1〜12）", freeTop: "上からの位置 (px)", freeWidth: "幅（1〜12）"
  } : {
    placement: "Placement", stacked: "Stack in columns", freePlacement: "Free placement",
    freeHint: "Drag tiles into open space. A tile moves down if it would overlap.",
    freeNarrow: "Widgets follow the column order at this screen width.",
    freeLeft: "Horizontal position (1–12)", freeTop: "Distance from top (px)", freeWidth: "Width (1–12)"
  });
  Object.assign(t, lang === "ja" ? {
    tileOpenCapture: "入力して追加", tileNoDraft: "下書きなし", tileOpenSearch: "検索する"
  } : {
    tileOpenCapture: "Open quick add", tileNoDraft: "No draft", tileOpenSearch: "Open item search"
  });
  Object.assign(t, lang === "ja" ? {
    displayMode: "表示モード", modeAuto: "自動", modeDesktop: "PC", modeMobile: "スマホ",
    currentDisplayMode: "現在の表示: {mode}", widgetsPanel: "ウィジェット",
    noMatchingWidgets: "一致するウィジェットはありません。",
    collapseWidget: "{title}を折りたたむ", foldedWidgets: "折りたたむウィジェット", moveToWidget: "移動", goToWidget: "{title}へ移動", expandFolded: "{title}を展開", noVisibleWidgets: "表示中のウィジェットはありません。"
  } : {
    displayMode: "Display mode", modeAuto: "Automatic", modeDesktop: "Desktop", modeMobile: "Mobile",
    currentDisplayMode: "Current display: {mode}", widgetsPanel: "Widgets",
    noMatchingWidgets: "No matching widgets.",
    collapseWidget: "Collapse {title}", foldedWidgets: "Widgets to collapse", moveToWidget: "Go to", goToWidget: "Go to {title}", expandFolded: "Expand {title}", noVisibleWidgets: "No visible widgets."
  });
  Object.assign(t, lang === "ja" ? {
    gridLabel: "プレビューのガイド", gridVertical: "縦線", gridHorizontal: "横線",
    stackPosition: "列の上下固定", stackTop: "上に固定", stackMiddle: "通常（中央）", stackBottom: "下に固定",
    collapseToFit: "高さ不足時に自動で折りたたむ", collapsedToFit: "高さ不足のため折りたたみ中",
    alwaysFold: "常に折りたたむ",
    heightGrowth: "自動高さの伸び方", defaultGrowth: "ウィジェットの既定", growToFill: "空き領域まで伸ばす", keepAutoHeight: "伸ばさない",
    summaryRows: "要約の最大行数", resetWidgetHeight: "高さの指定を解除",
    decreaseWidgetHeight: "高さを8 px減らす", increaseWidgetHeight: "高さを8 px増やす",
    autoHeight: "高さの自動調整", heightFitsWindow: "画面に合わせる", heightStaysFixed: "高さを維持する",
    layoutOptions: "列・文字サイズ・高さ", layoutProfiles: "保存・共有", jumpToPreview: "プレビューへ", widgetQuery: "ウィジェット名で絞り込む", widgetDestination: "追加先",
    unusedWidgets: "未表示のウィジェット", duplicateWidgets: "表示中のウィジェットを複製", noWidgetChoices: "該当するウィジェットはありません。"
  } : {
    gridLabel: "Preview guides", gridVertical: "Vertical", gridHorizontal: "Horizontal",
    stackPosition: "Pin within column", stackTop: "Pin to top", stackMiddle: "In the scrolling stack", stackBottom: "Pin to bottom",
    collapseToFit: "Collapse when space is limited", collapsedToFit: "Collapsed to fit the column",
    alwaysFold: "Always collapse",
    heightGrowth: "Automatic height growth", defaultGrowth: "Widget default", growToFill: "Fill available space", keepAutoHeight: "Keep default height",
    summaryRows: "Maximum summary lines", resetWidgetHeight: "Reset custom height",
    decreaseWidgetHeight: "Decrease height by 8 px", increaseWidgetHeight: "Increase height by 8 px",
    autoHeight: "Automatic height adjustment", heightFitsWindow: "Fit to window", heightStaysFixed: "Keep heights",
    layoutOptions: "Columns, text and height", layoutProfiles: "Save and share", jumpToPreview: "Back to preview", widgetQuery: "Filter by widget name", widgetDestination: "Add to",
    unusedWidgets: "Available widgets", duplicateWidgets: "Duplicate a visible widget", noWidgetChoices: "No matching widgets."
  });
  Object.assign(t, lang === "ja" ? {
    layoutUndo: "配置を元に戻す", layoutReplaced: "配置を切り替えました。直前の配置に戻せます。",
    editingWidget: "編集中：{title}", previewMode: "プレビュー", listMode: "一覧", layoutView: "編集表示",
    editClockDisplay: "時計の表示設定…", detachWidget: "このウィジェットを外す",
    clearSizing: "幅・高さの指定を解除", removeSavedConfirm: "保存済みレイアウト「{name}」を削除しますか？",
    choosePlacement: "ここに追加／ドロップ", moreDesk: "その他", editKeys: "矢印キーでカード間を移動し、Shift＋矢印キーでサイズを変更できます。"
  } : {
    layoutUndo: "Undo layout change", layoutReplaced: "Layout changed. You can restore the previous layout.",
    editingWidget: "Editing {title}", previewMode: "Preview", listMode: "List", layoutView: "Editor view",
    editClockDisplay: "Clock display settings…", detachWidget: "Remove this widget",
    clearSizing: "Clear width and height overrides", removeSavedConfirm: "Delete saved layout “{name}”?",
    choosePlacement: "Add or drop here", moreDesk: "More", editKeys: "Use arrows to move between cards and Shift + arrows to resize."
  });
  t.blockNames.timer = t.elapsedWidget;
  const dailyCopy = {
    en: {
      scopeLabel: "Display scope", scopeAll: "All items", scopeAreas: "Areas", scopeViews: "Saved views",
      scopeUnassigned: "Unassigned", scopeMissing: "The saved display scope no longer exists. Showing all items.",
      scopeNote: "Showing {name}. Quick add still writes to the same file; search, bookmarks and focus are not narrowed.",
      habitDoneAction: "Done", habitMinimumAction: "Minimum", habitRestAction: "Rest", habitUndoRest: "Undo rest",
      habitUndoDone: "Undo done", habitRest: "Resting", habitMinimum: "Minimum done",
      habitCue: "Cue: {text}", habitSmall: "Minimum: {text}",
      undo: "Undo", undoOffer: "Saved: {title}", undone: "Change undone.",
      undoStale: "Not undone: the data was updated afterwards.",
      alerts: "Alerts", alertsTitle: "Time alerts", alertEvents: "Before an event starts",
      alertChannels: "Delivery by type", alertQuiet: "Quiet hours", alertQuietStart: "Start", alertQuietEnd: "End",
      alertInvalid: "Enter up to 8 minute values from 0 to 1440, separated by commas.", alertInvalidTime: "Choose two different valid times.",
      alertLead: "Minutes before (comma-separated, 0 = start)", alertAtStart: "At start", alertMinutes: "{n} minutes before",
      alertPomodoro: "When a focus or break period ends", alertReminders: "Message reminders (notify_at)",
      alertSound: "Play a sound", alertSystem: "Show browser notifications", alertTest: "Test alert",
      alertDenied: "The browser did not allow notifications.",
      alertUnavailable: "Message reminders are not available on this server.",
      alertNote: "Settings stay in this browser. Alerts work only while Desk is open.",
      alertDismiss: "Dismiss", alertKinds: {event: "Event", pomodoro: "Pomodoro", reminder: "Reminder", test: "Test"},
      focusEnded: "Focus period ended", breakEnded: "Break ended"
    },
    ja: {
      scopeLabel: "表示範囲", scopeAll: "すべて", scopeAreas: "Area", scopeViews: "保存ビュー",
      scopeUnassigned: "未分類", scopeMissing: "保存した表示範囲がなくなったため、すべてを表示します。",
      scopeNote: "表示範囲: {name}。クイック追加の書き込み先は変わりません。検索、ピン留め、集中作業は絞り込みません。",
      habitDoneAction: "完了", habitMinimumAction: "最小版", habitRestAction: "休む", habitUndoRest: "休みを取消",
      habitUndoDone: "完了を取消", habitRest: "休み", habitMinimum: "最小版で完了",
      habitCue: "きっかけ: {text}", habitSmall: "最小版: {text}",
      undo: "元に戻す", undoOffer: "保存しました: {title}", undone: "元に戻しました。",
      undoStale: "他の更新があったため戻しませんでした。",
      alerts: "通知", alertsTitle: "時間の通知", alertEvents: "予定の開始前",
      alertChannels: "種類別の通知方法", alertQuiet: "おやすみ時間帯", alertQuietStart: "開始", alertQuietEnd: "終了",
      alertInvalid: "0〜1440 の分数を最大8個、カンマ区切りで入力してください。", alertInvalidTime: "異なる有効な時刻を指定してください。",
      alertLead: "事前通知の分数（カンマ区切り、0 は開始時）", alertAtStart: "開始時刻", alertMinutes: "{n}分前",
      alertPomodoro: "集中・休憩の終了", alertReminders: "メッセージのリマインダー（notify_at）",
      alertSound: "音を鳴らす", alertSystem: "ブラウザ通知を表示", alertTest: "通知を試す",
      alertDenied: "ブラウザで通知が許可されませんでした。",
      alertUnavailable: "このサーバーではメッセージのリマインダーを利用できません。",
      alertNote: "設定はこのブラウザに保存します。通知はDeskを開いている間だけ動きます。",
      alertDismiss: "閉じる", alertKinds: {event: "予定", pomodoro: "ポモドーロ", reminder: "リマインダー", test: "テスト"},
      focusEnded: "集中時間が終了しました", breakEnded: "休憩が終了しました"
    }
  };
  Object.assign(t, dailyCopy[lang]);
  Object.assign(t.presetNames, {triage: t.presetTriage, notes: t.presetNotes});
  Object.assign(t.blockNames, {search: t.searchTitle, attention: t.attentionTitle, scratch: t.scratchTitle});
  Object.assign(t.presetNames, {workday: t.workday, overview: t.overview});
  Object.assign(t, lang === "ja" ? {
    layoutTooLarge: "この構成は共有URLに収まりません。JSONを書き出してください。",
    layoutExport: "JSONを書き出す", layoutImport: "JSONを読み込む", layoutApply: "読み込んだ構成を適用",
    layoutInvalidFile: "DeskのレイアウトJSONを読み込めませんでした。",
    layoutImportReady: "{cols}列、表示ウィジェット{widgets}件",
    designImportProfiles: "起動時構成以外の保存レイアウト {n}件",
    desktopDefault: "PC起動時のレイアウト", mobileDefault: "スマホ起動時のレイアウト", layoutLast: "直前の構成"
  } : {
    layoutTooLarge: "This layout does not fit in a share URL. Export it as JSON.",
    layoutExport: "Export JSON", layoutImport: "Read JSON file", layoutApply: "Apply imported layout",
    layoutInvalidFile: "Could not read the Desk layout JSON.",
    layoutImportReady: "{cols} columns, {widgets} visible widgets",
    designImportProfiles: "{n} additional saved layouts",
    desktopDefault: "Desktop startup layout", mobileDefault: "Mobile startup layout", layoutLast: "Last layout"
  });
  Object.assign(t, lang === "ja" ? {
    packTitle: "デザインの一括管理", packExport: "選択したデザインを書き出す", packImport: "デザイン集を読み込む",
    packAll: "すべて選択", packNone: "すべて解除", packConflict: "同名のデザイン", packRename: "別名で保存",
    packReplace: "上書き", packSkip: "スキップ", packSave: "選択したデザインを保存",
    packSaved: "デザイン集を保存しました。保存済みレイアウトから呼び出せます。",
    packInvalid: "有効なデザイン集を読み込めませんでした。", packFull: "保存できませんでした。20件の上限とブラウザの保存設定を確認してください。",
    packEmpty: "保存済みレイアウトがありません。先にレイアウトを保存してください。",
    packHelp: "画面構成・時計・外観をまとめて移動できます。個人用のタイムゾーンやカウントダウンは含みません。",
    densityGraph: "小型グラフ", exportDesign: "デザインJSONを書き出す",
    copyDesign: "デザインをコピー", designCopied: "デザインをコピーしました。別の端末で貼り付けて読み込めます。",
    designCopyFallback: "コピーできませんでした。下の欄の内容を手動でコピーしてください。",
    designPaste: "コピーしたデザインを貼り付け", designPasteRead: "貼り付けた内容を確認",
    designPasteEmpty: "貼り付け欄が空です。", designPasteReady: "内容を確認しました。「読み込む」で適用します。",
    designApplyFailed: "デザイン設定を保存できませんでした。",
    miniEvents: "{date} · 予定 {n}件", miniActivity: "{date} · 実績 {n}件", miniDeadlines: "{date} · 締切 {n}件", miniNoDeadlines: "期間内の締切なし",
    miniHabits: "直近7日 · 今日 {done}/{total}件", miniProgress: "今日の期限タスク {done}/{total}件"
  } : {
    packTitle: "Manage design collection", packExport: "Export selected designs", packImport: "Read design collection",
    packAll: "Select all", packNone: "Clear selection", packConflict: "Matching names", packRename: "Keep both",
    packReplace: "Replace", packSkip: "Skip", packSave: "Save selected designs",
    packSaved: "Designs saved. Choose them from saved layouts.",
    packInvalid: "Could not read the design collection.", packFull: "Could not save. Check the 20-layout limit and browser storage.",
    packEmpty: "Save a layout first.",
    packHelp: "Transfer layouts, clock appearance and theme together. Private time zones and countdowns are excluded.",
    densityGraph: "Small chart", exportDesign: "Export design JSON",
    copyDesign: "Copy design", designCopied: "Design copied. Paste it on another device to import.",
    designCopyFallback: "Could not copy. Copy the text in the box below manually.",
    designPaste: "Paste a copied design", designPasteRead: "Check pasted design",
    designPasteEmpty: "The paste box is empty.", designPasteReady: "Checked. Press Apply to use it.",
    designApplyFailed: "Could not save the design settings.",
    miniEvents: "{date} · {n} events", miniActivity: "{date} · {n} activity records", miniDeadlines: "{date} · {n} due", miniNoDeadlines: "No deadlines in range",
    miniHabits: "Last 7 days · {done}/{total} today", miniProgress: "Tasks due today · {done}/{total}"
  });
  Object.assign(t, lang === "ja" ? {
    backupExport: "自分用バックアップを書き出す", backupClock: "追加タイムゾーン・カウントダウンを含める",
    backupSearch: "保存検索の条件・小型グラフの対象プロジェクトを含める", backupImportClock: "この端末の追加タイムゾーン・カウントダウンを置き換えます。",
    backupImportSearch: "次の保存検索枠を置き換えます · {names}",
    miniProject: "小型グラフのプロジェクト", miniProjectAuto: "件数が最も多いプロジェクト",
    miniProjectCount: "{name} · 完了 {done}/{total}", miniProjectMissing: "対象プロジェクトのタスクなし",
    miniMood: "{date} · 気分 {value}/4"
  } : {
    backupExport: "Export personal backup", backupClock: "Include extra time zones and countdowns",
    backupSearch: "Include saved-search criteria and small-chart project", backupImportClock: "Replaces extra time zones and countdowns on this device.",
    backupImportSearch: "Replaces these saved-search slots · {names}",
    miniProject: "Project for small chart", miniProjectAuto: "Project with the most tasks",
    miniProjectCount: "{name} · {done}/{total} complete", miniProjectMissing: "No tasks for the selected project",
    miniMood: "{date} · Mood {value}/4"
  });
  Object.assign(t, lang === "ja" ? {
    periodCard: "期間の経過", countdownCard: "予定・締切カウントダウン",
    dateSource: "カウントダウンの対象", dateFixed: "指定日時", dateEvent: "次の予定（30日先まで）",
    dateDeadline: "次の締切", dateStart: "開始日時", dateEnd: "終了・対象日時",
    dateNotSet: "画面構成で日時を設定してください。", dateInvalidRange: "終了日時は開始日時より後にしてください。",
    dateWaiting: "開始まで {duration}", dateRemaining: "残り {duration}",
    datePassed: "終了から {duration}", dateElapsed: "{percent}%経過",
    dateNoTarget: "対象がありません。", dateRange: "{start} ～ {end}", dateDays: "{n}日",
    backupDateCards: "期間・カウントダウンの指定日時も置き換えます。"
  } : {
    periodCard: "Period progress", countdownCard: "Date countdown",
    dateSource: "Countdown target", dateFixed: "Fixed date and time", dateEvent: "Next event (up to 30 days ahead)",
    dateDeadline: "Next deadline", dateStart: "Start date and time", dateEnd: "End or target date and time",
    dateNotSet: "Set the dates in Layout.", dateInvalidRange: "End must be later than start.",
    dateWaiting: "Starts in {duration}", dateRemaining: "{duration} remaining",
    datePassed: "Ended {duration} ago", dateElapsed: "{percent}% elapsed",
    dateNoTarget: "No matching target.", dateRange: "{start} to {end}", dateDays: "{n} d",
    backupDateCards: "Also replaces the date widgets’ configured dates."
  });
  Object.assign(t.blockNames, {period: t.periodCard, datecountdown: t.countdownCard});
  Object.assign(t, lang === "ja" ? {
    daySeries: "表示する記録", dayBoth: "予定と実績", dayHours: "表示時間帯", dayWhole: "終日",
    dayMorning: "午前 06:00–12:00", dayAfternoon: "午後 12:00–18:00", dayBusiness: "日中 08:00–18:00",
    dayRangeEmpty: "選択した時間帯に表示する記録はありません。", dayPlanGaps: "空白は時刻付き予定のない時間です。", dayActualGaps: "空白は実績の記録がない時間です。点は時刻のみの記録です。"
  } : {
    daySeries: "Series to show", dayBoth: "Planned and recorded", dayHours: "Visible hours", dayWhole: "Full day",
    dayMorning: "Morning 06:00–12:00", dayAfternoon: "Afternoon 12:00–18:00", dayBusiness: "Daytime 08:00–18:00",
    dayRangeEmpty: "No records in the selected hours.", dayPlanGaps: "Gaps show hours without timed plans.", dayActualGaps: "Gaps show time without recorded activity. Dots show records with a start time only."
  });
  const layoutCopy = lang === "ja"
    ? {share: "画面構成をURLに反映", linked: "画面構成をアドレスバーのURLに反映しました。", scoped: "このリンクの画面構成を編集中です。"}
    : {share: "Put layout in URL", linked: "The address bar now includes this layout.", scoped: "You are editing the layout for this link."};
  const fmt = (s, v) => s.replace(/\{(\w+)\}/g, (_, k) => v[k]);
  let alertEvents = [];
  let eventItems = [], mode = "day", pickedDay = "",  weekEvents = [], today = "", clock = null, writable = false, pending = false, generation = 0, revision = null, items = [], nowIso = "", events = [];
  const recordRevisions = new WeakMap();
  let loaded = false, shownCalendar = "", failedCalendar = "", nextFailed = false, latestLoad = null;
  const DEFAULT_REFRESH_MS = 60000;
  let refreshMs = DEFAULT_REFRESH_MS, presence = {};
  let tickTimer = null, refreshTimer = null, refreshing = null, nextDateCheck = 0;

  Object.assign(t, (lang === "ja" ? {
    focusWork: "集中作業", chooseFocus: "タスクを選ぶ", clearFocus: "固定を解除", pinFocus: "集中タスクにする",
    pomodoro: "ポモドーロ", focusPeriod: "集中", breakPeriod: "休憩", pause: "一時停止", resume: "再開",
    sharedTimer: "共有作業タイマー", noTimer: "停止中", timerOther: "別のタスクで作業中です。",
    subtasks: "子タスク", subtaskTitle: "子タスク名", noSubtasks: "子タスクはありません。", taskNeedsId: "子タスクには親タスクのIDが必要です。",
    bookmarks: "ピン留めと最近開いた項目", pinned: "ピン留め", recent: "最近開いた項目",
    pinItem: "ピン留めする", unpinItem: "ピン留め解除", missingItem: "項目が見つからないか、移動されています。",
    commands: "コマンド", commandLabel: "コマンド", runCommand: "実行", commandTarget: "対象: {title}",
    terminalCommand: "端末専用のコマンドです。", commandMarked: "{n} 件を選択中", commandUpdated: "{n} 件を更新しました。",
    commandPartial: "{n} 件を更新したところで停止しました。{error}", commandDownload: "ダウンロードを開始しました。",
    commandViewUsage: "/view all|dashboard|agenda|timeline|calendar|focus|review|team|stats|graph",
    commandSortUsage: "/sort line|time|title|type|status|source", commandGotoUsage: "/goto ID を指定してください。",
    commandMarkUsage: "/mark all または /mark none を指定してください。", commandStatusUsage: "/status の後に状態を指定してください。",
    commandSetUsage: "/set キー 値", commandDeleteUsage: "削除するには /delete yes を実行してください。",
    commandNoPresence: "記録中の状態はありません。", commandExportUsage: "/export csv|json|markdown|life",
    commandThemeUsage: "/theme dark|light|auto",
    browseCommands: "コマンド一覧",
    commandHint: "キーワードでアイテム検索、/ でコマンド",
    chooseTarget: "先に項目の詳細を開くか、集中タスクを選んでください。", commandInvalid: "候補からコマンドを選んでください。",
    timerUsage: "/timer start|pause|resume|stop|status|cancel",
    privacy: "画面共有モード", privacyExit: "画面共有モードを解除", expandWidget: "ウィジェットを拡大",
    linkTasks: "選択日の期限タスクを表示", linkDeadlines: "選択日の締切を表示", selectDate: "選択日", noDueOnDate: "この日に期限のあるタスクはありません。", noEventsOnDate: "選択日の予定はありません。",
    freeSlots: "空き時間から予定を追加", noFreeSlots: "この日に30分以上の空き時間はありません。", createEvent: "予定を追加",
    widgetSpan: "使用する列数", addWidget: "ウィジェットを追加", focusPreset: "集中作業",
  } : {
    focusWork: "Focus work", chooseFocus: "Choose task", clearFocus: "Clear task", pinFocus: "Set as focus task",
    pomodoro: "Pomodoro", focusPeriod: "Focus", breakPeriod: "Break", pause: "Pause", resume: "Resume",
    sharedTimer: "Shared work timer", noTimer: "Stopped", timerOther: "Another task is being timed.",
    subtasks: "Subtasks", subtaskTitle: "Subtask title", noSubtasks: "No subtasks.", taskNeedsId: "Subtasks require a parent task ID.",
    bookmarks: "Pinned and recent", pinned: "Pinned", recent: "Recently opened",
    pinItem: "Pin item", unpinItem: "Unpin item", missingItem: "This item has been moved or is unavailable.",
    commands: "Commands", commandLabel: "Command", runCommand: "Run", commandTarget: "Target: {title}",
    terminalCommand: "This command runs in the terminal.", commandMarked: "{n} items marked", commandUpdated: "Updated {n} items.",
    commandPartial: "Stopped after updating {n} items. {error}", commandDownload: "Download started.",
    commandViewUsage: "/view all|dashboard|agenda|timeline|calendar|focus|review|team|stats|graph",
    commandSortUsage: "/sort line|time|title|type|status|source", commandGotoUsage: "Use /goto ID.",
    commandMarkUsage: "Use /mark all or /mark none.", commandStatusUsage: "Enter a status after /status.",
    commandSetUsage: "/set KEY VALUE", commandDeleteUsage: "Run /delete yes to confirm deletion.",
    commandNoPresence: "There is no active status.", commandExportUsage: "/export csv|json|markdown|life",
    commandThemeUsage: "/theme dark|light|auto",
    browseCommands: "Browse commands",
    commandHint: "Type a keyword to find items, or / for commands",
    chooseTarget: "Open an item or choose a focus task first.", commandInvalid: "Choose a command from the list.",
    timerUsage: "/timer start|pause|resume|stop|status|cancel",
    privacy: "Share view", privacyExit: "Exit share view", expandWidget: "Expand widget",
    linkTasks: "Show due tasks for selected date", linkDeadlines: "Show deadlines for selected date", selectDate: "Selected date", noDueOnDate: "No tasks are due on this day.", noEventsOnDate: "There are no events on the selected date.",
    freeSlots: "Add event in free time", noFreeSlots: "There are no free slots of at least 30 minutes on this day.", createEvent: "Add event",
    widgetSpan: "Column span", addWidget: "Add widget", focusPreset: "Focus work",
  }));
  Object.assign(t, lang === "ja" ? {
    deadlineView: "締切の表示", deadlineList: "一覧", deadlineTimeline: "タイムライン",
    deadlineRange: "表示期間", horizonDays: "{n}日", deadlineCount: "{n}件",
    deadlineWindow: "今日から{n}日先まで", noHorizonDeadlines: "表示期間内の締切はありません。",
    noSelectedDeadlines: "この日に締切はありません。", deadlineFocus: "この日だけ表示: {date}", deadlineShowAll: "すべての日を表示", deadlineBreakdown: "{date} · {n}件 · {projects}", scheduledTo: "{title} を {when} に予定しました", dueMovedTo: "{title} の期限を {date} にしました", dropToSchedule: "タスクをここにドロップして予定", dueChip: "期限", dueChipFor: "{title} の期限", taskMenuFor: "{title} の操作", menuComplete: "完了", menuTomorrow: "明日へ", menuOpen: "開く",
  } : {
    deadlineView: "Deadline view", deadlineList: "List", deadlineTimeline: "Timeline",
    deadlineRange: "Time horizon", horizonDays: "{n} days", deadlineCount: "{n} due",
    deadlineWindow: "Today through {n} days ahead", noHorizonDeadlines: "No deadlines in this period.",
    noSelectedDeadlines: "No deadlines on this day.", deadlineFocus: "Show only {date}", deadlineShowAll: "Show all days", deadlineBreakdown: "{date} · {n} due · {projects}", scheduledTo: "Scheduled {title} for {when}", dueMovedTo: "Set {title} due {date}", dropToSchedule: "Drop a task here to schedule it", dueChip: "Due", dueChipFor: "Due date for {title}", taskMenuFor: "Actions for {title}", menuComplete: "Complete", menuTomorrow: "Move to tomorrow", menuOpen: "Open",
  });
  Object.assign(t, lang === "ja" ? {gameProgress: "クエストの成長", gameQuests: "クエスト", gameLink: "クエストページ", gameweekly: "週間クエスト", gameskills: "分野別の成長", gamegoals: "目標の進捗"}
    : {gameProgress: "Quest progress", gameQuests: "Quests", gameLink: "Quest page", gameweekly: "Weekly quests", gameskills: "Growth by area", gamegoals: "Goal progress"});
  Object.assign(t.blockNames, {gameprogress: t.gameProgress, gamequests: t.gameQuests, gameweekly: t.gameweekly, gameskills: t.gameskills, gamegoals: t.gamegoals});
  Object.assign(t.blockNames, {focuswork: t.focusWork, bookmarks: t.bookmarks, commands: t.commands});
  Object.assign(t, lang === "ja" ? {
    matrixTitle: "優先度マトリクス", matrixEmpty: "この分類のタスクはありません。",
    matrixGroups: ["重要・緊急", "重要・緊急でない", "重要でない・緊急", "重要でない・緊急でない", "未分類"],
    dayNow: "現在 {time}", dayAllDay: "終日 {n}件",
  } : {
    matrixTitle: "Priority matrix", matrixEmpty: "No tasks in this group.",
    matrixGroups: ["Important and urgent", "Important, not urgent", "Urgent, not important", "Neither important nor urgent", "Unclassified"],
    dayNow: "Now {time}", dayAllDay: "All day · {n}",
  });
  Object.assign(t, lang === "ja" ? {
    deadlineDone: "完了した締切", deadlineDoneShow: "表示する", deadlineDoneHide: "表示しない", deadlineDoneMark: "完了",
    captureButtonSettings: "表示するボタン", captureResume: "タスクを再開", captureExpand: "クイック入力を拡大", captureSingleLine: "クイック入力は1行で入力してください。", captureDialog: "ダイアログで新規追加", quickActions: "短縮操作", resumeTask: "再開: {title}", recordMood: "気分を記録", recordJournal: "日記を書く", moodEntry: "気分",
  } : {
    deadlineDone: "Completed deadlines", deadlineDoneShow: "Show", deadlineDoneHide: "Hide", deadlineDoneMark: "Done",
    captureButtonSettings: "Visible buttons", captureResume: "Resume task", captureExpand: "Expand quick input", captureSingleLine: "Quick input accepts one line.", captureDialog: "Add in dialog", quickActions: "Quick actions", resumeTask: "Resume: {title}", recordMood: "Record mood", recordJournal: "Write journal", moodEntry: "Mood",
  });
  Object.assign(t, lang === "ja" ? {
    balanceTitle: "時間の使い方", balanceEmpty: "状態の記録がありません。", balanceUnrecorded: "未記録", balanceNoState: "（状態なし）", balanceUnit: "集計単位",
    balanceSplit: "{recorded} 記録済み · {unrecorded} 未記録",
    tasksOnDateCount: "{n}件 · {date}",
    focusHistoryTitle: "集中履歴", focusHistoryEmpty: "直近7日の集中記録はありません。", focusToday: "今日", focusWeek: "7日間", task: "タスク",
    lifeCalendarTitle: "人生カレンダー", lifeCalendarSetup: "レイアウト設定で生年月日を入力してください（このブラウザーにのみ保存）。",
    lifeCalendarSummary: "{total}週のうち{lived}週", lifeBirth: "生年月日（共有されません）", lifeYears: "想定年数",
    relationsTitle: "関係マップ", relationsEmpty: "アイテム間の関係（parent/depends_on など）はありません。",
    relationsSummary: "{nodes}件 · {edges}本の関係",
    activityTitle: "完了ヒートマップ", activityEmpty: "直近12週間に完了したタスクはありません。", activitySummary: "12週間で{n}件完了",
  } : {
    balanceTitle: "Time balance", balanceEmpty: "No status records.", balanceUnrecorded: "Unrecorded", balanceNoState: "(no state)", balanceUnit: "Grouping",
    balanceSplit: "{recorded} recorded · {unrecorded} unrecorded",
    tasksOnDateCount: "{n} due · {date}",
    focusHistoryTitle: "Focus history", focusHistoryEmpty: "No focus sessions in the last 7 days.", focusToday: "Today", focusWeek: "7 days", task: "Task",
    lifeCalendarTitle: "Life calendar", lifeCalendarSetup: "Enter a birth date in the layout settings (stored only in this browser).",
    lifeCalendarSummary: "{lived} of {total} weeks", lifeBirth: "Birth date (never shared)", lifeYears: "Years",
    relationsTitle: "Relationship map", relationsEmpty: "No relations between items (parent, depends_on, ...).",
    relationsSummary: "{nodes} items · {edges} relations",
    activityTitle: "Completion heatmap", activityEmpty: "No tasks completed in the last 12 weeks.", activitySummary: "{n} completed in 12 weeks",
  });
  Object.assign(t.blockNames, {mood: t.moodTrend, matrix: t.matrixTitle, balance: t.balanceTitle,
    focushistory: t.focusHistoryTitle, lifecalendar: t.lifeCalendarTitle, relations: t.relationsTitle, activity: t.activityTitle});
  Object.assign(t, lang === "ja" ? {
    nextActionTitle: "次の一手", nextActionEmpty: "次に着手できるタスクはありません。", startTask: "開始", nextActionStarted: "進行中",
    todayFlowTitle: "今日の流れ", todayFlowEmpty: "今日の予定は組まれていません。", todayFlowPartial: "一部の情報が不完全です: {reasons}",
    freeBandTitle: "空き時間", freeBandEmpty: "今日の空き時間はありません。", freeBandAllDay: "終日の予定は空き時間に影響しません。",
  } : {
    nextActionTitle: "Next action", nextActionEmpty: "No task is ready to start.", startTask: "Start", nextActionStarted: "In progress",
    todayFlowTitle: "Today's flow", todayFlowEmpty: "Nothing is planned for today.", todayFlowPartial: "Some information is incomplete: {reasons}",
    freeBandTitle: "Free time", freeBandEmpty: "No free time today.", freeBandAllDay: "All-day events do not reduce free time.",
  });
  Object.assign(t.blockNames, {nextaction: t.nextActionTitle, todayflow: t.todayFlowTitle, freeband: t.freeBandTitle});
  t.presetNames.focus = t.focusPreset;
  Object.assign(t.presetNames, lang === "ja" ? {
    game: "クエスト", daily: "日常", "life-dashboard": "生活ダッシュボード", balance: "生活バランス",
    analytics: "活動分析", ambient: "常時表示",
  } : {
    game: "Quests", daily: "Daily", "life-dashboard": "Life dashboard", balance: "Balance", analytics: "Analytics", ambient: "Ambient",
  });

  Object.assign(t, lang === "ja" ? {
    postItemWidget: "アイテムの投稿", postItemOpen: "新規アイテム", postItemSubmit: "投稿",
    postItemPlanned: "実行予定日時", postItemAt: "リマインダー日時", postItemRepeat: "繰り返し",
    postItemSender: "送信者", postItemRecipient: "宛先", postItemNotify: "通知日時",
    postItemPerson: "対象者", postItemState: "状態の値", postItemTimeRequired: "開始時刻を入力してください。",
    postItemUnknown: "投稿結果を確認できません。新しく投稿する前にアイテム一覧を確認してください。",
    postItemStatuses: ["未着手", "進行中", "完了", "取消", "保留", "確認待ち", "記録"],
  } : {
    postItemWidget: "Item posting", postItemOpen: "New item", postItemSubmit: "Post item",
    postItemPlanned: "Scheduled time", postItemAt: "Reminder time", postItemRepeat: "Repeat",
    postItemSender: "Sender", postItemRecipient: "Recipient", postItemNotify: "Notification time",
    postItemPerson: "Person", postItemState: "State value", postItemTimeRequired: "Enter a start time.",
    postItemUnknown: "The posting result is unknown. Check the item list before starting a new post.",
    postItemStatuses: ["Open", "In progress", "Done", "Cancelled", "Deferred", "Pending", "Record"],
  });
  t.blockNames.postitem = t.postItemWidget;
  Object.assign(t, lang === "ja" ? {
    rotation: "ローテーション", rotationTargets: "切替対象", rotationSeconds: "切替間隔（秒）",
    rotationAdditionalTarget: "（別枠）",
    rotationAddAnother: "同じ種類を別枠で追加", rotationTargetOrder: "切替順・対象ごとの設定",
    rotationMoveUp: "{title}を上へ", rotationMoveDown: "{title}を下へ", rotationRemoveTarget: "{title}を切替対象から削除",
    rotationTargetHelp: "配置済みの対象はプレビューでそのウィジェットを選び、個別設定を開きます。別枠はここで対象ごとに設定できます。",
    rotationTargetTitle: "この対象の表示名", rotationTargetSettings: "別枠の表示設定", rotationConfigurePlaced: "対象の個別設定へ",
    rotationEmpty: "設定で切替対象のウィジェットを選んでください。",
    rotationPrevious: "前のウィジェットへ", rotationNext: "次のウィジェットへ"
  } : {
    rotation: "Rotation", rotationTargets: "Widgets to rotate", rotationSeconds: "Interval (seconds)",
    rotationAdditionalTarget: " (additional)",
    rotationAddAnother: "Add another of this type", rotationTargetOrder: "Rotation order and target settings",
    rotationMoveUp: "Move {title} up", rotationMoveDown: "Move {title} down", rotationRemoveTarget: "Remove {title} from rotation",
    rotationTargetHelp: "For placed targets, select that widget in the preview and open its Customization. Additional targets can be customized here.",
    rotationTargetTitle: "Display name for this target", rotationTargetSettings: "Additional target appearance", rotationConfigurePlaced: "Open target customization",
    rotationEmpty: "Choose widgets to rotate in settings.",
    rotationPrevious: "Previous widget", rotationNext: "Next widget"
  });
  t.blockNames.rotation = t.rotation;
  Object.assign(t, lang === "ja" ? {
    widgetCustomization: "個別設定", widgetDisplayName: "表示名", widgetAccent: "アクセント色",
    widgetSurface: "背景", widgetSurfaces: ["フラット", "浮き上がり", "枠線"],
    widgetRadius: "角丸", widgetRadii: ["直角", "小さめ", "大きめ"],
    widgetInset: "左右の余白", widgetInsetTight: "狭い", widgetInsetRoomy: "広い",
    widgetPostingType: "投稿フォームの初期種類", widgetResetOptions: "個別設定を初期化",
    widgetAccentNames: ["青", "緑", "黄", "赤", "紫"],
  } : {
    widgetCustomization: "Customization", widgetDisplayName: "Display name", widgetAccent: "Accent color",
    widgetSurface: "Surface", widgetSurfaces: ["Flat", "Raised", "Outline"],
    widgetRadius: "Corners", widgetRadii: ["Square", "Soft", "Round"],
    widgetInset: "Horizontal padding", widgetInsetTight: "Narrow", widgetInsetRoomy: "Wide",
    widgetPostingType: "Initial posting type", widgetResetOptions: "Reset customization",
    widgetAccentNames: ["Blue", "Green", "Amber", "Red", "Purple"],
  });

  const workspaceButton = (label, action) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "go";
    button.textContent = label;
    button.onclick = action;
    return button;
  };
  const optionalId = value => typeof value === "string" && value.length > 0;
  const itemRef = item => item?.title && (optionalId(item.id) || Number.isInteger(item.line))
    ? {id: item.id || "", line: item.line, source: item.source ?? null, type: item.type, title: item.title} : null;
  const refKey = ref => JSON.stringify(ref.id ? ["id", ref.id, ref.source] : [ref.source, ref.line, ref.type, ref.title]);
  const sameRef = (left, right) => left && right && refKey(left) === refKey(right);
  function savedRefs(key) {
    const data = localJson(key, []);
    return Array.isArray(data) ? data.map(itemRef).filter(Boolean).slice(0, 20) : [];
  }
  let pinnedRefs = [], recentRefs = [], focusRef = null, commandItem = null, focusItem = null;
  let focusRequest = 0, bookmarksRequest = 0, writePath = "", timerBusy = false;
  let focusLoaded = false;
  function showReferencedItem(item) { showDetail(item, "", item, ""); }
  function findReferencedItem(list, ref) {
    return list.find(item => sameRef(itemRef(item), ref)) ?? null;
  }
  function rememberOpened(item) {
    const ref = itemRef(item);
    if (!ref) return;
    commandItem = item;
    recentRefs = [ref, ...recentRefs.filter(other => !sameRef(other, ref))].slice(0, 12);
    saveLocalJson("desk-recent-items", recentRefs);
    if (widgetVisible("bookmarks")) loadBookmarks();
  }
  function toggleBookmark(item) {
    const ref = itemRef(item);
    if (!ref) return;
    const existing = pinnedRefs.some(other => sameRef(other, ref));
    const next = existing ? pinnedRefs.filter(other => !sameRef(other, ref)) : [ref, ...pinnedRefs].slice(0, 20);
    if (!saveLocalJson("desk-pinned-items", next)) { say(t.layoutStoreFailed); return; }
    pinnedRefs = next;
    if (widgetVisible("bookmarks")) loadBookmarks();
  }
  function setFocusItem(item) {
    const ref = itemRef(item);
    if (!saveLocalJson("desk-focus-item", ref)) { say(t.layoutStoreFailed); return; }
    focusRef = ref;
    focusItem = item;
    focusLoaded = false;
    $("desk-subtask-form").hidden = true;
    $("desk-focus-target").replaceChildren();
    $("desk-subtasks").replaceChildren();
    $("desk-timer-actions").replaceChildren();
    const next = copyLayout(layout);
    if (ref && next.hidden.includes("focuswork")) {
      next.hidden = next.hidden.filter(name => name !== "focuswork");
      changeLayout(next);
    } else loadFocus();
  }
  function addWorkspaceItemActions(item, actions) {
    if (!itemRef(item)) return;
    const pinned = () => pinnedRefs.some(ref => sameRef(ref, itemRef(item)));
    const pin = workspaceButton(pinned() ? t.unpinItem : t.pinItem, () => {
      toggleBookmark(item);
      pin.textContent = pinned() ? t.unpinItem : t.pinItem;
      pin.setAttribute("aria-pressed", String(pinned()));
    });
    pin.setAttribute("aria-pressed", String(pinned()));
    actions.append(pin);
    if (item.type === "T") actions.append(workspaceButton(t.pinFocus, () => {
      $("detail-dialog").close();
      setFocusItem(item);
    }));
  }
  async function loadBookmarks() {
    if (!widgetVisible("bookmarks")) return;
    const mine = ++bookmarksRequest;
    const pinned = [...pinnedRefs], recent = [...recentRefs];
    try {
      const refs = [...new Map([...pinned, ...recent].map(ref => [refKey(ref), ref])).values()];
      const source = refs.length ? (await api("/api/items")).items || [] : [];
      if (mine !== bookmarksRequest || !widgetVisible("bookmarks")) return;
      const row = (ref, pinned) => {
        const item = findReferencedItem(source, ref);
        const result = item ? widgetItem(item, item.type) : document.createElement("div");
        if (!item) {
          result.className = "task muted";
          result.textContent = ref.title + " · " + t.missingItem;
        }
        if (pinned) result.append(workspaceButton(t.unpinItem, () => toggleBookmark(ref)));
        return result;
      };
      $("desk-bookmarks").replaceChildren(
        resultGroup(t.pinned, pinned.map(ref => row(ref, true)), t.noPinned),
        resultGroup(t.recent, recent.map(ref => row(ref, false)), t.noRecent)
      );
      panelSuccess("bookmarks");
    } catch (error) {
      if (mine === bookmarksRequest) panelFailure("bookmarks", error);
    }
  }
  function chooseFocusTask() {
    $("detail-heading").textContent = t.chooseFocus;
    $("detail-actions").replaceChildren();
    $("detail-error").textContent = "";
    const select = document.createElement("select");
    const openItems = items.filter(item => itemRef(item) && !["[x]", "[-]"].includes(item.status));
    select.append(new Option(t.chooseFocus, ""), ...openItems.map((item, index) => new Option(item.title, String(index))));
    select.onchange = () => {
      if (select.value === "") return;
      $("detail-dialog").close();
      setFocusItem(openItems[Number(select.value)]);
    };
    $("detail-content").replaceChildren(detailField(t.chooseFocus, select));
    openDetailDialog(select);
  }
  const pomoDefaults = {focus: 25, break: 5, long: 15};
  const pomoLengthsKey = "desk-pomodoro-lengths";
  let pomoLengths = {...pomoDefaults};
  const pomoPhase = phase => ({focus: t.focusPeriod, break: t.shortBreak, long: t.longBreak})[phase];
  const pomoDuration = phase => pomoLengths[phase] * 60_000;
  function initPomodoroLengths() {
    const saved = localJson(pomoLengthsKey, {});
    for (const phase of Object.keys(pomoDefaults)) {
      const value = saved?.[phase];
      if (Number.isInteger(value) && value >= 1 && value <= 180) pomoLengths[phase] = value;
    }
    $("desk-pomo-settings").onclick = showPomodoroSettings;
  }
  function showPomodoroSettings() {
    const dialog = $("detail-dialog"), form = document.createElement("form");
    form.id = "desk-pomo-lengths";
    const inputs = Object.keys(pomoDefaults).map(phase => {
      const input = detailInput("desk-pomo-length-" + phase, "number", pomoLengths[phase]);
      input.min = "1"; input.max = "180"; input.step = "1";
      input.required = true;
      return [phase, input];
    });
    form.append(detailFields(...inputs.map(([phase, input]) =>
      detailField(fmt(t.periodMinutes, {name: pomoPhase(phase)}), input))));
    form.onsubmit = event => {
      event.preventDefault();
      const values = Object.fromEntries(inputs.map(([phase, input]) => [phase, input.valueAsNumber]));
      if (!saveLocalJson(pomoLengthsKey, values)) { showDetailError(t.pomoStoreFailed); return; }
      pomoLengths = values;
      renderPomodoroControls();
      renderPomodoroTime();
      dialog.close();
    };
    const save = document.createElement("button");
    save.type = "submit";
    save.className = "go go-primary";
    save.setAttribute("form", form.id);
    save.textContent = t.save;
    $("detail-heading").textContent = t.pomoSettings;
    $("detail-error").textContent = "";
    $("detail-content").replaceChildren(form);
    $("detail-actions").replaceChildren(save);
    openDetailDialog(inputs[0][1]);
  }
  // Focus sessions shorter than one minute are not worth a record.
  const FOCUS_MIN_MINUTES = 1;
  function focusSessionLine({title, source, minutes, end, parent, project}) {
    if (!(minutes >= FOCUS_MIN_MINUTES)) return null;
    const stamp = d => d.toISOString().slice(0, 16);
    const start = new Date(end.getTime() - Math.round(minutes) * 60000);
    const quote = value => JSON.stringify(String(value));
    return ["[N] N", quote(title || t.focusSessionTitle), "record:focus_session", "on:" + stamp(start).slice(0, 10),
      "from:" + stamp(start), "to:" + stamp(end), "elapsed:" + Math.round(minutes) + "m", "source:" + source,
      ...(parent ? ["parent:" + parent] : []), ...(project ? ["project:" + quote(project)] : [])].join(" ");
  }
  function recordFocusSession(session) {
    const line = focusSessionLine({...session, end: wallNow()});
    if (line && writable) return appendRecord(line);
    return Promise.resolve();
  }
  let pomo = {phase: "focus", until: 0, remaining: 0};
  function checkPomodoro(now = Date.now()) {
    if (!pomo.until || pomo.until > now) return false;
    const {phase, until} = pomo;
    setPomodoro({...pomo, until: 0, remaining: 0, completed: true});
    if (phase === "focus" && now - until < 600000) {
      const minutes = (pomo.duration || pomoDuration("focus")) / 60000;
      // Deferred: this can run while the page is still initializing.
      setTimeout(() => recordFocusSession({title: focusItem?.title, source: "pomodoro", minutes,
        parent: focusItem?.id, project: focusItem ? first(focusItem, "project") : ""}), 0);
    }
    // A period that ended long before this screen was opened is not announced.
    if (alerts.pomodoro && now - until < 600000) {
      raiseAlert("pomodoro:" + until, "pomodoro", phase === "focus" ? t.focusEnded : t.breakEnded);
    }
    return true;
  }
  function renderPomodoro() {
    checkPomodoro();
    if (widgetVisible("focuswork")) renderPomodoroTime();
  }
  function renderPomodoroTime() {
    const active = pomo.until || pomo.remaining;
    const phase = active || pomo.completed ? pomo.phase : "focus";
    const remaining = pomo.until ? Math.max(0, pomo.until - Date.now()) :
      (pomo.remaining || (pomo.completed ? 0 : pomoDuration(phase)));
    const seconds = Math.ceil(remaining / 1000);
    const time = pad(Math.floor(seconds / 60)) + ":" + pad(seconds % 60);
    const timer = $("desk-pomodoro");
    // The separator stays in the accessible text but the phase is shown as a caption.
    if (timer.textContent !== pomoPhase(phase) + " · " + time) {
      const part = (cls, value) => { const span = document.createElement("span"); span.className = cls; span.textContent = value; return span; };
      timer.replaceChildren(part("pomo-phase", pomoPhase(phase)), part("pomo-sep", " · "), part("pomo-time", time));
    }
    const meter = $("desk-pomodoro-progress");
    meter.hidden = !active;
    meter.value = Math.min(100, 100 * remaining / (pomo.duration || pomoDuration(pomo.phase)));
    // Presentation hooks: phase colour and run state for styling.
    const panel = meter.closest(".desk-pomo-panel");
    if (panel) {
      const state = pomo.until ? "running" : pomo.remaining ? "paused" : pomo.completed ? "done" : "idle";
      if (panel.dataset.phase !== phase) panel.dataset.phase = phase;
      if (panel.dataset.state !== state) panel.dataset.state = state;
    }
  }
  function renderPomodoroControls() {
    const active = Boolean(pomo.until || pomo.remaining);
    const next = pomo.completed && pomo.phase === "focus" ? "break" : "focus";
    const alternate = next === "focus" ? "break" : "focus";
    const primary = $("desk-pomo-primary"), stop = $("desk-pomo-stop");
    const setStart = (button, phase) => {
      const name = pomoPhase(phase), minutes = pomoLengths[phase];
      const length = document.createElement("small");
      length.textContent = fmt(t.pomoMinutes, {minutes});
      button.replaceChildren(document.createTextNode(name), length);
      button.setAttribute("aria-label", fmt(t.pomoStart, {name: lang === "en" ? name.toLowerCase() : name, minutes}));
      button.onclick = () => {
        if (pomo.until || pomo.remaining) return;
        const duration = pomoDuration(phase);
        const transferFocus = document.activeElement === button;
        setPomodoro({phase, until: Date.now() + duration, remaining: 0, duration});
        if (transferFocus) primary.focus({preventScroll: true});
      };
    };
    if (active) {
      primary.removeAttribute("aria-label");
      primary.textContent = pomo.until ? t.pause : t.resume;
      primary.onclick = () => {
        const now = Date.now();
        if (checkPomodoro(now)) return;
        if (pomo.until) setPomodoro({...pomo, until: 0, remaining: pomo.until - now});
        else setPomodoro({...pomo, until: now + pomo.remaining, remaining: 0});
      };
    } else setStart(primary, next);
    for (const [id, phase] of [["desk-pomo-alternate", alternate], ["desk-pomo-long", "long"]]) {
      const button = $(id);
      button.hidden = active;
      if (!active) setStart(button, phase);
    }
    const moveFocus = !active && document.activeElement === stop;
    stop.hidden = !active;
    if (moveFocus) primary.focus({preventScroll: true});
    const status = pomo.until ? t.pomoRunning : pomo.remaining ? t.pomoPaused :
      pomo.completed ? (pomo.phase === "focus" ? t.focusEnded : t.breakEnded) : pomo.stopped ? t.pomoStopped : "";
    if ($("desk-pomo-status").textContent !== status) $("desk-pomo-status").textContent = status;
  }
  function setPomodoro(next) {
    pomo = next;
    saveLocalJson("desk-pomodoro", pomo);
    renderPomodoroControls();
    renderPomodoroTime();
  }
  const elapsedKey = "desk-elapsed-widget";
  const elapsedDefaults = () => ({
    mode: "countdown", minutes: 5, seconds: 0,
    countdown: {runningAt: null, value: null}, stopwatch: {runningAt: null, value: 0}
  });
  function readElapsedWidget(raw) {
    const state = elapsedDefaults();
    if (!raw || typeof raw !== "object") return state;
    if (raw.mode === "stopwatch") state.mode = raw.mode;
    state.sound = raw.sound === true;
    if (Number.isInteger(raw.minutes) && raw.minutes >= 0 && raw.minutes <= 1439) state.minutes = raw.minutes;
    if (Number.isInteger(raw.seconds) && raw.seconds >= 0 && raw.seconds <= 59) state.seconds = raw.seconds;
    for (const mode of ["countdown", "stopwatch"]) {
      const {runningAt, value} = raw[mode] || {};
      if (!Number.isFinite(value) || value < 0) continue;
      state[mode] = {value, runningAt: Number.isFinite(runningAt) && runningAt >= 0 ? runningAt : null};
    }
    return state;
  }
  function elapsedValue(state, mode, now) {
    const timer = state[mode], extra = timer.runningAt === null ? 0 : Math.max(0, now - timer.runningAt);
    return mode === "countdown"
      ? Math.max(0, (timer.value ?? (state.minutes * 60 + state.seconds) * 1000) - extra)
      : timer.value + extra;
  }
  function formatElapsed(ms, mode) {
    const countdown = mode === "countdown";
    const seconds = countdown ? Math.ceil(ms / 1000) : Math.floor(ms / 1000);
    const time = pad(Math.floor(seconds / 3600)) + ":" + pad(Math.floor(seconds / 60) % 60) + ":" + pad(seconds % 60);
    return countdown ? time : time + "." + String(Math.floor(ms % 1000)).padStart(3, "0");
  }
  const elapsedWidgets = new Map();
  const elapsedId = (name, id) => name === "timer" ? id : name + "-" + id;
  const elapsedStorageKey = name => name === "timer" ? elapsedKey : elapsedKey + ":" + name;
  let stopwatchFrame = null;
  function animateStopwatches() {
    if (stopwatchFrame !== null || document.hidden) return;
    if (![...elapsedWidgets.values()].some(widget => widget.isAnimating())) return;
    stopwatchFrame = requestAnimationFrame(() => {
      stopwatchFrame = null;
      const now = Date.now();
      for (const widget of elapsedWidgets.values()) {
        if (widget.isAnimating()) widget.drawValue(now);
      }
      animateStopwatches();
    });
  }
  function renderElapsedWidget() {
    const now = Date.now();
    for (const widget of elapsedWidgets.values()) widget.tick(now);
    animateStopwatches();
    for (const tile of $("cols").querySelectorAll(".desk-widget-summary")) {
      const zone = tile.parentElement;
      if (!zone.hidden && !zone.matches(".elapsed-widget")) refreshWidgetSummary(zone);
    }
    if ($("layout-dialog").open && !$("layout-content").hidden) refreshLayoutPreview();
  }
  function initElapsedWidget(name = "timer", zone = $("timer-zone")) {
    const key = elapsedStorageKey(name);
    const state = readElapsedWidget(localJson(key, null));
    const save = () => saveLocalJson(key, state);
    const field = id => zone.querySelector('[id="' + elapsedId(name, "desk-" + id) + '"]');
    const id = action => elapsedId(name, "desk-elapsed-" + action);
    const minutes = field("elapsed-minutes"), seconds = field("elapsed-seconds");
    const output = field("elapsed-value"), message = field("elapsed-status");
    const sound = field("elapsed-sound"), actions = field("elapsed-actions");
    function drawValue(now) {
      const value = formatElapsed(elapsedValue(state, state.mode, now), state.mode);
      if (output.textContent !== value) output.textContent = value;
      const summary = zone.querySelector(".desk-widget-summary .layout-card-content span");
      if (summary && summary.textContent !== value) summary.textContent = value;
    }
    function drawControls() {
      const mode = state.mode, timer = state[mode], isCountdown = mode === "countdown";
      const active = timer.runningAt !== null, paused = !active && timer.value !== null && timer.value > 0;
      for (const option of ["countdown", "stopwatch"]) {
        field("mode-" + option).setAttribute("aria-pressed", String(option === mode));
      }
      output.toggleAttribute("data-stopwatch", !isCountdown);
      field("elapsed-duration").hidden = !isCountdown;
      field("elapsed-sound-label").hidden = !isCountdown;
      minutes.disabled = seconds.disabled = active || paused;
      message.textContent = isCountdown && timer.value === 0 ? t.timerEnded : "";
      const replace = (next, action) => {
        state[mode] = next;
        save();
        drawControls();
        drawValue(Date.now());
        animateStopwatches();
        const summaryAction = zone.querySelector(".summary-timer-action");
        const summaryFocused = document.activeElement === summaryAction;
        if (summaryFocused) summaryAction.focus();
        else field("elapsed-" + action).focus();
      };
      const toggle = workspaceButton(active ? t.pause : paused ? t.resume : t.start, () => {
        const now = Date.now();
        if (active) {
          replace({runningAt: null, value: elapsedValue(state, mode, now)}, "toggle");
          return;
        }
        const entered = minutes.valueAsNumber * 60 + seconds.valueAsNumber;
        if (isCountdown && !paused && (!minutes.validity.valid || !seconds.validity.valid || !Number.isInteger(entered) || entered <= 0)) {
          message.textContent = t.timerDurationError;
          return;
        }
        if (isCountdown) prepareSound(state.sound);
        const value = paused ? timer.value : isCountdown ? entered * 1000 : 0;
        replace({runningAt: now, value}, "toggle");
      });
      toggle.id = id("toggle");
      const reset = workspaceButton(t.resetTimer, () => replace(elapsedDefaults()[mode], "reset"));
      reset.id = id("reset");
      actions.replaceChildren(toggle, reset);
      if (zone.closest("#cols") && !zone.hidden) updateWidgetSummary(zone, name);
    }
    for (const [key, input] of [["minutes", minutes], ["seconds", seconds]]) {
      input.value = String(state[key]);
      input.oninput = () => {
        if (!input.validity.valid || !Number.isInteger(input.valueAsNumber)) return;
        state[key] = input.valueAsNumber;
        if (state.countdown.value === 0) state.countdown.value = null;
        message.textContent = "";
        save();
        drawValue(Date.now());
      };
    }
    for (const mode of ["countdown", "stopwatch"]) {
      field("mode-" + mode).onclick = () => {
        state.mode = mode;
        save();
        drawControls();
        drawValue(Date.now());
        animateStopwatches();
      };
    }
    sound.checked = state.sound;
    field("elapsed-sound-text").textContent = t.timerSound;
    sound.onchange = () => {
      state.sound = sound.checked;
      if (state.sound) prepareSound(true);
      save();
    };
    const isAnimating = () => state.mode === "stopwatch" && state.stopwatch.runningAt !== null &&
      zone.isConnected && !zone.hidden && !$("desk").hasAttribute("data-private");
    elapsedWidgets.set(name, {isAnimating, drawValue, soundArmed: () => state.sound && state.countdown.runningAt !== null, tick(now) {
      const {runningAt} = state.countdown;
      if (runningAt !== null && !elapsedValue(state, "countdown", now)) {
        state.countdown = {runningAt: null, value: 0};
        save();
        if (state.sound) playSound(true);
        if (state.mode === "countdown") drawControls();
      }
      if (zone.isConnected && !zone.hidden) drawValue(now);
    }});
    drawControls();
    drawValue(Date.now());
  }

  const rawRevision = value => String(value || "").replace(/^"|"$/g, "");
  let writeTargetRequest = null;
  async function readSharedTimer() {
    if (writable && !writeTargetRequest) {
      writeTargetRequest = api("/api/capabilities")
        .then(data => { writePath = data.serve_target?.write_path || ""; })
        .catch(() => { writeTargetRequest = null; });
    }
    const [state] = await Promise.all([api("/api/timer"), writeTargetRequest]);
    return state;
  }
  function ownTimer(state, target) {
    return Boolean(state?.running && target?.id && state.id === target.id && state.file === writePath);
  }
  async function changeSharedTimer(action, target, state) {
    if (!writable) throw Error(t.readonly);
    if (timerBusy || !state?.timer_revision) throw Error(t.noRevision);
    if (action === "start" && (!target?.id || !isEditable(target) || ["[x]", "[-]"].includes(target.status))) throw Error(t.chooseTarget);
    if (action === "start" && state.running || action !== "start" && !ownTimer(state, target)) throw Error(t.timerOther);
    const itemRevision = action === "start" ? rawRevision(recordRevisions.get(target)) : state.item_revision;
    if (!itemRevision) throw Error(t.noRevision);
    const body = {action, id: target.id, timer_revision: state.timer_revision, item_revision: itemRevision};
    timerBusy = true;
    try {
      let stopped = null;
      await mutate(async () => { stopped = await api("/api/timer", jsonWrite("POST", body, '"' + itemRevision + '"')); });
      if (action === "stop" && stopped) await recordFocusSession({title: target.title, source: "task",
        minutes: stopped.elapsed_minutes_added, parent: target.id, project: first(target, "project")});
    } finally { timerBusy = false; }
  }
  function renderSharedTimer(state, item) {
    const status = $("desk-timer-state"), actions = $("desk-timer-actions");
    const own = ownTimer(state, item);
    status.dataset.timerState = own && !state.paused ? "active" : "idle";
    status.textContent = state.running ? (own ? (state.paused ? t.pause : t.sharedTimer) + " · " + state.elapsed : t.timerOther) : t.noTimer;
    actions.replaceChildren();
    if (!writable || !item?.id || !isEditable(item)) return;
    const available = state.running ? own ? [state.paused ? "resume" : "pause", "stop"] : []
      : ["[x]", "[-]"].includes(item.status) ? [] : ["start"];
    for (const action of available) actions.append(workspaceButton(t[action], () =>
      changeSharedTimer(action, item, state).catch(error => say(error.message, true))));
  }
  async function loadFocus() {
    if (!widgetVisible("focuswork")) return;
    const mine = ++focusRequest, parent = focusRef;
    try {
      const [state, list] = await Promise.all([readSharedTimer(), parent ? api("/api/items?type=T") : {items: []}]);
      if (mine !== focusRequest || !widgetVisible("focuswork")) return;
      focusItem = parent ? findReferencedItem(list.items || [], parent) : null;
      focusLoaded = true;
      $("desk-focus-clear").hidden = !parent;
      $("desk-focus-target").replaceChildren(...(focusItem ? [widgetItem(focusItem, focusItem.status)] : []));
      if (!focusItem && parent) $("desk-focus-target").append(emptyMessage(t.missingItem));
      $("desk-focus-timer").hidden = !focusItem && !state.running;
      $("desk-focus-subtasks").hidden = !focusItem;
      renderSharedTimer(state, focusItem);
      const children = focusItem?.id ? (list.items || []).filter(item => item !== focusItem && [item.details?.parent || []].flat().includes(focusItem.id)) : [];
      $("desk-subtasks").replaceChildren(...children.map(item => widgetItem(item, item.status)));
      if (!children.length) $("desk-subtasks").textContent = focusItem?.id ? t.noSubtasks : t.taskNeedsId;
      $("desk-subtask-form").hidden = !focusItem?.id || !isEditable(focusItem);
      panelSuccess("focuswork");
    } catch (error) {
      if (mine === focusRequest) panelFailure("focuswork", error);
    }
  }
  function createSubtask(event) {
    event.preventDefault();
    if (!writable || !focusLoaded || !focusItem?.id || !isEditable(focusItem) || busy()) return;
    const input = $("desk-subtask-title"), title = input.value.trim();
    if (!title) return;
    const parent = focusItem;
    mutate(async () => {
      await api("/api/items", jsonWrite("POST", {status: "[ ]", type: "T", title, details: {parent: [parent.id]}}, recordRevisions.get(parent) || null));
      if (input.value.trim() === title) input.value = "";
      return t.captured;
    });
  }

  let chosenDate = "", linkTasks = false, linkDeadlines = false, displayedDay = [], displayedActivity = [], displayedDate = "", calendarRevision = null;
  const selectedDate = () => chosenDate || today;
  const validDay = value => /^\d{4}-\d\d-\d\d$/.test(value) &&
    Number.isFinite(Date.parse(value + "T00:00:00Z")) && new Date(value + "T00:00:00Z").toISOString().startsWith(value);
  function updatePlannerLink() {
    $("open-planner").href = "/planner?" + new URLSearchParams({date: selectedDate(), lang});
  }
  function selectDeskDate(value) {
    if (!validDay(value)) return;
    chosenDate = value === today ? "" : value;
    pickedDay = value;
    $("desk-date").value = value;
  }
  function minutesText(minutes) { return pad(Math.floor(minutes / 60)) + ":" + pad(minutes % 60); }
  function freeSlots(events, day, earliest = 0) {
    const minute = stamp => Number(stamp.slice(11, 13)) * 60 + Number(stamp.slice(14, 16));
    const endMinute = stamp => minute(stamp) + (Number(stamp.slice(17, 19)) > 0 ? 1 : 0);
    const ranges = events.filter(event => event.kind === "E" && event.key !== "on" && event.record.status !== "[-]" && calendarBusyKeys.has(event.key)).map(event => [
      event.start.slice(0, 10) < day ? 0 : minute(event.start),
      event.end.slice(0, 10) > day ? 1440 : endMinute(event.end),
    ]).sort((a, b) => a[0] - b[0]);
    let cursor = Math.ceil(earliest / 30) * 30;
    const slots = [];
    for (const [start, end] of [...ranges, [1440, 1440]]) {
      if (start - cursor >= 30) slots.push([cursor, Math.min(start, cursor + 30)]);
      cursor = Math.max(cursor, end);
    }
    return slots;
  }
  let scheduleDrag = null;
  function scheduleSource(row, item) {
    row.draggable = true;
    row.addEventListener("dragstart", event => {
      scheduleDrag = item;
      event.dataTransfer.effectAllowed = "move";
      event.dataTransfer.setData("text/plain", item.title);
      document.querySelectorAll("details:has(.desk-free-slots)").forEach(node => { node.open = true; });
    });
    row.addEventListener("dragend", () => {
      scheduleDrag = null;
      document.querySelectorAll("[data-schedule-drop]").forEach(node => node.removeAttribute("data-schedule-drop"));
    });
  }
  function scheduleTarget(node, apply) {
    node.addEventListener("dragover", event => {
      if (!scheduleDrag) return;
      event.preventDefault();
      node.setAttribute("data-schedule-drop", "");
    });
    node.addEventListener("dragleave", event => { if (!node.contains(event.relatedTarget)) node.removeAttribute("data-schedule-drop"); });
    node.addEventListener("drop", event => {
      const item = scheduleDrag;
      if (!item) return;
      event.preventDefault();
      node.removeAttribute("data-schedule-drop");
      scheduleDrag = null;
      apply(item);
    });
  }
  function rescheduleTask(item, key, value, message) {
    if (!isEditable(item) || busy()) return;
    mutate(async () => {
      await saveWithUndo(item, {status: item.status, type: item.type, title: item.title,
        details: {...(item.details || {}), [key]: [value]}});
      return message;
    });
  }
  function dueChip(container, item) {
    const label = document.createElement("label"), input = document.createElement("input");
    const due = String([item.details?.due || []].flat()[0] || "").slice(0, 10);
    label.className = "desk-due-chip"; label.textContent = t.dueChip;
    input.type = "date"; input.value = /^\d{4}-\d{2}-\d{2}$/.test(due) ? due : "";
    input.setAttribute("aria-label", fmt(t.dueChipFor, {title: item.title}));
    input.addEventListener("change", () => {
      if (input.value) rescheduleTask(item, "due", input.value, fmt(t.dueMovedTo, {title: item.title, date: input.value}));
    });
    label.append(input); container.append(label);
  }
  let openTaskMenu = null, taskMenuWatch = false;
  function closeTaskMenu() { if (openTaskMenu) { openTaskMenu.remove(); openTaskMenu = null; } }
  function taskMenu(row, tt, item) {
    const show = () => {
      closeTaskMenu();
      const menu = document.createElement("div");
      menu.className = "desk-task-menu"; menu.setAttribute("role", "menu");
      menu.setAttribute("aria-label", fmt(t.taskMenuFor, {title: item.title}));
      const entry = (text, run) => {
        const b = document.createElement("button");
        b.type = "button"; b.setAttribute("role", "menuitem"); b.textContent = text;
        b.onclick = () => { closeTaskMenu(); run(); };
        menu.append(b);
      };
      entry(t.menuComplete, () => showCompletion(item));
      entry(t.menuTomorrow, () => {
        const date = addDays(today, 1);
        rescheduleTask(item, "due", date, fmt(t.dueMovedTo, {title: item.title, date}));
      });
      const open = tt.querySelector("button");
      if (open) entry(t.menuOpen, () => open.click());
      menu.addEventListener("keydown", event => {
        const items = [...menu.querySelectorAll("button")], index = items.indexOf(document.activeElement);
        if (event.key === "Escape") { event.preventDefault(); closeTaskMenu(); row.focus(); }
        else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
          event.preventDefault();
          items[(index + (event.key === "ArrowDown" ? 1 : items.length - 1)) % items.length].focus();
        }
      });
      if (!taskMenuWatch) {
        taskMenuWatch = true;
        document.addEventListener("pointerdown", event => { if (openTaskMenu && !openTaskMenu.contains(event.target)) closeTaskMenu(); });
      }
      row.append(menu); openTaskMenu = menu;
      menu.querySelector("button").focus();
    };
    row.tabIndex = row.tabIndex >= 0 ? row.tabIndex : 0;
    row.addEventListener("contextmenu", event => { event.preventDefault(); show(); });
    row.addEventListener("keydown", event => {
      if (event.target !== row) return;
      if (event.key === "ContextMenu" || (event.key === "F10" && event.shiftKey)) { event.preventDefault(); show(); }
    });
    let timer = null;
    row.addEventListener("pointerdown", event => {
      if (event.pointerType !== "touch") return;
      timer = setTimeout(() => { timer = null; show(); }, 550);
    });
    for (const type of ["pointerup", "pointercancel", "pointermove"]) row.addEventListener(type, () => { if (timer) { clearTimeout(timer); timer = null; } });
  }
  function appendFreeSlots(container, day, events) {
    if (!writable || !day) return;
    const details = document.createElement("details"), summary = document.createElement("summary");
    summary.textContent = t.freeSlots;
    const now = wallNow(), lower = day === today ? now.getUTCHours() * 60 + now.getUTCMinutes() + 1 : 0;
    const slots = freeSlots(events, day, lower);
    const actions = document.createElement("div");
    actions.className = "desk-free-slots";
    for (const [start, end] of slots) {
      const slot = workspaceButton(minutesText(start), () => showEventCreation(day, start, end));
      slot.title = t.dropToSchedule;
      const when = day + "T" + minutesText(start);
      scheduleTarget(slot, item => rescheduleTask(item, "do", when, fmt(t.scheduledTo, {title: item.title, when: day + " " + minutesText(start)})));
      actions.append(slot);
    }
    if (!slots.length) actions.textContent = t.noFreeSlots;
    details.append(summary, actions);
    container.append(details);
  }
  function showEventCreation(day, begin, finish) {
    if (!writable || busy()) return;
    const expected = calendarRevision, dialog = $("detail-dialog");
    const title = detailInput("desk-event-title", "text", ""), start = detailInput("desk-event-start", "datetime-local", day + "T" + minutesText(begin));
    const endAt = finish === 1440 ? addDays(day, 1) + "T00:00" : day + "T" + minutesText(finish);
    const end = detailInput("desk-event-end", "datetime-local", endAt);
    const save = workspaceButton(t.save, () => {
      if (!title.value.trim() || !start.value || !end.value) { showDetailError(t.requiredFields); return; }
      if (end.value <= start.value) { showDetailError(t.badRange); return; }
      if (dialogBlocked()) return;
      dialog.close();
      mutate(async () => {
        await api("/api/items", jsonWrite("POST", {status: "[ ]", type: "E", title: title.value.trim(),
          details: {from: [start.value], to: [end.value]}}, expected));
        return t.captured;
      });
    });
    $("detail-heading").textContent = t.createEvent;
    $("detail-error").textContent = "";
    $("detail-content").replaceChildren(detailFields(detailField(t.evTitle, title), detailField(t.evStart, start), detailField(t.evEnd, end)));
    $("detail-actions").replaceChildren(save);
    openDetailDialog(title);
  }

  const panelUpdates = new Map(), panelRequests = new Map(), panelViews = new Map();
  function preparePanelView(name, view, reset) {
    if (panelViews.get(name) === view) return;
    panelViews.set(name, view);
    panelUpdates.delete(name);
    const feedback = panelFeedback(name);
    if (feedback) {
      feedback.textContent = "";
      feedback.removeAttribute("data-failed");
    }
    reset?.();
  }
  function panelFeedback(name) { return $(name + "-zone")?.querySelector("[data-panel-feedback]"); }
  function panelSuccess(name, message = "") {
    const node = panelFeedback(name);
    if (!node) return;
    const stamp = fmt(t.updated, {time: hhmm(wallNow())});
    panelUpdates.set(name, stamp);
    node.textContent = message ? stamp + " · " + message : stamp;
    node.removeAttribute("data-failed");
  }
  function panelFailure(name, error) {
    const node = panelFeedback(name);
    if (!node) return;
    node.textContent = [panelUpdates.get(name), t.error + error.message].filter(Boolean).join(" · ");
    node.setAttribute("data-failed", "");
  }
  async function loadPanel(name, paths, render, onFirstFailure) {
    const token = Symbol();
    panelRequests.set(name, token);
    try {
      const data = await Promise.all(paths.map(readPath));
      if (token === panelRequests.get(name)) {
        render(...data);
        panelSuccess(name);
      }
      return true;
    } catch (error) {
      if (token !== panelRequests.get(name)) return true;
      if (!panelUpdates.has(name)) onFirstFailure?.();
      panelFailure(name, error);
      return false;
    }
  }
  function loadStatusPanel() {
    return loadPanel("status", ["/api/status?person=self&active=true"], renderStatus,
      () => { if (!statusLoaded) $("status-state").textContent = t.loadFailed; });
  }
  function loadTasksPanel(readCommandCenter = api) {
    const day = selectedDate(), sync = linkTasks && day !== today;
    preparePanelView("tasks", sync ? "date:" + day : "today:" + today, () => {
      note("tasks", t.loading);
      $("count-overdue").textContent = $("count-today").textContent = $("count-next").textContent = "";
    });
    if (sync) return loadPanel("tasks", [scopedList("/api/items?type=T&open_only=true")], list => {
      items = list.items || [];
      renderQuickActions();
      const due = items.filter(item => [item.details?.due || []].flat().some(value => String(value).slice(0, 10) === day));
      miniGraphs.set("tasks", {bars: [due.length], label: fmt(t.tasksOnDateCount, {date: day, n: due.length})});
      const title = heading(day);
      const ordered = taskHierarchy(due.map(item => ({item})), layout.taskHierarchy);
      $("tasks").replaceChildren(title, ...ordered.map(({item, depth}) =>
        indentTask(widgetItem(item, first(item, "due")), depth)));
      if (!due.length) $("tasks").append(heading(t.noDueOnDate));
      if (layout.views?.tasks === "board") boardify($("tasks"));
      $("count-overdue").textContent = $("count-today").textContent = $("count-next").textContent = "";
    }, () => note("tasks", t.loadFailed));
    const path = scoped("/api/command-center?date=" + today);
    return loadPanel("tasks", [() => readCommandCenter(path),
      scopedList("/api/items?type=T&open_only=true")], (model, list) => {
      items = list.items || [];
      renderQuickActions();
      renderTasks(model);
    }, () => note("tasks", t.loadFailed));
  }
  const calendarRange = (view = mode, day = selectedDate()) => view === "month" ? monthRange() :
    {from: day, to: view === "week" ? addDays(day, 6) : day};
  const calendarKey = (view, {from, to}) => view + ":" + from + ":" + to;
  function loadCalendarPanel(readAgenda = api) {
    const wanted = mode, day = selectedDate(), range = calendarRange(wanted, day);
    const key = calendarKey(wanted, range);
    preparePanelView("calendar", key);
    failedCalendar = "";
    if (shownCalendar !== key) renderTimeline();
    const agenda = (from, to) => () => readAgenda(scoped("/api/agenda?from=" + from + "&to=" + to));
    const paths = [agenda(range.from, range.to), scopedList("/api/items?type=E,T")];
    if (today < range.from || today > range.to) paths.push(agenda(today, addDays(today, 1)));
    else if (range.to === today) paths.push(agenda(today, addDays(today, 1)));
    return loadPanel("calendar", paths, (calendar, elist, agendaToday = calendar) => {
      eventItems = elist.items || [];
      const offset = clock?.offset ?? -new Date().getTimezoneOffset();
      events = dayMatches(agendaToday.records || [], today, offset, false, workspaceDayFormatter);
      alertEvents = [...events, ...dayMatches(agendaToday.records || [], addDays(today, 1), offset, false, workspaceDayFormatter)];
      const records = calendar.records || [];
      displayedDay = dayMatches(records, day, offset, false, workspaceDayFormatter);
      displayedActivity = wanted === "day" ? dayMatches(records, day, offset, true, workspaceDayFormatter) : [];
      displayedDate = day;
      calendarRevision = recordRevisions.get(calendar) || null;
      weekEvents = wanted !== "day" ? buildWeek(calendar.records || [], range.from, range.to, offset, workspaceDayFormatter) : [];
      loaded = true;
      nextFailed = false;
      shownCalendar = key;
      renderTimeline();
      updateNext(wallNow());
    }, () => {
      if (!loaded) { nextFailed = true; updateNext(wallNow()); }
      if (shownCalendar !== key) {
        failedCalendar = key;
        renderTimeline();
      }
    });
  }
  function attachPanelRefresh(name, refresh, attachTo = null) {
    const zone = $(name + "-zone"), actions = document.createElement("div"), status = document.createElement("span");
    actions.className = "desk-panel-refresh";
    status.className = "muted";
    status.dataset.panelFeedback = "";
    status.setAttribute("aria-live", "polite");
    const button = workspaceButton(t.refresh, async () => {
      if (busy() || button.hasAttribute("aria-busy")) return;
      button.setAttribute("aria-busy", "true");
      try { await refresh(); } finally {
        button.removeAttribute("aria-busy");
      }
    });
    button.setAttribute("aria-label", t.refresh + ": " + widgetTitle(name));
    actions.append(button, status);
    const container = attachTo || zone.querySelector(".zh");
    if (container) container.append(actions);
    else { actions.classList.add("desk-zone-refresh"); zone.append(actions); }
  }

  let commandTarget = null, expanded = null, deskCommandCatalog = [];
  let commandMarks = [], commandSearchRows = null, commandSort = "line", commandRunning = false;
  const commandViews = ["", "dashboard", "agenda", "timeline", "calendar", "focus", "review", "team", "stats", "graph"];
  const commandSorts = ["line", "time", "title", "type", "status", "source"];
  const commandStatus = {
    open: "[ ]", todo: "[ ]", active: "[/]", progress: "[/]", doing: "[/]", done: "[x]", complete: "[x]",
    dropped: "[-]", cancelled: "[-]", canceled: "[-]", deferred: "[>]", moved: "[>]", pending: "[?]"
  };

  function parseDeskCommand(typed, catalog) {
    const value = typed.trim();
    if (!value.startsWith("/")) return {name: "search", arg: value};
    const [, key = "", arg = ""] = /^\/([^\s]*)(?:\s+([\s\S]*))?$/.exec(value) || [];
    const name = key.toLowerCase();
    const entry = catalog.find(command => command.name === name || command.alias && command.alias === name) ??
      (name ? catalog.find(command => matchesDeskCommand(command, name)) : null);
    return {name: entry?.name ?? name, arg, terminalOnly: entry?.web === false};
  }
  function matchesDeskCommand(command, query) {
    let index = 0;
    for (const letter of command.name) if (letter === query[index]) index++;
    return command.alias === query || index === query.length;
  }
  function renderDeskCommandCatalog(query) {
    const box = $("desk-command-reference");
    box.replaceChildren();
    for (const command of deskCommandCatalog) {
      if (!matchesDeskCommand(command, query)) continue;
      const syntax = "/" + command.name + (command.usage ? " " + command.usage : "");
      const description = document.createElement("small");
      const alias = command.alias ? " · /" + command.alias : "";
      description.textContent = (command.web ? command.summary : t.terminalCommand) + alias;
      if (command.web) {
        const button = workspaceButton(syntax, () => {
          const input = $("desk-command-input");
          input.value = "/" + command.name + (command.usage ? " " : "");
          input.focus();
          box.hidden = true;
        });
        button.append(description);
        box.append(button);
      } else {
        const row = document.createElement("div");
        row.textContent = syntax;
        row.append(description);
        box.append(row);
      }
    }
    box.hidden = false;
    if (!box.childElementCount) box.textContent = t.commandInvalid;
  }
  function openDeskCommands(prefix = "") {
    if ($("desk").hasAttribute("data-private") || document.querySelector("dialog[open]:not(#desk-expanded-dialog)") ||
        commandRunning || busy()) return false;
    commandTarget = commandItem || focusItem;
    $("desk-command-target").textContent = commandMarks.length ? fmt(t.commandMarked, {n: commandMarks.length}) :
      commandTarget ? fmt(t.commandTarget, {title: commandTarget.title}) : t.commandHint;
    $("desk-command-error").textContent = "";
    $("desk-command-input").value = prefix;
    $("desk-command-reference").hidden = prefix !== "/";
    if (prefix === "/") renderDeskCommandCatalog("");
    $("desk-command-dialog").showModal();
    $("desk-command-input").focus();
    return true;
  }
  function initCommandWidget(zone) {
    const form = zone.querySelector("form"), input = form.elements.command;
    input.placeholder = t.commandHint;
    form.onsubmit = event => {
      event.preventDefault();
      const value = input.value.trim();
      if (!value || !openDeskCommands(value)) return;
      input.value = "";
      $("desk-command-form").requestSubmit();
    };
    form.querySelector("[data-command-list]").onclick = () => openDeskCommands("/");
  }
  function openCommandSearch(values) {
    const form = $("search-form");
    form.reset();
    for (const key of searchFields) form.elements[key].value = values[key] ?? "";
    updateSearchFilterCount();
    $("desk-command-dialog").close();
    showExpandedWidget("search", true);
    return submitDeskSearch(values);
  }
  function commandItemsQuery(values = searchQuery ?? {}) {
    return new URLSearchParams({...values, sort: commandSort});
  }
  function requireCommandWrite() {
    if (!writable) throw Error(t.readonly);
  }
  async function updateCommandItems(change, {remove = false, completeNow = false} = {}) {
    requireCommandWrite();
    const targets = commandMarks.length ? [...commandMarks] : [commandTarget];
    if (!targets.every(isEditable)) throw Error(t.chooseTarget);
    let expected = recordRevisions.get(targets[0]);
    if (!expected || !targets.every(item => recordRevisions.get(item) === expected)) throw Error(t.noRevision);
    // Updating a record may change its length, so also preserve line-based
    // addresses for records below the cursor during multi-item updates.
    targets.sort((a, b) => b.line - a.line);
    $("desk-command-dialog").close();
    await mutate(async () => {
      commandMarks = [];
      let saved = 0;
      try {
        for (const item of targets) {
          const path = pathFor(item), repeating = completeNow && item.id && item.details?.repeat?.length;
          const body = {status: item.status, type: item.type, title: item.title, details: item.details || {}, ...change(item)};
          const result = await api(repeating ? path + "/complete" : path, remove ?
            {method: "DELETE", expectedRevision: expected} :
            jsonWrite(repeating ? "POST" : "PUT", repeating ? {done_at: first(body, "done")} : body, expected));
          saved++;
          if (sameRef(itemRef(item), itemRef(commandItem))) commandItem = remove ? null : result.item ?? null;
          // Chain the revision returned by each successful write. A concurrent edit stops the batch.
          expected = recordRevisions.get(result);
          if (!expected && saved < targets.length) throw Error(t.noRevision);
        }
      } catch (error) {
        throw Error(saved ? fmt(t.commandPartial, {n: saved, error: error.message}) : error.message);
      }
      return fmt(t.commandUpdated, {n: saved});
    });
    if (searchQuery && !widgetVisible("search")) commandSearchRows = null;
  }
  function commandDetailChange(key, value) {
    return updateCommandItems(item => {
      if (value) return {details: {...item.details, [key]: [value]}};
      const details = {...item.details};
      delete details[key];
      return {details};
    });
  }
  async function exportDeskItems(format) {
    if (!["csv", "json", "markdown", "life"].includes(format)) throw Error(t.commandExportUsage);
    const query = commandItemsQuery(), day = new Date().toISOString().slice(0, 10);
    if (format === "life") {
      const response = await fetch("/api/items/export?" + query, {cache: "no-store"});
      if (!response.ok) throw Error(t.requestFailed);
      const count = Number(response.headers.get("X-Lifetxt-Count"));
      if (!Number.isSafeInteger(count) || count <= 0) throw Error(t.searchEmpty);
      WebItemsExport.download(await response.blob(), "lifetxt-filtered-" + day + ".txt");
      return;
    }
    const {items = []} = await api("/api/items?" + query);
    if (!items.length) throw Error(t.searchEmpty);
    const {blob, extension} = WebItemsExport.serialize(items, format, detailsText);
    WebItemsExport.download(blob, "lifetxt-items-" + day + "." + extension);
  }
  async function runDeskCommand(event) {
    event.preventDefault();
    if (pending || timerBusy || commandRunning) return;
    const input = $("desk-command-input"), dialog = $("desk-command-dialog"), error = $("desk-command-error");
    const {name, arg, terminalOnly} = parseDeskCommand(input.value, deskCommandCatalog);
    const target = commandMarks[0] || commandTarget;
    const goToView = view => location.assign("/?" + new URLSearchParams({lang, ...(view ? {view} : {})}));
    const send = (path, body, expected) => {
      requireCommandWrite();
      dialog.close();
      return mutate(() => api(path, jsonWrite("POST", body, expected)));
    };
    error.textContent = "";
    commandRunning = true;
    try {
      if (terminalOnly) throw Error(t.terminalCommand);
      switch (name) {
        case "":
        case "help":
          renderDeskCommandCatalog(arg.replace(/^\//, "").toLowerCase());
          break;
        case "view": {
          const view = ["all", "items"].includes(arg.toLowerCase()) ? "" : arg.toLowerCase();
          if (!commandViews.includes(view)) throw Error(t.commandViewUsage);
          goToView(view);
          break;
        }
        case "stats":
          goToView("stats");
          break;
        case "search":
          await openCommandSearch(searchValues({q: arg}));
          break;
        case "next":
          await openCommandSearch({status: "[ ]"});
          break;
        case "project":
        case "context":
        case "tag":
          await openCommandSearch(arg ? {q: name + ":" + (name === "tag" ? arg.replace(/^#/, "") : arg)} : {});
          break;
        case "sort":
          if (!commandSorts.includes(arg.toLowerCase())) throw Error(t.commandSortUsage);
          commandSort = arg.toLowerCase();
          await openCommandSearch(searchQuery ?? {});
          break;
        case "clear":
          commandMarks = [];
          commandSort = "line";
          await openCommandSearch({});
          break;
        case "goto": {
          if (!arg) throw Error(t.commandGotoUsage);
          const item = (await api("/api/items/id/" + encodeURIComponent(arg))).item;
          if (!dialog.open) return;
          dialog.close();
          showReferencedItem(item);
          break;
        }
        case "detail":
          if (!target) throw Error(t.chooseTarget);
          dialog.close();
          showReferencedItem(target);
          break;
        case "mark": {
          const action = arg.toLowerCase();
          if (action !== "all" && action !== "none") throw Error(t.commandMarkUsage);
          if (action === "none") commandMarks = [];
          else {
            const query = commandItemsQuery();
            if (searchQuery) query.set("limit", String(searchLimit));
            const rows = commandSearchRows ?? (await api("/api/items?" + query)).items ?? [];
            if (!dialog.open) return;
            commandMarks = rows.filter(isEditable);
          }
          $("desk-command-target").textContent = fmt(t.commandMarked, {n: commandMarks.length});
          break;
        }
        case "done":
          await updateCommandItems(item => ({status: "[x]", details: {...item.details, done: [nowStamp()]}}), {completeNow: true});
          break;
        case "status": {
          const status = commandStatus[arg.toLowerCase()] ?? arg;
          if (!searchStatuses.includes(status)) throw Error(t.commandStatusUsage);
          await updateCommandItems(() => ({status}));
          break;
        }
        case "set": {
          const [, key, value = ""] = /^(\S+)(?:\s+([\s\S]*))?$/.exec(arg) || [];
          if (!key) throw Error(t.commandSetUsage);
          await commandDetailChange(key, value);
          break;
        }
        case "due": {
          requireCommandWrite();
          const due = arg ? (await api("/api/shorthand/parse", jsonWrite("POST", {date: arg}))).date : "";
          if (dialog.open) await commandDetailChange("due", due);
          break;
        }
        case "assign":
          await commandDetailChange("assignee", arg);
          break;
        case "add":
          requireCommandWrite();
          if (!arg) {
            dialog.close();
            showExpandedWidget("capture", true);
            $("capture-text").focus();
          } else await send("/api/items/capture", {text: arg, expected_source_revision: rawRevision(revision)}, revision);
          break;
        case "delete":
          if (arg.toLowerCase() !== "yes") throw Error(t.commandDeleteUsage);
          await updateCommandItems(() => ({}), {remove: true});
          break;
        case "state": {
          const [, state = "", title = ""] = /^(\S+)(?:\s+([\s\S]*))?$/.exec(arg) || [];
          await send("/api/status", !state || state.toLowerCase() === "end" ? {end: true} : {state, title}, statusRevision);
          break;
        }
        case "now": {
          const data = await api("/api/status?active=true");
          if (!dialog.open) return;
          const active = (data.records || []).filter(row => row.active);
          dialog.close();
          say(active.map(row => [row.person, row.state, row.from].filter(Boolean).join(" · ")).join(" / ") || t.commandNoPresence);
          break;
        }
        case "timer": {
          const action = arg.toLowerCase() || "status";
          if (!["status", "start", "pause", "resume", "stop", "cancel"].includes(action)) throw Error(t.timerUsage);
          if (action !== "status") requireCommandWrite();
          const state = await readSharedTimer();
          if (!dialog.open) return;
          if (action === "status") {
            dialog.close();
            say(state.running ? [state.title || state.id, state.elapsed].filter(Boolean).join(" · ") : t.noTimer);
          } else {
            const item = action === "start" ? target : {id: state.id};
            await changeSharedTimer(action, item, state);
            if (dialog.open) dialog.close();
          }
          break;
        }
        case "export":
          await exportDeskItems(arg.toLowerCase() || "markdown");
          if (dialog.open) { dialog.close(); say(t.commandDownload); }
          break;
        case "reload":
          dialog.close();
          await refreshDesk(true);
          break;
        case "theme": {
          const dark = theme === "dark" || (theme === "auto" && matchMedia("(prefers-color-scheme: dark)").matches);
          const wanted = arg.toLowerCase() || (dark ? "light" : "dark");
          if (!THEMES.includes(wanted)) throw Error(t.commandThemeUsage);
          applyTheme(wanted);
          try { storeDeskPreference("desk-theme", theme); } catch (_) {}
          dialog.close();
          break;
        }
        default:
          throw Error(t.commandInvalid);
      }
    } catch (cause) {
      if (dialog.open) error.textContent = cause.message;
      else say(cause.message, true);
    } finally { commandRunning = false; }
  }
  function setShareView(on) {
    if (on) for (const dialog of document.querySelectorAll("dialog[open]")) dialog.close();
    $("desk").toggleAttribute("data-private", on);
    syncRotations();
    if (on) clearUndo();
    renderAlerts();
    $("desk-privacy").textContent = on ? t.privacyExit : t.privacy;
    $("desk-privacy").setAttribute("aria-pressed", String(on));
    try { sessionStorage.setItem("desk-share-view", on ? "1" : "0"); } catch (_) {}
  }
  let expandedTrigger = null;
  function showExpandedWidget(name, fromCopy = false) {
    const zone = $(name + "-zone"), dialog = $("desk-expanded-dialog");
    if (!zone || expanded === name || (zone.hidden && !fromCopy)) return;
    const switching = dialog.open;
    if (!switching) expandedTrigger = document.activeElement;
    expanded = name;
    if (switching) applyLayout();
    zone.hidden = false;
    zone.removeAttribute("data-compact");
    $("desk-expanded-title").textContent = widgetTitle(name);
    $("desk-expanded-content").append(zone);
    if (switching) $("desk-expanded-close").focus();
    else dialog.showModal();
  }
  function renderHeaderTools() {
    const profiles = $("desk-profiles"), expand = $("desk-expand");
    profiles.replaceChildren(new Option(t.savedLayouts, ""), ...namedLayouts.map(entry => new Option(entry.name, entry.name)));
    profiles.hidden = !namedLayouts.length;
    const choices = layout.cols.flat().filter(name => blockAvailable(name) && !layout.hidden.includes(name));
    expand.replaceChildren(new Option(t.expandWidget, ""), ...choices.map(name => new Option(widgetTitle(name), name)));
    expand.disabled = !choices.length;
  }
  function loadNamedLayout(name, focus) {
    const entry = namedLayouts.find(candidate => candidate.name === name);
    if (entry) replaceEditorLayout(entry.layout, focus, name, entry);
  }
  function applyProfileAppearance(entry) {
    if (THEMES.includes(entry?.theme)) {
      applyTheme(entry.theme);
      try { storeDeskPreference("desk-theme", entry.theme); } catch (_) {}
    }
    if (deskDisplayModes.includes(entry?.display)) {
      displayPreference = entry.display;
      saveLocalJson("desk-display-mode", displayPreference);
      expandedToFit.clear();
    }
  }
  function initWorkspace() {
    pinnedRefs = savedRefs("desk-pinned-items");
    recentRefs = savedRefs("desk-recent-items");
    focusRef = itemRef(localJson("desk-focus-item", null));
    linkTasks = localJson("desk-link-tasks", false) === true;
    linkDeadlines = localJson("desk-link-deadlines", false) === true;
    $("desk-link-tasks").checked = linkTasks;
    $("desk-link-deadlines").checked = linkDeadlines;
    $("desk-date").value = today;
    $("desk-date").onchange = event => {
      selectDeskDate(event.target.value || today);
      setMode("day");
    };
    $("desk-link-tasks").onchange = event => {
      linkTasks = event.target.checked;
      saveLocalJson("desk-link-tasks", linkTasks);
      loadTasksPanel();
    };
    $("desk-link-deadlines").onchange = event => {
      linkDeadlines = event.target.checked;
      saveLocalJson("desk-link-deadlines", linkDeadlines);
      loadInfoPanel("deadlines");
    };
    $("desk-focus-choose").onclick = chooseFocusTask;
    $("desk-focus-clear").onclick = () => setFocusItem(null);
    $("desk-subtask-form").onsubmit = createSubtask;
    initPomodoroLengths();
    $("desk-pomo-stop").onclick = () => {
      if (!checkPomodoro()) setPomodoro({phase: "focus", until: 0, remaining: 0, stopped: true});
    };
    const state = localJson("desk-pomodoro", null);
    if (state && Object.hasOwn(pomoDefaults, state.phase) && [state.until, state.remaining].every(n => Number.isFinite(n) && n >= 0)) {
      const duration = Number.isFinite(state.duration) && state.duration > 0 ? state.duration : pomoDuration(state.phase);
      setPomodoro({...state, duration});
    } else setPomodoro(pomo);
    initElapsedWidget();
    initCommandWidget($("commands-zone"));
    $("desk-commands").onclick = () => openDeskCommands();
    $("desk-command-input").placeholder = t.commandHint;
    $("desk-command-close").onclick = () => $("desk-command-dialog").close();
    $("desk-command-form").onsubmit = runDeskCommand;
    $("desk-command-input").oninput = event => {
      const typed = event.target.value;
      if (/^\/[^\s]*$/.test(typed)) renderDeskCommandCatalog(typed.slice(1).toLowerCase());
      else $("desk-command-reference").hidden = true;
    };
    api("/api/commands").then(data => {
      deskCommandCatalog = Array.isArray(data.commands) ? data.commands : [];
      $("desk-command-list").replaceChildren(...deskCommandCatalog.filter(command => command.web).flatMap(command =>
        [command.name, command.alias].filter(Boolean).map(name => new Option("/" + name + (command.usage ? " " : "")))));
      const input = $("desk-command-input");
      if ($("desk-command-dialog").open && /^\/[^\s]*$/.test(input.value)) renderDeskCommandCatalog(input.value.slice(1).toLowerCase());
    }).catch(() => {});
    document.addEventListener("keydown", event => {
      if (event.defaultPrevented || event.isComposing || $("desk").hasAttribute("data-private") ||
          document.querySelector("dialog[open]") || busy()) return;
      const shortcut = (event.ctrlKey || event.metaKey) && !event.altKey && event.key.toLowerCase() === "k";
      const slash = event.key === "/" && !event.ctrlKey && !event.metaKey && !event.altKey &&
        !event.target.closest("input, select, textarea, [contenteditable]");
      if (shortcut || slash) {
        event.preventDefault();
        openDeskCommands(slash ? "/" : "");
      }
    });
    $("desk-privacy").onclick = () => setShareView(!$("desk").hasAttribute("data-private"));
    $("desk-profiles").setAttribute("aria-label", t.savedLayouts);
    $("desk-profiles").onchange = event => loadNamedLayout(event.target.value);
    $("desk-expand").setAttribute("aria-label", t.expandWidget);
    $("desk-expand").onchange = event => {
      showExpandedWidget(event.target.value);
      event.target.value = "";
    };
    $("desk-expanded-close").onclick = () => $("desk-expanded-dialog").close();
    $("desk-expanded-dialog").onclose = () => {
      if (!expanded) return;
      expanded = null;
      applyLayout();
      if (!$("desk").hasAttribute("data-private")) {
        const target = [expandedTrigger, $("desk-expand"), $("desk-more"), $("layout-open")]
          .find(node => node?.getClientRects().length);
        target?.focus({preventScroll: true});
      }
      expandedTrigger = null;
    };
    attachPanelRefresh("calendar", loadCalendarPanel, $("desk-date-controls"));
    attachPanelRefresh("tasks", () => loadTasksPanel());
    const refreshSearch = workspaceButton(t.refresh, () => loadSearch());
    refreshSearch.id = "desk-refresh-search";
    refreshSearch.disabled = !searchQuery;
    refreshSearch.setAttribute("aria-label", t.refresh + ": " + t.searchTitle);
    $("search-zone").querySelector(".zh").append(refreshSearch);
    attachPanelRefresh("status", loadStatusPanel);
    attachPanelRefresh("focuswork", loadFocus);
    attachPanelRefresh("bookmarks", loadBookmarks);
    for (const name of INFORMATION) attachPanelRefresh(name, () => loadInfoPanel(name));
    $("desk-review-period").onchange = () => loadInfoPanel("review");
    for (const [name, view] of [["inbox", "today"], ["review", "review"], ["statistics", "stats"]]) {
      $("desk-open-" + name).href = "/?view=" + view + "&lang=" + lang + (name === "inbox" ? "#today-inbox" : "");
    }
  }
  function restoreShareView() {
    try { if (sessionStorage.getItem("desk-share-view") === "1") setShareView(true); } catch (_) {}
  }

  function translate() {
    document.title = "life.txt " + t.title;
    document.querySelectorAll("[data-i18n]").forEach(n => { if (t[n.dataset.i18n]) n.textContent = t[n.dataset.i18n]; });
    document.querySelectorAll("[data-i18n-label]").forEach(n => n.setAttribute("aria-label", t[n.dataset.i18nLabel]));
    document.querySelectorAll("[data-i18n-placeholder]").forEach(n => { n.placeholder = t[n.dataset.i18nPlaceholder] || n.placeholder; });
  }
  function localReason(r) {
    if (!r || lang !== "ja") return r;
    if (r === "due today") return t.reasonToday;
    const m = /^(\d+) days? overdue$/.exec(r);
    return m ? fmt(t.reasonOverdue, {n: m[1]}) : r;
  }
  let sayTimer = null;
  function say(text, sticky) { $("feedback").textContent = text || ""; clearTimeout(sayTimer); if (text && !sticky) sayTimer = setTimeout(() => { $("feedback").textContent = ""; }, 3000); }
  // One write at a time: it stays pending until the screen shows its result.
  function busy() { if (pending) say(t.busy, true); return pending; }

  function responseRevision(response) {
    const token = response.headers.get("X-Lifetxt-Revision");
    return response.headers.get("ETag") || (token ? '"' + token + '"' : null);
  }
  async function api(path, options = {}) {
    const {expectedRevision, ...init} = options;
    if (["POST", "PUT", "PATCH", "DELETE"].includes((init.method || "GET").toUpperCase())) {
      // Any later write makes the offered undo obsolete (a preview writes nothing).
      if (path !== "/api/quick/resolve") clearUndo();
      // An explicit snapshot is never upgraded by discovery or background reads.
      if (expectedRevision === undefined && !revision) await api("/api/revision");
      const expected = expectedRevision === undefined ? revision : expectedRevision;
      if (!expected) throw Error(t.noRevision);
      const headers = new Headers(init.headers || {});
      headers.set("If-Match", expected);
      init.headers = headers;
    }
    const response = await fetch(path, init);
    const raw = await response.text();
    let data = {};
    try { data = raw ? JSON.parse(raw) : {}; } catch (_) {}
    if (!response.ok) {
      // Other 409 responses (unsupported format, invalid file) keep their own message.
      const detail = data.detail && typeof data.detail === "object" ? data.detail : data;
      const stale = response.status === 409 && !/^(UNSUPPORTED_|VALIDATION_)/.test(detail.error || "");
      const message = detail.error === "CONTEXT_UNAVAILABLE" ? t[detail.reason] || t.contextUnavailable
        : detail.message || (typeof data.detail === "string" ? data.detail : "");
      const error = Error(stale ? t.conflict : response.status === 428 ? t.noRevision : message || t.requestFailed);
      error.status = response.status;
      throw error;
    }
    const token = responseRevision(response);
    if (token) revision = token;
    recordRevisions.set(data, token);
    for (const item of [...(data.items || []), ...(data.item ? [data.item] : [])]) recordRevisions.set(item, token);
    return data;
  }
  const pathFor = i => i.id ? "/api/items/id/" + encodeURIComponent(i.id) : i.line && i.editable ? "/api/items/" + encodeURIComponent(i.line) : null;

  // ---- Display scope: one area or saved view for the daily blocks ----
  const scopeKey = "desk-scope";
  let scope = null;
  const readPath = path => typeof path === "function" ? path() : api(path);
  const scoped = path => scope
    ? path + (path.includes("?") ? "&" : "?") + scope.kind + "=" + encodeURIComponent(scope.name) : path;
  function areaOf(item, projects) {
    const own = [].concat(item.details?.area ?? []);
    const area = own.length ? own[0]
      : projects.get([].concat(item.details?.project ?? []).find(name => projects.has(name)));
    return String(area || "(unassigned)");
  }
  async function scopeMembers(selected) {
    if (selected.kind === "saved_view") {
      const view = await api("/api/saved-views/" + encodeURIComponent(selected.name));
      const keys = new Set((view.items || []).map(itemLocation));
      return item => keys.has(itemLocation(item));
    }
    const data = await api("/api/areas");
    const projects = new Map((data.areas || []).flatMap(row => (row.projects || []).map(name => [name, row.name])));
    return item => areaOf(item, projects) === selected.name;
  }
  // /api/items has no scope parameter, so the list is narrowed here.
  function scopedList(path) {
    const selected = scope;
    if (!selected) return path;
    return async () => {
      const [list, member] = await Promise.all([api(path), scopeMembers(selected)]);
      const narrowed = (list.items || []).filter(member);
      // The records keep their revision; the narrowed list carries the same one.
      return {...list, items: narrowed};
    };
  }
  const scopeName = value => value.kind === "area" && value.name === "(unassigned)" ? t.scopeUnassigned : value.name;
  function renderScopeNote() {
    const line = $("scope-note");
    line.hidden = !scope;
    line.textContent = scope ? fmt(t.scopeNote, {name: scopeName(scope)}) : "";
    $("desk-scope").title = line.textContent || t.scopeLabel;
    $("desk-scope").toggleAttribute("data-active", Boolean(scope));
  }
  function selectScope(next) {
    scope = next;
    saveLocalJson(scopeKey, scope);
    renderScopeNote();
    clearUndo();
    // Nothing read for the previous scope may stay on screen under the new one.
    panelUpdates.clear();
    panelViews.clear();
    dateTargetResults.clear();
    dateTargetRequests.clear();
    delete copySourceArgs.habits;
    delete copySourceArgs.summary;
    items = []; events = []; alertEvents = []; loaded = false; shownCalendar = ""; failedCalendar = ""; nextFailed = false; attentionData = null;
    delete $("attention-feedback").dataset.lastUpdated;
    for (const name of new Set(["tasks", "attention", ...INFORMATION, ...deadlineWidgets()])) note(name, t.loading);
    for (const name of RECORD_WIDGET_NAMES) $("count-" + name).hidden = true;
    for (const name of ["overdue", "today", "next", "habits", "messages", "deadlines"]) $("count-" + name).textContent = "";
    renderTimeline();
    updateNext(wallNow());
    load();
  }
  async function initScope() {
    const control = $("desk-scope");
    const saved = localJson(scopeKey, null);
    if (["area", "saved_view"].includes(saved?.kind) && typeof saved.name === "string") scope = saved;
    const [areas, views] = await Promise.all([
      api("/api/areas").then(data => data.areas || [], () => null),
      api("/api/saved-views").then(data => data.views || [], () => null)
    ]);
    const choices = [];
    control.replaceChildren(new Option(t.scopeAll, ""));
    for (const [kind, label, rows] of [["area", t.scopeAreas, areas], ["saved_view", t.scopeViews, views]]) {
      if (!rows?.length) continue;
      const group = document.createElement("optgroup");
      group.label = label;
      for (const row of rows) {
        const value = {kind, name: String(row.name)};
        group.append(new Option(scopeName(value), String(choices.push(value) - 1)));
      }
      control.append(group);
    }
    const chosen = () => scope
      ? String(choices.findIndex(value => value.kind === scope.kind && value.name === scope.name)) : "";
    if (scope && chosen() === "-1") {
      if (scope.kind === "area" ? areas : views) {
        scope = null;
        say(t.scopeMissing, true);
      } else {
        // The list could not be read; keep the choice and let the blocks report errors.
        control.append(new Option(scopeName(scope), String(choices.push(scope) - 1)));
      }
    }
    control.value = chosen();
    control.setAttribute("aria-label", t.scopeLabel);
    control.disabled = false;
    control.onchange = () => {
      if (busy()) { control.value = chosen(); return; }
      selectScope(control.value === "" ? null : choices[Number(control.value)]);
    };
    renderScopeNote();
  }

  // ---- Undo of the last one-tap change ----
  let undoEntry = null, undoTimer = null;
  function clearUndo() {
    undoEntry = null;
    clearTimeout(undoTimer);
    $("desk-undo").hidden = true;
    $("desk-undo").replaceChildren();
  }
  async function saveWithUndo(item, body) {
    const before = JSON.parse(JSON.stringify(
      {status: item.status, type: item.type, title: item.title, details: item.details || {}}));
    const result = await api(pathFor(item), jsonWrite("PUT", body, recordRevisions.get(item) || null));
    const saved = result.item, revision = saved && recordRevisions.get(saved);
    if (!revision || $("desk").hasAttribute("data-private")) return;
    // Only this revision may be restored: the server refuses after any other update.
    undoEntry = {path: pathFor(saved), revision, before};
    const text = document.createElement("span");
    text.textContent = fmt(t.undoOffer, {title: before.title});
    $("desk-undo").replaceChildren(text, workspaceButton(t.undo, runUndo));
    $("desk-undo").hidden = false;
    undoTimer = setTimeout(clearUndo, 30000);
  }
  function runUndo() {
    const entry = undoEntry;
    if (!entry || busy()) return;
    mutate(async () => {
      try { await api(entry.path, jsonWrite("PUT", entry.before, entry.revision)); }
      catch (error) { throw error.message === t.conflict ? Error(t.undoStale) : error; }
      return t.undone;
    });
  }

  // ---- Time alerts: off until chosen in this browser ----
  const alertSettingsKey = "desk-alerts", alertSeenKey = "desk-alerted";
  const alertKinds = ["event", "pomodoro", "reminder"];
  let alerts = {events: false, leads: [10], pomodoro: false, reminders: false, sound: false, system: false,
    channels: {}, quiet: {enabled: false, start: "22:00", end: "07:00"}};
  let alertList = [], alerted = new Set(), audio = null;
  let reminderAt = 0, reminderBusy = false, reminderFailed = false;
  function parseAlertLeads(value) {
    const parts = Array.isArray(value) ? value : String(value).split(/[,、]/).map(v => v.trim());
    if (!parts.length || parts.length > 8 || parts.some(v => (typeof v !== "number" && !/^\d+$/.test(v)) || !Number.isInteger(Number(v)) || Number(v) < 0 || Number(v) > 1440)) return null;
    return [...new Set(parts.map(Number))].sort((a, b) => b - a);
  }
  function validAlertTime(value) { return typeof value === "string" && /^([01]\d|2[0-3]):[0-5]\d$/.test(value); }
  function inAlertQuiet(now) {
    const {enabled, start, end} = alerts.quiet;
    if (!enabled || start === end) return false;
    const time = hhmm(now);
    return start < end ? time >= start && time < end : time >= start || time < end;
  }
  function readAlerts(value) {
    const next = {...alerts};
    for (const key of ["events", "pomodoro", "reminders", "sound", "system"]) next[key] = value?.[key] === true;
    next.leads = parseAlertLeads(value?.leads) || parseAlertLeads([value?.lead ?? 10]) || [10];
    next.channels = Object.fromEntries(alertKinds.map(kind => [kind, {
      sound: typeof value?.channels?.[kind]?.sound === "boolean" ? value.channels[kind].sound : next.sound,
      system: typeof value?.channels?.[kind]?.system === "boolean" ? value.channels[kind].system : next.system
    }]));
    next.quiet = {enabled: value?.quiet?.enabled === true && validAlertTime(value?.quiet?.start) &&
      validAlertTime(value?.quiet?.end) && value.quiet.start !== value.quiet.end,
      start: validAlertTime(value?.quiet?.start) ? value.quiet.start : "22:00",
      end: validAlertTime(value?.quiet?.end) ? value.quiet.end : "07:00"};
    return next;
  }
  function alertChannel(kind, channel) {
    return kind === "test" ? alertKinds.some(k => alerts.channels[k]?.[channel]) : alerts.channels[kind]?.[channel] === true;
  }
  function prepareSound(force = false) {
    if (!force && !alertKinds.some(k => alertChannel(k, "sound"))) return;
    try {
      audio = audio || new AudioContext();
      if (audio.state === "suspended") audio.resume().catch(() => {});
    } catch (_) {}
  }
  function playSound(force = false) {
    if (!audio) return;
    try {
      const tone = audio.createOscillator(), gain = audio.createGain();
      tone.frequency.value = 880; gain.gain.value = .12;
      tone.connect(gain).connect(audio.destination);
      tone.start(); tone.stop(audio.currentTime + .35);
    } catch (_) {}
  }
  // The share view shows the kind of alert, never its title.
  function alertText(entry) {
    const kind = t.alertKinds[entry.kind];
    return $("desk").hasAttribute("data-private") ? kind : kind + ": " + entry.title;
  }
  function renderAlerts() {
    const box = $("desk-alerts");
    box.replaceChildren(...alertList.map(entry => {
      const row = document.createElement("div"), text = document.createElement("span");
      text.textContent = alertText(entry);
      row.append(text, workspaceButton(t.alertDismiss, () => {
        alertList = alertList.filter(other => other !== entry);
        renderAlerts();
      }));
      return row;
    }));
    box.hidden = !alertList.length;
  }
  function raiseAlert(key, kind, title) {
    if (alerted.has(key)) return;
    alerted.add(key);
    alerted = new Set([...alerted].slice(-200));
    try { sessionStorage.setItem(alertSeenKey, JSON.stringify([...alerted])); } catch (_) {}
    const entry = {kind, title};
    alertList = [...alertList, entry].slice(-4);
    renderAlerts();
    const quiet = kind !== "test" && inAlertQuiet(wallNow());
    if (!quiet && alertChannel(kind, "sound")) playSound();
    if (!quiet && alertChannel(kind, "system") && window.Notification?.permission === "granted") {
      try { new Notification("life.txt " + t.title, {body: alertText(entry), tag: key}); } catch (_) {}
    }
  }
  async function checkReminders() {
    if (reminderBusy || Date.now() - reminderAt < 30000) return;
    reminderBusy = true;
    reminderAt = Date.now();
    try {
      // A plain read: background polling must not replace the displayed revision.
      const response = await fetch("/api/notifications?limit=20");
      if (!response.ok) throw Error(String(response.status));
      const data = await response.json();
      reminderFailed = false;
      if (!alerts.reminders) return;
      for (const record of data.records || []) {
        raiseAlert("reminder:" + record.notification_id, "reminder", record.title);
      }
    } catch (_) { reminderFailed = true; }
    finally { reminderBusy = false; }
  }
  function checkAlerts() {
    checkPomodoro();
    if (alerts.reminders) checkReminders();
    if (!alerts.events || !loaded) return;
    const now = wallNow();
    for (const event of alertEvents) {
      if (!event.time || !["E", "R"].includes(event.kind)) continue;
      const minutes = (Date.parse(event.start + "Z") - now.getTime()) / 60000;
      for (const lead of alerts.leads) {
        if (minutes <= lead && minutes > lead - 1) {
          const identity = event.record.id || event.title;
          raiseAlert("event:" + identity + ":" + event.start + ":" + lead, "event", event.time + " " + event.title);
        }
      }
    }
  }
  function renderAlertSettings() {
    const status = document.createElement("p");
    status.className = "muted";
    status.setAttribute("role", "status");
    status.textContent = alerts.reminders && reminderFailed ? t.alertUnavailable : t.alertNote;
    const save = () => saveLocalJson(alertSettingsKey, alerts);
    const toggle = (key, label) => {
      const input = detailInput("desk-alert-" + key, "checkbox", "on");
      input.checked = alerts[key];
      input.onchange = async () => {
        alerts[key] = input.checked;
        if (key === "system" && input.checked) {
          let permission = "denied";
          try { permission = await Notification.requestPermission(); } catch (_) {}
          if (permission !== "granted") {
            alerts.system = input.checked = false;
            status.textContent = t.alertDenied;
          }
        }
        save();
        prepareSound();
        if (key === "reminders" && input.checked) {
          reminderAt = 0;
          await checkReminders();
          status.textContent = reminderFailed ? t.alertUnavailable : t.alertNote;
        }
        checkAlerts();
      };
      const field = detailField(label, input);
      field.classList.add("check");
      return field;
    };
    const leads = detailInput("desk-alert-leads", "text", alerts.leads.join(", "));
    leads.onchange = () => {
      const parsed = parseAlertLeads(leads.value);
      if (!parsed) { leads.value = alerts.leads.join(", "); status.textContent = t.alertInvalid; return; }
      alerts.leads = parsed; leads.value = parsed.join(", "); save(); checkAlerts();
      status.textContent = t.alertNote;
    };
    const channels = document.createElement("fieldset"), legend = document.createElement("legend");
    legend.textContent = t.alertChannels; channels.append(legend);
    for (const kind of alertKinds) {
      const row = document.createElement("div"), name = document.createElement("strong");
      name.textContent = t.alertKinds[kind]; row.append(name);
      for (const channel of ["sound", "system"]) {
        const input = detailInput("desk-alert-" + kind + "-" + channel, "checkbox", "on");
        input.checked = alertChannel(kind, channel);
        input.onchange = async () => {
          if (channel === "system" && input.checked) {
            let permission = "denied";
            try { permission = await Notification.requestPermission(); } catch (_) {}
            if (permission !== "granted") { input.checked = false; status.textContent = t.alertDenied; }
          }
          alerts.channels[kind][channel] = input.checked;
          save(); prepareSound();
        };
        const field = detailField(channel === "sound" ? t.alertSound : t.alertSystem, input);
        field.classList.add("check"); row.append(field);
      }
      channels.append(row);
    }
    const quiet = document.createElement("fieldset"), quietLegend = document.createElement("legend");
    quietLegend.textContent = t.alertQuiet; quiet.append(quietLegend);
    const enabled = detailInput("desk-alert-quiet", "checkbox", "on"); enabled.checked = alerts.quiet.enabled;
    const start = detailInput("desk-alert-quiet-start", "time", alerts.quiet.start);
    const end = detailInput("desk-alert-quiet-end", "time", alerts.quiet.end);
    const updateQuiet = () => {
      const valid = validAlertTime(start.value) && validAlertTime(end.value) && start.value !== end.value;
      if (!valid && enabled.checked) { status.textContent = t.alertInvalidTime; enabled.checked = false; }
      alerts.quiet = {enabled: enabled.checked, start: valid ? start.value : alerts.quiet.start,
        end: valid ? end.value : alerts.quiet.end};
      start.disabled = end.disabled = !enabled.checked; save();
    };
    enabled.onchange = start.onchange = end.onchange = updateQuiet;
    start.disabled = end.disabled = !enabled.checked;
    quiet.append(detailField(t.alertQuiet, enabled), detailField(t.alertQuietStart, start), detailField(t.alertQuietEnd, end));
    $("desk-alert-content").replaceChildren(toggle("events", t.alertEvents), detailField(t.alertLead, leads),
      toggle("pomodoro", t.alertPomodoro), toggle("reminders", t.alertReminders), channels, quiet, status,
      workspaceButton(t.alertTest, () => {
        prepareSound();
        $("layout-dialog").close();
        raiseAlert("test:" + Date.now(), "test", t.alertsTitle);
      }));
  }
  function initAlerts() {
    alerts = readAlerts(localJson(alertSettingsKey, null));
    try { alerted = new Set(JSON.parse(sessionStorage.getItem(alertSeenKey)) || []); } catch (_) {}
    // Browsers allow sound only after the page has been used.
    document.addEventListener("pointerdown", () => prepareSound([...elapsedWidgets.values()].some(widget => widget.soundArmed())));
    setInterval(checkAlerts, einkProfile ? 30000 : 5000);
  }

  function initDeskViewport() {
    const viewport = window.visualViewport;
    if (!viewport) return;
    const touch = matchMedia("(any-pointer: coarse)"), body = document.body;
    const mobileDesk = matchMedia("(max-width: 720px) and (any-pointer: coarse)");
    const cols = $("cols"), pinnedBottom = new WeakMap();
    let frame = null, revealFocus = false;
    const nearBottom = scroller => scroller.scrollHeight - scroller.clientHeight - scroller.scrollTop <=
      Math.max(8, Math.min(32, scroller.clientHeight * 0.025));
    document.addEventListener("scroll", event => {
      const scroller = event.target;
      if (scroller === cols || scroller?.matches?.("#cols .col")) {
        pinnedBottom.set(scroller, nearBottom(scroller));
      }
    }, true);
    const keepBottomOnResize = new ResizeObserver(entries => {
      if (!mobileDesk.matches) return;
      for (const {target} of entries) {
        const scrollers = target === cols ? [cols, ...cols.querySelectorAll(".col")] : [target];
        for (const scroller of scrollers) {
          if (!pinnedBottom.get(scroller)) continue;
          requestAnimationFrame(() => {
            if (!mobileDesk.matches || !pinnedBottom.get(scroller)) return;
            scroller.scrollTop = scroller.scrollHeight;
          });
        }
      }
    });
    if (cols) keepBottomOnResize.observe(cols);
    const update = () => {
      frame = null;
      const reveal = revealFocus;
      revealFocus = false;
      const {height, offsetTop, scale} = viewport;
      // Pinch zoom also shrinks the visual viewport, but should retain the normal layout.
      const unzoomed = scale === 1 && height > 0;
      const keyboard = unzoomed && touch.matches && window.innerHeight - height >= 100;
      body.toggleAttribute("data-desk-keyboard", keyboard);
      if (!unzoomed) {
        for (const edge of ["height", "top", "bottom"]) body.style.removeProperty("--desk-visible-" + edge);
        return;
      }
      body.style.setProperty("--desk-visible-height", height + "px");
      body.style.setProperty("--desk-visible-top", Math.max(0, offsetTop) + "px");
      body.style.setProperty("--desk-visible-bottom", Math.max(0, window.innerHeight - height - offsetTop) + "px");
      const active = document.activeElement;
      if (keyboard && reveal && active?.matches("textarea, input:not([type=button], [type=checkbox], [type=radio], [type=range], [type=submit])")) {
        const form = active.closest("#capture-form");
        const scroller = form?.closest("#cols, #desk-expanded-content");
        const padding = scroller && getComputedStyle(scroller);
        const available = scroller ? scroller.clientHeight -
          (parseFloat(padding.scrollPaddingBlockStart) || 0) -
          (parseFloat(padding.scrollPaddingBlockEnd) || 0) : height;
        // Keep the format selector and submit button within reach as the viewport shrinks.
        const target = form && form.offsetHeight <= available ? form : active;
        target.scrollIntoView({block: "nearest", inline: "nearest", behavior: "instant"});
      }
    };
    const schedule = reveal => {
      revealFocus ||= reveal;
      if (frame === null) frame = requestAnimationFrame(update);
    };
    viewport.addEventListener("resize", () => schedule(true), {passive: true});
    viewport.addEventListener("scroll", () => schedule(false), {passive: true});
    window.addEventListener("resize", () => schedule(true), {passive: true});
    document.addEventListener("focusin", () => {
      if (body.hasAttribute("data-desk-keyboard")) schedule(true);
    });
    update();
  }
  // ---- Details dialog ----
  function openDetailDialog(focus = $("detail-close")) {
    const dialog = $("detail-dialog");
    dialog.showModal();
    dialog.querySelector(".detail-body").scrollTop = 0;
    $("detail-heading").scrollTop = 0;
    focus.focus();
  }
  // Keeps an open dialog (and what was typed) when a write cannot start yet.
  function dialogBlocked() { if (pending) showDetailError(t.busy); return pending; }
  function showDetailError(message) {
    const error = $("detail-error");
    error.textContent = message;
    error.scrollIntoView({block: "nearest"});
  }

  function initPostItemButton(button, name = "postitem") {
    button.disabled = !writable;
    if (!writable) button.title = t.readonly;
    button.onclick = () => openPostItemDialog(layout.widgetOptions?.[name]?.postType);
  }

  function openPostItemDialog(initialType = "T") {
    if (!writable || busy()) return;
    const dialog = $("detail-dialog"), close = $("detail-close");
    const form = document.createElement("form"), fields = document.createElement("fieldset");
    const title = detailInput("post-item-title", "text", ""), type = document.createElement("select");
    const status = document.createElement("select"), kindFields = detailFields();
    const project = detailInput("post-item-project", "text", ""), tag = detailInput("post-item-tag", "text", "");
    const body = document.createElement("textarea"), submit = document.createElement("button");
    const groups = new Map();
    const date = selectedDate(), start = nowStamp().slice(0, 16);
    // The controls use workspace wall time, as in the Desk calendar.
    const definitions = {
      T: [["due", t.dueDate, "date"], ["do", t.postItemPlanned, "datetime-local"]],
      E: [["on", t.evDate, "date", date, true], ["start", t.evStart, "time"], ["end", t.evEnd, "time"]],
      D: [["due", t.dueDate, "date", date, true]],
      R: [["at", t.postItemAt, "datetime-local", "", true]],
      H: [["repeat", t.postItemRepeat, "text"]],
      N: [],
      S: [["state", t.postItemState, "text", "", true], ["person", t.postItemPerson, "text", "self"],
        ["from", t.evStart, "datetime-local", start, true], ["to", t.evEnd, "datetime-local"]],
      M: [["sender", t.postItemSender, "text", "self", true], ["recipient", t.postItemRecipient, "text", "", true],
        ["notify_at", t.postItemNotify, "datetime-local"]],
      J: [["on", t.evDate, "date", date]],
    };

    type.append(...POST_ITEM_KINDS.map(kind => new Option(postItemKindLabel(kind), kind)));
    type.value = initialType;
    status.append(...searchStatuses.map((value, index) => new Option(t.postItemStatuses[index], value)));
    const showType = () => {
      const kind = type.value;
      status.value = kind === "N" || kind === "J" ? "[N]" : kind === "S" ? "[/]" : "[ ]";
      if (!groups.has(kind)) groups.set(kind, definitions[kind].map(([key, label, inputType, value = "", required = false]) => {
        const input = detailInput("post-item-" + key, inputType, value);
        input.name = key;
        input.required = required;
        return detailField(label, input);
      }));
      kindFields.replaceChildren(...groups.get(kind));
      kindFields.hidden = !kindFields.childElementCount;
    };
    type.onchange = showType;
    showType();
    title.required = true;
    type.id = "post-item-type";
    status.id = "post-item-status";
    body.id = "post-item-body";
    body.rows = 3;
    form.id = "desk-post-item-form";
    fields.append(detailField(t.evTitle, title), detailFields(detailField(t.type, type), detailField(t.statusLabel, status)),
      kindFields, detailFields(detailField(t.searchProject, project), detailField(t.searchTag, tag)), detailField(t.scratchBody, body));
    form.append(fields);
    submit.type = "submit";
    submit.setAttribute("form", form.id);
    submit.className = "go go-primary";
    submit.textContent = t.postItemSubmit;
    let saving = false, unknown = false;
    const preventCancel = event => { if (saving) event.preventDefault(); };
    dialog.addEventListener("cancel", preventCancel);
    dialog.addEventListener("close", () => dialog.removeEventListener("cancel", preventCancel), {once: true});

    form.onsubmit = async event => {
      event.preventDefault();
      if (saving || unknown || dialogBlocked()) return;
      if (!title.value.trim()) { showDetailError(t.requiredTitle); title.focus(); return; }
      const values = Object.fromEntries([...new FormData(form)].map(([key, value]) => [key, value.trim()]));
      const kind = type.value;
      for (const control of kindFields.querySelectorAll("input[required]")) {
        if (!values[control.name]) { showDetailError(t.requiredFields); control.focus(); return; }
      }
      if (kind === "E") {
        const {on, start, end} = values;
        if (end && !start) { showDetailError(t.postItemTimeRequired); form.elements.start.focus(); return; }
        if (end && end <= start) { showDetailError(t.badRange); form.elements.end.focus(); return; }
        delete values.start;
        delete values.end;
        if (start) {
          delete values.on;
          if (end) {
            values.from = on + "T" + start;
            values.to = on + "T" + end;
          } else values.at = on + "T" + start;
        }
      }
      if (values.to && values.from && values.to <= values.from) {
        showDetailError(t.badRange);
        form.elements.to.focus();
        return;
      }
      if (status.value === "[x]" && kind !== "S") values.done = nowStamp();
      const details = Object.fromEntries(Object.entries({...values, project: project.value.trim(), tag: tag.value.trim(),
        body: body.value.trim() ? body.value : ""}).filter(([, value]) => value).map(([key, value]) => [key, [value]]));
      const payload = {type: kind, status: status.value, title: title.value.trim(), details};
      saving = pending = true;
      fields.disabled = submit.disabled = close.disabled = true;
      submit.textContent = t.saving;
      $("detail-error").textContent = "";
      let sent = false;
      try {
        const snapshot = await api("/api/revision");
        const expected = recordRevisions.get(snapshot);
        if (!expected) throw Error(t.noRevision);
        sent = true;
        const result = await api("/api/items", jsonWrite("POST", payload, expected));
        if (!result.item) throw Error(t.requestFailed);
      } catch (error) {
        unknown = sent && (!error.status || error.status >= 500);
        showDetailError(unknown ? t.postItemUnknown : error.message);
        return;
      } finally {
        saving = pending = false;
        fields.disabled = close.disabled = false;
        submit.disabled = unknown;
        submit.textContent = t.postItemSubmit;
      }
      dialog.close();
      const fresh = await load().catch(() => false);
      say(fresh ? t.captured : t.captured + " " + t.staleView, !fresh);
    };

    $("detail-heading").textContent = t.postItemOpen;
    $("detail-error").textContent = "";
    $("detail-content").replaceChildren(form);
    $("detail-actions").replaceChildren(submit);
    openDetailDialog(title);
  }

  function detailField(label, control) {
    const field = document.createElement("label");
    field.className = "fld";
    field.textContent = label;
    field.append(control);
    return field;
  }

  function detailInput(id, type, value) {
    const input = document.createElement("input");
    input.id = id;
    input.type = type;
    input.value = value;
    return input;
  }

  function detailFields(...fields) {
    const group = document.createElement("div");
    group.className = "detail-fields";
    group.append(...fields);
    return group;
  }

  function detailHttpUrl(text) {
    if (!/^https?:\/\//i.test(text)) return null;
    try {
      const url = new URL(text);
      return ["http:", "https:"].includes(url.protocol) ? url : null;
    } catch (_) { return null; }
  }
  function appendDetailUrls(container, value) {
    for (const [index, entry] of [value].flat().entries()) {
      if (index) container.append(document.createElement("br"));
      const text = String(entry);
      const url = detailHttpUrl(text);
      if (!url) {
        container.append(document.createTextNode(text));
        continue;
      }
      const link = document.createElement("a");
      link.href = url.href;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = text;
      container.append(link);
    }
  }

  function detailList(rows, className) {
    const list = document.createElement("dl");
    list.className = className;
    for (const [key, value] of rows) {
      if (!value) continue;
      const row = document.createElement("div");
      const term = document.createElement("dt");
      const definition = document.createElement("dd");
      term.textContent = key;
      if (className === "detail-properties" && key === "url") appendDetailUrls(definition, value);
      else definition.textContent = value;
      row.append(term, definition);
      list.append(row);
    }
    return list;
  }

  const detailsText = d => Object.entries(d || {}).flatMap(([k, vs]) => (Array.isArray(vs) ? vs : [vs]).map(v => k + ":" + v)).join("\n");
  const parseDetailsText = text => { const out = {}; for (const line of text.split("\n")) { const x = line.trim(); if (!x) continue; const c = x.indexOf(":"); if (c < 1) continue; const k = x.slice(0, c).trim(); (out[k] = out[k] || []).push(x.slice(c + 1).trim()); } return out; };
  function fullEdit(item) {
    const box = $("detail-content"), acts = $("detail-actions");
    box.replaceChildren(); acts.replaceChildren();
    $("detail-error").textContent = "";
    const ti = detailInput("detail-title", "text", item.title);
    const st = document.createElement("select");
    for (const v of new Set(["[ ]", "[/]", "[x]", "[-]", "[>]", "[?]", "[N]", item.status])) { const o = document.createElement("option"); o.value = o.textContent = v; st.append(o); }
    st.value = item.status;
    const ty = detailInput("detail-type", "text", item.type);
    const de = document.createElement("textarea");
    de.value = detailsText(item.details);
    de.rows = 6;
    box.append(detailField(t.evTitle, ti),
      detailFields(detailField(t.statusLabel, st), detailField(t.type, ty)),
      detailField(t.detailsLabel, de));
    const btn = document.createElement("button");
    btn.type = "button"; btn.className = "go go-primary"; btn.textContent = t.save;
    btn.onclick = () => {
      if (!ti.value.trim()) { showDetailError(t.requiredTitle); return; }
      const det = parseDetailsText(de.value);
      if (dialogBlocked()) return;
      $("detail-dialog").close();
      mutate(() => api(pathFor(item), {expectedRevision: recordRevisions.get(item) || null, method: "PUT",
        headers: {"Content-Type": "application/json"}, body: JSON.stringify({status: st.value, type: ty.value.trim() || item.type, title: ti.value.trim(), details: det})}));
    };
    acts.append(btn); ti.focus();
  }
  function showDetail(record, when, item, day) {
    const box = $("detail-content");
    rememberOpened(item || record);
    box.replaceChildren();
    $("detail-heading").textContent = record.title || t.details;
    $("detail-error").textContent = "";
    const summary = detailList([[t.type, record.type || record.kind], [t.statusLabel, record.status], [t.when, when]], "detail-summary");
    if (summary.childElementCount) box.append(summary);
    const rows = [];
    for (const [k, v] of Object.entries(record.details || {})) rows.push([k, k === "url" ? v : Array.isArray(v) ? v.join(", ") : String(v)]);
    for (const k of ["due", "project", "progress", "reason"]) if (record[k] && !(record.details || {})[k]) rows.push([k, k === "reason" ? localReason(String(record[k])) : String(record[k])]);
    const details = detailList(rows, "detail-properties");
    if (details.childElementCount) box.append(details);
    const acts = $("detail-actions");
    acts.replaceChildren();
    if (item && writable && item.editable && pathFor(item) && (item.type === "T")) {
      const old = String((item.details || {}).due || "");
      const input = detailInput("detail-due", "date", old.slice(0, 10));
      const btn = document.createElement("button");
      btn.type = "button"; btn.className = "go"; btn.textContent = t.changeDue;
      btn.onclick = () => {
        if (!input.value) { showDetailError(t.requiredDate); return; }
        const next = input.value + (old.includes("T") ? old.slice(10) : "");
        if (dialogBlocked()) return;
        $("detail-dialog").close();
        mutate(() => api(pathFor(item), {expectedRevision: recordRevisions.get(item) || null, method: "PUT",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({status: item.status, type: item.type, title: item.title, details: Object.assign({}, item.details || {}, {due: next})})}));
      };
      acts.append(detailFields(detailField(t.dueDate, input)), btn);
    }
    if (item && item.type === "E" && writable && item.editable && pathFor(item)) {
      const one = k => { const v = (item.details || {})[k]; const x = Array.isArray(v) ? (v.length === 1 ? v[0] : "") : v; return typeof x === "string" && /^\d{4}-\d\d-\d\dT\d\d:\d\d/.test(x) ? x : ""; };
      const f = one("from"), tt = one("to");
      const at = one("at");
      if (!f && !tt && at) {
        const ti = detailInput("detail-title", "text", item.title);
        const di = detailInput("detail-date", "date", at.slice(0, 10));
        const si = detailInput("detail-start", "time", at.slice(11, 16));
        const btn = document.createElement("button");
        btn.type = "button"; btn.className = "go go-primary"; btn.textContent = t.save;
        btn.onclick = () => {
          if (!ti.value.trim() || !di.value || !si.value) { showDetailError(t.requiredFields); return; }
          if (dialogBlocked()) return;
          $("detail-dialog").close();
          const det = Object.assign({}, item.details || {}, {at: di.value + "T" + si.value + at.slice(16)});
          mutate(() => api(pathFor(item), {expectedRevision: recordRevisions.get(item) || null, method: "PUT",
            headers: {"Content-Type": "application/json"}, body: JSON.stringify({status: item.status, type: item.type, title: ti.value.trim(), details: det})}));
        };
        acts.append(detailFields(detailField(t.evTitle, ti), detailField(t.evDate, di), detailField(t.evStart, si)), btn);
      }
      if (f && tt) {
        const ti = detailInput("detail-title", "text", item.title);
        const di = detailInput("detail-date", "date", f.slice(0, 10));
        const si = detailInput("detail-start", "time", f.slice(11, 16));
        const ei = detailInput("detail-end", "time", tt.slice(11, 16));
        const btn = document.createElement("button");
        btn.type = "button"; btn.className = "go go-primary"; btn.textContent = t.save;
        btn.onclick = () => {
          const sameDay = tt.slice(0, 10) === f.slice(0, 10);
          if (!ti.value.trim() || !di.value || !si.value || !ei.value) { showDetailError(t.requiredFields); return; }
          if (sameDay && ei.value <= si.value) { showDetailError(t.badRange); return; }
          if (dialogBlocked()) return;
          $("detail-dialog").close();
          const span = Math.round((Date.parse(tt.slice(0, 10)) - Date.parse(f.slice(0, 10))) / 86400000);
          const det = Object.assign({}, item.details || {}, {from: di.value + "T" + si.value + f.slice(16), to: addDays(di.value, span) + "T" + ei.value + tt.slice(16)});
          mutate(() => api(pathFor(item), {expectedRevision: recordRevisions.get(item) || null, method: "PUT",
            headers: {"Content-Type": "application/json"}, body: JSON.stringify({status: item.status, type: item.type, title: ti.value.trim(), details: det})}));
        };
        acts.append(detailFields(detailField(t.evTitle, ti), detailField(t.evDate, di), detailField(t.evStart, si), detailField(t.evEnd, ei)), btn);
      }
    }
    if (item && writable && item.editable && pathFor(item)) {
      const eb = document.createElement("button");
      eb.type = "button"; eb.className = "go"; eb.textContent = t.editBtn;
      eb.onclick = () => fullEdit(item);
      acts.append(eb);
    }
    addWorkspaceItemActions(item || record, acts);
    if (day) {
      const a = document.createElement("a");
      a.className = "go"; a.textContent = t.openInPlanner;
      a.href = "/planner?" + new URLSearchParams({date: day, lang});
      acts.append(a);
    }
    openDetailDialog();
  }
  function detailButton(node, label, record, when, item, day) {
    node.setAttribute("role", "button");
    node.tabIndex = 0;
    node.setAttribute("aria-label", t.openDetails + label);
    node.classList.add("clickable");
    const open = () => showDetail(record, when, item, day);
    node.addEventListener("click", open);
    node.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); } });
  }

  // ---- Clock: workspace time from /api/config, advanced locally ----
  let workspaceDayFormatter = null;
  function acceptClock(config, started) {
    clock = null;
    workspaceDayFormatter = null;
    const zone = config.web?.top_clock?.main_timezone;
    if (zone && !["local", "host"].includes(zone.toLowerCase())) {
      try {
        workspaceDayFormatter = new Intl.DateTimeFormat("en-CA", {timeZone: zone,
          year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit",
          minute: "2-digit", second: "2-digit", hourCycle: "h23"});
      } catch (_) {}
    }
    const raw = config.current_datetime;
    if (typeof raw !== "string" || !/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d$/.test(raw) || performance.now() - started > 10000) return;
    const offset = (Number(raw.slice(-5, -3)) * 60 + Number(raw.slice(-2))) * (raw.at(-6) === "-" ? -1 : 1);
    const epoch = Date.parse(raw);
    if (Number.isFinite(epoch) && Math.abs(offset) <= 840) clock = {epoch, offset, received: performance.now()};
  }
  // A Date whose UTC fields read as the workspace wall clock.
  function wallNow() {
    if (clock) return new Date(clock.epoch + (performance.now() - clock.received) + clock.offset * 60000);
    const d = new Date();
    return new Date(d.getTime() - d.getTimezoneOffset() * 60000);
  }
  const pad = n => String(n).padStart(2, "0");
  const hhmm = d => pad(d.getUTCHours()) + ":" + pad(d.getUTCMinutes());
  const isoDay = d => d.getUTCFullYear() + "-" + pad(d.getUTCMonth() + 1) + "-" + pad(d.getUTCDate());
  let clockView = null;
  const dateTargetResults = new Map(), dateTargetRequests = new Map();
  const dateCardSource = name => layout.dateCards?.[name]?.source;
  function visibleDateCards() {
    return layout.cols.flat().filter(name => DATE_CARD_TYPES.includes(widgetType(name)) &&
      (!layout.hidden.includes(name) || name === expanded));
  }
  async function loadDateTargets(onlyMissing = false) {
    const sources = new Set(visibleDateCards().map(dateCardSource).filter(Boolean));
    const results = await Promise.all([...sources].map(async source => {
      if (onlyMissing && (dateTargetResults.has(source) || dateTargetRequests.has(source))) return true;
      const token = Symbol(), from = today;
      dateTargetRequests.set(source, token);
      try {
        let targets;
        if (source === "event") {
          const to = addDays(from, 30);
          const agenda = await api(scoped("/api/agenda?from=" + from + "&to=" + to));
          targets = buildWeek(agenda.records || [], from, to, clock?.offset ?? -new Date().getTimezoneOffset(), workspaceDayFormatter)
            .filter(event => event.kind === "E" && event.time && calendarBusyKeys.has(event.key) && event.record.status !== "[-]")
            .map(event => ({end: Date.parse(event.start + "Z"), title: event.title, date: event.start.slice(0, 16)}));
        } else {
          const list = await readPath(scopedList("/api/items?type=T,D&open_only=true"));
          targets = (list.items || []).flatMap(item => [item.details?.due || []].flat().flatMap(due => {
            if (typeof due !== "string") return [];
            const dateOnly = /^\d{4}-\d\d-\d\d$/.test(due);
            if (!dateOnly && !/^\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d)?(?:Z|[+-]\d\d:\d\d)?$/.test(due)) return [];
            const stamp = dateOnly ? due + "T23:59:59" : deskWallStamp(due, clock?.offset ?? -new Date().getTimezoneOffset(), workspaceDayFormatter);
            return [{end: Date.parse(stamp + "Z"), title: item.title, date: dateOnly ? due : stamp.slice(0, 16)}];
          }));
        }
        if (dateTargetRequests.get(source) !== token) return true;
        dateTargetResults.set(source, {targets: targets.filter(target => Number.isFinite(target.end))
          .sort((a, b) => a.end - b.end)});
        return true;
      } catch (_) {
        if (dateTargetRequests.get(source) !== token) return true;
        dateTargetResults.set(source, {failed: true});
        return false;
      } finally {
        if (dateTargetRequests.get(source) === token) {
          dateTargetRequests.delete(source);
          renderDateCards(wallNow());
        }
      }
    }));
    return !results.includes(false);
  }
  function dateCardDuration(ms) {
    const minutes = Math.ceil(Math.abs(ms) / 60000);
    const days = Math.floor(minutes / 1440);
    const time = pad(Math.floor(minutes / 60) % 24) + ":" + pad(minutes % 60);
    return days ? fmt(t.dateDays, {n: days}) + " " + time : time;
  }
  function dateCardModel(name, now) {
    const settings = layout.dateCards?.[name] || {};
    if (settings.source) {
      const result = dateTargetResults.get(settings.source);
      if (!result) return {value: t.loading};
      if (result.failed) return {value: t.loadFailed};
      const target = result.targets.find(item => item.end > now);
      if (!target) return {value: t.dateNoTarget};
      const duration = dateCardDuration(target.end - now);
      return {value: fmt(t.dateRemaining, {duration}), detail: target.title + " · " + target.date.replace("T", " "), timer: duration, label: target.title + " · " + fmt(t.dateRemaining, {duration})};
    }
    const end = Date.parse(settings.end + "Z");
    const period = widgetType(name) === "period", start = Date.parse(settings.start + "Z");
    if (!Number.isFinite(end) || period && !Number.isFinite(start)) return {value: t.dateNotSet};
    if (period && start >= end) return {value: t.dateInvalidRange};
    const duration = dateCardDuration(end - now);
    if (!period) return {value: fmt(now < end ? t.dateRemaining : t.datePassed, {duration}),
      detail: settings.end.replace("T", " "), timer: duration};
    const meter = Math.max(0, Math.min(1, (now - start) / (end - start)));
    const percent = Math.floor(meter * 100);
    return {value: [now < start ? fmt(t.dateWaiting, {duration: dateCardDuration(start - now)}) :
      fmt(now < end ? t.dateRemaining : t.datePassed, {duration}), fmt(t.dateElapsed, {percent})].join(" · "),
      detail: fmt(t.dateRange, {start: settings.start.replace("T", " "), end: settings.end.replace("T", " ")}), meter: percent / 100};
  }
  function renderDateCards(now) {
    for (const name of visibleDateCards()) {
      const zone = $(name + "-zone");
      if (!zone) continue;
      const model = dateCardModel(name, now.getTime());
      const value = zone.querySelector(".desk-date-card-value"), detail = zone.querySelector(".desk-date-card-detail");
      const progress = zone.querySelector("progress");
      const description = model.detail || "";
      if (value.textContent !== model.value) value.textContent = model.value;
      if (detail.textContent !== description) detail.textContent = description;
      progress.hidden = model.meter === undefined;
      if (!progress.hidden && progress.value !== model.meter * 100) progress.value = model.meter * 100;
      const graph = model.meter !== undefined ? {label: model.value, meter: model.meter} :
        model.timer ? {label: model.label || model.value, timer: model.timer} : null;
      if (graph) miniGraphs.set(name, graph);
      else miniGraphs.delete(name);
      refreshWidgetSummary(zone);
    }
  }
  function tick() {
    const d = wallNow();
    // The true instant (for other time zones) and the workspace UTC offset.
    const instant = clock ? clock.epoch + performance.now() - clock.received : Date.now();
    clockView?.render(d, instant, clock ? clock.offset : -new Date().getTimezoneOffset());
    renderPomodoro();
    renderElapsedWidget();
    renderDateCards(d);
    nowIso = isoDay(d) + "T" + hhmm(d);
    if (refreshMs && today && isoDay(d) !== today && Date.now() >= nextDateCheck) {
      nextDateCheck = Date.now() + refreshMs;
      refreshDesk();
    }
    updateNext(d);
    renderElapsed(d);
    if (mode === "day") {
      updateDayTimeline(d);
      updateDayGraph(d);
    }
  }

  // ---- Calendar ----
  const clockPart = s => String(s || "").includes("T") ? String(s).slice(11, 16) : "";
  function eventItem(record) {
    if (record.line != null) {
      return eventItems.find(item => item.type === record.type && item.line === record.line &&
        (item.source || null) === (record.source || null)) || null;
    }
    return eventItems.find(item => item.type === record.type && item.id && item.id === record.source_id) || null;
  }
  function deskWallStamp(value, offset, formatter) {
    if (/(?:Z|[+-]\d{2}:\d{2})$/.test(value)) {
      const instant = Date.parse(value);
      if (Number.isFinite(instant)) {
        if (!formatter) return new Date(instant + offset * 60000).toISOString().slice(0, 19);
        const parts = Object.fromEntries(formatter.formatToParts(instant).map(({type, value}) => [type, value]));
        return parts.year.padStart(4, "0") + "-" + parts.month + "-" + parts.day + "T" +
          parts.hour + ":" + parts.minute + ":" + parts.second;
      }
    }
    return value.slice(0, 16) + (/^:\d{2}$/.test(value.slice(16, 19)) ? value.slice(16, 19) : ":00");
  }
  const calendarScheduleKeys = new Set(["at", "on", "from", "from/to", "do", "moved_to"]);
  const calendarBusyKeys = new Set(["at", "on", "from", "from/to"]);
  const calendarMatchLabels = {
    en: {due: "Deadline", do: "Planned work", moved_to: "Rescheduled", task: "Task"},
    ja: {due: "締切", do: "実行予定", moved_to: "延期先", task: "タスク"},
  };
  function calendarEntryLabel(event) {
    const labels = calendarMatchLabels[lang];
    return labels[event.key] || (event.kind === "T" ? labels.task : "");
  }
  function nextDeskEvent(events, nowTime) {
    return events.find(event => event.time > nowTime && calendarScheduleKeys.has(event.key) &&
      event.record.status !== "[-]" && (event.kind !== "T" || event.record.status !== "[x]"));
  }
  function dayMatches(records, day, offset = 0, statusOnly = false, formatter = null) {
    const out = [], midnight = day + "T00:00:00", tomorrow = addDays(day, 1) + "T00:00:00";
    for (const record of records) {
      if (statusOnly) {
        const person = record.details?.person?.[0] || "self";
        if (record.type !== "S" || person !== "self" || record.status === "[-]") continue;
      } else if (!["E", "R", "D", "T"].includes(record.type)) continue;
      const matches = Array.isArray(record.matches) ? record.matches : [];
      for (const match of matches) {
        if (!match.start) continue;
        if (statusOnly) {
          if (!["from", "from/to"].includes(match.key) || !clockPart(match.start)) continue;
        } else if (!calendarScheduleKeys.has(match.key) && match.key !== "due") continue;
        if (match.key === "on" && matches.some(m => m.key === "at" && m.start &&
          deskWallStamp(m.start, offset, formatter).slice(0, 10) === match.start.slice(0, 10))) continue;
        const allDay = match.key === "on" || !clockPart(match.start) ||
          (clockPart(match.start) === "00:00" && match.end?.slice(11, 19) === "23:59:59");
        const start = clockPart(match.start) ? deskWallStamp(match.start, offset, formatter) : match.start.slice(0, 10) + "T00:00:00";
        const end = match.end ? (clockPart(match.end) ? deskWallStamp(match.end, offset, formatter) : addDays(match.end.slice(0, 10), 1) + "T00:00:00")
          : allDay ? addDays(start.slice(0, 10), 1) + "T00:00:00" : start;
        if (start >= tomorrow || (end === start ? start < midnight : end <= midnight)) continue;
        out.push({record, title: record.title, kind: record.type, key: match.key, day, allDay, start, end,
          time: !allDay && start >= midnight ? clockPart(start) : "",
          endTime: !allDay && end <= tomorrow && end > start ? (end === tomorrow ? "24:00" : clockPart(end)) : "",
          later: !allDay && end > tomorrow});
      }
    }
    return out.sort((a, b) => a.time.localeCompare(b.time) || a.start.localeCompare(b.start) || a.title.localeCompare(b.title, lang));
  }
  function eventPhase(event, now) {
    if (now < event.start) return "upcoming";
    return now < event.end ? "ongoing" : "past";
  }
  function eventTimeLabel(event) { return event.time || (event.allDay ? t.allDay : t.eventContinues); }
  function appendCalendarTitle(node, event) {
    node.append(document.createTextNode(event.title));
    const label = calendarEntryLabel(event);
    if (!label) return;
    const kind = document.createElement("small");
    kind.textContent = label;
    node.append(kind);
  }
  function nowLine() {
    const n = document.createElement("div"), s = document.createElement("span"), i = document.createElement("i");
    n.className = "now"; n.id = "now-line"; s.textContent = nowIso.slice(11, 16); n.append(s, i);
    return n;
  }
  function buildWeek(records, from, to, offset, formatter) {
    const out = [];
    for (let day = from; day <= to; day = addDays(day, 1)) out.push(...dayMatches(records, day, offset, false, formatter));
    return out;
  }
  function renderWeek(box) {
    box.replaceChildren();
    if (!weekEvents.length) { const p = document.createElement("p"); p.className = "empty"; p.textContent = t.noEvents; box.append(p); return; }
    if (layout.calendarView) { renderWeekGrid(box); return; }
    let last = "";
    for (const e of weekEvents) {
      if (e.day !== last) { last = e.day; const h = document.createElement("div"); h.className = "sec info"; h.textContent = e.day; box.append(h); }
      const row = document.createElement("div"), tm = document.createElement("div"), ev = document.createElement("div");
      row.className = "row"; tm.className = "tm"; tm.textContent = eventTimeLabel(e);
      ev.className = "ev"; appendCalendarTitle(ev, e);
      detailButton(ev, e.title, e.record, e.day + " " + eventTimeLabel(e), eventItem(e.record), e.day);
      row.append(tm, ev); box.append(row);
    }
  }
  function renderWeekGrid(box) {
    const range = calendarRange("week"), days = [];
    for (let d = range.from; d <= range.to; d = addDays(d, 1)) days.push(d);
    const perDay = days.map(day => dayGraphIntervals(weekEvents.filter(e => e.day === day), day));
    const starts = perDay.flatMap(g => g.intervals.map(i => i.start)), ends = perDay.flatMap(g => g.intervals.map(i => i.end));
    const from = Math.max(0, Math.min(8 * 60, ...starts.map(m => Math.floor(m / 60) * 60)));
    const to = Math.min(24 * 60, Math.max(20 * 60, ...ends.map(m => Math.ceil(m / 60) * 60)));
    const span = to - from, wrap = document.createElement("div"), locale = lang === "ja" ? "ja-JP" : "en-US";
    const label = new Intl.DateTimeFormat(locale, {weekday: "short", day: "numeric", timeZone: "UTC"});
    wrap.className = "desk-week-grid"; wrap.setAttribute("role", "group"); wrap.setAttribute("aria-label", t.weekGrid);
    const axis = document.createElement("div");
    axis.className = "desk-week-axis";
    for (let h = from / 60; h < to / 60; h++) {
      const tick = document.createElement("span");
      tick.textContent = String(h).padStart(2, "0") + ":00";
      tick.style.top = (100 * (h * 60 - from) / span) + "%";
      axis.append(tick);
    }
    wrap.append(axis);
    days.forEach((day, index) => {
      const col = document.createElement("div"), head = document.createElement("div"), body = document.createElement("div");
      col.className = "desk-week-day" + (day === today ? " today" : "");
      head.className = "desk-week-head"; head.textContent = label.format(Date.parse(day + "T00:00:00Z"));
      body.className = "desk-week-body";
      const allDay = weekEvents.filter(e => e.day === day && e.allDay);
      if (allDay.length) {
        const strip = document.createElement("div");
        strip.className = "desk-week-allday";
        for (const e of allDay) {
          const chip = document.createElement("span");
          appendCalendarTitle(chip, e);
          detailButton(chip, e.title, e.record, e.day + " " + t.allDay, eventItem(e.record), e.day);
          strip.append(chip);
        }
        head.append(strip);
      }
      const {intervals, lanes} = perDay[index];
      for (const {start, end, lane, event} of intervals) {
        const block = document.createElement("div");
        block.className = "desk-week-event";
        block.style.top = (100 * (start - from) / span) + "%";
        block.style.height = "max(1.4em, " + (100 * (end - start) / span) + "%)";
        block.style.left = (100 * lane / lanes) + "%";
        block.style.width = (100 / lanes) + "%";
        if (event.time) block.append(event.time + " ");
        appendCalendarTitle(block, event);
        detailButton(block, event.title, event.record, event.day + " " + eventTimeLabel(event), eventItem(event.record), event.day);
        body.append(block);
      }
      col.append(head, body); wrap.append(col);
    });
    box.append(wrap);
  }
  function monthRange() {
    const [y, m] = selectedDate().split("-").map(Number);
    const first = new Date(Date.UTC(y, m - 1, 1)), last = new Date(Date.UTC(y, m, 0));
    return {first, last, from: isoDay(first), to: isoDay(last)};
  }
  function renderMonth(restoreDayFocus = false, box = $("timeline")) {
    const keep = box.scrollTop;
    box.replaceChildren();
    const {first, last} = monthRange();
    const counts = {};
    for (const e of weekEvents) counts[e.day] = (counts[e.day] || 0) + 1;
    if (!pickedDay || pickedDay.slice(0, 7) !== selectedDate().slice(0, 7)) pickedDay = selectedDate();
    const grid = document.createElement("div");
    let selectedButton;
    grid.className = "mgrid";
    const locale = lang === "ja" ? "ja-JP" : "en-US";
    const weekday = new Intl.DateTimeFormat(locale, {weekday: "narrow", timeZone: "UTC"});
    const dayLabel = new Intl.DateTimeFormat(locale, {dateStyle: "full", timeZone: "UTC"});
    for (let i = 0; i < 7; i++) {
      const label = document.createElement("span");
      label.className = "calendar-weekday";
      label.setAttribute("aria-hidden", "true");
      label.textContent = weekday.format(Date.UTC(2024, 0, 1 + i));
      grid.append(label);
    }
    const lead = (first.getUTCDay() + 6) % 7;
    for (let i = 0; i < lead; i++) grid.append(document.createElement("span"));
    for (let d = 1; d <= last.getUTCDate(); d++) {
      const iso = selectedDate().slice(0, 8) + pad(d), b = document.createElement("button");
      b.type = "button"; b.className = "mday" + (iso === today ? " today" : "") + (iso === pickedDay ? " picked" : "");
      b.setAttribute("aria-pressed", String(iso === pickedDay));
      b.setAttribute("aria-label", dayLabel.format(new Date(iso + "T00:00:00Z")) +
        (counts[iso] ? " · " + fmt(t.dayEventCount, {n: counts[iso]}) : ""));
      if (iso === today) b.setAttribute("aria-current", "date");
      b.textContent = String(d);
      if (counts[iso]) { const u = document.createElement("u"); u.textContent = counts[iso]; b.append(u); }
      if (iso === pickedDay) selectedButton = b;
      b.onclick = () => {
        selectDeskDate(iso);
        updatePlannerLink();
        renderMonth(document.activeElement === b);
        if (linkTasks) loadTasksPanel();
        if (linkDeadlines) loadInfoPanel("deadlines");
      };
      grid.append(b);
    }
    box.append(grid);
    const h = document.createElement("div"); h.className = "sec info"; h.textContent = pickedDay; box.append(h);
    const day = weekEvents.filter(e => e.day === pickedDay);
    if (!day.length) { const p = document.createElement("p"); p.className = "empty"; p.textContent = pickedDay === today ? t.noEvents : t.noEventsOnDate; box.append(p); }
    for (const e of day) {
      const row = document.createElement("div"), tm = document.createElement("div"), ev = document.createElement("div");
      row.className = "row"; tm.className = "tm"; tm.textContent = eventTimeLabel(e);
      ev.className = "ev"; appendCalendarTitle(ev, e);
      detailButton(ev, e.title, e.record, e.day + " " + eventTimeLabel(e), eventItem(e.record), e.day);
      row.append(tm, ev); box.append(row);
    }
    appendFreeSlots(box, pickedDay, day);
    box.scrollTop = keep;
    if (restoreDayFocus && selectedButton) selectedButton.focus({preventScroll: true});
  }
  function setMode(m) {
    mode = m;
    $("mode-month").setAttribute("aria-pressed", String(m === "month"));
    $("mode-day").setAttribute("aria-pressed", String(m === "day" && selectedDate() === today));
    $("mode-week").setAttribute("aria-pressed", String(m === "week"));
    renderTimeline();
    load();
  }
  function note(name, text) {
    miniGraphs.delete(name === "timeline" ? "calendar" : name);
    const p = document.createElement("p"); p.className = "empty"; p.textContent = text; $(name).replaceChildren(p);
  }
  const DAY_HOURS = {full: [0, 1440], morning: [360, 720], afternoon: [720, 1080], business: [480, 1080]};
  function dayGraphIntervals(records, day, [from, to] = DAY_HOURS.full) {
    const midnight = Date.parse(day + "T00:00:00Z"), lanes = [];
    const intervals = records.filter(event => !event.allDay).flatMap(event => {
      const start = (Date.parse(event.start + "Z") - midnight) / 60000;
      const end = (Date.parse(event.end + "Z") - midnight) / 60000;
      if (!Number.isFinite(start) || !Number.isFinite(end)) return [];
      // A repeated wall hour can put the endpoint left of the start.
      const ranges = end >= start ? [[start, end]] : [[start, start], [end, end]];
      return ranges.flatMap(([a, b]) => {
        if (a === b ? a < from || a >= to : b <= from || a >= to) return [];
        return [{start: Math.max(from, a), end: Math.min(to, b), event}];
      });
    }).sort((a, b) => a.start - b.start || b.end - a.end);
    for (const interval of intervals) {
      let lane = lanes.findIndex(end => end <= interval.start);
      if (lane === -1) lane = lanes.length;
      lanes[lane] = Math.max(interval.start + 1, interval.end);
      interval.lane = lane;
    }
    return {intervals, lanes: Math.max(1, lanes.length)};
  }
  function svgShape(tag, attrs) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
    return el;
  }
  const dayGraphTime = (minute, from, to) => 14 + 272 * (minute - from) / (to - from);
  function dayEventTime(event, isActual) {
    const start = event.time || (event.allDay ? t.allDay : "00:00");
    const end = event.endTime || (event.later ? "24:00" : "");
    const time = end ? start + " – " + end : start;
    return [time, isActual ? (end ? "" : t.noRecordedEnd) : calendarEntryLabel(event)].filter(Boolean).join(" · ");
  }
  function dayClockPosition(minute, radius) {
    const angle = minute * Math.PI / 720;
    return {x: 100 + Math.sin(angle) * radius, y: 100 - Math.cos(angle) * radius};
  }
  function dayGraph(groups, day, circular, window) {
    const chart = document.createElement("div");
    chart.className = "desk-day-graph";
    chart.id = "desk-day-graph";
    chart.dataset.date = day;
    const [from, to] = window;
    chart.dataset.from = from;
    chart.dataset.to = to;
    chart.toggleAttribute("data-clock", circular);
    const band = circular ? 17 : 26, gap = circular ? 7 : 8;
    const bottom = 25 + groups.length * (band + gap) - gap;
    const svg = svgShape("svg", {viewBox: circular ? "0 0 200 200" : "0 0 300 " + (bottom + 7),
      class: circular ? "day-graph-clock" : "day-graph-linear", role: "group",
      "aria-label": circular ? t.dayClock : t.dayTimeline});
    const x = minute => dayGraphTime(minute, from, to);
    const step = circular || to - from === 1440 ? 240 : 120;
    if (circular) svg.append(svgShape("circle", {cx: 100, cy: 100, r: 37, class: "day-clock-face"}));
    else for (const index of groups.keys()) {
      svg.append(svgShape("rect", {x: 8, y: 25 + index * (band + gap), width: 284, height: band, rx: 5, class: "day-lane-bg"}));
    }
    for (let minute = from; minute <= to - (circular ? 60 : 0); minute += 60) {
      const major = (minute - from) % step === 0 || minute === to;
      const style = major ? "day-tick" : "day-guide";
      if (circular) {
        const outer = dayClockPosition(minute, 82), inner = dayClockPosition(minute, major ? 77 : 80);
        svg.append(svgShape("line", {x1: inner.x, y1: inner.y, x2: outer.x, y2: outer.y, class: style}));
      } else {
        svg.append(svgShape("line", {x1: x(minute), x2: x(minute), y1: 20, y2: bottom, class: style}));
      }
      if (major) {
        const pos = circular ? dayClockPosition(minute, 91) : {x: x(minute), y: 10};
        const label = svgShape("text", {x: pos.x, y: pos.y + 3, "text-anchor": "middle", "aria-hidden": "true"});
        label.textContent = pad(minute / 60);
        svg.append(label);
      }
    }
    groups.forEach(({label, isActual, plot: {intervals, lanes}}, index) => {
      const group = svgShape("g", {class: isActual ? "day-recorded" : "day-planned", role: "group", "aria-label": label});
      const step = band / lanes;
      const offset = lane => index * (band + gap) + step * (lane + .5);
      for (let lane = 0; lane < lanes; lane++) {
        const line = offset(lane);
        if (circular) group.append(svgShape("circle", {cx: 100, cy: 100, r: 76 - line, class: "day-track"}));
        else group.append(svgShape("line", {x1: x(from), x2: x(to), y1: 25 + line, y2: 25 + line, class: "day-guide"}));
      }
      for (const {start, end, lane, event} of intervals) {
        let segment;
        const width = Math.max(.5, step * .68), line = offset(lane), radius = Math.min(4, width / 2);
        if (circular) {
          const ring = 76 - line, point = dayClockPosition(start, ring);
          const attrs = start === end
            ? {cx: point.x, cy: point.y, r: radius, class: "day-point"}
            : {cx: 100, cy: 100, r: ring, pathLength: 1440, "stroke-width": width,
               "stroke-dasharray": (end - start) + " " + (1440 - end + start),
               transform: "rotate(" + (start / 4 - 90) + " 100 100)", class: "day-span"};
          segment = svgShape("circle", attrs);
        } else {
          const y = 25 + line;
          segment = start === end
            ? svgShape("circle", {cx: x(start), cy: y, r: radius, class: "day-point"})
            : svgShape("line", {x1: x(start), x2: x(end), y1: y, y2: y, "stroke-width": width, class: "day-span"});
        }
        const when = dayEventTime(event, isActual);
        const title = svgShape("title", {});
        title.textContent = event.title + " · " + when;
        segment.append(title);
        segment.classList.add("day-segment");
        segment.setAttribute("role", "button");
        segment.setAttribute("tabindex", "0");
        segment.setAttribute("aria-label", t.openDetails + title.textContent);
        const open = () => showDetail(event.record, when, isActual ? null : eventItem(event.record), isActual ? "" : day);
        segment.onclick = open;
        segment.onkeydown = key => {
          if (key.key === "Enter" || key.key === " ") { key.preventDefault(); open(); }
        };
        group.append(segment);
      }
      svg.append(group);
    });
    const marker = svgShape("line", circular ? {x1: 100, x2: 100, y1: 62, y2: 17} : {x1: 0, x2: 0, y1: 19, y2: bottom});
    marker.classList.add("day-graph-now");
    marker.setAttribute("aria-hidden", "true");
    svg.append(marker);
    const time = document.createElement("span");
    time.className = "desk-day-time";
    chart.append(svg, time);
    return chart;
  }
  function updateDayGraph(now, chart = $("desk-day-graph")) {
    if (!chart) return;
    const marker = chart.querySelector(".day-graph-now"), current = chart.dataset.date === isoDay(now);
    const minute = now.getUTCHours() * 60 + now.getUTCMinutes();
    const from = Number(chart.dataset.from), to = Number(chart.dataset.to);
    const visible = current && minute >= from && minute < to;
    const label = chart.querySelector(".desk-day-time");
    const time = visible ? fmt(t.dayNow, {time: hhmm(now)}) : chart.hasAttribute("data-clock") ? chart.dataset.date : "";
    if (label.textContent !== time) label.textContent = time;
    marker.style.visibility = visible ? "visible" : "hidden";
    if (!visible) return;
    const transform = chart.hasAttribute("data-clock") ? "rotate(" + minute / 4 + " 100 100)"
      : "translate(" + dayGraphTime(minute, from, to) + " 0)";
    if (marker.getAttribute("transform") !== transform) marker.setAttribute("transform", transform);
  }
  function renderGraphicalDay(box, day) {
    const planned = displayedDay.filter(event => event.record.status !== "[-]");
    const actual = displayedActivity;
    const circular = layout.calendarView === "clock";
    const window = DAY_HOURS[circular ? "full" : layout.calendarHours || "full"];
    const series = layout.calendarSeries || "both";
    const controls = document.createElement("div");
    controls.className = "desk-day-controls";
    const addSelect = (id, title, entries, value, key) => {
      const control = document.createElement("select");
      control.id = id;
      control.replaceChildren(...entries.map(([option, label]) => new Option(label, option)));
      control.value = value;
      control.onchange = () => {
        const next = copyLayout(layout);
        next[key] = control.value;
        changeLayout(next);
        $(id)?.focus({preventScroll: true});
      };
      controls.append(detailField(title, control));
    };
    addSelect("desk-day-series", t.daySeries, [["both", t.dayBoth], ["planned", t.planned], ["recorded", t.recorded]],
      series, "calendarSeries");
    if (!circular) addSelect("desk-day-hours", t.dayHours,
      [["full", t.dayWhole], ["morning", t.dayMorning], ["afternoon", t.dayAfternoon], ["business", t.dayBusiness]],
      layout.calendarHours || "full", "calendarHours");
    const groups = [[t.planned, planned, false, day === today ? t.noEvents : t.noEventsOnDate],
      [t.recorded, actual, true, t.noRecorded]].filter(([, , isActual]) =>
      series === "both" || series === (isActual ? "recorded" : "planned"))
      .map(([label, records, isActual, empty]) => ({label, records, isActual, empty,
        plot: dayGraphIntervals(records, day, window)}));
    const legend = document.createElement("ul");
    legend.className = "muted desk-day-legend";
    for (const {label, isActual} of groups) {
      const entry = document.createElement("li");
      entry.className = isActual ? "day-recorded" : "day-planned";
      const description = document.createElement("small");
      description.textContent = isActual ? t.dayActualGaps : t.dayPlanGaps;
      entry.append(document.createTextNode(label), description);
      legend.append(entry);
    }
    box.append(controls, dayGraph(groups, day, circular, window), legend);
    for (const {label, records, isActual, empty, plot} of groups) {
      const plotted = new Set(plot.intervals.map(interval => interval.event));
      const row = event => {
        const when = dayEventTime(event, isActual);
        return infoRow(event.title, when, null, event.record, when,
          isActual ? null : eventItem(event.record), isActual ? "" : day);
      };
      const allDay = records.filter(event => event.allDay);
      const rows = [...plotted].map(row);
      const group = resultGroup(label, rows, records.length ? t.dayRangeEmpty : empty);
      if (allDay.length) {
        const allDayGroup = document.createElement("div");
        allDayGroup.className = "desk-result-group";
        allDayGroup.append(heading(fmt(t.dayAllDay, {n: allDay.length})), ...allDay.map(row));
        if (!rows.length) group.lastChild.remove();
        group.firstChild.after(allDayGroup);
      }
      group.classList.add(isActual ? "day-recorded" : "day-planned", "desk-day-rows");
      box.append(group);
    }
    updateDayGraph(wallNow(), box.querySelector("#desk-day-graph"));
  }
  function renderTimeline(box = $("timeline"), graphName = "calendar") {
    const live = box === $("timeline");
    miniGraphs.delete(graphName);
    // Never present an unfetched range as an empty one.
    const key = calendarKey(mode, calendarRange());
    if (shownCalendar !== key) {
      box.replaceChildren(emptyMessage(failedCalendar === key ? t.loadFailed : t.loading));
      return;
    }
    if (mode === "week") { renderWeek(box); return; }
    if (mode === "month") { renderMonth(false, box); return; }
    const recordsOnly = layout.calendarView && layout.calendarSeries === "recorded";
    const entries = recordsOnly ? displayedActivity : displayedDay.filter(event => event.record.status !== "[-]");
    const bars = Array(24).fill(0);
    for (const {start, end} of dayGraphIntervals(entries, displayedDate).intervals) {
      const first = Math.floor(start / 60);
      const last = Math.min(24, Math.max(first + 1, Math.ceil(end / 60)));
      for (let hour = first; hour < last; hour++) bars[hour]++;
    }
    miniGraphs.set(graphName, {bars, label: fmt(recordsOnly ? t.miniActivity : t.miniEvents, {date: displayedDate, n: entries.length})});
    const showFree = box.querySelector("details:has(.desk-free-slots)")?.open;
    box.replaceChildren();
    const rows = [];
    if (live) dayRows = rows;
    if (layout.calendarView) {
      renderGraphicalDay(box, displayedDate);
      if (layout.calendarSeries !== "recorded") appendFreeSlots(box, displayedDate, displayedDay);
      const free = box.querySelector("details:has(.desk-free-slots)");
      if (free && showFree) free.open = true;
      return;
    }
    if (!displayedDay.length) { const p = document.createElement("p"); p.className = "empty"; p.textContent = displayedDate === today ? t.noEvents : t.noEventsOnDate; box.append(p); }
    for (const e of displayedDay) {
      const row = document.createElement("div"), tm = document.createElement("div"), ev = document.createElement("div");
      row.className = "row"; tm.className = "tm"; tm.textContent = eventTimeLabel(e);
      ev.className = "ev" + (e.kind === "R" ? " g" : "");
      appendCalendarTitle(ev, e);
      const range = e.endTime ? (e.time ? e.time + " – " + e.endTime : fmt(t.eventUntil, {time: e.endTime}))
        : e.later ? t.eventNextDay : "";
      if (range) { const label = document.createElement("small"); label.textContent = range; ev.append(label); }
      const status = document.createElement("small");
      status.className = "event-ongoing"; status.textContent = t.eventOngoing; status.hidden = true; ev.append(status);
      detailButton(ev, e.title, e.record, range || eventTimeLabel(e), eventItem(e.record), displayedDate);
      row.append(tm, ev); box.append(row);
      rows.push({event: e, row, ev, status});
    }
    if (displayedDate === today && rows.length) {
      const n = nowLine();
      box.append(n);
      updateDayTimeline(wallNow(), n, rows);
      if (live) box.scrollTop = Math.max(0, n.offsetTop - box.offsetTop - box.clientHeight / 3);
    }
    appendFreeSlots(box, displayedDate, displayedDay);
    const free = box.querySelector("details:has(.desk-free-slots)");
    if (free && showFree) free.open = true;
  }
  let dayRows = [];
  function updateDayTimeline(d, marker = $("now-line"), rows = dayRows) {
    if (!marker) return;
    const now = d.toISOString().slice(0, 19);
    const time = hhmm(d);
    if (marker.firstChild.textContent !== time) marker.firstChild.textContent = time;
    for (const {event, ev, status} of rows) {
      const phase = eventPhase(event, now);
      ev.classList.toggle("past", phase === "past");
      status.hidden = phase !== "ongoing" || event.allDay;
    }
    const next = rows.find(({event}) => event.time && event.start > now)?.row ?? null;
    const position = next || marker.parentNode.querySelector(".desk-free-slots")?.parentElement || null;
    if (marker.nextSibling !== position) marker.parentNode.insertBefore(marker, position);
  }
  function updateNext(d) {
    const button = $("next-event"), title = $("next-title"), eta = $("next-eta");
    const nowTime = hhmm(d);
    const next = loaded && nextDeskEvent(events, nowTime);
    const unavailable = nextFailed ? t.loadFailed : t.loading;
    const text = !loaded ? unavailable : next ? next.time + " " + next.title : t.noNext;
    if (title.textContent !== text) title.textContent = text;
    button.disabled = !next;
    if (!next) {
      button.removeAttribute("title");
      button.onclick = null;
      eta.textContent = "";
      return;
    }
    button.title = text;
    button.onclick = () => showDetail(next.record, next.day + " " + eventTimeLabel(next), eventItem(next.record), next.day);
    const [h, m] = next.time.split(":").map(Number);
    const diff = h * 60 + m - (d.getUTCHours() * 60 + d.getUTCMinutes());
    eta.textContent = diff < 60 ? fmt(t.etaMin, {n: diff}) : fmt(t.etaHour, {h: Math.floor(diff / 60), m: diff % 60});
  }

  // ---- Tasks ----
  const findItem = ref => items.find(i => (ref.id && ref.id === i.id) || (ref.source === i.source && ref.line === i.line)) || items.find(i => i.title === ref.title);
  async function mutate(action) {
    if (busy()) return;
    pending = true;
    say(t.saving, true);
    try {
      let result;
      try { const message = await action(); result = typeof message === "string" ? message : t.saved; }
      catch (e) { result = e.message; }
      // Reload after failures too (the saved state may differ); writes are never retried.
      const fresh = await load();
      say(fresh ? result : result + " " + t.staleView, !fresh);
    } finally { pending = false; }
  }
  const putBody = (i, status) => JSON.stringify({status, type: i.type, title: i.title, details: i.details || {}});
  const nowStamp = () => {
    const d = wallNow();
    return isoDay(d) + "T" + hhmm(d) + ":" + pad(d.getUTCSeconds());
  };
  function complete(item, stamp) {
    const details = {...item.details, done: [stamp]};
    // Completing a repeating item also creates the next one, so it offers no undo.
    if (item.id && item.details?.repeat?.length) {
      return mutate(() => api(pathFor(item) + "/complete",
        jsonWrite("POST", {done_at: stamp}, recordRevisions.get(item) || null)));
    }
    return mutate(() => saveWithUndo(item, {status: "[x]", type: item.type, title: item.title, details}));
  }

  function showCompletion(item) {
    if (busy()) return;
    const dialog = $("detail-dialog");
    const form = document.createElement("form");
    form.id = "desk-completion";
    const input = detailInput("detail-done-at", "datetime-local", nowStamp());
    input.required = true;
    input.step = "1";
    form.append(detailField(t.doneAt, input));
    const finish = stamp => {
      if (dialogBlocked()) return;
      dialog.close();
      complete(item, stamp);
    };
    form.onsubmit = event => { event.preventDefault(); finish(input.value); };
    const now = document.createElement("button");
    now.type = "button";
    now.className = "go go-primary";
    now.textContent = t.completeNow;
    now.onclick = () => finish(nowStamp());
    const selected = document.createElement("button");
    selected.type = "submit";
    selected.setAttribute("form", form.id);
    selected.className = "go";
    selected.textContent = t.completeAt;
    $("detail-heading").textContent = item.title;
    $("detail-content").replaceChildren(form);
    $("detail-actions").replaceChildren(now, selected);
    $("detail-error").textContent = "";
    openDetailDialog(now);
  }
  const RESUME_KEY = "desk-last-stopped";
  const toggleStart = i => {
    if (i.status === "[/]") {
      try { localStorage.setItem(RESUME_KEY, JSON.stringify({id: i.id || "", source: i.source, line: i.line, title: i.title})); } catch (_) {}
    }
    return mutate(() => saveWithUndo(i, JSON.parse(putBody(i, i.status === "[/]" ? "[ ]" : "[/]"))));
  };
  // The last task stopped in this browser, if it is still open and editable.
  function resumableTask() {
    let saved = null;
    try { saved = JSON.parse(localStorage.getItem(RESUME_KEY) || "null"); } catch (_) {}
    if (!saved || typeof saved !== "object") return null;
    const item = items.find(i => (saved.id && saved.id === i.id) || (!saved.id && saved.source === i.source && saved.line === i.line && saved.title === i.title));
    return item && item.status === "[ ]" && item.editable && pathFor(item) ? item : null;
  }
  function prefillCapture(text, caret = text.length) {
    const input = $("capture-text");
    $("capture-syntax").value = "quick";
    input.value = text;
    input.focus();
    input.setSelectionRange(caret, caret);
    livePreview();
  }
  const CAPTURE_BUTTONS = ["expand", "submit", "newItem", "mood", "journal", "resume"];
  function captureButtonEnabled(key) {
    return layout.widgetOptions?.capture?.captureButtons?.[key] !== false;
  }
  function renderQuickActions() {
    const box = $("capture-actions");
    if (!box) return;
    $("capture-expand").hidden = !captureButtonEnabled("expand");
    $("capture-form").toggleAttribute("data-hide-submit", !captureButtonEnabled("submit"));
    const actions = [];
    const task = writable && captureButtonEnabled("resume") && resumableTask();
    if (task) actions.push(workspaceButton(fmt(t.resumeTask, {title: task.title}), () => toggleStart(task)));
    if (writable && captureButtonEnabled("mood"))
      actions.push(workspaceButton(t.recordMood, () => prefillCapture("[N] J \"" + t.moodEntry + "\" on:" + today + " mood:")));
    if (writable && captureButtonEnabled("journal"))
      actions.push(workspaceButton(t.recordJournal, () => prefillCapture("[N] J  on:" + today, 6)));
    if (writable && captureButtonEnabled("newItem")) {
      const add = workspaceButton(t.captureDialog, () => openPostItemDialog());
      add.setAttribute("aria-haspopup", "dialog");
      actions.push(add);
    }
    box.replaceChildren(...actions);
    box.hidden = !actions.length;
  }
  function taskRow(ref, bad, i) {
    const row = document.createElement("div"), cb = document.createElement("button"), tt = document.createElement("div"), go = document.createElement("button");
    row.className = "task"; cb.type = "button"; cb.className = "cb" + (bad ? " bad" : "");
    cb.setAttribute("aria-label", t.markDone + ": " + ref.title);
    tt.className = "tt" + (i && i.status === "[/]" ? " active" : "");
    tt.append(document.createTextNode(ref.title));
    const detail = [localReason(ref.reason) || (ref.due ? fmt(t.due, {d: String(ref.due).slice(0, 10)}) : ""), ref.project].filter(Boolean).join(" · ");
    if (detail) { const s = document.createElement("small"); s.textContent = detail; tt.append(s); }
    const pct = /^(\d+(?:\.\d+)?)%$/.exec(String(ref.progress || ""));
    if (pct) { const pg = document.createElement("div"), b = document.createElement("b"); pg.className = "pg"; b.style.width = Math.min(100, Number(pct[1])) + "%"; pg.append(b); tt.append(pg); }
    cardTags(tt, i || ref);
    detailButton(tt, ref.title, i ? Object.assign({}, ref, i) : ref, ref.due ? String(ref.due) : "", i, "");
    const can = Boolean(writable && i && i.editable && pathFor(i));
    cb.disabled = !can; go.disabled = !can;
    go.type = "button"; go.className = "go"; go.textContent = i && i.status === "[/]" ? t.stop : t.start;
    if (can) {
      cb.setAttribute("aria-haspopup", "dialog");
      cb.onclick = () => showCompletion(i);
      go.onclick = () => toggleStart(i);
      if (i.type === "T") { scheduleSource(row, i); dueChip(tt, i); taskMenu(row, tt, i); }
    }
    row.append(cb, tt, go);
    row.deskItem = i || null;
    if (i?.status) row.dataset.status = i.status;
    return row;
  }
  function taskHierarchy(entries, grouped) {
    if (!grouped) return entries;
    const byId = new Map(), parents = new Map(), children = new Map();
    for (const entry of entries) {
      const id = entry.item?.id;
      if (id) byId.set(id, byId.has(id) ? null : entry);
    }
    for (const entry of entries) {
      for (const id of [entry.item?.details?.parent || []].flat()) {
        const parent = byId.get(id);
        if (!parent) continue;
        let ancestor = parent;
        while (ancestor && ancestor !== entry) ancestor = parents.get(ancestor);
        if (ancestor) continue;
        parents.set(entry, parent);
        if (!children.has(parent)) children.set(parent, []);
        children.get(parent).push(entry);
        break;
      }
    }
    const pending = entries.filter(entry => !parents.has(entry)).reverse().map(entry => ({entry, depth: 0, section: entry.section}));
    const result = [];
    while (pending.length) {
      const {entry, depth, section} = pending.pop();
      result.push({...entry, depth, section});
      const descendants = children.get(entry) || [];
      for (let index = descendants.length - 1; index >= 0; index--) {
        pending.push({entry: descendants[index], depth: depth + 1, section});
      }
    }
    return result;
  }
  function indentTask(row, depth) {
    if (depth) {
      row.classList.add("desk-task-child");
      row.style.setProperty("--task-depth", String(Math.min(depth, 4)));
    }
    return row;
  }
  function renderTasks(day) {
    const box = $("tasks"), keep = box.scrollTop;
    box.replaceChildren();
    const open = r => r.kind === "T" || r.kind === undefined;
    const key = r => r.id || r.source + ":" + r.line;
    const overdue = (day.overdue || []).filter(open), due = (day.due_today || []).filter(open);
    const seen = new Set([...overdue, ...due].map(key));
    const nxt = (day.next_actions || []).filter(r => open(r) && !r.blocked && !seen.has(key(r)));
    const bars = [overdue.length, due.length, nxt.length];
    miniGraphs.set("tasks", {bars, label: [t.overdue, t.dueToday, t.next]
      .map((label, index) => bars[index] + " " + label).join(" · ")});
    $("count-overdue").textContent = overdue.length ? t.overdue + " " + overdue.length : "";
    $("count-today").textContent = due.length ? t.dueToday + " " + due.length : "";
    $("count-next").textContent = nxt.length ? t.next + " " + nxt.length : "";
    if (!overdue.length && !due.length && !nxt.length) { const p = document.createElement("p"); p.className = "empty"; p.textContent = t.noTasks; box.append(p); return; }
    const groups = [[overdue, "bad", t.overdue], [due, "warn", t.dueToday], [nxt, "info", t.next]];
    const entries = groups.flatMap(([refs], section) => refs.map(ref => ({
      ref, item: findItem(ref), section, originalSection: section,
    })));
    const ordered = taskHierarchy(entries, layout.taskHierarchy);
    for (const [section, [, cls, label]] of groups.entries()) {
      const rows = ordered.filter(entry => entry.section === section);
      if (!rows.length) continue;
      const header = document.createElement("div");
      header.className = "sec " + cls;
      header.textContent = label;
      box.append(header);
      for (const {ref, item, depth, originalSection} of rows) {
        const row = taskRow(ref, originalSection === 0, item);
        row.dataset.tone = groups[originalSection][1];
        if (section !== originalSection) {
          const badge = document.createElement("small");
          badge.textContent = groups[originalSection][2];
          row.querySelector(".tt").append(badge);
        }
        box.append(indentTask(row, depth));
      }
    }
    if (layout.views?.tasks === "board") boardify(box);
    box.scrollTop = keep;
  }
  // ---- Status: the current person's presence ----
  const STATES = WebPresence.states;
  const stateLabel = s => t.stateNames[STATES.indexOf(s)] || String(s || "");
  let statusStates = [], currentStatus = null, statusRevision = null, statusLoaded = false;
  function configureStatus(config) {
    presence = config.web?.presence;
    statusStates = Array.isArray(config.status_states)
      ? config.status_states.filter(state => typeof state === "string" && state.trim())
      : [];
  }
  function renderStatus(data) {
    statusLoaded = true;
    statusRevision = recordRevisions.get(data) || null;
    currentStatus = (data.records || []).find(r => r.active && !r.to) || null;
    $("status-state").textContent = currentStatus ? stateLabel(currentStatus.state) : t.statusNone;
    $("status-state").className = "pill presence-pill " + WebPresence.tone(currentStatus?.state, presence);
    $("status-title").textContent = currentStatus?.title || "";
    $("status-card").disabled = !writable;
    $("status-edit").hidden = !writable;
    renderElapsed(wallNow());
  }
  function renderElapsed(d) {
    const from = String(currentStatus?.from || "");
    // Timestamps without an offset are workspace wall-clock time, like wallNow().
    const zoned = /(Z|[+-]\d\d:\d\d)$/.test(from);
    const started = Date.parse(zoned || !from.includes("T") ? from : from + "Z");
    const now = zoned ? (clock ? clock.epoch + performance.now() - clock.received : Date.now()) : d.getTime();
    const minutes = Math.floor((now - started) / 60000);
    if (!from.includes("T") || !(minutes >= 0)) { $("status-since").textContent = ""; return; }
    const at = from.slice(0, 10) === isoDay(d) ? from.slice(11, 16) : from.slice(5, 16).replace("T", " ");
    const span = minutes < 60 ? fmt(t.spanMin, {m: minutes}) : fmt(t.spanHour, {h: Math.floor(minutes / 60), m: minutes % 60});
    $("status-since").textContent = fmt(t.since, {at, span});
  }
  function showStatusDialog() {
    if (!writable || busy()) return;
    if (!statusLoaded) { say(t.loading); return; }
    // The revision of the status shown when the dialog opened; never upgraded.
    const expected = statusRevision, current = currentStatus;
    const dialog = $("detail-dialog");
    const form = document.createElement("form");
    form.id = "desk-status-form";
    const select = document.createElement("select");
    select.id = "detail-status-state";
    for (const state of statusStates) select.add(new Option(stateLabel(state), state));
    select.add(new Option(t.statusCustomOption, ""));
    if (current) select.value = statusStates.includes(current.state) ? current.state : "";
    const activity = detailInput("detail-activity", "text", "");
    const custom = detailInput("detail-custom-state", "text", current && !select.value ? current.state : "");
    custom.autocomplete = activity.autocomplete = "off";
    const customRow = detailField(t.statusCustom, custom);
    const force = detailInput("detail-force", "checkbox", "on");
    const forceRow = detailField(t.statusForce, force);
    forceRow.classList.add("check");
    forceRow.hidden = !current;

    const syncCustom = () => {
      const isCustom = select.value === "";
      customRow.hidden = custom.disabled = !isCustom;
      custom.required = isCustom;
    };
    select.onchange = () => {
      syncCustom();
      if (!custom.disabled) custom.focus();
    };
    syncCustom();
    form.append(detailField(t.statusState, select), customRow, detailField(t.statusActivity, activity), forceRow);

    const set = document.createElement("button"), end = document.createElement("button");
    set.type = "submit"; set.className = "go go-primary"; set.textContent = t.statusSet;
    set.setAttribute("form", form.id);
    end.type = "button"; end.className = "go"; end.textContent = t.statusEnd;
    const send = async body => {
      if (dialogBlocked()) return;
      $("detail-error").textContent = "";
      set.disabled = end.disabled = true;
      let stale = false;
      try {
        await mutate(async () => {
          try {
            const result = await api("/api/status", jsonWrite("POST", body, expected));
            dialog.close();
            if (result.unchanged) return t.statusSame;
            return body.end ? t.statusClosed : t.saved;
          } catch (error) {
            stale = error.status === 409 && error.message === t.conflict;
            if (dialog.open) showDetailError(stale ? t.statusConflict : error.message);
            throw error;
          }
        });
      } finally {
        set.disabled = end.disabled = stale;
      }
    };
    form.onkeydown = event => {
      if (event.key === "Enter" && (event.isComposing || event.keyCode === 229)) event.preventDefault();
    };
    form.onsubmit = event => {
      event.preventDefault();
      if (set.disabled) return;
      const state = select.value || custom.value.trim();
      if (!state) { showDetailError(t.statusRequired); custom.focus(); return; }
      const title = activity.value.trim();
      send({state, ...(title ? {title} : {}), ...(force.checked ? {force: true} : {})});
    };
    end.onclick = () => send({end: true});
    $("detail-heading").textContent = t.statusChange;
    $("detail-content").replaceChildren(form);
    $("detail-actions").replaceChildren(...(current ? [set, end] : [set]));
    $("detail-error").textContent = "";
    openDetailDialog(select);
  }

  // ---- Optional information blocks: fetched only while shown ----
  const first = (record, key) => { const v = (record.details || {})[key]; return String((Array.isArray(v) ? v[0] : v) || ""); };
  function infoRow(title, note, mark, record, when, item, day = "") {
    const row = document.createElement("div"), text = document.createElement("div");
    row.className = "task"; text.className = "tt";
    text.append(document.createTextNode(title));
    if (note) { const s = document.createElement("small"); s.textContent = note; text.append(s); }
    if (record) detailButton(text, title, record, when, item, day);
    row.append(text);
    if (mark) { const pill = document.createElement("span"); pill.className = "pill " + mark[0]; pill.textContent = mark[1]; row.append(pill); }
    return row;
  }
  function heading(label) {
    const h = document.createElement("div");
    h.className = "sec info"; h.textContent = label;
    return h;
  }
  function emptyMessage(text) {
    const message = document.createElement("p");
    message.className = "empty";
    message.textContent = text;
    return message;
  }
  function resultGroup(title, rows, empty, key = "") {
    const group = document.createElement("div"), head = heading(title), badge = document.createElement("span");
    group.className = "desk-result-group";
    if (key) group.dataset.group = key;
    badge.className = "desk-group-count"; badge.textContent = String(rows.length); head.append(badge);
    group.append(head, ...(rows.length ? rows : [emptyMessage(empty)]));
    return group;
  }
  function fill(name, nodes, empty, box = $(name)) {
    const keep = box.scrollTop;
    if (!nodes.length) nodes = [emptyMessage(empty)];
    box.replaceChildren(...nodes);
    if (layout.views?.[name] === "board") boardify(box);
    box.scrollTop = keep;
  }
  // ---- Board view: rows regrouped into status columns; drag moves a task ----
  const BOARD_COLUMNS = [["[ ]", "boardTodo"], ["[/]", "boardDoing"], ["[x]", "boardDone"]];
  let boardDrag = null;
  function boardMove(item, status) {
    if (!isEditable(item) || item.status === status) return;
    if (status === "[x]") { showCompletion(item); return; }
    const column = t[BOARD_COLUMNS.find(([key]) => key === status)[1]];
    mutate(async () => {
      await saveWithUndo(item, JSON.parse(putBody(item, status)));
      return fmt(t.boardMoved, {title: item.title, column});
    });
  }
  function boardify(box) {
    const rows = [...box.querySelectorAll(".task")];
    if (!rows.length) return;
    const groups = new Map([...BOARD_COLUMNS.map(([key]) => [key, []]), ["other", []]]);
    for (const row of rows) {
      const status = row.deskItem?.status || row.dataset.status || "[ ]";
      (groups.get(status) || groups.get("other")).push(row);
    }
    const board = document.createElement("div");
    board.className = "desk-board";
    for (const [key, cards] of groups) {
      if (key === "other" && !cards.length) continue;
      const column = document.createElement("section"), head = document.createElement("div"), list = document.createElement("div");
      const label = key === "other" ? t.boardOther : t[BOARD_COLUMNS.find(([status]) => status === key)[1]];
      column.className = "desk-board-column";
      column.dataset.status = key;
      column.setAttribute("aria-label", label);
      head.className = "desk-board-head";
      head.textContent = label;
      const count = document.createElement("span");
      count.textContent = String(cards.length);
      head.append(count);
      list.className = "desk-board-list";
      list.append(...cards);
      column.append(head, list);
      if (key !== "other") {
        column.ondragover = event => {
          if (!boardDrag || boardDrag.status === key) return;
          event.preventDefault();
          column.setAttribute("data-drop", "");
        };
        column.ondragleave = event => { if (!column.contains(event.relatedTarget)) column.removeAttribute("data-drop"); };
        column.ondrop = event => {
          event.preventDefault();
          column.removeAttribute("data-drop");
          const item = boardDrag?.item;
          boardDrag = null;
          if (item) boardMove(item, key);
        };
      }
      for (const card of cards) {
        const item = card.deskItem;
        if (!isEditable(item) || !["[ ]", "[/]"].includes(item.status)) continue;
        card.draggable = true;
        card.ondragstart = event => {
          boardDrag = {item, status: item.status};
          event.dataTransfer.effectAllowed = "move";
          event.dataTransfer.setData("text/plain", item.title);
          card.setAttribute("data-dragging", "");
        };
        card.ondragend = () => {
          boardDrag = null;
          card.removeAttribute("data-dragging");
          board.querySelectorAll("[data-drop]").forEach(node => node.removeAttribute("data-drop"));
        };
      }
      board.append(column);
    }
    box.replaceChildren(board);
  }
  function renderHabits(list, box = $("habits"), graphName = "habits") {
    const live = box === $("habits");
    const records = list.items || [];
    const habits = records.filter(activeDeskHabit);
    const done = habits.filter(i => habitState(i).done).length;
    const bars = Array.from({length: 7}, (_, index) => {
      const date = addDays(today, index - 6);
      return habits.filter(item => habitDates(item, "done").some(value => value.slice(0, 10) === date)).length;
    });
    miniGraphs.set(graphName, {bars, max: habits.length, label: fmt(t.miniHabits, {done, total: habits.length})});
    if (live) {
      copySourceArgs.habits = [list];
      $("count-habits").textContent = habits.length ? fmt(t.habitCount, {done, total: habits.length}) : "";
    }
    const rows = habits.map(habitRow);
    if (habits.length) {
      const progress = document.createElement("progress");
      progress.className = "desk-habit-progress";
      progress.max = habits.length;
      progress.value = done;
      progress.setAttribute("aria-label", t.habitsTitle);
      rows.unshift(progress);
    }
    if (!habits.length && records.length && layout.habitWeeks) rows.push(emptyMessage(t.noHabits));
    if (records.length && layout.habitWeeks) rows.push(habitHeatmap(records, layout.habitWeeks, live));
    fill("habits", rows, t.noHabits, box);
  }
  const MATRIX_GROUPS = ["Q1", "Q2", "Q3", "Q4", "unclassified"];
  let selectedQuadrant = "Q1";
  function renderMatrix({items: records}) {
    const groups = Object.fromEntries(MATRIX_GROUPS.map(key => [key, []]));
    for (const item of records) groups[item.quadrant].push(item);
    const bars = MATRIX_GROUPS.map(key => groups[key].length);
    miniGraphs.set("matrix", {bars, label: t.matrixGroups.map((label, index) => bars[index] + " " + label).join(" · ")});
    const grid = document.createElement("div"), results = document.createElement("div");
    grid.className = "desk-matrix-grid";
    grid.setAttribute("role", "group");
    grid.setAttribute("aria-label", t.matrixTitle);
    results.id = "desk-matrix-results";
    const show = key => {
      selectedQuadrant = key;
      for (const control of grid.children) control.setAttribute("aria-pressed", String(control.dataset.quadrant === key));
      const rows = groups[key].map(item => {
        const due = first(item, "due"), priority = first(item, "priority");
        return widgetItem(item, [due && fmt(t.due, {d: due}), priority].filter(Boolean).join(" · "));
      });
      results.replaceChildren(resultGroup(t.matrixGroups[MATRIX_GROUPS.indexOf(key)], rows, t.matrixEmpty));
    };
    for (const [index, key] of MATRIX_GROUPS.entries()) {
      const label = document.createElement("span"), count = document.createElement("strong");
      label.textContent = t.matrixGroups[index];
      count.textContent = String(groups[key].length);
      const control = workspaceButton("", () => show(key));
      control.className = "desk-matrix-quadrant";
      control.dataset.quadrant = key;
      control.setAttribute("aria-controls", results.id);
      control.append(label, count);
      grid.append(control);
    }
    const focused = $("matrix").contains(document.activeElement) && document.activeElement.dataset.quadrant;
    show(selectedQuadrant);
    fill("matrix", [grid, results], "");
    if (focused) [...grid.children].find(control => control.dataset.quadrant === focused)?.focus({preventScroll: true});
  }
  const habitDates = (item, key) => [].concat(item.details?.[key] ?? []).map(String);
  const onToday = value => value.slice(0, 10) === today;
  function habitDayState(done, minimum, rest) {
    return done ? minimum ? "minimum" : "done" : rest ? "rest" : "missing";
  }
  function habitState(item) {
    const state = habitDayState(...["done", "habit_minimum_done", "habit_rest"]
      .map(key => habitDates(item, key).some(onToday)));
    return {done: ["done", "minimum"].includes(state), minimum: state === "minimum", resting: state === "rest"};
  }
  let heatmapHabit = "", heatmapDate = "";
  function habitHeatmap(records, weeks, live) {
    const section = document.createElement("section"), selector = document.createElement("select");
    section.className = "desk-habit-history";
    records.forEach((item, index) => selector.append(new Option(item.title, String(index))));
    const picked = records.findIndex(item => itemLocation(item) === heatmapHabit);
    selector.value = String(Math.max(0, picked));
    const frame = document.createElement("div"), legend = document.createElement("div");
    frame.className = "desk-habit-months";
    legend.className = "desk-habit-legend";
    for (const [state, name] of Object.entries(t.habitDayLabels)) {
      const key = document.createElement("span");
      key.dataset.habitDay = state;
      key.textContent = name;
      legend.append(key);
    }
    const locale = lang === "ja" ? "ja-JP" : "en-US";
    const monthName = new Intl.DateTimeFormat(locale, {year: "numeric", month: "short", timeZone: "UTC"});
    const weekday = new Intl.DateTimeFormat(locale, {weekday: "narrow", timeZone: "UTC"});
    const fullDate = new Intl.DateTimeFormat(locale, {dateStyle: "full", timeZone: "UTC"});
    const start = addDays(today, 1 - weeks * 7);
    const stamp = day => new Date(day + "T00:00:00Z");
    const paint = () => {
      const item = records[Number(selector.value)];
      if (live) heatmapHabit = itemLocation(item);
      frame.replaceChildren();
      const [done, minimum, rest] = ["done", "habit_minimum_done", "habit_rest"]
        .map(key => new Set(habitDates(item, key).map(value => value.slice(0, 10))));
      let month, grid;
      for (let day = start; day <= today; day = addDays(day, 1)) {
        const date = stamp(day), key = day.slice(0, 7);
        if (key !== month) {
          month = key;
          const group = document.createElement("div"), title = document.createElement("h3");
          title.textContent = monthName.format(date);
          grid = document.createElement("div");
          grid.className = "desk-habit-days";
          for (let i = 0; i < 7; i++) {
            const label = document.createElement("span");
            label.textContent = weekday.format(Date.UTC(2024, 0, i + 1));
            label.setAttribute("aria-hidden", "true");
            grid.append(label);
          }
          for (let i = 0; i < (date.getUTCDay() + 6) % 7; i++) grid.append(document.createElement("span"));
          group.append(title, grid);
          frame.append(group);
        }
        const state = habitDayState(done.has(day), minimum.has(day), rest.has(day));
        const label = fullDate.format(date) + " · " + t.habitDayLabels[state];
        const button = workspaceButton(String(date.getUTCDate()), () => showDetail(item, label, item, ""));
        button.title = label;
        button.setAttribute("aria-label", label);
        button.dataset.habitDay = state;
        button.dataset.date = day;
        button.tabIndex = day === (heatmapDate >= start && heatmapDate <= today ? heatmapDate : today) ? 0 : -1;
        grid.append(button);
      }
    };
    frame.onfocusin = event => {
      const day = event.target.dataset.date;
      if (!day) return;
      const previous = frame.querySelector('button[tabindex="0"]');
      if (previous) previous.tabIndex = -1;
      heatmapDate = day;
      event.target.tabIndex = 0;
    };
    frame.onkeydown = event => {
      const day = event.target.dataset.date;
      const offset = {ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7}[event.key];
      if (!day || !offset) return;
      event.preventDefault();
      const next = frame.querySelector('[data-date="' + addDays(day, offset) + '"]');
      next?.focus();
    };
    selector.onchange = paint;
    const title = document.createElement("h3");
    title.textContent = t.habitHeatmap;
    section.append(title, detailField(t.habitHistoryPick, selector), legend, frame);
    paint();
    return section;
  }
  // The same detail keys as the Planner: done, habit_minimum_done and habit_rest.
  function habitDetails(item, choice) {
    const details = {...item.details};
    const drop = key => {
      const values = habitDates(item, key).filter(value => !onToday(value));
      if (values.length) details[key] = values;
      else delete details[key];
    };
    const add = key => { details[key] = [...habitDates(item, key), today]; };
    if (choice === "undo-rest") drop("habit_rest");
    else if (choice === "undo-done") { drop("done"); drop("habit_minimum_done"); }
    else if (choice === "rest") add("habit_rest");
    else {
      add("done");
      if (choice === "minimum") add("habit_minimum_done");
    }
    return details;
  }
  function habitRow(item) {
    const state = habitState(item), minimum = first(item, "habit_minimum").trim(), cue = first(item, "habit_cue").trim();
    const mark = state.minimum ? ["pill-ok", t.habitMinimum] : state.done ? ["pill-ok", t.habitDone]
      : state.resting ? ["pill-info", t.habitRest] : ["pill-warn", t.habitOpen];
    const guidance = [first(item, "project"), cue && fmt(t.habitCue, {text: cue}),
      minimum && fmt(t.habitSmall, {text: minimum})].filter(Boolean).join(" · ");
    const row = infoRow(item.title, guidance, mark, item, "", item);
    if (!isEditable(item)) return row;
    const actions = document.createElement("div");
    actions.className = "habit-actions";
    const choices = state.done ? [["undo-done", t.habitUndoDone]]
      : state.resting ? [["undo-rest", t.habitUndoRest]]
      : [["done", t.habitDoneAction], ...(minimum ? [["minimum", t.habitMinimumAction]] : []),
        ["rest", t.habitRestAction]];
    for (const [choice, label] of choices) {
      const button = workspaceButton(label, () => mutate(() => saveWithUndo(item,
        {status: item.status, type: item.type, title: item.title, details: habitDetails(item, choice)})));
      button.setAttribute("aria-label", label + ": " + item.title);
      actions.append(button);
    }
    row.classList.add("habit-row");
    row.append(actions);
    return row;
  }
  function renderMessages(day, notes) {
    const messages = day.messages || [], recent = notes.items || [];
    $("count-messages").textContent = messages.length ? t.messagesHeading + " " + messages.length : "";
    const nodes = [];
    if (messages.length) nodes.push(resultGroup(t.messagesHeading, messages.map(r => infoRow(r.title, r.project || "", null, r, "", null))));
    if (recent.length) nodes.push(resultGroup(t.notesHeading, recent.map(i => infoRow(i.title, first(i, "project"), null, i, "", i))));
    fill("messages", nodes, t.noMessages);
  }
  function deadlineDate(record) { return String(record.due || "").slice(0, 10); }
  function deadlineRow(record) {
    const date = deadlineDate(record);
    if (record.done) return infoRow(record.title, [date, record.project].filter(Boolean).join(" · "),
      ["pill-ok", t.deadlineDoneMark], record.item || record, date, record.item);
    const left = Math.round((Date.parse(date) - Date.parse(today)) / 86400000);
    const item = record.kind === "T" ? findItem(record) : null;
    const mark = left < 0 ? ["pill-bad", t.overdue] : left === 0 ? ["pill-warn", t.daysToday]
      : ["pill-info", fmt(t.daysLeft, {n: left})];
    const dueTime = /T(\d{2}:\d{2})/.exec(String(record.due || ""))?.[1] || "";
    return infoRow(record.title, [date + (dueTime ? " " + dueTime : ""), record.project].filter(Boolean).join(" · "),
      Number.isFinite(left) ? mark : null, item ? Object.assign({}, record, item) : record, date, item);
  }
  function updateDeadlineGraph(name, refs, day = today) {
    const counts = new Map();
    for (const ref of refs) {
      const date = deadlineDate(ref);
      if (date >= day) counts.set(date, (counts.get(date) || 0) + 1);
    }
    const next = [...counts.keys()].sort()[0];
    const bars = Array.from({length: 7}, (_, index) => counts.get(addDays(day, index)) || 0);
    miniGraphs.set(name, {bars, label: next ? fmt(t.miniDeadlines, {date: next, n: counts.get(next)}) : t.miniNoDeadlines});
  }
  const deadlineFocus = new Map();
  function projectHue(project) {
    let hash = 0;
    for (const char of String(project)) hash = (hash * 31 + char.codePointAt(0)) >>> 0;
    return 40 + hash % 280;
  }
  function renderDeadlineTimeline(refs, row, label, empty, name = "deadlines", day = today) {
    updateDeadlineGraph(name, refs, day);
    const groups = new Map();
    for (const record of refs) {
      const date = deadlineDate(record);
      if (!groups.has(date)) groups.set(date, []);
      groups.get(date).push(record);
    }
    let maxCount = 1;
    for (const records of groups.values()) maxCount = Math.max(maxCount, records.length);
    const timeline = document.createElement("div");
    timeline.className = "desk-deadline-timeline";
    timeline.append(heading(label));
    if (!groups.size) timeline.append(emptyMessage(empty));
    const focus = groups.has(deadlineFocus.get(name)) ? deadlineFocus.get(name) : "";
    if (focus) timeline.append(workspaceButton(t.deadlineShowAll, () => {
      deadlineFocus.delete(name);
      renderDeadlineTimeline(refs, row, label, empty, name, day);
    }));
    let overdueHeader = false;
    for (const [date, records] of groups) {
      if (focus && date !== focus) continue;
      const overdue = date < today;
      if (overdue && !overdueHeader) {
        timeline.append(heading(t.overdue));
        overdueHeader = true;
      }
      const group = document.createElement("section"), title = document.createElement("h3");
      group.className = "desk-deadline-day";
      group.toggleAttribute("data-overdue", overdue);
      const toggle = workspaceButton(date + " · " + fmt(t.deadlineCount, {n: records.length})
        + (date === today ? " · " + t.daysToday : ""), () => {
        if (focus) deadlineFocus.delete(name); else deadlineFocus.set(name, date);
        renderDeadlineTimeline(refs, row, label, empty, name, day);
      });
      toggle.className = "desk-deadline-focus";
      if (writable) scheduleTarget(toggle, item => rescheduleTask(item, "due", date, fmt(t.dueMovedTo, {title: item.title, date})));
      toggle.setAttribute("aria-pressed", String(Boolean(focus)));
      toggle.title = focus ? t.deadlineShowAll : fmt(t.deadlineFocus, {date});
      title.append(toggle);
      const projects = new Map();
      for (const record of records) {
        const project = record.project || record.item?.details?.project?.[0] || t.noProject;
        projects.set(project, (projects.get(project) || 0) + 1);
      }
      const track = document.createElement("div"), bar = document.createElement("span");
      track.className = "desk-deadline-track";
      track.setAttribute("aria-hidden", "true");
      track.title = fmt(t.deadlineBreakdown, {date, n: records.length,
        projects: [...projects].map(([project, n]) => project + " " + n).join(", ")});
      bar.style.inlineSize = records.length / maxCount * 100 + "%";
      for (const [project, n] of projects) {
        const segment = document.createElement("i");
        segment.style.flexGrow = String(n);
        segment.style.setProperty("--project-hue", String(projectHue(project)));
        segment.dataset.project = project;
        bar.append(segment);
      }
      track.append(bar);
      group.append(title, track);
      for (const record of records) group.append(row(record));
      timeline.append(group);
    }
    $("count-" + name).textContent = refs.length ? String(refs.length) : "";
    fill(name, [timeline], empty);
  }
  // Completed items are not in the command-center buckets, so they come from the item list.
  function completedDeadlineRefs(list, from, to) {
    const refs = [];
    for (const item of list?.items || []) {
      if (item.status !== "[x]") continue;
      const due = [item.details?.due || []].flat().map(value => String(value).slice(0, 10)).find(date => date >= from && date <= to);
      if (due) refs.push({title: item.title, due, project: item.details?.project?.[0], done: true, item});
    }
    return refs;
  }
  function renderDeadlines(day, horizon, name, done = []) {
    const refs = [...(day.due_today || []), ...(day.upcoming || []), ...done]
      .sort((a, b) => String(a.due || "").localeCompare(String(b.due || "")));
    if (horizon) {
      const overdue = [...(day.overdue || [])].sort((a, b) => String(a.due || "").localeCompare(String(b.due || "")));
      renderDeadlineTimeline([...refs, ...overdue], deadlineRow,
        fmt(t.deadlineWindow, {n: horizon}), t.noHorizonDeadlines, name);
    } else {
      updateDeadlineGraph(name, refs);
      $("count-" + name).textContent = refs.length ? String(refs.length) : "";
      fill(name, refs.map(deadlineRow), t.noDeadlines);
    }
  }
  const openDeskTask = item => ["[ ]", "[/]", "[>]", "[?]"].includes(item.status);
  const activeDeskHabit = item => ["[ ]", "[/]"].includes(item.status);
  function progressCard(label, done, total, view, detail, records) {
    const panel = document.createElement("details"), header = document.createElement("summary");
    panel.className = "desk-progress-card";
    panel.dataset.view = view;
    const title = document.createElement("strong"), count = document.createElement("span");
    title.textContent = label;
    count.className = "desk-progress-count";
    count.textContent = total ? fmt(t.progressCount, {done, total}) : t.noProgressTargets;
    header.append(title, count);
    if (total && view !== "numbers") {
      const meter = document.createElement("span");
      meter.className = "desk-progress-meter";
      meter.setAttribute("aria-hidden", "true");
      meter.style.setProperty("--progress", done / total * 100 + "%");
      header.append(meter);
    }
    if (detail) {
      const hint = document.createElement("small");
      hint.textContent = detail;
      header.append(hint);
    }
    panel.append(header);
    if (records.length) {
      for (const item of records) panel.append(widgetItem(item, first(item, "due")));
    } else panel.append(emptyMessage(t.noProgressTargets));
    return panel;
  }
  function fillProgress(nodes, cards, view, box) {
    const opened = new Set([...box.querySelectorAll("details[open][data-progress-key]")]
      .filter(card => card.dataset.progressGroup === view).map(card => card.dataset.progressKey));
    for (const [key, card] of cards) {
      card.dataset.progressKey = key;
      card.dataset.progressGroup = view;
      card.open = opened.has(key);
    }
    fill("summary", nodes, t.noProgressTargets, box);
  }
  function renderDailyProgress(records, view, due, doneDue, box) {
    const habits = records.filter(item => item.type === "H" && activeDeskHabit(item));
    const counts = {done: 0, minimum: 0, rest: 0, missing: 0};
    for (const habit of habits) {
      const state = habitState(habit);
      counts[state.done ? state.minimum ? "minimum" : "done" : state.resting ? "rest" : "missing"]++;
    }
    const grid = document.createElement("div");
    grid.className = "desk-daily-progress";
    const cards = [
      ["tasks", progressCard(t.dueTaskProgress, doneDue, due.length, view, "", due)],
      ["habits", progressCard(t.habitProgress, counts.done + counts.minimum, habits.length - counts.rest, view,
        fmt(t.habitBreakdown, counts), habits)],
    ];
    grid.append(...cards.map(([, card]) => card));
    fillProgress([grid], cards, "daily", box);
  }
  let projectMiniNames = [];
  function miniProjectOptions() {
    const names = new Set(projectMiniNames);
    if (layout.summaryProject !== undefined) names.add(layout.summaryProject);
    return [["", t.miniProjectAuto], ...[...names].map(name => [JSON.stringify(name), name || t.noProject])];
  }
  // In-progress first, then the earliest due date; undated tasks keep their file order last.
  function projectFocus(tasks) {
    const open = tasks.filter(openDeskTask);
    const due = item => [item.details?.due || []].flat().map(value => String(value).slice(0, 10)).sort()[0] || "";
    const ranked = open.map((item, index) => ({item, index, due: due(item)})).sort((a, b) =>
      (b.item.status === "[/]") - (a.item.status === "[/]") || (!a.due) - (!b.due) || a.due.localeCompare(b.due) || a.index - b.index);
    const dated = ranked.filter(entry => entry.due).map(entry => entry.due).sort();
    return {next: ranked[0]?.item || null, nearest: dated[0] || null};
  }
  function projectFocusText(tasks) {
    const {next, nearest} = projectFocus(tasks);
    return (next ? " · " + fmt(t.projectNextAction, {title: next.title}) : "") +
      (nearest ? " · " + fmt(t.projectNearestDue, {date: nearest}) : "");
  }
  function renderProjectProgress(day, records, box, graphName) {
    const overdue = new Set((day.overdue || []).filter(item => item.kind === "T").map(itemLocation));
    const projects = new Map();
    for (const item of records) {
      for (const name of new Set(item.details?.project?.length ? item.details.project : [""])) {
        if (!projects.has(name)) projects.set(name, []);
        projects.get(name).push(item);
      }
    }
    const groups = [...projects].sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0], lang));
    const metrics = groups.map(([name, tasks]) => ({name, tasks, done: tasks.filter(item => item.status === "[x]").length}));
    if (box === $("summary")) {
      projectMiniNames = metrics.map(project => project.name);
      const control = $("layout-content").querySelector('[data-key="summary-project"]');
      if (control) {
        const keep = control.value;
        control.replaceChildren(...miniProjectOptions().map(([value, label]) => new Option(label, value)));
        control.value = keep;
      }
    }
    const pinned = layout.summaryProject;
    const chosen = pinned === undefined ? metrics[0] : metrics.find(project => project.name === pinned);
    miniGraphs.set(graphName, chosen ? {meter: chosen.done / chosen.tasks.length,
      label: fmt(t.miniProjectCount, {name: chosen.name || t.noProject, done: chosen.done, total: chosen.tasks.length})} :
      {meter: 0, label: t.miniProjectMissing});
    const cards = metrics.map(({name, tasks, done}) => [name, progressCard(name || t.noProject,
      done, tasks.length, "bars", fmt(t.projectBreakdown, {
        open: tasks.filter(openDeskTask).length,
        overdue: tasks.filter(item => overdue.has(itemLocation(item))).length,
      }) + projectFocusText(tasks), tasks)]);
    fillProgress(cards.length ? [heading(t.projectProgressNote), ...cards.map(([, card]) => card)] : [], cards, "projects", box);
  }
  function renderSummary(day, all, box = $("summary"), graphName = "summary") {
    const records = all.items || [];
    const view = layout.summaryView;
    const due = records.filter(item => item.type === "T" && (openDeskTask(item) || item.status === "[x]") &&
      first(item, "due").slice(0, 10) === today);
    const doneDue = due.filter(item => item.status === "[x]").length;
    if (box === $("summary")) copySourceArgs.summary = [day, all];
    miniGraphs.set(graphName, {ratio: due.length ? doneDue / due.length : 0,
      label: fmt(t.miniProgress, {done: doneDue, total: due.length})});
    if (view === "projects") { renderProjectProgress(day, records, box, graphName); return; }
    if (view) { renderDailyProgress(records, view, due, doneDue, box); return; }
    const open = records.filter(openDeskTask);
    const done = records.filter(i => i.status === "[x]" && first(i, "done").slice(0, 10) === today);
    const overdue = (day.overdue || []).filter(r => r.kind === "T");
    const projects = new Map();
    const count = (name, key) => {
      const row = projects.get(name || "") || {open: 0, overdue: 0, done: 0};
      row[key]++; projects.set(name || "", row);
    };
    open.forEach(i => count(first(i, "project"), "open"));
    overdue.forEach(r => count(r.project, "overdue"));
    done.forEach(i => count(first(i, "project"), "done"));
    const totals = document.createElement("div");
    totals.className = "totals";
    for (const [label, value, tone] of [[t.doneToday, done.length, "ok"], [t.overdue, overdue.length, "warn"], [t.openTasks, open.length, "info"]]) {
      const cell = document.createElement("div"), number = document.createElement("strong"), name = document.createElement("span");
      cell.dataset.tone = tone;
      number.textContent = String(value); name.textContent = label; cell.append(number, name); totals.append(cell);
    }
    const nodes = [totals];
    if (projects.size) nodes.push(heading(t.projectsHeading));
    for (const [name, row] of [...projects].sort((a, b) => b[1].overdue - a[1].overdue || b[1].open - a[1].open || a[0].localeCompare(b[0], lang))) {
      const line = document.createElement("div"), text = document.createElement("div"), s = document.createElement("small");
      line.className = "task"; text.className = "tt";
      text.append(document.createTextNode(name || t.noProject)); s.textContent = fmt(t.projectCounts, row); text.append(s);
      line.append(text); nodes.push(line);
    }
    fill("summary", nodes, "", box);
  }
  // Optional work widgets share the existing detail sheet and write protection.
  const searchLimit = 50;
  const searchFields = ["q", "type", "status", "tag", "project"];
  const searchKinds = ["T", "E", "D", "R", "H", "ordinary-notes", "N", "S", "M", "J"];
  const searchStatuses = ["[ ]", "[/]", "[x]", "[-]", "[>]", "[?]", "[N]"];
  const postItemKindLabel = kind => t.kinds[searchKinds.indexOf(kind === "N" ? "ordinary-notes" : kind)];
  const savedSearchKey = "desk-saved-searches";
  const savedSearches = new Map(), searchRequests = new Map();
  let searchQuery = null, editingSearch = "", attentionRequest = 0, attentionData = null;
  const attentionFilters = () => [...$("attention-filters").querySelectorAll("input")];
  const itemLocation = ({source, line}) => JSON.stringify([source, line]);
  const isEditable = item => Boolean(writable && item?.editable && pathFor(item));
  const jsonWrite = (method, body, expectedRevision) => ({
    method, expectedRevision, headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)
  });
  function widgetAction(row, label, action) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "go";
    button.textContent = label;
    button.onclick = action;
    row.append(button);
  }
  function cardTags(text, record) {
    const tags = [record?.details?.tag || []].flat().filter(Boolean).slice(0, 4);
    if (!tags.length) return;
    const list = document.createElement("span");
    list.className = "desk-card-tags";
    for (const tag of tags) {
      const chip = document.createElement("span");
      chip.textContent = "#" + tag;
      list.append(chip);
    }
    text.append(list);
  }
  function widgetItem(item, description, ref = item, day = "") {
    const row = infoRow(ref.title, description, null, item || ref, ref.due || day, item, day);
    cardTags(row.querySelector(".tt"), item || ref);
    if (item?.status) row.dataset.status = item.status;
    if ((item || ref)?.type) row.dataset.kind = (item || ref).type;
    row.deskItem = item || null;
    if (isEditable(item) && item.type === "T" && ["[ ]", "[/]", "[>]", "[?]"].includes(item.status)) {
      widgetAction(row, t.markDone, () => showCompletion(item));
    }
    return row;
  }
  function searchValues(values) {
    return Object.fromEntries(searchFields.flatMap(key => {
      const value = typeof values?.[key] === "string" ? values[key].trim() : "";
      if (!value || (key === "type" && !searchKinds.includes(value))
          || (key === "status" && !searchStatuses.includes(value))) return [];
      return [[key, value]];
    }));
  }
  const formSearchValues = form => searchValues(Object.fromEntries(new FormData(form)));
  function updateSearchFilterCount() {
    const count = Object.keys(formSearchValues($("search-form"))).filter(key => key !== "q").length;
    $("search-filter-count").textContent = count ? String(count) : "";
  }
  async function loadSearch(name = "search", values = searchQuery) {
    const visible = () => expanded === name || widgetVisible(name);
    if (!visible() || !values) return;
    const request = Symbol(), feedback = $(name + "-feedback");
    searchRequests.set(name, request);
    feedback.textContent = t.loading;
    feedback.removeAttribute("data-failed");
    const current = () => searchRequests.get(name) === request && visible();
    const query = name === "search" ? commandItemsQuery(values) : new URLSearchParams(values);
    query.set("limit", String(searchLimit + 1));
    try {
      const data = await api("/api/items?" + query);
      if (!current()) return;
      const records = data.items || [];
      const displayed = records.slice(0, searchLimit);
      if (name === "search") commandSearchRows = displayed;
      const rows = displayed.map(item => widgetItem(item,
        [item.type, item.status, first(item, "project"), first(item, "due")].filter(Boolean).join(" · ")));
      fill(name, rows, t.searchEmpty);
      const stamp = fmt(t.updated, {time: hhmm(wallNow())});
      feedback.dataset.lastUpdated = stamp;
      feedback.textContent = records.length > searchLimit ? stamp + " · " + t.searchLimit :
        fmt(t.matchCount, {n: records.length}) + " · " + stamp;
    } catch (e) {
      if (current()) {
        feedback.textContent = [feedback.dataset.lastUpdated, t.error + e.message].filter(Boolean).join(" · ");
        feedback.setAttribute("data-failed", "");
      }
    }
  }
  function submitDeskSearch(values) {
    searchRequests.delete("search");
    $("search").replaceChildren();
    delete $("search-feedback").dataset.lastUpdated;
    searchQuery = values;
    commandMarks = [];
    commandSearchRows = null;
    $("desk-refresh-search").disabled = !searchQuery;
    if (searchQuery) return loadSearch();
    $("search-feedback").textContent = t.searchPrompt;
  }
  const loadSavedSearch = name => loadSearch(name, savedSearches.get(name)?.values ?? null);
  function readSavedSearch(entry) {
    const title = typeof entry?.title === "string" ? entry.title.trim() : "";
    const values = searchValues(entry?.values);
    return title && title.length <= 48 && Object.keys(values).length ? {title, values} : null;
  }
  function refreshSearchHeading(name) {
    const title = savedSearches.get(name)?.title || t.savedSearchTitle;
    t.blockNames[name] = title;
    const heading = $(name + "-heading");
    if (heading.hasAttribute("data-default-widget-title")) heading.dataset.defaultWidgetTitle = title;
    else heading.textContent = title;
    const criteria = $(name + "-zone").querySelector(".saved-search-criteria");
    const values = savedSearches.get(name)?.values || {};
    const labels = {q: t.searchText, type: t.type, status: t.statusLabel, tag: t.searchTag, project: t.searchProject};
    criteria.replaceChildren(...searchFields.filter(key => values[key]).map(key => {
      const chip = document.createElement("span");
      chip.className = "desk-criterion";
      const value = key === "type" ? t.kinds[searchKinds.indexOf(values[key])] : values[key];
      chip.textContent = labels[key] + " · " + value;
      return chip;
    }));
    for (const [action, label] of [["refresh", t.refresh], ["edit", t.editBtn]]) {
      $(name + "-zone").querySelector('[data-action="' + action + '"]').setAttribute("aria-label", label + ": " + widgetTitle(name));
    }
  }
  function openSavedSearch(name, values) {
    const dialog = $("saved-search-dialog"), form = $("saved-search-form");
    editingSearch = name;
    form.elements.widgetName.value = savedSearches.get(name)?.title || "";
    for (const field of searchFields) form.elements[field].value = values[field] || "";
    $("saved-search-error").textContent = "";
    $("saved-search-delete").hidden = !name;
    dialog.showModal();
    form.elements.widgetName.focus();
  }
  function clearSavedSearchResults(name) {
    searchRequests.delete(name);
    $(name).replaceChildren();
    $(name + "-feedback").textContent = "";
    delete $(name + "-feedback").dataset.lastUpdated;
    refreshSearchHeading(name);
  }
  function storeSavedSearch(name, entry) {
    const next = new Map(savedSearches);
    if (entry) next.set(name, entry);
    else next.delete(name);
    if (!saveLocalJson(savedSearchKey, Object.fromEntries(next))) {
      $("saved-search-error").textContent = t.savedSearchStoreFailed;
      return;
    }
    if (entry) savedSearches.set(name, entry);
    else savedSearches.delete(name);
    clearSavedSearchResults(name);
    const nextLayout = copyLayout(layout);
    if (!entry && !nextLayout.hidden.includes(name)) nextLayout.hidden.push(name);
    if (entry) nextLayout.hidden = nextLayout.hidden.filter(id => id !== name);
    const wasVisible = !$(name + "-zone").hidden;
    $("saved-search-dialog").close();
    changeLayout(nextLayout);
    if (entry && wasVisible) loadSavedSearch(name);
    if (!entry) {
      const target = $("search-zone").hidden ? $("layout-open") : $("save-search-open");
      target.focus();
    }
  }
  function initSavedSearches() {
    const source = $("search-form");
    const editorFields = [...source.querySelectorAll(":scope > .fld, .search-filters > .widget-fields")]
      .map(field => field.cloneNode(true));
    for (const node of editorFields) node.querySelectorAll("[id]").forEach(control => control.removeAttribute("id"));
    $("saved-search-fields").append(...editorFields);
    const saved = localJson(savedSearchKey, {});
    for (const name of SAVED_SEARCH_SLOTS) {
      const entry = readSavedSearch(saved?.[name]);
      if (entry) savedSearches.set(name, entry);
      const zone = $("saved-search-template").content.firstElementChild.cloneNode(true);
      zone.id = name + "-zone";
      zone.setAttribute("aria-labelledby", name + "-heading");
      zone.querySelector("h2").id = name + "-heading";
      zone.querySelector('[role="status"]').id = name + "-feedback";
      zone.querySelector(".saved-search-results").id = name;
      for (const [action, label, callback] of [
        ["refresh", t.refresh, () => loadSavedSearch(name)],
        ["edit", t.editBtn, () => openSavedSearch(name, savedSearches.get(name).values)]
      ]) {
        const button = zone.querySelector('[data-action="' + action + '"]');
        button.textContent = label;
        button.onclick = callback;
      }
      $("cols").append(zone);
      refreshSearchHeading(name);
    }
    $("save-search-open").onclick = () => {
      if (savedSearches.size === SAVED_SEARCH_SLOTS.length) {
        $("search-feedback").textContent = t.savedSearchFull;
        return;
      }
      openSavedSearch("", formSearchValues(source));
    };
    $("saved-search-close").onclick = () => $("saved-search-dialog").close();
    $("saved-search-delete").onclick = () => storeSavedSearch(editingSearch, null);
    $("saved-search-form").onsubmit = event => {
      event.preventDefault();
      const form = event.currentTarget, values = formSearchValues(form);
      const entry = readSavedSearch({title: form.elements.widgetName.value, values});
      if (!entry) {
        $("saved-search-error").textContent = Object.keys(values).length ? t.requiredTitle : t.searchPrompt;
        return;
      }
      const name = editingSearch || SAVED_SEARCH_SLOTS.find(slot => !savedSearches.has(slot));
      if (name) storeSavedSearch(name, entry);
    };
  }
  function renderAttention() {
    if (!attentionData) return;
    const [day, list] = attentionData, nodes = [];
    const byLocation = new Map((list.items || []).map(item => [itemLocation(item), item]));
    for (const filter of attentionFilters()) {
      if (!filter.checked) continue;
      const refs = day[filter.value] || [];
      const rows = refs.flatMap(ref => {
        if (filter.value === "overdue" && ref.kind !== "T") return [];
        const candidate = byLocation.get(itemLocation(ref));
        const item = candidate?.title === ref.title ? candidate : null;
        const reason = filter.value === "overdue" ? localReason(ref.reason) || t.overdue
          : filter.value === "messages" ? t.unread : t.unsortedReason;
        const row = widgetItem(item, [reason, ref.project].filter(Boolean).join(" · "), ref);
        if (item?.type === "M" && item.id && isEditable(item)) {
          widgetAction(row, t.acknowledge, () => mutate(() => api(
            "/api/messages/id/" + encodeURIComponent(item.id) + "/ack",
            jsonWrite("POST", {ack: nowStamp()}, recordRevisions.get(item) || null))));
        }
        return [row];
      });
      if (rows.length) nodes.push(resultGroup(filter.nextElementSibling.textContent, rows, "", filter.value));
    }
    fill("attention", nodes, t.attentionEmpty);
  }
  async function loadAttention(readCommandCenter = api) {
    if (!widgetVisible("attention")) return;
    const request = ++attentionRequest, feedback = $("attention-feedback");
    feedback.textContent = t.loading;
    feedback.removeAttribute("data-failed");
    try {
      const data = await Promise.all([
        () => readCommandCenter(scoped("/api/command-center?date=" + today + "&person=self")),
        scopedList("/api/items?type=T,D,M")
      ].map(readPath));
      if (request !== attentionRequest || !widgetVisible("attention")) return;
      attentionData = data;
      renderAttention();
      feedback.textContent = fmt(t.updated, {time: hhmm(wallNow())});
    } catch (e) {
      if (request !== attentionRequest) return;
      const last = feedback.dataset.lastUpdated;
      feedback.textContent = last ? last + " · " + t.error + e.message : t.error + e.message;
      feedback.setAttribute("data-failed", "");
      return;
    }
    feedback.dataset.lastUpdated = feedback.textContent;
  }
  function localJson(key, fallback) {
    try { return JSON.parse(localStorage.getItem(key)) ?? fallback; }
    catch (_) { return fallback; }
  }
  function saveLocalJson(key, value) {
    try { storeDeskPreference(key, JSON.stringify(value)); return true; }
    catch (_) { return false; }
  }
  function initWidgets() {
    const select = (id, entries) => {
      for (const [value, text] of [["", t.searchAll], ...entries]) {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = text;
        $(id).append(option);
      }
    };
    select("search-kind", searchKinds.map((v, i) => [v, t.kinds[i]]));
    select("search-status", searchStatuses.map(v => [v, v]));
    initSavedSearches();
    $("search-feedback").textContent = t.searchPrompt;
    $("search-form").addEventListener("input", updateSearchFilterCount);
    $("search-form").onsubmit = event => {
      event.preventDefault();
      const values = formSearchValues(event.currentTarget);
      submitDeskSearch(Object.keys(values).length ? values : null);
    };
    const saved = localJson("desk-attention-filters", null);
    for (const filter of attentionFilters()) {
      if (Array.isArray(saved)) filter.checked = saved.includes(filter.value);
      filter.onchange = () => {
        saveLocalJson("desk-attention-filters", attentionFilters().filter(i => i.checked).map(i => i.value));
        renderAttention();
      };
    }
    $("attention-refresh").onclick = () => loadAttention();
    const title = $("scratch-title"), body = $("scratch-body"), feedback = $("scratch-feedback"), button = $("scratch-save");
    let savingDraft = false;
    const draftKey = "desk-note-draft", draft = localJson(draftKey, {});
    title.value = typeof draft.title === "string" ? draft.title : "";
    body.value = typeof draft.body === "string" ? draft.body : "";
    feedback.textContent = writable ? "" : t.readonly;
    button.disabled = !writable || !title.value.trim();
    const persist = () => {
      button.disabled = !writable || savingDraft || !title.value.trim();
      if (!saveLocalJson(draftKey, {title: title.value, body: body.value})) feedback.textContent = t.draftUnavailable;
    };
    title.oninput = body.oninput = persist;
    $("scratch-form").onsubmit = event => {
      event.preventDefault();
      if (!writable || busy()) return;
      const titleValue = title.value, bodyValue = body.value;
      if (!titleValue.trim()) { feedback.textContent = t.requiredTitle; title.focus(); return; }
      savingDraft = true;
      button.disabled = true;
      feedback.textContent = t.saving;
      mutate(async () => {
        try {
          const snapshot = await api("/api/revision");
          const details = bodyValue.trim() ? {body: [bodyValue.trim()]} : {};
          await api("/api/items", jsonWrite("POST", {status: "[N]", type: "N", title: titleValue.trim(), details},
            recordRevisions.get(snapshot) || null));
          if (title.value === titleValue && body.value === bodyValue) {
            title.value = body.value = "";
            feedback.textContent = t.saved;
            persist();
          } else feedback.textContent = t.saved;
        } catch (e) {
          feedback.textContent = e.message;
          throw e;
        }
      }).finally(() => {
        savingDraft = false;
        button.disabled = !writable || !title.value.trim();
      });
    };
  }

  function renderNextAction(day, list) {
    const top = (day.next_actions || [])[0];
    if (!top) { fill("nextaction", [], t.nextActionEmpty); return; }
    const key = itemLocation(top);
    const full = ((list && list.items) || []).find(i => itemLocation(i) === key);
    const row = full ? widgetItem(full, top.project || "", top) : infoRow(top.title, top.project || "", null, top, top.due || "", null);
    if (full && isEditable(full) && full.type === "T") {
      if (full.status === "[/]") {
        const note = document.createElement("span");
        note.className = "empty";
        note.textContent = t.nextActionStarted;
        row.append(note);
      } else if (["[ ]", "[>]", "[?]"].includes(full.status)) {
        widgetAction(row, t.startTask, () => toggleStart(full));
      }
    }
    fill("nextaction", [row], "");
  }
  function renderTodayFlow(flow) {
    const entries = (flow.timeline || []).filter(e => e.kind !== "buffer");
    const nodes = [];
    const completeness = flow.completeness || {};
    if (completeness.state && completeness.state !== "complete" && (completeness.reasons || []).length) {
      const warn = document.createElement("p");
      warn.className = "empty";
      warn.textContent = fmt(t.todayFlowPartial, {reasons: completeness.reasons.join(", ")});
      nodes.push(warn);
    }
    const rows = entries.map(e => {
      const item = e.item || {};
      const when = String(e.start || "").slice(11, 16) + (e.end ? "–" + String(e.end).slice(11, 16) : "");
      return infoRow(item.title || e.kind, e.why || "", null, item, when, null);
    });
    nodes.push(resultGroup("", rows, t.todayFlowEmpty));
    fill("todayflow", nodes, "");
  }
  function renderFreeBand(result) {
    const free = (result.free || []).filter(f => f.start && f.end);
    const rows = free.map(f => infoRow(String(f.start).slice(11, 16) + "–" + String(f.end).slice(11, 16), ""));
    const nodes = [resultGroup("", rows, t.freeBandEmpty)];
    const note = document.createElement("p");
    note.className = "empty";
    note.textContent = t.freeBandAllDay;
    nodes.push(note);
    fill("freeband", nodes, "");
  }
  function renderInbox(day) {
    const inbox = day.inbox || {};
    const counts = [fmt(t.inboxPending, {n: inbox.pending_count || 0}), fmt(t.inboxDeferred, {n: inbox.deferred_count || 0})];
    const proposals = (inbox.pending || []).map(item => infoRow(item.summary || item.id, item.source || ""));
    const messages = (day.messages || []).map(item => infoRow(item.title, item.project || "", null, item, "", null));
    fill("inbox", [resultGroup(counts.join(" · "), proposals, t.inboxEmpty),
      ...(messages.length ? [resultGroup(t.messagesHeading, messages, "")] : [])], "");
  }
  function renderReview(data) {
    const summary = metricList([[t.reviewCompleted, data.completed_tasks], [t.reviewOpen, data.open_tasks], [t.reviewJournals, data.journals]]);
    const completed = [...(data.completed || [])].sort((a, b) => String(b.done || "").localeCompare(String(a.done || "")));
    fill("review", [heading([data.from, data.to].filter(Boolean).join(" – ")), summary,
      resultGroup(t.reviewCompleted, completed.slice(0, 5).map(item => infoRow(item.title,
        [item.done?.slice(0, 10), item.project].filter(Boolean).join(" · "))), t.reviewNoCompletions)], "");
  }
  function metricList(metrics) {
    const summary = document.createElement("dl");
    summary.className = "desk-widget-metrics";
    for (const [label, count] of metrics) {
      const metric = document.createElement("div"), term = document.createElement("dt"), value = document.createElement("dd");
      term.textContent = label;
      value.textContent = String(count || 0);
      metric.append(term, value);
      summary.append(metric);
    }
    return summary;
  }
  function renderStatistics(data) {
    const types = Object.fromEntries(searchKinds.map((kind, i) => [kind, t.kinds[i]]));
    const statuses = Object.fromEntries(["[ ]", "[/]", "[x]", "[-]", "[>]", "[?]", "[N]"].map((key, i) => [key, t.statsStatuses[i]]));
    const breakdown = (title, counts, labels) => {
      const rows = Object.entries(counts || {}).sort((a, b) => b[1] - a[1]).map(([key, value]) =>
        infoRow(labels[key] || key, "", ["pill-info", String(value)]));
      return resultGroup(title, rows, t.statsEmpty);
    };
    fill("statistics", [metricList([[t.statsTotal, data.total]]),
      breakdown(t.statsByType, data.by_type, types), breakdown(t.statsByStatus, data.by_status, statuses)], "");
  }
  // Journal scores share the server's mood scale; energy uses the custom_fields example values.
  const MOOD_SCORES = {bad: 1, neutral: 2, ok: 2, good: 3, great: 4};
  const ENERGY_SCORES = {low: 1, medium: 2, high: 3};
  const MOOD_UNITS = ["day", "week", "month"];
  function journalDay(item) {
    for (const key of ["done", "on", "due", "do", "from", "created", "updated"]) {
      const raw = item.details?.[key], value = String((Array.isArray(raw) ? raw[0] : raw) || "");
      if (/^\d{4}-\d{2}-\d{2}/.test(value)) return value.slice(0, 10);
    }
    return null;
  }
  function moodScore(raw, scores) {
    const value = String((Array.isArray(raw) ? raw[0] : raw) ?? "").trim().toLowerCase();
    if (!value) return null;
    if (Object.hasOwn(scores, value)) return scores[value];
    const number = Number(value);
    return Number.isFinite(number) ? number : null;
  }
  function moodBucketKey(day, unit) {
    if (unit === "month") return day.slice(0, 7);
    if (unit !== "week") return day;
    const date = new Date(day + "T00:00:00Z");
    date.setUTCDate(date.getUTCDate() - (date.getUTCDay() + 6) % 7);
    return date.toISOString().slice(0, 10);
  }
  // Every period between start and end gets a bucket, so gaps stay visible.
  function moodBuckets(journals, unit, start, end) {
    const buckets = new Map();
    for (let day = start; day <= end;) {
      const key = moodBucketKey(day, unit);
      if (!buckets.has(key)) buckets.set(key, {key, moods: [], energies: [], items: []});
      const next = new Date(day + "T00:00:00Z");
      next.setUTCDate(next.getUTCDate() + 1);
      day = next.toISOString().slice(0, 10);
    }
    for (const item of journals) {
      const day = journalDay(item);
      const bucket = day && day >= start && day <= end ? buckets.get(moodBucketKey(day, unit)) : null;
      if (!bucket) continue;
      const mood = moodScore(item.details?.mood, MOOD_SCORES), energy = moodScore(item.details?.energy, ENERGY_SCORES);
      if (mood === null && energy === null) continue;
      if (mood !== null) bucket.moods.push(mood);
      if (energy !== null) bucket.energies.push(energy);
      bucket.items.push(item);
    }
    const mean = values => values.length ? values.reduce((a, b) => a + b, 0) / values.length : null;
    return [...buckets.values()].map(({key, moods, energies, items}) =>
      ({key, mood: mean(moods), energy: mean(energies), items}));
  }
  function moodEntryLine(value, day) {
    return "[N] J " + JSON.stringify(t.moodEntryTitle) + " on:" + day + " mood:" + value;
  }
  function appendRecord(text) {
    if (!writable) { say(t.readonly, true); return Promise.resolve(); }
    return mutate(() => api("/api/items/capture",
      jsonWrite("POST", {text, expected_source_revision: rawRevision(revision)}, revision)));
  }
  function renderMood(list) {
    const unit = MOOD_UNITS.includes(layout.moodUnit) ? layout.moodUnit : "day";
    const start = addDays(today, 1 - (layout.moodDays || 30));
    const buckets = moodBuckets(list.items || [], unit, start, today);
    const recorded = buckets.filter(bucket => bucket.mood !== null || bucket.energy !== null);
    const quick = document.createElement("div");
    quick.className = "desk-mood-quick";
    quick.setAttribute("role", "group");
    quick.setAttribute("aria-label", t.moodQuick);
    for (const value of ["great", "good", "ok", "bad"]) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = t.moodValues[value];
      button.disabled = !writable;
      button.addEventListener("click", () => appendRecord(moodEntryLine(value, today)));
      quick.append(button);
    }
    miniGraphs.delete("mood");
    if (!recorded.length) {
      const empty = document.createElement("p");
      empty.className = "empty";
      empty.textContent = t.moodEmpty;
      fill("mood", [empty, quick], "");
      return;
    }
    const formatter = new Intl.NumberFormat(lang, {maximumFractionDigits: 2});
    const latest = recorded.at(-1);
    miniGraphs.set("mood", {series: buckets.slice(-14).map(bucket => bucket.mood), label: fmt(t.miniMood,
      {date: latest.key, value: latest.mood === null ? "–" : formatter.format(latest.mood)})});
    const chart = document.createElement("div");
    chart.className = "desk-mood-chart";
    const svg = svgShape("svg", {viewBox: "0 0 320 118", "aria-hidden": "true"});
    const x = i => 24 + 288 * i / Math.max(1, buckets.length - 1);
    const y = v => 104 - (v - 1) * 30;
    for (const level of [1, 2, 3, 4]) {
      const label = svgShape("text", {x: 2, y: y(level) + 4});
      label.textContent = String(level);
      svg.append(svgShape("line", {x1: 23, x2: 313, y1: y(level), y2: y(level), class: "mood-guide"}), label);
    }
    // Energy (1–3) is stretched onto the 1–4 axis so both series share one chart.
    const series = [["mood", bucket => bucket.mood], ["energy", bucket => bucket.energy === null ? null : 1 + (bucket.energy - 1) * 1.5]];
    for (const [kind, read] of series) {
      let previous = null;
      buckets.forEach((bucket, index) => {
        const value = read(bucket);
        if (value === null) { previous = null; return; }
        if (previous) svg.append(svgShape("line", {x1: x(previous[0]), x2: x(index), y1: y(previous[1]), y2: y(value), class: kind + "-line"}));
        svg.append(svgShape("circle", {cx: x(index), cy: y(value), r: 3, class: kind + "-point", "data-date": bucket.key}));
        previous = [index, value];
      });
    }
    const legend = document.createElement("p");
    legend.className = "muted desk-mood-legend";
    legend.textContent = t.moodLegend;
    const links = document.createElement("details"), summary = document.createElement("summary");
    summary.textContent = t.moodDates;
    links.open = $("mood").querySelector("details")?.open ?? false;
    links.append(summary);
    const listNode = document.createElement("ul");
    for (const bucket of recorded) {
      const row = document.createElement("li"), link = document.createElement("button");
      link.type = "button";
      link.className = "link";
      link.textContent = bucket.key + " · " + [bucket.mood === null ? null : t.moodTrend + " " + formatter.format(bucket.mood),
        bucket.energy === null ? null : t.energyLabel + " " + formatter.format(bucket.energy)].filter(Boolean).join(" · ");
      link.addEventListener("click", () => showReferencedItem(bucket.items[0]));
      row.append(link);
      listNode.append(row);
    }
    links.append(listNode);
    const period = document.createElement("p");
    period.className = "muted desk-mood-period";
    period.textContent = start + " – " + today;
    chart.append(heading(fmt(t.moodRecordedDays, {n: recorded.length})), svg, legend, period, links, quick);
    fill("mood", [chart], "");
  }
  // Time Balance: Status records become [start, end) intervals; a later-starting record
  // overrides the overlapping part of an earlier one, and time is split at midnight.
  function balanceMinute(value, offset, formatter) {
    const text = String((Array.isArray(value) ? value[0] : value) || "");
    if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(text)) return null;
    const stamp = deskWallStamp(text, offset, formatter);
    const ms = Date.parse(stamp.slice(0, 16) + ":00Z");
    return Number.isFinite(ms) ? ms / 60000 : null;
  }
  const minuteDay = minute => new Date(minute * 60000).toISOString().slice(0, 10);
  function timeBalance(items, start, end, now, unit = "day", offset = 0, formatter = null) {
    const from = Date.parse(start + "T00:00:00Z") / 60000, to = Math.min(Date.parse(end + "T00:00:00Z") / 60000 + 1440, now);
    const records = [];
    items.forEach((item, index) => {
      const begin = balanceMinute(item.details?.from, offset, formatter);
      if (begin === null) return;
      const finish = balanceMinute(item.details?.to, offset, formatter) ?? now;
      const state = String([item.details?.state || []].flat()[0] || "").trim() || t.balanceNoState;
      if (begin < to && finish > from && finish > begin) records.push({begin, finish, state, index});
    });
    records.sort((a, b) => a.begin - b.begin || a.index - b.index);
    let segments = [];
    for (const record of records) {
      segments = segments.flatMap(segment => {
        if (segment.finish <= record.begin || segment.begin >= record.finish) return [segment];
        return [segment.begin < record.begin ? {...segment, finish: record.begin} : null,
          segment.finish > record.finish ? {...segment, begin: record.finish} : null].filter(Boolean);
      });
      segments.push({begin: record.begin, finish: record.finish, state: record.state});
    }
    const key = day => unit === "week" ? moodBucketKey(day, "week") : day;
    const buckets = new Map();
    for (let minute = from; minute < to; minute = Math.min(to, Math.floor(minute / 1440) * 1440 + 1440)) {
      const bucket = key(minuteDay(minute));
      if (!buckets.has(bucket)) buckets.set(bucket, {key: bucket, states: Object.create(null), total: 0, recorded: 0});
      buckets.get(bucket).total += Math.min(to, Math.floor(minute / 1440) * 1440 + 1440) - minute;
    }
    for (const segment of segments) {
      let minute = Math.max(segment.begin, from);
      const stop = Math.min(segment.finish, to);
      while (minute < stop) {
        const edge = Math.min(stop, Math.floor(minute / 1440) * 1440 + 1440);
        const bucket = buckets.get(key(minuteDay(minute)));
        bucket.states[segment.state] = (bucket.states[segment.state] || 0) + edge - minute;
        bucket.recorded += edge - minute;
        minute = edge;
      }
    }
    return [...buckets.values()].map(bucket => ({...bucket, unrecorded: bucket.total - bucket.recorded}));
  }
  const durationText = minutes => {
    const rounded = Math.round(minutes);
    return Math.floor(rounded / 60) + ":" + String(rounded % 60).padStart(2, "0");
  };
  function renderBalance(list) {
    miniGraphs.delete("balance");
    const unit = layout.balanceUnit === "week" ? "week" : "day";
    const start = addDays(today, unit === "week" ? -27 : -6);
    const now = Math.floor(wallNow().getTime() / 60000);
    const offset = clock?.offset ?? -new Date().getTimezoneOffset();
    const buckets = timeBalance(list.items || [], start, today, now, unit, offset, workspaceDayFormatter);
    const states = [...new Set(buckets.flatMap(bucket => Object.keys(bucket.states)))].sort((a, b) => a.localeCompare(b, lang));
    if (!states.length) { fill("balance", [], t.balanceEmpty); return; }
    const recorded = buckets.reduce((sum, bucket) => sum + bucket.recorded, 0);
    const total = buckets.reduce((sum, bucket) => sum + bucket.total, 0);
    miniGraphs.set("balance", {meter: recorded / total,
      label: fmt(t.balanceSplit, {recorded: durationText(recorded), unrecorded: durationText(total - recorded)})});
    const labelOf = state => state ?? t.balanceUnrecorded;
    const rows = buckets.map(bucket => {
      const row = document.createElement("div"), label = document.createElement("span"), bar = document.createElement("span");
      row.className = "desk-balance-row";
      label.className = "desk-balance-label";
      label.textContent = bucket.key;
      bar.className = "desk-balance-bar";
      const parts = [...states.map(state => [state, bucket.states[state] || 0]), [null, bucket.unrecorded]];
      for (const [state, minutes] of parts) {
        if (!minutes) continue;
        const part = document.createElement("span");
        part.style.flexGrow = String(minutes);
        part.dataset.state = state ?? "";
        part.classList.toggle("unrecorded", state === null);
        part.style.setProperty("--hue", String(states.indexOf(state) * 67 % 360));
        part.title = labelOf(state) + " " + durationText(minutes);
        bar.append(part);
      }
      bar.setAttribute("role", "img");
      bar.setAttribute("aria-label", parts.filter(([, minutes]) => minutes).map(([state, minutes]) => labelOf(state) + " " + durationText(minutes)).join(", "));
      row.append(label, bar);
      return row;
    });
    const legend = document.createElement("ul");
    legend.className = "desk-balance-legend";
    for (const state of [...states, null]) {
      const minutes = buckets.reduce((sum, bucket) => sum + (state === null ? bucket.unrecorded : bucket.states[state] || 0), 0);
      const entry = document.createElement("li");
      entry.dataset.state = state ?? "";
      entry.classList.toggle("unrecorded", state === null);
      entry.style.setProperty("--hue", String(states.indexOf(state) * 67 % 360));
      entry.textContent = labelOf(state) + " " + durationText(minutes);
      legend.append(entry);
    }
    fill("balance", [...rows, legend], "");
  }
  function renderFocusHistory(list) {
    miniGraphs.delete("focushistory");
    const start = addDays(today, -6);
    const sessions = (list.items || []).filter(item => first(item, "record") === "focus_session")
      .map(item => ({item, day: first(item, "on") || first(item, "from").slice(0, 10), minutes: parseInt(first(item, "elapsed"), 10) || 0}))
      .filter(session => session.day >= start && session.day <= today)
      .sort((a, b) => first(b.item, "from").localeCompare(first(a.item, "from")));
    if (!sessions.length) { fill("focushistory", [], t.focusHistoryEmpty); return; }
    const total = sessions.reduce((sum, session) => sum + session.minutes, 0);
    const todayMinutes = sessions.filter(session => session.day === today).reduce((sum, session) => sum + session.minutes, 0);
    const perDay = new Map();
    for (const {day, minutes} of sessions) perDay.set(day, (perDay.get(day) || 0) + minutes);
    miniGraphs.set("focushistory", {bars: Array.from({length: 7}, (_, i) => perDay.get(addDays(start, i)) || 0),
      label: t.focusWeek + " · " + durationText(total)});
    const rows = sessions.slice(0, 20).map(({item, minutes}) => widgetItem(item,
      first(item, "from").replace("T", " ") + " · " + durationText(minutes) + " · " + (first(item, "source") === "pomodoro" ? t.pomodoro : t.task)));
    fill("focushistory", [metricList([[t.focusToday, durationText(todayMinutes)], [t.focusWeek, durationText(total)]]), ...rows], "");
  }
  // Life Calendar: one cell per week from birth, filled up to the current week.
  function lifeWeeks(birth, years, day) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(birth || "") || !(years >= 1)) return null;
    const total = Math.round(years * 52), lived = Math.floor((Date.parse(day + "T00:00:00Z") - Date.parse(birth + "T00:00:00Z")) / 604800000);
    if (!Number.isFinite(lived) || lived < 0) return null;
    return {total, lived: Math.min(lived, total)};
  }
  function renderLifeCalendar() {
    miniGraphs.delete("lifecalendar");
    const weeks = lifeWeeks(layout.lifeBirth, layout.lifeYears || 80, today);
    if (!weeks) { fill("lifecalendar", [], t.lifeCalendarSetup); return; }
    const label = fmt(t.lifeCalendarSummary, {lived: weeks.lived, total: weeks.total});
    miniGraphs.set("lifecalendar", {ratio: weeks.lived / weeks.total, label});
    const grid = document.createElement("div");
    grid.className = "desk-life-grid";
    grid.setAttribute("role", "img");
    grid.setAttribute("aria-label", label);
    const cells = document.createDocumentFragment();
    for (let index = 0; index < weeks.total; index++) {
      const cell = document.createElement("span");
      if (index < weeks.lived) cell.className = "lived";
      else if (index === weeks.lived) cell.className = "now";
      cells.append(cell);
    }
    grid.append(cells);
    fill("lifecalendar", [heading(label), grid], "");
  }
  // Completion heatmap: tasks completed per day over 12 weeks, shaded in four levels.
  function activityCounts(items, start, end) {
    const counts = new Map();
    for (const item of items) {
      if (item.status !== "[x]") continue;
      const day = first(item, "done").slice(0, 10);
      if (day >= start && day <= end) counts.set(day, (counts.get(day) || 0) + 1);
    }
    return counts;
  }
  function renderActivity(list) {
    miniGraphs.delete("activity");
    const start = addDays(today, -83), counts = activityCounts(list.items || [], start, today);
    const total = [...counts.values()].reduce((sum, n) => sum + n, 0);
    if (!total) { fill("activity", [], t.activityEmpty); return; }
    const label = fmt(t.activitySummary, {n: total}), peak = Math.max(...counts.values());
    miniGraphs.set("activity", {bars: Array.from({length: 12}, (_, w) =>
      Array.from({length: 7}, (_, d) => counts.get(addDays(start, w * 7 + d)) || 0).reduce((a, b) => a + b, 0)), label});
    const grid = document.createElement("div");
    grid.className = "desk-activity-grid";
    grid.setAttribute("role", "img");
    grid.setAttribute("aria-label", label);
    for (let i = 0; i < 84; i++) {
      const day = addDays(start, i), n = counts.get(day) || 0, cell = document.createElement("span");
      cell.dataset.level = String(n ? Math.min(4, Math.ceil(n / peak * 4)) : 0);
      cell.title = day + " · " + n;
      grid.append(cell);
    }
    fill("activity", [heading(label), grid], "");
  }
  // Relationship Map: the most-connected items on a ring, joined by their authored relations.
  const RELATION_NODE_LIMIT = 12;
  function relationLayout(graph, limit = RELATION_NODE_LIMIT) {
    const edges = (graph.edges || []).filter(edge => edge.source && edge.target && edge.source !== edge.target);
    const degree = new Map();
    for (const {source, target} of edges) {
      degree.set(source, (degree.get(source) || 0) + 1);
      degree.set(target, (degree.get(target) || 0) + 1);
    }
    const byId = new Map((graph.nodes || []).map(node => [node.id, node]));
    const ids = [...degree.keys()].filter(id => byId.has(id))
      .sort((a, b) => degree.get(b) - degree.get(a) || String(a).localeCompare(String(b))).slice(0, limit);
    const chosen = new Set(ids);
    const nodes = ids.map((id, index) => {
      const angle = -Math.PI / 2 + 2 * Math.PI * index / Math.max(1, ids.length);
      return {...byId.get(id), degree: degree.get(id), x: 150 + 110 * Math.cos(angle), y: 130 + 100 * Math.sin(angle)};
    });
    return {nodes, edges: edges.filter(edge => chosen.has(edge.source) && chosen.has(edge.target)),
      total: {nodes: degree.size, edges: edges.length}};
  }
  function renderRelations(graph) {
    miniGraphs.delete("relations");
    const map = relationLayout(graph || {});
    if (!map.nodes.length) { fill("relations", [], t.relationsEmpty); return; }
    const label = fmt(t.relationsSummary, {nodes: map.total.nodes, edges: map.total.edges});
    miniGraphs.set("relations", {ratio: map.edges.length / Math.max(1, map.total.edges), label});
    const svg = svgShape("svg", {viewBox: "0 0 300 260", class: "desk-relation-map", role: "img", "aria-label": label});
    const at = new Map(map.nodes.map(node => [node.id, node]));
    for (const edge of map.edges) {
      const a = at.get(edge.source), b = at.get(edge.target);
      const line = svgShape("line", {x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: "rel-edge", "data-relation": edge.relation});
      const tip = svgShape("title", {});
      tip.textContent = edge.relation;
      line.append(tip);
      svg.append(line);
    }
    const rows = [];
    for (const node of map.nodes) {
      const done = /\[x\]|\[-\]/.test(node.status || "");
      const dot = svgShape("circle", {cx: node.x, cy: node.y, r: 5 + Math.min(6, node.degree), class: "rel-node" + (done ? " done" : ""),
        "data-id": node.id});
      const tip = svgShape("title", {});
      tip.textContent = node.title || node.id;
      dot.append(tip);
      svg.append(dot);
      rows.push(widgetItem(null, node.degree + " · " + (node.id), {title: node.title || node.id, type: node.type, status: node.status}));
    }
    fill("relations", [heading(label), svg, ...rows], "");
  }
  function reviewQuery() {
    if ($("desk-review-period").value === "month") return "month=" + today.slice(0, 7);
    const weekday = new Date(today + "T00:00:00Z").getUTCDay();
    const start = addDays(today, -((weekday + 6) % 7));
    return "from=" + start + "&to=" + addDays(start, 6);
  }

  // Each block loads on its own, so one failing request leaves the others usable.
  const deadlineHorizonOf = (settings, name) => settings.deadlineCopies?.[name] ?? settings.deadlineHorizon;
  const deadlineWidgets = () => layout.cols.flat().filter(name => widgetType(name) === "deadlines" && visibleInColumn(name));
  const loadDeadlineWidgets = readCommandCenter =>
    Promise.all(deadlineWidgets().map(name => loadDeadlineWidget(name, readCommandCenter)));
  function loadDeadlineWidget(name, readCommandCenter = api) {
    const day = selectedDate(), horizon = deadlineHorizonOf(layout, name);
    const linked = linkDeadlines && day !== today;
    preparePanelView(name, (linked ? "date:" + day : "today:" + today) + ":" + (horizon || 0)
      + (layout.deadlineDone?.[name] ? ":done" : ""), () => {
      note(name, t.loading);
      $("count-" + name).textContent = "";
    });
    const fail = () => fill(name, [], t.loadFailed);
    const withDone = Boolean(layout.deadlineDone?.[name]);
    if (!linked) {
      const path = scoped("/api/command-center?date=" + today + "&horizon=" + (horizon || 14));
      const paths = [() => readCommandCenter(path)];
      if (withDone) paths.push(scopedList("/api/items?type=T,D"));
      return loadPanel(name, paths, (data, list) => renderDeadlines(data, horizon, name,
        withDone ? completedDeadlineRefs(list, today, addDays(today, horizon || 14)) : []), fail);
    }
    return loadPanel(name, [scopedList("/api/items?type=T,D" + (withDone ? "" : "&open_only=true"))], list => {
      const due = (list.items || []).filter(item => [item.details?.due || []].flat()
        .some(value => String(value).slice(0, 10) === day));
      if (horizon) {
        renderDeadlineTimeline(due.map(item => ({item, due: day})),
          ({item}) => widgetItem(item, day), day, t.noSelectedDeadlines, name, day);
      } else {
        updateDeadlineGraph(name, due.map(item => ({item, due: day})), day);
        $("count-" + name).textContent = due.length ? String(due.length) : "";
        fill(name, [heading(day), ...(due.length ? due.map(item => widgetItem(item, first(item, "due")))
          : [heading(t.noDueOnDate)])], "");
      }
    }, fail);
  }
  function initRecordWidgets() {
    for (const [name, [ja, en]] of Object.entries(RECORD_WIDGETS)) {
      const title = t.blockNames[name] = lang === "ja" ? ja : en;
      const zone = document.createElement("section"), header = document.createElement("div");
      const heading = document.createElement("h2"), count = document.createElement("span");
      const body = document.createElement("div");
      zone.id = name + "-zone";
      zone.className = "zone widget-zone";
      zone.hidden = true;
      zone.setAttribute("aria-labelledby", name + "-heading");
      header.className = "zh";
      heading.id = name + "-heading";
      heading.textContent = title;
      count.id = "count-" + name;
      count.className = "pill pill-info";
      count.hidden = true;
      header.append(heading, count);
      body.id = name;
      body.className = "zb widget-body";
      body.tabIndex = 0;
      body.setAttribute("aria-live", "polite");
      zone.append(header, body);
      $("col-0").append(zone);
    }
  }

  const recordWidgetStatuses = {doingtasks: "[/]", deferredtasks: "[>]", pendingtasks: "[?]"};
  const recordWidgetPaths = {
    tasks: "/api/items?type=T",
    blocked: "/api/items?type=T&blocked=true",
    notes: "/api/items?type=N,ordinary-notes",
    journals: "/api/items?type=J",
    reminders: "/api/items?type=R",
  };
  const recordValues = (item, key) => [item.details?.[key] || []].flat().filter(Boolean);
  function recordDate(value) {
    if (validDay(value)) return value;
    if (!/^\d{4}-\d\d-\d\dT\d\d:\d\d/.test(value) || !Number.isFinite(Date.parse(value))) return "";
    return deskWallStamp(value, clock?.offset ?? -new Date().getTimezoneOffset(), workspaceDayFormatter);
  }
  function newestRecordDate(item, keys, day = "") {
    return keys.flatMap(key => recordValues(item, key)).map(recordDate)
      .filter(date => date && (!day || date.slice(0, 10) === day)).sort().at(-1) || "";
  }
  function recordWidgetRows(name, records) {
    const status = recordWidgetStatuses[name];
    if (status) return records.filter(item => item.status === status).map(item => ({item}));
    if (name === "unscheduledtasks" || name === "undatedtasks") {
      const keys = name === "unscheduledtasks" ? ["do", "at", "on", "from", "moved_to"] : ["due"];
      return records.filter(item => openDeskTask(item) && !keys.some(key => recordValues(item, key).length))
        .map(item => ({item}));
    }
    if (name === "blockedtasks") return records.map(item => ({item}));
    const completed = name === "donetasks";
    return records.flatMap(item => {
      if (item.status === "[-]" || completed && item.status !== "[x]") return [];
      if (name === "notelinks" && !recordValues(item, "url").some(detailHttpUrl)) return [];
      const diaryDate = name === "recentjournals" ? newestRecordDate(item, ["on", "at", "from"]) : "";
      const date = completed ? newestRecordDate(item, ["done"], today) :
        diaryDate || newestRecordDate(item, ["updated", "created"]);
      return completed && !date ? [] : [{item, date}];
    }).sort((a, b) => b.date.localeCompare(a.date) || (b.item.line || 0) - (a.item.line || 0));
  }
  function scheduledWidgetRows(name, agenda, records, from, to) {
    const type = name === "scheduledtasks" ? "T" : "R";
    const byLocation = new Map(records.map(item => [itemLocation(item), item]));
    const seen = new Set();
    return buildWeek(agenda.records || [], from, to, clock?.offset ?? -new Date().getTimezoneOffset(), workspaceDayFormatter)
      .flatMap(entry => {
        if (entry.kind !== type || !openDeskTask(entry.record) || !calendarScheduleKeys.has(entry.key)) return [];
        const location = itemLocation(entry.record);
        const key = JSON.stringify([location, entry.record.source_id, entry.day, entry.time]);
        if (seen.has(key)) return [];
        seen.add(key);
        return [{item: byLocation.get(location), ref: entry.record, date: [entry.day, entry.time].filter(Boolean).join(" "), day: entry.day}];
      });
  }
  function renderRecordWidget(name, rows) {
    const limit = 30, shown = rows.slice(0, limit), count = $("count-" + name);
    count.hidden = !rows.length;
    count.textContent = rows.length > limit ? limit + " / " + rows.length : String(rows.length);
    fill(name, shown.map(({item, ref = item, date = "", day = ""}) => {
      const description = [date.replace("T", " ").slice(0, 16), first(item || ref, "project")].filter(Boolean).join(" · ");
      return widgetItem(item, description, ref, day);
    }), lang === "ja" ? "該当する項目はありません。" : "No matching records.");
  }
  function loadRecordWidget(name, readList = path => readPath(scopedList(path)), readAgenda = api) {
    const group = RECORD_WIDGETS[name][2], from = today;
    const reset = message => {
      $("count-" + name).hidden = true;
      note(name, message);
    };
    preparePanelView(name, from, () => reset(t.loading));
    const failure = () => reset(t.loadFailed);
    if (group === "agenda") {
      const to = addDays(from, 6), path = scoped("/api/agenda?from=" + from + "&to=" + to);
      const source = name === "scheduledtasks" ? recordWidgetPaths.tasks : recordWidgetPaths.reminders;
      return loadPanel(name, [() => readAgenda(path), () => readList(source)], (agenda, list) =>
        renderRecordWidget(name, scheduledWidgetRows(name, agenda, list.items || [], from, to)), failure);
    }
    return loadPanel(name, [() => readList(recordWidgetPaths[group])], list =>
      renderRecordWidget(name, recordWidgetRows(name, list.items || [])), failure);
  }
  let gameReady = false;
  function loadGamePanel(name, readList) {
    if (!gameReady) return LifeGame.ready().then(ok => {
      gameReady = true;
      return ok ? loadGamePanel(name, readList) : false;
    });
    const config = LifeGame.read(), link = () => {
      const a = LifeGameView.link(t.gameLink + " ↗", "/game?lang=" + lang);
      a.className = "go game-widget-link"; return a;
    };
    if (!config.enabled) {
      panelRequests.delete(name);
      fill(name, [emptyMessage(LifeGameView.words[lang].enable), link()], "");
      return Promise.resolve(true);
    }
    const endpoint = name === "gamegoals" ? "/api/items?type=T,H,N" : "/api/items?type=T,H";
    const path = scopedList(endpoint);
    return loadPanel(name, [() => readList ? readList(endpoint) : readPath(path)], list => {
      const items = list.items || [], model = LifeGame.project(items, config, today, LifeGame.readAdvanced(config));
      const onItem = id => {
        const matches = items.filter(item => String(item.id) === id && LifeGame.inScope(item, config));
        if (matches.length !== 1) return false;
        showDetail(matches[0], "", matches[0]); return true;
      };
      const views = {gameprogress: () => LifeGameView.progress(model, config, lang),
        gamequests: () => LifeGameView.quests(model, lang, Infinity, onItem), gameweekly: () => LifeGameView.weekly(model, lang),
        gameskills: () => LifeGameView.skills(model, config, lang, onItem), gamegoals: () => LifeGameView.goals(model, lang, onItem)};
      fill(name, [views[name](), link()], "");
    }, () => fill(name, [], t.loadFailed));
  }
  function loadInfoPanel(name, readCommandCenter = api, readList, readAgenda) {
    if (!widgetVisible(name)) return;
    if (["gameprogress", "gamequests", "gameweekly", "gameskills", "gamegoals"].includes(name)) return loadGamePanel(name, readList);
    if (Object.hasOwn(RECORD_WIDGETS, name)) return loadRecordWidget(name, readList, readAgenda);
    if (name === "deadlines") return loadDeadlineWidgets(readCommandCenter).then(results => !results.includes(false));
    const onFirstFailure = () => fill(name, [], t.loadFailed);
    if (name === "matrix") {
      if (!$("matrix").hasChildNodes()) note(name, t.loading);
      return loadPanel(name, [scoped("/api/priority-matrix?include_items=true")], renderMatrix, onFirstFailure);
    }
    if (name === "mood") {
      return loadPanel(name, [scopedList("/api/items?type=J")], renderMood, onFirstFailure);
    }
    if (name === "balance") return loadPanel(name, [scopedList("/api/items?type=S")], renderBalance, onFirstFailure);
    if (name === "focushistory") return loadPanel(name, [scopedList("/api/items?type=N")], renderFocusHistory, onFirstFailure);
    if (name === "activity") return loadPanel(name, [scopedList("/api/items?type=T")], renderActivity, onFirstFailure);
    if (name === "relations") return loadPanel(name, [scoped("/api/graph")], renderRelations, onFirstFailure);
    if (name === "lifecalendar") { renderLifeCalendar(); return Promise.resolve(true); }
    if (name === "review") return loadPanel(name, ["/api/review?" + reviewQuery()], renderReview, onFirstFailure);
    if (name === "nextaction") {
      return loadPanel(name, [scoped("/api/command-center?date=" + today + "&person=self"), scopedList("/api/items?type=T")], renderNextAction, onFirstFailure);
    }
    if (name === "todayflow") {
      return loadPanel(name, [scoped("/api/daily-flow?date=" + today + "&day_start=09:00&day_end=18:00")], renderTodayFlow, onFirstFailure);
    }
    if (name === "freeband") {
      return loadPanel(name, [scoped("/api/freebusy?date=" + today + "&day_start=09:00&day_end=18:00")], renderFreeBand, onFirstFailure);
    }
    const date = "/api/command-center?date=" + today;
    const all = scoped(date), own = scoped(date + "&person=self");
    const [paths, render] = {
      habits: [[scopedList("/api/items?type=H")], renderHabits],
      messages: [[() => readCommandCenter(own), scoped("/api/notes?limit=5")], renderMessages],
      summary: [[() => readCommandCenter(all), scopedList((layout.summaryView && layout.summaryView !== "projects") ||
        Object.values(layout.copyViews || {}).some(view => view.summaryView)
        ? "/api/items?type=T,H" : "/api/items?type=T")], renderSummary],
      inbox: [[() => readCommandCenter(own)], renderInbox],
      statistics: [["/api/stats/summary"], renderStatistics]
    }[name];
    return loadPanel(name, paths, render, onFirstFailure);
  }

  function addDays(iso, n) {
    const d = new Date(iso + "T00:00:00Z");
    d.setUTCDate(d.getUTCDate() + n);
    return d.toISOString().slice(0, 10);
  }
  function load() { return latestLoad = runLoad(); }
  // Each block renders as soon as its own requests finish. Resolves to false if
  // any failed; a superseded run resolves with the newer one.
  async function runLoad() {
    const mine = ++generation;
    // Share only identical reads in this refresh. A panel retry or a load
    // after a write must fetch a fresh snapshot, even if this load is pending.
    const apiReads = new Map(), listReads = new Map();
    const readOnce = (cache, path, read) => {
      if (!cache.has(path)) cache.set(path, read(path));
      return cache.get(path);
    };
    const readApi = path => readOnce(apiReads, path, api);
    const readList = path => readOnce(listReads, path, path => readPath(scopedList(path)));
    $("desk-date").value = selectedDate();
    $("open-top").href = "/?lang=" + lang;
    window.addEventListener("storage", event => {
      if (event.key === null || event.key.startsWith(LifeGame.key) || event.key.startsWith(LifeGame.advancedPrefix)) {
        for (const name of ["gameprogress", "gamequests", "gameweekly", "gameskills", "gamegoals"]) loadInfoPanel(name);
      }
    });
    updatePlannerLink();
    const results = await Promise.all([
      loadSearch(), ...SAVED_SEARCH_SLOTS.map(loadSavedSearch), loadAttention(readApi),
      loadFocus(), loadBookmarks(), loadStatusPanel(), loadTasksPanel(readApi), loadCalendarPanel(readApi),
      ...INFORMATION.map(name => loadInfoPanel(name, readApi, readList, readApi)), loadDateTargets()
    ]);
    return mine === generation ? !results.includes(false) : latestLoad;
  }
  async function syncConfig() {
    const started = performance.now();
    const config = await api("/api/config");
    today = config.today;
    configureStatus(config);
    acceptClock(config, started);
  }
  let binding = null, previewTimer = null, previewGeneration = 0, captureComposing = false;
  const syntax = () => $("capture-syntax").value;
  function resetPreview() {
    previewGeneration++;
    clearTimeout(previewTimer);
    binding = null;
    $("capture-preview").textContent = "";
    $("capture-preview").removeAttribute("data-error");
    $("capture-form").querySelector("[type=submit]").textContent = syntax() === "todo" ? t.preview : t.add;
  }
  const bitsOf = d => { const bits = []; Object.keys(d.details || {}).forEach(k => (d.details[k] || []).forEach(v => bits.push(k + ":" + v))); return bits.join(" "); };
  function livePreview() {
    resetPreview();
    const requestGeneration = previewGeneration;
    const text = $("capture-text").value.trim();
    if (captureComposing || !text || syntax() !== "quick") return;
    previewTimer = setTimeout(async () => {
      try {
        const d = await api("/api/quick/resolve", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({text})});
        if (requestGeneration !== previewGeneration) return;
        const bits = bitsOf(d);
        $("capture-preview").textContent = bits ? "→ " + d.title + "  " + bits : "";
      } catch (_) {
        // Typing can temporarily produce invalid syntax. Report errors on explicit submission.
      }
    }, 200);
  }
  async function capture(event) {
    event.preventDefault();
    const input = $("capture-text"), text = input.value.trim();
    if (captureComposing || !text || !writable || busy()) return false;
    if (/[\r\n\v\f\x1c-\x1e\u0085\u2028\u2029]/.test(input.value)) {
      $("capture-preview").setAttribute("data-error", "");
      $("capture-preview").textContent = t.captureSingleLine;
      return false;
    }
    pending = true;
    const requestGeneration = previewGeneration;
    const needsPreview = syntax() === "todo" && binding?.text !== text;
    try {
      if (needsPreview) {
        const d = await api("/api/quick/resolve", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({text, syntax: "todo"})});
        if (requestGeneration !== previewGeneration) return;
        if (!d.context_token || !d.source_revision) throw new Error(t.noRevision);
        binding = {text, token: d.context_token, rev: d.source_revision};
        $("capture-preview").textContent = "→ " + d.title + "  " + bitsOf(d) + "  " + t.reviewFirst;
        $("capture-form").querySelector("[type=submit]").textContent = t.confirmCapture;
        return;
      }
      say(t.saving, true);
      if (syntax() === "todo") {
        await api("/api/items/capture", {method: "POST", headers: {"Content-Type": "application/json", "If-Match": binding.rev},
          body: JSON.stringify({text, syntax: "todo", context_token: binding.token, expected_source_revision: binding.rev})});
      } else {
        const snap = revision;
        await api("/api/items/capture", {expectedRevision: snap, method: "POST", headers: {"Content-Type": "application/json"},
          body: JSON.stringify({text, expected_source_revision: (snap || "").replace(/^"|"$/g, "")})});
      }
      if (requestGeneration === previewGeneration) { input.value = ""; resetPreview(); }
      const fresh = await load();
      say(fresh ? t.captured : t.captured + " " + t.staleView, !fresh);
      return true;
    } catch (e) {
      if (requestGeneration === previewGeneration) {
        resetPreview();
        $("capture-preview").setAttribute("data-error", "");
        $("capture-preview").textContent = e.message;
        say("");
      } else if (!needsPreview) {
        say(e.message);
      }
      // A failed write reloads the latest data; the typed text stays.
      if (!needsPreview && !await load()) say(e.message + " " + t.staleView, true);
    } finally { pending = false; }
  }
  function initCaptureDialog() {
    const dialog = $("capture-dialog"), form = $("capture-form"), preview = $("capture-preview");
    const opener = $("capture-expand"), input = $("capture-text");
    let home = null;
    opener.disabled = !writable;
    opener.title = t.captureExpand;
    opener.onclick = () => {
      if (!writable || pending || dialog.open) return;
      home = document.createComment("capture form position");
      form.before(home);
      $("capture-dialog-body").append(form, preview);
      dialog.showModal();
      input.focus();
    };
    $("capture-dialog-close").onclick = () => { if (!pending) dialog.close(); };
    dialog.addEventListener("cancel", event => { if (pending) event.preventDefault(); });
    dialog.addEventListener("close", () => {
      if (home) { home.replaceWith(form, preview); home = null; }
      opener.focus();
    });
  }
  async function refreshDesk(manual = false) {
    if (pending) { if (manual) busy(); return; }
    // A manual retry must fetch again: joining a run already in flight would only repeat its (possibly failed) result.
    if (manual && refreshing) {
      say(t.loading, true);
      await refreshing.catch(() => {});
      if (pending) return;
      if (refreshing) { await refreshing.catch(() => {}); if (pending) return; }
    }
    if (!refreshing) {
      const control = $("desk-refresh");
      control.setAttribute("aria-busy", "true");
      refreshing = (async () => {
        let configFailure = null;
        try { await syncConfig(); } catch (error) { configFailure = error; }
        // A write may have started while the configuration request was in flight.
        if (pending) return null;
        const fresh = await load();
        if (configFailure && !pending) say(t.error + configFailure.message);
        return fresh && !configFailure;
      })().finally(() => {
        refreshing = null;
        control.removeAttribute("aria-busy");
      });
    }
    if (!manual) return;
    say(t.loading, true);
    const fresh = await refreshing;
    if (!pending && fresh !== null) say(fresh ? t.refreshed : t.refreshFailed, !fresh);
  }
  function scheduleRefresh() {
    clearInterval(refreshTimer);
    const every = einkProfile && refreshMs ? Math.max(refreshMs, 300000) : refreshMs;
    refreshTimer = refreshMs && document.visibilityState === "visible"
      ? setInterval(refreshDesk, every) : null;
  }
  function initRefresh() {
    const interval = $("desk-refresh-interval"), button = $("desk-refresh");
    interval.setAttribute("aria-label", t.refreshLabel);
    let saved;
    try { saved = localStorage.getItem("desk-refresh-interval"); } catch (_) {}
    if ([...interval.options].some(option => option.value === saved)) refreshMs = Number(saved);
    const fromUrl = urlRefreshMs(new URLSearchParams(location.search));
    if (fromUrl) {
      refreshMs = fromUrl;
      if (![...interval.options].some(option => option.value === String(fromUrl))) {
        interval.add(new Option(`${fromUrl / 1000}s`, String(fromUrl)));
      }
    }
    interval.value = String(refreshMs);
    interval.disabled = button.disabled = false;
    interval.onchange = () => {
      refreshMs = Number(interval.value);
      nextDateCheck = 0;
      try {
        localStorage.setItem("desk-refresh-interval", interval.value);
        globalThis.lifetxtDesktopDesk?.changed("desk-refresh-interval", interval.value);
      } catch (_) {}
      scheduleRefresh();
    };
    button.onclick = () => refreshDesk(true);
  }
  function syncTimers() {
    clearInterval(tickTimer);
    if (document.visibilityState === "visible") {
      tick();
      tickTimer = setInterval(tick, einkProfile ? 60000 : 1000);
    }
    scheduleRefresh();
  }
  // ---- Layout: per-browser arrangement of the screen blocks ----
  const RECORD_WIDGETS = {
    doingtasks: ["進行中タスク", "In-progress tasks", "tasks"],
    deferredtasks: ["保留タスク", "Deferred tasks", "tasks"],
    pendingtasks: ["確認待ちタスク", "Pending tasks", "tasks"],
    blockedtasks: ["依存関係で停止中", "Blocked tasks", "blocked"],
    unscheduledtasks: ["予定未設定タスク", "Unscheduled tasks", "tasks"],
    undatedtasks: ["期限未設定タスク", "Tasks without deadlines", "tasks"],
    scheduledtasks: ["予定タスク（7日間）", "Scheduled tasks (7 days)", "agenda"],
    donetasks: ["今日完了したタスク", "Tasks completed today", "tasks"],
    reminders: ["リマインダー（7日間）", "Reminders (7 days)", "agenda"],
    recentnotes: ["最近のノート", "Recent notes", "notes"],
    notelinks: ["リンク付きノート", "Notes with links", "notes"],
    recentjournals: ["最近の日誌", "Recent journals", "journals"],
  };
  const RECORD_WIDGET_NAMES = Object.keys(RECORD_WIDGETS);
  const INFORMATION = [...RECORD_WIDGET_NAMES, "gameprogress", "gamequests", "gameweekly", "gameskills", "gamegoals", "habits", "messages", "deadlines", "summary", "inbox", "review", "statistics", "nextaction", "todayflow", "freeband", "mood", "matrix", "balance", "focushistory", "lifecalendar", "relations", "activity"];
  const SAVED_SEARCH_SLOTS = ["search1", "search2", "search3"];
  const DATE_CARD_TYPES = ["period", "datecountdown"];
  const WIDGETS = [...DATE_CARD_TYPES, "commands", "search", "attention", "scratch", "postitem", "focuswork", "bookmarks", "timer", "rotation", ...SAVED_SEARCH_SLOTS];
  const EXTRAS = [...INFORMATION, ...WIDGETS];
  // Widgets whose rows can be shown as a list (default) or as visual cards.
  const VIEW_TYPES = ["tasks", "search", ...SAVED_SEARCH_SLOTS], VIEW_MODES = ["cards", "board"], CARD_TYPES = ["attention", "bookmarks"];
  const viewModesFor = type => VIEW_TYPES.includes(type) ? VIEW_MODES : CARD_TYPES.includes(type) ? ["cards"] : [];
  const BLOCKS = ["clock", "status", "next", "calendar", "tasks", "capture", ...EXTRAS];
  const FLEXIBLE = ["calendar", "tasks", ...EXTRAS];
  const RATIOS = ["balanced", "left", "right"], FONTS = ["s", "m", "l"];
  const BLOCK_FONTS = ["s", "m", "l", "xl"], ZOOM = {s: .9, m: 1, l: 1.2, xl: 1.45};
  const FREE_TRACKS = 12, FREE_STEP = 16, FREE_TOP_LIMIT = 8000, FREE_LEGACY_WIDTH = 1200;
  const DEADLINE_HORIZONS = [7, 14, 30, 90];
  const HABIT_WEEKS = [4, 12, 26, 52];
  const WIDGET_SIZES = {s: [1, 32], m: [1, 104], l: [2, 196], xl: [3, 308]};
  const MAX_HEIGHT = 2000, MIN_SPLIT = 25, MAX_SPLIT = 75, MIN_TRACK = 15;
  const MIN_HEIGHTS = {clock: 96, status: 48, next: 48, capture: 76, calendar: 168, tasks: 140,
    search: 200, attention: 168, scratch: 180, postitem: 84, period: 98, datecountdown: 98};
  const AUTO_HEIGHTS = {clock: 124, status: 92, next: 56, capture: 88, calendar: 420, tasks: 400,
    commands: 200, search: 400, focuswork: 240, timer: 400, statistics: 400, postitem: 100, period: 144, datecountdown: 144};
  const WIDGET_ACCENTS = ["blue", "green", "amber", "red", "purple"];
  const WIDGET_SURFACES = ["flat", "raised", "outline"], WIDGET_RADII = ["square", "soft", "round"];
  const WIDGET_INSETS = ["tight", "roomy"];
  const WIDGET_TITLE_LIMIT = 48;
  const POST_ITEM_KINDS = ["T", "E", "D", "R", "H", "N", "S", "M", "J"];
  const widgetType = name => name.split("~")[0];
  const isCopy = name => name.includes("~");
  const virtualTargetType = name => {
    const match = typeof name === "string" && /^virtual-([a-z0-9]+)(?:-copy-([2-9]|[1-9][0-9]+))?$/.exec(name);
    return match && BLOCKS.includes(match[1]) && match[1] !== "rotation" ? match[1] : null;
  };
  const copyLimit = 32;
  function widgetTitle(name) {
    const custom = layout.widgetOptions?.[name]?.title;
    if (custom) return custom;
    const type = widgetType(name);
    if (!isCopy(name)) return t.blockNames[type];
    const copies = layout.cols.flat().filter(id => widgetType(id) === type && isCopy(id));
    return t.blockNames[type] + " " + (copies.indexOf(name) + 2);
  }
  const normalizeWidgetQuery = value => value.normalize("NFKC").trim().toLocaleLowerCase();
  const minHeight = name => MIN_HEIGHTS[widgetType(name)] ?? 132;
  const clamp = (v, low, high) => Math.min(high, Math.max(low, Math.round(v)));
  // Information blocks start hidden at the end of the right column.
  const preset = (left, right, hidden = [], ratio = "balanced", font = "m") => ({cols: [left, [...right, ...EXTRAS]], hidden: [...hidden, ...EXTRAS], ratio, font, split: null, heights: {}, fonts: {}, densities: {}, spans: {}});
  const PRESETS = {
    standard: preset(["clock", "status", "next", "calendar"], ["tasks", "capture"]),
    clock: preset(["clock", "status", "next"], ["calendar", "tasks", "capture"], ["capture"], "left", "l"),
    tasks: preset(["tasks", "capture"], ["clock", "status", "next", "calendar"], [], "left"),
    calendar: preset(["calendar"], ["clock", "status", "next", "tasks", "capture"], [], "left"),
    workday: workPreset([["clock", "status", "next", "calendar"], ["tasks", "capture", "attention"], ["search", "scratch"]]),
    overview: workPreset([["clock", "status", "next"], ["calendar"], ["tasks", "attention"], ["deadlines", "summary"]]),
    triage: workPreset([["attention", "tasks"], ["search", "capture", "deadlines"]]),
    notes: workPreset([["search", "scratch"], ["messages", "calendar"]]),
    focus: workPreset([["focuswork", "bookmarks"], ["tasks", "calendar", "scratch"]]),
    game: {...workPreset([["gameprogress", "gameweekly", "gameskills"], ["gamequests", "gamegoals", "tasks"],
      ["focuswork", "habits", "calendar"]]),
      widgetOptions: {gameprogress: {accent: "blue"}, gameweekly: {accent: "green"},
        gameskills: {accent: "purple"}, gamequests: {accent: "blue"}, gamegoals: {accent: "amber"}}},
    daily: {...workPreset([["clock", "next", "calendar"], ["capture", "tasks", "habits", "summary"], ["deadlines", "scratch"]]),
      summaryView: "rings", deadlineHorizon: 14},
    "life-dashboard": {...workPreset([["clock", "next", "calendar"], ["capture", "summary", "tasks"], ["habits", "deadlines", "mood"]]),
      summaryView: "rings", calendarView: "clock", habitWeeks: 4, deadlineHorizon: 14},
    balance: {...workPreset([["calendar", "capture"], ["habits", "mood", "summary"]]),
      summaryView: "bars", calendarView: "timeline", habitWeeks: 12},
    analytics: {...workPreset([["summary", "review"], ["habits", "mood", "statistics"]]),
      moodDays: 90, habitWeeks: 12, summaryView: "projects"},
    ambient: {...workPreset([["clock", "next"], ["calendar", "deadlines"]]),
      calendarView: "clock", deadlineHorizon: 7, font: "l"}
  };
  // IoT-friendly short URL (#2238): ?display=NAME or ?widgets=a,b&cols=N.
  // Unknown names and values are ignored; the full `layout` parameter wins.
  const DISPLAYS = {
    "eink-small": {widgets: ["clock", "next", "tasks"], cols: 1, refresh: 300},
    "wall-large": {widgets: ["clock", "next", "calendar", "tasks", "status"], cols: 3},
    "clock-only": {widgets: ["clock"], cols: 1},
  };
  function urlWidgetLayout(query) {
    const named = DISPLAYS[query.get("display") || ""] || null;
    const listed = (query.get("widgets") || "").split(",").map(v => v.trim()).filter(v => BLOCKS.includes(v));
    const widgets = listed.length ? [...new Set(listed)] : named?.widgets;
    if (!widgets?.length) return null;
    const asked = Number(query.get("cols"));
    const count = Math.min(Number.isInteger(asked) && asked >= 1 && asked <= 4 ? asked : named?.cols || 1, widgets.length);
    const cols = Array.from({length: count}, () => []);
    widgets.forEach((name, i) => cols[i % count].push(name));
    return workPreset(cols);
  }
  function urlRefreshMs(query) {
    const raw = query.get("refresh") ?? (DISPLAYS[query.get("display") || ""]?.refresh);
    const seconds = Number(raw);
    return raw !== null && raw !== undefined && Number.isFinite(seconds) && seconds >= 10 && seconds <= 86400 ? Math.round(seconds) * 1000 : null;
  }
  function workPreset(cols) {
    const hidden = BLOCKS.filter(name => !cols.flat().includes(name));
    return {cols: [...cols.slice(0, -1), [...cols.at(-1), ...hidden]], hidden, ratio: "balanced",
      font: "m", split: null, heights: {}, fonts: {}, densities: {}, spans: {}};
  }
  const validColumns = columns => Array.isArray(columns) && columns.length >= 1 && columns.length <= 4 && columns.every(Array.isArray);
  const copyLayout = v => ({cols: v.cols.map(c => [...c]), hidden: [...v.hidden], ratio: v.ratio, font: v.font, split: v.split, heights: {...v.heights}, fonts: {...v.fonts}, densities: {...v.densities}, spans: {...v.spans},
    ...(DEADLINE_HORIZONS.includes(v.moodDays) ? {moodDays: v.moodDays} : {}),
    ...(["week", "month"].includes(v.moodUnit) ? {moodUnit: v.moodUnit} : {}),
    ...(v.balanceUnit === "week" ? {balanceUnit: "week"} : {}),
    ...(/^\d{4}-\d{2}-\d{2}$/.test(v.lifeBirth || "") ? {lifeBirth: v.lifeBirth} : {}),
    ...(Number.isInteger(v.lifeYears) && v.lifeYears >= 1 && v.lifeYears <= 130 ? {lifeYears: v.lifeYears} : {}),
    ...(HABIT_WEEKS.includes(v.habitWeeks) ? {habitWeeks: v.habitWeeks} : {}),
    ...(["rings", "bars", "numbers", "projects"].includes(v.summaryView) ? {summaryView: v.summaryView} : {}),
    ...(typeof v.summaryProject === "string" && v.summaryProject.length <= 512 ? {summaryProject: v.summaryProject} : {}),
    ...(["clock", "timeline"].includes(v.calendarView) ? {calendarView: v.calendarView} : {}),
    ...(["planned", "recorded"].includes(v.calendarSeries) ? {calendarSeries: v.calendarSeries} : {}),
    ...(["morning", "afternoon", "business"].includes(v.calendarHours) ? {calendarHours: v.calendarHours} : {}),
    ...(DEADLINE_HORIZONS.includes(v.deadlineHorizon) ? {deadlineHorizon: v.deadlineHorizon} : {}),
    ...(Object.keys(v.dateCards || {}).length ? {dateCards: Object.fromEntries(
      Object.entries(v.dateCards).map(([name, value]) => [name, {...value}]))} : {}),
    ...(Object.keys(v.deadlineCopies || {}).length ? {deadlineCopies: {...v.deadlineCopies}} : {}),
    ...(Object.keys(v.deadlineDone || {}).length ? {deadlineDone: {...v.deadlineDone}} : {}),
    ...(Object.keys(v.copyViews || {}).length ? {copyViews: Object.fromEntries(
      Object.entries(v.copyViews).map(([name, value]) => [name, {...value}]))} : {}),
    ...(v.taskHierarchy === true ? {taskHierarchy: true} : {}),
    ...(v.autoHeight === false ? {autoHeight: false} : {}),
    ...(validTrackWidths(v.widths, v.cols.length) ? {widths: [...v.widths]} : {}),
    ...(Object.keys(v.sizes || {}).length ? {sizes: {...v.sizes}} : {}),
    ...(Object.keys(v.summaryRows || {}).length ? {summaryRows: {...v.summaryRows}} : {}),
    ...(Object.keys(v.widgetOptions || {}).length ? {widgetOptions: Object.fromEntries(
      Object.entries(v.widgetOptions).map(([name, options]) => [name, {...options}]))} : {}),
    ...(Object.keys(v.views || {}).length ? {views: {...v.views}} : {}),
    ...(Object.keys(v.stackPosition || {}).length ? {stackPosition: {...v.stackPosition}} : {}),
    ...(Object.keys(v.collapseToFit || {}).length ? {collapseToFit: {...v.collapseToFit}} : {}),
    ...(Object.keys(v.alwaysFold || {}).length ? {alwaysFold: {...v.alwaysFold}} : {}),
    ...(Object.keys(v.heightGrowth || {}).length ? {heightGrowth: {...v.heightGrowth}} : {}),
    ...(v.free && typeof v.free === "object" ? {
      free: Object.fromEntries(Object.entries(v.free).map(([name, pos]) => [name, {...pos}])),
      ...(Number.isFinite(v.freeWidth) ? {freeWidth: clamp(v.freeWidth, 720, 10000)} : {})
    } : {}),
    ...(v.clock && typeof v.clock === "object" ? {clock: DeskClock.read(v.clock)} : {})});
  function validTrackWidths(widths, count) {
    return count >= 3 && Array.isArray(widths) && widths.length === count &&
      Array.from(widths).every(n => Number.isInteger(n) && n >= MIN_TRACK) &&
      widths.reduce((sum, n) => sum + n, 0) === 100;
  }
  function equalWidths(count) {
    return Array.from({length: count}, (_, i) => Math.round((i + 1) * 100 / count) - Math.round(i * 100 / count));
  }
  function adjustTrackWidth(widths, index, value) {
    const width = clamp(value, MIN_TRACK, 100 - (widths.length - 1) * MIN_TRACK);
    const spare = 100 - width - (widths.length - 1) * MIN_TRACK;
    const otherWeights = widths.map((n, i) => i === index ? 0 : n - MIN_TRACK);
    const total = otherWeights.reduce((sum, n) => sum + n, 0);
    const shares = otherWeights.map((n, i) => i === index ? 0 :
      spare * (total ? n / total : 1 / (widths.length - 1)));
    const next = shares.map((n, i) => i === index ? width : MIN_TRACK + Math.floor(n));
    const extras = 100 - next.reduce((sum, n) => sum + n, 0);
    const remainders = shares.map((n, i) => ({i, remainder: n % 1})).filter(entry => entry.i !== index);
    remainders.sort((a, b) => b.remainder - a.remainder).slice(0, extras).forEach(({i}) => { next[i]++; });
    return next;
  }
  const validLayout = v => Boolean(v) && validColumns(v.cols) &&
    validWidgets(v.cols.flat()) && Array.isArray(v.hidden) && v.hidden.every(b => v.cols.flat().includes(b)) &&
    RATIOS.includes(v.ratio) && FONTS.includes(v.font);
  function validWidgets(names) {
    return names.length <= BLOCKS.length + copyLimit && new Set(names).size === names.length &&
      BLOCKS.every(b => names.includes(b)) && names.every(name => typeof name === "string" &&
        (BLOCKS.includes(name) || (BLOCKS.includes(widgetType(name)) && /^[a-z][a-z0-9]*~[0-9a-f]{12}$/.test(name))));
  }
  // Sizes are optional so an arrangement saved before they existed still loads;
  // an unusable size is dropped without discarding the arrangement.
  // Blocks added after an arrangement was saved join it hidden.
  function addMissing(v) {
    if (!validColumns(v?.cols) || !Array.isArray(v.hidden)) return v;
    const missing = EXTRAS.filter(b => !v.cols.flat().includes(b));
    return {...v, cols: [...v.cols.slice(0, -1), [...v.cols.at(-1), ...missing]], hidden: [...new Set([...v.hidden, ...missing])]};
  }
  function readFreePosition(value) {
    if (!value || ![value.x, value.y, value.w].every(Number.isFinite)) return null;
    const x = clamp(value.x, 0, FREE_TRACKS - 1);
    return {x, y: clamp(value.y / FREE_STEP, 0, FREE_TOP_LIMIT / FREE_STEP) * FREE_STEP,
      w: clamp(value.w, 1, FREE_TRACKS - x),
      ...(Number.isFinite(value.h) ? {h: clamp(value.h, 44, MAX_HEIGHT)} : {})};
  }
  // Display settings a copy may override; data fetching stays shared with the source widget.
  const COPY_VIEW_KEYS = {calendar: ["calendarView", "calendarSeries", "calendarHours"],
    habits: ["habitWeeks"], summary: ["summaryView", "summaryProject"]};
  const COPY_VIEW_VALUES = {calendarView: ["", "list", "clock", "timeline"], calendarSeries: ["", "both", "planned", "recorded"],
    calendarHours: ["", "full", "morning", "afternoon", "business"], habitWeeks: ["", 0, ...HABIT_WEEKS],
    summaryView: ["", "list", "rings", "bars", "numbers", "projects"]};
  function viewOf(settings, name, key) {
    const own = isCopy(name) ? settings.copyViews?.[name] : null;
    if (own && Object.hasOwn(own, key)) return own[key] === "" ? undefined : own[key];
    return settings[key];
  }
  function setView(next, name, key, value) {
    if (!isCopy(name)) {
      if (value === undefined) delete next[key];
      else next[key] = value;
      return;
    }
    ((next.copyViews ??= {})[name] ??= {})[key] = value === undefined ? "" : value;
  }
  function readCopyView(value, name) {
    const keys = COPY_VIEW_KEYS[widgetType(name)];
    if (!isCopy(name) || !keys || !value || typeof value !== "object") return null;
    const view = {};
    for (const key of keys) {
      if (!Object.hasOwn(value, key)) continue;
      const raw = value[key];
      if (key === "summaryProject" ? typeof raw === "string" && raw.length <= 512 : COPY_VIEW_VALUES[key].includes(raw)) view[key] = raw;
    }
    return Object.keys(view).length ? view : null;
  }
  function readDateCard(value, name) {
    const type = widgetType(name);
    if (!DATE_CARD_TYPES.includes(type) || !value || typeof value !== "object") return null;
    const valid = raw => typeof raw === "string" && /^\d{4}-\d\d-\d\dT\d\d:\d\d$/.test(raw) &&
      Number.isFinite(Date.parse(raw + "Z")) && new Date(raw + "Z").toISOString().slice(0, 16) === raw;
    const setting = {};
    if (type === "datecountdown" && ["event", "deadline"].includes(value.source)) setting.source = value.source;
    if (type === "period" && valid(value.start)) setting.start = value.start;
    if (valid(value.end)) setting.end = value.end;
    return Object.keys(setting).length ? setting : null;
  }
  function readWidgetTitle(value) {
    if (typeof value !== "string") return "";
    const text = value.trim();
    return text.length <= WIDGET_TITLE_LIMIT && !/[\x00-\x1f\x7f]/.test(text) ? text : "";
  }
  const rotationInterval = seconds => Number.isFinite(seconds) ? clamp(seconds, 5, 300) : 30;
  function readWidgetOptions(value, name, names) {
    const options = {};
    const title = readWidgetTitle(value?.title);
    if (title) options.title = title;
    if (WIDGET_ACCENTS.includes(value?.accent)) options.accent = value.accent;
    if (WIDGET_INSETS.includes(value?.inset)) options.inset = value.inset;
    if (WIDGET_SURFACES.includes(value?.surface)) options.surface = value.surface;
    if (WIDGET_RADII.includes(value?.radius)) options.radius = value.radius;
    if (name === "capture" && value?.captureButtons && typeof value.captureButtons === "object") {
      const buttons = Object.fromEntries(CAPTURE_BUTTONS.filter(key => value.captureButtons[key] === false).map(key => [key, false]));
      if (Object.keys(buttons).length) options.captureButtons = buttons;
    }
    if (widgetType(name) === "postitem" && POST_ITEM_KINDS.includes(value?.postType) && value.postType !== "T") {
      options.postType = value.postType;
    }
    if (widgetType(name) === "rotation" && (value?.targets || value?.seconds !== undefined)) {
      const targets = Array.isArray(value?.targets) ? new Set(value.targets) : new Set();
      const layoutTargets = new Set(names.filter(id => widgetType(id) !== "rotation"));
      options.targets = [...targets].filter(id => layoutTargets.has(id) || virtualTargetType(id));
      options.seconds = rotationInterval(value?.seconds);
      const targetOptions = Object.fromEntries(options.targets.filter(id => virtualTargetType(id)).map(id => {
        const custom = readWidgetOptions(value?.targetOptions?.[id], id, names);
        return [id, custom];
      }).filter(([, custom]) => custom));
      if (Object.keys(targetOptions).length) options.targetOptions = targetOptions;
    }
    return Object.keys(options).length ? options : null;
  }
  function readLayout(saved) {
    const v = addMissing(saved);
    if (!validLayout(v)) return null;
    const number = (n, low, high) => Number.isFinite(n) ? clamp(n, low, high) : null;
    const names = v.cols.flat();
    const entries = (o, read) => Object.fromEntries(names.map(b => [b, read(o?.[b], b)]).filter(e => e[1] !== null));
    return copyLayout({...v, free: v.free && typeof v.free === "object" ? entries(v.free, readFreePosition) : null, split: v.cols.length === 2 ? number(v.split, MIN_SPLIT, MAX_SPLIT) : null,
      heights: entries(v.heights, (n, name) => number(n, minHeight(name), MAX_HEIGHT)),
      fonts: entries(v.fonts, f => BLOCK_FONTS.includes(f) ? f : null),
      densities: entries(v.densities, d => ["compact", "summary", "full", "graph"].includes(d) ? d : null),
      sizes: entries(v.sizes, size => typeof size === "string" &&
        (Object.hasOwn(WIDGET_SIZES, size) || size === "fill") ? size : null),
      dateCards: entries(v.dateCards, readDateCard),
      deadlineCopies: entries(v.deadlineCopies, (days, name) =>
        isCopy(name) && widgetType(name) === "deadlines" && (days === 0 || DEADLINE_HORIZONS.includes(days)) ? days : null),
      deadlineDone: entries(v.deadlineDone, (value, name) => value === true && widgetType(name) === "deadlines" ? true : null),
      copyViews: entries(v.copyViews, readCopyView),
      stackPosition: entries(v.stackPosition, value => value === "top" || value === "bottom" ? value : null),
      collapseToFit: entries(v.collapseToFit, value => value === true ? true : null),
      alwaysFold: entries(v.alwaysFold, value => value === true ? true : null),
      heightGrowth: entries(v.heightGrowth, value => value === "fill" || value === "none" ? value : null),
      summaryRows: entries(v.summaryRows, n => Number.isInteger(n) && n >= 1 && n <= 5 ? n : null),
      views: entries(v.views, (mode, name) => viewModesFor(widgetType(name)).includes(mode) ? mode : null),
      widgetOptions: entries(v.widgetOptions, (value, name) => readWidgetOptions(value, name, names)),
      spans: entries(v.spans, (n, name) => {
        const start = v.cols.findIndex(col => col.includes(name));
        const size = number(n, 1, v.cols.length - start);
        return size > 1 ? size : null;
      })});
  }
  let layout = copyLayout(PRESETS.standard), layoutInUrl = false;
  const zoomOf = name => ZOOM[layout.fonts[name] || layout.font];
  function shareableLayout({clock, summaryProject, dateCards, lifeBirth, lifeYears, ...placement}) {
    const sources = Object.entries(dateCards || {}).filter(([, card]) => ["event", "deadline"].includes(card?.source))
      .map(([name, card]) => [name, {source: card.source}]);
    if (sources.length) placement.dateCards = Object.fromEntries(sources);
    if (placement.copyViews) {
      const views = Object.entries(placement.copyViews).map(([name, {summaryProject: omitted, ...view}]) => [name, view])
        .filter(([, view]) => Object.keys(view).length);
      if (views.length) placement.copyViews = Object.fromEntries(views);
      else delete placement.copyViews;
    }
    return placement;
  }
  const DESK_LAYOUT_URL_LIMIT = 6144;
  const writeDeskLayoutUrl = () => layoutUrl.write(shareableLayout(layout), DESK_LAYOUT_URL_LIMIT, 8000);
  function saveLayout() {
    if (layoutInUrl) {
      if (!writeDeskLayoutUrl()) say(t.layoutTooLarge, true);
    }
    else {
      try { storeDeskPreference("desk-layout", JSON.stringify(layout)); } catch (_) {}
    }
  }
  function widgetHeight(settings, name) {
    return settings.heights[name] ?? (WIDGET_SIZES[settings.sizes?.[name]] ?
      minHeight(name) + WIDGET_SIZES[settings.sizes[name]][1] : null);
  }
  function fillsHeight(settings, name) {
    return settings.autoHeight !== false && widgetHeight(settings, name) === null &&
      (settings.heightGrowth?.[name] ? settings.heightGrowth[name] === "fill" :
        !["summary", "graph"].includes(settings.densities[name]) &&
        (settings.sizes?.[name] === "fill" || ["calendar", "tasks"].includes(widgetType(name))));
  }
  function setWidgetHeight(settings, name, value) {
    if (Number.isFinite(value)) settings.heights[name] = clamp(value, minHeight(name), MAX_HEIGHT);
    else delete settings.heights[name];
  }
  function setWidgetSpan(settings, name, span) {
    if (span > 1) settings.spans[name] = span;
    else delete settings.spans[name];
  }
  function setWidgetSize(settings, name, size, column) {
    if (size === "auto") {
      if (settings.sizes) delete settings.sizes[name];
      setWidgetSpan(settings, name, 1);
      return;
    }
    (settings.sizes ??= {})[name] = size;
    if (Object.hasOwn(WIDGET_SIZES, size)) {
      setWidgetSpan(settings, name, Math.min(WIDGET_SIZES[size][0], settings.cols.length - column));
    }
  }
  function sizeZone(name) {
    const zone = $(name + "-zone"), height = widgetHeight(layout, name), zoom = zoomOf(name);
    zone.style.zoom = zoom === 1 ? "" : zoom;
    zone.style.setProperty("--widget-zoom", zoom);
    zone.style.setProperty("--widget-min-height", minHeight(name) / zoom + "px");
    const size = layout.sizes?.[name];
    zone.dataset.widgetSize = size || (height ? "fixed" : "auto");
    zone.toggleAttribute("data-fill-height", fillsHeight(layout, name));
    zone.toggleAttribute("data-explicit-fill", layout.heightGrowth?.[name] === "fill" && fillsHeight(layout, name));
    zone.toggleAttribute("data-auto-height", !height && !fillsHeight(layout, name));
    zone.toggleAttribute("data-capture-content", name === "capture" && !height && layout.densities[name] !== "summary");
    zone.style.setProperty("--widget-default-height", Math.max(minHeight(name), AUTO_HEIGHTS[widgetType(name)] ?? 352) / zoom + "px");
    if (layout.views?.[name]) zone.dataset.view = layout.views[name];
    else delete zone.dataset.view;
    zone.toggleAttribute("data-summary-height", !height && ["summary", "graph"].includes(layout.densities[name]));
    if (!zone.hidden) widgetWidthObserver.observe(zone);
    else widgetWidthObserver.unobserve(zone);
    zone.classList.toggle("sized", Boolean(height));
    // The stored height is in screen pixels; CSS lengths inside a zoomed block are scaled.
    const preferredHeight = layout.autoHeight === false && layout.free ? freeWidgetHeight(layout, name) : height;
    if (preferredHeight) zone.style.setProperty("--block-height", preferredHeight / zoom + "px");
    else zone.style.removeProperty("--block-height");
    zone.style.setProperty("--flow-min-height", Math.max(FLEXIBLE.includes(widgetType(name)) ? 220 : 0, minHeight(name)) / zoom + "px");
  }
  // A measured threshold uses the tile's own width rather than the browser window size.
  const widgetWidthObserver = new ResizeObserver(entries => {
    for (const {target: zone} of entries) {
      const name = zone.id.slice(0, -5);
      if (zone.closest("#cols") && !zone.hidden) updateWidgetSummary(zone, name);
    }
    if ($("layout-dialog").open) refreshLayoutPreview();
  });
  function widgetDisplayMode(density, type, width, height, size) {
    if (density === "summary" || density === "graph") return "summary";
    if (density === "full" || width <= 0) return "full";
    if (type === "capture" && size === "auto") return density === "compact" || width < 380 ? "compact" : "full";
    const simple = ["clock", "status", "next"].includes(type);
    const narrow = type === "clock" ? 185 : simple ? 91 : 126;
    if (width < narrow || height > 0 && height < (simple ? 48 : 112) ||
        size === "s" && width < 260 && !simple) return "summary";
    if (density === "compact" || size === "s" || width < 220 ||
        !simple && (height > 0 && height < 190 || size === "m" && width < 320)) return "compact";
    return "full";
  }
  function summaryLineCount(height, type, limit = 5) {
    const controls = type === "timer" ? 46 : 26;
    const lineHeight = ["timer", "clock"].includes(type) ? 20 : 16;
    return Math.min(limit, Math.max(1, Math.floor((height - controls) / lineHeight)));
  }
  function currentSplit() {
    if ($("cols").hasAttribute("data-flow")) return layout.split ?? ratioWidth(layout.ratio);
    const left = $("col-0").offsetWidth, right = $("col-1").offsetWidth;
    return left + right ? clamp(left * 100 / (left + right), MIN_SPLIT, MAX_SPLIT) : 50;
  }
  const ratioWidth = ratio => ({balanced: 51, left: 63, right: 37})[ratio];
  function placeColumnSplitter() {
    const bar = $("col-splitter"), left = $("col-0");
    const cols = $("cols"), wide = cols.hasAttribute("data-flow");
    bar.hidden = deskMode() === "mobile" || freePlacementActive() || layout.cols.length !== 2 || (wide ? responsiveTracks(2) < 2 : cols.classList.contains("single"));
    if (bar.hidden) return;
    const gap = parseFloat(getComputedStyle(cols).columnGap);
    bar.style.left = (wide ? (cols.clientWidth - gap) * currentSplit() / 100 + gap / 2 :
      (left.offsetLeft + left.offsetWidth + $("col-1").offsetLeft) / 2) + "px";
    bar.setAttribute("aria-valuenow", String(currentSplit()));
  }
  function sizeColumns() {
    const cols = $("cols");
    cols.toggleAttribute("data-split", layout.split !== null);
    const width = layout.split ?? ratioWidth(layout.ratio);
    cols.style.setProperty("--left", width + "fr");
    cols.style.setProperty("--right", 100 - width + "fr");
    if (layout.cols.length === 2) dashboardFlow?.setWidths([width, 100 - width]);
    placeColumnSplitter();
  }
  // Pointer and keyboard resizing share one path: change, show, then save once.
  function resizer(bar, vertical, begin, apply, reset) {
    const finish = () => {
      editorUndo = null;
      saveLayout();
      reconcileViewportFolds();
    };
    bar.onpointerdown = e => {
      if (e.button) return;
      e.preventDefault();
      const origin = vertical ? e.clientX : e.clientY, from = begin();
      let moved = false;
      bar.setPointerCapture(e.pointerId);
      bar.onpointermove = ev => {
        const by = (vertical ? ev.clientX : ev.clientY) - origin;
        if (by || moved) { moved = true; apply(from, by); }
      };
      bar.onpointerup = bar.onpointercancel = () => {
        bar.onpointermove = bar.onpointerup = bar.onpointercancel = null;
        if (moved) finish();
      };
    };
    bar.onkeydown = e => {
      const keys = vertical ? {ArrowLeft: -1, ArrowRight: 1} : {ArrowUp: -1, ArrowDown: 1};
      if (keys[e.key]) { e.preventDefault(); apply(begin(), keys[e.key] * 16); finish(); }
      else if (e.key === "Enter" || e.key === "Home") { e.preventDefault(); reset(); finish(); }
    };
    bar.ondblclick = () => { reset(); finish(); };
  }
  function blockSplitter(name) {
    const bar = document.createElement("div");
    bar.className = "splitter row-splitter"; bar.tabIndex = 0; bar.dataset.block = name;
    bar.setAttribute("role", "separator"); bar.setAttribute("aria-orientation", "horizontal");
    bar.setAttribute("aria-label", fmt(t.splitBlock, {name: widgetTitle(name)}));
    const setHeight = height => {
      setWidgetHeight(layout, name, height);
      sizeZone(name);
      if (freePlacementActive()) dashboardFlow?.setWidths();
    };
    resizer(bar, false, () => $(name + "-zone").getBoundingClientRect().height,
      (from, by) => {
        const scale = freePlacementActive() ? freeHeightScale() : 1;
        setHeight((from + by) / scale);
      }, () => setHeight(null));
    return bar;
  }
  function initColumnSplitter() {
    resizer($("col-splitter"), true,
      () => ({split: layout.split ?? currentSplit(), width: $("cols").clientWidth - parseFloat(getComputedStyle($("cols")).columnGap)}),
      (from, by) => { layout.split = clamp(from.split + by * 100 / (from.width || 1), MIN_SPLIT, MAX_SPLIT); sizeColumns(); },
      () => { layout.split = null; sizeColumns(); });
    $("col-splitter").setAttribute("aria-label", t.splitColumns);
    const canvas = $("cols");
    let mode = landscapeWidths.map(query => query.matches).join();
    let frame = null;
    function syncViewport() {
      frame = null;
      if (canvas.clientHeight) canvas.style.setProperty("--desk-available-height", canvas.clientHeight + "px");
      const nextMode = landscapeWidths.map(query => query.matches).join();
      if (nextMode !== mode) {
        mode = nextMode;
        expandedToFit.clear();
        applyLayout();
        if ($("layout-dialog").open && !$("layout-content").hidden) restoreEditorViewport();
      } else reconcileViewportFolds();
      placeColumnSplitter();
      previewFlow?.refresh();
    }
    const schedule = () => { if (frame === null) frame = requestAnimationFrame(syncViewport); };
    syncViewport();
    new ResizeObserver(schedule).observe(canvas);
    for (const breakpoint of landscapeWidths) breakpoint.addEventListener("change", schedule);
    window.addEventListener("resize", schedule, {passive: true});
    document.addEventListener("fullscreenchange", schedule);
  }
  const blockAvailable = name => !SAVED_SEARCH_SLOTS.includes(widgetType(name)) || savedSearches.has(widgetType(name));
  const widgetVisible = (name, settings = layout) => settings.cols.some(col =>
    col.some(id => widgetType(id) === name && !settings.hidden.includes(id)));
  const copyObservers = new Map(), copyRefreshers = new Map(), copySourceArgs = {};
  // Render a copy into a detached snapshot so its observers and controls do not
  // trigger renders or replace focused elements in the original widget.
  function copyViewSnapshot(name, type, source) {
    const keys = COPY_VIEW_KEYS[type], view = layout.copyViews?.[name];
    if (!keys || !view || type !== "calendar" && !copySourceArgs[type]) {
      miniGraphs.delete(name);
      return null;
    }
    const snapshot = source.cloneNode(true);
    const box = snapshot.querySelector(type === "calendar" ? "#timeline" : "#" + type);
    const render = {calendar: renderTimeline, habits: renderHabits, summary: renderSummary}[type];
    const saved = keys.map(key => [key, Object.hasOwn(layout, key), layout[key]]);
    try {
      for (const key of keys) {
        if (!Object.hasOwn(view, key)) continue;
        if (view[key] === "") delete layout[key];
        else layout[key] = view[key];
      }
      render(...(copySourceArgs[type] || []), box, name);
      return snapshot;
    } finally {
      for (const [key, had, value] of saved) {
        if (had) layout[key] = value;
        else delete layout[key];
      }
    }
  }
  // Copies and rotations share the same display-only projection of live content.
  function renderWidgetProjection(source, snapshot, projection, interactive = false) {
    const snapshotControls = [...snapshot.querySelectorAll("button, a, input, select, textarea")];
    snapshotControls.forEach((control, index) => {
      control.dataset.rotationControlIndex = String(index);
      if (interactive && ["INPUT", "SELECT", "TEXTAREA"].includes(control.tagName)) {
        control.tabIndex = 0;
        control.setAttribute("aria-readonly", "true");
        if ("readOnly" in control) control.readOnly = true;
      }
    });
    const fields = source.querySelectorAll("textarea");
    if (!interactive) snapshot.querySelectorAll("textarea").forEach((field, index) => {
      const text = document.createElement("p");
      text.className = "widget-copy-draft";
      text.textContent = fields[index].value;
      field.replaceWith(text);
    });
    const strippedControls = interactive ? "" : ", .desk-date-controls, .desk-panel-refresh, .desk-widget-actions, .habit-actions, #desk-pomo-settings";
    snapshot.querySelectorAll((interactive ? "[hidden], " : "input, select, textarea, [hidden], ") +
      ".zh, .desk-custom-widget-heading, .desk-widget-summary, .desk-folded-widget, .desk-collapse-widget" + strippedControls)
      .forEach(node => node.remove());
    if (!interactive) for (const control of snapshot.querySelectorAll("button, a")) {
      const text = document.createElement("span");
      text.className = control.className;
      for (const attr of ["data-habit-day", "data-date", "title"]) {
        if (control.hasAttribute(attr)) text.setAttribute(attr, control.getAttribute(attr));
      }
      text.append(...control.childNodes);
      control.replaceWith(text);
    }
    for (const node of snapshot.querySelectorAll("[id], [name], [for], [aria-labelledby], [aria-describedby], [aria-live], [autofocus]")) {
      for (const attribute of ["id", "name", "for", "aria-labelledby", "aria-describedby", "aria-live", "autofocus"]) node.removeAttribute(attribute);
    }
    projection.replaceChildren(...snapshot.childNodes);
  }
  function watchWidget(source, render, zone) {
    let frame = null;
    const schedule = () => {
      if (frame !== null) return;
      frame = requestAnimationFrame(() => {
        frame = null;
        if (zone.isConnected && !zone.hidden) render();
      });
    };
    const observer = new MutationObserver(schedule);
    observer.observe(source, {childList: true, subtree: true, characterData: true, attributes: true,
      attributeFilter: ["class", "hidden", "data-now", "value"]});
    source.addEventListener("input", schedule);
    render();
    return {schedule, disconnect() {
      observer.disconnect();
      source.removeEventListener("input", schedule);
      cancelAnimationFrame(frame);
    }};
  }
  function widgetView(name) {
    const existing = $(name + "-zone");
    if (existing || !isCopy(name)) return existing;
    const type = widgetType(name), source = $(type + "-zone");
    const zone = document.createElement("section");
    zone.id = name + "-zone";
    zone.className = "zone widget-zone";
    const head = document.createElement("div"), title = document.createElement("h2");
    head.className = "zh";
    title.textContent = widgetTitle(name);
    head.append(title);
    const body = document.createElement("div");
    body.className = "zb widget-body";
    zone.append(head, body);
    if (type === "rotation") return zone;
    if (type === "timer") {
      zone.classList.add("elapsed-widget");
      body.replaceWith(source.querySelector(".widget-body").cloneNode(true));
      for (const node of zone.querySelectorAll("[id]")) {
        if (node.id === "desk-elapsed-toggle" || node.id === "desk-elapsed-reset") node.remove();
        else node.id = elapsedId(name, node.id);
      }
      initElapsedWidget(name, zone);
    } else if (DATE_CARD_TYPES.includes(type)) {
      body.classList.add("desk-date-card-body");
      body.append(...source.querySelector(".desk-date-card-body").cloneNode(true).childNodes);
    } else if (type === "deadlines") {
      body.id = name;
      body.tabIndex = 0;
      const count = document.createElement("span");
      count.id = "count-" + name;
      count.className = "pill pill-info";
      head.append(count);
      zone.dataset.widgetCopy = name;
      // Refresh controls need a mounted widget so they can share the normal panel handlers.
      $("cols").append(zone);
      attachPanelRefresh(name, () => loadDeadlineWidget(name));
    } else if (type === "commands") {
      body.replaceWith(source.querySelector(".widget-body").cloneNode(true));
      initCommandWidget(zone);
    } else if (type === "postitem") {
      const button = source.querySelector("[data-post-item]").cloneNode(true);
      initPostItemButton(button, name);
      body.append(button);
    } else {
      head.append(workspaceButton(t.openWidget, () => showExpandedWidget(type, true)));
      const projection = document.createElement("div");
      projection.className = "widget-copy-content";
      body.append(projection);
      const observer = watchWidget(source, () => {
        const snapshot = copyViewSnapshot(name, type, source) || source.cloneNode(true);
        renderWidgetProjection(source, snapshot, projection);
        if (zone.dataset.widgetDisplay === "summary") refreshWidgetSummary(zone);
      }, zone);
      copyRefreshers.set(name, observer.schedule);
      copyObservers.set(name, observer.disconnect);
    }
    return zone;
  }
  const rotations = new Map();
  function startRotation(zone, targets, seconds, targetOptions = {}) {
    const header = zone.querySelector(".zh"), body = zone.querySelector(".zb");
    const previous = workspaceButton("‹", () => show(-1));
    const next = workspaceButton("›", () => show(1));
    for (const [button, label] of [[previous, t.rotationPrevious], [next, t.rotationNext]]) {
      button.title = label;
      button.setAttribute("aria-label", label);
      button.disabled = targets.length < 2;
    }
    header.replaceChildren(header.querySelector("h2"), previous, next);
    if (!targets.length) {
      delete zone.dataset.rotationTarget;
      body.textContent = t.rotationEmpty;
      return () => {};
    }
    const targetType = target => virtualTargetType(target) || widgetType(target);
    const targetWidget = target => virtualTargetType(target) ? targetType(target) : target;
    const targetTitle = target => {
      const customTitle = targetOptions[target]?.title;
      return customTitle || (virtualTargetType(target) ? t.blockNames[targetType(target)] + t.rotationAdditionalTarget : widgetTitle(target));
    };
    const targetZone = target => $(virtualTargetType(target) ? targetType(target) + "-zone" : target + "-zone");
    const open = workspaceButton("", () => showExpandedWidget(targetWidget(targets[index]), true));
    open.classList.add("desk-rotation-open");
    const projection = document.createElement("div");
    projection.className = "widget-copy-content";
    projection.classList.add("desk-rotation-live");
    body.replaceChildren(open, projection);
    const motion = matchMedia("(prefers-reduced-motion: reduce)");
    const events = new AbortController(), options = {signal: events.signal};
    let index = targets.indexOf(zone.dataset.rotationTarget), observer, timeout, activeSource;
    let hovered = zone.matches(":hover");
    let focused = zone.contains(document.activeElement);
    const canRotate = () => targets.length > 1 && !hovered && !focused && !motion.matches && !document.hidden;
    function schedule() {
      clearTimeout(timeout);
      if (canRotate()) {
        timeout = setTimeout(() => {
          if (canRotate()) show(1);
        }, seconds * 1000);
      }
    }
    function show(step) {
      index = (index + step + targets.length) % targets.length;
      const name = targets[index], source = targetZone(name);
      activeSource = source;
      zone.dataset.rotationTarget = name;
      open.textContent = targetTitle(name);
      applyWidgetDecoration(projection, targetOptions[name]);
      refreshWidgetSummary(zone);
      body.scrollTop = 0;
      observer?.disconnect();
      observer = watchWidget(source, () => renderWidgetProjection(source, source.cloneNode(true), projection, true), zone);
      schedule();
    }
    const activateControl = (control, focus = false) => {
      const controlIndex = Number(control?.dataset.rotationControlIndex);
      const liveControls = activeSource ? activeSource.querySelectorAll("button, a, input, select, textarea") : [];
      const live = Number.isInteger(controlIndex) ? liveControls[controlIndex] : null;
      if (!live) return;
      const name = targetWidget(targets[index]);
      showExpandedWidget(name, true);
      if (focus || ["INPUT", "SELECT", "TEXTAREA"].includes(live.tagName)) {
        requestAnimationFrame(() => live.focus({preventScroll: true}));
      } else live.click();
    };
    projection.addEventListener("click", event => {
      const control = event.target.closest("[data-rotation-control-index]");
      if (!control) return;
      event.preventDefault();
      event.stopPropagation();
      activateControl(control);
    }, options);
    projection.addEventListener("focusin", event => {
      const control = event.target.closest("[data-rotation-control-index]");
      if (control && ["INPUT", "SELECT", "TEXTAREA"].includes(control.tagName)) activateControl(control, true);
    }, options);
    zone.addEventListener("pointerenter", () => { hovered = true; schedule(); }, options);
    zone.addEventListener("pointerleave", () => { hovered = false; schedule(); }, options);
    zone.addEventListener("focusin", () => { focused = true; schedule(); }, options);
    zone.addEventListener("focusout", event => { focused = zone.contains(event.relatedTarget); schedule(); }, options);
    motion.addEventListener("change", schedule, options);
    document.addEventListener("visibilitychange", schedule, options);
    show(index < 0 ? 1 : 0);
    return () => {
      events.abort();
      clearTimeout(timeout);
      observer.disconnect();
    };
  }
  function syncRotations() {
    const rotationTargetAvailable = name => {
      if (typeof name !== "string") return false;
      const virtualType = virtualTargetType(name);
      if (virtualType) {
        const type = virtualType;
        return BLOCKS.includes(type) && type !== "rotation" && blockAvailable(type) && Boolean($(type + "-zone"));
      }
      return layout.cols.flat().includes(name) && widgetType(name) !== "rotation" && visibleInColumn(name) && Boolean($(name + "-zone"));
    };
    const active = layout.cols.flat().filter(name => widgetType(name) === "rotation" && visibleInColumn(name) &&
      (name === expanded || !isWidgetFolded(name)) && !$("desk").hasAttribute("data-private"));
    for (const [name, rotation] of rotations) {
      if (!active.includes(name)) {
        rotation.stop();
        rotations.delete(name);
      }
    }
    for (const name of active) {
      const zone = $(name + "-zone"), settings = layout.widgetOptions?.[name];
      const targets = (settings?.targets || []).filter(rotationTargetAvailable);
      const seconds = settings?.seconds ?? 30;
      const targetOptions = settings?.targetOptions || {};
      const key = JSON.stringify([seconds, targets.map(id => [id, widgetTitle(virtualTargetType(id) || id), targetOptions[id] || null])]);
      const current = rotations.get(name);
      if (current?.key === key) continue;
      current?.stop();
      rotations.set(name, {key, stop: startRotation(zone, targets, seconds, targetOptions)});
    }
  }
  function pruneWidgetCopies() {
    const kept = new Set(layout.cols.flat());
    for (const zone of document.querySelectorAll("[data-widget-copy]")) {
      const name = zone.dataset.widgetCopy;
      if (kept.has(name) && !layout.hidden.includes(name) && blockAvailable(name)) continue;
      copyObservers.get(name)?.();
      copyObservers.delete(name);
      copyRefreshers.delete(name);
      elapsedWidgets.delete(name);
      panelRequests.delete(name);
      panelViews.delete(name);
      miniGraphs.delete(name);
      panelUpdates.delete(name);
      widgetWidthObserver.unobserve(zone);
      zone.remove();
    }
  }
  // Each track advances independently. A span waits for the tallest track it covers.
  function widgetFlow(columns, spans, tracks, gap, heightOf) {
    const bottoms = Array(tracks).fill(0), positions = {};
    for (let first = 0; first < columns.length; first += tracks) {
      const band = columns.slice(first, first + tracks);
      bottoms.fill(Math.max(...bottoms));
      for (let index = 0; index < Math.max(...band.map(col => col.length)); index++) {
        for (let column = 0; column < band.length; column++) {
          const name = band[column][index];
          if (!name) continue;
          const span = Math.min(spans[name] || 1, band.length);
          const start = Math.min(column, band.length - span);
          const top = Math.max(...bottoms.slice(start, start + span));
          positions[name] = {first, count: band.length, start, span, top};
          bottoms.fill(top + heightOf(name) + gap, start, start + span);
        }
      }
    }
    return positions;
  }
  function flowDimensions(position, widths, gap) {
    const {first, count, start, span} = position;
    const band = widths.slice(first, first + count);
    const sum = values => values.reduce((total, value) => total + value, 0);
    const total = sum(band), gutters = (count - 1) * gap;
    const left = sum(band.slice(0, start)) / total, width = sum(band.slice(start, start + span)) / total;
    return {
      left: "calc(" + left * 100 + "% + " + (start * gap - left * gutters) + "px)",
      width: "calc(" + width * 100 + "% + " + ((span - 1) * gap - width * gutters) + "px)"
    };
  }
  const landscapeWidths = [
    "(max-width: 720px), (max-width: 1024px) and (any-pointer: coarse) and (orientation: portrait), " +
      "(max-width: 959px) and (any-pointer: coarse), (max-height: 539px) and (max-width: 1024px) and (any-pointer: coarse)",
    "(max-width: 1059px)",
    "(max-width: 1319px)"
  ].map(query => matchMedia(query));
  const deskDisplayModes = ["auto", "desktop", "mobile"];
  let displayPreference = "auto";
  const deskMode = () => displayPreference === "auto" ? (landscapeWidths[0].matches ? "mobile" : "desktop") : displayPreference;
  let foldedWidgets = {desktop: new Set(), mobile: new Set()};
  let automaticFolds = new Set();
  const expandedToFit = new Set();
  const hasPersistentFold = name => layout.alwaysFold?.[name] === true || foldedWidgets[deskMode()].has(name);
  const isWidgetFolded = name => hasPersistentFold(name) || automaticFolds.has(name);
  function setWidgetFolded(name, folded) {
    const active = foldedWidgets[deskMode()];
    if (folded) expandedToFit.delete(name);
    if (!folded && automaticFolds.has(name)) expandedToFit.add(name);
    const changed = active.has(name) !== folded;
    if (folded) active.add(name);
    else active.delete(name);
    if (changed) saveLocalJson("desk-folded-widgets", {
      desktop: [...foldedWidgets.desktop], mobile: [...foldedWidgets.mobile]
    });
    applyLayout();
  }
  function renderFoldedWidget(zone, name) {
    const folded = isWidgetFolded(name);
    zone.toggleAttribute("data-folded", folded);
    zone.toggleAttribute("data-auto-folded", automaticFolds.has(name));
    let opener = zone.querySelector(":scope > .desk-folded-widget");
    let collapse = zone.querySelector(".desk-collapse-widget");
    const title = widgetTitle(name);
    if (!collapse) {
      collapse = workspaceButton("−", () => {
        setWidgetFolded(name, true);
        zone.querySelector(".desk-folded-widget").focus({preventScroll: true});
      });
      collapse.classList.add("desk-collapse-widget");
      collapse.setAttribute("aria-expanded", "true");
      zone.append(collapse);
    }
    const collapseLabel = fmt(t.collapseWidget, {title});
    collapse.title = collapseLabel;
    collapse.setAttribute("aria-label", collapseLabel);
    if (!folded) { opener?.remove(); return; }
    if (!opener) {
      opener = workspaceButton("", () => {
        if (layout.alwaysFold?.[name]) { showExpandedWidget(name); return; }
        setWidgetFolded(name, false);
        zone.tabIndex = -1;
        zone.focus({preventScroll: true});
      });
      opener.classList.add("desk-folded-widget");
      opener.setAttribute("aria-expanded", "false");
      zone.prepend(opener);
    }
    opener.textContent = title;
    opener.title = layout.alwaysFold?.[name] ? t.alwaysFold : automaticFolds.has(name) ? t.collapsedToFit : "";
    if (layout.alwaysFold?.[name]) opener.setAttribute("aria-haspopup", "dialog");
    else opener.removeAttribute("aria-haspopup");
    opener.setAttribute("aria-label", fmt(t.expandFolded, {title}));
  }
  const responsiveTracks = count => Math.min(count, deskMode() === "mobile" ? 1 :
    landscapeWidths[1].matches || (count === 4 && landscapeWidths[2].matches) ? 2 : count);
  function layoutWidths() {
    if (layout.cols.length === 2) {
      const split = layout.split ?? ratioWidth(layout.ratio);
      return [split, 100 - split];
    }
    return layout.widths ?? equalWidths(layout.cols.length);
  }
  const freePlacementActive = () => Boolean(layout.free && responsiveTracks(2) > 1);
  const usesWidgetFlow = columns => deskMode() !== "mobile" && (freePlacementActive() ||
    columns.filter(col => col.length).length > 1 && columns.flat().some(name => layout.spans[name] > 1));
  const visibleInColumn = name => blockAvailable(name) && !layout.hidden.includes(name);
  const stackPosition = name => layout.stackPosition?.[name] || "middle";
  function desktopColumns() {
    const tracks = responsiveTracks(layout.cols.length);
    const columns = Array.from({length: tracks}, () => []);
    layout.cols.forEach((names, index) => columns[index % tracks].push(...names));
    return columns;
  }
  function viewportFolds() {
    const folded = new Set();
    if (!layout.collapseToFit || layout.autoHeight === false || deskMode() !== "desktop" ||
        usesWidgetFlow(layout.cols.map(col => col.filter(visibleInColumn)))) return folded;
    const height = $("cols").clientHeight - 4;
    if (height <= 0) return folded;
    for (const col of desktopColumns()) {
      const names = col.filter(name => visibleInColumn(name) && name !== expanded);
      const groups = new Set(names.map(stackPosition));
      const minimum = name => {
        const floor = minHeight(name), fixed = widgetHeight(layout, name);
        if (fixed) return Math.min(fixed, Math.max(height, floor));
        if (["summary", "graph"].includes(layout.densities[name])) return 72;
        if (stackPosition(name) === "middle") return floor;
        const preferred = AUTO_HEIGHTS[widgetType(name)] ?? 352;
        return Math.max(floor, Math.min(height * .48, preferred));
      };
      let required = names.reduce((sum, name) =>
        sum + (hasPersistentFold(name) ? 46 * zoomOf(name) : minimum(name)),
        (names.length - groups.size) * 8 + Math.max(0, groups.size - 1) * 6);
      if (required <= height) for (const name of names) expandedToFit.delete(name);
      const candidates = names.filter(name => layout.collapseToFit[name] && !hasPersistentFold(name) &&
        !expandedToFit.has(name) && !$(name + "-zone")?.contains(document.activeElement));
      // Give pinned cards priority, then fold the last member of the scrolling stack first.
      candidates.reverse().sort((a, b) => Number(stackPosition(a) !== "middle") - Number(stackPosition(b) !== "middle"));
      for (const name of candidates) {
        if (required <= height) break;
        const saving = minimum(name) - 46 * zoomOf(name);
        if (saving <= 0) continue;
        folded.add(name);
        required -= saving;
      }
    }
    return folded;
  }
  function reconcileViewportFolds() {
    if (!layout.collapseToFit) return;
    const next = viewportFolds();
    if (next.size === automaticFolds.size && [...next].every(name => automaticFolds.has(name))) return;
    applyLayout();
    if ($("layout-dialog").open && !$("layout-content").hidden) restoreEditorViewport();
  }
  function stackScroll(zone) {
    const col = zone.closest(".col"), middle = col?.querySelector(".desk-stack-middle");
    const offset = zone.closest(".desk-stack-middle") ? middle.scrollTop :
      middle && zone.closest(".desk-stack-bottom") ? middle.scrollHeight - middle.clientHeight : 0;
    return (col?.scrollTop || 0) + offset;
  }
  let dashboardFlow = null, previewFlow = null;
  function fillFlowHeights(columns, spans, tracks, gap, heights, available, fills) {
    const filled = {...heights};
    for (const [index, name] of fills.entries()) {
      const positions = widgetFlow(columns, spans, tracks, gap, id => filled[id]);
      const origin = positions[name], affected = new Set();
      let bottom = origin.top + filled[name], bandBottom = 0, layoutBottom = 0, reached = false;
      for (const [id, position] of Object.entries(positions)) {
        const edge = position.top + filled[id];
        layoutBottom = Math.max(layoutBottom, edge);
        if (position.first !== origin.first) continue;
        bandBottom = Math.max(bandBottom, edge);
        if (id === name) reached = true;
        if (!reached) continue;
        const slots = Array.from({length: position.span}, (_, i) => position.start + i);
        if (id !== name && !slots.some(slot => affected.has(slot))) continue;
        slots.forEach(slot => affected.add(slot));
        bottom = Math.max(bottom, edge);
      }
      // Only fills stacked below this one compete for the same slack; a fill in a
      // parallel track beside it (e.g. both above a spanning widget) does not.
      const originEnd = origin.top + filled[name] - 0.5;
      const sharing = fills.slice(index + 1).filter(id => {
        const candidate = positions[id];
        return candidate.first === origin.first && candidate.top >= originEnd &&
          Array.from({length: candidate.span}, (_, slot) => candidate.start + slot).some(slot => affected.has(slot));
      }).length;
      // In a folded layout the next band starts after the tallest track in this one.
      const slack = Math.min(available - bottom, available - layoutBottom + bandBottom - bottom);
      filled[name] += Math.max(0, slack) / (sharing + 1);
    }
    return closeFlowGaps(columns, spans, tracks, gap, filled, available, fills);
  }
  // Grow fills down to the next widget in their own tracks (or the bottom) without moving anything,
  // so a track beside a taller neighbour does not leave a gap above a spanning widget.
  function closeFlowGaps(columns, spans, tracks, gap, heights, available, fills) {
    const result = {...heights};
    const positions = widgetFlow(columns, spans, tracks, gap, id => result[id]);
    for (const name of fills) {
      const origin = positions[name];
      if (!origin) continue;
      const bandBottom = Math.max(0, ...Object.entries(positions)
        .filter(([, p]) => p.first === origin.first).map(([id, p]) => p.top + result[id]));
      const end = origin.top + result[name];
      const below = Object.entries(positions).filter(([id, p]) => id !== name && p.first === origin.first &&
        p.top >= end - 0.5 && p.start < origin.start + origin.span && origin.start < p.start + p.span);
      const limit = below.length ? Math.min(...below.map(([, p]) => p.top)) - gap :
        Math.min(available, bandBottom);
      if (limit > end) result[name] += limit - end;
    }
    return result;
  }
  // Spans make a track wait for its neighbours; shrink scrollable widgets only as far as it lowers the layout bottom.
  function shrinkFlowHeights(columns, spans, tracks, gap, heights, available, names, floors) {
    const result = {...heights};
    const bottomOf = values => {
      const positions = widgetFlow(columns, spans, tracks, gap, id => values[id]);
      return Math.max(0, ...Object.entries(positions).map(([id, position]) => position.top + values[id]));
    };
    for (let pass = 0; pass < 4; pass++) {
      let changed = false;
      for (const name of names) {
        const bottom = bottomOf(result), excess = bottom - available;
        if (excess <= 1) return result;
        const room = result[name] - (floors[name] || 0);
        if (room <= 1) continue;
        const gain = bottom - bottomOf({...result, [name]: result[name] - Math.min(excess, room)});
        if (gain > 1) { result[name] -= gain; changed = true; }
      }
      if (!changed) break;
    }
    return result;
  }
  // A spanning widget starts below the tallest track it covers; shrink scrollable widgets above it to close that gap.
  function balanceFlowHeights(columns, spans, tracks, gap, heights, names, floors) {
    const result = {...heights};
    const spanTops = values => Object.values(widgetFlow(columns, spans, tracks, gap, id => values[id]))
      .filter(position => position.span > 1).reduce((total, position) => total + position.top, 0);
    const ordered = [...names].sort((a, b) => {
      const positions = widgetFlow(columns, spans, tracks, gap, id => result[id]);
      return positions[a].top - positions[b].top;
    });
    for (const name of ordered) {
      const room = result[name] - (floors[name] || 0);
      if (room <= 1) continue;
      const gain = spanTops(result) - spanTops({...result, [name]: result[name] - room});
      if (gain > 1) result[name] -= Math.min(room, gain);
    }
    return result;
  }
  function freeWidgetPositions(names, settings, heights, gap) {
    const placed = {};
    for (const name of names) {
      const spot = settings[name] || {x: 0, y: Math.max(0, ...Object.values(placed).map(p => p.y + p.height + gap)), w: 4};
      const overlaps = Object.values(placed).filter(p => spot.x < p.x + p.w && p.x < spot.x + spot.w);
      let y = spot.y;
      for (const p of overlaps.sort((a, b) => a.y - b.y)) {
        if (y < p.y + p.height + gap && y + heights[name] + gap > p.y) y = p.y + p.height + gap;
      }
      placed[name] = {...spot, y, height: heights[name]};
    }
    return placed;
  }
  function fillFreeHeights(placed, names, limit, gap) {
    const entries = Object.values(placed);
    for (const name of names) {
      const spot = placed[name];
      const below = entries.filter(neighbor => neighbor.y > spot.y &&
        spot.x < neighbor.x + neighbor.w && neighbor.x < spot.x + spot.w);
      const bottom = Math.min(limit, ...below.map(neighbor => neighbor.y - gap));
      spot.height = Math.max(spot.height, bottom - spot.y);
    }
  }
  function freeCanvasGeometry(width, reference, gap) {
    const scale = width / reference;
    return {scale, left: 0, width, track: (reference + gap) / FREE_TRACKS * scale};
  }
  let freeCanvas = {heightScale: 1, left: 0, width: FREE_LEGACY_WIDTH};
  function freeHeightScale() { return freeCanvas.heightScale; }
  function freeWidgetHeight(settings, name) {
    const type = widgetType(name);
    const fallback = ["clock", "status", "next", "capture"].includes(type) ? minHeight(name) + 24 : Math.max(220, minHeight(name));
    return widgetHeight(settings, name) ?? settings.free?.[name]?.h ?? fallback;
  }
  function mountFreeLayout(items, names, settings, gap) {
    const spots = settings.free, frame = $("cols");
    const order = [...names].sort((a, b) => (spots[a]?.y ?? Infinity) - (spots[b]?.y ?? Infinity));
    const reference = settings.freeWidth || FREE_LEGACY_WIDTH;
    const fitHeight = settings.autoHeight !== false;
    const trackWidth = (reference - (FREE_TRACKS - 1) * gap) / FREE_TRACKS;
    const setWidths = () => {
      const heights = Object.fromEntries(order.map(name => [name, freeWidgetHeight(settings, name)]));
      const fit = freeCanvasGeometry(frame.clientWidth, reference, gap);
      const {left, scale} = fit;
      if (scale <= 0) return;
      const heightScale = fitHeight ? scale : 1;
      if (fitHeight) {
        for (const name of order) {
          const type = widgetType(name), compact = settings.densities[name] === "summary";
          const floor = compact ? 72 : ({clock: 112, status: 82, next: 60, capture: 126, calendar: 318, tasks: 258}[type] ?? minHeight(name));
          heights[name] = Math.max(floor, Math.min(heights[name] * scale, frame.clientHeight)) / scale;
        }
      }
      for (const name of order.filter(isWidgetFolded)) {
        heights[name] = items.get(name).firstElementChild.getBoundingClientRect().height / heightScale;
      }
      const placed = freeWidgetPositions(order, spots, heights, gap);
      const growers = order.filter(name => !isWidgetFolded(name) &&
        settings.heightGrowth?.[name] === "fill" && fillsHeight(settings, name));
      if (growers.length) fillFreeHeights(placed, growers, frame.clientHeight / heightScale, gap);
      freeCanvas = {...fit, heightScale};
      for (const [name, node] of items) {
        const {x, y, w, height} = placed[name];
        node.style.left = left + x * freeCanvas.track + "px";
        node.style.width = ((trackWidth + gap) * w - gap) * scale + "px";
        node.style.top = y * heightScale + "px";
        node.style.setProperty("--free-tile-height", height * heightScale / zoomOf(name) + "px");
      }
    };
    const observer = new ResizeObserver(setWidths);
    observer.observe(frame);
    setWidths();
    return {setWidths, disconnect() { observer.disconnect(); }};
  }
  function measureFreePosition(name) {
    const canvas = $("cols"), origin = canvas.getBoundingClientRect(), zone = $(name + "-zone");
    const box = zone.getBoundingClientRect();
    const scale = freePlacementActive() ? freeHeightScale() : 1;
    const left = freePlacementActive() ? freeCanvas.left : 0;
    const track = freePlacementActive() ? freeCanvas.track : canvas.clientWidth / FREE_TRACKS;
    return readFreePosition({
      x: (box.left - origin.left - left) / track,
      y: (box.top - origin.top + canvas.scrollTop + stackScroll(zone)) / scale,
      w: box.width / track,
      h: box.height / scale
    });
  }
  function useFreePlacement(settings) {
    settings.free = {};
    settings.freeWidth = clamp($("cols").clientWidth || FREE_LEGACY_WIDTH, 720, 10000);
    for (const name of settings.cols.flat()) {
      if (settings.hidden.includes(name) || !blockAvailable(name)) continue;
      const spot = measureFreePosition(name);
      if (spot && isWidgetFolded(name)) spot.h = freeWidgetHeight(settings, name);
      settings.free[name] = spot;
    }
  }
  function mountFlow(items, columns, spans, tracks, gap, initialWidths, {surface, fillTo, fills = () => []} = {}) {
    const geometry = widgetFlow(columns, spans, tracks, gap, () => 0);
    const measure = () => {
      const filling = fillTo ? fills().filter(name => tracks >= columns.length ||
        items.get(name).firstElementChild.hasAttribute("data-explicit-fill")) : [];
      for (const node of items.values()) node.style.removeProperty("--flow-fill-height");
      const natural = Object.fromEntries([...items].map(([name, node]) => [name, node.getBoundingClientRect().height]));
      let heights = natural;
      if (fillTo) {
        const shrinkable = fills().filter(name => items.get(name)?.firstElementChild?.hasAttribute("data-fill-height"));
        const floors = Object.fromEntries(shrinkable.map(name =>
          [name, parseFloat(getComputedStyle(items.get(name).firstElementChild).minHeight) || 0]));
        heights = balanceFlowHeights(columns, spans, tracks, gap, heights, shrinkable, floors);
        if (filling.length) heights = fillFlowHeights(columns, spans, tracks, gap, heights, fillTo.clientHeight, filling);
        heights = shrinkFlowHeights(columns, spans, tracks, gap, heights, fillTo.clientHeight, shrinkable, floors);
        for (const [name, node] of items) {
          if (Math.abs(heights[name] - natural[name]) > 0.5) node.style.setProperty("--flow-fill-height", heights[name] / zoomOf(name) + "px");
        }
      }
      const positions = widgetFlow(columns, spans, tracks, gap, name => heights[name]);
      for (const [name, node] of items) node.style.top = positions[name].top + "px";
      if (surface) surface.style.height = Math.max(0, ...Object.entries(positions).map(([name, position]) =>
        position.top + heights[name])) + "px";
    };
    const setWidths = widths => {
      for (const [name, node] of items) Object.assign(node.style, flowDimensions(geometry[name], widths, gap));
      measure();
    };
    let frame = 0;
    const observer = new ResizeObserver(() => {
      if (!frame) frame = requestAnimationFrame(() => { frame = 0; measure(); });
    });
    for (const node of items.values()) observer.observe(node);
    if (fillTo) observer.observe(fillTo);
    setWidths(initialWidths);
    return {setWidths, disconnect() { observer.disconnect(); cancelAnimationFrame(frame); }};
  }
  function applyWidgetDecoration(element, {accent, inset, surface, radius} = {}) {
    for (const [key, value] of [["widgetSurface", surface], ["widgetRadius", radius]]) {
      if (value) element.dataset[key] = value;
      else delete element.dataset[key];
    }
    if (accent) element.dataset.widgetAccent = accent;
    else element.removeAttribute("data-widget-accent");
    if (inset) element.dataset.widgetInset = inset;
    else element.removeAttribute("data-widget-inset");
  }
  function applyWidgetHeading(zone, name, title) {
    const header = zone.querySelector(":scope > .zh > h2, :scope > .status-card > .status-label");
    if (header) {
      if (title) {
        if (!header.hasAttribute("data-default-widget-title")) header.dataset.defaultWidgetTitle = header.textContent;
        if (header.textContent !== title) header.textContent = title;
      } else if (header.hasAttribute("data-default-widget-title")) {
        header.textContent = header.dataset.defaultWidgetTitle;
        delete header.dataset.defaultWidgetTitle;
      }
      return;
    }
    // The clock, next event and quick add have no local heading in the default layout.
    let heading = zone.querySelector(":scope > .desk-custom-widget-heading");
    if (!title) {
      if (!heading) return;
      heading.remove();
      if (name !== "clock") {
        const fallback = zone.dataset.defaultWidgetLabel;
        if (fallback) zone.setAttribute("aria-labelledby", fallback);
        else zone.removeAttribute("aria-labelledby");
        delete zone.dataset.defaultWidgetLabel;
      }
      return;
    }
    if (!heading) {
      heading = document.createElement("h2");
      heading.className = "desk-custom-widget-heading";
      heading.id = name + "-custom-title";
      if (name !== "clock") {
        zone.dataset.defaultWidgetLabel = zone.getAttribute("aria-labelledby") || "";
        zone.setAttribute("aria-labelledby", heading.id);
      }
      zone.prepend(heading);
    }
    if (heading.textContent !== title) heading.textContent = title;
  }

  function applyLayout() {
    renderQuickActions();
    const active = document.activeElement.closest("#cols") ? document.activeElement : null;
    const block = active?.dataset.block;
    const mode = deskMode();
    const changedMode = document.body.dataset.deskMode !== mode;
    document.body.dataset.deskMode = mode;
    for (const select of document.querySelectorAll("[data-desk-mode-select]")) select.value = displayPreference;
    for (const status of document.querySelectorAll("[data-desk-display-current]")) {
      status.textContent = fmt(t.currentDisplayMode, {mode: mode === "mobile" ? t.modeMobile : t.modeDesktop});
    }
    if (changedMode && !$("desk-widgets-content").hidden) renderFoldSettings();
    dashboardFlow?.disconnect();
    dashboardFlow = null;
    document.querySelectorAll(".row-splitter").forEach(n => n.remove());
    pruneWidgetCopies();
    automaticFolds = viewportFolds();
    const visibleColumns = layout.cols.map(col => col.filter(visibleInColumn));
    const flow = usesWidgetFlow(visibleColumns);
    const tracks = responsiveTracks(layout.cols.length);
    const items = new Map();
    const cols = $("cols"), scrollTop = cols.scrollTop;
    cols.toggleAttribute("data-flow", flow);
    cols.toggleAttribute("data-fixed-heights", layout.autoHeight === false);
    cols.toggleAttribute("data-free-layout", freePlacementActive());
    const independent = !flow && mode === "desktop";
    const visibleTracks = [];
    const trackScroll = Array.from({length: 4}, (_, i) => {
      const col = $("col-" + i);
      return [col.scrollTop, col.querySelector(".desk-stack-middle")?.scrollTop || 0];
    });
    const oldStacks = [...cols.querySelectorAll(".desk-stack")];
    const mountedColumns = independent ? desktopColumns() : layout.cols;
    for (let index = 0; index < 4; index++) {
      const column = $("col-" + index), names = mountedColumns[index] || [];
      const shown = names.filter(visibleInColumn);
      const anchored = independent && shown.some(name => stackPosition(name) !== "middle");
      const stacks = {};
      if (anchored) for (const position of ["top", "middle", "bottom"]) {
        if (!shown.some(name => stackPosition(name) === position)) continue;
        const stack = document.createElement("div");
        stack.className = "desk-stack desk-stack-" + position;
        if (position === "middle") {
          stack.tabIndex = 0;
          stack.setAttribute("role", "group");
          stack.setAttribute("aria-label", t.stackMiddle);
        }
        column.append(stack);
        stacks[position] = stack;
      }
      const flexible = shown.some(n => !isWidgetFolded(n) && (FLEXIBLE.includes(widgetType(n)) || fillsHeight(layout, n)) && !widgetHeight(layout, n));
      for (const name of names) {
        if (isCopy(name) && !shown.includes(name)) continue;
        const zone = widgetView(name);
        if (isCopy(name)) {
          zone.dataset.widgetCopy = name;
          zone.setAttribute("aria-label", widgetTitle(name));
          const heading = zone.querySelector(".zh > h2"), title = widgetTitle(name);
          if (heading.textContent !== title) heading.textContent = title;
        } else applyWidgetHeading(zone, name, layout.widgetOptions?.[name]?.title);
        applyWidgetDecoration(zone, layout.widgetOptions?.[name]);
        zone.hidden = name !== expanded && !shown.includes(name);
        if (name === expanded) continue;
        renderFoldedWidget(zone, name);
        const stack = stacks[stackPosition(name)];
        const last = stack ? shown.filter(item => stackPosition(item) === stackPosition(name)).at(-1) : shown.at(-1);
        const separator = name !== last && shown.includes(name) && !isWidgetFolded(name);
        const splitter = separator ? blockSplitter(name) : null;
        if (flow && shown.includes(name)) {
          const cell = document.createElement("div");
          cell.className = "desk-flow-item";
          cell.dataset.flowWidget = name;
          cell.append(zone);
          if (splitter) cell.append(splitter);
          column.append(cell);
          items.set(name, cell);
        } else {
          (stack || column).append(zone);
          if (splitter) (stack || column).append(splitter);
        }
        sizeZone(name);
      }
      if (names.includes("clock")) $("clock-zone").classList.toggle("grow",
        !anchored && layout.autoHeight !== false && !layout.heightGrowth?.clock && !flexible);
      column.hidden = !shown.length;
      column.tabIndex = independent && shown.length ? 0 : -1;
      if (independent && shown.length) {
        column.setAttribute("role", "region");
        column.setAttribute("aria-label", fmt(t.columnNumber, {n: visibleTracks.length + 1}));
      } else {
        column.removeAttribute("role");
        column.removeAttribute("aria-label");
      }
      if (shown.length) visibleTracks.push(index);
    }
    for (const stack of oldStacks) stack.remove();
    for (const cell of cols.querySelectorAll(".desk-flow-item")) {
      if (!items.has(cell.dataset.flowWidget) || items.get(cell.dataset.flowWidget) !== cell) cell.remove();
    }
    cols.classList.toggle("single", visibleTracks.length < 2);
    if (independent && layout.cols.length > 2) {
      const widths = layoutWidths();
      const trackWidths = visibleTracks.map(track => widths[track]);
      cols.style.setProperty("--desk-tracks", trackWidths.map(width => "minmax(0, " + width + "fr)").join(" "));
    } else cols.style.removeProperty("--desk-tracks");
    if (flow) {
      const gap = parseFloat(getComputedStyle(cols).columnGap);
      dashboardFlow = freePlacementActive() ? mountFreeLayout(items, visibleColumns.flat(), layout, gap) :
        mountFlow(items, visibleColumns.map(col => col.filter(name => items.has(name))), layout.spans, tracks, gap,
          layoutWidths(), {fillTo: cols, fills: () => [...items.keys()].filter(name => !isWidgetFolded(name) && fillsHeight(layout, name))});
    }
    for (const track of visibleTracks) {
      const col = $("col-" + track), [outer, middle] = trackScroll[track];
      col.scrollTop = outer;
      const stack = col.querySelector(".desk-stack-middle");
      if (stack) stack.scrollTop = middle;
    }
    cols.scrollTop = scrollTop;
    cols.dataset.ratio = layout.cols.length === 2 ? layout.ratio : "balanced";
    $("desk").dataset.font = layout.font;
    document.querySelector(".skip").hidden = layout.hidden.includes("tasks");
    const shortcuts = $("desk-jump");
    for (const link of shortcuts.querySelectorAll("a")) link.hidden = $(link.hash.slice(1)).hidden;
    shortcuts.hidden = !visibleColumns.some(column => column.length);
    sizeColumns();
    for (const name of visibleColumns.flat()) {
      if (name !== expanded) updateWidgetSummary($(name + "-zone"), name);
    }
    syncRotations();
    renderHeaderTools();
    if (active) {
      const restored = block ? [...cols.querySelectorAll(".row-splitter")].find(bar => bar.dataset.block === block) : active;
      const target = restored?.getClientRects().length ? restored :
        block && $(block + "-zone")?.querySelector(".desk-folded-widget");
      if (target) {
        target.focus({preventScroll: true});
        if (changedMode) target.scrollIntoView({block: "nearest", inline: "nearest"});
      }
    }
  }
  function changeLayout(next, focus, undo = null) {
    editorUndo = undo;
    const previous = layout;
    expandedToFit.clear();
    const revealed = name => !widgetVisible(name, previous) && widgetVisible(name, layout);
    layout = readLayout(next) || layout;
    if (layout.clock) clockView?.applySettings(layout.clock);
    saveLayout();
    applyLayout();
    renderDateCards(wallNow());
    loadDateTargets(true);
    if (layout.calendarView !== previous.calendarView || layout.calendarSeries !== previous.calendarSeries ||
        layout.calendarHours !== previous.calendarHours) renderTimeline();
    deadlineWidgets().filter(name => previous.hidden.includes(name) || !previous.cols.flat().includes(name) ||
      (deadlineHorizonOf(layout, name) !== deadlineHorizonOf(previous, name)
        || Boolean(layout.deadlineDone?.[name]) !== Boolean(previous.deadlineDone?.[name]))).forEach(name => loadDeadlineWidget(name));
    INFORMATION.filter(name => name !== "deadlines" && (revealed(name) ||
      (name === "summary" && (layout.summaryView !== previous.summaryView || layout.summaryProject !== previous.summaryProject ||
        JSON.stringify(layout.copyViews || {}) !== JSON.stringify(previous.copyViews || {}))) ||
      (name === "habits" && layout.habitWeeks !== previous.habitWeeks) ||
      (name === "mood" && (layout.moodDays !== previous.moodDays || layout.moodUnit !== previous.moodUnit)) ||
      (name === "balance" && layout.balanceUnit !== previous.balanceUnit) ||
      (name === "lifecalendar" && (layout.lifeBirth !== previous.lifeBirth || layout.lifeYears !== previous.lifeYears)))).forEach(name => loadInfoPanel(name));
    for (const [name, refresh] of copyRefreshers) {
      if (JSON.stringify(layout.copyViews?.[name] || null) !== JSON.stringify(previous.copyViews?.[name] || null)) refresh();
    }
    if (layout.taskHierarchy !== previous.taskHierarchy || layout.views?.tasks !== previous.views?.tasks) loadTasksPanel();
    if (revealed("focuswork")) loadFocus();
    if (revealed("bookmarks")) loadBookmarks();
    if (revealed("search")) loadSearch();
    SAVED_SEARCH_SLOTS.filter(revealed).forEach(loadSavedSearch);
    if (revealed("attention")) loadAttention();
    renderLayoutDialog(focus);
  }
  let namedLayouts = [], selectedLayout = "";
  const namedLayoutKey = "desk-named-layouts";
  function profileAppearance(entry) {
    return {...(THEMES.includes(entry?.theme) ? {theme: entry.theme} : {}),
      ...(deskDisplayModes.includes(entry?.display) ? {display: entry.display} : {})};
  }
  function readDesignCollection(data) {
    if (data?.kind !== "desk-design-collection" || data.v !== 1 ||
        !Array.isArray(data.profiles) || !data.profiles.length || data.profiles.length > 20) return null;
    const profiles = [], names = new Set();
    for (const entry of data.profiles) {
      if (typeof entry?.name !== "string" || !entry.name.trim() || entry.name.length > 48 ||
          names.has(entry.name) || !entry.layout || typeof entry.layout !== "object") return null;
      const layout = designLayout(entry.layout);
      if (!layout) return null;
      names.add(entry.name);
      profiles.push({name: entry.name, layout, ...profileAppearance(entry)});
    }
    return profiles;
  }
  function mergeDesignCollection(existing, incoming, policy) {
    if (!["rename", "replace", "skip"].includes(policy)) return null;
    const result = [...existing];
    for (const entry of incoming) {
      let name = entry.name, index = result.findIndex(profile => profile.name === name);
      if (index >= 0 && policy === "skip") continue;
      if (index >= 0 && policy === "rename") {
        let suffix = 2;
        do { name = entry.name.slice(0, 40) + " (" + suffix++ + ")"; }
        while (result.some(profile => profile.name === name));
        index = -1;
      }
      const profile = {...entry, name};
      if (index >= 0) result[index] = profile;
      else result.push(profile);
      if (result.length > 20) return null;
    }
    return result;
  }
  function storedLayouts() {
    const saved = localJson(namedLayoutKey, []);
    if (!Array.isArray(saved)) return [];
    return saved.slice(0, 20).flatMap(entry => {
      const settings = readLayout(entry?.layout);
      return settings && typeof entry.name === "string" && entry.name.trim() && entry.name.length <= 48
        ? [{name: entry.name, layout: settings, ...profileAppearance(entry)}] : [];
    });
  }
  const DESIGN_MODES = ["desktop", "mobile"];
  function designLayout(value) {
    const result = readLayout(shareableLayout(value));
    if (!result) return null;
    if (value.clock && typeof value.clock === "object") {
      const {zones, countdowns, ...appearance} = DeskClock.read(value.clock);
      result.clock = appearance;
    }
    return result;
  }
  function designSnapshot() {
    const defaults = localJson("desk-startup-layouts", {});
    const startup = Object.fromEntries(DESIGN_MODES.map(mode => {
      const profile = namedLayouts.find(entry => entry.name === defaults?.[mode]);
      return [mode, profile ? {name: profile.name, layout: designLayout(profile.layout), ...profileAppearance(profile)} : null];
    }));
    const startupNames = new Set(Object.values(startup).filter(Boolean).map(entry => entry.name));
    const profiles = namedLayouts.filter(entry => !startupNames.has(entry.name))
      .map(entry => ({name: entry.name, layout: designLayout(entry.layout), ...profileAppearance(entry)}));
    return {v: 2, kind: "desk-design", layout: designLayout({...layout, clock: clockView.getSettings()}),
      theme, display: displayPreference, startup, profiles,
      editor: {view: visualLayout ? "preview" : "list",
        guides: previewGuideSettings || readPreviewGuides(localJson(previewGridKey, null))},
      folded: Object.fromEntries(DESIGN_MODES.map(mode => [mode, [...foldedWidgets[mode]]]))};
  }
  function backupSnapshot(includeClock, includeSearch) {
    const design = designSnapshot(), backup = {v: 1, kind: "desk-backup", design};
    if (includeClock) {
      const {zones, countdowns} = clockView.getSettings();
      backup.clock = {zones, countdowns};
      backup.dateCards = layout.dateCards || {};
      for (const mode of DESIGN_MODES) {
        const entry = design.startup[mode];
        if (!entry) continue;
        const original = namedLayouts.find(profile => profile.name === entry.name)?.layout.clock;
        const dates = namedLayouts.find(profile => profile.name === entry.name)?.layout.dateCards;
        if (dates) entry.privateDateCards = dates;
        if (original) {
          const {zones, countdowns} = DeskClock.read(original);
          entry.privateClock = {zones, countdowns};
        }
      }
    }
    if (includeSearch) {
      backup.searches = Object.fromEntries(savedSearches);
      if (layout.summaryProject !== undefined) backup.summaryProject = layout.summaryProject;
      for (const mode of DESIGN_MODES) {
        const entry = design.startup[mode];
        const project = namedLayouts.find(profile => profile.name === entry?.name)?.layout.summaryProject;
        if (project !== undefined) entry.summaryProject = project;
      }
    }
    return backup;
  }
  function readDesign(data) {
    if (data?.v !== 2 || data.kind !== "desk-design" || !data.layout ||
        !THEMES.includes(data.theme) || !deskDisplayModes.includes(data.display)) return null;
    const current = designLayout(data.layout);
    if (!current) return null;
    const readProfile = entry => {
      if (typeof entry?.name !== "string" || !entry.name.trim() || entry.name.length > 48 ||
          !entry.layout || typeof entry.layout !== "object") return null;
      const settings = designLayout(entry.layout);
      return settings ? {name: entry.name, layout: settings, ...profileAppearance(entry)} : null;
    };
    const rawProfiles = Object.hasOwn(data, "profiles") ? data.profiles : [];
    if (!Array.isArray(rawProfiles) || rawProfiles.length > 20) return null;
    const profiles = rawProfiles.map(readProfile);
    if (profiles.includes(null)) return null;
    const names = new Set(profiles.map(entry => entry.name));
    if (names.size !== profiles.length) return null;
    let editor;
    if (Object.hasOwn(data, "editor")) {
      if (!["preview", "list"].includes(data.editor?.view) ||
          typeof data.editor.guides?.horizontal !== "boolean" ||
          typeof data.editor.guides?.vertical !== "boolean") return null;
      editor = {view: data.editor.view, guides: readPreviewGuides(data.editor.guides)};
    }
    const startup = {}, folded = {};
    for (const mode of DESIGN_MODES) {
      const raw = data.startup?.[mode];
      if (raw == null) continue;
      const entry = readProfile(raw);
      if (!entry || names.has(entry.name)) return null;
      startup[mode] = entry;
    }
    if (names.size + new Set(Object.values(startup).map(entry => entry.name)).size > 20) return null;
    const ids = new Set([current, ...profiles.map(entry => entry.layout),
      ...Object.values(startup).map(entry => entry.layout)].flatMap(settings => settings.cols.flat()));
    for (const mode of DESIGN_MODES) {
      folded[mode] = Array.isArray(data.folded?.[mode]) ? [...new Set(data.folded[mode].filter(id => ids.has(id)))] : [];
    }
    return {layout: current, startup, profiles, editor, folded, theme: data.theme, display: data.display};
  }
  function readBackup(data) {
    if (data.v !== 1) return null;
    const design = readDesign(data.design);
    if (!design) return null;
    const readClock = value => value && Array.isArray(value.zones) && Array.isArray(value.countdowns)
      ? DeskClock.read(value) : null;
    if (Object.hasOwn(data, "clock")) {
      design.privateClock = readClock(data.clock);
      if (!design.privateClock) return null;
      if (data.dateCards) design.layout = readLayout({...design.layout, dateCards: data.dateCards});
      for (const mode of DESIGN_MODES) {
        const entry = design.startup[mode], raw = data.design.startup?.[mode]?.privateClock;
        if (!entry) continue;
        const dates = data.design.startup?.[mode]?.privateDateCards;
        if (dates) entry.layout = readLayout({...entry.layout, dateCards: dates});
        if (raw !== undefined) {
          entry.privateClock = readClock(raw);
          if (!entry.privateClock) return null;
        }
      }
    }
    if (Object.hasOwn(data, "searches")) {
      if (!data.searches || typeof data.searches !== "object" || Array.isArray(data.searches)) return null;
      design.searches = {};
      const restoreProject = (settings, value) => {
        if (typeof value === "string" && value.length <= 512) settings.summaryProject = value;
      };
      restoreProject(design.layout, data.summaryProject);
      for (const mode of DESIGN_MODES) {
        if (design.startup[mode]) restoreProject(design.startup[mode].layout, data.design.startup[mode].summaryProject);
      }
      for (const [name, raw] of Object.entries(data.searches)) {
        if (!SAVED_SEARCH_SLOTS.includes(name)) return null;
        const entry = readSavedSearch(raw);
        if (!entry) return null;
        design.searches[name] = entry;
      }
    }
    return design;
  }
  function applyDesign(design) {
    const profiles = [...namedLayouts], defaults = {};
    const clock = design.privateClock || clockView.getSettings();
    const preserveClock = (settings, privateClock = clock) => settings.clock || design.privateClock ? {...settings, clock: {
      ...(settings.clock || clockView.getSettings()), zones: privateClock.zones, countdowns: privateClock.countdowns
    }} : settings;
    const mergeProfile = entry => {
      const settings = preserveClock(entry.layout, entry.privateClock);
      const appearance = profileAppearance(entry);
      let name = entry.name, suffix = 1;
      let existing = profiles.find(candidate => candidate.name === name);
      while (existing && (JSON.stringify(existing.layout) !== JSON.stringify(settings) ||
          JSON.stringify(profileAppearance(existing)) !== JSON.stringify(appearance))) {
        name = entry.name.slice(0, 42) + " (" + ++suffix + ")";
        existing = profiles.find(candidate => candidate.name === name);
      }
      if (!existing) profiles.push({name, layout: settings, ...appearance});
      return name;
    };
    for (const mode of DESIGN_MODES) {
      if (design.startup[mode]) defaults[mode] = mergeProfile(design.startup[mode]);
    }
    design.profiles.forEach(mergeProfile);
    if (profiles.length > 20) return false;
    const values = {
      "desk-theme": design.theme,
      "desk-display-mode": JSON.stringify(design.display),
      "desk-folded-widgets": JSON.stringify(design.folded),
      "desk-named-layouts": JSON.stringify(profiles),
      "desk-startup-layouts": JSON.stringify(defaults),
      "desk-layout": JSON.stringify(preserveClock(design.layout))
    };
    if (design.editor) {
      values[layoutEditorKey] = JSON.stringify(design.editor.view);
      values[previewGridKey] = JSON.stringify(design.editor.guides);
    }
    if (design.searches) values[savedSearchKey] = JSON.stringify({...Object.fromEntries(savedSearches), ...design.searches});
    const before = new Map();
    try {
      for (const [key, value] of Object.entries(values)) {
        before.set(key, localStorage.getItem(key));
        storeDeskPreference(key, value);
      }
    } catch (_) {
      for (const [key, value] of before) {
        try { if (value === null) removeDeskPreference(key); else storeDeskPreference(key, value); }
        catch (_) {}
      }
      return false;
    }
    namedLayouts = profiles;
    displayPreference = design.display;
    foldedWidgets = Object.fromEntries(DESIGN_MODES.map(mode => [mode, new Set(design.folded[mode])]));
    if (design.editor) {
      visualLayout = design.editor.view === "preview";
      previewGuideSettings = design.editor.guides;
    }
    applyTheme(design.theme);
    for (const [name, entry] of Object.entries(design.searches || {})) {
      savedSearches.set(name, entry);
      clearSavedSearchResults(name);
    }
    return preserveClock(design.layout);
  }
  function columnLabel(index) {
    return layout.cols.length === 2 ? t.layoutColumns[index] : fmt(t.columnNumber, {n: index + 1});
  }
  function setColumnCount(next, count) {
    if (count < next.cols.length) {
      const tail = next.cols.splice(count);
      next.cols.at(-1).push(...tail.flat());
    }
    while (next.cols.length < count) next.cols.push([]);
    next.split = null;
    delete next.widths;
  }
  const layoutEditorKey = "desk-layout-editor";
  let visualLayout = localJson(layoutEditorKey, null) !== "list", draggedWidget = null, selectedWidget = "";
  function previewLines(source, selectors, count) {
    const lines = [];
    for (const row of source.querySelectorAll(selectors)) {
      const hidden = row.closest("[hidden]");
      if (hidden && hidden !== source && source.contains(hidden)) continue;
      const title = [...row.childNodes].filter(node => node.nodeType === Node.TEXT_NODE)
        .map(node => node.textContent).join(" ");
      const value = row.matches("input, textarea") ? row.value : title.trim() || row.textContent;
      const text = value.replace(/\s+/g, " ").trim();
      if (text && !lines.includes(text)) lines.push(text);
      if (lines.length === count) break;
    }
    return lines;
  }
  function narrowWidgetLines(zone, type, samples, count) {
    const line = selectors => previewLines(zone, selectors, 1)[0];
    const result = () => line(".tt, .ev, .empty");
    const primary = (...selectors) => selectors.map(line).filter(Boolean);
    const more = (lead, selectors = ".tt, .ev, .empty") =>
      [...lead, ...previewLines(zone, selectors, count)];
    if (SAVED_SEARCH_SLOTS.includes(type)) {
      return more([result(), line(".desk-criterion"), line(".zb [role=status]")]);
    }
    switch (type) {
      case "calendar": {
        const event = zone.querySelector("#timeline .row:has(.ev:not(.past))") || zone.querySelector("#timeline .row:has(.ev)");
        if (event) return more([...previewLines(event, ".ev", 1), ...previewLines(event, ".tm", 1)], "#timeline .ev");
        return more([result(), zone.querySelector("#desk-date")?.value]);
      }
      case "tasks":
        return more([result(), ...primary("#count-overdue", "#count-today", "#count-next")]);
      case "habits":
        return more([line("#count-habits"), result()]);
      case "matrix":
        return [...zone.querySelectorAll(".desk-matrix-quadrant")].slice(0, count).map(control => ({
          label: control.querySelector("span").textContent, value: control.querySelector("strong").textContent
        }));
      case "messages":
        return more([line("#count-messages"), result()]);
      case "deadlines":
        return more([result(), line("#count-deadlines")]);
      case "mood":
        return more([line(".desk-mood-chart .sec"), line(".desk-mood-period")]);
      case "summary": {
        const cards = [...zone.querySelectorAll(".desk-progress-card summary")];
        if (cards.length) return cards.slice(0, count).map(card => ({
          value: card.querySelector(".desk-progress-count").textContent,
          label: card.querySelector("strong").textContent,
        }));
        return previewLines(zone, ".sec, .tt, .empty", count);
      }
      case "inbox": {
        const counts = line(".desk-result-group > .sec");
        return more([counts?.split(" · ")[0], result()], ".sec, .tt, .empty");
      }
      case "review":
      case "statistics":
        return [...zone.querySelectorAll(".desk-widget-metrics > div")].map(metric => ({
          value: metric.querySelector("dd").textContent, label: metric.querySelector("dt").textContent
        }));
      case "status":
        return primary("#status-state", "#status-title");
      case "next":
        return primary("#next-title", "#next-eta");
      case "timer":
        return primary("[role=timer]", "[role=status]");
      case "capture":
        return [line("#capture-text") || t.tileOpenCapture];
      case "scratch":
        return [line("#scratch-title") || line("#scratch-body") || t.tileNoDraft];
      case "search":
        return more([result() || line("#search-form input[name=q]") || t.tileOpenSearch, line("#search-feedback")]);
      case "attention":
        return more([result(), line("#attention-feedback")]);
      case "bookmarks":
        return more([result()], ".tt, .sec, .empty");
      default:
        return previewLines(zone, samples[type] || ".tt, .ev, .empty", count);
    }
  }
  const MINI_GRAPH_TYPES = ["calendar", "deadlines", "summary", "habits", "mood", "focuswork",
    "tasks", "matrix", "balance", "focushistory", "lifecalendar", "relations", "activity", ...DATE_CARD_TYPES];
  const miniGraphs = new Map();
  function miniGraphPreview(content, model) {
    content.dataset.miniGraph = JSON.stringify(model);
    const label = document.createElement("span");
    label.className = "desk-mini-label";
    label.textContent = model.label;
    label.title = model.label;
    const chart = document.createElement("span");
    chart.className = "desk-mini-chart";
    chart.setAttribute("aria-hidden", "true");
    if (Object.hasOwn(model, "timer")) {
      chart.dataset.chart = "target";
      chart.textContent = model.timer;
    } else if (model.bars) {
      const max = model.max || Math.max(1, ...model.bars);
      chart.dataset.chart = "bars";
      for (const value of model.bars) {
        const bar = document.createElement("span");
        bar.toggleAttribute("data-zero", value === 0);
        bar.style.setProperty("--mini-value", (value / max) * 100 + "%");
        chart.append(bar);
      }
    } else if (model.series) {
      chart.dataset.chart = "trend";
      const svg = svgShape("svg", {viewBox: "0 0 68 20", "aria-hidden": "true"});
      const x = index => 2 + 64 * index / Math.max(1, model.series.length - 1);
      const y = value => 18 - (value - 1) * 16 / 3;
      for (const [i, value] of model.series.entries()) {
        if (value === null) continue;
        const previous = model.series[i - 1];
        if (Number.isFinite(previous)) svg.append(svgShape("line", {x1: x(i - 1), y1: y(previous), x2: x(i), y2: y(value)}));
        svg.append(svgShape("circle", {cx: x(i), cy: y(value), r: 1.5}));
      }
      chart.append(svg);
    } else if (Object.hasOwn(model, "meter")) {
      chart.dataset.chart = "meter";
      chart.style.setProperty("--mini-value", model.meter * 100 + "%");
    } else {
      chart.dataset.chart = "ring";
      chart.style.setProperty("--mini-value", model.ratio * 100 + "%");
    }
    content.append(label, chart);
  }
  function widgetPreview(name, summary = false) {
    const type = widgetType(name), zone = $((["timer", "deadlines", ...DATE_CARD_TYPES].includes(type) ? name : type) + "-zone");
    const content = document.createElement("div");
    content.className = "layout-card-content";
    content.inert = !summary;
    if (!zone) return content;
    const samples = {status: "#status-state, #status-title", next: "#next-title", focuswork: "#desk-pomodoro",
      timer: "[role=timer]", capture: "#capture-text", scratch: "textarea",
      period: ".desk-date-card-value", datecountdown: ".desk-date-card-value"};
    const tile = $(name + "-zone"), mode = tile?.dataset.widgetDisplay;
    const small = summary || mode === "summary";
    const density = layout.densities[name];
    if (type === "focuswork" && small) {
      const time = zone.querySelector(".pomo-time")?.textContent;
      if (!time) return content;
      const row = document.createElement("span"), value = document.createElement("strong");
      const caption = document.createElement("span");
      row.className = "focus-summary-readout";
      value.className = "focus-summary-time";
      value.textContent = time;
      caption.className = "focus-summary-caption";
      caption.textContent = ["#desk-pomo-status", ".pomo-phase"]
        .map(selector => zone.querySelector(selector)?.textContent).filter(Boolean).join(" · ");
      caption.title = caption.textContent;
      row.append(value, caption);
      const progress = zone.querySelector("#desk-pomodoro-progress");
      if (!progress.hidden && density !== "summary") {
        const ring = document.createElement("span");
        ring.className = "desk-mini-chart focus-summary-ring";
        ring.dataset.chart = "ring";
        ring.setAttribute("aria-hidden", "true");
        const elapsed = 100 - progress.value;
        ring.style.setProperty("--mini-value", elapsed + "%");
        content.dataset.miniGraph = String(elapsed);
        row.append(ring);
      }
      content.append(row);
      return content;
    }
    const model = type === "deadlines" || DATE_CARD_TYPES.includes(type) || layout.copyViews?.[name]
      ? miniGraphs.get(name) : miniGraphs.get(type);
    if (small && model && density !== "summary") {
      miniGraphPreview(content, model);
      return content;
    }
    const height = (tile?.getBoundingClientRect().height || 72) / zoomOf(name);
    const count = small ? summaryLineCount(height, type, layout.summaryRows?.[name]) : mode === "compact" ? 2 : 5;
    let lines;
    if (type === "clock") {
      lines = [clockView.getTimeText(small || deskMode() === "mobile"), ...previewLines(zone, "#clock-date", 1)];
    } else if (type === "rotation") {
      const target = $(name + "-zone")?.dataset.rotationTarget;
      lines = [target ? widgetTitle(target) : t.rotationEmpty];
    } else if (type === "commands") lines = [t.commandHint];
    else {
      lines = small ? narrowWidgetLines(zone, type, samples, count) :
        previewLines(zone, samples[type] || ".tt, .ev, .empty", count);
    }
    for (const text of [...new Set(lines.filter(Boolean))].slice(0, count)) {
      const line = document.createElement("span");
      if (typeof text === "object") {
        line.className = "widget-summary-metric";
        const number = document.createElement("strong");
        number.textContent = text.value;
        line.append(number, document.createTextNode(" " + text.label));
      } else line.textContent = text;
      content.append(line);
    }
    return content;
  }
  function refreshWidgetSummary(zone) {
    const tile = zone.querySelector(":scope > .desk-widget-summary");
    if (!tile) return;
    const content = widgetPreview(tile.dataset.summaryWidget, true);
    const current = tile.querySelector(".layout-card-content");
    if (!current) tile.append(content);
    else if (content.textContent !== current.textContent || content.dataset.miniGraph !== current.dataset.miniGraph) current.replaceWith(content);
  }
  function updateWidgetSummary(zone, name) {
    if (isWidgetFolded(name)) return;
    let summary = zone.querySelector(":scope > .desk-widget-summary");
    const {width, height} = zone.getBoundingClientRect(), zoom = zoomOf(name);
    // A content-sized tile must grow with its controls, even if it initially has no data.
    const mode = widgetDisplayMode(layout.densities[name], widgetType(name), width / zoom,
      deskMode() === "mobile" ? 0 : height / zoom, zone.hasAttribute("data-capture-content") ? "auto" : zone.dataset.widgetSize);
    zone.dataset.widgetDisplay = mode;
    zone.toggleAttribute("data-compact", mode === "compact");
    if (mode !== "summary") {
      summary?.remove();
      return;
    }
    if (!summary) {
      summary = document.createElement("div");
      summary.className = "desk-widget-summary";
      summary.dataset.summaryWidget = name;
      summary.dataset.summaryType = widgetType(name);
      const open = workspaceButton(widgetTitle(name), () => {
        if (widgetType(name) === "commands") { openDeskCommands(); return; }
        if (widgetType(name) === "next" && !$("next-event").disabled) { $("next-event").click(); return; }
        showExpandedWidget(name, true);
        zone.querySelector("#capture-text:not(:disabled), #search-form input[name=q], #scratch-title")?.focus();
      });
      const openTitle = document.createElement("span");
      openTitle.className = "summary-widget-title";
      open.replaceChildren(openTitle);
      summary.append(open);
      if (widgetType(name) === "timer") {
        const action = workspaceButton(t.start, () => {
          const toggle = zone.querySelector(".desk-widget-actions [id$='desk-elapsed-toggle']");
          toggle?.click();
        });
        action.className = "go summary-timer-action";
        summary.append(action);
      }
      zone.append(summary);
    }
    const open = summary.firstElementChild, title = widgetTitle(name);
    const timer = widgetType(name) === "timer" && zone.querySelector("[role=timer]");
    const shortTitle = timer ? (timer.hasAttribute("data-stopwatch") ? t.stopwatch : t.countdownTimer) : title;
    const openTitle = open.firstElementChild;
    if (openTitle.textContent !== shortTitle) openTitle.textContent = shortTitle;
    summary.toggleAttribute("data-short-summary", height / zoom < 96);
    const label = title + " · " + t.expandWidget;
    if (open.getAttribute("aria-label") !== label) open.setAttribute("aria-label", label);
    const action = summary.querySelector(".summary-timer-action");
    if (action) {
      const toggle = zone.querySelector("[id$='desk-elapsed-toggle']");
      const text = toggle?.textContent || t.start;
      if (action.textContent !== text) action.textContent = text;
    }
    refreshWidgetSummary(zone);
  }
  function refreshLayoutPreview() {
    for (const widget of $("layout-content").querySelectorAll("[data-preview-widget]")) {
      const name = widget.dataset.previewWidget;
      widget.toggleAttribute("data-preview-compact", $(name + "-zone")?.dataset.widgetDisplay === "compact");
      const next = widgetPreview(name);
      const current = widget.lastElementChild;
      if (next.textContent !== current.textContent || next.dataset.miniGraph !== current.dataset.miniGraph) current.replaceWith(next);
    }
  }
  function projectWidget(rect, origin, scale, scrollTop) {
    return {left: (rect.left - origin.left) * scale, top: (rect.top - origin.top + scrollTop) * scale,
      width: rect.width * scale, height: rect.height * scale};
  }
  const previewGridKey = "desk-preview-guides";
  const readPreviewGuides = value => ({vertical: value?.vertical !== false, horizontal: value?.horizontal === true});
  let previewGuideSettings;
  const viewportDrafts = new Map();
  let viewportFocus = null, restoringEditor = false;
  function restoreEditorViewport() {
    restoringEditor = true;
    renderLayoutDialog(viewportFocus);
    restoringEditor = false;
  }
  function previewGuideStep(step) {
    return step > 0 ? step * Math.max(1, Math.ceil(7 / step)) : 0;
  }
  function nextPreviewTile(current, candidates, key) {
    const horizontal = key === "ArrowLeft" || key === "ArrowRight";
    const forward = key === "ArrowRight" || key === "ArrowDown";
    const direction = forward ? 1 : -1;
    const [start, end, crossStart, crossEnd] = horizontal ?
      ["left", "right", "top", "bottom"] : ["top", "bottom", "left", "right"];
    let nearest = "", nearestDistance = Infinity, nearestAligned = false;
    for (const [name, rect] of candidates) {
      if ((rect[start] - current[start]) * direction <= 1 || (rect[end] - current[end]) * direction < -1) continue;
      const gap = Math.max(0, forward ? rect[start] - current[end] : current[start] - rect[end]);
      const aligned = rect[crossStart] < current[crossEnd] && rect[crossEnd] > current[crossStart];
      // Start edges align with the tile headings even when one widget fills the column.
      const distance = gap ** 2 + (rect[crossStart] - current[crossStart]) ** 2;
      if ((aligned && !nearestAligned) || (aligned === nearestAligned && distance < nearestDistance)) {
        nearest = name;
        nearestDistance = distance;
        nearestAligned = aligned;
      }
    }
    return nearest;
  }
  let previewScale = 1;
  function layoutPreview(controls) {
    const section = document.createElement("div"), title = document.createElement("h3"), grid = document.createElement("div");
    const hint = document.createElement("p");
    hint.className = "muted layout-editor-hint";
    hint.textContent = [t.editorHint, t.editKeys, layout.free && (freePlacementActive() ? t.freeHint : t.freeNarrow)].filter(Boolean).join(" ");
    section.className = "layout-display";
    title.textContent = t.layoutLive;
    title.tabIndex = -1;
    title.dataset.key = "preview-title";
    const header = document.createElement("div"), guides = document.createElement("div");
    header.className = "layout-canvas-toolbar";
    guides.className = "layout-guide-controls";
    guides.setAttribute("role", "group");
    guides.setAttribute("aria-label", t.gridLabel);
    if (!previewGuideSettings) {
      previewGuideSettings = readPreviewGuides(localJson(previewGridKey, null));
    }
    const guideSettings = previewGuideSettings;
    for (const [axis, label] of [["vertical", t.gridVertical], ["horizontal", t.gridHorizontal]]) {
      const update = () => {
        const enabled = guideSettings[axis] === true;
        grid.toggleAttribute("data-grid-" + axis, enabled);
        toggle.setAttribute("aria-pressed", String(enabled));
      };
      const toggle = controls.button("grid-" + axis, label, t.gridLabel + " · " + label, () => {
        guideSettings[axis] = !guideSettings[axis];
        saveLocalJson(previewGridKey, guideSettings);
        update();
      });
      guides.append(toggle);
      update();
    }
    const jump = controls.button("jump-inspector", t.widgetInspector, t.widgetInspector, () => {
      $("desk-widget-inspector").querySelector("h3").focus();
    });
    jump.classList.add("layout-mobile-jump");
    header.append(title, guides, jump);
    grid.className = "layout-display-grid";
    grid.toggleAttribute("data-free", freePlacementActive());
    const columns = layout.cols.map(col => col.filter(name => blockAvailable(name) && !layout.hidden.includes(name)));
    const tracks = freePlacementActive() ? FREE_TRACKS : Math.max(1, responsiveTracks(columns.filter(col => col.length).length));
    if (freePlacementActive()) controls.dropFree(grid);
    const surface = $("cols"), items = new Map();
    const renderWidget = name => {
      const widget = document.createElement("div");
      const column = layout.cols.findIndex(col => col.includes(name));
      widget.className = "layout-display-widget";
      applyWidgetDecoration(widget, layout.widgetOptions?.[name]);
      widget.dataset.previewWidget = name;
      widget.dataset.widget = name;
      widget.dataset.dropColumn = String(column);
      widget.toggleAttribute("data-selected", selectedWidget === name);
      widget.toggleAttribute("data-preview-compact", $(name + "-zone")?.dataset.widgetDisplay === "compact");
      widget.style.setProperty("--preview-font", zoomOf(name));
      const selectTile = () => {
        selectedWidget = name;
        const narrow = matchMedia("(max-width: 760px)").matches;
        renderLayoutDialog(narrow ? "inspector-title" : name);
        if (narrow) $("desk-widget-inspector").querySelector("h3").scrollIntoView({block: "start"});
      };
      const heading = controls.button(name, widgetTitle(name), fmt(t.editWidget, {title: widgetTitle(name)}), selectTile);
      heading.tabIndex = selectedWidget === name ? 0 : -1;
      widget.onclick = event => {
        if (!event.target.closest("button, .layout-grip")) selectTile();
      };
      heading.className = "layout-tile-title";
      heading.setAttribute("aria-pressed", String(selectedWidget === name));
      heading.setAttribute("aria-controls", "desk-widget-inspector");
      const grip = document.createElement("span");
      grip.className = "layout-grip";
      grip.textContent = "⋮⋮";
      grip.setAttribute("aria-hidden", "true");
      controls.drag(grip, name);
      const head = document.createElement("div");
      head.className = "layout-tile-header";
      head.append(grip, heading);
      const resize = controls.button(name + "-resize", "", fmt(t.resizeWidget, {title: widgetTitle(name)}), () => {
        if (selectedWidget !== name) {
          selectedWidget = name;
          renderLayoutDialog(name + "-resize");
        }
      });
      resize.className = "layout-tile-resize";
      resize.tabIndex = -1;
      controls.resize(resize, widget, name, column, grid, tracks);
      heading.onkeydown = event => {
        if (!["ArrowUp", "ArrowLeft", "ArrowDown", "ArrowRight"].includes(event.key)) return;
        event.preventDefault();
        if (event.shiftKey) {
          resize.dispatchEvent(new KeyboardEvent("keydown", {key: event.key}));
          return;
        }
        const candidates = [...items].filter(([id]) => id !== name)
          .map(([id, {tile}]) => [id, tile.getBoundingClientRect()]);
        const next = nextPreviewTile(widget.getBoundingClientRect(), candidates, event.key);
        if (next) {
          selectedWidget = next;
          renderLayoutDialog(next);
          document.activeElement?.scrollIntoView({block: "nearest", inline: "nearest"});
        }
      };
      widget.append(head, resize, widgetPreview(name));
      if (!freePlacementActive()) controls.drop(widget, column, name);
      return widget;
    };
    const emptySlots = [];
    for (const [column, names] of columns.entries()) {
      if (names.length || freePlacementActive()) continue;
      const slot = controls.button("empty-" + column, t.choosePlacement, columnLabel(column) + " · " + t.choosePlacement,
        () => controls.openPicker(column));
      slot.className = "go layout-empty-slot";
      slot.dataset.dropColumn = String(column);
      controls.drop(slot, column);
      emptySlots.push({slot, column});
      grid.append(slot);
    }
    for (const name of columns.flat()) {
      const tile = renderWidget(name), zone = $(name + "-zone");
      items.set(name, {tile, zone});
      grid.append(tile);
    }
    const scroller = document.createElement("div");
    scroller.className = "layout-display-scroll";
    scroller.append(grid);
    section.append(header, hint, scroller);
    return {section, scroller, observe() {
      const draw = () => {
        if (!grid.clientWidth || !surface.clientWidth) return;
        previewScale = grid.clientWidth / surface.clientWidth;
        const free = freePlacementActive();
        const guideScale = previewScale * (free ? freeHeightScale() : 1);
        grid.style.setProperty("--preview-grid-row", previewGuideStep(FREE_STEP * guideScale) + "px");
        if (free) {
          grid.style.setProperty("--free-grid-start", freeCanvas.left * previewScale + "px");
          grid.style.setProperty("--free-grid-width", freeCanvas.width * previewScale + "px");
          grid.style.setProperty("--free-grid-track", freeCanvas.track * previewScale + "px");
        }
        const origin = surface.getBoundingClientRect();
        let bottom = surface.clientHeight * previewScale;
        const edges = new Set();
        for (const {tile, zone} of items.values()) {
          const bounds = projectWidget(zone.getBoundingClientRect(), origin, previewScale,
            surface.scrollTop + stackScroll(zone));
          bottom = Math.max(bottom, bounds.top + bounds.height);
          edges.add(Math.round(bounds.left));
          edges.add(Math.round(bounds.left + bounds.width));
          if (tile.hasAttribute("data-resizing")) continue;
          tile.toggleAttribute("data-short-tile", bounds.height < 58);
          tile.toggleAttribute("data-label-only", bounds.height < 36);
          for (const [key, value] of Object.entries(bounds)) {
            const length = value + "px";
            if (tile.style[key] !== length) tile.style[key] = length;
          }
        }
        if (!free) {
          const widths = layoutWidths();
          for (const {slot, column} of emptySlots) {
            const allTracks = responsiveTracks(columns.length) === columns.length;
            const left = widths.slice(0, column).reduce((sum, width) => sum + width, 0);
            slot.style.left = (allTracks ? left : 0) + "%";
            slot.style.width = (allTracks ? widths[column] : 100) + "%";
            if (!allTracks) {
              slot.style.top = bottom + "px";
              bottom += slot.offsetHeight + 6;
            } else slot.style.top = "0px";
          }
          const lines = [...edges].filter(x => x >= 0 && x < grid.clientWidth).sort((a, b) => a - b)
            .map(x => "transparent " + x + "px, var(--preview-guide) " + x + "px " + (x + 1) + "px, transparent " + (x + 1) + "px");
          grid.style.setProperty("--preview-column-lines", lines.length ? "linear-gradient(to right, " + lines.join(",") + ")" : "none");
        }
        const height = Math.ceil(bottom + (free ? Math.max(80, surface.clientHeight * previewScale / 3) : 0)) + "px";
        if (grid.style.height !== height) grid.style.height = height;
      };
      let frame = 0;
      const refresh = () => { if (!frame) frame = requestAnimationFrame(() => { frame = 0; draw(); }); };
      const observer = new ResizeObserver(refresh);
      observer.observe(scroller);
      observer.observe(surface);
      for (const {zone} of items.values()) observer.observe(zone);
      surface.addEventListener("scroll", refresh, {capture: true, passive: true});
      draw();
      previewFlow = {refresh, disconnect() {
        observer.disconnect();
        cancelAnimationFrame(frame);
        surface.removeEventListener("scroll", refresh, true);
      }};
    }};
  }
  function addWidgetCopy(settings, column, type) {
    const hex = Array.from(crypto.getRandomValues(new Uint8Array(6)), byte => byte.toString(16).padStart(2, "0"));
    const name = type + "~" + hex.join("");
    settings.cols[column].push(name);
    return name;
  }
  let editorUndo = null;
  function replaceEditorLayout(next, key, profile = "", appearance = null) {
    const undo = {layout: copyLayout({...layout, clock: clockView.getSettings()}), profile: selectedLayout, widget: selectedWidget,
      appearance: {theme, display: displayPreference}};
    if (appearance) applyProfileAppearance(appearance);
    selectedLayout = profile;
    viewportDrafts.clear();
    changeLayout(copyLayout(next), key, undo);
  }
  function renderLayoutDialog(focus) {
    clearLayoutPreview();
    const box = $("layout-content"), keep = box.scrollTop;
    const previewScroll = box.querySelector(".layout-display-scroll")?.scrollTop || 0;
    const button = (key, text, label, action, disabled) => {
      const b = document.createElement("button");
      b.type = "button"; b.className = "go"; b.textContent = text; b.dataset.key = key; b.disabled = Boolean(disabled);
      b.setAttribute("aria-label", label); b.onclick = action;
      return b;
    };
    const select = (key, label, options, value, action) => {
      const s = document.createElement("select");
      s.dataset.key = key;
      for (const [v, text] of options) { const o = document.createElement("option"); o.value = v; o.textContent = text; s.append(o); }
      s.value = value; s.onchange = () => action(s.value);
      return detailField(label, s);
    };
    const edit = (key, change) => {
      if (restoringEditor) return;
      viewportDrafts.delete(key);
      const next = copyLayout(layout); change(next); changeLayout(next, key);
    };
    const same = JSON.stringify(shareableLayout(layout));
    const current = Object.keys(PRESETS).find(n => JSON.stringify(copyLayout(PRESETS[n])) === same) || "";
    const presets = Object.keys(PRESETS).map(n => [n, t.presetNames[n]]);
    if (!current) presets.unshift(["", t.layoutCustom]);
    const note = document.createElement("p");
    note.className = "muted";
    note.setAttribute("role", "status");
    note.textContent = t.layoutReplaced;
    const controls = [
      select("placement", t.placement, [["stacked", t.stacked], ["free", t.freePlacement]], layout.free ? "free" : "stacked",
        value => {
          const next = copyLayout(layout);
          if (value === "free") useFreePlacement(next); else { delete next.free; delete next.freeWidth; }
          replaceEditorLayout(next, "placement");
        }),
      select("preset", t.layoutPreset, presets, current, v => {
        if (!Object.hasOwn(PRESETS, v)) return;
        replaceEditorLayout(PRESETS[v], "preset");
      }),
      select("columns", t.columnCount, [1, 2, 3, 4].map(n => [String(n), String(n)]), String(layout.cols.length),
        v => edit("columns", n => setColumnCount(n, Number(v)))),
      select("font", t.layoutFont, FONTS.map(v => [v, t.fontNames[v]]), layout.font, v => edit("font", n => { n.font = v; }))
    ];
    if (!freePlacementActive() && layout.cols.length === 2) controls.push(select("ratio", t.layoutRatio, RATIOS.map(v => [v, t.ratioNames[v]]),
      layout.ratio, v => edit("ratio", n => { n.ratio = v; n.split = null; })));
    const viewMode = document.createElement("div");
    viewMode.className = "layout-guide-controls";
    viewMode.setAttribute("role", "group");
    viewMode.setAttribute("aria-label", t.layoutView);
    for (const [active, label, key] of [[true, t.previewMode, "visual"], [false, t.listMode, "list"]]) {
      const option = button(key, label, label, () => {
        visualLayout = active;
        saveLocalJson(layoutEditorKey, active ? "preview" : "list");
        renderLayoutDialog(key);
      });
      option.setAttribute("aria-pressed", String(visualLayout === active));
      viewMode.append(option);
    }
    const view = document.createElement("div");
    const widths = layoutWidths();
    const width = widths[0];
    let live = null;
    const toolbar = detailFields(...controls);
    toolbar.classList.add("layout-editor-toolbar");
    const setup = document.createElement("div");
    setup.className = "layout-secondary-fields";
    const sections = (key, label, ...items) => {
      const section = document.createElement("details"), heading = document.createElement("summary");
      section.className = "layout-secondary";
      section.dataset.editorSection = key;
      section.open = box.querySelector('[data-editor-section="' + key + '"]')?.open || false;
      heading.textContent = label;
      heading.dataset.key = "section-" + key;
      section.append(heading, ...items);
      return section;
    };
    setup.append(...controls.slice(2), select("auto-height", t.autoHeight,
      [["on", t.heightFitsWindow], ["off", t.heightStaysFixed]], layout.autoHeight === false ? "off" : "on",
      value => edit("auto-height", next => {
        if (value === "off") next.autoHeight = false;
        else delete next.autoHeight;
      })));
    const topbar = document.createElement("div");
    topbar.className = "layout-editor-topbar";
    const topActions = document.createElement("div");
    topActions.className = "layout-top-actions";
    topbar.append(toolbar, viewMode, topActions);
    const nodes = [topbar];
    if (editorUndo) {
      const previous = editorUndo;
      const undo = button("layout-undo", t.layoutUndo, t.layoutUndo, () => {
        selectedLayout = namedLayouts.some(entry => entry.name === previous.profile) ? previous.profile : "";
        selectedWidget = previous.widget;
        if (previous.appearance) applyProfileAppearance(previous.appearance);
        viewportDrafts.clear();
        changeLayout(previous.layout, "preset");
      });
      const notice = document.createElement("div");
      notice.className = "layout-undo-notice";
      notice.append(note, undo);
      nodes.push(notice);
    }
    if (!freePlacementActive() && layout.cols.length === 2) {
      const slider = detailInput("desk-column-slider", "range", width);
      const percent = detailInput("desk-column-percent", "number", width);
      const right = document.createElement("output");
      const widths = document.createElement("div");
      widths.className = "layout-width-controls";
      for (const [input, key] of [[slider, "column-slider"], [percent, "column-percent"]]) {
        input.dataset.key = key;
        input.min = String(MIN_SPLIT);
        input.max = String(MAX_SPLIT);
        input.step = "1";
        input.oninput = () => {
          if (!Number.isFinite(input.valueAsNumber)) return;
          const value = clamp(input.valueAsNumber, MIN_SPLIT, MAX_SPLIT);
          (input === slider ? percent : slider).value = String(value);
          right.textContent = fmt(t.rightPercent, {n: 100 - value});
        };
        input.onchange = () => edit(key, n => {
          n.split = Number.isFinite(input.valueAsNumber) ? clamp(input.valueAsNumber, MIN_SPLIT, MAX_SPLIT) : null;
        });
      }
      slider.setAttribute("aria-label", t.leftPercent);
      percent.setAttribute("aria-label", t.leftPercent);
      right.textContent = fmt(t.rightPercent, {n: 100 - width});
      widths.append(detailField(t.leftPercent, slider), percent, right);
      setup.append(widths);
    }
    if (!freePlacementActive() && layout.cols.length > 2) {
      const group = document.createElement("fieldset"), legend = document.createElement("legend");
      group.className = "layout-track-widths";
      legend.textContent = t.layoutRatio;
      group.append(legend);
      const inputs = widths.map((width, index) => {
        const key = "track-width-" + index;
        const input = detailInput("desk-" + key, "number", width);
        input.dataset.key = key;
        input.min = String(MIN_TRACK);
        input.max = String(100 - MIN_TRACK * (widths.length - 1));
        input.step = "1";
        const adjusted = () => adjustTrackWidth(widths, index, input.valueAsNumber);
        input.oninput = () => {
          if (!Number.isFinite(input.valueAsNumber)) return;
          const next = adjusted();
          inputs.forEach((field, i) => { if (i !== index) field.value = String(next[i]); });
        };
        input.onchange = () => edit(key, n => {
          if (Number.isFinite(input.valueAsNumber)) n.widths = adjusted();
        });
        group.append(detailField(columnLabel(index) + " (%)", input));
        return input;
      });
      const hint = document.createElement("small");
      hint.className = "muted";
      hint.textContent = lang === "ja" ? "合計が100%になるように、他の列の幅も調整します。" :
        "Other columns adjust to keep the total at 100%.";
      group.append(hint);
      setup.append(group);
    }
    const editor = document.createElement("div"), inspector = document.createElement("aside");
    const inspectorTitle = document.createElement("h3");
    editor.className = "layout-editor";
    inspector.id = "desk-widget-inspector";
    inspectorTitle.textContent = t.widgetInspector;
    inspectorTitle.tabIndex = -1;
    inspectorTitle.dataset.key = "inspector-title";
    const inspectorHead = document.createElement("div"), inspectorBody = document.createElement("div");
    inspectorHead.className = "layout-inspector-heading";
    inspectorBody.className = "layout-inspector-body";
    const jump = button("jump-preview", t.jumpToPreview, t.jumpToPreview, () => {
      const tile = box.querySelector(".layout-tile-title[aria-pressed=true]");
      (tile || box.querySelector('[data-key="preview-title"]')).focus();
    });
    jump.classList.add("layout-mobile-jump");
    inspectorHead.append(inspectorTitle, jump);
    inspector.append(inspectorHead, inspectorBody);
    const canCopy = layout.cols.flat().length < BLOCKS.length + copyLimit;
    const addToLayout = (name, column, copy = false) => {
      const next = copyLayout(layout), sourceName = name;
      if (copy) {
        name = addWidgetCopy(next, column, widgetType(sourceName));
        for (const key of ["heights", "fonts", "densities", "sizes", "summaryRows", "views", "heightGrowth", "stackPosition", "collapseToFit", "alwaysFold"]) {
          if (Object.hasOwn(next[key] || {}, sourceName)) next[key][name] = next[key][sourceName];
        }
        if (next.dateCards?.[sourceName]) (next.dateCards ??= {})[name] = {...next.dateCards[sourceName]};
        if (next.widgetOptions?.[sourceName]) (next.widgetOptions ??= {})[name] = {...next.widgetOptions[sourceName]};
        if (widgetType(sourceName) === "deadlines") {
          (next.deadlineCopies ??= {})[name] = deadlineHorizonOf(next, sourceName) || 0;
        }
        for (const key of COPY_VIEW_KEYS[widgetType(sourceName)] || []) {
          setView(next, name, key, viewOf(next, sourceName, key));
        }
        setWidgetSpan(next, name, Math.min(next.spans[sourceName] || 1, next.cols.length - column));
      } else {
        const source = next.cols.find(col => col.includes(name));
        source.splice(source.indexOf(name), 1);
        next.cols[column].push(name);
        next.hidden = next.hidden.filter(id => id !== name);
      }
      if (next.free) {
        const original = next.free[sourceName];
        const w = copy && original ? original.w : clamp(widths[column] * FREE_TRACKS / 100, 1, FREE_TRACKS);
        const x = clamp(widths.slice(0, column).reduce((sum, width) => sum + width, 0) * FREE_TRACKS / 100, 0, FREE_TRACKS - w);
        const gap = parseFloat(getComputedStyle($("cols")).columnGap) || 0;
        const bottom = Math.max(0, ...Object.entries(next.free)
          .filter(([id, pos]) => id !== name && !next.hidden.includes(id) && x < pos.x + pos.w && pos.x < x + w)
          .map(([id, pos]) => pos.y + freeWidgetHeight(next, id) + gap));
        next.free[name] = readFreePosition({x, w, y: Math.ceil(bottom / FREE_STEP) * FREE_STEP, h: original?.h});
      }
      selectedWidget = name;
      changeLayout(next, name);
      box.querySelector('[data-key="' + name + '"]')?.scrollIntoView({block: "nearest", inline: "nearest"});
    };
    const hideWidget = (settings, name) => {
      if (!isCopy(name)) { settings.hidden.push(name); return; }
      const source = settings.cols.find(col => col.includes(name));
      source.splice(source.indexOf(name), 1);
      settings.hidden = settings.hidden.filter(id => id !== name);
      if (settings.free) delete settings.free[name];
    };
    const moveWidget = (name, column, target, after = false) => {
      if (name === target) return;
      selectedWidget = name;
      edit(name, n => {
        const source = n.cols.find(col => col.includes(name));
        source.splice(source.indexOf(name), 1);
        const dest = n.cols[column];
        const index = target ? dest.indexOf(target) + (after ? 1 : 0) : dest.length;
        dest.splice(index, 0, name);
      });
    };
    const dropWidget = (target, column, name) => {
      const after = event => event.clientY > target.getBoundingClientRect().top + target.offsetHeight / 2;
      target.ondragover = event => {
        if (!draggedWidget) return;
        event.preventDefault();
        event.stopPropagation();
        target.toggleAttribute("data-drop-before", !after(event));
        target.toggleAttribute("data-drop-after", after(event));
      };
      const clear = () => {
        target.removeAttribute("data-drop-before");
        target.removeAttribute("data-drop-after");
      };
      target.ondragleave = event => { if (!(event.relatedTarget instanceof Node) || !target.contains(event.relatedTarget)) clear(); };
      target.ondrop = event => {
        const moving = draggedWidget;
        clear();
        if (!moving) return;
        event.preventDefault();
        event.stopPropagation();
        draggedWidget = null;
        moveWidget(moving, column, name, after(event));
      };
    };
    const placeFree = (name, grid, clientX, clientY) => {
      const rect = grid.getBoundingClientRect();
      const tile = grid.querySelector('[data-widget="' + name + '"]');
      if (!tile) return;
      const width = layout.free[name]?.w ?? measureFreePosition(name).w;
      selectedWidget = name;
      const x = clamp(((clientX - rect.left) / previewScale - freeCanvas.left) / freeCanvas.track, 0, FREE_TRACKS - width);
      const scale = freeHeightScale();
      const spot = layout.free[name] || measureFreePosition(name);
      edit(name, next => { next.free[name] = readFreePosition({...spot, x, y: (clientY - rect.top) / (previewScale * scale), w: width}); });
    };
    const dropFree = grid => {
      const marker = document.createElement("div");
      marker.className = "layout-drop-marker";
      marker.hidden = true;
      grid.append(marker);
      grid.ondragover = event => {
        if (!draggedWidget) return;
        event.preventDefault();
        const rect = grid.getBoundingClientRect();
        const track = freeCanvas.track * previewScale, origin = freeCanvas.left * previewScale;
        const tile = grid.querySelector('[data-widget="' + draggedWidget + '"]');
        if (!tile || !track) return;
        const width = layout.free[draggedWidget]?.w || Math.max(1, Math.round(tile.offsetWidth / track));
        const x = clamp((event.clientX - rect.left - origin) / track, 0, FREE_TRACKS - width);
        const step = FREE_STEP * previewScale * freeHeightScale();
        marker.style.left = origin + x * track + "px";
        marker.style.top = Math.max(0, Math.round((event.clientY - rect.top) / step) * step) + "px";
        marker.style.width = tile.offsetWidth + "px";
        marker.style.height = tile.offsetHeight + "px";
        marker.hidden = false;
      };
      grid.ondragleave = event => {
        if (!(event.relatedTarget instanceof Node) || !grid.contains(event.relatedTarget)) marker.hidden = true;
      };
      grid.ondrop = event => {
        marker.hidden = true;
        if (!draggedWidget) return;
        event.preventDefault();
        placeFree(draggedWidget, grid, event.clientX, event.clientY);
        draggedWidget = null;
      };
    };
    const touchSlop = 8;
    let activePointer = null;
    const trackPointer = (start, finish, update) => {
      if (activePointer !== null || start.button !== 0 || !start.isPrimary) return false;
      const handle = start.currentTarget, {pointerId} = start;
      handle.setPointerCapture(pointerId);
      activePointer = pointerId;
      const listeners = new AbortController(), {signal} = listeners;
      const end = event => {
        if (event.pointerId !== pointerId) return;
        listeners.abort();
        activePointer = null;
        const commit = event.type === "pointerup" && handle.hasPointerCapture(pointerId) &&
          handle.isConnected && $("layout-dialog").open && !box.hidden;
        finish(event, commit);
      };
      if (update) handle.addEventListener("pointermove", event => {
        if (event.pointerId === pointerId) update(event);
      }, {signal});
      for (const type of ["pointerup", "pointercancel", "lostpointercapture"]) {
        handle.addEventListener(type, end, {signal});
      }
      return true;
    };
    const dragWidget = (grip, name) => {
      grip.draggable = true;
      grip.ondragstart = event => {
        draggedWidget = name;
        event.dataTransfer.setData("text/plain", name);
        event.dataTransfer.effectAllowed = "move";
      };
      grip.ondragend = () => {
        draggedWidget = null;
        for (const marker of box.querySelectorAll(".layout-drop-marker")) marker.hidden = true;
        box.querySelectorAll("[data-drop-before], [data-drop-after]").forEach(node => {
          node.removeAttribute("data-drop-before");
          node.removeAttribute("data-drop-after");
        });
      };
      grip.onpointerdown = start => {
        if (start.pointerType === "mouse") return;
        const rect = grip.closest("[data-preview-widget]").getBoundingClientRect();
        const offsetX = start.clientX - rect.left, offsetY = start.clientY - rect.top;
        trackPointer(start, (end, commit) => {
          if (!commit || Math.hypot(end.clientX - start.clientX, end.clientY - start.clientY) < touchSlop) return;
          const hit = document.elementFromPoint(end.clientX, end.clientY);
          if (!hit || !box.contains(hit)) return;
          if (freePlacementActive()) {
            const grid = hit.closest(".layout-display-grid");
            if (grid) placeFree(name, grid, end.clientX - offsetX, end.clientY - offsetY);
            return;
          }
          const target = hit.closest("[data-drop-column]");
          if (!target) return;
          const bounds = target.getBoundingClientRect();
          moveWidget(name, Number(target.dataset.dropColumn), target.dataset.widget,
            end.clientY > bounds.top + bounds.height / 2);
        });
      };
    };
    const resizeWidget = (handle, tile, name, column, grid, tracks) => {
      const free = freePlacementActive() ? layout.free[name] || measureFreePosition(name) : null;
      const maximumSpan = free ? FREE_TRACKS - free.x : layout.cols.length - column;
      const currentSpan = free?.w ?? layout.spans[name] ?? 1;
      const sizeScale = free ? freeHeightScale() : 1;
      const currentHeight = () => $(name + "-zone").getBoundingClientRect().height / sizeScale;
      const save = (height, span) => {
        selectedWidget = name;
        edit(name, next => {
          if (height !== null) setWidgetHeight(next, name, height);
          if (free) next.free[name] = readFreePosition({...free, w: span});
          else setWidgetSpan(next, name, clamp(span, 1, maximumSpan));
        });
      };
      handle.onkeydown = event => {
        const vertical = {ArrowUp: -16, ArrowDown: 16}[event.key];
        const horizontal = {ArrowLeft: -1, ArrowRight: 1}[event.key];
        if (!vertical && !horizontal) return;
        event.preventDefault();
        save(vertical ? currentHeight() + vertical : null, currentSpan + (horizontal || 0));
      };
      handle.onpointerdown = start => {
        const height = currentHeight(), rect = tile.getBoundingClientRect();
        const columnWidth = free ? freeCanvas.track * previewScale : grid.clientWidth / tracks;
        const scale = previewScale * sizeScale, originalWidth = tile.style.width, originalHeight = tile.style.height;
        const slop = start.pointerType === "mouse" ? 4 : touchSlop;
        const sizeAt = event => {
          const dx = event.clientX - start.clientX, dy = event.clientY - start.clientY;
          const span = tracks > 1 && Math.abs(dx) >= slop ?
            clamp(currentSpan + Math.round(dx / columnWidth), 1, maximumSpan) : currentSpan;
          const bounded = clamp(height + dy / scale, minHeight(name), MAX_HEIGHT);
          const adjusted = Math.abs(dy) >= slop && Math.sign(bounded - height) === Math.sign(dy) ? bounded : null;
          return {dx, span, adjusted};
        };
        const finish = (event, commit) => {
          tile.removeAttribute("data-resizing");
          tile.style.width = originalWidth;
          tile.style.height = originalHeight;
          if (!commit) return;
          const {span, adjusted} = sizeAt(event);
          if (adjusted !== null || span !== currentSpan) save(adjusted, span);
        };
        const update = event => {
          const {dx, adjusted} = sizeAt(event);
          tile.style.width = tracks > 1 && Math.abs(dx) >= slop ?
            clamp(rect.width + dx, 48, grid.clientWidth) + "px" : originalWidth;
          tile.style.height = adjusted === null ? originalHeight : adjusted * scale + "px";
        };
        if (trackPointer(start, finish, update)) tile.setAttribute("data-resizing", "");
      };
    };
    const previousPicker = box.querySelector("#layout-widget-catalog:not([hidden])");
    const picker = document.createElement("section");
    picker.className = "layout-widget-catalog";
    picker.id = "layout-widget-catalog";
    picker.setAttribute("aria-label", t.addWidget);
    const filter = detailInput("layout-widget-query", "search", previousPicker?.querySelector("input").value ?? "");
    filter.dataset.key = "widget-query";
    const destination = document.createElement("select");
    destination.dataset.key = "widget-destination";
    destination.replaceChildren(...layout.cols.map((_, i) => new Option(columnLabel(i), String(i))));
    destination.value = String(Math.max(0, layout.cols.findIndex(names => names.includes(selectedWidget))));
    const previousDestination = previousPicker?.querySelector("select").value;
    if (previousDestination && Number(previousDestination) < layout.cols.length) destination.value = previousDestination;
    const choices = document.createElement("div"), emptyChoices = document.createElement("p");
    choices.className = "layout-widget-catalog-choices";
    emptyChoices.className = "muted";
    emptyChoices.setAttribute("role", "status");
    emptyChoices.textContent = t.noWidgetChoices;
    const togglePicker = button("add-widget", t.addWidget, t.addWidget, () => {
      if (picker.hidden) openPicker();
      else setPickerOpen(false);
    });
    togglePicker.classList.add("go-primary");
    togglePicker.setAttribute("aria-controls", picker.id);
    const setPickerOpen = open => {
      picker.hidden = !open;
      togglePicker.setAttribute("aria-expanded", String(open));
    };
    const openPicker = column => {
      if (column !== undefined) destination.value = String(column);
      setPickerOpen(true);
      filter.focus();
    };
    const renderChoices = () => {
      const needle = normalizeWidgetQuery(filter.value);
      const rows = [[t.unusedWidgets, layout.cols.flat().filter(name => blockAvailable(name) && layout.hidden.includes(name)), false],
        [t.duplicateWidgets, canCopy ? BLOCKS.filter(name => blockAvailable(name) && widgetVisible(name)) : [], true]];
      choices.replaceChildren();
      for (const [label, names, copy] of rows) {
        const matches = names.filter(name => normalizeWidgetQuery(widgetTitle(name)).includes(needle));
        if (!matches.length) continue;
        const group = document.createElement("fieldset"), heading = document.createElement("legend"), grid = document.createElement("div");
        heading.textContent = label;
        for (const name of matches) {
          const title = widgetTitle(name);
          grid.append(button("pick-" + (copy ? "copy-" : "") + name, title, title, () => {
            setPickerOpen(false);
            addToLayout(name, Number(destination.value), copy);
          }));
        }
        group.append(heading, grid);
        choices.append(group);
      }
      emptyChoices.hidden = choices.childElementCount > 0;
    };
    filter.oninput = renderChoices;
    picker.append(detailFields(detailField(t.widgetQuery, filter), detailField(t.widgetDestination, destination)), choices, emptyChoices);
    setPickerOpen(Boolean(previousPicker));
    renderChoices();
    topActions.append(togglePicker);
    nodes.push(picker);
    if (!visualLayout) nodes.push(view);
    if (visualLayout) {
      const visible = layout.cols.flat().filter(name => blockAvailable(name) && !layout.hidden.includes(name));
      if (!visible.includes(selectedWidget)) selectedWidget = visible[0] || "";
      live = layoutPreview({button, drag: dragWidget, drop: dropWidget, dropFree, openPicker, resize: resizeWidget});
      editor.append(live.section, inspector);
      nodes.push(editor);
    }
    const palette = document.createElement("div");
    palette.className = "layout-palette";
    layout.cols.forEach((names, c) => {
      const group = document.createElement("fieldset"), legend = document.createElement("legend");
      group.className = "layout-col"; legend.textContent = columnLabel(c); group.append(legend);
      const available = names.filter(name => blockAvailable(name) && (!visualLayout || !layout.hidden.includes(name)));
      available.forEach((name, position) => {
        if (visualLayout && name !== selectedWidget) return;
        const i = names.indexOf(name);
        const row = document.createElement("div"), label = document.createElement("label"), check = document.createElement("input");
        row.className = "layout-row"; check.type = "checkbox"; check.checked = !layout.hidden.includes(name); check.dataset.key = name;
        check.onchange = () => edit(name, n => { n.hidden = check.checked ? n.hidden.filter(x => x !== name) : [...n.hidden, name]; });
        label.append(check, widgetTitle(name));
        if (visualLayout) {
          inspectorTitle.textContent = fmt(t.editingWidget, {title: widgetTitle(name)});
        }
        // At a column edge, continue into the neighbouring column: narrow screens show all columns as one list.
        const shownIn = col => layout.cols[col].filter(id => blockAvailable(id) && (!visualLayout || !layout.hidden.includes(id)));
        const neighbour = by => { for (let k = c + by; k >= 0 && k < layout.cols.length; k += by) if (shownIn(k).length) return k; return -1; };
        const shift = by => edit(name + (by < 0 ? "-up" : "-down"), n => {
          const list = n.cols[c];
          if (available[position + by] !== undefined) {
            const j = list.indexOf(available[position + by]);
            [list[i], list[j]] = [list[j], list[i]];
            return;
          }
          const k = neighbour(by);
          if (k < 0) return;
          list.splice(list.indexOf(name), 1);
          const shown = shownIn(k), dest = n.cols[k];
          if (by > 0) dest.splice(dest.indexOf(shown[0]), 0, name);
          else dest.splice(dest.indexOf(shown[shown.length - 1]) + 1, 0, name);
        });
        const atTop = position === 0 && neighbour(-1) < 0, atBottom = position === available.length - 1 && neighbour(1) < 0;
        const move = v => edit(name + "-move", n => { n.cols[c].splice(i, 1); n.cols[Number(v)].push(name); });
        const size = document.createElement("select");
        size.dataset.key = name + "-font"; size.setAttribute("aria-label", widgetTitle(name) + ": " + t.layoutBlockFont);
        for (const v of ["", ...BLOCK_FONTS]) {
          const o = document.createElement("option");
          o.value = v; o.textContent = !v ? t.fontDefault : v === "xl" ? t.fontXl : t.fontNames[v]; size.append(o);
        }
        size.value = layout.fonts[name] || "";
        size.onchange = () => edit(name + "-font", n => { if (size.value) n.fonts[name] = size.value; else delete n.fonts[name]; });
        const options = visualLayout ? document.createElement("div") : row;
        if (visualLayout) options.className = "layout-card-options";
        if (!visualLayout) options.append(label);
        options.append(visualLayout ? detailField(t.layoutBlockFont, size) : size,
          button(name + "-up", t.layoutUp, widgetTitle(name) + ": " + t.layoutUp, () => shift(-1), atTop),
          button(name + "-down", t.layoutDown, widgetTitle(name) + ": " + t.layoutDown, () => shift(1), atBottom));
        if (layout.cols.length === 2) options.append(button(name + "-move", c ? t.layoutLeft : t.layoutRight,
          widgetTitle(name) + ": " + (c ? t.layoutLeft : t.layoutRight), () => move(1 - c)));
        if (layout.cols.length > 2) {
          const destination = select(name + "-move", t.widgetColumn,
            layout.cols.map((_, j) => [String(j), columnLabel(j)]), String(c), move);
          destination.querySelector("select").setAttribute("aria-label", widgetTitle(name) + ": " + t.widgetColumn);
          options.append(destination);
        }
        const heightKey = name + "-height";
        const height = detailInput("layout-height-" + name, "number", layout.heights[name] ?? "");
        height.dataset.key = heightKey;
        height.min = String(minHeight(name));
        height.max = String(MAX_HEIGHT);
        height.step = "1";
        const measured = $(name + "-zone").getBoundingClientRect().height;
        const base = widgetHeight(layout, name) ??
          (layout.free || isWidgetFolded(name) ? freeWidgetHeight(layout, name) : measured);
        const heightBase = clamp(base, minHeight(name), MAX_HEIGHT);
        height.placeholder = String(heightBase);
        height.onchange = () => edit(heightKey, n => setWidgetHeight(n, name, height.valueAsNumber));
        const density = select(name + "-density", t.layoutDensity,
          [["standard", t.densityStandard], ["compact", t.densityCompact],
            ["summary", t.densitySummary], ["full", t.densityFull],
            ...(MINI_GRAPH_TYPES.includes(widgetType(name)) ? [["graph", t.densityGraph]] : [])], layout.densities[name] || "standard",
          v => edit(name + "-density", n => { if (v === "standard") delete n.densities[name]; else n.densities[name] = v; }));
        const view = viewModesFor(widgetType(name)).length ? select(name + "-row-view", t.widgetView,
          [["list", t.viewList], ["cards", t.viewCards], ["board", t.viewBoard]].filter(([m]) => m === "list" || viewModesFor(widgetType(name)).includes(m)), layout.views?.[name] || "list",
          v => edit(name + "-row-view", n => {
            if (v === "list") { if (n.views) delete n.views[name]; }
            else (n.views ??= {})[name] = v;
          })) : null;
        view?.querySelector("select").setAttribute("aria-label", widgetTitle(name) + ": " + t.widgetView);
        const summaryRows = select(name + "-summary-rows", t.summaryRows,
          [["", t.widgetAuto], ...[1, 2, 3, 4, 5].map(n => [String(n), String(n)])],
          String(layout.summaryRows?.[name] ?? ""), v => edit(name + "-summary-rows", n => {
            if (v) (n.summaryRows ??= {})[name] = Number(v);
            else if (n.summaryRows) delete n.summaryRows[name];
          }));
        height.setAttribute("aria-label", widgetTitle(name) + ": " + t.layoutHeight);
        density.querySelector("select").setAttribute("aria-label", widgetTitle(name) + ": " + t.layoutDensity);
        summaryRows.querySelector("select").setAttribute("aria-label", widgetTitle(name) + ": " + t.summaryRows);
        const sizing = document.createElement("div");
        sizing.className = "layout-widget-sizing";
        const custom = layout.widgetOptions?.[name] || {};
        const customField = (key, value, focus = name + "-" + key) => edit(focus, next => {
          const updated = readWidgetOptions({...custom, [key]: value}, name, next.cols.flat());
          if (updated) (next.widgetOptions ??= {})[name] = updated;
          else if (next.widgetOptions) delete next.widgetOptions[name];
        });
        const customTitle = detailInput("layout-title-" + name, "text", custom.title || "");
        customTitle.dataset.key = name + "-title";
        customTitle.maxLength = WIDGET_TITLE_LIMIT;
        customTitle.placeholder = t.blockNames[widgetType(name)];
        customTitle.onchange = () => customField("title", customTitle.value);
        const choices = detailFields(
          detailField(t.widgetDisplayName, customTitle),
          select(name + "-accent", t.widgetAccent, [["", t.fontDefault], ...WIDGET_ACCENTS.map((value, i) =>
            [value, t.widgetAccentNames[i]])], custom.accent || "", value => customField("accent", value)),
          select(name + "-inset", t.widgetInset, [["", t.automatic], ["tight", t.widgetInsetTight], ["roomy", t.widgetInsetRoomy]],
            custom.inset || "", value => customField("inset", value)),
          select(name + "-surface", t.widgetSurface, [["", t.automatic], ...WIDGET_SURFACES.map((value, i) =>
            [value, t.widgetSurfaces[i]])], custom.surface || "", value => customField("surface", value)),
          select(name + "-radius", t.widgetRadius, [["", t.automatic], ...WIDGET_RADII.map((value, i) =>
            [value, t.widgetRadii[i]])], custom.radius || "", value => customField("radius", value))
        );
        if (name === "capture") {
          const labels = {expand: t.captureExpand, submit: t.add, newItem: t.captureDialog,
            mood: t.recordMood, journal: t.recordJournal, resume: t.captureResume};
          const group = document.createElement("fieldset"), legend = document.createElement("legend");
          legend.textContent = t.captureButtonSettings; group.append(legend);
          for (const key of CAPTURE_BUTTONS) {
            const input = detailInput("layout-capture-button-" + key, "checkbox", "on");
            input.dataset.key = "capture-button-" + key;
            input.checked = captureButtonEnabled(key);
            input.onchange = () => customField("captureButtons", {...custom.captureButtons, [key]: input.checked}, "capture-button-" + key);
            const field = detailField(labels[key], input); field.classList.add("check"); group.append(field);
          }
          choices.append(group);
        }
        if (widgetType(name) === "postitem") choices.append(select(name + "-postType", t.widgetPostingType,
          POST_ITEM_KINDS.map(kind => [kind, postItemKindLabel(kind)]), custom.postType || "T", value => customField("postType", value)));
        const restore = button(name + "-reset-customization", t.widgetResetOptions, t.widgetResetOptions, () =>
          edit(name + "-title", next => { if (next.widgetOptions) delete next.widgetOptions[name]; }), !Object.keys(custom).length);
        const customization = sections(name + "-customization", t.widgetCustomization, choices, restore);
        customization.classList.add("layout-widget-customization");
        if (widgetType(name) === "rotation") {
          const interval = detailInput(name + "-seconds", "number", custom.seconds ?? 30);
          interval.dataset.key = interval.id;
          interval.min = "5";
          interval.max = "300";
          interval.onchange = () => customField("seconds", interval.valueAsNumber);
          const group = document.createElement("fieldset"), legend = document.createElement("legend");
          group.className = "desk-rotation-targets";
          legend.textContent = t.rotationTargets;
          group.append(legend);
          const targets = custom.targets || [];
          const visibleTargets = layout.cols.flat().filter(id => widgetType(id) !== "rotation" && visibleInColumn(id));
          const updateTargets = (next, focus) => customField("targets", next, focus);
          const addVirtualTarget = type => {
            let id = "virtual-" + type;
            for (let copy = 2; targets.includes(id); copy++) id = "virtual-" + type + "-copy-" + copy;
            updateTargets([...targets, id], name + "-target-order");
          };
          const virtualTypes = BLOCKS.filter(type => type !== "rotation" && blockAvailable(type) && $(type + "-zone"));
          for (const id of visibleTargets) {
            const input = detailInput(name + "-target-" + id, "checkbox", "on");
            input.dataset.key = input.id;
            input.checked = targets.includes(id);
            input.onchange = () => updateTargets(input.checked ? [...targets, id] : targets.filter(target => target !== id), input.id);
            const field = detailField(widgetTitle(id), input);
            field.classList.add("check");
            group.append(field);
          }
          for (const type of virtualTypes) {
            const id = "virtual-" + type;
            const instances = targets.filter(target => virtualTargetType(target) === type);
            const input = detailInput(name + "-target-" + id, "checkbox", "on");
            input.dataset.key = input.id;
            input.checked = instances.length > 0;
            input.onchange = () => {
              const next = input.checked ? [...targets, id] : targets.filter(target => virtualTargetType(target) !== type);
              customField("targets", next);
            };
            const field = detailField(t.blockNames[type] + t.rotationAdditionalTarget, input);
            field.classList.add("check");
            const addAnother = button(name + "-add-" + id, "+", fmt(t.rotationAddAnother, {title: t.blockNames[type]}),
              () => addVirtualTarget(type));
            addAnother.classList.add("desk-rotation-add-target");
            const candidate = document.createElement("div");
            candidate.className = "desk-rotation-candidate";
            candidate.append(field, addAnother);
            group.append(candidate);
          }
          const ordered = document.createElement("fieldset"), orderLegend = document.createElement("legend");
          ordered.className = "desk-rotation-order";
          orderLegend.textContent = t.rotationTargetOrder;
          ordered.append(orderLegend);
          const help = document.createElement("p");
          help.className = "muted";
          help.textContent = t.rotationTargetHelp;
          ordered.append(help);
          for (const [index, id] of targets.entries()) {
            const virtualType = virtualTargetType(id), title = virtualType
              ? (custom.targetOptions?.[id]?.title || t.blockNames[virtualType] + t.rotationAdditionalTarget)
              : widgetTitle(id);
            const row = document.createElement("div");
            row.className = "desk-rotation-target-row";
            const label = document.createElement("span");
            label.textContent = title;
            row.append(label,
              button(name + "-target-up-" + index, "↑", fmt(t.rotationMoveUp, {title}), () => {
                if (index < 1) return;
                const next = [...targets];
                [next[index - 1], next[index]] = [next[index], next[index - 1]];
                updateTargets(next, name + "-target-order");
              }, index < 1),
              button(name + "-target-down-" + index, "↓", fmt(t.rotationMoveDown, {title}), () => {
                if (index >= targets.length - 1) return;
                const next = [...targets];
                [next[index], next[index + 1]] = [next[index + 1], next[index]];
                updateTargets(next, name + "-target-order");
              }, index >= targets.length - 1),
              button(name + "-target-remove-" + index, "×", fmt(t.rotationRemoveTarget, {title}), () => {
                const next = targets.filter(target => target !== id);
                updateTargets(next, name + "-target-order");
              }));
            if (virtualType) {
              const targetCustom = custom.targetOptions?.[id] || {};
              const options = document.createElement("details");
              options.className = "desk-rotation-target-customization";
              const summary = document.createElement("summary");
              summary.textContent = t.rotationTargetSettings;
              options.append(summary);
              const setTargetOption = (key, value) => {
                const targetOptions = {...custom.targetOptions, [id]: {...targetCustom, [key]: value}};
                customField("targetOptions", targetOptions, name + "-target-order");
              };
              const targetName = detailInput(name + "-target-title-" + index, "text", targetCustom.title || "");
              targetName.dataset.key = targetName.id;
              targetName.maxLength = WIDGET_TITLE_LIMIT;
              targetName.placeholder = t.blockNames[virtualType];
              targetName.onchange = () => setTargetOption("title", targetName.value);
              options.append(detailField(t.rotationTargetTitle, targetName),
                select(name + "-target-accent-" + index, t.widgetAccent,
                  [["", t.fontDefault], ...WIDGET_ACCENTS.map((value, i) => [value, t.widgetAccentNames[i]])], targetCustom.accent || "",
                  value => setTargetOption("accent", value)),
                select(name + "-target-inset-" + index, t.widgetInset,
                  [["", t.automatic], ["tight", t.widgetInsetTight], ["roomy", t.widgetInsetRoomy]], targetCustom.inset || "",
                  value => setTargetOption("inset", value)),
                select(name + "-target-surface-" + index, t.widgetSurface,
                  [["", t.automatic], ...WIDGET_SURFACES.map((value, i) => [value, t.widgetSurfaces[i]])], targetCustom.surface || "",
                  value => setTargetOption("surface", value)),
                select(name + "-target-radius-" + index, t.widgetRadius,
                  [["", t.automatic], ...WIDGET_RADII.map((value, i) => [value, t.widgetRadii[i]])], targetCustom.radius || "",
                  value => setTargetOption("radius", value)));
              row.append(options);
            } else {
              row.append(button(name + "-target-configure-" + index, t.rotationConfigurePlaced,
                fmt(t.rotationConfigurePlaced, {title}), () => {
                  selectedWidget = id;
                  renderLayoutDialog(id + "-customization");
                }));
            }
            ordered.append(row);
          }
          sizing.append(detailField(t.rotationSeconds, interval), group, ordered);
        }
        sizing.append(customization);
        if (visualLayout) {
          const sizes = [["auto", t.widgetAuto], ["fill", t.widgetFill], ["s", t.fontNames.s], ["m", t.fontNames.m],
            ["l", t.fontNames.l], ["xl", t.fontXl]];
          const preset = select(name + "-size", t.widgetSize, sizes, layout.sizes?.[name] || "auto", v => {
            edit(name + "-size", n => {
              setWidgetSize(n, name, v, c);
              const width = {s: 3, m: 4, l: 6, xl: 9}[v];
              if (freePlacementActive() && width) {
                const spot = layout.free[name] || measureFreePosition(name);
                n.free[name] = readFreePosition({...spot, x: Math.min(spot.x, FREE_TRACKS - width), w: width});
              }
            });
          });
          sizing.append(preset);
        }
        const heightControls = document.createElement("div");
        heightControls.className = "layout-height-controls";
        const actions = document.createElement("div");
        actions.className = "layout-height-actions";
        for (const [direction, text, label, delta] of [
          ["down", "−8", t.decreaseWidgetHeight, -8], ["up", "+8", t.increaseWidgetHeight, 8]
        ]) {
          const key = heightKey + "-" + direction;
          actions.append(button(key, text, label, () => edit(key, n => setWidgetHeight(n, name, heightBase + delta)),
            delta < 0 ? heightBase === minHeight(name) : heightBase === MAX_HEIGHT));
        }
        actions.append(button(heightKey + "-reset", t.resetWidgetHeight, t.resetWidgetHeight,
          () => edit(heightKey, n => setWidgetHeight(n, name, null)), !Object.hasOwn(layout.heights, name)));
        heightControls.append(detailField(t.layoutHeight, height), actions);
        const growth = select(name + "-height-growth", t.heightGrowth,
          [["", t.defaultGrowth], ["fill", t.growToFill], ["none", t.keepAutoHeight]], layout.heightGrowth?.[name] ?? "",
          value => edit(name + "-height-growth", next => {
            if (value) (next.heightGrowth ??= {})[name] = value;
            else if (next.heightGrowth) delete next.heightGrowth[name];
            if (value === "fill") {
              setWidgetHeight(next, name, null);
              if (WIDGET_SIZES[next.sizes?.[name]]) delete next.sizes[name];
            }
          }));
        const pinPosition = select(name + "-stack-position", t.stackPosition,
          [["middle", t.stackMiddle], ["top", t.stackTop], ["bottom", t.stackBottom]], stackPosition(name),
          value => edit(name + "-stack-position", next => {
            if (value !== "middle") (next.stackPosition ??= {})[name] = value;
            else if (next.stackPosition) delete next.stackPosition[name];
          }));
        const autoFold = detailInput("desk-" + name + "-collapse-to-fit", "checkbox", "on");
        autoFold.dataset.key = name + "-collapse-to-fit";
        autoFold.checked = layout.collapseToFit?.[name] === true;
        autoFold.onchange = () => edit(autoFold.dataset.key, next => {
          if (autoFold.checked) (next.collapseToFit ??= {})[name] = true;
          else if (next.collapseToFit) delete next.collapseToFit[name];
        });
        const autoFoldField = detailField(t.collapseToFit, autoFold);
        autoFoldField.classList.add("check");
        const alwaysFold = detailInput("desk-" + name + "-always-fold", "checkbox", "on");
        alwaysFold.dataset.key = name + "-always-fold";
        alwaysFold.checked = layout.alwaysFold?.[name] === true;
        alwaysFold.onchange = () => edit(alwaysFold.dataset.key, next => {
          if (alwaysFold.checked) (next.alwaysFold ??= {})[name] = true;
          else if (next.alwaysFold) delete next.alwaysFold[name];
        });
        const alwaysFoldField = detailField(t.alwaysFold, alwaysFold);
        alwaysFoldField.classList.add("check");
        sizing.append(heightControls, growth, pinPosition, alwaysFoldField, autoFoldField, density, ...(view ? [view] : []), summaryRows);
        if (DATE_CARD_TYPES.includes(widgetType(name))) {
          const value = layout.dateCards?.[name] || {};
          const editDate = (field, nextValue) => edit(name + "-date-" + field, next => {
            const cards = (next.dateCards ??= {});
            cards[name] = {...cards[name], [field]: nextValue};
          });
          if (widgetType(name) === "datecountdown") sizing.append(select(name + "-date-source", t.dateSource,
            [["", t.dateFixed], ["event", t.dateEvent], ["deadline", t.dateDeadline]], value.source || "",
            source => editDate("source", source)));
          if (!value.source) for (const [field, label] of (widgetType(name) === "period"
            ? [["start", t.dateStart], ["end", t.dateEnd]] : [["end", t.dateEnd]])) {
            const key = name + "-date-" + field;
            const input = detailInput("desk-" + key, "datetime-local", value[field] || "");
            input.dataset.key = key;
            input.onchange = () => editDate(field, input.value);
            sizing.append(detailField(label, input));
          }
        }
        if (name === "mood") {
          const key = name + "-range";
          sizing.append(select(key, t.moodRange, DEADLINE_HORIZONS.map(days => [String(days), fmt(t.horizonDays, {n: days})]),
            String(layout.moodDays || 30), value => edit(key, next => { next.moodDays = Number(value); })));
          sizing.append(select(name + "-unit", t.moodUnit, MOOD_UNITS.map(unit => [unit, t.moodUnits[unit]]),
            layout.moodUnit || "day", value => edit(name + "-unit", next => {
              if (value === "day") delete next.moodUnit; else next.moodUnit = value;
            })));
        }
        if (name === "balance") {
          sizing.append(select(name + "-unit", t.balanceUnit, [["day", t.moodUnits.day], ["week", t.moodUnits.week]],
            layout.balanceUnit || "day", value => edit(name + "-unit", next => {
              if (value === "week") next.balanceUnit = "week"; else delete next.balanceUnit;
            })));
        }
        if (name === "lifecalendar") {
          const birth = detailInput("desk-life-birth", "date", layout.lifeBirth || "");
          birth.onchange = () => edit("life-birth", next => { if (birth.value) next.lifeBirth = birth.value; else delete next.lifeBirth; });
          sizing.append(detailField(t.lifeBirth, birth));
          const years = detailInput("desk-life-years", "number", String(layout.lifeYears || 80));
          years.min = "1"; years.max = "130";
          years.onchange = () => edit("life-years", next => { next.lifeYears = Math.min(130, Math.max(1, parseInt(years.value, 10) || 80)); });
          sizing.append(detailField(t.lifeYears, years));
        }
        if (widgetType(name) === "habits") {
          const key = name + "-history";
          sizing.append(select(key, t.habitHistoryRange, [["", t.habitHistoryNone],
            ...HABIT_WEEKS.map(weeks => [String(weeks), fmt(t.habitWeeksLabel, {n: weeks})])],
            String(viewOf(layout, name, "habitWeeks") || ""), value => edit(key, next => setView(next, name, "habitWeeks", Number(value)))));
        }
        if (widgetType(name) === "summary") {
          const key = name + "-view", view = viewOf(layout, name, "summaryView");
          sizing.append(select(key, t.summaryView, [["list", t.summaryList], ["rings", t.dailyRings],
            ["bars", t.dailyBars], ["numbers", t.dailyNumbers], ["projects", t.projectProgress]],
            view || "list", value => edit(key, next => setView(next, name, "summaryView", value))));
          if (view === "projects") {
            const project = viewOf(layout, name, "summaryProject");
            sizing.append(select(name + "-project", t.miniProject, miniProjectOptions(),
              project === undefined ? "" : JSON.stringify(project),
              value => edit(name + "-project", next => setView(next, name, "summaryProject", value ? JSON.parse(value) : undefined))));
          }
        }
        if (name === "tasks") {
          const key = name + "-view";
          sizing.append(select(key, t.taskView, [["list", t.calendarList], ["tree", t.taskTree]],
            layout.taskHierarchy ? "tree" : "list", value => edit(key, next => { next.taskHierarchy = value === "tree"; })));
        }
        if (widgetType(name) === "calendar") {
          const key = name + "-view";
          sizing.append(select(key, t.calendarView, [["list", t.calendarList], ["clock", t.dayClock], ["timeline", t.dayTimeline]],
            viewOf(layout, name, "calendarView") || "list", value => edit(key, next => setView(next, name, "calendarView", value))));
          if (isCopy(name) && viewOf(layout, name, "calendarView")) {
            sizing.append(select(name + "-series", t.daySeries, [["both", t.dayBoth], ["planned", t.planned], ["recorded", t.recorded]],
              viewOf(layout, name, "calendarSeries") || "both", value => edit(name + "-series", next => setView(next, name, "calendarSeries", value))));
            if (viewOf(layout, name, "calendarView") !== "clock") sizing.append(select(name + "-hours", t.dayHours,
              [["full", t.dayWhole], ["morning", t.dayMorning], ["afternoon", t.dayAfternoon], ["business", t.dayBusiness]],
              viewOf(layout, name, "calendarHours") || "full", value => edit(name + "-hours", next => setView(next, name, "calendarHours", value))));
          }
        }
        if (widgetType(name) === "deadlines") {
          const viewKey = name + "-view", rangeKey = name + "-range";
          const horizon = deadlineHorizonOf(layout, name);
          const setRange = (next, days) => {
            if (name === "deadlines") next.deadlineHorizon = days;
            else (next.deadlineCopies ??= {})[name] = days || 0;
          };
          sizing.append(select(viewKey, t.deadlineView, [["list", t.deadlineList], ["timeline", t.deadlineTimeline]],
            horizon ? "timeline" : "list", value => edit(viewKey, next => {
              setRange(next, value === "timeline" ? 14 : undefined);
            })));
          if (horizon) sizing.append(select(rangeKey, t.deadlineRange,
            DEADLINE_HORIZONS.map(days => [String(days), fmt(t.horizonDays, {n: days})]),
            String(horizon), value => edit(rangeKey, next => setRange(next, Number(value)))));
          const doneKey = name + "-done";
          sizing.append(select(doneKey, t.deadlineDone, [["", t.deadlineDoneHide], ["show", t.deadlineDoneShow]],
            layout.deadlineDone?.[name] ? "show" : "", value => edit(doneKey, next => {
              if (value) (next.deadlineDone ??= {})[name] = true;
              else if (next.deadlineDone) delete next.deadlineDone[name];
            })));
        }
        if (visualLayout && freePlacementActive()) {
          const spot = layout.free[name] || measureFreePosition(name);
          for (const [field, text, offset, max, step] of [
            ["x", t.freeLeft, 1, FREE_TRACKS, 1], ["y", t.freeTop, 0, FREE_TOP_LIMIT, FREE_STEP], ["w", t.freeWidth, 0, FREE_TRACKS - spot.x, 1]
          ]) {
            const key = name + "-free-" + field;
            const input = detailInput(key, "number", spot[field] + offset);
            input.dataset.key = key;
            input.min = String(field === "y" ? 0 : 1);
            input.max = String(max);
            input.step = String(step);
            input.onchange = () => edit(key, next => {
              const value = input.valueAsNumber;
              if (Number.isFinite(value)) next.free[name] = readFreePosition({...spot, [field]: value - offset});
            });
            sizing.append(detailField(text, input));
          }
        } else if (visualLayout && c < layout.cols.length - 1) {
          const span = select(name + "-span", t.widgetSpan, Array.from({length: layout.cols.length - c}, (_, i) => [String(i + 1), String(i + 1)]),
            String(layout.spans[name] || 1), v => edit(name + "-span", n => {
              if (v === "1") delete n.spans[name];
              else n.spans[name] = Number(v);
            }));
          span.querySelector("select").setAttribute("aria-label", widgetTitle(name) + ": " + t.widgetSpan);
          sizing.append(span);
        }
        if (visualLayout) {
          options.append(button(name + "-copy", t.copyWidget, t.copyWidget, () => addToLayout(name, c, true), !canCopy),
            button(name + "-hide", t.detachWidget, fmt(t.removeWidget, {title: widgetTitle(name)}), () => {
              selectedWidget = "";
              edit("add-widget", n => hideWidget(n, name));
            }));
          if (widgetType(name) === "clock") options.append(button("widget-clock-settings", t.editClockDisplay, t.editClockDisplay, () => {
            openSettingsPanel("clock-content");
            $("clock-open").focus();
          }));
          inspectorBody.append(sizing, options);
        } else {
          group.append(row);
        }
      });
      if (visualLayout) {
        const drop = document.createElement("span");
        drop.className = "layout-drop-target";
        drop.textContent = fmt(t.dropAtEnd, {column: columnLabel(c)});
        drop.dataset.dropColumn = String(c);
        dropWidget(drop, c);
        group.append(drop);
        palette.append(group);
      } else view.append(group);
    });
    if (visualLayout) {
      if (!selectedWidget) {
        const empty = document.createElement("p");
        empty.className = "muted";
        empty.textContent = t.selectWidget;
        inspectorBody.append(empty);
      }
      if (!freePlacementActive()) editor.append(palette);
    }
    const actions = document.createElement("div");
    actions.className = "layout-actions";
    actions.append(button("swap", t.layoutSwap, t.layoutSwap, () => edit("swap", n => { n.cols.reverse(); if (n.split !== null) n.split = 100 - n.split; n.widths?.reverse(); })),
      button("auto", t.clearSizing, t.clearSizing, () => edit("auto", n => { n.heights = {}; delete n.sizes; n.split = null; delete n.widths; })),
      button("reset", t.layoutReset, t.layoutReset, () => replaceEditorLayout(PRESETS.standard, "reset")));
    topActions.append(button("jump-save", t.saveLayout, t.saveLayout, () => {
      const field = $("layout-name");
      field.closest("details").open = true;
      field.focus();
    }), button("share", layoutCopy.share, layoutCopy.share, () => {
      const shared = writeDeskLayoutUrl();
      if (shared) layoutInUrl = true;
      const feedback = $("layout-feedback");
      feedback.hidden = false;
      feedback.textContent = shared ? layoutCopy.linked : t.layoutTooLarge;
    }));
    const profiles = document.createElement("div");
    profiles.className = "layout-actions layout-profiles";
    const name = detailInput("layout-name", "text", viewportDrafts.get("layout-name") ?? selectedLayout);
    name.maxLength = 48;
    name.dataset.key = "layout-name";
    const saveProfiles = (next, selected, key, message) => {
      if (!saveLocalJson(namedLayoutKey, next)) { feedback.hidden = false; feedback.textContent = t.layoutStoreFailed; return; }
      namedLayouts = next;
      viewportDrafts.delete("layout-name");
      selectedLayout = selected;
      renderHeaderTools();
      renderLayoutDialog(key);
      const feedback = $("layout-feedback");
      feedback.hidden = false;
      feedback.textContent = message;
    };
    profiles.append(
      select("saved", t.savedLayouts, [["", t.layoutCustom], ...namedLayouts.map(entry => [entry.name, entry.name])],
        selectedLayout, v => {
          if (v) loadNamedLayout(v, "saved");
          else {
            selectedLayout = "";
            renderLayoutDialog("saved");
          }
        }),
      detailField(t.layoutName, name),
      button("save-profile", t.saveLayout, t.saveLayout, () => {
        const label = name.value.trim();
        if (!label) { feedback.hidden = false; feedback.textContent = t.layoutNameRequired; name.focus(); return; }
        const index = namedLayouts.findIndex(entry => entry.name === label);
        if (index < 0 && namedLayouts.length >= 20) { feedback.hidden = false; feedback.textContent = t.layoutStoreFull; return; }
        const next = [...namedLayouts], entry = {name: label, layout: copyLayout({...layout, clock: clockView.getSettings()}), theme, display: displayPreference};
        if (index < 0) next.push(entry);
        else next[index] = entry;
        saveProfiles(next, label, "saved", t.layoutSaved);
      })
    );
    const file = detailInput("desk-layout-file", "file", "");
    file.accept = ".json,application/json";
    const importStatus = document.createElement("p");
    importStatus.className = "muted";
    importStatus.setAttribute("role", "status");
    let imported = null;
    const applyImport = button("apply-json", t.layoutApply, t.layoutApply, () => {
      if (!imported) return;
      const next = imported.startup ? applyDesign(imported) : imported.layout;
      if (!next) { importStatus.textContent = t.designApplyFailed; return; }
      const previousUrl = new URL(location.href);
      previousUrl.searchParams.delete("layout");
      previousUrl.searchParams.delete("preset");
      history.replaceState(history.state, "", previousUrl);
      layoutInUrl = false;
      if (imported.startup) {
        selectedLayout = "";
        viewportDrafts.clear();
        changeLayout(next, "export-design");
        Object.keys(imported.searches || {}).forEach(loadSavedSearch);
      } else replaceEditorLayout(next, "export-json");
    }, true);
    const validateImport = text => {
      let validated = null;
      try {
        if (text.length <= 2 * 1024 * 1024) {
          const data = JSON.parse(text);
          if (data?.kind === "desk-backup") validated = readBackup(data);
          else if (data?.v === 1) {
            const current = readLayout(shareableLayout(data));
            if (current) validated = {layout: current};
          } else validated = readDesign(data);
        }
      } catch (_) {}
      return validated;
    };
    let showImport = null;
    file.onchange = async () => {
      const chosen = file.files[0];
      imported = null;
      applyImport.disabled = true;
      if (!chosen) { importStatus.textContent = ""; return; }
      let validated = null;
      if (chosen.size <= 2 * 1024 * 1024) {
        try { validated = validateImport(await chosen.text()); } catch (_) {}
      }
      if (!file.isConnected || file.files[0] !== chosen) return;
      showImport(validated);
    };
    showImport = validated => {
      imported = validated;
      applyImport.disabled = !imported;
      const describe = settings => fmt(t.layoutImportReady, {
        cols: settings.cols.length, widgets: settings.cols.flat().length - settings.hidden.length
      });
      importStatus.textContent = imported ? describe(imported.layout) : t.layoutInvalidFile;
      if (imported?.startup) for (const [mode, title] of [["desktop", t.desktopDefault], ["mobile", t.mobileDefault]]) {
        const entry = imported.startup[mode];
        importStatus.append(document.createElement("br"), title + " · " +
          (entry ? entry.name + " · " + describe(entry.layout) : t.layoutLast));
      }
      if (imported?.profiles?.length) importStatus.append(document.createElement("br"),
        fmt(t.designImportProfiles, {n: imported.profiles.length}));
      if (imported?.layout.summaryProject !== undefined) importStatus.append(document.createElement("br"),
        t.miniProject + " · " + (imported.layout.summaryProject || t.noProject));
      if (imported?.privateClock) importStatus.append(document.createElement("br"), t.backupImportClock,
        document.createElement("br"), t.backupDateCards);
      if (Object.keys(imported?.searches || {}).length) importStatus.append(document.createElement("br"),
        fmt(t.backupImportSearch, {names: Object.entries(imported.searches).map(([slot, entry]) => slot + " · " + entry.title).join(", ")}));
    };
    const portability = document.createElement("div");
    portability.className = "layout-actions layout-profiles";
    portability.append(button("export-json", t.layoutExport, t.layoutExport, () => {
      const body = JSON.stringify({v: 1, ...shareableLayout(layout)}, null, 2) + "\n";
      WebItemsExport.download(new Blob([body], {type: "application/json"}), "lifetxt-desk-layout.json");
    }), button("export-design", t.exportDesign, t.exportDesign, () => {
      const body = JSON.stringify(designSnapshot(), null, 2) + "\n";
      WebItemsExport.download(new Blob([body], {type: "application/json"}), "lifetxt-desk-design.json");
    }), detailField(t.layoutImport, file), applyImport, importStatus);
    const includeClock = detailInput("desk-backup-clock", "checkbox", "on");
    const includeSearch = detailInput("desk-backup-search", "checkbox", "on");
    const clockChoice = detailField(t.backupClock, includeClock), searchChoice = detailField(t.backupSearch, includeSearch);
    clockChoice.classList.add("check");
    searchChoice.classList.add("check");
    portability.append(clockChoice, searchChoice, button("export-backup", t.backupExport, t.backupExport, () => {
      const backup = backupSnapshot(includeClock.checked, includeSearch.checked);
      const body = JSON.stringify(backup, null, 2) + "\n";
      WebItemsExport.download(new Blob([body], {type: "application/json"}), "lifetxt-desk-backup.json");
    }));
    const collection = document.createElement("details");
    collection.className = "layout-secondary";
    const summary = document.createElement("summary");
    summary.textContent = t.packTitle;
    const help = document.createElement("p");
    help.className = "muted"; help.textContent = t.packHelp;
    const packStatus = document.createElement("p");
    packStatus.className = "muted"; packStatus.setAttribute("role", "status");
    const packChoices = (entries, key) => {
      const list = document.createElement("div"), checks = [];
      entries.forEach((entry, index) => {
        const input = detailInput(key + "-" + index, "checkbox", "on");
        input.checked = true;
        const row = detailField(entry.name + " · " + fmt(t.layoutImportReady, {
          cols: entry.layout.cols.length, widgets: entry.layout.cols.flat().length - entry.layout.hidden.length
        }), input);
        row.classList.add("check"); list.append(row); checks.push(input);
      });
      const all = button(key + "-all", t.packAll, t.packAll, () => checks.forEach(input => { input.checked = true; }));
      const none = button(key + "-none", t.packNone, t.packNone, () => checks.forEach(input => { input.checked = false; }));
      return {list, all, none, selected: () => entries.filter((_, index) => checks[index].checked)};
    };
    const outgoing = packChoices(namedLayouts, "pack-out");
    const exportPack = button("pack-export", t.packExport, t.packExport, () => {
      const profiles = outgoing.selected().map(entry => ({name: entry.name,
        layout: designLayout(entry.layout), ...profileAppearance(entry)}));
      if (!profiles.length) return;
      const body = JSON.stringify({v: 1, kind: "desk-design-collection", profiles}, null, 2) + "\n";
      WebItemsExport.download(new Blob([body], {type: "application/json"}), "lifetxt-desk-design-collection.json");
    }, !namedLayouts.length);
    const packFile = detailInput("pack-file", "file", "");
    packFile.accept = ".json,application/json";
    const incomingBox = document.createElement("div");
    let incoming = null;
    const policy = document.createElement("select");
    policy.dataset.key = "pack-policy";
    for (const [value, label] of [["rename", t.packRename], ["replace", t.packReplace], ["skip", t.packSkip]]) {
      const option = document.createElement("option"); option.value = value; option.textContent = label; policy.append(option);
    }
    const savePack = button("pack-save", t.packSave, t.packSave, () => {
      if (!incoming) return;
      const selected = incoming.selected();
      if (!selected.length) return;
      const merged = mergeDesignCollection(namedLayouts, selected, policy.value);
      if (!merged || !saveLocalJson(namedLayoutKey, merged)) { packStatus.textContent = t.packFull; return; }
      namedLayouts = merged;
      renderHeaderTools();
      renderLayoutDialog();
      const feedback = $("layout-feedback");
      feedback.hidden = false; feedback.textContent = t.packSaved;
    }, true);
    packFile.onchange = async () => {
      const file = packFile.files[0];
      incoming = null; savePack.disabled = true; incomingBox.replaceChildren(); packStatus.textContent = "";
      if (!file) return;
      let profiles = null;
      try {
        if (file.size <= 2 * 1024 * 1024) profiles = readDesignCollection(JSON.parse(await file.text()));
      } catch (_) {}
      if (!packFile.isConnected || packFile.files[0] !== file) return;
      if (!profiles) { packStatus.textContent = t.packInvalid; return; }
      incoming = packChoices(profiles, "pack-in");
      incomingBox.append(incoming.all, incoming.none, incoming.list);
      savePack.disabled = false;
    };
    collection.append(summary, help);
    if (!namedLayouts.length) {
      const empty = document.createElement("p"); empty.textContent = t.packEmpty; collection.append(empty);
    }
    collection.append(outgoing.all, outgoing.none, outgoing.list, exportPack,
      detailField(t.packImport, packFile), incomingBox, detailField(t.packConflict, policy), savePack, packStatus);
    portability.append(collection);
    const transfer = document.createElement("div");
    transfer.className = "layout-actions layout-transfer";
    const pasted = document.createElement("textarea");
    pasted.dataset.key = "design-paste";
    pasted.rows = 3;
    pasted.spellcheck = false;
    const transferStatus = document.createElement("p");
    transferStatus.className = "muted";
    transferStatus.setAttribute("role", "status");
    transfer.append(
      button("copy-design", t.copyDesign, t.copyDesign, async () => {
        const body = JSON.stringify(designSnapshot(), null, 2) + "\n";
        try {
          await navigator.clipboard.writeText(body);
          transferStatus.textContent = t.designCopied;
        } catch (_) {
          pasted.value = body;
          pasted.select();
          transferStatus.textContent = t.designCopyFallback;
        }
      }),
      detailField(t.designPaste, pasted),
      button("read-pasted", t.designPasteRead, t.designPasteRead, () => {
        const text = pasted.value.trim();
        if (!text) { transferStatus.textContent = t.designPasteEmpty; return; }
        const validated = validateImport(text);
        showImport(validated);
        transferStatus.textContent = validated ? t.designPasteReady : t.layoutInvalidFile;
      }),
      transferStatus);
    const defaults = localJson("desk-startup-layouts", {});
    for (const [mode, label] of [["desktop", t.desktopDefault], ["mobile", t.mobileDefault]]) {
      portability.append(select("startup-" + mode, label,
        [["", t.layoutLast], ...namedLayouts.map(entry => [entry.name, entry.name])],
        namedLayouts.some(entry => entry.name === defaults?.[mode]) ? defaults[mode] : "",
        value => saveLocalJson("desk-startup-layouts", {...localJson("desk-startup-layouts", {}), [mode]: value})));
    }
    const removeProfile = button("remove-profile", t.removeLayout, t.removeLayout, () => {
      if (window.confirm(fmt(t.removeSavedConfirm, {name: selectedLayout}))) {
        saveProfiles(namedLayouts.filter(entry => entry.name !== selectedLayout), "", "saved", t.layoutRemoved);
      }
    }, !selectedLayout);
    removeProfile.classList.add("layout-remove-profile");
    const profileHint = document.createElement("p");
    profileHint.className = "muted";
    profileHint.textContent = t.clockInProfile;
    const feedback = document.createElement("p");
    feedback.className = "muted";
    feedback.id = "layout-feedback";
    feedback.setAttribute("role", "status");
    feedback.hidden = true;
    nodes.push(feedback, sections("setup", t.layoutOptions, setup),
      sections("profiles", t.layoutProfiles, transfer, actions, profiles, removeProfile, profileHint, portability));
    box.replaceChildren(...nodes);
    for (const field of box.querySelectorAll("input[data-key]")) {
      const key = field.dataset.key;
      if (!viewportDrafts.has(key)) continue;
      const value = viewportDrafts.get(key);
      if (field.value !== value) {
        field.value = value;
        field.dataset.restoredDraft = "";
      }
    }
    live?.observe();
    if (live) live.scroller.scrollTop = previewScroll;
    box.scrollTop = keep;
    if (!focus) return;
    // A button that became disabled hands focus to its block's checkbox.
    const find = key => box.querySelector('[data-key="' + key + '"]');
    const target = find(focus);
    const next = target && !target.disabled ? target : find(selectedWidget);
    const section = next?.closest("details.layout-secondary");
    if (section) section.open = true;
    next?.focus({preventScroll: true});
  }
  function initLayout() {
    const folded = localJson("desk-folded-widgets", {});
    for (const mode of ["desktop", "mobile"]) {
      if (Array.isArray(folded?.[mode])) foldedWidgets[mode] = new Set(folded[mode].filter(name => typeof name === "string"));
    }
    const wanted = params.get("preset");
    const shared = layoutUrl.read(params, DESK_LAYOUT_URL_LIMIT);
    const linked = shared ? readLayout(shareableLayout(shared)) : null;
    const saved = localJson("desk-layout", null);
    namedLayouts = storedLayouts();
    const defaultName = localJson("desk-startup-layouts", {})?.[deskMode()];
    const deviceLayout = namedLayouts.find(entry => entry.name === defaultName);
    const presetLayout = urlWidgetLayout(params) || (Object.hasOwn(PRESETS, wanted || "") ? copyLayout(PRESETS[wanted]) : null);
    layoutInUrl = Boolean(linked || presetLayout);
    layout = linked || presetLayout || (deviceLayout && copyLayout(deviceLayout.layout)) || readLayout(saved) || layout;
    if (!linked && !presetLayout && deviceLayout) applyProfileAppearance(deviceLayout);
    if (layout.clock) clockView.applySettings(layout.clock);
    selectedLayout = namedLayouts.find(entry => JSON.stringify(entry.layout) === JSON.stringify(layout))?.name || "";
    initColumnSplitter();
    applyLayout();
    const dialog = $("layout-dialog");
    const openSettings = panel => {
      dialog.returnValue = "";
      dialog.showModal();
      openSettingsPanel(panel);
      $("layout-close").focus();
    };
    $("layout-open").onclick = () => openSettings("layout-content");
    const widgetsShortcut = $("desk-jump-widgets");
    widgetsShortcut.onclick = () => {
      openSettings("desk-widgets-content");
      dialog.addEventListener("close", () => {
        if (dialog.returnValue === "widget-jump") return;
        const target = deskMode() === "desktop" ? $("layout-open") : widgetsShortcut;
        target.focus({preventScroll: true});
      }, {once: true});
    };
    widgetsShortcut.disabled = false;
    $("layout-close").onclick = () => $("layout-dialog").close();
    const editor = $("layout-content");
    editor.addEventListener("focusin", event => {
      if (!restoringEditor) viewportFocus = event.target.dataset.key || null;
    });
    editor.addEventListener("input", event => {
      const input = event.target, key = input.dataset.key;
      if (key && input.matches('input[type="number"], input[type="text"], input[type="range"]')) {
        viewportDrafts.set(key, input.value);
      }
    });
    editor.addEventListener("focusout", event => {
      const field = event.target;
      if (!restoringEditor && field.isConnected && field.hasAttribute("data-restored-draft") &&
          viewportDrafts.has(field.dataset.key) && field.onchange) {
        field.removeAttribute("data-restored-draft");
        field.dispatchEvent(new Event("change", {bubbles: true}));
      }
    });
    const widgetFilter = $("desk-widget-filter");
    widgetFilter.addEventListener("input", filterWidgetList);
    dialog.addEventListener("close", () => {
      widgetFilter.value = "";
      viewportDrafts.clear();
      viewportFocus = null;
      clearLayoutPreview();
    });
    for (const button of document.querySelectorAll("[data-settings]")) {
      button.onclick = () => openSettingsPanel(button.dataset.settings);
    }
  }
  function clearLayoutPreview() {
    previewFlow?.disconnect();
    previewFlow = null;
  }
  function openSettingsPanel(id) {
    if (id !== "layout-content") clearLayoutPreview();
    for (const button of document.querySelectorAll("[data-settings]")) {
      const active = button.dataset.settings === id;
      button.setAttribute("aria-pressed", String(active));
      $(button.dataset.settings).hidden = !active;
    }
    const render = {"layout-content": renderLayoutDialog, "clock-content": clockView.renderSettings,
      "desk-appearance-content": renderAppearanceSettings, "desk-alert-content": renderAlertSettings,
      "desk-widgets-content": renderFoldSettings};
    render[id]();
  }
  const THEMES = ["auto", "dark", "light"];
  let theme = "auto";
  function applyTheme(value) {
    theme = THEMES.includes(value) ? value : "auto";
    if (theme === "auto") document.documentElement.removeAttribute("data-theme");
    else document.documentElement.setAttribute("data-theme", theme);
  }
  function initTheme() {
    try { applyTheme(localStorage.getItem("desk-theme")); } catch (_) { applyTheme("auto"); }
  }
  function renderFoldSettings() {
    const mode = $("desk-widgets-mode"), box = $("desk-widget-list");
    if (!mode.childElementCount) mode.append(...displayModeControls("desk-widgets-display-mode"));
    const names = layout.cols.flat().filter(name => !layout.hidden.includes(name) && blockAvailable(name));
    const list = document.createElement("fieldset"), heading = document.createElement("legend");
    list.className = "desk-fold-settings";
    heading.textContent = t.foldedWidgets;
    list.append(heading);
    for (const name of names) {
      const input = document.createElement("input");
      input.type = "checkbox";
      input.checked = hasPersistentFold(name);
      input.disabled = layout.alwaysFold?.[name] === true;
      input.onchange = () => setWidgetFolded(name, input.checked);
      const title = widgetTitle(name), label = document.createElement("label");
      if (input.disabled) label.title = t.alwaysFold;
      label.append(input, title);
      const go = workspaceButton(t.moveToWidget, () => {
        $("layout-dialog").close("widget-jump");
        jumpToDeskWidget(name);
      });
      go.setAttribute("aria-label", fmt(t.goToWidget, {title}));
      const row = document.createElement("div");
      row.className = "desk-widget-setting";
      row.append(label, go);
      list.append(row);
    }
    box.replaceChildren(list);
    filterWidgetList();
  }
  function filterWidgetList() {
    const box = $("desk-widget-list");
    const query = normalizeWidgetQuery($("desk-widget-filter").value);
    const rows = box.querySelectorAll(".desk-widget-setting");
    let hasMatch = false;
    for (const row of rows) {
      const title = normalizeWidgetQuery(row.querySelector("label").textContent);
      row.hidden = !title.includes(query);
      hasMatch ||= !row.hidden;
    }
    box.hidden = !hasMatch;
    const status = $("desk-widget-filter-status");
    const message = hasMatch ? "" : rows.length ? t.noMatchingWidgets : t.noVisibleWidgets;
    if (status.textContent !== message) status.textContent = message;
  }
  function displayModeControls(id) {
    const mode = document.createElement("select");
    mode.id = id;
    mode.dataset.deskModeSelect = "";
    mode.append(new Option(t.modeAuto, "auto"), new Option(t.modeDesktop, "desktop"), new Option(t.modeMobile, "mobile"));
    mode.value = displayPreference;
    mode.onchange = () => {
      if (!deskDisplayModes.includes(mode.value)) return;
      displayPreference = mode.value;
      expandedToFit.clear();
      saveLocalJson("desk-display-mode", displayPreference);
      applyLayout();
    };
    const current = document.createElement("p");
    current.dataset.deskDisplayCurrent = "";
    current.className = "muted";
    current.textContent = fmt(t.currentDisplayMode, {mode: deskMode() === "mobile" ? t.modeMobile : t.modeDesktop});
    return [detailField(t.displayMode, mode), current];
  }
  function renderAppearanceSettings() {
    const select = document.createElement("select");
    select.id = "desk-theme-setting";
    select.append(new Option(t.automatic, "auto"), new Option(t.dark, "dark"), new Option(t.light, "light"));
    select.value = theme;
    select.onchange = () => {
      applyTheme(select.value);
      try { storeDeskPreference("desk-theme", theme); } catch (_) {}
    };
    const note = document.createElement("p");
    note.className = "muted";
    note.textContent = t.settingsLocal;
    $("desk-theme-content").replaceChildren(...displayModeControls("desk-display-mode"), detailField(t.appearance, select), note);
  }
  function jumpToDeskWidget(name) {
    const widget = $(name + "-zone");
    if (!widget || widget.hidden) return;
    if (layout.alwaysFold?.[name]) {
      widget.scrollIntoView({block: "start", inline: "nearest"});
      widget.querySelector(".desk-folded-widget")?.focus({preventScroll: true});
      showExpandedWidget(name);
      return;
    }
    if (isWidgetFolded(name)) setWidgetFolded(name, false);
    widget.tabIndex = -1;
    widget.scrollIntoView({block: "start", inline: "nearest"});
    widget.focus({preventScroll: true});
  }
  $("desk-jump").addEventListener("click", event => {
    const link = event.target.closest("a");
    if (!link || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    jumpToDeskWidget(link.hash.slice(1, -5));
  });
  function initDeskMore() {
    const button = $("desk-more"), controls = $("desk-more-controls");
    const close = () => button.setAttribute("aria-expanded", "false");
    button.onclick = () => button.setAttribute("aria-expanded", String(button.getAttribute("aria-expanded") !== "true"));
    controls.addEventListener("keydown", event => {
      if (event.key !== "Escape") return;
      close();
      button.focus();
    });
    document.addEventListener("click", event => {
      if (!event.target.closest("#desk-more, #desk-more-controls")) close();
    });
  }
  function initFullscreen() {
    const b = $("fullscreen-toggle"), root = document.documentElement;
    if (!document.fullscreenEnabled || !root.requestFullscreen) return;
    const sync = () => {
      const on = Boolean(document.fullscreenElement);
      b.textContent = on ? t.fullscreenOff : t.fullscreenOn;
      b.setAttribute("aria-pressed", String(on));
    };
    b.onclick = () => (document.fullscreenElement ? document.exitFullscreen() : root.requestFullscreen()).catch(() => say(t.fullscreenFailed));
    document.addEventListener("fullscreenchange", sync);
    sync();
    b.hidden = false;
  }
  async function boot() {
    const preference = localJson("desk-display-mode", "auto");
    if (deskDisplayModes.includes(preference)) displayPreference = preference;
    document.body.dataset.deskMode = deskMode();
    translate();
    restoreShareView();
    say(t.loading);
    const started = performance.now();
    const [config, health] = await Promise.all([api("/api/config"), api("/api/health")]);
    today = config.today; configureStatus(config); acceptClock(config, started);
    writable = !health.read_only && (health.can_write ?? Boolean(health.writable_path));
    writePath = health.writable_path || "";
    $("capture-text").disabled = !writable; $("capture-form").querySelector("[type=submit]").disabled = !writable;
    initCaptureDialog();
    window.addEventListener("lifetxt-desktop-save-failed", () => say(
      lang === "ja" ? "端末に Desk の設定を保存できませんでした。" : "Could not save Desk preferences on this device.", true
    ));
    $("detail-close").onclick = () => $("detail-dialog").close();
    initDeskViewport();
    $("capture-form").onsubmit = async event => {
      const saved = await capture(event);
      if (saved && $("capture-dialog").open) $("capture-dialog").close();
    };
    const captureInput = $("capture-text");
    captureInput.oninput = livePreview;
    captureInput.addEventListener("compositionstart", () => {
      captureComposing = true;
      resetPreview();
    });
    captureInput.addEventListener("compositionend", () => {
      captureComposing = false;
      livePreview();
    });
    captureInput.onkeydown = event => {
      // WebKit can end composition just before dispatching the confirming Enter.
      if (event.key !== "Enter") return;
      if (!event.isComposing && event.keyCode === 229) { event.preventDefault(); return; }
      if (!event.isComposing && !event.shiftKey) {
        event.preventDefault();
        $("capture-form").requestSubmit();
      }
    };
    $("capture-syntax").onchange = livePreview;
    initTheme();
    initFullscreen();
    initDeskMore();
    initWidgets();
    initPostItemButton(document.querySelector("[data-post-item]"));
    renderQuickActions();
    initRecordWidgets();
    initAlerts();
    await initScope();
    clockView = DeskClock.create({lang, field: detailField,
      nextEvent: now => loaded ? events.find(e => e.time && e.time > now) : null,
      onChange: settings => {
        editorUndo = null;
        if (!layoutInUrl) {
          layout.clock = settings;
          saveLayout();
        }
      }});
    initLayout();
    initWorkspace();
    $("status-card").onclick = showStatusDialog;
    $("mode-day").onclick = () => { selectDeskDate(today); setMode("day"); };
    $("mode-week").onclick = () => setMode("week");
    $("mode-month").onclick = () => setMode("month");
    renderTimeline(); note("tasks", t.loading); $("status-state").textContent = t.loading;
    const missingScope = $("feedback").textContent === t.scopeMissing;
    tick();
    if (await load() || !writable) say(!writable ? t.readonly : missingScope ? t.scopeMissing : "", missingScope);
    initRefresh();
    syncTimers();
    document.addEventListener("visibilitychange", () => {
      if (refreshMs && document.visibilityState === "visible") refreshDesk();
      syncTimers();
    });
  }
  boot().catch(e => {
    say(t.error + e.message, true);
    if (!loaded) { note("timeline", t.loadFailed); note("tasks", t.loadFailed); $("next-title").textContent = $("status-state").textContent = t.loadFailed; }
  });
});
