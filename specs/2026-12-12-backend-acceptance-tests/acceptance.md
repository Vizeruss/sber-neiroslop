# Критерии приёмки

### AC-1. [x] Сценарий: набор поднимает настоящий сервер

- **Требование:** T-1.
- **Дано:** свободный порт и временный каталог.
- **Когда:** запускается `npm run test:integration`.
- **Тогда:** тест `test_health_reports_backend` получает `200` от `/health` с
  `status: ok`, `database: true`, `report_end: '2026-11-30'`, сервер
  останавливается после прогона.
- **Способ проверки:** `tests/integration/test_backend_acceptance.py::BackendHealthTests::test_health_reports_backend`.

### AC-2. [x] Сценарий: вопрос становится pending и обрабатывается

- **Требование:** T-2.
- **Дано:** создан диалог.
- **Когда:** `POST` вопроса «Сколько сотрудников?», затем опрос `GET` диалога.
- **Тогда:** `POST` вернул `201` и `status: pending`; в `GET` вопрос
  `processed` и следующее сообщение `agent` с `status: processed` и числом
  `6354`.
- **Способ проверки:** `tests/integration/test_backend_acceptance.py::DialogAcceptanceTests::test_question_is_queued_and_processed`.

### AC-3. [x] Сценарий: отчёт по численности за год доходит до диалога

- **Требование:** T-2.
- **Дано:** создан диалог.
- **Когда:** `POST` вопроса «Численность по предприятиям за 2025 год».
- **Тогда:** вопрос `processed`, ответ агента содержит «Получено строк: 6» и не
  равен сообщению об ошибке обработки.
- **Способ проверки:** `tests/integration/test_backend_acceptance.py::DialogAcceptanceTests::test_headcount_by_enterprise_is_processed`.

### AC-4. [x] Сценарий: живой GigaChat отвечает через бэкенд

- **Требование:** T-3.
- **Дано:** `backend/.env` с ключом, сертификат на месте.
- **Когда:** `POST` вопроса «Привет» и ожидание обработки.
- **Тогда:** ответ агента непустой, содержит кириллицу, не равен
  `PROCESSING_FAILED` и не содержит «GigaChat временно недоступен».
- **Способ проверки:** `tests/integration/test_backend_acceptance.py::DialogAcceptanceTests::test_gigachat_answers_conversation`, `npm run test:integration` (сценарий выполняется, не пропускается).

### AC-5. [x] Сценарий: клиент GigaChat доступен напрямую

- **Требование:** T-3.
- **Дано:** ключ и сертификат.
- **Когда:** тест вызывает `gigachat_completion` с коротким запросом.
- **Тогда:** возвращён непустой текст.
- **Способ проверки:** `tests/integration/test_backend_acceptance.py::GigaChatApiTests::test_client_returns_text`.

### AC-6. [x] Сценарий: секрет остаётся локальным

- **Требование:** T-4.
- **Дано:** ключ записан в `backend/.env`.
- **Когда:** проверяется git.
- **Тогда:** `git check-ignore -v backend/.env` показывает `.env`; поиск
  значения ключа по отслеживаемым файлам ничего не находит.
- **Способ проверки:** `git check-ignore -v backend/.env` и `git grep` по
  началу ключа; в тестах и документации ключа нет.

### AC-7. [x] Сценарий: команды разделены

- **Требование:** T-5.
- **Дано:** репозиторий с виртуальным окружением.
- **Когда:** запускается `npm test`.
- **Тогда:** выполняются только юнит-тесты `backend/tests`, без сети и без
  живого GigaChat; `npm run test:integration` запускает набор `tests/integration`.
- **Способ проверки:** `npm test` и `package.json`.

### AC-8. [x] Сценарий: отказ и граничные случаи

- **Требование:** T-2.
- **Дано:** несуществующий диалог; диалог с сообщением `type=agent`; сообщение
  только с вложением.
- **Когда:** выполняются соответствующие `POST`.
- **Тогда:** неизвестный диалог — `404`; `type=agent` и вложение без текста —
  `processed` без ответа агента.
- **Способ проверки:** `tests/integration/test_backend_acceptance.py::DialogAcceptanceTests::test_unknown_dialog_is_rejected`, `test_agent_message_is_not_processed`, `test_attachment_only_message_is_not_processed`.

### AC-9. [x] Сценарий: `/ask` отвечает отчётом

- **Требование:** T-2.
- **Дано:** запущенный бэкенд.
- **Когда:** `POST /ask` с вопросом «Сколько сотрудников?».
- **Тогда:** `200` и `rows: [[6354]]`.
- **Способ проверки:** `tests/integration/test_backend_acceptance.py::AskApiTests::test_supported_question_returns_report`.

### AC-10. [x] Сценарий: `/ask` отвечает живым GigaChat

- **Требование:** T-3.
- **Дано:** ключ и сертификат.
- **Когда:** `POST /ask` с вопросом «Привет».
- **Тогда:** `200`, непустой `answer` без «GigaChat временно недоступен».
- **Способ проверки:** `tests/integration/test_backend_acceptance.py::AskApiTests::test_gigachat_answers_question`.
