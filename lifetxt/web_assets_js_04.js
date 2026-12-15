      if (appConfig?.notifications?.enabled === false || appConfig?.notifications?.web === false) return;
      const fallback = appConfig?.web?.notification_poll_seconds || appConfig?.notifications?.poll_seconds || 30;
      const seconds = Number(firstParam(query(), ["notify_refresh"], String(fallback)));
      if (Number.isFinite(seconds) && seconds > 0) {
        notificationTimer = setInterval(loadNotifications, seconds * 1000);
      }
    }
    function itemKindOptions() {
      return [...document.querySelectorAll(".items-kind-options input[type=checkbox]")];
    }
    function setItemsKinds(value) {
      const selected = new Set(value.split(",").map(kind => kind.trim()).filter(Boolean));
      document.getElementById("kind").value = [...selected].join(",");
      itemKindOptions().forEach(option => { option.checked = selected.has(option.value); });
      document.getElementById("items-kind-all").hidden = selected.size > 0;
      document.getElementById("items-kind-active").hidden = selected.size === 0;
      document.getElementById("items-kind-count").textContent = "(" + selected.size + ")";
    }
    function itemQueryParams() {
      const params = query();
      const result = new URLSearchParams();
      const passthrough = [
        "status", "project", "tag", "tag_all", "exclude_tag", "user", "team",
        "person", "owner", "assignee", "attendee",
        "sender", "recipient", "after", "before"
      ];
      for (const key of passthrough) {
        if (params.has(key)) result.set(key, params.get(key));
      }
      const kind = document.getElementById("kind").value || firstParam(params, ["kind", "type"], "");
      const text = document.getElementById("search").value || firstParam(params, ["text", "q"], "");
      const limit = document.getElementById("limit").value || firstParam(params, ["limit"], "");
      result.set("sort", document.getElementById("sort").value || firstParam(params, ["sort"], "line"));
      result.set("order", document.getElementById("order").value || firstParam(params, ["order"], "asc"));
      if (kind === "ordinary-notes") result.set("ordinary_notes", "true");
      else if (kind) result.set("kind", kind);
      if (text) result.set("text", text);
      if (limit) result.set("limit", limit);
      if (document.getElementById("open-only").checked || boolParam(params, ["open", "open_only"])) {
        result.set("open_only", "true");
      }
      if (params.get("blocked") === "true") result.set("blocked", "true");
      applyKioskFilterParams(result, params);
      return result;
    }
    function updateUrlFromControls() {
      const current = query();
      const next = new URLSearchParams();
      for (const key of [
        "mode", "view", "id", "line", "refresh", "around", "window", "from", "to",
        "workspace", "panel", "theme", "lang",
        "kiosk_cols", "kiosk_filter", "kiosk_title",
        "status", "project", "tag", "tag_all", "exclude_tag", "user", "team",
        "person", "owner", "assignee", "attendee",
        "sender", "recipient", "after", "before"
      ]) {
        if (current.has(key)) next.set(key, current.get(key));
      }
      if (current.get("items_layout") === "board") next.set("items_layout", "board");
      if (current.get("blocked") === "true") next.set("blocked", "true");
      const text = document.getElementById("search").value;
      const kind = document.getElementById("kind").value;
      const limit = document.getElementById("limit").value;
      const groupBy = document.getElementById("group-by")?.value || "";
      if (text) next.set("text", text);
      if (kind) next.set("kind", kind);
      if (document.getElementById("open-only").checked) next.set("open_only", "true");
      if (limit) next.set("limit", limit);
      if (groupBy) next.set("group_by", groupBy);
      next.set("sort", document.getElementById("sort").value);
      next.set("order", document.getElementById("order").value);
      if (query().has("agenda_blocked")) next.set("agenda_blocked", query().get("agenda_blocked"));
      history.replaceState(history.state, "", `${location.pathname}?${next.toString()}`);
    }
    let itemsLoadGeneration = 0;
    let itemsLoading = false;
    let itemsEmptyKind = "unknown";
    let itemsReadOnly = null;
    function syncItemsClearFilters(hasFilters) {
      document.getElementById("items-clear-filters").hidden = !hasFilters || !itemsLayoutAvailable();
    }

    function replaceCurrentItems(items) {
      if (bulkSelectedLines.size) {
        const previous = new Map(currentItems.map(item => [itemBulkKey(item), item]));
        const updated = new Map(items.map(item => [itemBulkKey(item), item]));
        for (const key of bulkSelectedLines) {
          const before = previous.get(key);
          const after = updated.get(key);
          if (!before || !after || before.text !== after.text ||
              before.selection_text !== after.selection_text || before.generated !== after.generated) {
            bulkSelectedLines.delete(key);
          }
        }
      }
      currentItems = items;
    }

    async function loadItems() {
      const generation = ++itemsLoadGeneration;
      itemsLoading = true;
      updateUrlFromControls();
      const params = itemQueryParams();
      const hasFilters = [...params.keys()].some(key => key !== "sort" && key !== "order");
      syncItemsClearFilters(hasFilters);
      if (!currentItems.length) {
        const root = document.getElementById("items");
        if (root && !root.querySelector(".item, .items-board-columns")) {
          root.innerHTML = `<div class="skeleton-row"></div>`.repeat(4);
        }
      }
      let data;
      try {
        data = await api(`/api/items?${params}`);
      } catch (error) {
        if (generation !== itemsLoadGeneration) return;
        itemsLoading = false;
        itemsEmptyKind = "error";
        renderSummary(null);
        renderActionableError(document.getElementById("items"), "Could not load items from the lifetxt server.", error, () => loadItems());
        return;
      }
      if (generation !== itemsLoadGeneration) return;
      itemsLoading = false;
      itemsEmptyKind = hasFilters ? "filtered" : data.diagnostics?.length ? "unknown" : "unfiltered";
      replaceCurrentItems(data.items);
      renderDiagnostics(data.diagnostics);
      renderItems(data.items, isKioskMode() && _kioskScrollPaused);
      updateTagSuggestions(data.items);
      syncStatusFilterBtns();
      if (selectedItem) {
        const match = data.items.find(item => item.line === selectedItem.line && item.editable);
        if (match) selectItem(match);
      }
      return true;
    }

    function initItemFilterControls() {
      const search = document.getElementById("search");
      const controls = ["kind", "sort", "order", "open-only"]
        .map(id => document.getElementById(id)).filter(Boolean);
      const limit = document.getElementById("limit");
      let timer = null;
      const schedule = () => {
        clearTimeout(timer);
        timer = setTimeout(() => loadItems(), 280);
      };
      search?.addEventListener("input", schedule);
      search?.addEventListener("keydown", event => {
        if (event.key !== "Enter") return;
        event.preventDefault();
        clearTimeout(timer);
        loadItems();
      });
      controls.forEach(control => control.addEventListener("change", () => loadItems()));
      const changeKinds = value => {
        setItemsKinds(value);
        // Saved views and Areas replace the row set. A manual kind filter returns to Items.
        document.getElementById("saved-view-select").value = "";
        document.getElementById("area-select").value = "";
        loadItems();
      };
      const kindFilter = document.getElementById("items-kind-filter");
      kindFilter?.addEventListener("change", event => {
        if (event.target.type !== "checkbox") return;
        changeKinds(itemKindOptions().filter(option => option.checked).map(option => option.value).join(","));
      });
      document.getElementById("items-kind-reset")?.addEventListener("click", () => changeKinds(""));
      limit?.addEventListener("change", () => loadItems());
      limit?.addEventListener("keydown", event => {
        if (event.key !== "Enter") return;
        event.preventDefault();
        loadItems();
      });
    }
    document.addEventListener("DOMContentLoaded", initItemFilterControls);
    async function populateSavedViewsAndAreas(retryOnly = false) {
      const controls = [
        {
          select: document.getElementById("saved-view-select"), path: "/api/saved-views", key: "views",
          label: "Saved view…", loading: "Loading saved views…", empty: "No saved views",
          failed: "Could not load saved views", optionLabel: view => view.name,
        },
        {
          select: document.getElementById("area-select"), path: "/api/areas", key: "areas",
          label: "Area…", loading: "Loading areas…", empty: "No areas",
          failed: "Could not load areas", optionLabel: area => area.name + " (" + area.task_done + "/" + area.task_total + ")",
        },
      ];
      const retry = document.getElementById("saved-filters-retry");
      retry.disabled = true;
      await Promise.all(controls.map(async ({select, path, key, label, loading, empty, failed, optionLabel}) => {
        if (retryOnly && select.dataset.loadFailed !== "true") return;
        const placeholder = select.options[0];
        const previous = select.value;
        select.disabled = true;
        placeholder.textContent = t(loading);
        select.setAttribute("aria-busy", "true");
        try {
          const data = await api(path);
          const options = (data[key] || []).map(entry => {
            const option = new Option(optionLabel(entry), entry.name);
            option.setAttribute("data-no-i18n", "");
            return option;
          });
          select.replaceChildren(placeholder, ...options);
          select.value = options.some(option => option.value === previous) ? previous : "";
          placeholder.textContent = t(options.length ? label : empty);
          delete select.dataset.loadFailed;
        } catch (_) {
          placeholder.textContent = t(failed);
          select.dataset.loadFailed = "true";
        } finally {
          select.removeAttribute("aria-busy");
          select.disabled = select.options.length === 1;
        }
      }));
      retry.disabled = false;
      retry.hidden = !controls.some(({select}) => select.dataset.loadFailed === "true");
    }
    // /saved and /area apply a saved view or an area as the active row
    // filter, the same "apply as the row set" semantics the TUI's /saved
    // and /area commands use -- not a second query engine reimplemented
    // in the browser.
    async function reloadItemsBoard() {
      const saved = document.getElementById("saved-view-select").value;
      const area = document.getElementById("area-select").value;
      const generation = itemsLoadGeneration;
      try {
        if (saved) await applySavedView(saved);
        else if (area) await applyArea(area);
        else return await loadItems();
        return true;
      } catch (error) {
        if (generation !== itemsLoadGeneration) return;
        itemsEmptyKind = "error";
        renderSummary(null);
        renderActionableError(document.getElementById("items"),
          "Could not load items from the lifetxt server.", error, reloadItemsBoard);
      }
    }
    async function applySavedView(name) {
      const areaSel = document.getElementById("area-select");
      if (areaSel) areaSel.value = "";
      if (!name) { loadItems(); return; }
      syncItemsClearFilters(true);
      const generation = itemsLoadGeneration;
      const data = await api(`/api/saved-views/${encodeURIComponent(name)}`);
      if (generation !== itemsLoadGeneration || document.getElementById("saved-view-select").value !== name) return;
      itemsEmptyKind = "scoped";
      replaceCurrentItems(data.items);
      renderDiagnostics(data.query_diagnostics || []);
      renderItems(data.items);
      updateTagSuggestions(data.items);
      syncStatusFilterBtns();
    }
    async function applyArea(name) {
      const viewSel = document.getElementById("saved-view-select");
      if (viewSel) viewSel.value = "";
      if (!name) { loadItems(); return; }
      syncItemsClearFilters(true);
      const generation = itemsLoadGeneration;
      const [area, full] = await Promise.all([
        api(`/api/areas/${encodeURIComponent(name)}`),
        api("/api/items?"),
      ]);
      if (generation !== itemsLoadGeneration || document.getElementById("area-select").value !== name) return;
      const keys = new Set((area.open_items || []).map(ref => `${ref.source}\u0000${ref.line}`));
      const filtered = full.items.filter(item => keys.has(`${item.source}\u0000${item.line}`));
      itemsEmptyKind = "scoped";
      replaceCurrentItems(filtered);
      renderDiagnostics([]);
      renderItems(filtered);
      updateTagSuggestions(filtered);
      syncStatusFilterBtns();
    }
    // Diagnostics (#1073): show where each diagnostic comes from (the stable
    // contract already carries source/line/column/hint), let the user open the
    // affected record without touching the current filters, and collapse two or
    // more diagnostics behind a summary. Buttons carry only an index into
    // renderedDiagnostics, never diagnostic text, so nothing is interpolated
    // into executable markup.
    let renderedDiagnostics = [];
    function diagnosticLocationLabel(d) {
      if (!d || d.line == null) return "";
      const column = d.column != null ? `:${d.column}` : "";
      if (d.source) {
        // Basename for both POSIX "/" and Windows backslash (char 92) paths.
        const src = String(d.source);
        const cut = Math.max(src.lastIndexOf("/"), src.lastIndexOf(String.fromCharCode(92)));
        return `${src.slice(cut + 1)}:${d.line}${column}`;
      }
      return `${t("Line")} ${d.line}${column}`;
    }
    function diagnosticMatchesItem(d, item) {
      return !!item && d.line != null && Number(item.line) === Number(d.line)
        && String(item.source || "") === String(d.source || "");
    }
    function diagnosticRowHtml(d, index) {
      const location = diagnosticLocationLabel(d);
      let extra = "";
      if (location) {
        const fullLocation = d.source ? `${d.source}:${d.line}` : location;
        extra += `<span class="diagnostic-location" title="${escapeHtml(fullLocation)}">${escapeHtml(location)}</span>`;
        if (!(currentItems || []).some(item => diagnosticMatchesItem(d, item))) {
          extra += `<span class="diagnostic-hidden">${escapeHtml(t("Not shown by the current filter"))}</span>`;
        }
        extra += `<button type="button" class="secondary diagnostic-open" data-diagnostic-index="${index}">${escapeHtml(t("Open record"))}</button>`;
      }
      const hint = d.hint ? `<div class="diagnostic-hint">${escapeHtml(d.hint)}</div>` : "";
      return `<div class="diagnostic${d.severity === "warning" ? " warning" : ""}">` +
        `<div class="diagnostic-head"><span class="diagnostic-text">${escapeHtml(d.severity)} ${escapeHtml(d.code)}: ${escapeHtml(d.message)}</span>${extra}</div>` +
        `${hint}</div>`;
    }
    function renderDiagnostics(diagnostics) {
      const root = document.getElementById("diagnostics");
      if (!root) return;
      const previous = root.querySelector("details.diagnostics-summary");
      const wasOpen = previous ? previous.open : null;
      renderedDiagnostics = Array.isArray(diagnostics) ? diagnostics : [];
      if (!renderedDiagnostics.length) { root.innerHTML = ""; return; }
      const rows = renderedDiagnostics.map(diagnosticRowHtml).join("");
      if (renderedDiagnostics.length === 1) { root.innerHTML = rows; return; }
      const errors = renderedDiagnostics.filter(d => d.severity !== "warning").length;
      const warnings = renderedDiagnostics.length - errors;
      const counts =
        (errors ? `<span class="diagnostic-count error">${escapeHtml(t("Errors"))}: ${errors}</span>` : "") +
        (warnings ? `<span class="diagnostic-count warning">${escapeHtml(t("Warnings"))}: ${warnings}</span>` : "");
      // Keep the user's expand/collapse choice across reloads; errors start open.
      const open = wasOpen === null ? errors > 0 : wasOpen;
      root.innerHTML = `<details class="diagnostics-summary"${open ? " open" : ""}>` +
        `<summary><span class="diagnostics-summary-title">${escapeHtml(t("Diagnostics"))} (${renderedDiagnostics.length})</span>${counts}</summary>` +
        `<div class="diagnostics-list">${rows}</div></details>`;
    }
    async function openDiagnosticRecord(d) {
      if (!d || d.line == null) return;
      let item = (currentItems || []).find(candidate => diagnosticMatchesItem(d, candidate));
      if (!item) {
        // The record may be hidden by the current filter: look it up in the
        // unfiltered list instead of changing the user's filters.
        try {
          const data = await api("/api/items");
          item = (data.items || []).find(candidate => diagnosticMatchesItem(d, candidate));
        } catch (error) {
          showToast(`${t("Could not load the record")}: ${error.message || error}`, "error");
          return;
        }
      }
      if (!item) {
        showToast(`${t("No record found at")} ${diagnosticLocationLabel(d)}`, "error");
        return;
      }
      selectItem(item);
      openDrawer(item);
    }
    document.getElementById("diagnostics")?.addEventListener("click", event => {
      const button = event.target.closest(".diagnostic-open");
      if (!button) return;
      openDiagnosticRecord(renderedDiagnostics[Number(button.dataset.diagnosticIndex)]);
    });
    function safeMarkdownHtml(value, fallback = "") {
      return typeof value === "string" ? value : escapeHtml(fallback);
    }
    function firstMarkdownDetail(item, key) {
      const values = item?.markdown?.details?.[key];
      return Array.isArray(values) && values.length ? values[0] : "";
    }
    const STATUS_CLASS = {
      "[ ]": "status-open",
      "[/]": "status-active",
      "[x]": "status-done",
      "[-]": "status-cancel",
      "[>]": "status-defer",
      "[?]": "status-maybe",
      "[N]": "status-note",
    };
    const STATUS_LABEL = {
      "[ ]": "open", "[/]": "active", "[x]": "done",
      "[-]": "cancelled", "[>]": "deferred", "[?]": "maybe", "[N]": "note",
    };
    const ITEM_TYPE_NAMES = {
      T: "Task", H: "Habit", E: "Event", R: "Reminder",
      J: "Journal", S: "Status", M: "Message", N: "Note",
      G: "Goal", P: "Project", K: "Checklist", L: "Log",
    };
    function dueSoonDays() {
      return Number((appConfig?.web?.due_soon_days) ?? 3);
    }
    function itemDueDayDifference(item) {
      if (["[x]", "[-]"].includes(item?.status)) return null;
      return workspaceCalendarDayDifference(item?.details?.due?.[0]);
    }
    function dueDayClass(days) {
      if (days === null) return "";
      if (days < 0) return "overdue";
      return days <= dueSoonDays() ? "due-soon" : "";
    }
    function itemDueSoonClass(item) {
      return dueDayClass(itemDueDayDifference(item));
    }
    function renderSummary(items, board = false) {
      const el = document.getElementById("stats-summary");
      const count = document.getElementById("items-result-count");
      const label = board ? "Tasks on board: {count}" : "Records in list: {count}";
      const result = items ? t(label).replace("{count}", items.length) : "";
      if (count.textContent !== result) count.textContent = result;
      if (!items?.length) {
        el.style.display = "none";
        el.replaceChildren();
        return;
      }
      const unfinished = items.filter(i => !["[x]", "[-]"].includes(i.status)).length;
      const done = items.filter(i => i.status === "[x]").length;
      const overdue = items.filter(i => itemDueSoonClass(i) === "overdue").length;
      el.style.display = "";
      el.innerHTML = `
        <div class="stats-count"><span class="n">${unfinished}</span> ${escapeHtml(t("Not done or cancelled"))}</div>
        <div class="stats-count"><span class="n">${done}</span> ${escapeHtml(t("Done"))}</div>
        <div class="stats-count overdue-count"><span class="n">${overdue}</span> ${escapeHtml(t("Overdue"))}</div>
      `;
      // Build per-project mini-table from current items
      const projMap = {};
      for (const item of items) {
        if (item.type !== "T") continue;
        const projs = item?.details?.project?.length ? item.details.project : ["(none)"];
        for (const p of projs) {
          if (!projMap[p]) projMap[p] = {done: 0, total: 0};
          projMap[p].total++;
          if (item.status === "[x]") projMap[p].done++;
        }
      }
      const sorted = Object.entries(projMap).sort((a,b) => b[1].total - a[1].total).slice(0,6);
      if (!sorted.length) return;
      const maxT = Math.max(...sorted.map(([,v]) => v.total), 1);
      let table = `<div style="margin-top:.45rem;overflow-x:auto"><table class="proj-stats-table"><thead><tr><th>Project</th><th>✓</th><th>N</th><th></th></tr></thead><tbody>`;
      for (const [proj, v] of sorted) {
        const barW = Math.round(v.total / maxT * 56);
        const opacity = (0.4 + 0.6 * (v.done / Math.max(v.total, 1))).toFixed(2);
        table += `<tr><td>${escapeHtml(proj)}</td><td>${v.done}</td><td>${v.total}</td><td><span class="proj-stats-bar" style="width:${barW}px;opacity:${opacity}"></span></td></tr>`;
      }
      table += `</tbody></table></div>`;
      el.insertAdjacentHTML("beforeend", table);
    }
    function renderFilterChips() {
      const params = query();
      const el = document.getElementById("filter-chips");
      el.innerHTML = "";
      const filterKeys = [
        ["kind", "type"], ["status"], ["project"], ["tag"], ["user"], ["team"],
        ["person"], ["assignee"], ["owner"], ["after"], ["before"],
      ];
      const shown = new Set();
      for (const keys of filterKeys) {
        for (const k of keys) {
          if (shown.has(k)) break;
          const val = params.get(k);
          if (val) {
            shown.add(k);
            const chip = document.createElement("span");
            chip.className = "chip";
            chip.innerHTML = `${escapeHtml(k)}:${escapeHtml(val)} <button title="Remove" onclick="removeFilter(${jsLiteral(k)})">×</button>`;
            el.appendChild(chip);
          }
        }
      }
      if (params.get("open_only") === "true") {
        const chip = document.createElement("span");
        chip.className = "chip";
        chip.innerHTML = `open only <button title="Remove" onclick="removeFilter('open_only')">×</button>`;
        el.appendChild(chip);
      }
    }
    function removeFilter(key) {
      const params = query();
      params.delete(key);
      if (key === "open_only") document.getElementById("open-only").checked = false;
      if (key === "kind" || key === "type") {
        params.delete("kind");
        params.delete("type");
        setItemsKinds("");
      }
      history.replaceState(null, "", `${location.pathname}?${params.toString()}`);
      loadItems();
    }
    function groupKeyFor(item, groupBy) {
      if (groupBy === "project") return item?.details?.project?.[0] || "(no project)";
      if (groupBy === "type") return ITEM_TYPE_NAMES[item.type] || item.type || "(none)";
      if (groupBy === "status") return STATUS_LABEL[item.status] || item.status || "(none)";
      if (groupBy === "source") return item.source || "(unknown source)";
      return "";
    }
    function buildDueRelLabel(item) {
      const diff = itemDueDayDifference(item);
      if (diff === null) return "";
      let text, cls = "";
      if (diff < 0) { text = `${-diff}d overdue`; cls = "overdue"; }
      else if (diff === 0) { text = "due today"; cls = "due-soon"; }
      else if (diff <= dueSoonDays()) { text = `in ${diff}d`; cls = "due-soon"; }
      else if (diff <= 60) { text = `in ${diff}d`; }
      else return "";
      return `<span class="due-rel ${cls}">${escapeHtml(text)}</span>`;
    }
    // ── progress: presentation (#651) ──────────────────────────────
    // Internal Format stays progress: only; this derives a bar+label from
    // the raw percentage/fraction value, mirroring the range checks
    // lifetxt.progress.parse_progress() already applies server-side.
    // Never treats an out-of-range or unparseable value as a bar (an
    // invalid progress: is still shown as plain text via detailText()'s
    // generic key:value dump; this only adds the visual bar/label).
    function progressInfo(raw) {
      if (!raw) return null;
      const text = String(raw);
      const pct = /^(-?\d+(?:\.\d+)?)%$/.exec(text);
      if (pct) {
        const value = parseFloat(pct[1]);
        if (value < 0 || value > 100) return null;
        return {percent: value, label: text};
      }
      const frac = /^(-?\d+)\/(-?\d+)$/.exec(text);
      if (frac) {
        const current = parseInt(frac[1], 10);
        const total = parseInt(frac[2], 10);
        if (total <= 0 || current < 0 || current > total) return null;
        const percent = (current / total) * 100;
        return {percent, label: `${text} (${Math.round(percent)}%)`};
      }
      return null;
    }
    function buildProgressBadge(details) {
      const raw = details?.progress?.[0];
      const info = progressInfo(raw);
      if (!info) return "";
      return `<span class="progress-badge" title="progress:${escapeHtml(String(raw))}">` +
        `<span class="progress-track"><span class="progress-fill" style="width:${info.percent}%"></span></span>` +
        `<span class="progress-label">${escapeHtml(info.label)}</span></span>`;
    }
    function agendaCountdownLabel(record) {
      // Days-remaining countdown for an agenda record, derived from its
      // occurrence date (works for due, do, and event records alike).
      if (["[x]", "[-]"].includes(record?.status)) return "";
      const diff = workspaceCalendarDayDifference(record?.occurrence_start || record?.when);
      if (diff === null) return "";
      let text, cls = "";
      if (diff < 0) { text = `${-diff}d ago`; cls = "overdue"; }
      else if (diff === 0) { text = "today"; cls = "due-soon"; }
      else if (diff <= dueSoonDays()) { text = `in ${diff}d`; cls = "due-soon"; }
      else if (diff <= 365) { text = `in ${diff}d`; }
      else return "";
      return `<span class="due-rel ${cls}">${escapeHtml(text)}</span>`;
    }
    function guidedEmptyState(icon, title, hint, actions = []) {
      // Shared guided empty state (icon + title + hint + optional action
      // buttons) so Agenda, Team, Status, Notifications, Stats, and Graph give
      // the same actionable guidance as the Items view.
      const btns = actions.map(([label, action]) =>
        `<button type="button" class="secondary" onclick="runViewGuideAction(${escapeHtml(jsLiteral(action))})">${escapeHtml(label)}</button>`
      ).join("");
      return `<div class="empty-state"><div class="empty-icon" aria-hidden="true">${icon}</div>` +
        `<div class="empty-title">${escapeHtml(title)}</div>` +
        (hint ? `<div class="empty-hint">${hint}</div>` : "") +
        (btns ? `<div class="empty-actions">${btns}</div>` : "") + `</div>`;
    }
    function clearItemsEmptyFilters() {
      document.getElementById("saved-view-select").value = "";
      document.getElementById("area-select").value = "";
      clearAllFilters();
    }
    function itemsEmptyStateMarkup() {
      const interactive = !isKioskMode() && !isDisplayMode();
      const filtered = itemsEmptyKind === "filtered" || itemsEmptyKind === "scoped";
      if (filtered) {
        return `<div class="empty-state">
          <div class="empty-icon" aria-hidden="true">🔍</div>
          <div class="empty-title">No items match the current filters</div>
          <div class="empty-hint">Clear the filters to see all items.</div>
          ${interactive ? `<div class="empty-actions">
            <button type="button" class="secondary" onclick="clearItemsEmptyFilters()">Clear filters</button>
            ${itemsReadOnly === false ? '<button type="button" onclick="newItem()">New record</button>' : ""}
          </div>` : ""}
        </div>`;
      }
      if (!interactive || itemsReadOnly !== false || itemsEmptyKind !== "unfiltered") {
        return guidedEmptyState("🌱", "No items yet",
          itemsReadOnly === true ? "This workspace is read-only." : "");
      }
      return `<div class="empty-state">
        <div class="empty-icon" aria-hidden="true">🌱</div>
        <div class="empty-title">No items yet</div>
        <div class="empty-hint">Create a task, find it here in Items, then open it to mark it done.</div>
        <div class="empty-actions">
          <button type="button" onclick="newItem('first-task')">Create your first task</button>
        </div>
      </div>`;
    }
    const BOARD_COLUMNS = [["[ ]", "Not started"], ["[/]", "In Progress"], ["[x]", "Done"]];
    const BOARD_OTHER_STATES = new Map([
      ["[-]", "Cancelled"], ["[>]", "Deferred"], ["[?]", "Maybe"], ["[N]", "Note"],
    ]);
    let boardMovePending = false;
    let boardDraggedCard = null;
    let boardDropTarget = null;
    function setBoardDropTarget(column = null) {
      if (column === boardDropTarget) return;
      boardDropTarget?.classList.remove("items-board-drop-target");
      boardDropTarget = column;
      column?.classList.add("items-board-drop-target");
    }
    function itemsLayoutAvailable() {
      return !isKioskMode() && !isDisplayMode() && currentView() !== "messages";
    }
    function syncItemsLayoutFromUrl() {
      const board = itemsBoardActive();
      document.getElementById("items-layout-control").hidden = !itemsLayoutAvailable();
      document.getElementById("items-layout-list").setAttribute("aria-pressed", String(!board));
      document.getElementById("items-layout-board").setAttribute("aria-pressed", String(board));
    }
    function changeItemsLayout(layout) {
      if (!itemsLayoutAvailable() || (layout === "board") === itemsBoardActive()) return;
      const params = query();
      if (layout === "board") params.set("items_layout", "board");
      else params.delete("items_layout");
      const search = params.toString();
      history.pushState(history.state, "", location.pathname + (search ? "?" + search : "") + location.hash);
      syncItemsLayoutFromUrl();
      // A request already in flight will render the new layout with fresh data.
      if (itemsLoading || itemsEmptyKind === "error") return;
      renderItems(currentItems);
    }
    function itemsBoardActive() {
      return itemsLayoutAvailable() && query().get("items_layout") === "board";
    }
    function addBoardTask(status) {
      if (itemsReadOnly !== false || boardMovePending) return;
      const project = query().get("project");
      newItem("task", status);
      if (project) document.getElementById("edit-details").value = detailsToText({project: [project]});
    }
    async function moveBoardTask(item, status, control) {
      if (boardMovePending || !itemsBoardActive() || itemsReadOnly !== false || !item.editable ||
          item.generated || item.type !== "T" || item.status === status ||
          !BOARD_COLUMNS.some(([destination]) => destination === status)) return;
      const root = document.getElementById("items");
      boardMovePending = true;
      root.setAttribute("aria-busy", "true");
      let sent = false;
      let moved = false;
      try {
        const snapshot = await bulkDoneSnapshot(item, item);
        const payload = {...bulkDonePayload(snapshot.item), status};
        sent = true;
        const result = await api(snapshot.path, {
          method: "PUT",
          headers: {"Content-Type": "application/json", "If-Match": '"' + snapshot.revision + '"'},
          body: JSON.stringify(payload),
        });
        if (result?.item?.status !== status) throw Error(t("Outcome unknown. Inspect the record before retrying."));
        moved = true;
      } catch (error) {
        const unknown = sent && (!error?.status || error.status >= 500);
        const title = unknown ? "Outcome unknown. Inspect the record before retrying." : "Could not move this task.";
        showActionableError(t(title), error);
      } finally {
        let refreshed = false;
        try {
          if (itemsBoardActive()) refreshed = await reloadItemsBoard();
          else await loadItems();
        } finally {
          boardMovePending = false;
          root.removeAttribute("aria-busy");
          const board = itemsBoardActive();
          const restoreFocus = board && (document.activeElement === document.body || document.activeElement === control);
          const filtered = board && refreshed && (itemsEmptyKind === "filtered" || itemsEmptyKind === "scoped");
          const card = (restoreFocus || (moved && filtered)) && [...root.querySelectorAll(".items-board-card")].find(node =>
            node._lifetxtItem.source === item.source && itemStableKey(node._lifetxtItem) === itemStableKey(item));
          if (moved) {
            const message = filtered && !card ? "Task moved. The card is outside the current board results." : "Task moved.";
            showToast(t(message), "success");
          }
          if (restoreFocus) {
            ((control?.matches(".items-board-move-confirm") && card?.querySelector(".items-board-move")) ||
              card?.querySelector(".items-board-title") ||
              document.getElementById("items-layout-board")).focus();
          }
        }
      }
    }
    function buildBoardCard(item) {
      const card = document.createElement("article");
      card.className = "items-board-card";
      card._lifetxtItem = item;
      const metadata = [item.details?.due?.[0], item.details?.project?.[0]].filter(Boolean);
      const writable = itemsReadOnly === false && item.editable && !item.generated;
      card.innerHTML = `
        <div class="items-board-card-heading">
          <button type="button" class="secondary items-board-title">${escapeHtml(item.title)}</button>
          ${writable ? `<span class="items-board-drag-handle" aria-hidden="true" title="${escapeHtml(t("Drag to move task"))}">⠿</span>` : ""}
        </div>
        ${metadata.length ? `<p>${escapeHtml(metadata.join(" · "))}</p>` : ""}
        ${writable ? `<div class="items-board-move-controls">
        <select class="items-board-move" aria-label="${escapeHtml(t("Move to…") + " " + item.title)}">
          <option value="">${escapeHtml(t("Move to…"))}</option>
          ${BOARD_COLUMNS.filter(([status]) => status !== item.status).map(([status, label]) =>
            `<option value="${escapeHtml(status)}">${escapeHtml(t(label))}</option>`).join("")}
        </select>
        <button type="button" class="secondary items-board-move-confirm" aria-label="${escapeHtml(t("Move task") + ": " + item.title)}" disabled>${escapeHtml(t("Move"))}</button>
        </div>` : `<p>${escapeHtml(t("Read-only"))}</p>`}`;
      const title = card.querySelector(".items-board-title");
      card.addEventListener("click", event => {
        if (event.target.closest(".items-board-move-controls, .items-board-drag-handle")) return;
        title.focus({preventScroll: true});
        openDrawer(item);
      });
      const move = card.querySelector(".items-board-move");
      if (move) {
        const confirm = card.querySelector(".items-board-move-confirm");
        move.addEventListener("change", () => { confirm.disabled = !move.value; });
        confirm.addEventListener("click", () => moveBoardTask(item, move.value, confirm));
        // Keep the normal title button and select usable without dragging.
        card.draggable = true;
        card.addEventListener("dragstart", event => {
          if (boardMovePending || event.target.closest(".items-board-move-controls")) {
            event.preventDefault();
            return;
          }
          boardDraggedCard = card;
          event.dataTransfer.effectAllowed = "move";
          event.dataTransfer.setData("text/plain", item.title);
        });
        card.addEventListener("dragend", () => {
          boardDraggedCard = null;
          setBoardDropTarget();
        });
      }
      return card;
    }
    function renderItemsBoard(root, items) {
      const otherOpen = root.querySelector(".items-board-other")?.open || false;
      const active = document.activeElement;
      const activeCard = active?.closest?.(".items-board-card");
      const activeItem = activeCard?._lifetxtItem;
      const activeKey = activeItem ? itemStableKey(activeItem) : null;
      const moving = active?.matches(".items-board-move, .items-board-move-confirm");
      const destination = moving && !boardMovePending
        ? activeCard?.querySelector(".items-board-move")?.value : "";
      const opener = _lastFocusedBeforeModal;
      const openerCard = opener?.matches(".items-board-title") && root.contains(opener)
        ? opener.closest(".items-board-card") : null;
      const openerKey = openerCard ? itemStableKey(openerCard._lifetxtItem) : null;
      const openerAddStatus = root.contains(opener) ? opener.dataset.boardAddStatus : undefined;
      let replacementOpener = null;
      root.innerHTML = `
        ${itemsReadOnly === true ? `<p>${escapeHtml(t("This workspace is read-only."))}</p>` : ""}
        ${items.length ? "" : `<p>${escapeHtml(t("No tasks to show on this board."))}</p>`}
        <nav class="items-board-jumps" aria-label="${escapeHtml(t("Jump to a board column"))}"></nav>
        <div class="items-board-columns"></div>`;
      const jumps = root.querySelector(".items-board-jumps");
      const grid = root.querySelector(".items-board-columns");
      const groups = new Map();
      for (const item of items) {
        if (!groups.has(item.status)) groups.set(item.status, []);
        groups.get(item.status).push(item);
      }
      const restoreFocus = node => {
        const item = node._lifetxtItem;
        if (activeKey !== itemStableKey(item)) return;
        const move = moving && node.querySelector(".items-board-move");
        if (!move) {
          node.querySelector(".items-board-title").focus();
          return;
        }
        const confirm = node.querySelector(".items-board-move-confirm");
        if (destination && item.source === activeItem.source && bulkDoneSame(item, activeItem)) {
          move.value = destination;
          confirm.disabled = !move.value;
        }
        if (!confirm.disabled && active.matches(".items-board-move-confirm")) confirm.focus();
        else move.focus();
      };
      const appendColumn = (parent, status, label, primary) => {
        const column = document.createElement("section");
        column.className = "items-board-column";
        const rows = groups.get(status) || [];
        const heading = document.createElement("h3");
        heading.textContent = `${t(label)} (${rows.length})`;
        column.append(heading);
        parent.append(column);
        for (const item of rows) {
          const card = buildBoardCard(item);
          column.append(card);
          restoreFocus(card);
          if (openerKey !== null && openerKey === itemStableKey(item) &&
              !card.closest("details:not([open])")) {
            replacementOpener = card.querySelector(".items-board-title");
          }
        }
        if (!primary) return;
        heading.tabIndex = -1;
        heading.dataset.boardColumn = status;
        const jump = document.createElement("button");
        jump.type = "button";
        jump.className = "secondary";
        jump.dataset.boardColumn = status;
        jump.textContent = heading.textContent;
        jump.addEventListener("click", () => {
          heading.focus({preventScroll: true});
          heading.scrollIntoView({block: "center"});
        });
        jumps.append(jump);
        if (active?.dataset.boardColumn === status) {
          (active.matches(".items-board-jumps button") ? jump : heading).focus({preventScroll: true});
        }
        column.addEventListener("dragover", event => {
          if (boardMovePending || !boardDraggedCard || boardDraggedCard._lifetxtItem.status === status) return;
          event.preventDefault();
          event.dataTransfer.dropEffect = "move";
          setBoardDropTarget(column);
        });
        column.addEventListener("dragleave", event => {
          if (boardDropTarget === column && !column.contains(event.relatedTarget)) setBoardDropTarget();
        });
        column.addEventListener("drop", event => {
          const card = boardDraggedCard;
          boardDraggedCard = null;
          setBoardDropTarget();
          if (boardMovePending || !card || card._lifetxtItem.status === status) return;
          event.preventDefault();
          moveBoardTask(card._lifetxtItem, status, card.querySelector(".items-board-title"));
        });
        if (status !== "[x]" && itemsReadOnly === false) {
          const add = document.createElement("button");
          add.type = "button";
          add.className = "secondary items-board-add";
          add.dataset.boardAddStatus = status;
          add.textContent = t("+ Add task");
          add.setAttribute("aria-label", `${t("Add task")} — ${t(label)}`);
          add.addEventListener("click", () => addBoardTask(status));
          column.append(add);
          if (active?.dataset.boardAddStatus === status) add.focus();
          if (openerAddStatus === status) replacementOpener = add;
        }
      };
      for (const [status, label] of BOARD_COLUMNS) appendColumn(grid, status, label, true);
      const extra = [...groups.keys()].filter(status => !BOARD_COLUMNS.some(([key]) => key === status));
      if (extra.length) {
        const other = document.createElement("details");
        other.className = "items-board-other";
        other.open = otherOpen;
        const summary = document.createElement("summary");
        summary.textContent = t("Other statuses");
        const otherGrid = document.createElement("div");
        otherGrid.className = "items-board-columns";
        other.append(summary, otherGrid);
        root.append(other);
        for (const status of extra) appendColumn(otherGrid, status, BOARD_OTHER_STATES.get(status) || status, false);
        if (active?.matches?.(".items-board-other > summary")) summary.focus();
      }
      // Retarget modal focus restoration without focusing the inert board now.
      if (openerCard || openerAddStatus) {
        _lastFocusedBeforeModal = replacementOpener || document.getElementById("items-layout-board");
      }
      if (root.contains(document.activeElement) || !activeCard) return;
      document.getElementById("items-layout-board").focus();
    }
    function renderItems(items, preserveKioskScroll = false) {
      boardDraggedCard = null;
      setBoardDropTarget();
      const root = document.getElementById("items");
      const board = itemsBoardActive();
      document.getElementById("group-by").hidden = board;
      _updateBulkToolbar();
      if (itemsEmptyKind === "error" && (board || !items.length)) return;
      const visibleItems = board ? items.filter(item => item.type === "T") : items;
      if (itemsEmptyKind !== "error") renderSummary(visibleItems, board);
      renderFilterChips();
      if (board) {
        _kbIndex = -1;
        renderItemsBoard(root, visibleItems);
        return;
      }
      const scrollTop = preserveKioskScroll ? root.scrollTop : 0;
      const viewportTop = scrollTop > 0 ? root.getBoundingClientRect().top + root.clientTop : 0;
      const anchor = scrollTop > 0 ? Array.from(root.children).find(node =>
        node._lifetxtItem && node.getBoundingClientRect().bottom > viewportTop
      ) : null;
      const anchorTop = anchor?.offsetTop;
      const anchorItem = anchor?._lifetxtItem;
      root.innerHTML = items.length ? "" : itemsEmptyStateMarkup();
      const kioskNow = isKioskMode();
      const nextFingerprints = new Map();
      _kbIndex = -1;
      const groupBy = kioskNow ? "" : (document.getElementById("group-by")?.value || "");
      const appendItem = (item) => {
        const node = buildItemNode(item, kioskNow, nextFingerprints);
        root.appendChild(node);
      };
      if (groupBy) {
        const groups = new Map();
        for (const item of items) {
          const g = groupKeyFor(item, groupBy);
          if (!groups.has(g)) groups.set(g, []);
          groups.get(g).push(item);
        }
        for (const [name, groupItems] of groups) {
          root.insertAdjacentHTML(
            "beforeend",
            `<div class="group-header">${escapeHtml(name)} <span class="n">(${groupItems.length})</span></div>`
          );
          for (const item of groupItems) appendItem(item);
        }
      } else {
        for (const item of items) appendItem(item);
      }
      if (kioskNow) _kioskLastFingerprints = nextFingerprints;
      else _kioskLastFingerprints = null;
      const queryText = document.getElementById("search").value.trim();
      if (queryText) {
        root.querySelectorAll(".title.markdown, .meta, .body-preview").forEach(el => {
          el.innerHTML = highlightText(el.innerHTML, queryText);
        });
      }
      if (scrollTop > 0) {
        const anchorKey = anchorItem && itemStableKey(anchorItem);
        const rebuiltAnchor = anchorItem && Array.from(root.children).find(({_lifetxtItem: item}) =>
          item && item.source === anchorItem.source && item.occurrence_start === anchorItem.occurrence_start &&
          itemStableKey(item) === anchorKey
        );
        // Use layout offsets so the card entrance animation does not move the viewport.
        root.scrollTop = rebuiltAnchor ? scrollTop + rebuiltAnchor.offsetTop - anchorTop : scrollTop;
      }
    }
    function buildItemNode(item, kioskNow, nextFingerprints) {
        const titleHtml = safeMarkdownHtml(item?.markdown?.title, item.title);
        const previewHtml = firstMarkdownDetail(item, "body") || firstMarkdownDetail(item, "note");
        const preview = previewHtml ? `<div class="markdown body-preview">${previewHtml}</div>` : "";
        const occurrenceBadge = item.occurrence_start
          ? `<span class="occurrence-badge" title="${escapeHtml(item.occurrence_start)}">occurrence</span>`
          : "";
        const generatedBadge = item.generated && !item.occurrence_start
          ? `<span class="occurrence-badge" title="generated/read-only source file">generated</span>`
          : "";
        const statusCls = STATUS_CLASS[item.status] || "status-note";
        const statusLabel = STATUS_LABEL[item.status] || item.status;
        const typeCls = "type-" + (item.type || "N");
        const dueCls = itemDueSoonClass(item);
        const refLinks = buildRefLinksHtml(item.details);
        const parentInd = buildParentIndicator(item.details);
        const dueRel = buildDueRelLabel(item);
        const progressBadge = buildProgressBadge(item.details);
        const stableKey = itemStableKey(item);
        const fingerprint = itemFingerprint(item);
        nextFingerprints.set(stableKey, fingerprint);
        const node = document.createElement("button");
