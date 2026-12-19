"use strict";

const byId = id => document.getElementById(id);
const invoke = action => window.__TAURI_INTERNALS__.invoke("desktop_settings_action", {action});
let profiles = {};
let busy = false;

let japanese = false;
const labels = [...document.querySelectorAll("[data-ja]")].map(node => [node, node.textContent]);
const messages = {
  "Saved.": "保存しました。",
  "Checking for updates…": "更新を確認しています…",
  "New connection": "新規接続",
  "Local workspace": "ローカルワークスペース",
  "Window settings reset.": "ウィンドウ設定を初期化しました。",
  "Launch at login enabled.": "ログイン時の起動を有効にしました。",
  "Launch at login disabled.": "ログイン時の起動を無効にしました。",
  "Choose two distinct valid times.": "開始時刻と終了時刻に別の時刻を選んでください。",
  "Test notification sent.": "テスト通知を送信しました。",
  "Checking the notification API…": "通知 API に接続しています…",
  "The notification API is reachable.": "通知 API に接続できました。",
  "Notifications are disabled in the server settings.": "サーバー側で Web 通知が無効です。",
  "The local notification source is not available.": "内蔵サーバーの通知 API を利用できません。",
  "The server did not return a lifetxt notification list.": "サーバーから lifetxt の通知一覧を取得できませんでした。",
  "Server removed.": "接続先を削除しました。",
  "Opened the selected server.": "選択したサーバーを開きました。",
  "Opened the server again.": "サーバーに再接続しました。",
  "Opened the local workspace.": "ローカルワークスペースを開きました。",
  "The server responded to a lifetxt health check.": "サーバーの応答を確認しました。",
  "Opened the official release page.": "公式リリースページを開きました。",
};
const translated = value => japanese && Object.hasOwn(messages, value) ? messages[value] : value;

function renderLanguage(data) {
  japanese = data.japanese;
  document.documentElement.lang = japanese ? "ja" : "en";
  document.title = japanese ? "lifetxt デスクトップ設定" : "lifetxt Desktop Settings";
  byId("language").value = data.language;
  updateTransportWarning();
  for (const [node, english] of labels) node.textContent = japanese ? node.dataset.ja : english;
  byId("profiles").options[0].textContent = translated("New connection");
  byId("startup-profile").options[0].textContent = translated("Local workspace");
  if (!byId("active-connection").dataset.remote) {
    byId("active-connection").textContent = translated("Local workspace");
  }
}

function status(id, text, error = false) {
  const node = byId(id);
  node.textContent = translated(text);
  node.classList.toggle("error", error);
}

async function perform(button, statusId, action, onSuccess, message = "Saved.") {
  if (busy) return;
  busy = true;
  button.disabled = true;
  const pending = {
    check_for_updates: "Checking for updates…",
    check_alert_source: "Checking the notification API…",
  };
  status(statusId, pending[action.type] || "");
  try {
    const result = await invoke(action);
    onSuccess?.(result);
    status(statusId, typeof message === "function" ? message(result) : message);
  } catch (error) {
    const detail = translated(String(error));
    status(statusId, japanese ? "操作に失敗しました。詳細 " + detail : detail, true);
  } finally {
    button.disabled = false;
    busy = false;
    syncProfileButtons();
  }
}

function timeText(minute) {
  return [Math.floor(minute / 60), minute % 60].map(value => String(value).padStart(2, "0")).join(":");
}

function minute(time) {
  if (!/^\d{2}:\d{2}$/.test(time)) return null;
  const [hour, minute] = time.split(":").map(Number);
  return hour * 60 + minute;
}

function renderWindow(data) {
  byId("startup-page").value = data.startup_page;
  byId("always-on-top").checked = data.always_on_top;
  byId("keep-in-tray").checked = data.options.keep_in_tray;
  renderTrayAvailability(data);
  byId("login-launch").checked = data.login_launch === true;
  byId("login-launch").disabled = data.login_launch === null;
}

function renderTrayAvailability(data) {
  byId("keep-in-tray").disabled = !data.tray_available;
  byId("tray-unavailable").hidden = data.tray_available;
}

function renderAlerts(data) {
  byId("alerts-enabled").checked = data.alerts_enabled;
  byId("alert-sound").checked = data.options.alert_sound;
  const range = data.options.quiet_hours;
  byId("quiet-hours").checked = Boolean(range);
  byId("quiet-range").hidden = !range;
  if (range) {
    byId("quiet-start").value = timeText(range.start);
    byId("quiet-end").value = timeText(range.end);
  }
}

function syncProfileButtons() {
  const hasProfile = Boolean(byId("profiles").value);
  for (const id of ["connect", "check-server", "delete-server"]) byId(id).disabled = !hasProfile;
  byId("reconnect").disabled = !byId("active-connection").dataset.remote;
}

function updateTransportWarning() {
  let http = false;
  try {
    const url = new URL(byId("profile-url").value);
    http = url.protocol === "http:";
  } catch {}
  byId("http-warning").hidden = !http;
}

byId("profile-url").addEventListener("input", updateTransportWarning);

function selectProfile(name) {
  byId("profiles").value = name;
  byId("profile-name").value = name;
  byId("profile-url").value = Object.hasOwn(profiles, name) ? profiles[name] : "";
  updateTransportWarning();
  syncProfileButtons();
}

