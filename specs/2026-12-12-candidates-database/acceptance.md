# Критерии приёмки

Проверки по правилам скилла `.agents/skills/spec/SKILL.md`: основной сценарий, граничный случай и отказ. Каждый критерий — «дано — когда — тогда» с указанием способа проверки. Каждое требование `T-N` покрыто хотя бы одним `AC`, каждый `AC` ссылается на требование.

### AC-1. [x] Сценарий: загрузка SQLite и группировка

- **Требование:** T-1, T-4.
- **Дано:** SQLite-файл `users.db` с таблицей `users (id, name, position, fit_position)` и тремя записями; две из них с `fit_position = "Программист"`.
- **Когда:** `POST /candidates/upload` (multipart: файл + `table`, `id_column`, `name_column`, `position_column`, `fit_column`, `limit=500`).
- **Тогда:** `200`, `users` — 3 записи с полями `id/name/position/fit_position`; `groups` — 2 группы, «Аналитик» и «Программист», во второй 2 пользователя.
- **Способ проверки:** `backend/tests/test_prod_routes.py::test_upload_returns_grouped_candidates`, `backend/tests/test_candidates.py::test_fetch_sqlite_and_group`.

### AC-2. [x] Сценарий: отказ на не-SQLite файл

- **Требование:** T-3.
- **Дано:** файл `users.txt`.
- **Когда:** `POST /candidates/upload`.
- **Тогда:** `422`, сообщение «Выберите SQLite-файл .db, .sqlite или .sqlite3»; временный файл не остаётся.
- **Способ проверки:** `backend/tests/test_prod_routes.py::test_upload_rejects_wrong_extension_and_bad_table`.

### AC-3. [x] Сценарий: отказ на неверную таблицу или колонки

- **Требование:** T-3.
- **Дано:** корректный SQLite-файл, но `table = "missing"`.
- **Когда:** `POST /candidates/upload`.
- **Тогда:** `422`, сообщение «Не удалось прочитать SQLite-файл или указанные поля».
- **Способ проверки:** `backend/tests/test_prod_routes.py::test_upload_rejects_wrong_extension_and_bad_table`.

### AC-4. [x] Сценарий: отказ на неподходящую ссылку PostgreSQL

- **Требование:** T-2.
- **Дано:** `database_url = "https://example.test/database"`.
- **Когда:** `POST /candidates/connect`.
- **Тогда:** `422`; при отсутствии драйвера `psycopg` — `503` «Установите psycopg для подключения PostgreSQL».
- **Способ проверки:** `backend/tests/test_prod_routes.py::test_postgres_connection_rejects_non_postgres_url`, `backend/tests/test_candidates.py::test_postgres_url_validation`.

### AC-5. [x] Сценарий: лимиты загрузки

- **Требование:** T-5.
- **Дано:** файл больше 50 МБ или `limit` вне 1…500.
- **Когда:** `POST /candidates/upload`.
- **Тогда:** `413` «SQLite-файл больше 50 МБ» или `422` «Limit must be between 1 and 500»; база не читается дальше.
- **Способ проверки:** ручной `curl` с большим файлом; проверка условий в `backend/app/routers/candidates.py`.

### AC-6. [x] Сценарий: секреты не сохраняются и не логируются

- **Требование:** T-6.
- **Дано:** ссылка PostgreSQL с паролем.
- **Когда:** `POST /candidates/connect` (в том числе с ошибкой подключения).
- **Тогда:** в лог попадает только тип ошибки (`Candidate database connection failed: <тип>`), без URL и пароля; на клиент — `502` без деталей; сервер не хранит DSN.
- **Способ проверки:** код `backend/app/routers/candidates.py`, ревью логов; `backend/app/agent/diagnostics.log_event` не используется для DSN.
