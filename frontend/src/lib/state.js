export const STORAGE_KEY = "evraz-v2-release";

export const uid = () => crypto.randomUUID();

export function createInitialState() {
  let saved = {};
  try {
    saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
  } catch (error) {
    console.error("Не удалось прочитать сохранённые данные", error);
  }

  const reports = Array.isArray(saved.reports) ? saved.reports : [];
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
