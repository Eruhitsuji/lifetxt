"""Self-contained, low-overhead browser client for the display snapshot API."""

DISPLAY_PAGE = r"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><title>life.txt Display</title>
<style>
:root{font-family:system-ui,sans-serif;color:#111;background:#fff;font-size:clamp(18px,3vw,30px)}
*{box-sizing:border-box}body{margin:0;padding:1rem;max-width:68rem;margin-inline:auto}
header{display:flex;align-items:baseline;justify-content:space-between;gap:1rem;border-bottom:2px solid;padding-bottom:.4rem}
h1{font-size:1rem;margin:0}time{font-size:2rem;font-variant-numeric:tabular-nums}
main{display:grid;gap:1rem;margin-top:1rem}section{border-bottom:1px solid #555;padding-bottom:.7rem}
h2{font-size:.8rem;margin:0 0 .35rem;text-transform:uppercase;letter-spacing:.04em}
p,ul{margin:.2rem 0}ul{padding-left:1.3rem}li{padding:.12rem 0}
.muted{font-size:.65rem}.error{border:2px solid;padding:.5rem;margin-top:.7rem}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto}}
</style></head><body>
<header><h1 id="page-title">life.txt Display</h1><time id="clock" aria-label="Current time">--:--</time></header>
<p id="date" class="muted"></p><p id="message" class="muted" role="status" aria-live="polite">Loading…</p>
<main>
<section><h2 id="event-heading">Next event</h2><p id="event">—</p></section>
<section><h2 id="status-heading">Current status</h2><ul id="statuses"><li>—</li></ul></section>
<section><h2 id="tasks-heading">Next actions</h2><ul id="tasks"><li>—</li></ul></section>
</main>
<script>
(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const params = new URLSearchParams(location.search);
  const ja = document.documentElement.lang === "ja";
  const labels = ja ? {
    title: "lifetxt 表示", time: "現在時刻", event: "次の予定", status: "現在の状態",
    tasks: "次のアクション", loading: "読み込み中…", updated: "更新: ",
    failed: "更新できません。最後に表示した内容を維持しています。",
    noEvent: "今後の予定はありません", noStatus: "状態は設定されていません", noTasks: "次のアクションはありません"
  } : {
    title: "life.txt Display", time: "Current time", event: "Next event", status: "Current status",
    tasks: "Next actions", loading: "Loading…", updated: "Updated ",
    failed: "Could not refresh. Keeping the last available display.",
    noEvent: "No upcoming event", noStatus: "No active status", noTasks: "No next actions"
  };
  document.title = labels.title;
  $("page-title").textContent = labels.title;
  $("clock").setAttribute("aria-label", labels.time);
  $("event-heading").textContent = labels.event;
  $("status-heading").textContent = labels.status;
  $("tasks-heading").textContent = labels.tasks;
  $("message").textContent = labels.loading;
  const scope = new URLSearchParams();
  for (const key of ["area", "saved_view"]) {
    const value = params.get(key);
    if (value) scope.set(key, value);
  }
  let timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  let lastRevision = "";
  function clock() {
    const now = new Date();
    try {
      $("clock").textContent = new Intl.DateTimeFormat(undefined, {
        hour: "2-digit", minute: "2-digit", timeZone: timezone
      }).format(now);
      $("date").textContent = new Intl.DateTimeFormat(undefined, {
        weekday: "long", year: "numeric", month: "short", day: "numeric", timeZone: timezone
      }).format(now);
    } catch (_) {
      $("clock").textContent = now.toLocaleTimeString([], {hour: "2-digit", minute: "2-digit"});
    }
  }
  function rowText(row) {
    const bits = [row.title, row.due].filter(Boolean);
    return bits.join(" · ");
  }
  function list(target, rows, empty) {
    target.replaceChildren();
    const values = rows.length ? rows : [{title: empty}];
    for (const row of values) {
      const li = document.createElement("li");
      li.textContent = rowText(row);
      target.append(li);
    }
  }
  async function refresh() {
    try {
      const suffix = scope.size ? "?" + scope.toString() : "";
      const response = await fetch("/api/display/v1/snapshot" + suffix, {
        cache: "no-store", credentials: "same-origin", headers: {Accept: "application/json"}
      });
      if (!response.ok) throw new Error("HTTP " + response.status);
      const data = await response.json();
      timezone = data.timezone || timezone;
      if (data.revision !== lastRevision) {
        $("event").textContent = data.next_event
          ? [data.next_event.when, data.next_event.title].filter(Boolean).join(" · ") : labels.noEvent;
        list($("statuses"), data.statuses.map(s => ({title: s.person + ": " + s.state})), labels.noStatus);
        list($("tasks"), data.tasks, labels.noTasks);
        lastRevision = data.revision;
      }
      $("message").textContent = labels.updated + new Date(data.evaluated_at).toLocaleTimeString();
      $("message").className = "muted";
      clock();
    } catch (_) {
      $("message").textContent = labels.failed;
      $("message").className = "error";
    }
  }
  clock();
  refresh();
  setInterval(clock, 60000);
  setInterval(refresh, 300000);
})();
</script></body></html>"""
