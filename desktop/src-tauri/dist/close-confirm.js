"use strict";
const invoke = action => window.__TAURI_INTERNALS__.invoke("desktop_window_action", { action });
const byId = id => document.getElementById(id);
let busy = false;
async function refresh() {
  try {
    const state = await invoke("read");
    document.documentElement.lang = state.japanese ? "ja" : "en";
    byId("heading").textContent = state.japanese ? "lifetxt を閉じる" : "Close lifetxt";
    byId("description").textContent = state.japanese ? "終了方法を選んでください。" : "Choose how to close the app.";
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
