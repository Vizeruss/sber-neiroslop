export const STORAGE_KEY = "evraz-v2-release";

export const uid = () => crypto.randomUUID();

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

  return {
    reports,
    pins: (Array.isArray(saved.pins) ? saved.pins : [])
      .map((index) => reports[index])
      .filter(Boolean),
    chats: [],
    currentId: null,
    lastDialogId: typeof saved.current === "string" ? saved.current : null,
    dialogProfiles:
      saved.dialogProfiles && typeof saved.dialogProfiles === "object"
        ? saved.dialogProfiles
        : {},
  };
}

export function saveState(state) {
  const current = state.chats.find((chat) => chat.id === state.currentId);
  try {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        reports: state.reports,
        pins: state.pins.map((report) => state.reports.indexOf(report)),
        current: current && !current.draft ? current.id : null,
        dialogProfiles: state.dialogProfiles,
      }),
    );
  } catch (error) {
    console.error("Не удалось сохранить данные в браузере", error);
  }
}
