      } catch(e) {
        showToast("Import error: " + e.message, "error");
      }
    }

    // All bulk handlers live at page scope; CSS displays modals only with .open.
    let bulkPreviewRevision = 0;
    let bulkPreviewText = "";
    let bulkPreviewBinding = null;
    let bulkSavePending = false;
    let bulkLastFocused = null;

    function invalidateBulkPreview() {
      ++bulkPreviewRevision;
      bulkPreviewText = "";
      bulkPreviewBinding = null;
      const add = document.getElementById("bulk-input-add");
      if (add) add.disabled = true;
      const preview = document.getElementById("bulk-input-preview");
      if (preview) preview.textContent = t("Input changed. Preview again before Add all.");
    }

    function openBulkInput() {
      const modal = document.getElementById("bulk-input-modal");
      if (!modal) return;
      bulkLastFocused = document.activeElement;
      invalidateBulkPreview();
      modal.hidden = false;
      modal.classList.add("open");
      document.body.classList.add("modal-open");
      document.getElementById("bulk-input-text")?.focus();
    }

    function closeBulkInput() {
      if (bulkSavePending) return;
      const modal = document.getElementById("bulk-input-modal");
      if (!modal) return;
      invalidateBulkPreview();
      stopBulkQrCamera();
      modal.classList.remove("open");
      modal.hidden = true;
      if (!document.querySelector(".modal-backdrop.open")) {
        document.body.classList.remove("modal-open");
      }
      bulkLastFocused?.focus?.();
      bulkLastFocused = null;
    }

    function renderBulkReview(root, data, text) {
      root.textContent = "";
      const summary = document.createElement("p");
      summary.textContent = t("Workspace review") + ": " + data.item_count + " " + t("Records") +
        ", " + (data.diagnostics || []).filter(d => d.severity === "error").length + " " + t("Errors") +
        ", " + (data.diagnostics || []).filter(d => d.severity === "warning").length + " " + t("Warnings");
      root.appendChild(summary);
      const section = (label, content) => {
        const details = document.createElement("details");
        const heading = document.createElement("summary");
        heading.textContent = label;
        const body = document.createElement("pre");
        body.style.whiteSpace = "pre-wrap";
        body.style.overflowWrap = "anywhere";
        body.textContent = content;
        details.appendChild(heading);
        details.appendChild(body);
        root.appendChild(details);
      };
      section(t("Original input"), text);
      (data.items || []).forEach((item, index) => {
        section("#" + (index + 1) + " " + item.title, JSON.stringify({
          status: item.status, type: item.type, title: item.title,
          details: item.details, text: item.text,
        }, null, 2));
      });
      section(t("Diagnostics"), (data.diagnostics || []).map(d =>
        d.severity + " " + d.code + " [" + d.scope + " " + (d.source || "") +
        (d.line ? ":" + d.line : "") + "] " + d.message).join("\n") || t("No diagnostics"));
      const scope = data.review_scope || {};
      section(t("Review coverage"), t("Sources") + ": " + (scope.source_count || 0) +
        "\n" + t("Omitted proposed records") + ": " + (scope.omitted_records || 0) +
        "\n" + t("Omitted diagnostics") + ": " + (scope.omitted_diagnostics || 0) +
        "\n" + t("Only configured server sources are checked. External config edits require a server reload."));
      const note = document.createElement("p");
      note.textContent = t("Review meaning manually. Saving rechecks this workspace; other sources can still change after the final snapshot.");
      root.appendChild(note);
    }

    async function previewBulkInput() {
      if (bulkSavePending) return;
      const input = document.getElementById("bulk-input-text");
      const root = document.getElementById("bulk-input-preview");
      if (!input || !root) return;
      const text = input.value;
      invalidateBulkPreview();
      const revision = bulkPreviewRevision;
      if (!text.trim()) { root.textContent = t("Paste at least one life.txt record."); return; }
      if (new TextEncoder().encode(text).length > 512 * 1024) {
        root.textContent = t("Batch input is limited to 512 KiB.");
        return;
      }
      root.textContent = t("Checking…");
      try {
        const data = await api("/api/items/preview", {
          method: "POST", headers: {"Content-Type":"application/json"},
          body: JSON.stringify({text: text}),
        });
        if (revision !== bulkPreviewRevision || input.value !== text) return;
        const diagnostics = data.diagnostics || [];
        const errors = diagnostics.filter(d => d.severity === "error");
        const count = Number(data.item_count || 0);
        renderBulkReview(root, data, text);
        if (!data.ok || errors.length || !count || count > 500) {
          root.appendChild(document.createTextNode(t("Correct the errors and preview again; warnings alone do not block saving.")));
          return;
        }
        if (!data.context_token || !data.source_revision ||
            !["fixed_paths", "checked_manifest"].includes(data.review_scope?.context)) {
          root.appendChild(document.createTextNode(t("Workspace review unavailable; preview again before saving.")));
          return;
        }
        if (data.read_only) {
          root.appendChild(document.createTextNode(t("Read-only workspace: preview only.")));
          return;
        }
        bulkPreviewBinding = {text, token: data.context_token, sourceRevision: data.source_revision};
        bulkPreviewText = text;
        root.appendChild(document.createTextNode(t("Review the meaning, then choose Add all.")));
        document.getElementById("bulk-input-add").disabled = false;
      } catch (error) {
        if (revision === bulkPreviewRevision) {
          root.textContent = bulkContextRecovery(error.detail?.reason, false);
        }
      }
    }

    function bulkContextRecovery(reason, noSave = true) {
      const message = reason === "source_resolution_required" ?
        t("The write file must be one of the files being read. Fix the server configuration, restart the server, then preview and review again.") :
        ["source_membership_changed", "manifest_unavailable"].includes(reason) ?
        t("The files being read do not match the configuration. Restart the server with the current configuration, then preview and review again.") :
        reason === "source_unavailable" ?
        t("A workspace source is unavailable. Check the sources, then preview and review again.") :
        reason === "snapshot_unstable" ?
        t("Workspace changed during review. Wait for edits to finish, then preview and review again.") :
        t("Workspace or input changed, or review is unavailable. Preview and review again before adding.");
      return (noSave ? t("Nothing was saved.") + " " : "") + message;
    }

    function bulkSaveRecovery(error) {
      const code = error.detail?.error || error.code;
      if (error.status === 409 && code === "CONTEXT_CHANGED") return bulkContextRecovery(error.detail?.reason);
      if (code === "UNSUPPORTED_FORMAT_VERSION" || code === "UNSUPPORTED_FORMAT") return t("Workspace or input Format is unsupported. Nothing was saved. Migrate it, then preview again.");
      if (error.status === 409 && code === "CONFLICT") return t("Writable file changed. Nothing was saved. Preview and review again before retrying.");
      if (code === "CLOCK_SKEW" || code === "CLIENT_TIME_REQUIRED") return t("Browser clock check failed. Nothing was saved. Check device time and preview again.");
      if (error.status === 403) return t("Read-only workspace: nothing was saved. Preview remains available.");
      if (error.status === 422 && code === "DUPLICATE_ID") return t("Duplicate IDs: nothing was saved. Correct the IDs, then preview again.");
      if (error.status === 422) return t("Syntax or validation errors: nothing was saved. Correct the input, then preview again.");
      if (error.status === 413) return t("Batch exceeds the 512 KiB limit. Nothing was saved. Reduce the input and preview again.");
      if (error.status === 428 || code === "CONTEXT_TOKEN_INVALID") return t("Review or revision is unavailable. Nothing was saved. Refresh the page and preview again.");
      return t("Save outcome uncertain. Inspect Items and IDs before previewing and retrying to avoid duplicates.");
    }

    async function addAllBulkInput() {
      const input = document.getElementById("bulk-input-text");
      const add = document.getElementById("bulk-input-add");
      if (bulkSavePending || !input || !add || add.disabled) return;
      const binding = bulkPreviewBinding;
      const revision = bulkPreviewRevision;
      if (!binding || !bulkPreviewText || input.value !== binding.text) {
        invalidateBulkPreview();
        showToast(t("Input changed. Preview again before saving."), "warning");
        return;
      }
      if (!window.confirm(t("Add all previewed records? This writes to life.txt."))) return;
      if (input.value !== binding.text || revision !== bulkPreviewRevision) {
        invalidateBulkPreview();
        return;
      }
      bulkSavePending = true;
      input.disabled = true;
      add.disabled = true;
      try {
        const result = await api("/api/items/batch", {
          method: "POST", headers:{"Content-Type":"application/json", "If-Match": binding.sourceRevision},
          body:JSON.stringify({
            text: binding.text, context_token: binding.token, expected_source_revision: binding.sourceRevision,
          }),
        });
        if (!result.ok || !result.saved) throw new Error("Save result is uncertain.");
        showToast(t("Added " + result.saved + " record(s)."), "success");
        input.value = "";
        bulkSavePending = false;
        input.disabled = false;
        closeBulkInput();
        try { await loadItems(); }
        catch (_) { showToast(t("Records saved. Items could not refresh; refresh Items to inspect the result."), "warning"); }
      } catch (error) {
        bulkSavePending = false;
        input.disabled = false;
        // On any failure require fresh review, never silently resend.
        invalidateBulkPreview();
        const message = bulkSaveRecovery(error);
        const root = document.getElementById("bulk-input-preview");
        if (root) root.textContent = message;
        showToast(message, "error");
      }
    }

    document.addEventListener("keydown", event => {
      const modal = document.getElementById("bulk-input-modal");
      if (event.key === "Escape" && modal && !modal.hidden && !bulkSavePending) {
        event.preventDefault();
        closeBulkInput();
      }
    });

    // ── Dark mode ─────────────────────────────────────────────────
    (function initDarkMode() {
      const stored = localStorage.getItem("lifetxt_dark");
      const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
      const urlTheme = new URLSearchParams(location.search).get("theme");
      const dark = urlTheme
        ? urlTheme === "dark"
        : (stored !== null ? stored === "1" : prefersDark);
      if (dark) document.documentElement.setAttribute("data-theme", "dark");
      const btn = document.getElementById("dark-btn");
      if (btn) btn.textContent = dark ? "☀️" : "🌙";
      // Auto-follow OS theme when user has not explicitly set a preference
      window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function(ev) {
        if (localStorage.getItem("lifetxt_dark") !== null) return;
        const wantsDark = ev.matches;
        if (wantsDark) document.documentElement.setAttribute("data-theme", "dark");
        else document.documentElement.removeAttribute("data-theme");
        const b = document.getElementById("dark-btn");
        if (b) b.textContent = wantsDark ? "☀️" : "🌙";
      });
    })();
    function toggleDarkMode() {
      const isDark = document.documentElement.getAttribute("data-theme") === "dark";
      if (isDark) {
        document.documentElement.removeAttribute("data-theme");
        localStorage.setItem("lifetxt_dark", "0");
      } else {
        document.documentElement.setAttribute("data-theme", "dark");
        localStorage.setItem("lifetxt_dark", "1");
      }
      const btn = document.getElementById("dark-btn");
      if (btn) btn.textContent = !isDark ? "☀️" : "🌙";
    }

    // ── High contrast + reduced motion (accessibility) ────────────
    function _syncA11yButtons() {
      const hc = document.documentElement.getAttribute("data-contrast") === "high";
      const rm = document.body.classList.contains("reduce-motion");
      const hcBtn = document.getElementById("contrast-btn");
      if (hcBtn) { hcBtn.classList.toggle("btn-active", hc); hcBtn.setAttribute("aria-pressed", hc ? "true" : "false"); }
      const rmBtn = document.getElementById("motion-btn");
      if (rmBtn) { rmBtn.classList.toggle("btn-active", rm); rmBtn.setAttribute("aria-pressed", rm ? "true" : "false"); }
    }
    function applyHighContrast(on) {
      if (on) document.documentElement.setAttribute("data-contrast", "high");
      else document.documentElement.removeAttribute("data-contrast");
      _syncA11yButtons();
    }
    function applyReducedMotion(on) {
      document.body.classList.toggle("reduce-motion", !!on);
      _syncA11yButtons();
      _syncKioskScrollButton();
    }
    function initAccessibilityPrefs() {
      const params = new URLSearchParams(location.search);
      // Precedence: explicit URL param > stored user choice > config default.
      const urlContrast = (params.get("contrast") || "").toLowerCase();
      let hc;
      if (urlContrast) hc = urlContrast === "high" || urlContrast === "1";
      else {
        const stored = localStorage.getItem("lifetxt_contrast");
        hc = stored !== null ? stored === "1" : !!(appConfig?.web?.high_contrast);
      }
      applyHighContrast(hc);
      const urlMotion = (params.get("motion") || "").toLowerCase();
      let rm;
      if (urlMotion) rm = urlMotion === "reduce" || urlMotion === "1";
      else {
        const stored = localStorage.getItem("lifetxt_motion");
        rm = stored !== null ? stored === "1" : !!(appConfig?.web?.reduced_motion);
      }
      applyReducedMotion(rm);
    }
    function toggleHighContrast() {
      const on = document.documentElement.getAttribute("data-contrast") !== "high";
      try { localStorage.setItem("lifetxt_contrast", on ? "1" : "0"); } catch(_) {}
      applyHighContrast(on);
      showToast(on ? "High contrast on." : "High contrast off.", "info", 1600);
    }
    function toggleReducedMotion() {
      const on = !document.body.classList.contains("reduce-motion");
      try { localStorage.setItem("lifetxt_motion", on ? "1" : "0"); } catch(_) {}
      applyReducedMotion(on);
      showToast(on ? "Reduced motion on." : "Reduced motion off.", "info", 1600);
    }

    // ── Density toggle (comfortable / compact) ────────────────────
    function _applyDensity(compact) {
      document.body.classList.toggle("density-compact", compact);
      const btn = document.getElementById("density-btn");
      if (btn) btn.classList.toggle("btn-active", compact);
    }
    function toggleDensity() {
      const compact = !document.body.classList.contains("density-compact");
      try { localStorage.setItem("lifetxt_density", compact ? "compact" : "comfortable"); } catch(_) {}
      _applyDensity(compact);
      showToast(compact ? "Compact density." : "Comfortable density.", "info", 1800);
    }
    document.addEventListener("DOMContentLoaded", () => {
      let stored = "";
      try { stored = localStorage.getItem("lifetxt_density") || ""; } catch(_) {}
      if (stored === "compact") _applyDensity(true);
    });

    // Native details hides closed content even when its child has display:flex.
    function setupItemsFilterDisclosure() {
      const disclosure = document.getElementById("items-filter-disclosure");
      if (!disclosure) return;
      const compact = window.matchMedia("(max-width: 680px)");
      const sync = () => { disclosure.open = !compact.matches; };
      sync();
      compact.addEventListener("change", sync);
    }
    setupItemsFilterDisclosure();

    // ── Back-to-top button ────────────────────────────────────────
    window.addEventListener("scroll", () => {
      const btn = document.getElementById("back-to-top");
      if (btn) btn.classList.toggle("visible", window.scrollY > 400);
    }, {passive: true});

    // ── Clear view preset ─────────────────────────────────────────

    // ── Drawer: copy ID to clipboard ──────────────────────────────
    function writeClipboardText(text, onSuccess, onFailure) {
      const succeed = () => { if (onSuccess) onSuccess(); };
      const fail = () => { if (onFailure) onFailure(); };
      if (typeof navigator !== "undefined" && navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(String(text)).then(succeed, () => {
          if (!_legacyCopyText(text)) fail(); else succeed();
        });
        return;
      }
      if (!_legacyCopyText(text)) fail(); else succeed();
    }
    function _legacyCopyText(text) {
      if (typeof document === "undefined" || !document.createElement || !document.body || !document.body.appendChild) return false;
      const textarea = document.createElement("textarea");
      textarea.value = String(text);
      textarea.setAttribute("readonly", "");
      textarea.style.position = "fixed";
      textarea.style.opacity = "0";
      document.body.appendChild(textarea);
      textarea.select();
      let copied = false;
      try { copied = document.execCommand("copy"); } catch (_) { copied = false; }
      if (textarea.remove) textarea.remove();
      else textarea.parentNode?.removeChild(textarea);
      return copied;
    }
    function drawerCopyId() {
      if (!drawerItem) return;
      const idKey = (appConfig?.ids?.key) || "id";
      const idVal = drawerItem?.details?.[idKey]?.[0] || drawerItem?.id || "";
      if (!idVal) { showToast("No ID on this item.", "error"); return; }
      writeClipboardText(String(idVal), () => showToast("Copied: " + idVal, "success"), () => showToast("Copy failed.", "error"));
    }

    // ── Drawer: copy as Markdown ───────────────────────────────────
    function drawerCopyMarkdown() {
      if (!drawerItem) return;
      const item = drawerItem;
      const tick = item.status === "[x]" ? "x" : item.status === "[-]" ? "-" : " ";
      const due = item?.details?.due?.[0] ? ` — due: ${item.details.due[0]}` : "";
      const proj = item?.details?.project?.[0] ? ` — project: ${item.details.project[0]}` : "";
      const tags = (item?.details?.tag || []).map(t => `#${t}`).join(" ");
      const md = `- [${tick}] ${item.title}${due}${proj}${tags ? " " + tags : ""}`;
      writeClipboardText(md, () => showToast("Copied as Markdown.", "success"), () => showToast("Copy failed.", "error"));
    }

    // ── Share: canonical record deep link (#839) ───────────────────
    // Builds the same URL #838's ?id=/?line= deep-link loading resolves
    // back to, using URL/URLSearchParams rather than manual string
    // concatenation so the current origin/base path and any unrelated
    // existing query parameters are preserved. Prefers the stable
    // canonical id: over the line number, since a line shifts whenever
    // the file changes above it.
    function buildItemDeepLink(item) {
      const itemId = _drawerIdFor(item);
      const url = new URL(location.href);
      url.searchParams.delete("id");
      url.searchParams.delete("line");
      if (itemId) url.searchParams.set("id", itemId);
      else if (item?.line != null) url.searchParams.set("line", String(item.line));
      else return null;
      return {url: url.toString(), label: itemId ? ("id=" + itemId) : ("line=" + item.line)};
    }
    function copyItemDeepLink(item) {
      const built = item ? buildItemDeepLink(item) : null;
      if (!built) { showToast("No record selected.", "error"); return; }
      const announce = (ok) => {
        if (ok) showToast(t("Link copied:") + " " + built.label, "success");
        else showToast(t("Copy failed. Select and copy manually:") + " " + built.url, "error", 8000);
      };
      writeClipboardText(built.url, () => announce(true), () => announce(false));
    }
    function drawerShareLink() { copyItemDeepLink(drawerItem); }

    // Browser-side representation of #840's authoritative formatter. Using
    // encodeURIComponent for the single path segment matches Python's
    // quote(..., safe="") contract for supported canonical ids.
    function buildStableItemLink(item) {
      const itemId = _drawerIdFor(item);
      if (!itemId) return null;
      const encoded = encodeURIComponent(itemId).replace(/[!'()*]/g, ch =>
        "%" + ch.charCodeAt(0).toString(16).toUpperCase()
      );
      return "lifetxt://item/" + encoded;
    }
    function drawerCopyStableLink() {
      const link = buildStableItemLink(drawerItem);
      if (!link) { showToast(t("This record has no canonical ID."), "error"); return; }
      const announce = (ok) => {
        if (ok) showToast(t("Stable link copied:") + " " + link, "success");
        else showToast(t("Copy failed. Select and copy manually:") + " " + link, "error", 8000);
      };
      writeClipboardText(link, () => announce(true), () => announce(false));
    }

    // ── Context menu: copy line number + share link ───────────────
    function ctxCopyLineNumber() {
      const t = ctxTarget; closeCtxMenu();
      if (!t) return;
      navigator.clipboard.writeText(String(t.line)).then(
        () => showToast("Line " + t.line + " copied.", "success"),
        () => showToast("Copy failed.", "error")
      );
    }
    function ctxShareLink() {
      const t = ctxTarget; closeCtxMenu();
      copyItemDeepLink(t);
    }

    // ── Agenda: blocked-item filter (all / only / hide) ───────────
    function agendaBlockedMode() {
      return firstParam(query(), ["agenda_blocked"], "");
    }
    function _syncAgendaBlockedBtn(mode) {
      const btn = document.getElementById("agenda-blocked-btn");
      if (!btn) return;
      btn.textContent = mode === "only" ? "⚡ Only" : mode === "hide" ? "⚡ Hidden" : "⚡ All";
      btn.classList.toggle("active", !!mode);
    }
    function toggleAgendaBlocked() {
      const modes = ["", "only", "hide"];
      const next = modes[(modes.indexOf(agendaBlockedMode()) + 1) % modes.length];
      const params = query();
      if (next) params.set("agenda_blocked", next);
      else params.delete("agenda_blocked");
      history.replaceState(null, "", `${location.pathname}${params.toString() ? "?" + params.toString() : ""}`);
      loadAgenda();
    }

    // ── Agenda: "view all" — set agenda_limit to 0 ───────────────
    function setAgendaLimit(n) {
      const params = query();
      if (!Number.isFinite(n) || n === 8) params.delete("agenda_limit");
      else params.set("agenda_limit", String(Math.max(0, n)));
      history.replaceState(null, "", `${location.pathname}?${params.toString()}`);
      loadAgenda();
    }

    // ── Context menu ──────────────────────────────────────────────
    let ctxTarget = null;
    function openCtxMenu(e, item) {
      e.preventDefault();
      ctxTarget = item;
      const menu = document.getElementById("ctx-menu");
      if (!menu) return;
      menu.style.display = "";
      menu.style.left = Math.min(e.clientX, window.innerWidth - 170) + "px";
      menu.style.top = Math.min(e.clientY, window.innerHeight - 160) + "px";
      const doneEl = document.getElementById("ctx-done");
      if (doneEl) doneEl.style.display = (item?.editable && !["[x]","[-]"].includes(item?.status)) ? "" : "none";
    }
    function closeCtxMenu() {
      const menu = document.getElementById("ctx-menu");
      if (menu) menu.style.display = "none";
      ctxTarget = null;
    }
    document.addEventListener("click", function(e) {
      const menu = document.getElementById("ctx-menu");
      if (menu && !menu.contains(e.target)) closeCtxMenu();
    });
    document.addEventListener("contextmenu", function(e) {
      // Close menu if right-clicking outside of an item row
      if (!e.target.closest(".item")) closeCtxMenu();
    });
    document.addEventListener("keydown", function(e) { if (e.key === "Escape") closeCtxMenu(); }, true);
    async function ctxMarkDone() {
      const t = ctxTarget; closeCtxMenu();
      if (!t || !t.editable) return;
      const prevPayload = {status: t.status, type: t.type, title: t.title, details: t.details || {}};
      try {
        await api(`/api/items/${t.line}`, {
          method: "PUT",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({...prevPayload, status: "[x]"}),
        });
        registerUndo("Marked done.", async () => {
          await api(`/api/items/${t.line}`, {
            method: "PUT",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify(prevPayload),
          });
        });
        await refreshAll();
      } catch(e) {
        showToast("Failed: " + e.message, "error");
      }
    }
    function ctxCopyTitle() {
      const t = ctxTarget; closeCtxMenu();
      if (!t) return;
      navigator.clipboard.writeText(t.title || "").then(
        () => showToast("Copied: " + (t.title || ""), "success"),
        () => showToast("Copy failed.", "error")
      );
    }
    function ctxCopyId() {
      const t = ctxTarget; closeCtxMenu();
      if (!t) return;
      const idKey = appConfig?.ids?.key || "id";
      const idVal = t?.details?.[idKey]?.[0] || t?.id || "";
      if (!idVal) { showToast("No ID on this item.", "error"); return; }
      navigator.clipboard.writeText(String(idVal)).then(
        () => showToast("Copied: " + idVal, "success"),
        () => showToast("Copy failed.", "error")
      );
    }
    function ctxOpenDrawer() {
      const t = ctxTarget; closeCtxMenu();
      if (t) openDrawer(t);
    }
    function ctxEdit() {
      const t = ctxTarget; closeCtxMenu();
      if (!t) return;
      selectItem(t);
      openEditorModal();
    }
    function ctxDuplicate() {
      const t = ctxTarget; closeCtxMenu();
      if (!t) return;
      openEditorModal();
      document.getElementById("edit-status").value = "[ ]";
      document.getElementById("edit-type").value = t.type || "T";
      document.getElementById("edit-title").value = t.title || "";
      document.getElementById("edit-details").value = detailsToText(t.details || {});
      selectedItem = null;
      document.getElementById("editor-heading").textContent = "New Record (duplicate)";
      document.getElementById("save-button").textContent = "Create";
      document.getElementById("delete-button").disabled = true;
      updateTypeHints(t.type || "T");
      setEditorDisabled(false);
      document.getElementById("edit-title").focus();
      showToast("Duplicated — edit and save to create.", "info");
    }
    function ctxShowRawPath() {
      const t = ctxTarget; closeCtxMenu();
      if (!t) return;
      const path = t.source || "(unknown source)";
      showToast("File: " + path, "info", 5000);
    }

    // ── Jump to line number ───────────────────────────────────────
    function jumpToLine() {
      const n = prompt("Go to line number:");
      if (!n || !n.trim()) return;
      const lineNum = parseInt(n.trim(), 10);
      if (!isNaN(lineNum)) openItemByLine(lineNum);
    }
    async function openItemByLine(lineNum, urlMode = "push") {
      try {
        const data = await api(`/api/items/${lineNum}`);
        if (data?.item) { openDrawer(data.item, urlMode); selectItem(data.item); }
        else showToast("No item at line " + lineNum, "error");
      } catch(e) { showToast("Line " + lineNum + ": " + e.message, "error"); }
    }

    // Use the ID-only route so a numeric ID cannot be read as a line number.
    async function openItemById(itemId, urlMode = "push") {
      try {
        const data = await api(`/api/items/id/${encodeURIComponent(itemId)}`, {cache: "no-store"});
        if (data?.item) { openDrawer(data.item, urlMode); selectItem(data.item); }
        else showToast(`No record found for id "${itemId}".`, "error");
      } catch(e) {
        const status = Number(e?.status);
        if (status === 404) showToast(`No record found for id "${itemId}".`, "error");
        else showToast(`Could not load id "${itemId}": ` + (e.message || e), "error");
      }
    }

    // Restore (or close) the drawer to match the current ?id=/?line=
    // state after Back/Forward navigation (#838). The URL is already
    // correct at this point (the browser just restored it), so drawer
    // updates here must never themselves push/replace history.
    function syncDrawerFromUrl() {
      const params = query();
      const idParam = params.get("id");
      const lineParam = params.get("line");
      if (idParam) {
        if (_drawerIdFor(drawerItem || {}) !== idParam) openItemById(idParam, "none");
        return;
      }
      if (lineParam) {
        const lineNum = parseInt(lineParam, 10);
        if (!isNaN(lineNum) && (!drawerItem || drawerItem.line !== lineNum)) {
          openItemByLine(lineNum, "none");
        }
        return;
      }
      if (drawerItem) closeDrawer("none");
    }

    // ── Inline completion ─────────────────────────────────────────
    //
    // One widget serves every input that completes. A field supplies a
    // *resolver* that looks at the text and the caret and answers "what is
    // being typed right now" as {kind, prefix, start, end}; the widget owns
    // fetching, ranking display, keyboard handling, and replacement.
    //
    // Candidates come from /api/complete, which reads the same life.txt the
    // shell completion and the TUI read, so all three agree.

    const CPL_STATIC = {
      // Date words the shorthand accepts. These are grammar, not file
      // content, so they never need a round trip.
      date: ["today", "tomorrow", "yesterday", "monday", "tuesday", "wednesday",
             "thursday", "friday", "saturday", "sunday", "next_monday",
             "next_tuesday", "next_wednesday", "next_thursday", "next_friday",
             "next_saturday", "next_sunday", "next_week",
             "+1d", "+3d", "+1w", "-1w", "+1m", "+1y"],
    };

    let _cplPop = null;
    let _cplState = null;
    let _cplSeq = 0;

    function cplPopup() {
      if (_cplPop) return _cplPop;
      _cplPop = document.createElement("div");
      _cplPop.className = "cpl-pop";
      _cplPop.setAttribute("role", "listbox");
      _cplPop.setAttribute("data-no-i18n", "");
      document.body.appendChild(_cplPop);
      return _cplPop;
    }

    function cplClose() {
      const pop = cplPopup();
      pop.classList.remove("open");
      pop.innerHTML = "";
      if (_cplState) _cplState.items = [];
    }

    function cplIsOpen() {
      return cplPopup().classList.contains("open");
    }

    async function cplFetch(kind, prefix) {
      if (CPL_STATIC[kind]) {
        const needle = String(prefix || "").toLowerCase();
        return CPL_STATIC[kind].filter(v => v.toLowerCase().startsWith(needle));
      }
      try {
        const data = await api(`/api/complete?kind=${encodeURIComponent(kind)}` +
                               `&prefix=${encodeURIComponent(prefix || "")}&limit=20`);
        return data.candidates || [];
      } catch (e) {
        // Completion is an assist, never a blocker: a failed lookup just
        // means no suggestions, not an error banner over the user's typing.
        return [];
      }
    }

    function cplRender(input, token, values) {
      const pop = cplPopup();
      if (!values.length) { cplClose(); return; }

      _cplState = {input: input, token: token, items: values, index: 0};
      pop.innerHTML = values.map((value, i) =>
        `<div class="cpl-row${i === 0 ? " focus" : ""}" role="option" data-index="${i}">` +
        `<span class="cpl-kind">${escapeHtml(token.kind)}</span>${escapeHtml(value)}</div>`
      ).join("");

      const rect = input.getBoundingClientRect();
      pop.style.left = `${Math.round(rect.left + window.scrollX)}px`;
      pop.style.top = `${Math.round(rect.bottom + window.scrollY + 4)}px`;
      pop.style.minWidth = `${Math.round(Math.min(rect.width, 340))}px`;
      pop.classList.add("open");

      // Flip above the field when the popup would fall off the viewport,
      // which is the normal case for a bar near the bottom on a phone.
      const popRect = pop.getBoundingClientRect();
      if (popRect.bottom > window.innerHeight && rect.top > popRect.height) {
        pop.style.top = `${Math.round(rect.top + window.scrollY - popRect.height - 4)}px`;
