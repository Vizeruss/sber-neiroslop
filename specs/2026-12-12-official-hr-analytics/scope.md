# Фронт работ

## Возможности

| Capability | Тип | Где живёт |
| --- | --- | --- |
| `analytics/official` | новая | `/ask`, `/overview`, `/analytics`, `/refresh`, `/meta` |

## Входит

- продакшн-аналитика по официальной БД `backend/data/official/hr_synthetic.sqlite`;
- `POST /ask`: проверенные планы семантического слоя, проверенный Text-to-SQL для составных вопросов, резервный режим при отказе LLM;
- `GET /overview`, `GET /analytics`, `POST /refresh`, `GET /meta`;
- валидация SQL модели (`validate_model_sql`) и авторизатор `semantic.executor.execute`;
- отказ на персональные данные и изменение базы до генерации;
- обновление `ARCHITECTURE.md` при изменении поведения.

## Не входит

- старая компактная `hr.db` и `backend/app/core/` — только регрессии и библиотечный контракт;
- PostgreSQL для основной аналитики;
- персональные данные и индивидуальные оклады;
- официальная методика текучести — используется прокси.

## Контракт

- `/ask` `{question≤2000, history≤30}` → отчёт `{columns, rows, sql, parameters, title, format, mode, chart_type, text_summary, mode_source, methodology, synthetic, metric_spec?}` или `{answer}`.
- `/overview` → `{headcount, rate, average, trend[], groups, deviations[], period_end, hire, dismissal, transfer, synthetic}`.
- `/analytics` → `{metric, period_end, rows, sql, parameters, synthetic}`.
- `/refresh` → `{sql, metric_spec?, parameters?}`.
- `/meta` — справочники.
- Ошибки: `400` неподдерживаемые параметры, `422` отклонённый SQL/спека.

## Затрагиваемые файлы

- `backend/app/agent/`, `backend/app/semantic/`;
- `backend/app/routers/{ask,overview,analytics,refresh,meta,health}.py`;
- `backend/app/overview.py`, `backend/app/settings.py`;
- `backend/data/official/`;
- `backend/tests/test_semantic_*.py`, `backend/tests/test_prod_routes.py`.

## Инварианты

1–7, 9, 10 — соблюдаются read-only соединением, авторизатором `semantic.executor.execute`, `validate_model_sql`, белыми списками и лимитами. Инвариант 8 переформулирован: официальный путь считает средний возраст по группе ≥ 5 сотрудников, но не выдаёт индивидуальные значения.

## План проверки

- `npm test` — зелёный;
- `npm run build` — зелёный;
- `cd backend && python -m app.semantic.check_reference` — `PASS=28 FAIL=0 SKIP=4`;
- ручные сценарии по `acceptance.md`.

## Допущения

- Официальный датасет — источник истины продакшн-аналитики.
- `hr.db` обслуживает только старый контракт и регрессионные тесты.
- PostgreSQL для основной аналитики не реализован (`DB_DRIVER=sqlite`).

## Открытые вопросы

Нет.
