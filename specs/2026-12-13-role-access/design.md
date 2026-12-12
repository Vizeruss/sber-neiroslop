# Технический дизайн

## Контекст

Коммит `Роли` в `new_main` использует старую архитектуру `api.py` и top-level `semantic`. В `develop` продакшн-код находится в `backend/app`; перенос должен сохранять текущую структуру.

## Решение

- Добавить `app.semantic.access` с профилями и проверкой направлений.
- Передать `AccessScope` через `source.connect`, `semantic.executor`, runtime, fallback и verified.
- Расширить HTTP-модели и роутеры полем `profile`.
- Передать профиль в background-задачу `/prod`.
- Добавить frontend helper для фильтрации элементов по профилю.
- Сохранять профиль диалогов в browser-state и передавать его в `/ask`/`/refresh`.

## Альтернативы

Простой cherry-pick отклонён: он добавит старые `api.py` и top-level `semantic`, создаст дубли и нарушит архитектуру `develop`.

## Риски

- Неполная передача профиля в background-задачу даст ответ HR-директора.
- Неправильный authorizer может открыть прямой доступ к `main`.
- UI должен сохранять legacy-элементы как HR-директор.

## Изменения файлов

- `backend/app/semantic/access.py`, `source.py`, `executor.py`.
- `backend/app/agent/runtime.py`, `fallback.py`, `tools/verified.py`.
- `backend/app/routers/ask.py`, `overview.py`, `analytics.py`, `refresh.py`, `prod.py`.
- `backend/app/schemas.py`, `dialog_processing.py`.
- `frontend/src/profileState.mjs`, `frontend/src/App.jsx`, `frontend/src/components/Sidebar.jsx`, `frontend/src/components/Overview.jsx`, `frontend/src/lib/state.js`, `frontend/src/lib/dialogs.js`, `frontend/src/styles.css`.
