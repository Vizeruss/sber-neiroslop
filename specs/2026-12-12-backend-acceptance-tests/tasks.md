# Задачи

## 1. Обвязка

- [x] 1.1 Добавить `tests/integration/support.py`: запуск uvicorn на свободном порту, временная `dialogs.db`, ожидание `/health` — проверка: `npm run test:integration` стартует и останавливает сервер
- [x] 1.2 Добавить `scripts/test-integration.mjs` и `package.json` → `test:integration` — проверка: команда запускает `unittest discover` по `tests/integration`

## 2. Сценарии

- [x] 2.1 Проверить `/health` поднятого сервера — проверка: тест `test_health_reports_backend`
- [x] 2.2 Проверить очередь вопроса и ответ агента — проверка: тесты `test_question_is_queued_and_processed`, `test_headcount_by_enterprise_is_processed`
- [x] 2.3 Проверить живой GigaChat через бэкенд и напрямую — проверка: тесты `test_gigachat_answers_conversation`, `test_client_returns_text` (не `skipped` при наличии ключа)
- [x] 2.4 Проверить отказы и граничные случаи — проверка: тесты `test_unknown_dialog_is_rejected`, `test_agent_message_is_not_processed`, `test_attachment_only_message_is_not_processed`
- [x] 2.5 Проверить `/ask` отчётом и живым GigaChat — проверка: тесты `AskApiTests::test_supported_question_returns_report`, `test_gigachat_answers_question`

## 3. Секрет и документация

- [x] 3.1 Записать ключ только в `backend/.env` (игнорируется git), сертификат — в `backend/certs/` — проверка: `git check-ignore -v backend/.env`, `git status` не показывает секрет
- [x] 3.2 Описать запуск и правила секрета в `tests/integration/README.md` — проверка: README содержит команду и предупреждение
- [x] 3.3 Обновить `ARCHITECTURE.md` — проверка: в §11 есть `npm run test:integration`

## 4. Проверки

- [x] 4.1 Прогнать `npm run test:integration` — проверка: все сценарии зелёные, GigaChat-сценарии выполнены
- [x] 4.2 Прогнать `npm test` — проверка: юнит-тесты зелёные
- [x] 4.3 Прогнать `npm run build` — проверка: сборка зелёная
