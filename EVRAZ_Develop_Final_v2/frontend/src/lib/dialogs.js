import { api } from "./api.js";

export function listDialogs() {
  return api("/prod/dialogs");
}

export function createDialog(title) {
  return api("/prod/dialogs", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  });
}

export function dialogMessages(dialogId) {
  return api(`/prod/dialog/${dialogId}`);
}

export function appendMessage(dialogId, type, message) {
  const body = new FormData();
  body.append("type", type);
  body.append("message", message);
  return api(`/prod/dialog/${dialogId}/messages`, { method: "POST", body });
}

export function deleteDialog(dialogId) {
  return api(`/prod/dialog/${dialogId}`, { method: "DELETE" });
}

export function groupMessages(dialogId, messages) {
  const groups = [];
  for (const message of messages) {
    if (message.type === "user" || !groups.length) {
      groups.push({
        id: `${dialogId}:${message.sort}`,
        q: message.type === "user" ? message.message : "",
        ...(message.type === "agent" ? { answer: message.message } : {}),
        pending: message.status === "pending",
      });
    } else {
      const group = groups[groups.length - 1];
      group.pending=false;
      if (message.result?.rows) group.r={...message.result, question:group.q, mode:message.result.format};
      else group.answer = [group.answer, message.message].filter(Boolean).join("\n\n");
    }
  }
  return groups;
}

// Текст, который остаётся в истории, когда карточка отчёта живёт только в браузере.
export function responseText(response) {
  const direct = response.answer || response.clarification;
  if (direct) return Array.from(direct).slice(0, 20000).join("");
  const columns = response.columns || [];
  const rows = response.rows || [];
  const lines = [response.title || "Результат"];
  if (response.text_summary) lines.push("", response.text_summary);
  if (rows.length) {
    lines.push("", columns.join(" · "));
    rows.slice(0, 20).forEach((row) => lines.push(row.join(" · ")));
    if (rows.length > 20) lines.push(`… ещё ${rows.length - 20} строк`);
  } else {
    lines.push("", "Нет данных.");
  }
  return Array.from(lines.join("\n")).slice(0, 20000).join("");
}
