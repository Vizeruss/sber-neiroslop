# Фронт работ

## Возможности

| Capability | Тип | Где живёт |
| --- | --- | --- |
| role-access | изменяемая | `backend/app`, `frontend/src` |

## Входит

- Профиль в HTTP-контракте `/ask`, `/overview`, `/analytics`, `/refresh`.
- Ограничение семантического SQL по направлению.
- Выбор профиля и изоляция данных в UI.
- Передача профиля в фоновую обработку `/prod`.
- Тесты доступа и сборка фронтенда.

## Не входит

- Настоящая авторизация или роли пользователей.
- Изменение схемы `dialogs.db`.
- Добавление новых направлений.

## Контракт

Поля `profile` принимают `hr_director`, `repair_manager` или `maintenance_manager`; значение по умолчанию — `hr_director`. API не меняет формат успешного ответа.

## Затрагиваемые файлы

- `backend/app/semantic/`, `backend/app/agent/`, `backend/app/routers/`, `backend/app/schemas.py`, `backend/app/dialog_processing.py`.
- `frontend/src/App.jsx`, `frontend/src/components/Sidebar.jsx`, `frontend/src/components/Overview.jsx`, `frontend/src/lib/state.js`, `frontend/src/lib/dialogs.js`, `frontend/src/styles.css`.
- `backend/tests/test_access_control.py`.

## Инварианты

- Соединение остаётся read-only.
- Персональные таблицы и индивидуальные оклады недоступны.
- Группы меньше пяти сотрудников не показываются.
- Вопросы и SQL не попадают в логи.

## План проверки

- `npm test`.
- `npm run build`.
- `check_reference`.

## Допущения

- Профиль — демо-переключатель, а не подтверждение личности.
- Профиль диалога хранится в локальном browser-state; серверный background-задаче он передаётся с запросом сообщения.

## Открытые вопросы

- Нет.
