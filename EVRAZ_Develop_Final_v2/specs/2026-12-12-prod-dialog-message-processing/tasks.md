# Задачи

## 1. Спецификация

- [x] 1.1 Создать каталог СТ с четырьмя документами, `design.md` и `tasks.md` — проверка: `Get-ChildItem specs/2026-12-12-prod-dialog-message-processing` возвращает 7 файлов

## 2. Домен и хранилище

- [x] 2.1 Добавить `status` в `DialogMessage` и порт `DialogsRepository`, метод `complete` — проверка: `backend/tests/test_prod_dialogs.py` создаёт и читает сообщения со статусом
- [x] 2.2 Хранить статус в SQLite и переносить старые файлы `dialogs.db` — проверка: `test_old_database_without_status_column_is_migrated`

## 3. HTTP и агент

- [x] 3.1 Ставить обработку текстового вопроса в `BackgroundTasks` и отвечать `201` сразу — проверка: `test_router_only_queues_processing`
- [x] 3.2 Обрабатывать вопрос агентом, использовать резервный режим и дописывать ответ — проверка: `test_user_message_is_processed_and_gets_agent_reply`, `test_llm_failure_uses_reserve_mode`
- [x] 3.3 Завершать сообщение `processed` и при ошибке обработки — проверка: `test_processing_error_is_reported_without_details`
- [x] 3.4 Не обрабатывать `type=agent` и сообщения без текста — проверка: `test_agent_message_is_not_processed`, `test_attachment_without_text_is_accepted`

## 4. Документация и проверка

- [x] 4.1 Описать поле `status` и фоновую обработку в `docs/openapi.yaml` — проверка: раздел `POST /prod/dialog/{dialog_id}/messages` и схема `DialogMessage` содержат `status`
- [x] 4.2 Обновить `ARCHITECTURE.md` — проверка: в §4.1 и §4.7 описан статус и фоновая обработка, нет фразы «Обработки сообщения нет»
- [x] 4.3 Прогнать `npm test` — проверка: все тесты зелёные
- [x] 4.4 Прогнать `npm run build` — проверка: сборка фронтенда проходит без изменений в `frontend/**`

