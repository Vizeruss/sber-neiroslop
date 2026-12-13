# Фронт работ

## Возможности

| Capability | Тип | Где живёт |
| --- | --- | --- |
| `candidates-database` | новая | `POST /candidates/*`, `backend/app/candidates.py` |

## Входит

- серверный контракт `POST /candidates/connect` и `POST /candidates/upload`;
- чтение PostgreSQL и SQLite, проверка таблицы и четырёх колонок;
- группировка пользователей по значению колонки `fit_column`;
- лимит загрузки 50 МБ и `limit` 1…500;
- защита секретов: DSN не сохраняется, в лог попадает только тип ошибки.

## Не входит

- UI раздела «Кандидаты» — в текущей поставке реализован только серверный контракт;
- карточки кандидатов и избранное; если появятся, живут только в `localStorage` браузера;
- запись в базу кандидатов и любые изменения её данных;
- PostgreSQL для основной аналитики.

## Контракт

- `POST /candidates/connect` — JSON `{database_url, schema, table, id_column, name_column, position_column, fit_column, limit}`.
- `POST /candidates/upload` — multipart с теми же полями, кроме `database_url`, и файлом.
- Ответ: `{users[], groups[{position, users[]}]}`.
- Ошибки: `413`, `422`, `502`, `503`.

## Затрагиваемые файлы

- `backend/app/candidates.py`;
- `backend/app/routers/candidates.py`;
- `backend/app/schemas.py`;
- `backend/requirements.txt` (`psycopg[binary]`, `python-multipart`);
- `frontend/vite.config.js` (proxy `/candidates`).

## Инварианты

1, 7, 9, 10 — SQL собирается из идентификаторов с экранированием, персональные данные не логируются, лимиты сохранены, тексты ошибок на русском.

## План проверки

- `backend/tests/test_candidates.py`, `backend/tests/test_prod_routes.py` — зелёные;
- `npm test` и `npm run build` — зелёные;
- ручной `curl` с большим файлом для `413`.

## Допущения

- В текущей поставке UI раздела «Кандидаты» отсутствует — реализован серверный контракт.
- Карточки кандидатов и избранное, если появятся, должны жить только в `localStorage` браузера.

## Открытые вопросы

Нет.
