# Критерии приёмки

Проверки по правилам скилла `.agents/skills/spec/SKILL.md`: основной сценарий,
граничный случай и отказ. Каждый критерий — «дано — когда — тогда» с указанием
способа проверки.

### AC-1. [x] Сценарий: вопрос ставится в очередь, ответ отдаётся сразу

- **Требование:** T-1, T-2.
- **Дано:** создан диалог, обработка агента подменена заглушкой.
- **Когда:** `POST /prod/dialog/{dialog_id}/messages` с `type=user` и текстом
  «Сколько сотрудников?».
- **Тогда:** `201`, `status = pending`, в фоне запланирована одна задача, а
  `GET /prod/dialog/{dialog_id}` содержит только это сообщение.
- **Способ проверки:**
  `backend/tests/test_prod_dialogs.py::ProdDialogProcessingTests::test_router_only_queues_processing`.

### AC-2. [x] Сценарий: после обработки появляется ответ агента

- **Требование:** T-1, T-3.
- **Дано:** создан диалог, агент возвращает `{"answer": "Готово"}`.
- **Когда:** `POST` вопроса «Вопрос», затем `GET` диалога.
- **Тогда:** в `GET` два сообщения: `(sort 1, type user, message «Вопрос»,
  status processed)` и `(sort 2, type agent, message «Готово», status processed)`.
- **Способ проверки:**
  `backend/tests/test_prod_dialogs.py::ProdDialogProcessingTests::test_user_message_is_processed_and_gets_agent_reply`.

### AC-3. [x] Сценарий: отчёт сохраняется текстом

- **Требование:** T-3.
- **Дано:** агент возвращает отчёт с `title`, `text_summary`, `columns` и одной
  строкой данных.
- **Когда:** `POST` вопроса, затем `GET` диалога.
- **Тогда:** сообщение агента содержит заголовок, сводку и строку
  `ТМК · 6354`; вопрос — `processed`.
- **Способ проверки:**
  `backend/tests/test_prod_dialogs.py::ProdDialogProcessingTests::test_report_answer_is_stored_as_text`.

### AC-4. [x] Сценарий: недоступная LLM — резервный режим

- **Требование:** T-4.
- **Дано:** агент выбрасывает `LLMFailure`.
- **Когда:** `POST` вопроса «Сколько сотрудников?».
- **Тогда:** сообщение агента `processed` и содержит ответ резервного режима
  (`6354`), без статуса `pending`.
- **Способ проверки:**
  `backend/tests/test_prod_dialogs.py::ProdDialogProcessingTests::test_llm_failure_uses_reserve_mode`.

### AC-5. [x] Сценарий: непредвиденная ошибка не раскрывает деталей

- **Требование:** T-4.
- **Дано:** агент выбрасывает `RuntimeError('secret')`.
- **Когда:** `POST` вопроса, затем `GET` диалога.
- **Тогда:** вопрос `processed`, сообщение агента равно «Не удалось обработать
  сообщение. Повторите вопрос позже.»; текст `secret` не сохранён.
- **Способ проверки:**
  `backend/tests/test_prod_dialogs.py::ProdDialogProcessingTests::test_processing_error_is_reported_without_details`.

### AC-6. [x] Сценарий: сообщение агента не обрабатывается

- **Требование:** T-6.
- **Дано:** создан диалог.
- **Когда:** `POST` сообщения с `type=agent`.
- **Тогда:** статус `processed`, фоновая задача не поставлена.
- **Способ проверки:**
  `backend/tests/test_prod_dialogs.py::ProdDialogTests::test_agent_message_is_not_processed`.

### AC-7. [x] Сценарий: сообщение без текста не обрабатывается

- **Требование:** T-6.
- **Дано:** создан диалог.
- **Когда:** `POST` с пустым `message` и одним вложением.
- **Тогда:** `201`, `status = processed`, фоновая задача не поставлена.
- **Способ проверки:**
  `backend/tests/test_prod_dialogs.py::ProdDialogTests::test_attachment_without_text_is_accepted`.

### AC-8. [x] Сценарий: старый файл диалогов открывается

- **Требование:** T-5.
- **Дано:** `dialogs.db` со старой схемой `messages` без колонки статуса и одним
  сохранённым вопросом.
- **Когда:** `GET /prod/dialog/{dialog_id}`.
- **Тогда:** `200`, старое сообщение отдаётся со `status = processed`, история
  не потеряна.
- **Способ проверки:**
  `backend/tests/test_prod_dialogs.py::ProdDialogTests::test_old_database_without_status_column_is_migrated`.

### AC-9. [x] Сценарий: неизвестный диалог — отказ без постановки задачи

- **Требование:** T-2.
- **Дано:** диалога с таким `dialog_id` нет.
- **Когда:** `POST /prod/dialog/{missing}/messages` с вопросом.
- **Тогда:** `404` и тело `{"detail": "Диалог не найден"}`; обработка не
  запускается.
- **Способ проверки:**
  `backend/tests/test_prod_dialogs.py::ProdDialogTests::test_unknown_and_invalid_dialog_ids`.

### AC-10. [x] Сценарий: вложения и статус сохраняются вместе

- **Требование:** T-1.
- **Дано:** создан диалог.
- **Когда:** `POST` вопроса с вложением `headcount-2025.csv`.
- **Тогда:** `201`, `status = pending`, вложение с именем и MIME возвращается в
  `GET`; данные файла лежат в базе.
- **Способ проверки:**
  `backend/tests/test_prod_dialogs.py::ProdDialogTests::test_message_keeps_text_and_attachments`.