function renderConnections(data, selected = "") {
  profiles = data.profiles.entries;
  const serverList = byId("profiles");
  const startupList = byId("startup-profile");
  serverList.replaceChildren(new Option(translated("New connection"), ""));
  startupList.replaceChildren(new Option(translated("Local workspace"), ""));
  for (const name of Object.keys(profiles)) {
    serverList.add(new Option(name, name));
    startupList.add(new Option(name, name));
  }
  startupList.value = data.profiles.startup || "";
  const current = byId("active-connection");
  current.dataset.remote = data.active_remote || "";
  current.textContent = data.active_remote || translated("Local workspace");
  selectProfile(Object.hasOwn(profiles, selected) ? selected : "");
}

function onClick(id, state, action, onSuccess, message) {
  const button = byId(id);
  button.addEventListener("click", () => perform(button, state, action(), onSuccess, message));
}

byId("window-form").addEventListener("submit", event => {
  event.preventDefault();
  perform(event.submitter, "window-status", {
    type: "set_window", startup_page: byId("startup-page").value,
    always_on_top: byId("always-on-top").checked,
    keep_in_tray: byId("keep-in-tray").disabled ? null : byId("keep-in-tray").checked,
  }, renderWindow);
});
onClick("check-tray", "window-status", () => ({type: "read"}), renderTrayAvailability,
  data => data.tray_available
    ? (japanese ? "通知領域を利用できます。" : "The system tray is available.")
    : (japanese ? "通知領域を利用できません。" : "The system tray is unavailable."));
onClick("reset-window", "window-status", () => ({type: "reset_window"}), renderWindow, "Window settings reset.");
byId("login-launch").addEventListener("change", event => {
  const checkbox = event.currentTarget;
  perform(checkbox, "window-status", {type: "set_login_launch", enabled: checkbox.checked}, renderWindow,
    data => data.login_launch ? "Launch at login enabled." : "Launch at login disabled.");
});

byId("quiet-hours").addEventListener("change", event => {
  byId("quiet-range").hidden = !event.currentTarget.checked;
});
byId("alerts-form").addEventListener("submit", event => {
  event.preventDefault();
  const start = minute(byId("quiet-start").value), end = minute(byId("quiet-end").value);
  const quiet = byId("quiet-hours").checked;
  if (quiet && (start === null || end === null || start === end)) {
    status("alerts-status", "Choose two distinct valid times.", true);
    return;
  }
  perform(event.submitter, "alerts-status", {
    type: "set_alerts", enabled: byId("alerts-enabled").checked,
    sound: byId("alert-sound").checked, quiet_hours: quiet ? {start, end} : null,
  }, renderAlerts);
});
onClick("test-alert", "alerts-status", () => ({type: "test_alert"}), null, "Test notification sent.");
onClick("check-alert-source", "alerts-status", () => ({type: "check_alert_source"}), null,
  result => result.available
    ? "The notification API is reachable."
    : "Notifications are disabled in the server settings.");
onClick("open-notifications", "alerts-status", () => ({type: "open_notifications"}), null, "");

byId("profiles").addEventListener("change", event => selectProfile(event.currentTarget.value));
byId("profile-form").addEventListener("submit", event => {
  event.preventDefault();
  const name = byId("profile-name").value.trim();
  perform(event.submitter, "connection-status", {
    type: "save_profile", previous: byId("profiles").value || null,
    name, address: byId("profile-url").value,
  }, data => renderConnections(data, name));
});
onClick("delete-server", "connection-status", () => ({type: "delete_profile", name: byId("profiles").value}), renderConnections, "Server removed.");
onClick("connect", "connection-status", () => ({type: "connect", name: byId("profiles").value}), data => renderConnections(data, byId("profiles").value), "Opened the selected server.");
onClick("reconnect", "connection-status", () => ({type: "reconnect"}), data => renderConnections(data, byId("profiles").value), "Opened the server again.");
onClick("use-local", "connection-status", () => ({type: "use_local"}), renderConnections, "Opened the local workspace.");
onClick("check-server", "connection-status", () => ({type: "check_connection", name: byId("profiles").value}), null, "The server responded to a lifetxt health check.");
onClick("save-startup-profile", "connection-status", () => ({type: "set_startup_profile", name: byId("startup-profile").value || null}), data => renderConnections(data, byId("profiles").value));
onClick("check-updates", "update-status", () => ({type: "check_for_updates"}), null,
  result => result.available
    ? (japanese
      ? result.latest + " が利用できます。端末向けの " + result.installer + " を選んでください。"
      : result.latest + " is available. Choose the " + result.installer + " installer for this device.")
    : (japanese ? "最新版です。最新リリース " + result.latest : "Up to date. Latest release: " + result.latest));
onClick("open-releases", "update-status", () => ({type: "open_releases"}), null, "Opened the official release page.");

byId("language").addEventListener("change", event => {
  const select = event.currentTarget;
  perform(select, "language-status", {type: "set_language", language: select.value}, renderLanguage);
});

let focusNotifications = false;
window.addEventListener("lifetxt:focus-notifications", () => {
  focusNotifications = true;
  if (!byId("settings").hidden) byId("alerts-enabled").focus();
});

invoke({type: "read"}).then(data => {
  renderLanguage(data);
  byId("version").textContent = data.version;
  renderWindow(data);
  renderAlerts(data);
  renderConnections(data);
  byId("settings").hidden = false;
  if (focusNotifications) byId("alerts-enabled").focus();
}).catch(error => {
  byId("startup-error").textContent = String(error);
  byId("startup-error").hidden = false;
});
