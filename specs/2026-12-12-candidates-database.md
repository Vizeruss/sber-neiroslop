# База кандидатов: подключение и загрузка

| Поле | Значение |
| --- | --- |
| Дата и время | 2026-12-12 20:58 (UTC+05:00) |
| Название | Подключать базу кандидатов и видеть подходящие должности |
| TASK-ID | — |
| Статус | done |
| Ветка | develop |

## Описание

**Цель.** Пользователь подключает внешнюю базу кандидатов (PostgreSQL или
SQLite-файл), указывает таблицу и четыре колонки и получает пользователей,
сгруппированных по подходящей должности; пароль и ссылка базы не сохраняются и
не логируются.

## Критерии приёмки

### AC-1. [x] Загрузка SQLite и группировка

- **Дано:** SQLite-файл `users.db` с таблицей `users (id, name, position,
  fit_position)` и тремя записями; две из них с `fit_position = "Программист"`.
- **Когда:** `POST /candidates/upload` (multipart: файл + `table`, `id_column`,
  `name_column`, `position_column`, `fit_column`, `limit=500`).
- **Тогда:** `200`, `users` — 3 записи с полями `id/name/position/fit_position`;
  `groups` — 2 группы, «Аналитик» и «Программист», во второй 2 пользователя.
- **Способ проверки:** `backend/tests/test_prod_routes.py::test_upload_returns_grouped_candidates`,
  `backend/tests/test_candidates.py::test_fetch_sqlite_and_group`.

### AC-2. [x] Отказ на не-SQLite файл

- **Дано:** файл `users.txt`.
- **Когда:** `POST /candidates/upload`.
- **Тогда:** `422`, сообщение «Выберите SQLite-файл .db, .sqlite или .sqlite3»;
  временный файл не остаётся.
- **Способ проверки:** `backend/tests/test_prod_routes.py::test_upload_rejects_wrong_extension_and_bad_table`.

### AC-3. [x] Отказ на неверную таблицу или колонки

- **Дано:** корректный SQLite-файл, но `table = "missing"`.
- **Когда:** `POST /candidates/upload`.
- **Тогда:** `422`, сообщение «Не удалось прочитать SQLite-файл или указанные
  поля».
- **Способ проверки:** `backend/tests/test_prod_routes.py::test_upload_rejects_wrong_extension_and_bad_table`.

### AC-4. [x] Отказ на неподходящую ссылку PostgreSQL

- **Дано:** `database_url = "https://example.test/database"`.
- **Когда:** `POST /candidates/connect`.
- **Тогда:** `422`; при отсутствии драйвера `psycopg` — `503` «Установите
  psycopg для подключения PostgreSQL».
- **Способ проверки:** `backend/tests/test_prod_routes.py::test_postgres_connection_rejects_non_postgres_url`,
  `backend/tests/test_candidates.py::test_postgres_url_validation`.

### AC-5. [x] Лимиты загрузки

- **Дано:** файл больше 50 МБ или `limit` вне 1…500.
- **Когда:** `POST /candidates/upload`.
- **Тогда:** `413` «SQLite-файл больше 50 МБ» или `422`
  «Limit must be between 1 and 500»; база не читается дальше.
- **Способ проверки:** ручной `curl` с большим файлом; проверка условий в
  `backend/app/routers/candidates.py`.

### AC-6. [x] Секреты не сохраняются и не логируются

- **Дано:** ссылка PostgreSQL с паролем.
- **Когда:** `POST /candidates/connect` (в том числе с ошибкой подключения).
- **Тогда:** в лог попадает только тип ошибки (`Candidate database connection
  failed: <тип>`), без URL и пароля; на клиент — `502` без деталей; сервер не
  хранит DSN.
- **Способ проверки:** код `backend/app/routers/candidates.py`, ревью логов;
  `backend/app/core/diagnostics.log_event` не используется для DSN.

## Дополнительно

- **Контракт:** `/candidates/connect` — JSON `{database_url, schema, table,
  id_column, name_column, position_column, fit_column, limit}`;
  `/candidates/upload` — multipart с теми же полями, кроме `database_url`.
  Ответ: `{users[], groups[{position, users[]}]}`. Ошибки: `413`, `422`, `502`,
  `503`.
- **Затрагиваемые файлы:** `backend/app/candidates.py`,
  `backend/app/routers/candidates.py`, `backend/app/schemas.py`,
  `backend/requirements.txt` (`psycopg[binary]`, `python-multipart`),
  `frontend/vite.config.js` (proxy `/candidates`).
- **Инварианты:** 1, 7, 9, 10 — SQL собирается из идентификаторов с
  экранированием, персональные данные не логируются, лимиты сохранены, тексты
  ошибок на русском.
- **Допущения:** в текущей поставке UI раздела «Кандидаты» отсутствует —
  реализован серверный контракт; карточки кандидатов и избранное, если появятся,
  должны жить только в `localStorage` браузера.
- **Открытые вопросы:** нет.
