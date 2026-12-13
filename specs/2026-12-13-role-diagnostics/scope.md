# Фронт работ

## Возможности

| Capability | Тип | Где живёт |
| --- | --- | --- |
| role-diagnostics | новая | API ролей, карточка отчёта, выбор профиля |

## Входит

- Роль `admin` в серверном middleware и `/profile`.
- Санитаризация ответов аналитического API по роли.
- Условное отображение SQL и источника в основном и резервном интерфейсе.
- Обновление контрактной документации и тестов ролей.

## Не входит

- Реальная аутентификация и корпоративный IdP.
- Доступ администратора к персональным данным или изменяющим операциям.
- Изменение бизнес-ограничений для руководителя направления.

## Контракт

- Заголовок `X-Evraz-Profile` принимает `hr_director`, `manager`, `admin`.
- Для `admin` ответ `/ask` и `/refresh` сохраняет поля `sql`, `parameters`, `methodology`, `mode_source`.
- Для `hr_director` и `manager` эти поля отсутствуют в ответе.
- `/profile` возвращает `role: admin`, `scope: ALL` для роли администратора.
- При защищённом режиме для `admin` используется `EVRAZ_ADMIN_TOKEN`.

## Затрагиваемые файлы

- `backend/app/access.py`
- `backend/app/usage.py`
- `backend/app/routers/final.py`
- `backend/tests/test_final_acceptance.py`
- `frontend/src/lib/api.js`
- `frontend/src/App.jsx`
- `frontend/src/Results.jsx`
- `frontend/src/components/Sidebar.jsx`
- `frontend/fallback/index.html`
- `frontend/fallback/fallback.js`
- `README.md`
- `ARCHITECTURE.md`

## Инварианты

- Не доверять клиенту: роль проверяется сервером, а UI-гейт не является защитой.
- Не добавлять SQL в ответ неадминистративной роли, даже при прямом HTTP-запросе.
- Сохранить read-only SQL и существующие ограничения данных.
- Ответы и сообщения остаются на русском.

## План проверки

- `npm test`
- `npm run build`
- `backend/tests/test_final_acceptance.py::FinalAcceptance::test_roles_and_refusals`
- Ручной сценарий в UI: HR-директор не видит источник и SQL; администратор видит.

## Допущения

- Роль `admin` имеет область данных `ALL`, как HR-директор.
- Руководитель направления также не видит SQL и источник.

## Открытые вопросы

Нет.
