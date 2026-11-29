const WebItemsExport = (() => {
  function serialize(items, format, detailText) {
    let content, mime, ext;
    if (format === "json") {
      content = JSON.stringify(items.map(i => ({
        line: i.line, source: i.source, status: i.status, type: i.type,
        title: i.title, details: i.details || {},
      })), null, 2);
      mime = "application/json"; ext = "json";
    } else if (format === "markdown") {
      content = items.map(i => {
        const tick = i.status === "[x]" ? "x" : i.status === "[-]" ? "-" : " ";
        const due = i?.details?.due?.[0] ? ` (due: ${i.details.due[0]})` : "";
        const proj = i?.details?.project?.[0] ? ` [${i.details.project[0]}]` : "";
        return `- [${tick}] **${i.type}** ${i.title}${due}${proj}`;
      }).join("\n");
      mime = "text/markdown"; ext = "md";
    } else {
      const esc = v => `"${String(v ?? "").replace(/"/g, '""')}"`;
      const header = ["line", "source", "status", "type", "title", "due", "project", "tags", "details"].join(",");
      const rows = items.map(i => [
        i.line ?? "", i.source ?? "", i.status, i.type, i.title,
        i?.details?.due?.[0] || "",
        (i?.details?.project || []).join(";"),
        (i?.details?.tag || []).join(";"),
        detailText(i.details),
      ].map(esc).join(","));
      content = [header, ...rows].join("\n");
      mime = "text/csv"; ext = "csv";
    }
    return {blob: new Blob([content], {type: mime}), extension: ext};
  }

  function download(blob, name) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = name;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return {serialize, download};
})();
