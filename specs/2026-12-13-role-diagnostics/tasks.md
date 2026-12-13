# Задачи

## 1. Серверный контракт ролей

- [x] 1.1 Добавить роль `admin` в список ролей и область `ALL` — проверка: `backend/tests/test_final_acceptance.py::FinalAcceptance::test_roles_and_refusals`
- [x] 1.2 Удалять SQL, параметры, методологию и код источника для неадминистративных ролей до возврата и сохранения ответа — проверка: `backend/tests/test_final_acceptance.py::FinalAcceptance::test_roles_and_refusals`
- [x] 1.3 Проверить токен `EVRAZ_ADMIN_TOKEN` в защищённом режиме — проверка: `backend/tests/test_final_acceptance.py::FinalAcceptance::test_roles_and_refusals`

## 2. Интерфейс

- [x] 2.1 Добавить профиль администратора в выбор ролей основного и резервного интерфейса — проверка: `npm run build`
- [ ] 2.2 Скрыть бейдж источника и блок «SQL и источник» для HR-директора и руководителя направления — проверка: ручной шаг AC-5
- [ ] 2.3 Показать бейдж источника и блок «SQL и источник» для администратора — проверка: ручной шаг AC-6

## 3. Документация и регрессия

- [x] 3.1 Обновить `README.md` и `ARCHITECTURE.md` — проверка: поиск `admin` в документации
- [ ] 3.2 Прогнать полный набор тестов и сборку — проверка: `npm test && npm run build`
- [x] 3.3 Проверить точечные тесты ролей и затронутые регрессии — проверка: `backend/tests/test_final_acceptance.py`, `test_context_followups_v3.py`, `test_final_patch.py`
