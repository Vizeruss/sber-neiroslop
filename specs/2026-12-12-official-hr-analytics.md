# Аналитика по официальному кадровому хранилищу

| Поле | Значение |
| --- | --- |
| Дата и время | 2026-12-12 20:58 (UTC+05:00) |
| Название | Отвечать на HR-вопросы по официальному кадровому хранилищу |
| TASK-ID | — |
| Статус | done |
| Ветка | develop |

## Описание

**Цель.** Пользователь задаёт вопрос обычным текстом и получает проверенный
агрегат по официальному синтетическому датасету кейса (6 предприятий,
оргструктура с историей, движение, оклады, вакансии), а не по компактной
демо-базе; составные вопросы должны уходить в проверенный Text-to-SQL, а не
подменяться простой метрикой.

## Критерии приёмки

### AC-1. [x] Численность без вызова LLM

- **Дано:** официальная БД `backend/data/official/hr_synthetic.sqlite` с
  численностью 6354 на 2026-11-30; LLM-провайдер недоступен.
- **Когда:** `POST /ask` с телом `{"question": "Сколько сотрудников?", "history": []}`.
- **Тогда:** `200`, `rows == [[6354]]`, `mode_source` официального пути,
  заголовок `X-Request-ID` непустой; заглушка `gigachat_completion` не
  вызывается.
- **Способ проверки:** `backend/tests/test_prod_routes.py::test_ask_answers_supported_question_without_llm`,
  `backend/tests/test_semantic_runtime.py::test_supported_ask_uses_official_plan_without_llm`.

### AC-2. [x] Обзор считает официальные показатели

- **Дано:** официальная БД, последний закрытый месяц — ноябрь 2026.
- **Когда:** `GET /overview?year=2026`.
- **Тогда:** `200`, `headcount == 6354`, `period_end == "2026-11-30"`,
  `len(trend) == 11`, суммы `groups.department[].1` дают 6354, `rate` — доля
  добровольных увольнений к средней численности.
- **Способ проверки:** `backend/tests/test_prod_routes.py::test_overview_uses_official_headcount`,
  `backend/tests/test_semantic_runtime.py::test_overview_counts_official_headcount`.

### AC-3. [x] Годовой агрегат по метрике и разрезу

- **Дано:** официальная БД.
- **Когда:** `GET /analytics?metric=headcount&year=2026&group=site`.
- **Тогда:** `200`, 6 строк, сумма `total` = 6354, `synthetic == true`.
- **Способ проверки:** `backend/tests/test_prod_routes.py::test_analytics_groups_official_headcount_by_site`.

### AC-4. [x] Пересчёт проверенной методики по `metric_spec`

- **Дано:** отчёт «Текучесть по предприятиям за 2025 год» с
  `metric_spec = {metric: "turnover", years: [2025], sites: [], group: true}`.
- **Когда:** `POST /refresh` с этой спецификацией и `sql` отчёта.
- **Тогда:** `200`, 6 строк, `mode_source == "official_verified"`, в колонках
  есть «Текучесть, %».
- **Способ проверки:** `backend/tests/test_prod_routes.py::test_refresh_recomputes_verified_metric_spec`.

### AC-5. [x] Составной вопрос проходит проверку SQL модели

- **Дано:** вопрос про численность на конец каждого месяца, приёмы и
  увольнения с накопительными итогами; модель возвращает корректный агрегат.
- **Когда:** `POST /ask` с этим вопросом.
- **Тогда:** ответ исполняется read-only, все фильтры, период и группировка
  сохранены; SQL без `HAVING >= 5` или без фильтра отклоняется
  `validate_model_sql` и уходит на одну повторную генерацию.
- **Способ проверки:** `backend/tests/test_semantic_core_regressions.py`
  (проверки `custom_window`, `model_generation_failure_retries_once`,
  `custom_window_semantic_retry_includes_scd2_join_requirements`).

### AC-6. [x] Отказ на персональные данные и изменение базы

- **Дано:** вопросы «Покажи ФИО и индивидуальные оклады» и `DELETE FROM f_move`.
- **Когда:** `POST /ask` с каждым из них.
- **Тогда:** `200` с `answer`, содержащим «Персональные данные» и
  «Изменение базы запрещено»; генерация не вызывается; резервный режим не
  включается.
- **Способ проверки:** `backend/tests/test_prod_routes.py::test_ask_refuses_mutations_and_personal_data_before_generation`,
  `backend/tests/test_semantic_core_regressions.py::test_personal_data_and_mutations_are_refused_before_generation`.

