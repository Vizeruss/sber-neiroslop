# Критерии приёмки

### AC-1. [x] Сценарий: численность по предприятиям за год

- **Требование:** T-1, T-2.
- **Дано:** официальная БД на месте.
- **Когда:** вызывается `ask('Численность по предприятиям за 2025 год', [])`.
- **Тогда:** 6 строк, сумма численности 6265, `gigachat_completion` не вызван.
- **Способ проверки:** `backend/tests/test_semantic_runtime.py::OfficialDatasetTests::test_headcount_by_enterprise_for_year_uses_plan`.

### AC-2. [x] Сценарий: ответ доходит до сообщения агента

- **Требование:** T-1.
- **Дано:** запущенный бэкенд и созданный диалог.
- **Когда:** вопрос отправлен через `POST /prod/dialog/{id}/messages`.
- **Тогда:** вопрос `processed`, ответ агента содержит «Получено строк: 6».
- **Способ проверки:** `tests/integration/test_backend_acceptance.py::DialogAcceptanceTests::test_headcount_by_enterprise_is_processed`.

### AC-3. [x] Сценарий: прежние отказы не сломаны

- **Требование:** T-1.
- **Дано:** официальная БД на месте.
- **Когда:** задаётся вопрос о персональных данных.
- **Тогда:** ответ содержит отказ, LLM не вызывается.
- **Способ проверки:** `npm test` — `backend/tests/test_semantic_runtime.py` и `test_prod_routes.py`.

