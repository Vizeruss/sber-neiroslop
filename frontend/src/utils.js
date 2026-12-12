export const STORAGE_KEY = "evraz-v2-release";

export const labels = {
  department: "Подразделение",
  total: "Количество",
  site: "Предприятие",
  grade: "Грейд",
  year: "Год",
  month: "Месяц",
  event_type: "Тип события",
  headcount: "Численность",
  hire: "Принято",
  dismissal: "Уволено",
  transfer: "Переводы",
};

export const label = (value) => labels[value] || value;
export const uid = () => crypto.randomUUID();

export async function api(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const error = new Error(`Ошибка API ${response.status}`);
    error.status = response.status;
    throw error;
  }
  return response.json();
}

export function createInitialState() {
  let saved = {};
  try {
    saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
  } catch (error) {
    console.error("Не удалось прочитать сохранённые данные", error);
  }

  const reports = (Array.isArray(saved.reports) ? saved.reports : []).map(
    (report) => ({
      ...report,
      profile: report.profile || "hr_director",
    }),
  );
  const restoreMessages = (messages) =>
    (Array.isArray(messages) ? messages : []).map((message) => {
      const reportIndex = Number.isInteger(message.idx) ? message.idx : -1;
      return {
        ...message,
        pending: false,
        error: message.pending
          ? "Запрос был прерван. Повторите его."
          : message.error,
        r:
          reportIndex >= 0 && reportIndex < reports.length
            ? reports[reportIndex]
            : undefined,
      };
    });

  let chats = (Array.isArray(saved.chats) ? saved.chats : []).map((chat) => ({
    ...chat,
    profile: chat.profile || "hr_director",
    messages: restoreMessages(chat.messages),
  }));

  if (!chats.length) {
    chats = [
      {
        id: uid(),
        title: saved.messages?.[0]?.q?.slice(0, 55) || "Новый диалог",
        profile: "hr_director",
        messages: restoreMessages(saved.messages),
      },
    ];
  }

  for (const profile of [
    "hr_director",
    "repair_manager",
    "maintenance_manager",
  ]) {
    if (!chats.some((chat) => chat.profile === profile)) {
      chats.push({
        id: uid(),
        title: "Новый диалог",
        profile,
        messages: [],
      });
    }
  }

  const currentId = chats.some((chat) => chat.id === saved.current)
    ? saved.current
    : chats[0].id;

  return {
    reports,
    chats,
    currentId,
    pins: (Array.isArray(saved.pins) ? saved.pins : [])
      .map((index) => reports[index])
      .filter(Boolean),
  };
}

export function saveState(state) {
  try {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        reports: state.reports,
        current: state.currentId,
        chats: state.chats.map((chat) => ({
          id: chat.id,
          title: chat.title,
          profile: chat.profile || "hr_director",
          messages: chat.messages.map((message) => ({
            q: message.q,
            answer: message.answer,
            error: message.error,
            pending: message.pending,
            idx: state.reports.indexOf(message.r),
          })),
        })),
        pins: state.pins.map((report) => state.reports.indexOf(report)),
      }),
    );
  } catch (error) {
    console.error("Не удалось сохранить данные в браузере", error);
  }
}

export function getRequestError(error) {
  if (error.status === 422) {
    return "Запрос отклонён проверкой SQL. Переформулируйте вопрос.";
  }
  if (error.status === 503) {
    return "LLM недоступна. Проверьте API-ключ и модель. Обзор работает независимо.";
  }
  return "Не удалось выполнить запрос. Проверьте соединение и повторите.";
}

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