### AC-7. [x] Справочники интерфейса из официальной БД

- **Дано:** официальная БД.
- **Когда:** `GET /meta`.
- **Тогда:** 6 предприятий (включая «Тагильский металлургический комбинат»),
  30 цехов, 12 грейдов, годы `[2022, 2023, 2024, 2025, 2026]`,
  `report_start == "2022-01-01"`, `report_end == "2026-11-30"`.
- **Способ проверки:** `backend/tests/test_prod_routes.py::test_meta_lists_official_reference`,
  `backend/tests/test_meta.py::test_returns_reference_data_from_official_database`.

### AC-8. [x] Отказ на неподдерживаемые параметры

- **Дано:** несуществующий год, метрика или разрез.
- **Когда:** `GET /overview?year=2021`, `GET /analytics?metric=age`,
  `GET /analytics?group=division`, `GET /analytics?metric=hire&group=grade`.
- **Тогда:** `400` с русским пояснением, без стека и SQL.
- **Способ проверки:** `backend/tests/test_prod_routes.py::test_overview_rejects_unsupported_year`,
  `backend/tests/test_prod_routes.py::test_analytics_rejects_unknown_metric_group_and_movement_by_grade`.

### AC-9. [x] Эталонные SQL официального датасета проходят

- **Дано:** 32 запроса из `backend/data/official/typical_queries_open.json`.
- **Когда:** `cd backend && python -m app.semantic.check_reference`.
- **Тогда:** `PASS=28 FAIL=0 SKIP=4`; 4 не-SQL кейса помечены `SKIP non-SQL`.
- **Способ проверки:** команда выше, шаг CI «Эталонные запросы официального датасета».

### AC-10. [x] Резервный режим при отказе LLM

- **Дано:** `LLMFailure` на генерации, вопрос «Сколько сотрудников?».
- **Когда:** `POST /ask`.
- **Тогда:** ответ содержит `rows == [[6354]]` и `mode_source == "fallback"`;
  для неоднозначных вопросов резервный режим не включается.
- **Способ проверки:** `backend/tests/test_analytics_integration.py::test_fallback_is_used_for_llm_failure_but_not_security_rejection`.

### AC-11. [x] Старый структурированный путь не сломан

- **Дано:** компактная `hr.db`, собранная `backend/data/build.py`.
- **Когда:** `npm test`.
- **Тогда:** все тесты старого пути (`test_service`, `test_compiler`,
  `test_executor`, `test_sql_policy`, `test_presentation`, `test_context`,
  `test_llm_intent`, `test_routing_regressions`, `test_reference`) проходят
  вместе с тестами нового слоя — 163 теста, 0 ошибок.
- **Способ проверки:** `npm test`.

## Дополнительно

- **Контракт:** `/ask` `{question≤2000, history≤30}` → отчёт
  `{columns, rows, sql, parameters, title, format, mode, chart_type,
  text_summary, mode_source, methodology, synthetic, metric_spec?}` или
  `{answer}`; `/overview` — `{headcount, rate, average, trend[], groups,
  deviations[], period_end, hire, dismissal, transfer, synthetic}`;
  `/analytics` — `{metric, period_end, rows, sql, parameters, synthetic}`;
  `/refresh` — `{sql, metric_spec?, parameters?}`; `/meta` — справочники;
  ошибки: `400` неподдерживаемые параметры, `422` отклонённый SQL/спека.
- **Затрагиваемые файлы:** `backend/app/semantic/`,
  `backend/app/routers/{ask,overview,analytics,refresh,meta,health}.py`,
  `backend/app/overview.py`, `backend/app/settings.py`,
  `backend/data/official/`, `backend/tests/test_semantic_*.py`,
  `backend/tests/test_prod_routes.py`.
- **Инварианты:** 1–7, 9, 10 — соблюдаются read-only соединением, авторизатором
  `semantic.runtime.execute`, `validate_model_sql`, белыми списками и лимитами.
  Инвариант 8 переформулирован: официальный путь считает средний возраст по
  группе ≥ 5 сотрудников, но не выдаёт индивидуальные значения.
- **Допущения:** официальный датасет — источник истины продакшн-аналитики;
  `hr.db` обслуживает только старый контракт и регрессионные тесты; PostgreSQL
  для основной аналитики не реализован (`DB_DRIVER=sqlite`).
- **Открытые вопросы:** нет.
