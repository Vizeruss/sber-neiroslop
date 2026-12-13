# Фронт работ

## Возможности

| Capability | Тип | Где живёт |
| --- | --- | --- |
| `analytics/official` | изменяемая | `backend/app/agent/tools/planner.py` |

## Входит

- `backend/app/agent/tools/planner.py` — импорт `connect` из
  `app.semantic.source`;
- `backend/tests/test_semantic_runtime.py` — регрессионный тест;
- `ARCHITECTURE.md` при изменении счетчиков тестов.

## Не входит

- другие планы и формулировки;
- `app.semantic.source` и семантический исполнитель;
- контракт API;
- интеграционные тесты.

## Контракт

Не меняется. `POST /ask` на поддерживаемый вопрос о численности возвращает
отчёт `ChatReport` с 6 строками.

## Затрагиваемые файлы

- `backend/app/agent/tools/planner.py`;
- `backend/tests/test_semantic_runtime.py`;
- `ARCHITECTURE.md`.

## Инварианты

- 1: SQL по-прежнему проверенный параметризованный план, не текст модели;
- 4: соединение read-only через `semantic.source.connect`;
- 6: порог пяти сотрудников не меняется.

## План проверки

- `npm test` — новый регрессионный тест и весь набор;
- `npm run test:integration` — сценарий `test_headcount_by_enterprise_is_processed`;
- ручной вопрос: `ask('Численность по предприятиям за 2025 год', [])`.

## Допущения

- Причина — опечатка в относительном импорте, а не отсутствие модуля.

## Открытые вопросы

Нет.

