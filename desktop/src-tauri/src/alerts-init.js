(() => {
  // Tauri runs this before the served page's scripts. Only the spawned
  // companion's exact origin gets the bridge (and the matching Rust ACL).
  if (window.top === window && location.origin === "__LIFETXT_ORIGIN__") {
    const invoke = (command, args) => window.__TAURI_INTERNALS__.invoke(command, args);
    let enabled = false;
    let failed = false;
    const ready = invoke("desktop_alerts_enabled").then(value => { enabled = value; });
    // Web UI awaits ready before refreshing. Attach a handler immediately so
    // older companion runtimes can load without an unhandled rejection.
    void ready.catch(() => { failed = true; });
    window.lifetxtDesktopAlerts = {
      ready,
      get failed() { return failed; },
      get enabled() { return enabled; },
      async setEnabled(value) {
        await ready;
        await invoke("set_desktop_alerts_enabled", {enabled: value});
        enabled = value;
      },
      async send(test, manual, japanese) {
        return this.sendOccurrence(test, manual, japanese, null);
      },
      async sendOccurrence(test, manual, japanese, occurrence) {
        await ready;
        return invoke("send_desktop_alert", {test, manual, japanese, occurrence});
      },
    };
  }
})();

(() => {
  if (window.top !== window || location.origin !== "__LIFETXT_ORIGIN__" || location.pathname !== "/desk") return;
  const keys = new Set([
    "desk-layout", "desk-theme", "desk-display-mode", "desk-named-layouts",
    "desk-startup-layouts", "desk-folded-widgets", "desk-layout-editor",
    "desk-preview-guides", "desk-refresh-interval",
  ]);
  const invoke = (command, args) => window.__TAURI_INTERNALS__.invoke(command, args);
  const pending = new Map();
  let active = false, scheduled = false;
  let saves = Promise.resolve();
  const ready = invoke("load_desktop_desk_design").then(values => {
    if (!values) return;
    for (const key of keys) {
      if (Object.hasOwn(values, key)) localStorage.setItem(key, values[key]);
      else localStorage.removeItem(key);
    }
    active = true;
  }).catch(error => console.warn("Could not restore desktop Desk preferences", error));
  window.lifetxtDesktopDesk = {
    ready,
    changed(key, value) {
      if (!active || !keys.has(key)) return;
      pending.set(key, value);
      if (scheduled) return;
      scheduled = true;
      queueMicrotask(() => {
        scheduled = false;
        const changes = Object.fromEntries(pending);
        pending.clear();
        saves = saves.then(() => invoke("save_desktop_desk_design", {changes})).catch(error => {
          console.warn("Could not save desktop Desk preferences", error);
          window.dispatchEvent(new Event("lifetxt-desktop-save-failed"));
        });
      });
    },
  };
})();
