# specs/

Спецификации нового функционала (СТ): одна фича — один файл.

- Имя файла: `<TASK-ID>-<slug>.md`, например `HR-142-export-xlsx.md`; если задачи нет — `<YYYY-MM-DD>-<slug>.md`.
- Шаблон: [`.agents/skills/spec/templates/new-feature.md`](../.agents/skills/spec/templates/new-feature.md).
- Правила написания: [`.agents/skills/spec/SKILL.md`](../.agents/skills/spec/SKILL.md).
- Обязательные поля: дата и время, название, описание, критерии приёмки.
- Статусы: `draft` → `in dev` → `done`; процесс работы с фичей описан в [TASK-FLOW.md](../TASK-FLOW.md).

СТ коммитится в `main` до первой строки кода: без спецификации разработка не начинается.
