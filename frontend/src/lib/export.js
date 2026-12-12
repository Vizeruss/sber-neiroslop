import { label } from "./labels.js";

function safeExportValue(value) {
  const text = value == null ? "" : String(value);
  return /^[=+@\-\t\r]/.test(text) ? `'${text}` : text;
}

function downloadBlob(filename, mime, content) {
  const url = URL.createObjectURL(new Blob([content], { type: mime }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 0);
}

function exportFilename(report, extension) {
  const source = report?.title || report?.question || "report";
  const safe = source
    .normalize("NFKC")
    .replace(/[<>:"/\\|?*\u0000-\u001F]/g, "")
    .replace(/\s+/g, "_")
    .slice(0, 80);
  return `${safe || "report"}.${extension}`;
}

export function exportReportCsv(report) {
  const columns = (report.columns || []).map(label);
  const rows = report.rows || [];
  const content = [columns, ...rows]
    .map((row) =>
      row
        .map((value) => {
          const safe = safeExportValue(value).replaceAll('"', '""');
          return `"${safe}"`;
        })
        .join(";"),
    )
    .join("\r\n");
  downloadBlob(
    exportFilename(report, "csv"),
    "text/csv;charset=utf-8",
    "\ufeff" + content,
  );
}

export function exportReportExcel(report) {
  const columns = (report.columns || []).map(label);
  const rows = report.rows || [];
  const escapeHtml = (value) =>
    String(value == null ? "" : safeExportValue(value))
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;");
  const html = `<!doctype html>
<html xmlns:o="urn:schemas-microsoft-com:office:office"
      xmlns:x="urn:schemas-microsoft-com:office:excel">
<head><meta charset="utf-8"><meta name="ProgId" content="Excel.Sheet"></head>
<body><table border="1">
<thead><tr>${columns.map((column) => `<th>${escapeHtml(column)}</th>`).join("")}</tr></thead>
<tbody>${rows
    .map(
      (row) =>
        `<tr>${row.map((value) => `<td>${escapeHtml(value)}</td>`).join("")}</tr>`,
    )
    .join("")}</tbody>
</table></body></html>`;
  downloadBlob(
    exportFilename(report, "xls"),
    "application/vnd.ms-excel;charset=utf-8",
    html,
  );
}
