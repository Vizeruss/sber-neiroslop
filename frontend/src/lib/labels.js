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
