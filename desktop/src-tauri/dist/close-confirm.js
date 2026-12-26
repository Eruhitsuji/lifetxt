"use strict";
const invoke = action => window.__TAURI_INTERNALS__.invoke("desktop_window_action", { action });
const byId = id => document.getElementById(id);
let busy = false;
async function refresh() {
  byId("error").textContent = "";
  try {
    const state = await invoke("read");
    document.documentElement.lang = state.japanese ? "ja" : "en";
    document.title = state.japanese ? "lifetxt を閉じる" : "Close lifetxt";
    byId("eyebrow").textContent = "lifetxt Desktop";
    byId("heading").textContent = state.japanese ? "lifetxt を閉じる" : "Close lifetxt";
    byId("description").textContent = state.tray
      ? (state.japanese
        ? "トレイに常駐するか、完全に終了するか、閉じる操作をキャンセルできます。"
        : "Keep lifetxt available from the tray, quit completely, or cancel.")
      : (state.japanese
        ? (state.window_close
          ? (state.tray_enabled
            ? "完全終了するか、キャンセルしてください。通知領域が利用可能か確認してください。"
            : "完全終了するか、キャンセルしてください。トレイ常駐は設定で有効にできます。")
          : "lifetxt を完全に終了するか、キャンセルしてください。")
        : (state.window_close
          ? (state.tray_enabled
            ? (state.tray_available
              ? "Quit lifetxt completely, or cancel."
              : "Quit lifetxt completely, or cancel. The system tray is currently unavailable.")
            : "Quit lifetxt completely, or cancel. Enable tray mode in Desktop Settings to keep it running.")
          : "Quit lifetxt completely, or cancel."));
    byId("hide").textContent = state.japanese ? "トレイに常駐" : "Keep in tray";
    byId("quit").textContent = state.japanese ? "完全終了" : "Quit completely";
    byId("cancel").textContent = state.japanese ? "キャンセル" : "Cancel";
    byId("hide").hidden = !state.tray;
  } catch (error) { byId("error").textContent = String(error); }
}
for (const action of ["hide", "quit", "cancel"]) {
  byId(action).addEventListener("click", async () => {
    if (busy) return;
    busy = true;
    try { await invoke(action); }
    catch (error) { byId("error").textContent = String(error); }
    finally { busy = false; }
  });
}
window.addEventListener("lifetxt:close-refresh", refresh);
refresh();
