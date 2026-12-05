    // ── Personal Context onboarding (#916 / #926) ────────────────
    const PERSONAL_CONTEXT_DOMAINS = ["profile", "preference", "skill", "goal", "project"];
    const PERSONAL_CONTEXT_LABELS = {
      profile: "Profile", preference: "Preferences", skill: "Skills",
      goal: "Goals", project: "Projects",
    };
    let personalContextPreviewRecords = [];
    let personalContextReadOnly = false;
    let personalContextLoadRevision = 0;
    const personalContextSelectedIds = new Set();

    function personalContextFactRow(domain = "profile", fact = "") {
      const options = PERSONAL_CONTEXT_DOMAINS.map(value =>
        `<option value="${value}"${value === domain ? " selected" : ""}>${t(PERSONAL_CONTEXT_LABELS[value])}</option>`
      ).join("");
      return `<div class="personal-context-fact-row">
        <label><span>${t("Domain")}</span><select class="personal-context-domain">${options}</select></label>
        <label class="personal-context-fact-input"><span>${t("Fact")}</span><input class="personal-context-fact" maxlength="500" value="${escapeHtml(fact)}" placeholder="${escapeHtml(t("One fact, for example: Prefers concise answers"))}" required></label>
        <button type="button" class="secondary personal-context-remove" onclick="removePersonalContextFact(this)">${t("Remove")}</button>
      </div>`;
    }

    function invalidatePersonalContextPreview() {
      personalContextPreviewRecords = [];
      const preview = document.getElementById("personal-context-preview");
      if (preview) preview.innerHTML = "";
      const feedback = document.getElementById("personal-context-feedback");
      if (feedback) feedback.textContent = "";
    }

    function addPersonalContextFact(domain = "profile", fact = "") {
      const container = document.getElementById("personal-context-facts");
      if (!container || container.children.length >= 25) return;
      container.insertAdjacentHTML("beforeend", personalContextFactRow(domain, fact));
      container.lastElementChild?.querySelector("input")?.focus();
      invalidatePersonalContextPreview();
    }

    function removePersonalContextFact(button) {
      const container = document.getElementById("personal-context-facts");
      button?.closest(".personal-context-fact-row")?.remove();
      if (container && !container.children.length) addPersonalContextFact();
      invalidatePersonalContextPreview();
    }

    function personalContextFactsFromForm() {
      return Array.from(document.querySelectorAll(".personal-context-fact-row"))
        .map(row => ({
          domain: row.querySelector(".personal-context-domain")?.value || "",
          fact: row.querySelector(".personal-context-fact")?.value.trim() || "",
        }))
        .filter(row => row.fact);
    }

    function personalContextTags(item) {
      return Array.isArray(item?.details?.tag) ? item.details.tag : [];
    }

    function personalContextListUrl(limit, offset) {
      const params = new URLSearchParams({limit, offset});
      const filter = document.getElementById("personal-context-filter")?.value;
      if (filter === "include-stale") params.set("include_stale", "true");
      if (filter === "stale-only") params.set("stale_only", "true");
      return `/api/personal-context?${params}`;
    }

    function changePersonalContextFilter() {
      clearPersonalContextSelection();
      return loadPersonalContext();
    }

    function renderPersonalContextCurrent(data) {
      const target = document.getElementById("personal-context-current");
      if (!target) return;
      target.setAttribute("aria-busy", "false");
      const items = data?.items || [];
      const counts = data?.currentness_counts || {current: 0, stale: 0};
      const countTarget = document.getElementById("personal-context-counts");
      if (countTarget) countTarget.innerHTML = `<span>${t("Current")}: <strong>${Number(counts.current) || 0}</strong></span><span>${t("Stale")}: <strong>${Number(counts.stale) || 0}</strong></span>`;
      const pagination = document.getElementById("personal-context-pagination");
      const loadMore = document.getElementById("personal-context-load-more");
      if (pagination) pagination.hidden = !data?.has_more;
      if (loadMore) loadMore.disabled = false;
      if (!items.length) {
        target.innerHTML = data?.stale_only
          ? `<div class="empty-state compact-empty"><div class="empty-title">${t("No records need review.")}</div></div>`
          : `<div class="empty-state compact-empty"><div class="empty-title">${t("No current Personal Context yet.")}</div><p>${t("Add a few explicit facts to give tools durable context.")}</p></div>`;
        updatePersonalContextSelectionUi();
        return;
      }
      const groups = PERSONAL_CONTEXT_DOMAINS.map(domain => ({
        label: PERSONAL_CONTEXT_LABELS[domain],
        rows: items.filter(item => personalContextTags(item).includes(domain)),
      }));
      groups.push({
        label: "Other context",
        rows: items.filter(item => !personalContextTags(item).some(tag => PERSONAL_CONTEXT_DOMAINS.includes(tag))),
      });
      target.innerHTML = groups.map(group => {
        const rows = group.rows;
        if (!rows.length) return "";
        return `<div class="personal-context-group"><h4>${t(group.label)} <span>${rows.length}</span></h4><ul data-no-i18n>${rows.map(row => {
          const selected = personalContextSelectedIds.has(row.id);
          const state = row.stale ? t("Stale") : t("Current");
          const policy = row.review_policy ? `<span class="personal-context-policy" title="${escapeHtml(row.review_policy.source || "")}">${escapeHtml(row.review_policy.mode === "never" ? t("No periodic review") : `${t("Review every")} ${row.review_policy.days} ${t("days")}`)}</span>` : "";
          const selection = personalContextReadOnly ? "" : `<label class="personal-context-select"><input type="checkbox" data-personal-context-select="${escapeHtml(row.id || "")}" ${selected ? "checked" : ""} onchange="togglePersonalContextSelection(this.dataset.personalContextSelect, this.checked)" aria-label="${escapeHtml(t("Select record"))}"></label>`;
          const actions = personalContextReadOnly ? "" : `<div class="personal-context-item-actions">${row.stale ? `<button type="button" class="secondary personal-context-reconfirm" data-personal-context-id="${escapeHtml(row.id || "")}" onclick="reconfirmPersonalContext(this.dataset.personalContextId)">${escapeHtml(t("Still correct"))}</button>` : ""}<button type="button" class="secondary" data-personal-context-id="${escapeHtml(row.id || "")}" onclick="setPersonalContextReviewPolicy(this.dataset.personalContextId, ${row.review_policy?.source === "record_override" ? "'inherit'" : "'never'"})">${escapeHtml(t(row.review_policy?.source === "record_override" ? "Use inherited review policy" : "No periodic review"))}</button>${personalContextReviewMenu(row.id)}</div>`;
          return `<li class="personal-context-item ${row.stale ? "personal-context-stale" : ""} ${selected ? "personal-context-item-selected" : ""}"><div class="personal-context-item-head">${selection}<span class="personal-context-item-title">${escapeHtml(row.title || "")}</span></div><div class="personal-context-item-meta"><span class="personal-context-state ${row.stale ? "personal-context-stale-badge" : ""}">${escapeHtml(state)}</span>${policy}</div>${actions}</li>`;
        }).join("")}</ul></div>`;
      }).join("") || `<div class="empty">${t("No current Personal Context yet.")}</div>`;
      updatePersonalContextSelectionUi();
    }

    function updatePersonalContextSelectionUi() {
      const count = personalContextSelectedIds.size;
      const toolbar = document.getElementById("personal-context-bulk-toolbar");
      const countTarget = document.getElementById("personal-context-selected-count");
      if (countTarget) countTarget.textContent = `${count} ${t("selected")}`;
      if (toolbar) toolbar.hidden = !count || personalContextReadOnly;
    }

    function togglePersonalContextSelection(itemId, selected) {
      if (!itemId) return;
      if (selected) personalContextSelectedIds.add(itemId);
      else personalContextSelectedIds.delete(itemId);
      document.querySelectorAll("[data-personal-context-select]").forEach(input => {
        if (input.dataset.personalContextSelect === itemId) input.closest(".personal-context-item")?.classList.toggle("personal-context-item-selected", selected);
      });
      updatePersonalContextSelectionUi();
    }

    function clearPersonalContextSelection() {
      personalContextSelectedIds.clear();
      document.querySelectorAll("[data-personal-context-select]").forEach(input => {
        input.checked = false;
        input.closest(".personal-context-item")?.classList.remove("personal-context-item-selected");
      });
      updatePersonalContextSelectionUi();
    }

    async function bulkReviewPersonalContext(action, validTo) {
      const ids = Array.from(personalContextSelectedIds);
      if (!ids.length || personalContextReadOnly) return;
      const feedback = document.getElementById("personal-context-feedback");
      if (feedback) feedback.textContent = t("Reviewing selected records…");
      try {
        const result = await api("/api/personal-context/bulk-review", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({ids, action, valid_to: validTo || undefined, expected_source_revision: personalContextSourceRevision()}),
        });
        result.results?.filter(row => row.status === "succeeded").forEach(row => personalContextSelectedIds.delete(row.id));
        const summary = `${t("Selected")}: ${result.selected}; ${t("Succeeded")}: ${result.succeeded}; ${t("Conflicted")}: ${result.conflicted}; ${t("Failed")}: ${result.failed}`;
        if (feedback) feedback.textContent = summary;
        await refreshLoadedPersonalContext();
        updatePersonalContextSelectionUi();
      } catch (error) {
        if (feedback) feedback.textContent = error.message;
      }
    }

    function bulkReconfirmPersonalContext() {
      if (typeof window !== "undefined" && window.confirm && !window.confirm(t("Reconfirm all selected records?"))) return;
      return bulkReviewPersonalContext("reconfirm");
    }

    function bulkExpirePersonalContext() {
      if (typeof window === "undefined" || !window.prompt) return;
      const validTo = window.prompt(t("Effective end date (YYYY-MM-DD):"));
      if (!validTo || !validTo.trim()) return;
      if (window.confirm && !window.confirm(t("End applicability for all selected records?"))) return;
      return bulkReviewPersonalContext("expire", validTo.trim());
    }

    // Progressive-disclosure review outcomes beyond plain reconfirm (#960):
    // Correct/Replace, Changed over time, No longer valid. "Review later"
    // has no control at all -- simply not opening/using this menu is that
    // outcome, and performs no mutation.
    function personalContextReviewMenu(itemId) {
      const id = escapeHtml(itemId || "");
      if (!id) return "";
      return `<details class="personal-context-review-menu" data-personal-context-id="${id}"><summary>${escapeHtml(t("Something changed…"))}</summary><div class="personal-context-review-actions"><button type="button" class="secondary" data-personal-context-id="${id}" onclick="correctPersonalContext(this.dataset.personalContextId)">${escapeHtml(t("Correct the record"))}</button><button type="button" class="secondary" data-personal-context-id="${id}" onclick="changePersonalContext(this.dataset.personalContextId)">${escapeHtml(t("Changed over time"))}</button><button type="button" class="secondary" data-personal-context-id="${id}" onclick="expirePersonalContext(this.dataset.personalContextId)">${escapeHtml(t("No longer valid"))}</button></div></details>`;
    }

    function personalContextSourceRevision() {
      const target = document.getElementById("personal-context-current");
      return target?.dataset.personalContextSourceRevision || "";
    }

    // Re-fetch exactly the range of records already loaded (never resetting
    // to the first page) so a single-record review action does not discard
    // pagination the user already expanded via Load more (#961).
    async function fetchPersonalContextRange(count, requestRevision) {
      const items = [];
      let offset = 0;
      let lastData = null;
      let remaining = Math.max(count, 1);
      while (remaining > 0) {
        const limit = Math.min(remaining, 100);
        const data = await api(personalContextListUrl(limit, offset));
        if (requestRevision !== personalContextLoadRevision) break;
        const batch = data.items || [];
        items.push(...batch);
        lastData = data;
        offset += batch.length;
        remaining -= batch.length;
        if (!batch.length || !data.has_more) break;
      }
      return {items, lastData};
    }

    async function refreshLoadedPersonalContext() {
      const current = document.getElementById("personal-context-current");
      const requestRevision = ++personalContextLoadRevision;
      const previousItems = JSON.parse(current?.dataset.personalContextItems || "[]");
      const loadedCount = previousItems.length || 100;
      const scrollY = typeof window !== "undefined" && window.scrollY;
      const openMenuIds = new Set(Array.from(current?.querySelectorAll(".personal-context-review-menu[open]") || [])
        .map(menu => menu.dataset.personalContextId).filter(Boolean));

      current?.setAttribute("aria-busy", "true");
      try {
        const {items, lastData} = await fetchPersonalContextRange(loadedCount, requestRevision);
        if (requestRevision !== personalContextLoadRevision) return;
        const data = {
          ...lastData,
          items,
          offset: 0,
          has_more: items.length < (lastData?.total_count ?? items.length),
        };
        if (current) {
          current.dataset.personalContextItems = JSON.stringify(items);
          current.dataset.personalContextSourceRevision = data.source_revision || "";
        }
        if (data.stale_only && personalContextSelectedIds.size) {
          const listed = new Set(items.map(row => row.id));
          for (const id of personalContextSelectedIds) {
            if (!listed.has(id)) personalContextSelectedIds.delete(id);
          }
        }
        renderPersonalContextCurrent(data);
        current?.querySelectorAll(".personal-context-review-menu").forEach(menu => {
          if (openMenuIds.has(menu.dataset.personalContextId)) menu.open = true;
        });
        if (typeof window !== "undefined" && window.scrollTo) window.scrollTo(0, scrollY || 0);
        return data;
      } finally {
        if (requestRevision === personalContextLoadRevision) {
          current?.setAttribute("aria-busy", "false");
          const button = document.getElementById("personal-context-load-more");
          if (button) button.disabled = false;
        }
      }
    }

    async function setPersonalContextReviewPolicy(itemId, mode) {
      if (!itemId || personalContextReadOnly) return;
      const feedback = document.getElementById("personal-context-feedback");
      try {
        await api(`/api/personal-context/${encodeURIComponent(itemId)}/review-policy`, {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({mode, expected_source_revision: personalContextSourceRevision()}),
        });
        await refreshLoadedPersonalContext();
        if (feedback) feedback.textContent = t("Review policy updated.");
      } catch (error) {
        if (feedback) feedback.textContent = error.message;
      }
    }

    async function reconfirmPersonalContext(itemId) {
      if (!itemId) return;
      const feedback = document.getElementById("personal-context-feedback");
      if (feedback) feedback.textContent = t("Reconfirming…");
      try {
        await api(`/api/personal-context/${encodeURIComponent(itemId)}/reconfirm`, {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({expected_source_revision: personalContextSourceRevision()}),
        });
        if (feedback) feedback.textContent = t("Reconfirmed.");
        await refreshLoadedPersonalContext();
      } catch (error) {
        if (feedback) feedback.textContent = error.message;
      }
    }

    async function expirePersonalContext(itemId) {
      if (!itemId) return;
      const feedback = document.getElementById("personal-context-feedback");
      if (feedback) feedback.textContent = t("Ending applicability…");
      try {
        await api(`/api/personal-context/${encodeURIComponent(itemId)}/expire`, {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({expected_source_revision: personalContextSourceRevision()}),
        });
        if (feedback) feedback.textContent = t("No longer valid.");
        await refreshLoadedPersonalContext();
      } catch (error) {
        if (feedback) feedback.textContent = error.message;
      }
    }

    async function changePersonalContext(itemId) {
      if (!itemId) return;
      const feedback = document.getElementById("personal-context-feedback");
      const replacementText = typeof window !== "undefined" && window.prompt
        ? window.prompt(t("What is true now?"))
        : "";
      if (!replacementText || !replacementText.trim()) return;
      const validFrom = typeof window !== "undefined" && window.prompt
        ? window.prompt(t("Effective from (YYYY-MM-DD, optional):")) || ""
        : "";
      if (feedback) feedback.textContent = t("Recording the change…");
      try {
        await api(`/api/personal-context/${encodeURIComponent(itemId)}/change`, {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({
            expected_source_revision: personalContextSourceRevision(),
            replacement_text: replacementText.trim(),
            valid_from: validFrom.trim() || undefined,
          }),
        });
        if (feedback) feedback.textContent = t("Changed over time.");
        await refreshLoadedPersonalContext();
      } catch (error) {
        if (feedback) feedback.textContent = error.message;
      }
    }

    async function correctPersonalContext(itemId) {
      if (!itemId) return;
      const feedback = document.getElementById("personal-context-feedback");
      const replacementText = typeof window !== "undefined" && window.prompt
        ? window.prompt(t("What should this record have said?"))
        : "";
      if (!replacementText || !replacementText.trim()) return;
      if (feedback) feedback.textContent = t("Correcting…");
      try {
        await api(`/api/personal-context/${encodeURIComponent(itemId)}/correct`, {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({
            expected_source_revision: personalContextSourceRevision(),
            replacement_text: replacementText.trim(),
          }),
        });
        if (feedback) feedback.textContent = t("Corrected.");
        await refreshLoadedPersonalContext();
      } catch (error) {
        if (feedback) feedback.textContent = error.message;
      }
    }

    async function loadMorePersonalContext() {
      const button = document.getElementById("personal-context-load-more");
      const current = document.getElementById("personal-context-current");
      if (!current || current.getAttribute("aria-busy") === "true" || button?.disabled) return;
      if (button) button.disabled = true;
      const requestRevision = personalContextLoadRevision;
      const existing = JSON.parse(current.dataset.personalContextItems || "[]");
      try {
        const data = await api(personalContextListUrl(100, existing.length));
        if (requestRevision !== personalContextLoadRevision) return;
        data.items = existing.concat(data.items || []);
        current.dataset.personalContextItems = JSON.stringify(data.items);
        renderPersonalContextCurrent(data);
      } catch (error) {
        if (requestRevision !== personalContextLoadRevision) return;
        if (button) button.disabled = false;
        const feedback = document.getElementById("personal-context-feedback");
        if (feedback) feedback.textContent = error.message;
      }
    }

    async function loadPersonalContext() {
      const requestRevision = ++personalContextLoadRevision;
      const target = document.getElementById("personal-context-current");
      const pagination = document.getElementById("personal-context-pagination");
      if (pagination) pagination.hidden = true;
      if (target) {
        target.setAttribute("aria-busy", "true");
        target.innerHTML = `<div class="empty">${t("Loading…")}</div>`;
        target.dataset.personalContextItems = "[]";
        target.dataset.personalContextSourceRevision = "";
      }
      try {
        const [data, health] = await Promise.all([
          api(personalContextListUrl(100, 0)),
          api("/api/health").catch(() => ({})),
        ]);
        if (requestRevision !== personalContextLoadRevision) return;
        personalContextReadOnly = !!health.read_only;
        renderPersonalContextCurrent(data);
        if (target) {
          target.dataset.personalContextItems = JSON.stringify(data.items || []);
          target.dataset.personalContextSourceRevision = data.source_revision || "";
        }
        const save = document.getElementById("personal-context-save-btn");
        if (save) save.disabled = personalContextReadOnly;
        if (personalContextReadOnly) {
          const feedback = document.getElementById("personal-context-feedback");
          if (feedback) feedback.textContent = t("Read-only mode: you can review and preview, but cannot save.");
        }
      } catch (error) {
        if (requestRevision !== personalContextLoadRevision) return;
        if (target) {
          target.setAttribute("aria-busy", "false");
          target.innerHTML = `<div class="empty error">${escapeHtml(error.message)}</div>`;
        }
      }
    }

    function renderPersonalContextPreview(records) {
      const target = document.getElementById("personal-context-preview");
      if (!target) return;
      target.innerHTML = `<h4>${t("Exact records to save")}</h4><ol data-no-i18n>${records.map(record => `<li><code>${escapeHtml(record.line)}</code></li>`).join("")}</ol>` +
        `<button id="personal-context-save-btn" type="button" onclick="savePersonalContext()"${personalContextReadOnly ? " disabled" : ""}>${t("Save records")}</button>`;
    }

    async function previewPersonalContext() {
      const feedback = document.getElementById("personal-context-feedback");
      if (feedback) feedback.textContent = "";
      const facts = personalContextFactsFromForm();
      if (!facts.length) {
        if (feedback) feedback.textContent = t("Add at least one fact before previewing.");
        document.querySelector(".personal-context-fact")?.focus();
        return;
      }
      try {
        const result = await api("/api/personal-context/preview", {
          method: "POST", headers: {"Content-Type": "application/json"},
          body: JSON.stringify({facts}),
        });
        personalContextPreviewRecords = result.records || [];
        renderPersonalContextPreview(personalContextPreviewRecords);
      } catch (error) {
        if (feedback) feedback.textContent = `${t("Preview failed:")} ${error.message}`;
      }
    }

    async function savePersonalContextRecords(records, createRecord, onSaved) {
      let savedCount = 0;
      for (let index = 0; index < records.length; index += 1) {
        try {
          await createRecord(records[index].payload);
          savedCount += 1;
          if (onSaved) onSaved(records[index], savedCount);
        } catch (error) {
          error.savedCount = savedCount;
          error.remainingRecords = records.slice(index);
          throw error;
        }
      }
      return {savedCount, remainingRecords: []};
    }

    function replacePersonalContextFacts(records) {
      const container = document.getElementById("personal-context-facts");
      if (!container) return;
      container.innerHTML = records.length
        ? records.map(record => personalContextFactRow(record.domain, record.fact)).join("")
        : personalContextFactRow();
    }

    async function savePersonalContext() {
      if (personalContextReadOnly || !personalContextPreviewRecords.length) return;
      const feedback = document.getElementById("personal-context-feedback");
      const save = document.getElementById("personal-context-save-btn");
      if (save) save.disabled = true;
      const original = personalContextPreviewRecords.slice();
      try {
        await savePersonalContextRecords(
          original,
          payload => api("/api/items", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)}),
          (_record, count) => { if (feedback) feedback.textContent = `${count} / ${original.length} ${t("saved")}`; },
        );
        personalContextPreviewRecords = [];
        replacePersonalContextFacts([]);
        document.getElementById("personal-context-preview").innerHTML = "";
        if (feedback) feedback.textContent = t("All records saved.");
        await loadPersonalContext();
      } catch (error) {
        personalContextPreviewRecords = error.remainingRecords || original;
        replacePersonalContextFacts(personalContextPreviewRecords);
        renderPersonalContextPreview(personalContextPreviewRecords);
        if (feedback) feedback.textContent = `${t("saved; failed; remaining")}: ${error.savedCount || 0}; 1; ${personalContextPreviewRecords.length}. ${t("Remaining facts were not saved and are still editable.")} ${error.message}`;
      }
    }

    document.addEventListener("DOMContentLoaded", () => {
      const facts = document.getElementById("personal-context-facts");
      if (facts && !facts.children.length) facts.innerHTML = personalContextFactRow();
      facts?.addEventListener("input", invalidatePersonalContextPreview);
      facts?.addEventListener("change", invalidatePersonalContextPreview);
    });
