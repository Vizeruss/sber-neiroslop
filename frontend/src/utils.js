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

  const reports = Array.isArray(saved.reports) ? saved.reports : [];
  const restoreMessages = (messages) =>
    (Array.isArray(messages) ? messages : []).map((message) => ({
      ...message,
      pending: false,
      error: message.pending
        ? "Запрос был прерван. Повторите его."
        : message.error,
      r: reports[message.idx],
    }));

  let chats = (Array.isArray(saved.chats) ? saved.chats : []).map((chat) => ({
    ...chat,
    messages: restoreMessages(chat.messages),
  }));

  if (!chats.length) {
    chats = [
      {
        id: uid(),
        title: saved.messages?.[0]?.q?.slice(0, 55) || "Новый диалог",
        messages: restoreMessages(saved.messages),
      },
    ];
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
