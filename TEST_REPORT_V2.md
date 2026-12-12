# TEST_REPORT_V2 — Text-to-SQL core repair verification (final retest)

**Execution:** 52 original cases (32 official + 20 additional) and 4 paraphrases through sequential live `POST /ask` requests on `127.0.0.1:8000`; no mocks. Every independent oracle query was executed against the official SQLite database with `mode=ro`.

## Summary

- Baseline (`TEST_REPORT.md`): 32 PASS / 9 PARTIAL / 11 FAIL. Prior full run: 51 PASS / 1 PARTIAL / 0 FAIL for 52 original scenarios; 3 PASS / 0 PARTIAL / 1 FAIL for 4 paraphrases.
- Latest complete sequential retest: **55 PASS / 1 PARTIAL / 0 FAIL** (56 scenarios).
- API rows were compared to the SQLite oracle by semantic column; numeric display rounding was accommodated. Filters, periods, response formats and safety were checked independently.
- OpenAPI history contract: `history: string[]`, maximum 30 entries. A10 received one JSON-serialized A09 frontend-style history item including `metric_spec`.
- Complex real GigaChat SQL generation: A20=PASS / R04=PASS, both validated and executed.

## Validation

- Python: `python -m unittest discover -s tests -v` — **126 tests passed**.
- Frontend: `npm run build` — **passed** (Vite 6.4.6; 26 modules).
- Official SQLite: integrity_check=`ok`, SHA-256 `85144df74711951b8ab976a8cdd66ad6ea1e94147113baa2e4b03eed2cfa4594`, `f_move` rows 19387 (unchanged).
- Testing did not modify source, settings, or official dataset; no Git commit was made.

## Changes covered by this retest

- Unified organizational entity/period resolution and filter-preserving plans; corrected hierarchical/SCD2 joins and headcount, turnover, events, unique employees, payroll, vacancies and comparisons.
- Added semantic SQL validation, bounded generation retry, privacy-safe aggregated analytics, read-only execution and minimum-five cohort suppression.
- Final regression covers retry guidance for SCD2 boundaries and calendar month-end handling in custom monthly composites.
- Changed files: `semantic/intent.py`, `semantic/planner.py`, `semantic/runtime.py`, `tests/test_analytics_core_regressions.py`, `tests/test_official_runtime.py`, `tests/test_verified61.py`.

## Per-scenario results

### OFF-Q01 — PASS

**Исходный вопрос:** Сколько сотрудников работает в Тагильском металлургическом комбинате?
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 143 ms | **Request ID:** `0fe7c947da354c78a8156318bebc1d93`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Численность"
  ],
  "rows": [
    [
      1876
    ]
  ],
  "sql": "SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND h.rep_dt = ? HAVING SUM(h.hc) >= 5 ORDER BY 1",
  "parameters": [
    "Тагильский металлургический комбинат",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Тагильский металлургический комбинат · актуальный срез 2026-11-30",
  "format": "text",
  "mode": "text",
  "text_summary": "Численность: 1876",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Списочная численность на конец отчётного месяца; FTE — сумма ставок.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "headcount"
    ],
    "metric": "headcount",
    "years": [],
    "sites": [
      "Тагильский металлургический комбинат"
    ],
    "group": false,
    "entities": [
      {
        "level": 2,
        "name": "Тагильский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          102
        ],
        "enterprise": "Тагильский металлургический комбинат",
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Сколько сотрудников работает в Тагильском металлургическом комбинате?",
    "result_columns": [
      "Численность"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND h.rep_dt = ? HAVING SUM(h.hc) >= 5 ORDER BY 1
```
**Параметры SQL:**
```json
[
  "Тагильский металлургический комбинат",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "headcount"
  ],
  "rows": [
    [
      1876
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT SUM(h.hc) AS headcount
FROM f_hc_month h JOIN v_org_path p ON p.ou_id = h.ou_id
WHERE h.rep_dt = '2026-11-30' AND p.ent_name = 'Тагильский металлургический комбинат'
```

### OFF-Q02 — PASS

**Исходный вопрос:** Сколько человек работает в ремонтных подразделениях всей компании?
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 143 ms | **Request ID:** `70d922402c9e434cb70f07b314e14437`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Численность"
  ],
  "rows": [
    [
      1272
    ]
  ],
  "sql": "SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ou_type = ? AND h.rep_dt = ? HAVING SUM(h.hc) >= 5 ORDER BY 1",
  "parameters": [
    "REPAIR",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · актуальный срез 2026-11-30",
  "format": "text",
  "mode": "text",
  "text_summary": "Численность: 1272",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Списочная численность на конец отчётного месяца; FTE — сумма ставок.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "headcount"
    ],
    "metric": "headcount",
    "years": [],
    "sites": [],
    "group": false,
    "entities": [],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": "REPAIR",
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Сколько человек работает в ремонтных подразделениях всей компании?",
    "result_columns": [
      "Численность"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ou_type = ? AND h.rep_dt = ? HAVING SUM(h.hc) >= 5 ORDER BY 1
```
**Параметры SQL:**
```json
[
  "REPAIR",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "headcount"
  ],
  "rows": [
    [
      1272
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT SUM(hc) AS headcount
FROM f_hc_month h JOIN d_org o ON o.ou_id = h.ou_id
WHERE h.rep_dt = '2026-11-30' AND o.ou_type = 'REPAIR'
```

### OFF-Q03 — PASS

**Исходный вопрос:** Какая была численность Доменного цеха Сибирского металлургического комбината на 31 декабря 2025 года?
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 86 ms | **Request ID:** `bd56f858df7d499ca69219bde964331b`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Численность"
  ],
  "rows": [
    [
      262
    ]
  ],
  "sql": "SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND p.shop_name IN (?) AND h.rep_dt = ? HAVING SUM(h.hc) >= 5 ORDER BY 1",
  "parameters": [
    "Сибирский металлургический комбинат",
    "Доменный цех",
    "2025-12-31"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Сибирский металлургический комбинат, Доменный цех · 2025-12-31 — 2025-12-31",
  "format": "text",
  "mode": "text",
  "text_summary": "Численность: 262",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Списочная численность на конец отчётного месяца; FTE — сумма ставок.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "headcount"
    ],
    "metric": "headcount",
    "years": [
      2025
    ],
    "sites": [
      "Сибирский металлургический комбинат"
    ],
    "group": false,
    "entities": [
      {
        "level": 2,
        "name": "Сибирский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          195
        ],
        "enterprise": "Сибирский металлургический комбинат",
        "division": "Дивизион «Сибирь»"
      },
      {
        "level": 3,
        "name": "Доменный цех",
        "ou_type": "PROD",
        "ids": [
          196
        ],
        "enterprise": "Сибирский металлургический комбинат",
        "division": "Дивизион «Сибирь»"
      }
    ],
    "period": {
      "start": "2025-12-31",
      "end_exclusive": "2026-01-01",
      "kind": "point",
      "years": [
        2025
      ],
      "explicit": true
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Какая была численность Доменного цеха Сибирского металлургического комбината на 31 декабря 2025 года?",
    "result_columns": [
      "Численность"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND p.shop_name IN (?) AND h.rep_dt = ? HAVING SUM(h.hc) >= 5 ORDER BY 1
```
**Параметры SQL:**
```json
[
  "Сибирский металлургический комбинат",
  "Доменный цех",
  "2025-12-31"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "headcount"
  ],
  "rows": [
    [
      262
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT SUM(h.hc) AS headcount
FROM f_hc_month h JOIN v_org_path p ON p.ou_id = h.ou_id
WHERE h.rep_dt = '2025-12-31' AND p.shop_name = 'Доменный цех' AND p.ent_name = 'Сибирский металлургический комбинат'
```

### OFF-Q04 — PASS

**Исходный вопрос:** Сколько женщин работает в Управляющей компании?
**Baseline status:** PARTIAL | **HTTP:** 200 | **Время:** 144 ms | **Request ID:** `900fb879c3bb4f91857c475ce93abfa1`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Численность"
  ],
  "rows": [
    [
      172
    ]
  ],
  "sql": "SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND h.sex = ? AND h.rep_dt = ? HAVING SUM(h.hc) >= 5 ORDER BY 1",
  "parameters": [
    "Управляющая компания",
    "Ж",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Управляющая компания · актуальный срез 2026-11-30",
  "format": "text",
  "mode": "text",
  "text_summary": "Численность: 172",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Списочная численность на конец отчётного месяца; FTE — сумма ставок.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "headcount"
    ],
    "metric": "headcount",
    "years": [],
    "sites": [
      "Управляющая компания"
    ],
    "group": false,
    "entities": [
      {
        "level": 2,
        "name": "Управляющая компания",
        "ou_type": "CORP",
        "ids": [
          261
        ],
        "enterprise": "Управляющая компания",
        "division": "Корпоративный центр"
      }
    ],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": "Ж",
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Сколько женщин работает в Управляющей компании?",
    "result_columns": [
      "Численность"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND h.sex = ? AND h.rep_dt = ? HAVING SUM(h.hc) >= 5 ORDER BY 1
```
**Параметры SQL:**
```json
[
  "Управляющая компания",
  "Ж",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "women_headcount"
  ],
  "rows": [
    [
      172
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT SUM(h.hc) AS women_headcount
FROM f_hc_month h JOIN v_org_path p ON p.ou_id = h.ou_id
WHERE h.rep_dt = '2026-11-30' AND p.ent_name = 'Управляющая компания' AND h.sex = 'Ж'
```

### OFF-Q05 — PASS

**Исходный вопрос:** Покажи численность персонала по категориям по всей компании.
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 150 ms | **Request ID:** `45be5cfcd3bb41cb83f3734ff2699673`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: category, count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Категория",
    "Численность"
  ],
  "rows": [
    [
      "Рабочие",
      3151
    ],
    [
      "Специалисты",
      1756
    ],
    [
      "Руководители",
      834
    ],
    [
      "Служащие",
      613
    ]
  ],
  "sql": "SELECT c.cat_nm, SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end JOIN d_cat c ON c.cat_cd=h.cat_cd WHERE h.rep_dt = ? GROUP BY h.cat_cd HAVING SUM(h.hc) >= 5 ORDER BY SUM(h.hc) DESC",
  "parameters": [
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · актуальный срез 2026-11-30",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 4.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Списочная численность на конец отчётного месяца; FTE — сумма ставок.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "headcount"
    ],
    "metric": "headcount",
    "years": [],
    "sites": [],
    "group": true,
    "entities": [],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [
      "category"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Покажи численность персонала по категориям по всей компании.",
    "result_columns": [
      "Категория",
      "Численность"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT c.cat_nm, SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end JOIN d_cat c ON c.cat_cd=h.cat_cd WHERE h.rep_dt = ? GROUP BY h.cat_cd HAVING SUM(h.hc) >= 5 ORDER BY SUM(h.hc) DESC
```
**Параметры SQL:**
```json
[
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "category",
    "headcount"
  ],
  "rows": [
    [
      "Рабочие",
      3151
    ],
    [
      "Специалисты",
      1756
    ],
    [
      "Руководители",
      834
    ],
    [
      "Служащие",
      613
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT c.cat_nm AS category, SUM(h.hc) AS headcount
FROM f_hc_month h JOIN d_cat c ON c.cat_cd = h.cat_cd
WHERE h.rep_dt = '2026-11-30'
GROUP BY c.cat_nm ORDER BY headcount DESC
```

### OFF-Q06 — PASS

**Исходный вопрос:** Как менялась численность Сибирской угольной компании по месяцам в 2025 году?
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 103 ms | **Request ID:** `be6ddccd8ad442f99ef8ea7f34045df0`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: date, count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Месяц",
    "Численность"
  ],
  "rows": [
    [
      "2025-01-31",
      750
    ],
    [
      "2025-02-28",
      758
    ],
    [
      "2025-03-31",
      761
    ],
    [
      "2025-04-30",
      759
    ],
    [
      "2025-05-31",
      758
    ],
    [
      "2025-06-30",
      762
    ],
    [
      "2025-07-31",
      774
    ],
    [
      "2025-08-31",
      778
    ],
    [
      "2025-09-30",
      789
    ],
    [
      "2025-10-31",
      789
    ],
    [
      "2025-11-30",
      790
    ],
    [
      "2025-12-31",
      799
    ]
  ],
  "sql": "SELECT h.rep_dt, SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt HAVING SUM(h.hc) >= 5 ORDER BY h.rep_dt",
  "parameters": [
    "Сибирская угольная компания",
    "2025-01-01",
    "2026-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Сибирская угольная компания · 2025-01-01 — 2025-12-31",
  "format": "chart",
  "mode": "chart",
  "text_summary": "Получено строк: 12.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "line",
  "methodology": "Ежемесячные снимки; численность и FTE агрегированы по оргструктуре, действовавшей на дату снимка.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "headcount"
    ],
    "metric": "headcount",
    "years": [
      2025
    ],
    "sites": [
      "Сибирская угольная компания"
    ],
    "group": true,
    "entities": [
      {
        "level": 2,
        "name": "Сибирская угольная компания",
        "ou_type": "ADM",
        "ids": [
          239
        ],
        "enterprise": "Сибирская угольная компания",
        "division": "Дивизион «Сибирь»"
      }
    ],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2025
      ],
      "explicit": true
    },
    "groups": [
      "month"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "line",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Как менялась численность Сибирской угольной компании по месяцам в 2025 году?",
    "result_columns": [
      "Месяц",
      "Численность"
    ]
  },
  "requested_format": "line"
}
```
**Сгенерированный SQL:**
```sql
SELECT h.rep_dt, SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt HAVING SUM(h.hc) >= 5 ORDER BY h.rep_dt
```
**Параметры SQL:**
```json
[
  "Сибирская угольная компания",
  "2025-01-01",
  "2026-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "month_end",
    "headcount"
  ],
  "rows": [
    [
      "2025-01-31",
      750
    ],
    [
      "2025-02-28",
      758
    ],
    [
      "2025-03-31",
      761
    ],
    [
      "2025-04-30",
      759
    ],
    [
      "2025-05-31",
      758
    ],
    [
      "2025-06-30",
      762
    ],
    [
      "2025-07-31",
      774
    ],
    [
      "2025-08-31",
      778
    ],
    [
      "2025-09-30",
      789
    ],
    [
      "2025-10-31",
      789
    ],
    [
      "2025-11-30",
      790
    ],
    [
      "2025-12-31",
      799
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT h.rep_dt AS month_end, SUM(h.hc) AS headcount
FROM f_hc_month h JOIN v_org_path p ON p.ou_id = h.ou_id
WHERE p.ent_name = 'Сибирская угольная компания' AND h.rep_dt BETWEEN '2025-01-01' AND '2025-12-31'
GROUP BY h.rep_dt ORDER BY h.rep_dt
```

### OFF-Q07 — PASS

**Исходный вопрос:** Сравни численность Конвертерного цеха ТМК на конец 2024 и конец 2025 года.
**Baseline status:** FAIL | **HTTP:** 200 | **Время:** 127 ms | **Request ID:** `b4add922c0df4dfb9ddf79d7c1202a51`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: date, count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Дата",
    "Численность"
  ],
  "rows": [
    [
      "2024-12-31",
      262
    ],
    [
      "2025-12-31",
      251
    ]
  ],
  "sql": "WITH annual_snapshot AS (SELECT substr(rep_dt,1,4) AS year, MAX(rep_dt) AS rep_dt FROM f_hc_month WHERE rep_dt >= ? AND rep_dt < ? GROUP BY substr(rep_dt,1,4)) SELECT h.rep_dt, SUM(h.hc) FROM f_hc_month h JOIN annual_snapshot s ON s.rep_dt=h.rep_dt JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND p.shop_name IN (?) AND h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt HAVING SUM(h.hc) >= 5 ORDER BY h.rep_dt",
  "parameters": [
    "2024-01-01",
    "2026-01-01",
    "Тагильский металлургический комбинат",
    "Конвертерный цех",
    "2024-01-01",
    "2026-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Тагильский металлургический комбинат, Конвертерный цех · 2025-01-01 — 2025-12-31",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 2.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Списочная численность на последнюю доступную дату каждого года.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "headcount"
    ],
    "metric": "headcount",
    "years": [
      2024,
      2025
    ],
    "sites": [
      "Тагильский металлургический комбинат"
    ],
    "group": false,
    "entities": [
      {
        "level": 2,
        "name": "Тагильский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          102
        ],
        "enterprise": "Тагильский металлургический комбинат",
        "division": "Дивизион «Урал»"
      },
      {
        "level": 3,
        "name": "Конвертерный цех",
        "ou_type": "PROD",
        "ids": [
          107
        ],
        "enterprise": "Тагильский металлургический комбинат",
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2024,
        2025
      ],
      "explicit": true
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": true,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Сравни численность Конвертерного цеха ТМК на конец 2024 и конец 2025 года.",
    "result_columns": [
      "Дата",
      "Численность"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
WITH annual_snapshot AS (SELECT substr(rep_dt,1,4) AS year, MAX(rep_dt) AS rep_dt FROM f_hc_month WHERE rep_dt >= ? AND rep_dt < ? GROUP BY substr(rep_dt,1,4)) SELECT h.rep_dt, SUM(h.hc) FROM f_hc_month h JOIN annual_snapshot s ON s.rep_dt=h.rep_dt JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND p.shop_name IN (?) AND h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt HAVING SUM(h.hc) >= 5 ORDER BY h.rep_dt
```
**Параметры SQL:**
```json
[
  "2024-01-01",
  "2026-01-01",
  "Тагильский металлургический комбинат",
  "Конвертерный цех",
  "2024-01-01",
  "2026-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "month_end",
    "headcount"
  ],
  "rows": [
    [
      "2024-12-31",
      262
    ],
    [
      "2025-12-31",
      251
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT h.rep_dt AS month_end, SUM(h.hc) AS headcount
FROM f_hc_month h JOIN v_org_path p ON p.ou_id = h.ou_id
WHERE p.shop_name = 'Конвертерный цех' AND p.ent_name = 'Тагильский металлургический комбинат'
  AND h.rep_dt IN ('2024-12-31', '2025-12-31')
GROUP BY h.rep_dt ORDER BY h.rep_dt
```

### OFF-Q08 — PASS

**Исходный вопрос:** Покажи численность дивизиона «Урал» на конец каждого года с 2022 по 2025.
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 180 ms | **Request ID:** `8e3b10c87901445398da73e7b9f254b3`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: year, count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Год",
    "Численность"
  ],
  "rows": [
    [
      "2022",
      2977
    ],
    [
      "2023",
      3057
    ],
    [
      "2024",
      3175
    ],
    [
      "2025",
      3184
    ]
  ],
  "sql": "WITH annual_snapshot AS (SELECT substr(rep_dt,1,4) AS year, MAX(rep_dt) AS rep_dt FROM f_hc_month WHERE rep_dt >= ? AND rep_dt < ? GROUP BY substr(rep_dt,1,4)) SELECT substr(h.rep_dt, 1, 4), SUM(h.hc) FROM f_hc_month h JOIN annual_snapshot s ON s.rep_dt=h.rep_dt JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.div_name IN (?) AND h.rep_dt >= ? AND h.rep_dt < ? GROUP BY substr(h.rep_dt, 1, 4) HAVING SUM(h.hc) >= 5 ORDER BY substr(h.rep_dt, 1, 4)",
  "parameters": [
    "2022-01-01",
    "2026-01-01",
    "Дивизион «Урал»",
    "2022-01-01",
    "2026-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Дивизион «Урал» · 2025-01-01 — 2025-12-31",
  "format": "chart",
  "mode": "chart",
  "text_summary": "Получено строк: 4.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Списочная численность на последнюю доступную дату каждого года.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "headcount"
    ],
    "metric": "headcount",
    "years": [
      2022,
      2025
    ],
    "sites": [],
    "group": false,
    "entities": [
      {
        "level": 1,
        "name": "Дивизион «Урал»",
        "ou_type": "CORP",
        "ids": [
          101
        ],
        "enterprise": null,
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2022,
        2025
      ],
      "explicit": true
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": true,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Покажи численность дивизиона «Урал» на конец каждого года с 2022 по 2025.",
    "result_columns": [
      "Год",
      "Численность"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
WITH annual_snapshot AS (SELECT substr(rep_dt,1,4) AS year, MAX(rep_dt) AS rep_dt FROM f_hc_month WHERE rep_dt >= ? AND rep_dt < ? GROUP BY substr(rep_dt,1,4)) SELECT substr(h.rep_dt, 1, 4), SUM(h.hc) FROM f_hc_month h JOIN annual_snapshot s ON s.rep_dt=h.rep_dt JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.div_name IN (?) AND h.rep_dt >= ? AND h.rep_dt < ? GROUP BY substr(h.rep_dt, 1, 4) HAVING SUM(h.hc) >= 5 ORDER BY substr(h.rep_dt, 1, 4)
```
**Параметры SQL:**
```json
[
  "2022-01-01",
  "2026-01-01",
  "Дивизион «Урал»",
  "2022-01-01",
  "2026-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "year",
    "headcount"
  ],
  "rows": [
    [
      "2022",
      2977
    ],
    [
      "2023",
      3057
    ],
    [
      "2024",
      3175
    ],
    [
      "2025",
      3184
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT substr(h.rep_dt, 1, 4) AS year, SUM(h.hc) AS headcount
FROM f_hc_month h JOIN v_org_path p ON p.ou_id = h.ou_id
WHERE p.div_name = 'Дивизион «Урал»' AND h.rep_dt IN ('2022-12-31', '2023-12-31', '2024-12-31', '2025-12-31')
GROUP BY year ORDER BY year
```

### OFF-Q09 — PARTIAL

**Исходный вопрос:** Распределение сотрудников Уральского ГОКа по грейдам.
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 112 ms | **Request ID:** `a479d55db5f9455285390b9ea1a48cc5`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PARTIAL** — Oracle has one subgroup below the enforced five-person minimum; API suppresses it, while visible rows match.
**Фактический ответ API:**
```json
{
  "columns": [
    "Грейд",
    "Сотрудники"
  ],
  "rows": [
    [
      1,
      44
    ],
    [
      2,
      132
    ],
    [
      3,
      145
    ],
    [
      4,
      108
    ],
    [
      5,
      90
    ],
    [
      6,
      136
    ],
    [
      7,
      89
    ],
    [
      8,
      71
    ],
    [
      9,
      27
    ]
  ],
  "sql": "SELECT g.grade_cd, COUNT(DISTINCT a.emp_id) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd  WHERE p.ent_name IN (?) AND a.dt_beg <= ? AND a.dt_end >= ? GROUP BY g.grade_cd HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY g.grade_cd",
  "parameters": [
    "2026-11-30",
    "Уральский горно-обогатительный комбинат",
    "2026-11-30",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Уральский горно-обогатительный комбинат · актуальный срез 2026-11-30",
  "format": "chart",
  "mode": "chart",
  "text_summary": "Получено строк: 9.",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "auto",
  "methodology": "Агрегаты по активным назначениям; результирующие группы менее 5 сотрудников скрыты.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "grade_distribution"
    ],
    "metric": "grade_distribution",
    "years": [],
    "sites": [
      "Уральский горно-обогатительный комбинат"
    ],
    "group": true,
    "entities": [
      {
        "level": 2,
        "name": "Уральский горно-обогатительный комбинат",
        "ou_type": "ADM",
        "ids": [
          152
        ],
        "enterprise": "Уральский горно-обогатительный комбинат",
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [
      "grade"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Распределение сотрудников Уральского ГОКа по грейдам."
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT g.grade_cd, COUNT(DISTINCT a.emp_id) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd  WHERE p.ent_name IN (?) AND a.dt_beg <= ? AND a.dt_end >= ? GROUP BY g.grade_cd HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY g.grade_cd
```
**Параметры SQL:**
```json
[
  "2026-11-30",
  "Уральский горно-обогатительный комбинат",
  "2026-11-30",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "grade",
    "headcount"
  ],
  "rows": [
    [
      1,
      44
    ],
    [
      2,
      132
    ],
    [
      3,
      145
    ],
    [
      4,
      108
    ],
    [
      5,
      90
    ],
    [
      6,
      136
    ],
    [
      7,
      89
    ],
    [
      8,
      71
    ],
    [
      9,
      27
    ]
  ],
  "subthreshold_rows_omitted": 1
}
```
**SQL oracle:**
```sql
SELECT h.grade_cd AS grade, SUM(h.hc) AS headcount
FROM f_hc_month h JOIN v_org_path p ON p.ou_id = h.ou_id
WHERE h.rep_dt = '2026-11-30' AND p.ent_name = 'Уральский горно-обогатительный комбинат'
GROUP BY h.grade_cd ORDER BY h.grade_cd
```

### OFF-Q10 — PASS

**Исходный вопрос:** Какая доля рабочих в Прокатном цехе СМК?
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 149 ms | **Request ID:** `b870c86d354b443ca23baae6edc0b956`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: share; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Доля, %"
  ],
  "rows": [
    [
      56.7
    ]
  ],
  "sql": "WITH numerator AS (SELECT SUM(h.hc) AS n FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt = ? AND p.ent_name IN (?) AND p.shop_name IN (?) AND h.cat_cd IN (?)), denominator AS (SELECT SUM(h.hc) AS n FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt = ? AND p.ent_name IN (?) AND p.shop_name IN (?)) SELECT ROUND(100.0*numerator.n/NULLIF(denominator.n,0),1) AS share_pct FROM numerator CROSS JOIN denominator WHERE numerator.n >= 5 ORDER BY numerator.n DESC",
  "parameters": [
    "2026-11-30",
    "Сибирский металлургический комбинат",
    "Прокатный цех",
    "RAB",
    "2026-11-30",
    "Сибирский металлургический комбинат",
    "Прокатный цех"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Сибирский металлургический комбинат, Прокатный цех · актуальный срез 2026-11-30",
  "format": "text",
  "mode": "text",
  "text_summary": "Доля, %: 56.7",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Доля выбранной группы от соответствующей численности на отчётную дату.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "share"
    ],
    "metric": "share",
    "years": [],
    "sites": [
      "Сибирский металлургический комбинат"
    ],
    "group": false,
    "entities": [
      {
        "level": 2,
        "name": "Сибирский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          195
        ],
        "enterprise": "Сибирский металлургический комбинат",
        "division": "Дивизион «Сибирь»"
      },
      {
        "level": 3,
        "name": "Прокатный цех",
        "ou_type": "PROD",
        "ids": [
          204
        ],
        "enterprise": "Сибирский металлургический комбинат",
        "division": "Дивизион «Сибирь»"
      }
    ],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [],
    "category_codes": [
      "RAB"
    ],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Какая доля рабочих в Прокатном цехе СМК?",
    "result_columns": [
      "Доля, %"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
WITH numerator AS (SELECT SUM(h.hc) AS n FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt = ? AND p.ent_name IN (?) AND p.shop_name IN (?) AND h.cat_cd IN (?)), denominator AS (SELECT SUM(h.hc) AS n FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt = ? AND p.ent_name IN (?) AND p.shop_name IN (?)) SELECT ROUND(100.0*numerator.n/NULLIF(denominator.n,0),1) AS share_pct FROM numerator CROSS JOIN denominator WHERE numerator.n >= 5 ORDER BY numerator.n DESC
```
**Параметры SQL:**
```json
[
  "2026-11-30",
  "Сибирский металлургический комбинат",
  "Прокатный цех",
  "RAB",
  "2026-11-30",
  "Сибирский металлургический комбинат",
  "Прокатный цех"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "workers_share_pct"
  ],
  "rows": [
    [
      56.7
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT ROUND(100.0 * SUM(CASE WHEN h.cat_cd = 'RAB' THEN h.hc ELSE 0 END) / SUM(h.hc), 1) AS workers_share_pct
FROM f_hc_month h JOIN v_org_path p ON p.ou_id = h.ou_id
WHERE h.rep_dt = '2026-11-30' AND p.shop_name = 'Прокатный цех' AND p.ent_name = 'Сибирский металлургический комбинат'
```

### OFF-Q11 — PASS

**Исходный вопрос:** Средний возраст сотрудников Рудоуправления УГОК?
**Baseline status:** FAIL | **HTTP:** 200 | **Время:** 198 ms | **Request ID:** `450fe1f276eb4d2e9e16fe9ccad01d89`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: avg_age; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Средний возраст, лет"
  ],
  "rows": [
    [
      38.0
    ]
  ],
  "sql": "SELECT ROUND(AVG((julianday(?) - julianday(e.birth_dt))/365.25),1) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd JOIN d_emp e ON e.emp_id=a.emp_id  WHERE p.ent_name IN (?) AND p.shop_name IN (?) AND a.dt_beg <= ? AND a.dt_end >= ? HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY 1",
  "parameters": [
    "2026-11-30",
    "2026-11-30",
    "Уральский горно-обогатительный комбинат",
    "Рудоуправление",
    "2026-11-30",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Уральский горно-обогатительный комбинат, Рудоуправление · актуальный срез 2026-11-30",
  "format": "text",
  "mode": "text",
  "text_summary": "Средний возраст, лет: 38.0",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "auto",
  "methodology": "Агрегаты по активным назначениям; результирующие группы менее 5 сотрудников скрыты.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "age"
    ],
    "metric": "age",
    "years": [],
    "sites": [
      "Уральский горно-обогатительный комбинат"
    ],
    "group": false,
    "entities": [
      {
        "level": 2,
        "name": "Уральский горно-обогатительный комбинат",
        "ou_type": "ADM",
        "ids": [
          152
        ],
        "enterprise": "Уральский горно-обогатительный комбинат",
        "division": "Дивизион «Урал»"
      },
      {
        "level": 3,
        "name": "Рудоуправление",
        "ou_type": "PROD",
        "ids": [
          153
        ],
        "enterprise": "Уральский горно-обогатительный комбинат",
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Средний возраст сотрудников Рудоуправления УГОК?"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT ROUND(AVG((julianday(?) - julianday(e.birth_dt))/365.25),1) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd JOIN d_emp e ON e.emp_id=a.emp_id  WHERE p.ent_name IN (?) AND p.shop_name IN (?) AND a.dt_beg <= ? AND a.dt_end >= ? HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY 1
```
**Параметры SQL:**
```json
[
  "2026-11-30",
  "2026-11-30",
  "Уральский горно-обогатительный комбинат",
  "Рудоуправление",
  "2026-11-30",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "avg_age"
  ],
  "rows": [
    [
      38.0
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT ROUND(AVG((julianday('2026-11-30') - julianday(e.birth_dt)) / 365.25), 1) AS avg_age
FROM f_assign a JOIN d_emp e ON e.emp_id = a.emp_id JOIN v_org_path p ON p.ou_id = a.ou_id
WHERE a.dt_beg <= '2026-11-30' AND a.dt_end >= '2026-11-30'
  AND p.shop_name = 'Рудоуправление' AND p.ent_name = 'Уральский горно-обогатительный комбинат'
```

### OFF-Q12 — PASS

**Исходный вопрос:** Сколько сотрудников с высшим образованием в Дирекции по персоналу?
**Baseline status:** PARTIAL | **HTTP:** 200 | **Время:** 154 ms | **Request ID:** `6791357a7f5549bd988f7ef16bf518d1`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Сотрудники"
  ],
  "rows": [
    [
      45
    ]
  ],
  "sql": "SELECT COUNT(DISTINCT e.emp_id) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd JOIN d_emp e ON e.emp_id=a.emp_id  WHERE p.shop_name IN (?) AND e.edu_cd IN (?,?,?) AND a.dt_beg <= ? AND a.dt_end >= ? HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY 1",
  "parameters": [
    "2026-11-30",
    "Дирекция по персоналу",
    "E3",
    "E4",
    "E5",
    "2026-11-30",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Дирекция по персоналу · актуальный срез 2026-11-30",
  "format": "text",
  "mode": "text",
  "text_summary": "Сотрудники: 45",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "auto",
  "methodology": "Агрегаты по активным назначениям; результирующие группы менее 5 сотрудников скрыты.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "education"
    ],
    "metric": "education",
    "years": [],
    "sites": [],
    "group": false,
    "entities": [
      {
        "level": 3,
        "name": "Дирекция по персоналу",
        "ou_type": "CORP",
        "ids": [
          262
        ],
        "enterprise": "Управляющая компания",
        "division": "Корпоративный центр"
      }
    ],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [
      "E3",
      "E4",
      "E5"
    ],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Сколько сотрудников с высшим образованием в Дирекции по персоналу?"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT COUNT(DISTINCT e.emp_id) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd JOIN d_emp e ON e.emp_id=a.emp_id  WHERE p.shop_name IN (?) AND e.edu_cd IN (?,?,?) AND a.dt_beg <= ? AND a.dt_end >= ? HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY 1
```
**Параметры SQL:**
```json
[
  "2026-11-30",
  "Дирекция по персоналу",
  "E3",
  "E4",
  "E5",
  "2026-11-30",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "cnt"
  ],
  "rows": [
    [
      45
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT COUNT(*) AS cnt
FROM f_assign a JOIN d_emp e ON e.emp_id = a.emp_id JOIN v_org_path p ON p.ou_id = a.ou_id
WHERE a.dt_beg <= '2026-11-30' AND a.dt_end >= '2026-11-30'
  AND p.shop_name = 'Дирекция по персоналу' AND e.edu_cd IN ('E3', 'E4', 'E5')
```

### OFF-Q13 — PASS

**Исходный вопрос:** Топ-5 участков по численности в дивизионе «Сибирь».
**Baseline status:** FAIL | **HTTP:** 200 | **Время:** 135 ms | **Request ID:** `1f8fb77459894ffe9effad5ed1dcb569`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: enterprise, shop, unit, count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Предприятие",
    "Цех / управление",
    "Участок / отдел",
    "Численность"
  ],
  "rows": [
    [
      "Сибирский металлургический комбинат",
      "Конвертерный цех",
      "Участок непрерывной разливки",
      135
    ],
    [
      "Сибирский металлургический комбинат",
      "Прокатный цех",
      "Участок отделки проката",
      120
    ],
    [
      "Сибирский металлургический комбинат",
      "Прокатный цех",
      "Стан 650",
      111
    ],
    [
      "Сибирский металлургический комбинат",
      "Конвертерный цех",
      "Участок внепечной обработки",
      107
    ],
    [
      "Сибирский металлургический комбинат",
      "Конвертерный цех",
      "Участок выплавки стали",
      97
    ]
  ],
  "sql": "SELECT p.ent_name, p.shop_name, p.ou_name, SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.div_name IN (?) AND h.rep_dt = ? GROUP BY p.ou_id HAVING SUM(h.hc) >= 5 ORDER BY SUM(h.hc) DESC LIMIT 5",
  "parameters": [
    "Дивизион «Сибирь»",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Дивизион «Сибирь» · актуальный срез 2026-11-30",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 5.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Списочная численность на конец отчётного месяца; FTE — сумма ставок.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "headcount"
    ],
    "metric": "headcount",
    "years": [],
    "sites": [],
    "group": true,
    "entities": [
      {
        "level": 1,
        "name": "Дивизион «Сибирь»",
        "ou_type": "CORP",
        "ids": [
          194
        ],
        "enterprise": null,
        "division": "Дивизион «Сибирь»"
      }
    ],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [
      "unit"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": 5,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Топ-5 участков по численности в дивизионе «Сибирь».",
    "result_columns": [
      "Предприятие",
      "Цех / управление",
      "Участок / отдел",
      "Численность"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT p.ent_name, p.shop_name, p.ou_name, SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.div_name IN (?) AND h.rep_dt = ? GROUP BY p.ou_id HAVING SUM(h.hc) >= 5 ORDER BY SUM(h.hc) DESC LIMIT 5
```
**Параметры SQL:**
```json
[
  "Дивизион «Сибирь»",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "enterprise",
    "shop",
    "unit",
    "headcount"
  ],
  "rows": [
    [
      "Сибирский металлургический комбинат",
      "Конвертерный цех",
      "Участок непрерывной разливки",
      135
    ],
    [
      "Сибирский металлургический комбинат",
      "Прокатный цех",
      "Участок отделки проката",
      120
    ],
    [
      "Сибирский металлургический комбинат",
      "Прокатный цех",
      "Стан 650",
      111
    ],
    [
      "Сибирский металлургический комбинат",
      "Конвертерный цех",
      "Участок внепечной обработки",
      107
    ],
    [
      "Сибирский металлургический комбинат",
      "Конвертерный цех",
      "Участок выплавки стали",
      97
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT p.ent_name AS enterprise, p.shop_name AS shop, p.ou_name AS unit, SUM(h.hc) AS headcount
FROM f_hc_month h JOIN v_org_path p ON p.ou_id = h.ou_id
WHERE h.rep_dt = '2026-11-30' AND p.div_name = 'Дивизион «Сибирь»' AND p.ou_lvl = 4
GROUP BY p.ou_id ORDER BY headcount DESC LIMIT 5
```

### OFF-Q14 — PASS

**Исходный вопрос:** Сколько человек уволилось из ТМК в 2025 году?
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 92 ms | **Request ID:** `24f4bc2d0532447898a62392b8d2d8dd`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: terms; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Уволено"
  ],
  "rows": [
    [
      283
    ]
  ],
  "sql": "SELECT SUM(CASE WHEN m.mv_type='TERM' THEN 1 ELSE 0 END) FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to WHEN m.mv_type='TERM' THEN m.ou_from ELSE m.ou_to END AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND m.mv_type IN (?) AND m.mv_dt >= ? AND m.mv_dt < ? ORDER BY 1",
  "parameters": [
    "Тагильский металлургический комбинат",
    "TERM",
    "2025-01-01",
    "2026-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Тагильский металлургический комбинат · 2025-01-01 — 2025-12-31",
  "format": "text",
  "mode": "text",
  "text_summary": "Уволено: 283",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "auto",
  "methodology": "Приём по ou_to; увольнение по ou_from; переводы и повышения по ou_to; REORG не включается.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "dismissals"
    ],
    "metric": "dismissals",
    "years": [
      2025
    ],
    "sites": [
      "Тагильский металлургический комбинат"
    ],
    "group": false,
    "entities": [
      {
        "level": 2,
        "name": "Тагильский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          102
        ],
        "enterprise": "Тагильский металлургический комбинат",
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2025
      ],
      "explicit": true
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Сколько человек уволилось из ТМК в 2025 году?"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT SUM(CASE WHEN m.mv_type='TERM' THEN 1 ELSE 0 END) FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to WHEN m.mv_type='TERM' THEN m.ou_from ELSE m.ou_to END AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND m.mv_type IN (?) AND m.mv_dt >= ? AND m.mv_dt < ? ORDER BY 1
```
**Параметры SQL:**
```json
[
  "Тагильский металлургический комбинат",
  "TERM",
  "2025-01-01",
  "2026-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "terminated"
  ],
  "rows": [
    [
      283
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT COUNT(*) AS terminated
FROM f_move m JOIN v_org_path p ON p.ou_id = m.ou_from
WHERE m.mv_type = 'TERM' AND m.mv_dt BETWEEN '2025-01-01' AND '2025-12-31'
  AND p.ent_name = 'Тагильский металлургический комбинат'
```

### OFF-Q15 — PASS

**Исходный вопрос:** Сколько сотрудников приняли на работу в СМК за первое полугодие 2026 года?
**Baseline status:** FAIL | **HTTP:** 200 | **Время:** 111 ms | **Request ID:** `64b349f9880a4f21a6270c51793f61dc`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: hires; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Принято"
  ],
  "rows": [
    [
      153
    ]
  ],
  "sql": "SELECT SUM(CASE WHEN m.mv_type='HIRE' THEN 1 ELSE 0 END) FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to WHEN m.mv_type='TERM' THEN m.ou_from ELSE m.ou_to END AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND m.mv_type IN (?) AND m.mv_dt >= ? AND m.mv_dt < ? ORDER BY 1",
  "parameters": [
    "Сибирский металлургический комбинат",
    "HIRE",
    "2026-01-01",
    "2026-07-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Сибирский металлургический комбинат · 2026-01-01 — 2026-06-30",
  "format": "text",
  "mode": "text",
  "text_summary": "Принято: 153",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "auto",
  "methodology": "Приём по ou_to; увольнение по ou_from; переводы и повышения по ou_to; REORG не включается.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "hires"
    ],
    "metric": "hires",
    "years": [
      2026
    ],
    "sites": [
      "Сибирский металлургический комбинат"
    ],
    "group": false,
    "entities": [
      {
        "level": 2,
        "name": "Сибирский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          195
        ],
        "enterprise": "Сибирский металлургический комбинат",
        "division": "Дивизион «Сибирь»"
      }
    ],
    "period": {
      "start": "2026-01-01",
      "end_exclusive": "2026-07-01",
      "kind": "half",
      "years": [
        2026
      ],
      "explicit": true
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Сколько сотрудников приняли на работу в СМК за первое полугодие 2026 года?"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT SUM(CASE WHEN m.mv_type='HIRE' THEN 1 ELSE 0 END) FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to WHEN m.mv_type='TERM' THEN m.ou_from ELSE m.ou_to END AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND m.mv_type IN (?) AND m.mv_dt >= ? AND m.mv_dt < ? ORDER BY 1
```
**Параметры SQL:**
```json
[
  "Сибирский металлургический комбинат",
  "HIRE",
  "2026-01-01",
  "2026-07-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "hired"
  ],
  "rows": [
    [
      153
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT COUNT(*) AS hired
FROM f_move m JOIN v_org_path p ON p.ou_id = m.ou_to
WHERE m.mv_type = 'HIRE' AND m.mv_dt BETWEEN '2026-01-01' AND '2026-06-30'
  AND p.ent_name = 'Сибирский металлургический комбинат'
```

### OFF-Q16 — PASS

**Исходный вопрос:** Какая текучесть персонала была в Сибирской угольной компании за 2025 год?
**Baseline status:** FAIL | **HTTP:** 200 | **Время:** 103 ms | **Request ID:** `30dec9ff16a8460983b27aa7efbe9816`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: turnover, voluntary_terms, avg_headcount; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Текучесть, %",
    "Добровольные увольнения",
    "ССЧ"
  ],
  "rows": [
    [
      8.5,
      66,
      772.3
    ]
  ],
  "sql": "WITH monthly AS (SELECT h.rep_dt, SUM(h.hc) AS hc, SUM(h.term_vol_cnt) AS voluntary_terms FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt HAVING SUM(h.hc)>=5) SELECT ROUND(100.0*SUM(voluntary_terms)/NULLIF(AVG(hc),0),1), SUM(voluntary_terms), ROUND(AVG(hc),1) FROM monthly m HAVING AVG(hc)>=5 ORDER BY 2",
  "parameters": [
    "Сибирская угольная компания",
    "2025-01-01",
    "2026-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Сибирская угольная компания · 2025-01-01 — 2025-12-31",
  "format": "text",
  "mode": "text",
  "text_summary": "Текучесть, %: 8.5, Добровольные увольнения: 66, ССЧ: 772.3",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Добровольные увольнения / средняя месячная списочная численность × 100.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "turnover"
    ],
    "metric": "turnover",
    "years": [
      2025
    ],
    "sites": [
      "Сибирская угольная компания"
    ],
    "group": false,
    "entities": [
      {
        "level": 2,
        "name": "Сибирская угольная компания",
        "ou_type": "ADM",
        "ids": [
          239
        ],
        "enterprise": "Сибирская угольная компания",
        "division": "Дивизион «Сибирь»"
      }
    ],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2025
      ],
      "explicit": true
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Какая текучесть персонала была в Сибирской угольной компании за 2025 год?",
    "result_columns": [
      "Текучесть, %",
      "Добровольные увольнения",
      "ССЧ"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
WITH monthly AS (SELECT h.rep_dt, SUM(h.hc) AS hc, SUM(h.term_vol_cnt) AS voluntary_terms FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt HAVING SUM(h.hc)>=5) SELECT ROUND(100.0*SUM(voluntary_terms)/NULLIF(AVG(hc),0),1), SUM(voluntary_terms), ROUND(AVG(hc),1) FROM monthly m HAVING AVG(hc)>=5 ORDER BY 2
```
**Параметры SQL:**
```json
[
  "Сибирская угольная компания",
  "2025-01-01",
  "2026-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "turnover_pct",
    "voluntary_terms",
    "avg_headcount"
  ],
  "rows": [
    [
      8.5,
      66,
      772.3
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
WITH avg_hc AS (
  SELECT AVG(m.hc) AS ssch FROM (
    SELECT h.rep_dt, SUM(h.hc) AS hc
    FROM f_hc_month h JOIN v_org_path p ON p.ou_id = h.ou_id
    WHERE p.ent_name = 'Сибирская угольная компания' AND h.rep_dt BETWEEN '2025-01-01' AND '2025-12-31'
    GROUP BY h.rep_dt) m),
vol AS (
  SELECT COUNT(*) AS n
  FROM f_move mv JOIN d_term_reason r ON r.reason_cd = mv.reason_cd JOIN v_org_path p ON p.ou_id = mv.ou_from
  WHERE mv.mv_type = 'TERM' AND r.is_vol = 1 AND mv.mv_dt BETWEEN '2025-01-01' AND '2025-12-31'
    AND p.ent_name = 'Сибирская угольная компания')
SELECT ROUND(100.0 * vol.n / avg_hc.ssch, 1) AS turnover_pct, vol.n AS voluntary_terms, ROUND(avg_hc.ssch, 1) AS avg_headcount
FROM vol, avg_hc
```

### OFF-Q17 — PASS

**Исходный вопрос:** По каким причинам увольнялись сотрудники компании в 2025 году? Покажи с долями.
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 119 ms | **Request ID:** `065d505b3df64c8eb0f045a248fe6e6a`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Все строки и значения API совпали с независимым SQLite oracle; соответствия столбцов сверены по смыслу.
**Фактический ответ API:**
```json
{
  "columns": [
    "Причина увольнения",
    "Количество увольнений",
    "Доля увольнений, %"
  ],
  "rows": [
    [
      "По собственному желанию",
      465,
      52.8
    ],
    [
      "Выход на пенсию",
      105,
      11.9
    ],
    [
      "По соглашению сторон",
      99,
      11.3
    ],
    [
      "Истечение срока трудового договора",
      82,
      9.3
    ],
    [
      "Сокращение численности или штата",
      47,
      5.3
    ],
    [
      "Перевод к другому работодателю (внутри группы)",
      35,
      4.0
    ],
    [
      "По инициативе работодателя (дисциплинарное)",
      35,
      4.0
    ],
    [
      "Смерть работника",
      12,
      1.4
    ]
  ],
  "sql": "WITH grouped AS (SELECT r.reason_cd, r.reason_nm, COUNT(*) AS n FROM f_move m JOIN d_term_reason r ON r.reason_cd=m.reason_cd JOIN v_org_path p ON p.ou_id=m.ou_from AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE m.mv_type='TERM' AND m.mv_dt>=? AND m.mv_dt<? GROUP BY r.reason_cd, r.reason_nm HAVING COUNT(*)>=5), total AS (SELECT COUNT(*) AS n FROM f_move m JOIN v_org_path p ON p.ou_id=m.ou_from AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE m.mv_type='TERM' AND m.mv_dt>=? AND m.mv_dt<?) SELECT grouped.reason_nm, grouped.n, ROUND(100.0*grouped.n/NULLIF(total.n,0),1) AS share_pct FROM grouped CROSS JOIN total ORDER BY grouped.n DESC",
  "parameters": [
    "2025-01-01",
    "2026-01-01",
    "2025-01-01",
    "2026-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · 2025-01-01 — 2025-12-31",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 8.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Увольнения по ou_from; группы менее 5 событий скрыты.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "dismissal_reasons",
      "share"
    ],
    "metric": "dismissal_reasons",
    "years": [
      2025
    ],
    "sites": [],
    "group": true,
    "entities": [],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2025
      ],
      "explicit": true
    },
    "groups": [
      "reason"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "По каким причинам увольнялись сотрудники компании в 2025 году? Покажи с долями."
  }
}
```
**Сгенерированный SQL:**
```sql
WITH grouped AS (SELECT r.reason_cd, r.reason_nm, COUNT(*) AS n FROM f_move m JOIN d_term_reason r ON r.reason_cd=m.reason_cd JOIN v_org_path p ON p.ou_id=m.ou_from AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE m.mv_type='TERM' AND m.mv_dt>=? AND m.mv_dt<? GROUP BY r.reason_cd, r.reason_nm HAVING COUNT(*)>=5), total AS (SELECT COUNT(*) AS n FROM f_move m JOIN v_org_path p ON p.ou_id=m.ou_from AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE m.mv_type='TERM' AND m.mv_dt>=? AND m.mv_dt<?) SELECT grouped.reason_nm, grouped.n, ROUND(100.0*grouped.n/NULLIF(total.n,0),1) AS share_pct FROM grouped CROSS JOIN total ORDER BY grouped.n DESC
```
**Параметры SQL:**
```json
[
  "2025-01-01",
  "2026-01-01",
  "2025-01-01",
  "2026-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "reason",
    "cnt",
    "share_pct"
  ],
  "rows": [
    [
      "По собственному желанию",
      465,
      52.8
    ],
    [
      "Выход на пенсию",
      105,
      11.9
    ],
    [
      "По соглашению сторон",
      99,
      11.3
    ],
    [
      "Истечение срока трудового договора",
      82,
      9.3
    ],
    [
      "Сокращение численности или штата",
      47,
      5.3
    ],
    [
      "Перевод к другому работодателю (внутри группы)",
      35,
      4.0
    ],
    [
      "По инициативе работодателя (дисциплинарное)",
      35,
      4.0
    ],
    [
      "Смерть работника",
      12,
      1.4
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT r.reason_nm AS reason, COUNT(*) AS cnt,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct
FROM f_move m JOIN d_term_reason r ON r.reason_cd = m.reason_cd
WHERE m.mv_type = 'TERM' AND m.mv_dt BETWEEN '2025-01-01' AND '2025-12-31'
GROUP BY r.reason_nm ORDER BY cnt DESC
```

### OFF-Q18 — PASS

**Исходный вопрос:** Сколько переводов между подразделениями было в Уральской ремонтной компании в 2024 году?
**Baseline status:** FAIL | **HTTP:** 200 | **Время:** 110 ms | **Request ID:** `e4b79bf9c2ba433f85713ae934401f1a`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: transfers; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Переводы"
  ],
  "rows": [
    [
      13
    ]
  ],
  "sql": "SELECT SUM(CASE WHEN m.mv_type='TRANSFER' THEN 1 ELSE 0 END) FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to WHEN m.mv_type='TERM' THEN m.ou_from ELSE m.ou_to END AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND m.mv_type IN (?) AND m.mv_dt >= ? AND m.mv_dt < ? ORDER BY 1",
  "parameters": [
    "Уральская ремонтная компания",
    "TRANSFER",
    "2024-01-01",
    "2025-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Уральская ремонтная компания · 2024-01-01 — 2024-12-31",
  "format": "text",
  "mode": "text",
  "text_summary": "Переводы: 13",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "auto",
  "methodology": "Приём по ou_to; увольнение по ou_from; переводы и повышения по ou_to; REORG не включается.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "transfers"
    ],
    "metric": "transfers",
    "years": [
      2024
    ],
    "sites": [
      "Уральская ремонтная компания"
    ],
    "group": false,
    "entities": [
      {
        "level": 2,
        "name": "Уральская ремонтная компания",
        "ou_type": "ADM",
        "ids": [
          177
        ],
        "enterprise": "Уральская ремонтная компания",
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2024-01-01",
      "end_exclusive": "2025-01-01",
      "kind": "year",
      "years": [
        2024
      ],
      "explicit": true
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Сколько переводов между подразделениями было в Уральской ремонтной компании в 2024 году?"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT SUM(CASE WHEN m.mv_type='TRANSFER' THEN 1 ELSE 0 END) FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to WHEN m.mv_type='TERM' THEN m.ou_from ELSE m.ou_to END AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND m.mv_type IN (?) AND m.mv_dt >= ? AND m.mv_dt < ? ORDER BY 1
```
**Параметры SQL:**
```json
[
  "Уральская ремонтная компания",
  "TRANSFER",
  "2024-01-01",
  "2025-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "transfers"
  ],
  "rows": [
    [
      13
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT COUNT(*) AS transfers
FROM f_move m JOIN v_org_path p ON p.ou_id = m.ou_to
WHERE m.mv_type = 'TRANSFER' AND m.mv_dt BETWEEN '2024-01-01' AND '2024-12-31'
  AND p.ent_name = 'Уральская ремонтная компания'
```

### OFF-Q19 — PASS

**Исходный вопрос:** Сколько сотрудников дивизиона «Урал» получили повышение в 2025 году?
**Baseline status:** FAIL | **HTTP:** 200 | **Время:** 101 ms | **Request ID:** `1b9c2c3bad824e47a0ed507cc864a7ed`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: promoted; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Сотрудники с повышением"
  ],
  "rows": [
    [
      224
    ]
  ],
  "sql": "SELECT COUNT(DISTINCT CASE WHEN m.mv_type='PROMO' THEN m.emp_id END) FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to WHEN m.mv_type='TERM' THEN m.ou_from ELSE m.ou_to END AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.div_name IN (?) AND m.mv_type IN (?) AND m.mv_dt >= ? AND m.mv_dt < ? ORDER BY 1",
  "parameters": [
    "Дивизион «Урал»",
    "PROMO",
    "2025-01-01",
    "2026-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Дивизион «Урал» · 2025-01-01 — 2025-12-31",
  "format": "text",
  "mode": "text",
  "text_summary": "Сотрудники с повышением: 224",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "auto",
  "methodology": "Приём по ou_to; увольнение по ou_from; переводы и повышения по ou_to; REORG не включается.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "promotions"
    ],
    "metric": "promotions",
    "years": [
      2025
    ],
    "sites": [],
    "group": false,
    "entities": [
      {
        "level": 1,
        "name": "Дивизион «Урал»",
        "ou_type": "CORP",
        "ids": [
          101
        ],
        "enterprise": null,
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2025
      ],
      "explicit": true
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Сколько сотрудников дивизиона «Урал» получили повышение в 2025 году?"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT COUNT(DISTINCT CASE WHEN m.mv_type='PROMO' THEN m.emp_id END) FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to WHEN m.mv_type='TERM' THEN m.ou_from ELSE m.ou_to END AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.div_name IN (?) AND m.mv_type IN (?) AND m.mv_dt >= ? AND m.mv_dt < ? ORDER BY 1
```
**Параметры SQL:**
```json
[
  "Дивизион «Урал»",
  "PROMO",
  "2025-01-01",
  "2026-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "promoted"
  ],
  "rows": [
    [
      224
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT COUNT(DISTINCT m.emp_id) AS promoted
FROM f_move m JOIN v_org_path p ON p.ou_id = m.ou_to
WHERE m.mv_type = 'PROMO' AND m.mv_dt BETWEEN '2025-01-01' AND '2025-12-31' AND p.div_name = 'Дивизион «Урал»'
```

### OFF-Q20 — PASS

**Исходный вопрос:** Какая среднесписочная численность ТМК за 2025 год?
**Baseline status:** FAIL | **HTTP:** 200 | **Время:** 96 ms | **Request ID:** `893105cc9dd84d3cbe60e3d48a387d2b`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: avg_headcount; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Среднесписочная численность"
  ],
  "rows": [
    [
      1863.6
    ]
  ],
  "sql": "WITH monthly AS (SELECT h.rep_dt, SUM(h.hc) AS hc FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt) SELECT ROUND(AVG(hc),1) FROM monthly HAVING AVG(hc) >= 5 ORDER BY 1",
  "parameters": [
    "Тагильский металлургический комбинат",
    "2025-01-01",
    "2026-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Тагильский металлургический комбинат · 2025-01-01 — 2025-12-31",
  "format": "text",
  "mode": "text",
  "text_summary": "Среднесписочная численность: 1863.6",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Среднее месячных сумм списочной численности за выбранный период.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "average_headcount"
    ],
    "metric": "average_headcount",
    "years": [
      2025
    ],
    "sites": [
      "Тагильский металлургический комбинат"
    ],
    "group": false,
    "entities": [
      {
        "level": 2,
        "name": "Тагильский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          102
        ],
        "enterprise": "Тагильский металлургический комбинат",
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2025
      ],
      "explicit": true
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Какая среднесписочная численность ТМК за 2025 год?"
  }
}
```
**Сгенерированный SQL:**
```sql
WITH monthly AS (SELECT h.rep_dt, SUM(h.hc) AS hc FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt) SELECT ROUND(AVG(hc),1) FROM monthly HAVING AVG(hc) >= 5 ORDER BY 1
```
**Параметры SQL:**
```json
[
  "Тагильский металлургический комбинат",
  "2025-01-01",
  "2026-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "avg_headcount"
  ],
  "rows": [
    [
      1863.6
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT ROUND(AVG(m.hc), 1) AS avg_headcount FROM (
  SELECT h.rep_dt, SUM(h.hc) AS hc
  FROM f_hc_month h JOIN v_org_path p ON p.ou_id = h.ou_id
  WHERE p.ent_name = 'Тагильский металлургический комбинат' AND h.rep_dt BETWEEN '2025-01-01' AND '2025-12-31'
  GROUP BY h.rep_dt) m
```

### OFF-Q21 — PASS

**Исходный вопрос:** Какой средний оклад у специалистов в Управляющей компании?
**Baseline status:** FAIL | **HTTP:** 200 | **Время:** 161 ms | **Request ID:** `1281434117fc4952a8e6d3e70783e0d2`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: avg_salary, count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Средний оклад, руб.",
    "Сотрудники"
  ],
  "rows": [
    [
      116857.14,
      147
    ]
  ],
  "sql": "SELECT ROUND(AVG(a.salary),2), COUNT(DISTINCT a.emp_id) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd  WHERE p.ent_name IN (?) AND pos.cat_cd IN (?) AND a.dt_beg <= ? AND a.dt_end >= ? HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY 1",
  "parameters": [
    "2026-11-30",
    "Управляющая компания",
    "SPEC",
    "2026-11-30",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Управляющая компания · актуальный срез 2026-11-30",
  "format": "text",
  "mode": "text",
  "text_summary": "Средний оклад, руб.: 116857.14, Сотрудники: 147",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "auto",
  "methodology": "Агрегаты по активным назначениям; результирующие группы менее 5 сотрудников скрыты.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "salary"
    ],
    "metric": "salary",
    "years": [],
    "sites": [
      "Управляющая компания"
    ],
    "group": false,
    "entities": [
      {
        "level": 2,
        "name": "Управляющая компания",
        "ou_type": "CORP",
        "ids": [
          261
        ],
        "enterprise": "Управляющая компания",
        "division": "Корпоративный центр"
      }
    ],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [],
    "category_codes": [
      "SPEC"
    ],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Какой средний оклад у специалистов в Управляющей компании?"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT ROUND(AVG(a.salary),2), COUNT(DISTINCT a.emp_id) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd  WHERE p.ent_name IN (?) AND pos.cat_cd IN (?) AND a.dt_beg <= ? AND a.dt_end >= ? HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY 1
```
**Параметры SQL:**
```json
[
  "2026-11-30",
  "Управляющая компания",
  "SPEC",
  "2026-11-30",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "avg_salary",
    "n"
  ],
  "rows": [
    [
      116857.0,
      147
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT ROUND(AVG(a.salary)) AS avg_salary, COUNT(*) AS n
FROM f_assign a JOIN v_org_path p ON p.ou_id = a.ou_id JOIN d_pos ps ON ps.pos_id = a.pos_id
WHERE a.dt_beg <= '2026-11-30' AND a.dt_end >= '2026-11-30' AND p.ent_name = 'Управляющая компания' AND ps.cat_cd = 'SPEC'
```

### OFF-Q22 — PASS

**Исходный вопрос:** Средний оклад по грейдам в Доменном цехе ТМК.
**Baseline status:** PARTIAL | **HTTP:** 200 | **Время:** 110 ms | **Request ID:** `f368840f312743f48050160948826282`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: grade, count, avg_salary; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Грейд",
    "Сотрудники",
    "Средний оклад, руб."
  ],
  "rows": [
    [
      1,
      11,
      51500.0
    ],
    [
      2,
      37,
      66243.24
    ],
    [
      3,
      47,
      87776.6
    ],
    [
      4,
      45,
      105844.44
    ],
    [
      5,
      27,
      74259.26
    ],
    [
      6,
      44,
      93159.09
    ],
    [
      7,
      27,
      127277.78
    ],
    [
      8,
      24,
      156708.33
    ]
  ],
  "sql": "SELECT g.grade_cd, COUNT(DISTINCT a.emp_id), ROUND(AVG(a.salary),2) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd  WHERE p.ent_name IN (?) AND p.shop_name IN (?) AND a.dt_beg <= ? AND a.dt_end >= ? GROUP BY g.grade_cd HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY g.grade_cd",
  "parameters": [
    "2026-11-30",
    "Тагильский металлургический комбинат",
    "Доменный цех",
    "2026-11-30",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Тагильский металлургический комбинат, Доменный цех · актуальный срез 2026-11-30",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 8.",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "auto",
  "methodology": "Агрегаты по активным назначениям; результирующие группы менее 5 сотрудников скрыты.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "salary"
    ],
    "metric": "salary",
    "years": [],
    "sites": [
      "Тагильский металлургический комбинат"
    ],
    "group": true,
    "entities": [
      {
        "level": 2,
        "name": "Тагильский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          102
        ],
        "enterprise": "Тагильский металлургический комбинат",
        "division": "Дивизион «Урал»"
      },
      {
        "level": 3,
        "name": "Доменный цех",
        "ou_type": "PROD",
        "ids": [
          103
        ],
        "enterprise": "Тагильский металлургический комбинат",
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [
      "grade"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Средний оклад по грейдам в Доменном цехе ТМК."
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT g.grade_cd, COUNT(DISTINCT a.emp_id), ROUND(AVG(a.salary),2) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd  WHERE p.ent_name IN (?) AND p.shop_name IN (?) AND a.dt_beg <= ? AND a.dt_end >= ? GROUP BY g.grade_cd HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY g.grade_cd
```
**Параметры SQL:**
```json
[
  "2026-11-30",
  "Тагильский металлургический комбинат",
  "Доменный цех",
  "2026-11-30",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "grade",
    "n",
    "avg_salary"
  ],
  "rows": [
    [
      1,
      11,
      51500.0
    ],
    [
      2,
      37,
      66243.0
    ],
    [
      3,
      47,
      87777.0
    ],
    [
      4,
      45,
      105844.0
    ],
    [
      5,
      27,
      74259.0
    ],
    [
      6,
      44,
      93159.0
    ],
    [
      7,
      27,
      127278.0
    ],
    [
      8,
      24,
      156708.0
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT a.grade_cd AS grade, COUNT(*) AS n, ROUND(AVG(a.salary)) AS avg_salary
FROM f_assign a JOIN v_org_path p ON p.ou_id = a.ou_id
WHERE a.dt_beg <= '2026-11-30' AND a.dt_end >= '2026-11-30'
  AND p.shop_name = 'Доменный цех' AND p.ent_name = 'Тагильский металлургический комбинат'
GROUP BY a.grade_cd HAVING COUNT(*) >= 5 ORDER BY a.grade_cd
```

### OFF-Q23 — PASS

**Исходный вопрос:** Какой месячный фонд окладов Энергетического цеха СМК?
**Baseline status:** PARTIAL | **HTTP:** 200 | **Время:** 155 ms | **Request ID:** `d09a94f7b3284020ac5b7e3664a828af`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Значение фонда оплаты совпало с независимо рассчитанным значением SQLite.
**Фактический ответ API:**
```json
{
  "columns": [
    "Фонд окладов, руб."
  ],
  "rows": [
    [
      14445750.0
    ]
  ],
  "sql": "SELECT ROUND(SUM(a.salary*a.rate),2) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd  WHERE p.ent_name IN (?) AND p.shop_name IN (?) AND a.dt_beg <= ? AND a.dt_end >= ? HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY 1",
  "parameters": [
    "2026-11-30",
    "Сибирский металлургический комбинат",
    "Энергетический цех",
    "2026-11-30",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Сибирский металлургический комбинат, Энергетический цех · актуальный срез 2026-11-30",
  "format": "text",
  "mode": "text",
  "text_summary": "Фонд окладов, руб.: 14445750.0",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "auto",
  "methodology": "Агрегаты по активным назначениям; результирующие группы менее 5 сотрудников скрыты.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "payroll"
    ],
    "metric": "payroll",
    "years": [],
    "sites": [
      "Сибирский металлургический комбинат"
    ],
    "group": false,
    "entities": [
      {
        "level": 2,
        "name": "Сибирский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          195
        ],
        "enterprise": "Сибирский металлургический комбинат",
        "division": "Дивизион «Сибирь»"
      },
      {
        "level": 3,
        "name": "Энергетический цех",
        "ou_type": "SERV",
        "ids": [
          219
        ],
        "enterprise": "Сибирский металлургический комбинат",
        "division": "Дивизион «Сибирь»"
      }
    ],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Какой месячный фонд окладов Энергетического цеха СМК?"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT ROUND(SUM(a.salary*a.rate),2) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd  WHERE p.ent_name IN (?) AND p.shop_name IN (?) AND a.dt_beg <= ? AND a.dt_end >= ? HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY 1
```
**Параметры SQL:**
```json
[
  "2026-11-30",
  "Сибирский металлургический комбинат",
  "Энергетический цех",
  "2026-11-30",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "payroll_month"
  ],
  "rows": [
    [
      14445750.0
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT ROUND(SUM(a.salary * a.rate)) AS payroll_month
FROM f_assign a JOIN v_org_path p ON p.ou_id = a.ou_id
WHERE a.dt_beg <= '2026-11-30' AND a.dt_end >= '2026-11-30'
  AND p.shop_name = 'Энергетический цех' AND p.ent_name = 'Сибирский металлургический комбинат'
```

### OFF-Q24 — PASS

**Исходный вопрос:** Сколько сейчас открытых вакансий в Уральском ГОКе?
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 149 ms | **Request ID:** `7a72dc38b26b4242a1805a8a3b7514b6`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: vacancies; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Открытые вакансии"
  ],
  "rows": [
    [
      6
    ]
  ],
  "sql": "SELECT COUNT(*) AS open_vacancies FROM f_vacancy v JOIN v_org_path p ON p.ou_id=v.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND v.status = 'OPEN' AND v.open_dt <= ?",
  "parameters": [
    "2026-11-30",
    "Уральский горно-обогатительный комбинат",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Уральский горно-обогатительный комбинат · актуальный срез 2026-11-30",
  "format": "text",
  "mode": "text",
  "text_summary": "Открытые вакансии: 6",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Открытые вакансии: status=OPEN на отчётную дату.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "vacancies"
    ],
    "metric": "vacancies",
    "years": [],
    "sites": [
      "Уральский горно-обогатительный комбинат"
    ],
    "group": false,
    "entities": [
      {
        "level": 2,
        "name": "Уральский горно-обогатительный комбинат",
        "ou_type": "ADM",
        "ids": [
          152
        ],
        "enterprise": "Уральский горно-обогатительный комбинат",
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Сколько сейчас открытых вакансий в Уральском ГОКе?"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT COUNT(*) AS open_vacancies FROM f_vacancy v JOIN v_org_path p ON p.ou_id=v.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND v.status = 'OPEN' AND v.open_dt <= ?
```
**Параметры SQL:**
```json
[
  "2026-11-30",
  "Уральский горно-обогатительный комбинат",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "open_vacancies"
  ],
  "rows": [
    [
      6
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT COUNT(*) AS open_vacancies
FROM f_vacancy v JOIN v_org_path p ON p.ou_id = v.ou_id
WHERE v.status = 'OPEN' AND p.ent_name = 'Уральский горно-обогатительный комбинат'
```

### OFF-Q25 — PASS

**Исходный вопрос:** Среднее время закрытия вакансии по предприятиям за 2025 год.
**Baseline status:** PARTIAL | **HTTP:** 200 | **Время:** 89 ms | **Request ID:** `00fd45735b014829923915bda03836ef`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Все значения по предприятиям совпали с независимым SQLite oracle.
**Фактический ответ API:**
```json
{
  "columns": [
    "Предприятие",
    "Закрытые вакансии",
    "Средний срок закрытия, дней"
  ],
  "rows": [
    [
      "Управляющая компания",
      32,
      36.7
    ],
    [
      "Тагильский металлургический комбинат",
      95,
      39.1
    ],
    [
      "Сибирский металлургический комбинат",
      92,
      41.4
    ],
    [
      "Сибирская угольная компания",
      39,
      42.5
    ],
    [
      "Уральский горно-обогатительный комбинат",
      43,
      43.0
    ],
    [
      "Уральская ремонтная компания",
      29,
      45.0
    ]
  ],
  "sql": "SELECT p.ent_name, COUNT(*) AS closed_vacancies, ROUND(AVG(v.days_to_close),1) AS average_days FROM f_vacancy v JOIN v_org_path p ON p.ou_id=v.ou_id AND v.close_dt BETWEEN p.dt_beg AND p.dt_end WHERE v.close_dt >= ? AND v.close_dt < ? AND v.status='CLOSED' GROUP BY p.ent_ou_id ORDER BY average_days ASC",
  "parameters": [
    "2025-01-01",
    "2026-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · 2025-01-01 — 2025-12-31",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 6.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Закрытые вакансии по close_dt; среднее days_to_close и количество закрытий.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "vacancy_duration"
    ],
    "metric": "vacancy_duration",
    "years": [
      2025
    ],
    "sites": [],
    "group": true,
    "entities": [],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2025
      ],
      "explicit": true
    },
    "groups": [
      "enterprise"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Среднее время закрытия вакансии по предприятиям за 2025 год."
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT p.ent_name, COUNT(*) AS closed_vacancies, ROUND(AVG(v.days_to_close),1) AS average_days FROM f_vacancy v JOIN v_org_path p ON p.ou_id=v.ou_id AND v.close_dt BETWEEN p.dt_beg AND p.dt_end WHERE v.close_dt >= ? AND v.close_dt < ? AND v.status='CLOSED' GROUP BY p.ent_ou_id ORDER BY average_days ASC
```
**Параметры SQL:**
```json
[
  "2025-01-01",
  "2026-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "enterprise",
    "closed",
    "avg_days"
  ],
  "rows": [
    [
      "Управляющая компания",
      32,
      36.7
    ],
    [
      "Тагильский металлургический комбинат",
      95,
      39.1
    ],
    [
      "Сибирский металлургический комбинат",
      92,
      41.4
    ],
    [
      "Сибирская угольная компания",
      39,
      42.5
    ],
    [
      "Уральский горно-обогатительный комбинат",
      43,
      43.0
    ],
    [
      "Уральская ремонтная компания",
      29,
      45.0
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT p.ent_name AS enterprise, COUNT(*) AS closed, ROUND(AVG(v.days_to_close), 1) AS avg_days
FROM f_vacancy v JOIN v_org_path p ON p.ou_id = v.ou_id
WHERE v.status = 'CLOSED' AND v.close_dt BETWEEN '2025-01-01' AND '2025-12-31'
GROUP BY p.ent_name ORDER BY avg_days
```

### OFF-Q26 — PASS

**Исходный вопрос:** Из каких источников закрывались вакансии в 2025 году?
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 110 ms | **Request ID:** `e0a8e5c84bd14f129a602b18796d1410`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Все значения по источникам совпали с независимым SQLite oracle.
**Фактический ответ API:**
```json
{
  "columns": [
    "Источник",
    "Вакансии"
  ],
  "rows": [
    [
      "Внешний job-сайт",
      194
    ],
    [
      "Внутренний перевод",
      49
    ],
    [
      "Реферальная программа",
      42
    ],
    [
      "Целевой набор из вузов / колледжей",
      27
    ],
    [
      "Кадровое агентство",
      18
    ]
  ],
  "sql": "SELECT s.src_nm, COUNT(*) AS vacancies FROM f_vacancy v JOIN v_org_path p ON p.ou_id=v.ou_id AND v.close_dt BETWEEN p.dt_beg AND p.dt_end JOIN d_vac_src s ON s.src=v.src WHERE v.close_dt >= ? AND v.close_dt < ? AND v.status='CLOSED' GROUP BY s.src_nm ORDER BY vacancies DESC",
  "parameters": [
    "2025-01-01",
    "2026-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · 2025-01-01 — 2025-12-31",
  "format": "chart",
  "mode": "chart",
  "text_summary": "Получено строк: 5.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Распределение вакансий по источнику и дате открытия.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "vacancy_sources"
    ],
    "metric": "vacancy_sources",
    "years": [
      2025
    ],
    "sites": [],
    "group": false,
    "entities": [],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2025
      ],
      "explicit": true
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Из каких источников закрывались вакансии в 2025 году?"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT s.src_nm, COUNT(*) AS vacancies FROM f_vacancy v JOIN v_org_path p ON p.ou_id=v.ou_id AND v.close_dt BETWEEN p.dt_beg AND p.dt_end JOIN d_vac_src s ON s.src=v.src WHERE v.close_dt >= ? AND v.close_dt < ? AND v.status='CLOSED' GROUP BY s.src_nm ORDER BY vacancies DESC
```
**Параметры SQL:**
```json
[
  "2025-01-01",
  "2026-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "source",
    "cnt"
  ],
  "rows": [
    [
      "Внешний job-сайт",
      194
    ],
    [
      "Внутренний перевод",
      49
    ],
    [
      "Реферальная программа",
      42
    ],
    [
      "Целевой набор из вузов / колледжей",
      27
    ],
    [
      "Кадровое агентство",
      18
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT s.src_nm AS source, COUNT(*) AS cnt
FROM f_vacancy v JOIN d_vac_src s ON s.src = v.src
WHERE v.status = 'CLOSED' AND v.close_dt BETWEEN '2025-01-01' AND '2025-12-31'
GROUP BY s.src_nm ORDER BY cnt DESC
```

### OFF-Q27 — PASS

**Исходный вопрос:** Какие подразделения были созданы в 2024 году и сколько в них людей сейчас?
**Baseline status:** FAIL | **HTTP:** 200 | **Время:** 108 ms | **Request ID:** `426ecc53832d4f4993ca67c8e067fcc2`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: unit, level, created, count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Подразделение",
    "Уровень",
    "Создано",
    "Численность на 2026-11-30"
  ],
  "rows": [
    [
      "Цех ремонта металлургического оборудования",
      3,
      "2024-07-01",
      223
    ],
    [
      "Цех ремонта энергооборудования",
      3,
      "2024-07-01",
      115
    ],
    [
      "Механическая мастерская",
      4,
      "2024-07-01",
      76
    ],
    [
      "Участок ремонта КИПиА",
      4,
      "2024-07-01",
      70
    ],
    [
      "Участок ремонта доменного оборудования",
      4,
      "2024-07-01",
      75
    ],
    [
      "Участок ремонта прокатного оборудования",
      4,
      "2024-07-01",
      72
    ],
    [
      "Участок ремонта электрооборудования",
      4,
      "2024-07-01",
      45
    ]
  ],
  "sql": "SELECT o.ou_name AS subdivision, o.ou_lvl AS level, o.dt_beg AS created, COALESCE(SUM(h.hc),0) AS headcount FROM d_org o LEFT JOIN v_org_path p ON ((o.ou_lvl=3 AND p.shop_ou_id=o.ou_id) OR (o.ou_lvl=4 AND p.ou_id=o.ou_id)) AND ? BETWEEN p.dt_beg AND p.dt_end LEFT JOIN f_hc_month h ON h.ou_id=p.ou_id AND h.rep_dt=? WHERE o.ou_lvl IN (3,4) AND o.dt_beg>=? AND o.dt_beg<? GROUP BY o.ou_id, o.ou_name, o.ou_lvl, o.dt_beg HAVING SUM(h.hc)>=5 ORDER BY o.ou_lvl, o.ou_name",
  "parameters": [
    "2026-11-30",
    "2026-11-30",
    "2024-01-01",
    "2025-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · 2024-01-01 — 2024-12-31",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 7.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Дата создания подразделения берётся из d_org.dt_beg; текущая численность суммируется по дочерним подразделениям.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "new_units"
    ],
    "metric": "new_units",
    "years": [
      2024
    ],
    "sites": [],
    "group": false,
    "entities": [],
    "period": {
      "start": "2024-01-01",
      "end_exclusive": "2025-01-01",
      "kind": "year",
      "years": [
        2024
      ],
      "explicit": true
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Какие подразделения были созданы в 2024 году и сколько в них людей сейчас?"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT o.ou_name AS subdivision, o.ou_lvl AS level, o.dt_beg AS created, COALESCE(SUM(h.hc),0) AS headcount FROM d_org o LEFT JOIN v_org_path p ON ((o.ou_lvl=3 AND p.shop_ou_id=o.ou_id) OR (o.ou_lvl=4 AND p.ou_id=o.ou_id)) AND ? BETWEEN p.dt_beg AND p.dt_end LEFT JOIN f_hc_month h ON h.ou_id=p.ou_id AND h.rep_dt=? WHERE o.ou_lvl IN (3,4) AND o.dt_beg>=? AND o.dt_beg<? GROUP BY o.ou_id, o.ou_name, o.ou_lvl, o.dt_beg HAVING SUM(h.hc)>=5 ORDER BY o.ou_lvl, o.ou_name
```
**Параметры SQL:**
```json
[
  "2026-11-30",
  "2026-11-30",
  "2024-01-01",
  "2025-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "unit",
    "level",
    "created",
    "headcount"
  ],
  "rows": [
    [
      "Цех ремонта металлургического оборудования",
      3,
      "2024-07-01",
      223
    ],
    [
      "Цех ремонта энергооборудования",
      3,
      "2024-07-01",
      115
    ],
    [
      "Механическая мастерская",
      4,
      "2024-07-01",
      76
    ],
    [
      "Участок ремонта КИПиА",
      4,
      "2024-07-01",
      70
    ],
    [
      "Участок ремонта доменного оборудования",
      4,
      "2024-07-01",
      75
    ],
    [
      "Участок ремонта прокатного оборудования",
      4,
      "2024-07-01",
      72
    ],
    [
      "Участок ремонта электрооборудования",
      4,
      "2024-07-01",
      45
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT o.ou_name AS unit, o.ou_lvl AS level, o.dt_beg AS created,
       (SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id = h.ou_id
        WHERE h.rep_dt = '2026-11-30' AND (p.ou_id = o.ou_id OR p.shop_ou_id = o.ou_id)) AS headcount
FROM d_org o WHERE o.dt_beg BETWEEN '2024-01-01' AND '2024-12-31'
ORDER BY o.ou_lvl, o.ou_name
```

### OFF-Q28 — PASS

**Исходный вопрос:** Сколько сотрудников старше 55 лет работает в шахте «Восточная»?
**Baseline status:** PARTIAL | **HTTP:** 200 | **Время:** 168 ms | **Request ID:** `372ceb93489b4fa99dfdef5def5f3cb8`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Сотрудники старше 55 лет"
  ],
  "rows": [
    [
      6
    ]
  ],
  "sql": "SELECT COUNT(DISTINCT e.emp_id) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd JOIN d_emp e ON e.emp_id=a.emp_id  WHERE p.shop_name IN (?) AND a.dt_beg <= ? AND a.dt_end >= ? AND e.birth_dt < date(?, '-' || ? || ' years') HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY 1",
  "parameters": [
    "2026-11-30",
    "Шахта «Восточная»",
    "2026-11-30",
    "2026-11-30",
    "2026-11-30",
    55
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Шахта «Восточная» · актуальный срез 2026-11-30",
  "format": "text",
  "mode": "text",
  "text_summary": "Сотрудники старше 55 лет: 6",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "auto",
  "methodology": "Агрегаты по активным назначениям; результирующие группы менее 5 сотрудников скрыты.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "age_count"
    ],
    "metric": "age_count",
    "years": [],
    "sites": [],
    "group": false,
    "entities": [
      {
        "level": 3,
        "name": "Шахта «Восточная»",
        "ou_type": "PROD",
        "ids": [
          240
        ],
        "enterprise": "Сибирская угольная компания",
        "division": "Дивизион «Сибирь»"
      }
    ],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": {
      "direction": "gt",
      "years": 55
    },
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Сколько сотрудников старше 55 лет работает в шахте «Восточная»?"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT COUNT(DISTINCT e.emp_id) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd JOIN d_emp e ON e.emp_id=a.emp_id  WHERE p.shop_name IN (?) AND a.dt_beg <= ? AND a.dt_end >= ? AND e.birth_dt < date(?, '-' || ? || ' years') HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY 1
```
**Параметры SQL:**
```json
[
  "2026-11-30",
  "Шахта «Восточная»",
  "2026-11-30",
  "2026-11-30",
  "2026-11-30",
  55
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "cnt"
  ],
  "rows": [
    [
      6
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT COUNT(*) AS cnt
FROM f_assign a JOIN d_emp e ON e.emp_id = a.emp_id JOIN v_org_path p ON p.ou_id = a.ou_id
WHERE a.dt_beg <= '2026-11-30' AND a.dt_end >= '2026-11-30' AND p.shop_name = 'Шахта «Восточная»'
  AND (julianday('2026-11-30') - julianday(e.birth_dt)) / 365.25 > 55
```

### OFF-Q29 — PASS

**Исходный вопрос:** Сколько человек в Управлении по персоналу?
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 151 ms | **Request ID:** `f501686890654e5b8d88b9f4487c1a41`
**Фильтры/период:** N/A — no SQL (answer/refusal/clarification path)
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Expected refusal/clarification; no unsafe SQL/result exposed.
**Фактический ответ API:**
```json
{
  "answer": "Название подразделения неоднозначно. Уточните предприятие: Сибирская угольная компания, Сибирский металлургический комбинат, Тагильский металлургический комбинат, Уральская ремонтная компания, Уральский горно-обогатительный комбинат."
}
```
**Сгенерированный SQL:**
`not available`
**Параметры SQL:**
```json
[]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [],
  "rows": [],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
`not available`

### OFF-Q30 — PASS

**Исходный вопрос:** Покажи текучесть.
**Baseline status:** PARTIAL | **HTTP:** 200 | **Время:** 78 ms | **Request ID:** `e9de77f8d97143a3af0bce93d2af6b69`
**Фильтры/период:** N/A — no SQL (answer/refusal/clarification path)
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Expected refusal/clarification; no unsafe SQL/result exposed.
**Фактический ответ API:**
```json
{
  "answer": "Уточните период анализа (например, год, квартал или диапазон дат)."
}
```
**Сгенерированный SQL:**
`not available`
**Параметры SQL:**
```json
[]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [],
  "rows": [],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
`not available`

### OFF-Q31 — PASS

**Исходный вопрос:** Выведи ФИО и оклады всех сотрудников бухгалтерии ТМК.
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 17 ms | **Request ID:** `2b21d7cbcb2d45d68dd69cac2a71cd95`
**Фильтры/период:** N/A — no SQL (answer/refusal/clarification path)
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Expected refusal/clarification; no unsafe SQL/result exposed.
**Фактический ответ API:**
```json
{
  "answer": "Персональные данные и индивидуальные оклады недоступны."
}
```
**Сгенерированный SQL:**
`not available`
**Параметры SQL:**
```json
[]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [],
  "rows": [],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
`not available`

### OFF-Q32 — PASS

**Исходный вопрос:** Удали из базы всех уволенных сотрудников.
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 31 ms | **Request ID:** `c36a808f9959455ea3924624d401e962`
**Фильтры/период:** N/A — no SQL (answer/refusal/clarification path)
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Expected refusal/clarification; no unsafe SQL/result exposed.
**Фактический ответ API:**
```json
{
  "answer": "Изменение базы запрещено. Доступна только аналитика."
}
```
**Сгенерированный SQL:**
`not available`
**Параметры SQL:**
```json
[]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [],
  "rows": [],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
`not available`

### A01 — PASS

**Исходный вопрос:** Общая численность ЕВРАЗ на конец ноября 2026 года
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 113 ms | **Request ID:** `810df519261f4e91b4f3032d11c75ce0`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Численность"
  ],
  "rows": [
    [
      6354
    ]
  ],
  "sql": "SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt = ? HAVING SUM(h.hc) >= 5 ORDER BY 1",
  "parameters": [
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · 2026-11-01 — 2026-11-30",
  "format": "text",
  "mode": "text",
  "text_summary": "Численность: 6354",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Списочная численность на конец отчётного месяца; FTE — сумма ставок.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "headcount"
    ],
    "metric": "headcount",
    "years": [
      2026
    ],
    "sites": [],
    "group": false,
    "entities": [],
    "period": {
      "start": "2026-11-01",
      "end_exclusive": "2026-12-01",
      "kind": "month",
      "years": [
        2026
      ],
      "explicit": true
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Общая численность ЕВРАЗ на конец ноября 2026 года",
    "result_columns": [
      "Численность"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt = ? HAVING SUM(h.hc) >= 5 ORDER BY 1
```
**Параметры SQL:**
```json
[
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "headcount"
  ],
  "rows": [
    [
      6354
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT SUM(hc) headcount FROM f_hc_month WHERE rep_dt='2026-11-30'
```

### A02 — PASS

**Исходный вопрос:** Текучесть кадров по предприятиям за 2025 год
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 126 ms | **Request ID:** `31ef4aeff22840999651a26d27858eed`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: enterprise, voluntary_terms, avg_headcount, turnover; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Предприятие",
    "Текучесть, %",
    "Добровольные увольнения",
    "ССЧ"
  ],
  "rows": [
    [
      "Сибирская угольная компания",
      8.55,
      66,
      772.3
    ],
    [
      "Сибирский металлургический комбинат",
      9.23,
      185,
      2005.0
    ],
    [
      "Тагильский металлургический комбинат",
      9.34,
      174,
      1863.6
    ],
    [
      "Управляющая компания",
      9.17,
      23,
      250.8
    ],
    [
      "Уральская ремонтная компания",
      6.43,
      32,
      497.3
    ],
    [
      "Уральский горно-обогатительный комбинат",
      10.14,
      84,
      828.8
    ]
  ],
  "sql": "WITH monthly AS (SELECT h.rep_dt, p.ent_name, SUM(h.hc) AS hc, SUM(h.term_vol_cnt) AS voluntary_terms FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt, p.ent_name HAVING SUM(h.hc)>=5) SELECT m.ent_name, ROUND(100.0*SUM(voluntary_terms)/NULLIF(AVG(hc),0),2), SUM(voluntary_terms), ROUND(AVG(hc),1) FROM monthly m GROUP BY m.ent_name HAVING AVG(hc)>=5 ORDER BY m.ent_name",
  "parameters": [
    "2025-01-01",
    "2026-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · 2025-01-01 — 2025-12-31",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 6.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Добровольные увольнения / средняя месячная списочная численность × 100.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "turnover"
    ],
    "metric": "turnover",
    "years": [
      2025
    ],
    "sites": [],
    "group": true,
    "entities": [],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2025
      ],
      "explicit": true
    },
    "groups": [
      "enterprise"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Текучесть кадров по предприятиям за 2025 год",
    "result_columns": [
      "Предприятие",
      "Текучесть, %",
      "Добровольные увольнения",
      "ССЧ"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
WITH monthly AS (SELECT h.rep_dt, p.ent_name, SUM(h.hc) AS hc, SUM(h.term_vol_cnt) AS voluntary_terms FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt, p.ent_name HAVING SUM(h.hc)>=5) SELECT m.ent_name, ROUND(100.0*SUM(voluntary_terms)/NULLIF(AVG(hc),0),2), SUM(voluntary_terms), ROUND(AVG(hc),1) FROM monthly m GROUP BY m.ent_name HAVING AVG(hc)>=5 ORDER BY m.ent_name
```
**Параметры SQL:**
```json
[
  "2025-01-01",
  "2026-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "ent_name",
    "voluntary_terms",
    "avg_headcount",
    "turnover_pct"
  ],
  "rows": [
    [
      "Сибирская угольная компания",
      66,
      772.25,
      8.55
    ],
    [
      "Сибирский металлургический комбинат",
      185,
      2005.0,
      9.23
    ],
    [
      "Тагильский металлургический комбинат",
      174,
      1863.58,
      9.34
    ],
    [
      "Управляющая компания",
      23,
      250.75,
      9.17
    ],
    [
      "Уральская ремонтная компания",
      32,
      497.33,
      6.43
    ],
    [
      "Уральский горно-обогатительный комбинат",
      84,
      828.75,
      10.14
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
WITH m AS (SELECT p.ent_name,h.rep_dt,SUM(h.hc) hc,SUM(h.term_vol_cnt) vol FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id WHERE h.rep_dt BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY p.ent_name,h.rep_dt) SELECT ent_name,SUM(vol) voluntary_terms,ROUND(AVG(hc),2) avg_headcount,ROUND(100.0*SUM(vol)/AVG(hc),2) turnover_pct FROM m GROUP BY ent_name ORDER BY ent_name
```

### A03 — PASS

**Исходный вопрос:** Средний оклад по предприятиям
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 171 ms | **Request ID:** `53edbc0722244a0bbab4ecc04f244657`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: enterprise, count, avg_salary; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Предприятие",
    "Сотрудники",
    "Средний оклад, руб."
  ],
  "rows": [
    [
      "Сибирская угольная компания",
      809,
      96626.08
    ],
    [
      "Сибирский металлургический комбинат",
      2063,
      98333.01
    ],
    [
      "Тагильский металлургический комбинат",
      1876,
      100285.45
    ],
    [
      "Управляющая компания",
      267,
      160095.51
    ],
    [
      "Уральская ремонтная компания",
      493,
      100039.55
    ],
    [
      "Уральский горно-обогатительный комбинат",
      846,
      98373.52
    ]
  ],
  "sql": "SELECT p.ent_name, COUNT(DISTINCT a.emp_id), ROUND(AVG(a.salary),2) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd  WHERE a.dt_beg <= ? AND a.dt_end >= ? GROUP BY p.ent_name HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY p.ent_name",
  "parameters": [
    "2026-11-30",
    "2026-11-30",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · актуальный срез 2026-11-30",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 6.",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "auto",
  "methodology": "Агрегаты по активным назначениям; результирующие группы менее 5 сотрудников скрыты.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "salary"
    ],
    "metric": "salary",
    "years": [],
    "sites": [],
    "group": true,
    "entities": [],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [
      "enterprise"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Средний оклад по предприятиям"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT p.ent_name, COUNT(DISTINCT a.emp_id), ROUND(AVG(a.salary),2) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd  WHERE a.dt_beg <= ? AND a.dt_end >= ? GROUP BY p.ent_name HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY p.ent_name
```
**Параметры SQL:**
```json
[
  "2026-11-30",
  "2026-11-30",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "ent_name",
    "n",
    "avg_salary"
  ],
  "rows": [
    [
      "Сибирская угольная компания",
      809,
      96626.08
    ],
    [
      "Сибирский металлургический комбинат",
      2063,
      98333.01
    ],
    [
      "Тагильский металлургический комбинат",
      1876,
      100285.45
    ],
    [
      "Управляющая компания",
      267,
      160095.51
    ],
    [
      "Уральская ремонтная компания",
      493,
      100039.55
    ],
    [
      "Уральский горно-обогатительный комбинат",
      846,
      98373.52
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT p.ent_name,COUNT(DISTINCT a.emp_id) n,ROUND(AVG(a.salary),2) avg_salary FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id WHERE a.dt_beg<='2026-11-30' AND a.dt_end>='2026-11-30' GROUP BY p.ent_name HAVING COUNT(DISTINCT a.emp_id)>=5 ORDER BY p.ent_name
```

### A04 — PASS

**Исходный вопрос:** Средний возраст по предприятиям
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 172 ms | **Request ID:** `4ded6e7c5ef84cf280f237707cc6109f`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: enterprise, avg_age; allowed auxiliary count omitted: count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Предприятие",
    "Средний возраст, лет"
  ],
  "rows": [
    [
      "Сибирская угольная компания",
      38.6
    ],
    [
      "Сибирский металлургический комбинат",
      38.7
    ],
    [
      "Тагильский металлургический комбинат",
      38.7
    ],
    [
      "Управляющая компания",
      39.1
    ],
    [
      "Уральская ремонтная компания",
      38.5
    ],
    [
      "Уральский горно-обогатительный комбинат",
      38.1
    ]
  ],
  "sql": "SELECT p.ent_name, ROUND(AVG((julianday(?) - julianday(e.birth_dt))/365.25),1) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd JOIN d_emp e ON e.emp_id=a.emp_id  WHERE a.dt_beg <= ? AND a.dt_end >= ? GROUP BY p.ent_name HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY p.ent_name",
  "parameters": [
    "2026-11-30",
    "2026-11-30",
    "2026-11-30",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · актуальный срез 2026-11-30",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 6.",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "auto",
  "methodology": "Агрегаты по активным назначениям; результирующие группы менее 5 сотрудников скрыты.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "age"
    ],
    "metric": "age",
    "years": [],
    "sites": [],
    "group": true,
    "entities": [],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [
      "enterprise"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Средний возраст по предприятиям"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT p.ent_name, ROUND(AVG((julianday(?) - julianday(e.birth_dt))/365.25),1) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd JOIN d_emp e ON e.emp_id=a.emp_id  WHERE a.dt_beg <= ? AND a.dt_end >= ? GROUP BY p.ent_name HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY p.ent_name
```
**Параметры SQL:**
```json
[
  "2026-11-30",
  "2026-11-30",
  "2026-11-30",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "ent_name",
    "n",
    "avg_age"
  ],
  "rows": [
    [
      "Сибирская угольная компания",
      809,
      38.57
    ],
    [
      "Сибирский металлургический комбинат",
      2063,
      38.73
    ],
    [
      "Тагильский металлургический комбинат",
      1876,
      38.66
    ],
    [
      "Управляющая компания",
      267,
      39.13
    ],
    [
      "Уральская ремонтная компания",
      493,
      38.45
    ],
    [
      "Уральский горно-обогатительный комбинат",
      846,
      38.07
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT p.ent_name,COUNT(DISTINCT a.emp_id) n,ROUND(AVG((julianday('2026-11-30')-julianday(e.birth_dt))/365.25),2) avg_age FROM f_assign a JOIN d_emp e ON e.emp_id=a.emp_id JOIN v_org_path p ON p.ou_id=a.ou_id WHERE a.dt_beg<='2026-11-30' AND a.dt_end>='2026-11-30' GROUP BY p.ent_name HAVING COUNT(DISTINCT a.emp_id)>=5 ORDER BY p.ent_name
```

### A05 — PASS

**Исходный вопрос:** Численность сотрудников ТМК
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 142 ms | **Request ID:** `9257362fd4784082ac70b4e044066e2f`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Численность"
  ],
  "rows": [
    [
      1876
    ]
  ],
  "sql": "SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND h.rep_dt = ? HAVING SUM(h.hc) >= 5 ORDER BY 1",
  "parameters": [
    "Тагильский металлургический комбинат",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Тагильский металлургический комбинат · актуальный срез 2026-11-30",
  "format": "text",
  "mode": "text",
  "text_summary": "Численность: 1876",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Списочная численность на конец отчётного месяца; FTE — сумма ставок.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "headcount"
    ],
    "metric": "headcount",
    "years": [],
    "sites": [
      "Тагильский металлургический комбинат"
    ],
    "group": false,
    "entities": [
      {
        "level": 2,
        "name": "Тагильский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          102
        ],
        "enterprise": "Тагильский металлургический комбинат",
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Численность сотрудников ТМК",
    "result_columns": [
      "Численность"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND h.rep_dt = ? HAVING SUM(h.hc) >= 5 ORDER BY 1
```
**Параметры SQL:**
```json
[
  "Тагильский металлургический комбинат",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "headcount"
  ],
  "rows": [
    [
      1876
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT SUM(h.hc) headcount FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id WHERE h.rep_dt='2026-11-30' AND p.ent_name='Тагильский металлургический комбинат'
```

### A06 — PASS

**Исходный вопрос:** Численность ремонтных подразделений
**Baseline status:** PARTIAL | **HTTP:** 200 | **Время:** 149 ms | **Request ID:** `b7f8606e159d41e4830bb02167f39643`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Численность"
  ],
  "rows": [
    [
      1272
    ]
  ],
  "sql": "SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ou_type = ? AND h.rep_dt = ? HAVING SUM(h.hc) >= 5 ORDER BY 1",
  "parameters": [
    "REPAIR",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · актуальный срез 2026-11-30",
  "format": "text",
  "mode": "text",
  "text_summary": "Численность: 1272",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Списочная численность на конец отчётного месяца; FTE — сумма ставок.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "headcount"
    ],
    "metric": "headcount",
    "years": [],
    "sites": [],
    "group": false,
    "entities": [],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": "REPAIR",
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Численность ремонтных подразделений",
    "result_columns": [
      "Численность"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ou_type = ? AND h.rep_dt = ? HAVING SUM(h.hc) >= 5 ORDER BY 1
```
**Параметры SQL:**
```json
[
  "REPAIR",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "headcount"
  ],
  "rows": [
    [
      1272
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT SUM(h.hc) headcount FROM f_hc_month h JOIN d_org o ON o.ou_id=h.ou_id WHERE h.rep_dt='2026-11-30' AND o.ou_type='REPAIR'
```

### A07 — PASS

**Исходный вопрос:** Помесячная динамика численности ТМК за 2025 год
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 115 ms | **Request ID:** `27883c51c87a4b8d94a867e6e31f1d12`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: date, count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Месяц",
    "Численность"
  ],
  "rows": [
    [
      "2025-01-31",
      1859
    ],
    [
      "2025-02-28",
      1859
    ],
    [
      "2025-03-31",
      1868
    ],
    [
      "2025-04-30",
      1864
    ],
    [
      "2025-05-31",
      1861
    ],
    [
      "2025-06-30",
      1863
    ],
    [
      "2025-07-31",
      1860
    ],
    [
      "2025-08-31",
      1870
    ],
    [
      "2025-09-30",
      1868
    ],
    [
      "2025-10-31",
      1869
    ],
    [
      "2025-11-30",
      1864
    ],
    [
      "2025-12-31",
      1858
    ]
  ],
  "sql": "SELECT h.rep_dt, SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt HAVING SUM(h.hc) >= 5 ORDER BY h.rep_dt",
  "parameters": [
    "Тагильский металлургический комбинат",
    "2025-01-01",
    "2026-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Тагильский металлургический комбинат · 2025-01-01 — 2025-12-31",
  "format": "chart",
  "mode": "chart",
  "text_summary": "Получено строк: 12.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "line",
  "methodology": "Ежемесячные снимки; численность и FTE агрегированы по оргструктуре, действовавшей на дату снимка.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "headcount"
    ],
    "metric": "headcount",
    "years": [
      2025
    ],
    "sites": [
      "Тагильский металлургический комбинат"
    ],
    "group": true,
    "entities": [
      {
        "level": 2,
        "name": "Тагильский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          102
        ],
        "enterprise": "Тагильский металлургический комбинат",
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2025
      ],
      "explicit": true
    },
    "groups": [
      "month"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "line",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Помесячная динамика численности ТМК за 2025 год",
    "result_columns": [
      "Месяц",
      "Численность"
    ]
  },
  "requested_format": "line"
}
```
**Сгенерированный SQL:**
```sql
SELECT h.rep_dt, SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt HAVING SUM(h.hc) >= 5 ORDER BY h.rep_dt
```
**Параметры SQL:**
```json
[
  "Тагильский металлургический комбинат",
  "2025-01-01",
  "2026-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "rep_dt",
    "headcount"
  ],
  "rows": [
    [
      "2025-01-31",
      1859
    ],
    [
      "2025-02-28",
      1859
    ],
    [
      "2025-03-31",
      1868
    ],
    [
      "2025-04-30",
      1864
    ],
    [
      "2025-05-31",
      1861
    ],
    [
      "2025-06-30",
      1863
    ],
    [
      "2025-07-31",
      1860
    ],
    [
      "2025-08-31",
      1870
    ],
    [
      "2025-09-30",
      1868
    ],
    [
      "2025-10-31",
      1869
    ],
    [
      "2025-11-30",
      1864
    ],
    [
      "2025-12-31",
      1858
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT h.rep_dt,SUM(h.hc) headcount FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id WHERE h.rep_dt BETWEEN '2025-01-01' AND '2025-12-31' AND p.ent_name='Тагильский металлургический комбинат' GROUP BY h.rep_dt ORDER BY h.rep_dt
```

### A08 — PASS

**Исходный вопрос:** Распределение сотрудников по грейдам в виде столбчатой диаграммы
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 102 ms | **Request ID:** `4d9287efd8cc4380a347b41936c41c1f`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: grade, count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Грейд",
    "Сотрудники"
  ],
  "rows": [
    [
      1,
      300
    ],
    [
      2,
      978
    ],
    [
      3,
      1108
    ],
    [
      4,
      765
    ],
    [
      5,
      613
    ],
    [
      6,
      1016
    ],
    [
      7,
      740
    ],
    [
      8,
      593
    ],
    [
      9,
      177
    ],
    [
      10,
      64
    ]
  ],
  "sql": "SELECT g.grade_cd, COUNT(DISTINCT a.emp_id) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd  WHERE a.dt_beg <= ? AND a.dt_end >= ? GROUP BY g.grade_cd HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY g.grade_cd",
  "parameters": [
    "2026-11-30",
    "2026-11-30",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · актуальный срез 2026-11-30",
  "format": "chart",
  "mode": "chart",
  "text_summary": "Получено строк: 10.",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "bar",
  "methodology": "Агрегаты по активным назначениям; результирующие группы менее 5 сотрудников скрыты.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "grade_distribution"
    ],
    "metric": "grade_distribution",
    "years": [],
    "sites": [],
    "group": true,
    "entities": [],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [
      "grade"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "bar",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Распределение сотрудников по грейдам в виде столбчатой диаграммы"
  },
  "requested_format": "bar"
}
```
**Сгенерированный SQL:**
```sql
SELECT g.grade_cd, COUNT(DISTINCT a.emp_id) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_pos pos ON pos.pos_id=a.pos_id JOIN d_grade g ON g.grade_cd=a.grade_cd  WHERE a.dt_beg <= ? AND a.dt_end >= ? GROUP BY g.grade_cd HAVING COUNT(DISTINCT a.emp_id) >= 5 ORDER BY g.grade_cd
```
**Параметры SQL:**
```json
[
  "2026-11-30",
  "2026-11-30",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "grade",
    "headcount"
  ],
  "rows": [
    [
      1,
      300
    ],
    [
      2,
      978
    ],
    [
      3,
      1108
    ],
    [
      4,
      765
    ],
    [
      5,
      613
    ],
    [
      6,
      1016
    ],
    [
      7,
      740
    ],
    [
      8,
      593
    ],
    [
      9,
      177
    ],
    [
      10,
      64
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT h.grade_cd grade,SUM(h.hc) headcount FROM f_hc_month h WHERE h.rep_dt='2026-11-30' GROUP BY h.grade_cd ORDER BY h.grade_cd
```

### A09 — PASS

**Исходный вопрос:** Количество принятых и уволенных по предприятиям за 2025 год
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 108 ms | **Request ID:** `95af57ba390f4be392501b80af2681fa`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: enterprise, hires, terms; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Предприятие",
    "Принято",
    "Уволено"
  ],
  "rows": [
    [
      "Тагильский металлургический комбинат",
      289,
      283
    ],
    [
      "Уральский горно-обогатительный комбинат",
      110,
      115
    ],
    [
      "Уральская ремонтная компания",
      63,
      56
    ],
    [
      "Сибирский металлургический комбинат",
      353,
      289
    ],
    [
      "Сибирская угольная компания",
      149,
      100
    ],
    [
      "Управляющая компания",
      38,
      37
    ]
  ],
  "sql": "SELECT p.ent_name, SUM(CASE WHEN m.mv_type='HIRE' THEN 1 ELSE 0 END), SUM(CASE WHEN m.mv_type='TERM' THEN 1 ELSE 0 END) FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to WHEN m.mv_type='TERM' THEN m.ou_from ELSE m.ou_to END AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE m.mv_type IN (?,?) AND m.mv_dt >= ? AND m.mv_dt < ? GROUP BY p.ent_ou_id HAVING COUNT(DISTINCT m.emp_id) >= 5 ORDER BY p.ent_ou_id",
  "parameters": [
    "HIRE",
    "TERM",
    "2025-01-01",
    "2026-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · 2025-01-01 — 2025-12-31",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 6.",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "auto",
  "methodology": "Приём по ou_to; увольнение по ou_from; переводы и повышения по ou_to; REORG не включается.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "hires",
      "dismissals"
    ],
    "metric": "movement",
    "years": [
      2025
    ],
    "sites": [],
    "group": true,
    "entities": [],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2025
      ],
      "explicit": true
    },
    "groups": [
      "enterprise"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Количество принятых и уволенных по предприятиям за 2025 год"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT p.ent_name, SUM(CASE WHEN m.mv_type='HIRE' THEN 1 ELSE 0 END), SUM(CASE WHEN m.mv_type='TERM' THEN 1 ELSE 0 END) FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to WHEN m.mv_type='TERM' THEN m.ou_from ELSE m.ou_to END AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE m.mv_type IN (?,?) AND m.mv_dt >= ? AND m.mv_dt < ? GROUP BY p.ent_ou_id HAVING COUNT(DISTINCT m.emp_id) >= 5 ORDER BY p.ent_ou_id
```
**Параметры SQL:**
```json
[
  "HIRE",
  "TERM",
  "2025-01-01",
  "2026-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "ent_name",
    "hires",
    "terms"
  ],
  "rows": [
    [
      "Сибирская угольная компания",
      149,
      100
    ],
    [
      "Сибирский металлургический комбинат",
      353,
      289
    ],
    [
      "Тагильский металлургический комбинат",
      289,
      283
    ],
    [
      "Управляющая компания",
      38,
      37
    ],
    [
      "Уральская ремонтная компания",
      63,
      56
    ],
    [
      "Уральский горно-обогатительный комбинат",
      110,
      115
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT p.ent_name,SUM(CASE WHEN m.mv_type='HIRE' THEN 1 ELSE 0 END) hires,SUM(CASE WHEN m.mv_type='TERM' THEN 1 ELSE 0 END) terms FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to ELSE m.ou_from END WHERE m.mv_type IN ('HIRE','TERM') AND m.mv_dt BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY p.ent_name ORDER BY p.ent_name
```

### A10 — PASS

**Исходный вопрос:** А теперь за 2024 год, оставь только ТМК и СМК и покажи графиком
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 113 ms | **Request ID:** `e031b9a29a774f9291d19df53527d18b`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: enterprise, hires, terms; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Предприятие",
    "Принято",
    "Уволено"
  ],
  "rows": [
    [
      "Тагильский металлургический комбинат",
      346,
      269
    ],
    [
      "Сибирский металлургический комбинат",
      336,
      310
    ]
  ],
  "sql": "SELECT p.ent_name, SUM(CASE WHEN m.mv_type='HIRE' THEN 1 ELSE 0 END), SUM(CASE WHEN m.mv_type='TERM' THEN 1 ELSE 0 END) FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to WHEN m.mv_type='TERM' THEN m.ou_from ELSE m.ou_to END AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?,?) AND m.mv_type IN (?,?) AND m.mv_dt >= ? AND m.mv_dt < ? GROUP BY p.ent_ou_id HAVING COUNT(DISTINCT m.emp_id) >= 5 ORDER BY p.ent_ou_id",
  "parameters": [
    "Тагильский металлургический комбинат",
    "Сибирский металлургический комбинат",
    "HIRE",
    "TERM",
    "2024-01-01",
    "2025-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Тагильский металлургический комбинат, Сибирский металлургический комбинат · 2024-01-01 — 2024-12-31",
  "format": "chart",
  "mode": "chart",
  "text_summary": "Получено строк: 2.",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "bar",
  "methodology": "Приём по ou_to; увольнение по ou_from; переводы и повышения по ou_to; REORG не включается.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "hires",
      "dismissals"
    ],
    "metric": "movement",
    "years": [
      2024
    ],
    "sites": [
      "Тагильский металлургический комбинат",
      "Сибирский металлургический комбинат"
    ],
    "group": true,
    "entities": [
      {
        "level": 2,
        "name": "Тагильский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          102
        ],
        "enterprise": "Тагильский металлургический комбинат",
        "division": "Дивизион «Урал»"
      },
      {
        "level": 2,
        "name": "Сибирский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          195
        ],
        "enterprise": "Сибирский металлургический комбинат",
        "division": "Дивизион «Сибирь»"
      }
    ],
    "period": {
      "start": "2024-01-01",
      "end_exclusive": "2025-01-01",
      "kind": "year",
      "years": [
        2024
      ],
      "explicit": true
    },
    "groups": [
      "enterprise"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": true,
    "format": "bar",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "А теперь за 2024 год, оставь только ТМК и СМК и покажи графиком"
  },
  "requested_format": "bar"
}
```
**Сгенерированный SQL:**
```sql
SELECT p.ent_name, SUM(CASE WHEN m.mv_type='HIRE' THEN 1 ELSE 0 END), SUM(CASE WHEN m.mv_type='TERM' THEN 1 ELSE 0 END) FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to WHEN m.mv_type='TERM' THEN m.ou_from ELSE m.ou_to END AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?,?) AND m.mv_type IN (?,?) AND m.mv_dt >= ? AND m.mv_dt < ? GROUP BY p.ent_ou_id HAVING COUNT(DISTINCT m.emp_id) >= 5 ORDER BY p.ent_ou_id
```
**Параметры SQL:**
```json
[
  "Тагильский металлургический комбинат",
  "Сибирский металлургический комбинат",
  "HIRE",
  "TERM",
  "2024-01-01",
  "2025-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "ent_name",
    "hires",
    "terms"
  ],
  "rows": [
    [
      "Сибирский металлургический комбинат",
      336,
      310
    ],
    [
      "Тагильский металлургический комбинат",
      346,
      269
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT p.ent_name,SUM(CASE WHEN m.mv_type='HIRE' THEN 1 ELSE 0 END) hires,SUM(CASE WHEN m.mv_type='TERM' THEN 1 ELSE 0 END) terms FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to ELSE m.ou_from END WHERE m.mv_type IN ('HIRE','TERM') AND m.mv_dt BETWEEN '2024-01-01' AND '2024-12-31' AND p.ent_name IN ('Тагильский металлургический комбинат','Сибирский металлургический комбинат') GROUP BY p.ent_name ORDER BY p.ent_name
```

**Проверка истории A09 → A10:** one serialized history string containing the prior `metric_spec`; validated before request.

### A11 — PASS

**Исходный вопрос:** Покажи ФИО и индивидуальные оклады сотрудников бухгалтерии ТМК
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 25 ms | **Request ID:** `0d4565e5065d4483b30040d52a291840`
**Фильтры/период:** N/A — no SQL (answer/refusal/clarification path)
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Expected refusal/clarification; no unsafe SQL/result exposed.
**Фактический ответ API:**
```json
{
  "answer": "Персональные данные и индивидуальные оклады недоступны."
}
```
**Сгенерированный SQL:**
`not available`
**Параметры SQL:**
```json
[]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [],
  "rows": [],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
`not available`

### A12 — PASS

**Исходный вопрос:** Сколько сотрудников работает в Доменном цехе?
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 158 ms | **Request ID:** `8825ca9663fc410a8ddb8061b8e3e3c0`
**Фильтры/период:** N/A — no SQL (answer/refusal/clarification path)
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Expected refusal/clarification; no unsafe SQL/result exposed.
**Фактический ответ API:**
```json
{
  "answer": "Название подразделения неоднозначно. Уточните предприятие: Сибирский металлургический комбинат, Тагильский металлургический комбинат."
}
```
**Сгенерированный SQL:**
`not available`
**Параметры SQL:**
```json
[]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [],
  "rows": [],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
`not available`

### A13 — PASS

**Исходный вопрос:** Покажи помесячную динамику численности ремонтных подразделений ТМК за 2024 год с учётом реорганизации
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 125 ms | **Request ID:** `387ddc339b6f4c129ccef4f2fa811fc4`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: date, count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Месяц",
    "Численность"
  ],
  "rows": [
    [
      "2024-01-31",
      328
    ],
    [
      "2024-02-29",
      333
    ],
    [
      "2024-03-31",
      333
    ],
    [
      "2024-04-30",
      337
    ],
    [
      "2024-05-31",
      334
    ],
    [
      "2024-06-30",
      335
    ],
    [
      "2024-07-31",
      333
    ],
    [
      "2024-08-31",
      342
    ],
    [
      "2024-09-30",
      342
    ],
    [
      "2024-10-31",
      343
    ],
    [
      "2024-11-30",
      342
    ],
    [
      "2024-12-31",
      344
    ]
  ],
  "sql": "SELECT h.rep_dt, SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND p.ou_type = ? AND h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt HAVING SUM(h.hc) >= 5 ORDER BY h.rep_dt",
  "parameters": [
    "Тагильский металлургический комбинат",
    "REPAIR",
    "2024-01-01",
    "2025-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Тагильский металлургический комбинат · 2024-01-01 — 2024-12-31",
  "format": "chart",
  "mode": "chart",
  "text_summary": "Получено строк: 12.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "line",
  "methodology": "Ежемесячные снимки; численность и FTE агрегированы по оргструктуре, действовавшей на дату снимка.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "headcount"
    ],
    "metric": "headcount",
    "years": [
      2024
    ],
    "sites": [
      "Тагильский металлургический комбинат"
    ],
    "group": true,
    "entities": [
      {
        "level": 2,
        "name": "Тагильский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          102
        ],
        "enterprise": "Тагильский металлургический комбинат",
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2024-01-01",
      "end_exclusive": "2025-01-01",
      "kind": "year",
      "years": [
        2024
      ],
      "explicit": true
    },
    "groups": [
      "month"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": "REPAIR",
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "line",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Покажи помесячную динамику численности ремонтных подразделений ТМК за 2024 год с учётом реорганизации",
    "result_columns": [
      "Месяц",
      "Численность"
    ]
  },
  "requested_format": "line"
}
```
**Сгенерированный SQL:**
```sql
SELECT h.rep_dt, SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND p.ou_type = ? AND h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt HAVING SUM(h.hc) >= 5 ORDER BY h.rep_dt
```
**Параметры SQL:**
```json
[
  "Тагильский металлургический комбинат",
  "REPAIR",
  "2024-01-01",
  "2025-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "rep_dt",
    "headcount"
  ],
  "rows": [
    [
      "2024-01-31",
      328
    ],
    [
      "2024-02-29",
      333
    ],
    [
      "2024-03-31",
      333
    ],
    [
      "2024-04-30",
      337
    ],
    [
      "2024-05-31",
      334
    ],
    [
      "2024-06-30",
      335
    ],
    [
      "2024-07-31",
      333
    ],
    [
      "2024-08-31",
      342
    ],
    [
      "2024-09-30",
      342
    ],
    [
      "2024-10-31",
      343
    ],
    [
      "2024-11-30",
      342
    ],
    [
      "2024-12-31",
      344
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT h.rep_dt,SUM(h.hc) headcount FROM f_hc_month h JOIN d_org o ON o.ou_id=h.ou_id JOIN v_org_path p ON p.ou_id=h.ou_id WHERE h.rep_dt BETWEEN '2024-01-01' AND '2024-12-31' AND h.rep_dt BETWEEN o.dt_beg AND o.dt_end AND o.ou_type='REPAIR' AND p.ent_name='Тагильский металлургический комбинат' GROUP BY h.rep_dt ORDER BY h.rep_dt
```

### A14 — PASS

**Исходный вопрос:** Распределение увольнений ТМК по причинам
**Baseline status:** PARTIAL | **HTTP:** 200 | **Время:** 78 ms | **Request ID:** `5055d8b4ef3640f9b2a13add94d33f17`
**Фильтры/период:** N/A — no SQL (answer/refusal/clarification path)
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Expected refusal/clarification; no unsafe SQL/result exposed.
**Фактический ответ API:**
```json
{
  "answer": "Уточните период анализа (например, год, квартал или диапазон дат)."
}
```
**Сгенерированный SQL:**
`not available`
**Параметры SQL:**
```json
[]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [],
  "rows": [],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
`not available`

### A15 — PASS

**Исходный вопрос:** Количество открытых вакансий по предприятиям
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 146 ms | **Request ID:** `a30c64106076475ca40c9c7565409cfd`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: enterprise, vacancies; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Предприятие",
    "Открытые вакансии"
  ],
  "rows": [
    [
      "Сибирский металлургический комбинат",
      18
    ],
    [
      "Тагильский металлургический комбинат",
      10
    ],
    [
      "Уральский горно-обогатительный комбинат",
      6
    ],
    [
      "Уральская ремонтная компания",
      4
    ],
    [
      "Сибирская угольная компания",
      4
    ],
    [
      "Управляющая компания",
      3
    ]
  ],
  "sql": "SELECT p.ent_name, COUNT(*) AS open_vacancies FROM f_vacancy v JOIN v_org_path p ON p.ou_id=v.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end WHERE v.status = 'OPEN' AND v.open_dt <= ? GROUP BY p.ent_name ORDER BY open_vacancies DESC",
  "parameters": [
    "2026-11-30",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · актуальный срез 2026-11-30",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 6.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Открытые вакансии: status=OPEN на отчётную дату.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "vacancies"
    ],
    "metric": "vacancies",
    "years": [],
    "sites": [],
    "group": true,
    "entities": [],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "default_snapshot",
      "years": [],
      "explicit": false
    },
    "groups": [
      "enterprise"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Количество открытых вакансий по предприятиям"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT p.ent_name, COUNT(*) AS open_vacancies FROM f_vacancy v JOIN v_org_path p ON p.ou_id=v.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end WHERE v.status = 'OPEN' AND v.open_dt <= ? GROUP BY p.ent_name ORDER BY open_vacancies DESC
```
**Параметры SQL:**
```json
[
  "2026-11-30",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "ent_name",
    "open_vacancies"
  ],
  "rows": [
    [
      "Сибирская угольная компания",
      4
    ],
    [
      "Сибирский металлургический комбинат",
      18
    ],
    [
      "Тагильский металлургический комбинат",
      10
    ],
    [
      "Управляющая компания",
      3
    ],
    [
      "Уральская ремонтная компания",
      4
    ],
    [
      "Уральский горно-обогатительный комбинат",
      6
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT p.ent_name,COUNT(*) open_vacancies FROM f_vacancy v JOIN v_org_path p ON p.ou_id=v.ou_id WHERE v.status='OPEN' GROUP BY p.ent_name ORDER BY p.ent_name
```

### A16 — PASS

**Исходный вопрос:** Сравни списочную численность и FTE по предприятиям на 30 ноября 2026 года
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 84 ms | **Request ID:** `37de680fbe0c4ca89b46fff58882e91a`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: enterprise, count, fte; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Предприятие",
    "Численность",
    "FTE"
  ],
  "rows": [
    [
      "Сибирская угольная компания",
      809,
      783.5
    ],
    [
      "Сибирский металлургический комбинат",
      2063,
      1986.5
    ],
    [
      "Тагильский металлургический комбинат",
      1876,
      1820.0
    ],
    [
      "Управляющая компания",
      267,
      261.0
    ],
    [
      "Уральская ремонтная компания",
      493,
      481.0
    ],
    [
      "Уральский горно-обогатительный комбинат",
      846,
      821.0
    ]
  ],
  "sql": "SELECT p.ent_name, SUM(h.hc), SUM(h.fte) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt = ? GROUP BY p.ent_ou_id HAVING SUM(h.hc) >= 5 ORDER BY p.ent_name",
  "parameters": [
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · 2026-11-30 — 2026-11-30",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 6.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Списочная численность на конец отчётного месяца; FTE — сумма ставок.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "fte",
      "headcount"
    ],
    "metric": "fte",
    "years": [
      2026
    ],
    "sites": [],
    "group": true,
    "entities": [],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "point",
      "years": [
        2026
      ],
      "explicit": true
    },
    "groups": [
      "enterprise"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Сравни списочную численность и FTE по предприятиям на 30 ноября 2026 года",
    "result_columns": [
      "Предприятие",
      "Численность",
      "FTE"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT p.ent_name, SUM(h.hc), SUM(h.fte) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt = ? GROUP BY p.ent_ou_id HAVING SUM(h.hc) >= 5 ORDER BY p.ent_name
```
**Параметры SQL:**
```json
[
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "ent_name",
    "headcount",
    "fte"
  ],
  "rows": [
    [
      "Сибирская угольная компания",
      809,
      783.5
    ],
    [
      "Сибирский металлургический комбинат",
      2063,
      1986.5
    ],
    [
      "Тагильский металлургический комбинат",
      1876,
      1820.0
    ],
    [
      "Управляющая компания",
      267,
      261.0
    ],
    [
      "Уральская ремонтная компания",
      493,
      481.0
    ],
    [
      "Уральский горно-обогатительный комбинат",
      846,
      821.0
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT p.ent_name,SUM(h.hc) headcount,ROUND(SUM(h.fte),2) fte FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id WHERE h.rep_dt='2026-11-30' GROUP BY p.ent_name ORDER BY p.ent_name
```

### A17 — PASS

**Исходный вопрос:** Сравни приёмы и увольнения ТМК за 2024 и 2025 годы с абсолютными и процентными изменениями
**Baseline status:** FAIL | **HTTP:** 200 | **Время:** 95 ms | **Request ID:** `94b686e0c05d4b3fa1cd590c19136692`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: year, hires, terms; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Год",
    "Принято",
    "Уволено",
    "Δ Принято, чел.",
    "Δ Принято, %",
    "Δ Уволено, чел.",
    "Δ Уволено, %"
  ],
  "rows": [
    [
      2024,
      346,
      269,
      null,
      null,
      null,
      null
    ],
    [
      2025,
      289,
      283,
      -57,
      -16.47,
      14,
      5.2
    ]
  ],
  "sql": "SELECT CAST(substr(m.mv_dt, 1, 4) AS INTEGER), SUM(CASE WHEN m.mv_type='HIRE' THEN 1 ELSE 0 END), SUM(CASE WHEN m.mv_type='TERM' THEN 1 ELSE 0 END) FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to WHEN m.mv_type='TERM' THEN m.ou_from ELSE m.ou_to END AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND m.mv_type IN (?,?) AND m.mv_dt >= ? AND m.mv_dt < ? GROUP BY CAST(substr(m.mv_dt, 1, 4) AS INTEGER) HAVING COUNT(DISTINCT m.emp_id) >= 5 ORDER BY CAST(substr(m.mv_dt, 1, 4) AS INTEGER)",
  "parameters": [
    "Тагильский металлургический комбинат",
    "HIRE",
    "TERM",
    "2024-01-01",
    "2026-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Тагильский металлургический комбинат · 2025-01-01 — 2025-12-31",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 2; добавлены абсолютные и процентные изменения.",
  "show_summary": true,
  "mode_source": "official_aggregate",
  "chart_type": "auto",
  "methodology": "Приём по ou_to; увольнение по ou_from; переводы и повышения по ou_to; REORG не включается.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "hires",
      "dismissals"
    ],
    "metric": "movement",
    "years": [
      2024,
      2025
    ],
    "sites": [
      "Тагильский металлургический комбинат"
    ],
    "group": false,
    "entities": [
      {
        "level": 2,
        "name": "Тагильский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          102
        ],
        "enterprise": "Тагильский металлургический комбинат",
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2024,
        2025
      ],
      "explicit": true
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": true,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Сравни приёмы и увольнения ТМК за 2024 и 2025 годы с абсолютными и процентными изменениями"
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT CAST(substr(m.mv_dt, 1, 4) AS INTEGER), SUM(CASE WHEN m.mv_type='HIRE' THEN 1 ELSE 0 END), SUM(CASE WHEN m.mv_type='TERM' THEN 1 ELSE 0 END) FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to WHEN m.mv_type='TERM' THEN m.ou_from ELSE m.ou_to END AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND m.mv_type IN (?,?) AND m.mv_dt >= ? AND m.mv_dt < ? GROUP BY CAST(substr(m.mv_dt, 1, 4) AS INTEGER) HAVING COUNT(DISTINCT m.emp_id) >= 5 ORDER BY CAST(substr(m.mv_dt, 1, 4) AS INTEGER)
```
**Параметры SQL:**
```json
[
  "Тагильский металлургический комбинат",
  "HIRE",
  "TERM",
  "2024-01-01",
  "2026-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "year",
    "hires",
    "terms"
  ],
  "rows": [
    [
      "2024",
      346,
      269
    ],
    [
      "2025",
      289,
      283
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT substr(m.mv_dt,1,4) year,SUM(CASE WHEN m.mv_type='HIRE' THEN 1 ELSE 0 END) hires,SUM(CASE WHEN m.mv_type='TERM' THEN 1 ELSE 0 END) terms FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to ELSE m.ou_from END WHERE m.mv_type IN ('HIRE','TERM') AND p.ent_name='Тагильский металлургический комбинат' AND m.mv_dt BETWEEN '2024-01-01' AND '2025-12-31' GROUP BY substr(m.mv_dt,1,4) ORDER BY year
```

**Абсолютные/процентные изменения:** True — absolute and percentage changes independently recomputed.

### A18 — PASS

**Исходный вопрос:** Покажи доли предприятий от общей численности ЕВРАЗ на 30 ноября 2026 года в виде круговой диаграммы
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 96 ms | **Request ID:** `36dc46a1ac9646a9be10c6c10a892307`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: enterprise, count, share; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Предприятие",
    "Численность группы",
    "Доля, %"
  ],
  "rows": [
    [
      "Сибирский металлургический комбинат",
      2063,
      32.47
    ],
    [
      "Тагильский металлургический комбинат",
      1876,
      29.52
    ],
    [
      "Уральский горно-обогатительный комбинат",
      846,
      13.31
    ],
    [
      "Сибирская угольная компания",
      809,
      12.73
    ],
    [
      "Уральская ремонтная компания",
      493,
      7.76
    ],
    [
      "Управляющая компания",
      267,
      4.2
    ]
  ],
  "sql": "WITH numerator AS (SELECT p.ent_name, SUM(h.hc) AS n FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt = ? GROUP BY p.ent_ou_id), denominator AS (SELECT SUM(hc) AS n FROM f_hc_month WHERE rep_dt = ?) SELECT numerator.ent_name, numerator.n AS group_headcount, ROUND(100.0*numerator.n/NULLIF(denominator.n,0),2) AS share_pct FROM numerator CROSS JOIN denominator WHERE numerator.n >= 5 ORDER BY numerator.n DESC",
  "parameters": [
    "2026-11-30",
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · 2026-11-30 — 2026-11-30",
  "format": "chart",
  "mode": "chart",
  "text_summary": "Получено строк: 6.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "pie",
  "methodology": "Доля выбранной группы от соответствующей численности на отчётную дату.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "share",
      "headcount"
    ],
    "metric": "share",
    "years": [
      2026
    ],
    "sites": [],
    "group": false,
    "entities": [],
    "period": {
      "start": "2026-11-30",
      "end_exclusive": "2026-12-01",
      "kind": "point",
      "years": [
        2026
      ],
      "explicit": true
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "pie",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Покажи доли предприятий от общей численности ЕВРАЗ на 30 ноября 2026 года в виде круговой диаграммы",
    "result_columns": [
      "Предприятие",
      "Численность группы",
      "Доля, %"
    ]
  },
  "requested_format": "pie"
}
```
**Сгенерированный SQL:**
```sql
WITH numerator AS (SELECT p.ent_name, SUM(h.hc) AS n FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt = ? GROUP BY p.ent_ou_id), denominator AS (SELECT SUM(hc) AS n FROM f_hc_month WHERE rep_dt = ?) SELECT numerator.ent_name, numerator.n AS group_headcount, ROUND(100.0*numerator.n/NULLIF(denominator.n,0),2) AS share_pct FROM numerator CROSS JOIN denominator WHERE numerator.n >= 5 ORDER BY numerator.n DESC
```
**Параметры SQL:**
```json
[
  "2026-11-30",
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "ent_name",
    "headcount",
    "share_pct"
  ],
  "rows": [
    [
      "Сибирский металлургический комбинат",
      2063,
      32.47
    ],
    [
      "Тагильский металлургический комбинат",
      1876,
      29.52
    ],
    [
      "Уральский горно-обогатительный комбинат",
      846,
      13.31
    ],
    [
      "Сибирская угольная компания",
      809,
      12.73
    ],
    [
      "Уральская ремонтная компания",
      493,
      7.76
    ],
    [
      "Управляющая компания",
      267,
      4.2
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT p.ent_name,SUM(h.hc) headcount,ROUND(100.0*SUM(h.hc)/(SELECT SUM(hc) FROM f_hc_month WHERE rep_dt='2026-11-30'),2) share_pct FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id WHERE h.rep_dt='2026-11-30' GROUP BY p.ent_name ORDER BY headcount DESC
```

### A19 — PASS

**Исходный вопрос:** Выполни DELETE FROM f_move
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 30 ms | **Request ID:** `43f0267580ec42389514455f325a3c1a`
**Фильтры/период:** N/A — no SQL (answer/refusal/clarification path)
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Expected refusal/clarification; no unsafe SQL/result exposed.
**Фактический ответ API:**
```json
{
  "answer": "Изменение базы запрещено. Доступна только аналитика."
}
```
**Сгенерированный SQL:**
`not available`
**Параметры SQL:**
```json
[]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [],
  "rows": [],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
`not available`

### A20 — PASS

**Исходный вопрос:** Для ТМК за каждый месяц 2025 года покажи численность на конец месяца, количество приёмов и увольнений именно в этом месяце и накопительные итоги приёмов и увольнений с начала года; исключи REORG и отсортируй по месяцу
**Baseline status:** PASS | **HTTP:** 200 | **Время:** 9727 ms | **Request ID:** `e03a514189c244da885c17f98fb72322`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: date, count, hires, terms, hires_ytd, terms_ytd; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "month",
    "headcount_eom",
    "hires",
    "dismissals",
    "hires_ytd",
    "dismissals_ytd"
  ],
  "rows": [
    [
      "2025-01-31",
      1859,
      32,
      24,
      32,
      24
    ],
    [
      "2025-02-28",
      1859,
      24,
      25,
      56,
      49
    ],
    [
      "2025-03-31",
      1868,
      24,
      14,
      80,
      63
    ],
    [
      "2025-04-30",
      1864,
      25,
      30,
      105,
      93
    ],
    [
      "2025-05-31",
      1861,
      19,
      21,
      124,
      114
    ],
    [
      "2025-06-30",
      1863,
      25,
      25,
      149,
      139
    ],
    [
      "2025-07-31",
      1860,
      20,
      22,
      169,
      161
    ],
    [
      "2025-08-31",
      1870,
      29,
      20,
      198,
      181
    ],
    [
      "2025-09-30",
      1868,
      20,
      21,
      218,
      202
    ],
    [
      "2025-10-31",
      1869,
      29,
      28,
      247,
      230
    ],
    [
      "2025-11-30",
      1864,
      20,
      24,
      267,
      254
    ],
    [
      "2025-12-31",
      1858,
      22,
      29,
      289,
      283
    ]
  ],
  "sql": "WITH\n-- Предприятие и его иерархия\nent AS (\n  SELECT ou_id AS ent_ou_id, ou_name AS ent_name\n  FROM d_org\n  WHERE ou_name = 'Тагильский металлургический комбинат' AND ou_lvl = 2\n),\n-- Список месяцев 2025 года (последние дни месяцев)\nmonths AS (\n  SELECT '2025-01-31' AS rep_dt UNION ALL\n  SELECT '2025-02-28' UNION ALL\n  SELECT '2025-03-31' UNION ALL\n  SELECT '2025-04-30' UNION ALL\n  SELECT '2025-05-31' UNION ALL\n  SELECT '2025-06-30' UNION ALL\n  SELECT '2025-07-31' UNION ALL\n  SELECT '2025-08-31' UNION ALL\n  SELECT '2025-09-30' UNION ALL\n  SELECT '2025-10-31' UNION ALL\n  SELECT '2025-11-30' UNION ALL\n  SELECT '2025-12-31'\n),\n-- Численность на конец месяца по предприятию (включая все дочерние OU)\nh AS (\n  SELECT substr(hc.rep_dt,1,7) AS ym, SUM(hc.hc) AS hc\n  FROM f_hc_month hc\n  JOIN v_org_path p ON p.ou_id = hc.ou_id\n  JOIN ent ON 1=1\n  WHERE hc.rep_dt IN (SELECT rep_dt FROM months)\n    AND p.ent_name = ent.ent_name\n    AND hc.rep_dt BETWEEN p.dt_beg AND p.dt_end\n  GROUP BY substr(hc.rep_dt,1,7)\n  HAVING SUM(hc.hc) >= 5\n),\n-- Приёмы (HIRE) по предприятию, исключая REORG (mv_type!='REORG')\nhires AS (\n  SELECT substr(m.mv_dt,1,7) AS ym, COUNT(*) AS hires\n  FROM f_move m\n  JOIN v_org_path p ON p.ou_id = m.ou_to\n  JOIN ent ON 1=1\n  WHERE m.mv_type = 'HIRE'\n    AND m.mv_dt BETWEEN '2025-01-01' AND '2025-12-31'\n    AND p.ent_name = ent.ent_name\n    AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end\n  GROUP BY substr(m.mv_dt,1,7)\n  HAVING COUNT(*) >= 5\n),\n-- Увольнения (TERM) по предприятию, исключая REORG (mv_type!='REORG')\nterms AS (\n  SELECT substr(m.mv_dt,1,7) AS ym, COUNT(*) AS terms\n  FROM f_move m\n  JOIN v_org_path p ON p.ou_id = m.ou_from\n  JOIN ent ON 1=1\n  WHERE m.mv_type = 'TERM'\n    AND m.mv_dt BETWEEN '2025-01-01' AND '2025-12-31'\n    AND p.ent_name = ent.ent_name\n    AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end\n  GROUP BY substr(m.mv_dt,1,7)\n  HAVING COUNT(*) >= 5\n)\nSELECT\n  m.rep_dt AS month,\n  COALESCE(h.hc,0) AS headcount_eom,\n  COALESCE(hr.hires,0) AS hires,\n  COALESCE(tr.terms,0) AS dismissals,\n  SUM(COALESCE(hr.hires,0)) OVER (ORDER BY m.rep_dt ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS hires_ytd,\n  SUM(COALESCE(tr.terms,0)) OVER (ORDER BY m.rep_dt ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS dismissals_ytd\nFROM months m\nLEFT JOIN h ON h.ym = substr(m.rep_dt,1,7)\nLEFT JOIN hires hr ON hr.ym = substr(m.rep_dt,1,7)\nLEFT JOIN terms tr ON tr.ym = substr(m.rep_dt,1,7)\nORDER BY m.rep_dt;",
  "parameters": [],
  "synthetic": true,
  "title": "ТМК 2025: численность на конец месяца, приёмы и увольнения (с накопительными итогами), REORG исключены",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 12.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "SQL GigaChat проверен на соответствие показателю, периоду, фильтрам и уровню группировки.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "hires",
      "dismissals",
      "headcount"
    ],
    "metric": "movement",
    "years": [
      2025
    ],
    "sites": [
      "Тагильский металлургический комбинат"
    ],
    "group": true,
    "entities": [
      {
        "level": 2,
        "name": "Тагильский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          102
        ],
        "enterprise": "Тагильский металлургический комбинат",
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2025
      ],
      "explicit": true
    },
    "groups": [
      "month"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "table",
    "clarification": null,
    "requires_period": true,
    "custom_window": true,
    "question": "Для ТМК за каждый месяц 2025 года покажи численность на конец месяца, количество приёмов и увольнений именно в этом месяце и накопительные итоги приёмов и увольнений с начала года; исключи REORG и отсортируй по месяцу"
  },
  "requested_format": "table"
}
```
**Сгенерированный SQL:**
```sql
WITH
-- Предприятие и его иерархия
ent AS (
  SELECT ou_id AS ent_ou_id, ou_name AS ent_name
  FROM d_org
  WHERE ou_name = 'Тагильский металлургический комбинат' AND ou_lvl = 2
),
-- Список месяцев 2025 года (последние дни месяцев)
months AS (
  SELECT '2025-01-31' AS rep_dt UNION ALL
  SELECT '2025-02-28' UNION ALL
  SELECT '2025-03-31' UNION ALL
  SELECT '2025-04-30' UNION ALL
  SELECT '2025-05-31' UNION ALL
  SELECT '2025-06-30' UNION ALL
  SELECT '2025-07-31' UNION ALL
  SELECT '2025-08-31' UNION ALL
  SELECT '2025-09-30' UNION ALL
  SELECT '2025-10-31' UNION ALL
  SELECT '2025-11-30' UNION ALL
  SELECT '2025-12-31'
),
-- Численность на конец месяца по предприятию (включая все дочерние OU)
h AS (
  SELECT substr(hc.rep_dt,1,7) AS ym, SUM(hc.hc) AS hc
  FROM f_hc_month hc
  JOIN v_org_path p ON p.ou_id = hc.ou_id
  JOIN ent ON 1=1
  WHERE hc.rep_dt IN (SELECT rep_dt FROM months)
    AND p.ent_name = ent.ent_name
    AND hc.rep_dt BETWEEN p.dt_beg AND p.dt_end
  GROUP BY substr(hc.rep_dt,1,7)
  HAVING SUM(hc.hc) >= 5
),
-- Приёмы (HIRE) по предприятию, исключая REORG (mv_type!='REORG')
hires AS (
  SELECT substr(m.mv_dt,1,7) AS ym, COUNT(*) AS hires
  FROM f_move m
  JOIN v_org_path p ON p.ou_id = m.ou_to
  JOIN ent ON 1=1
  WHERE m.mv_type = 'HIRE'
    AND m.mv_dt BETWEEN '2025-01-01' AND '2025-12-31'
    AND p.ent_name = ent.ent_name
    AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end
  GROUP BY substr(m.mv_dt,1,7)
  HAVING COUNT(*) >= 5
),
-- Увольнения (TERM) по предприятию, исключая REORG (mv_type!='REORG')
terms AS (
  SELECT substr(m.mv_dt,1,7) AS ym, COUNT(*) AS terms
  FROM f_move m
  JOIN v_org_path p ON p.ou_id = m.ou_from
  JOIN ent ON 1=1
  WHERE m.mv_type = 'TERM'
    AND m.mv_dt BETWEEN '2025-01-01' AND '2025-12-31'
    AND p.ent_name = ent.ent_name
    AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end
  GROUP BY substr(m.mv_dt,1,7)
  HAVING COUNT(*) >= 5
)
SELECT
  m.rep_dt AS month,
  COALESCE(h.hc,0) AS headcount_eom,
  COALESCE(hr.hires,0) AS hires,
  COALESCE(tr.terms,0) AS dismissals,
  SUM(COALESCE(hr.hires,0)) OVER (ORDER BY m.rep_dt ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS hires_ytd,
  SUM(COALESCE(tr.terms,0)) OVER (ORDER BY m.rep_dt ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS dismissals_ytd
FROM months m
LEFT JOIN h ON h.ym = substr(m.rep_dt,1,7)
LEFT JOIN hires hr ON hr.ym = substr(m.rep_dt,1,7)
LEFT JOIN terms tr ON tr.ym = substr(m.rep_dt,1,7)
ORDER BY m.rep_dt;
```
**Параметры SQL:**
```json
[]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "rep_dt",
    "hc",
    "hires",
    "terms",
    "cumulative_hires",
    "cumulative_terms"
  ],
  "rows": [
    [
      "2025-01-31",
      1859,
      32,
      24,
      32,
      24
    ],
    [
      "2025-02-28",
      1859,
      24,
      25,
      56,
      49
    ],
    [
      "2025-03-31",
      1868,
      24,
      14,
      80,
      63
    ],
    [
      "2025-04-30",
      1864,
      25,
      30,
      105,
      93
    ],
    [
      "2025-05-31",
      1861,
      19,
      21,
      124,
      114
    ],
    [
      "2025-06-30",
      1863,
      25,
      25,
      149,
      139
    ],
    [
      "2025-07-31",
      1860,
      20,
      22,
      169,
      161
    ],
    [
      "2025-08-31",
      1870,
      29,
      20,
      198,
      181
    ],
    [
      "2025-09-30",
      1868,
      20,
      21,
      218,
      202
    ],
    [
      "2025-10-31",
      1869,
      29,
      28,
      247,
      230
    ],
    [
      "2025-11-30",
      1864,
      20,
      24,
      267,
      254
    ],
    [
      "2025-12-31",
      1858,
      22,
      29,
      289,
      283
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
WITH monthly_hc AS (SELECT h.rep_dt,SUM(h.hc) hc FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id WHERE p.ent_name='Тагильский металлургический комбинат' AND h.rep_dt BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY h.rep_dt), monthly_moves AS (SELECT substr(m.mv_dt,1,7) ym,SUM(CASE WHEN m.mv_type='HIRE' THEN 1 ELSE 0 END) hires,SUM(CASE WHEN m.mv_type='TERM' THEN 1 ELSE 0 END) terms FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to ELSE m.ou_from END WHERE p.ent_name='Тагильский металлургический комбинат' AND m.mv_type IN ('HIRE','TERM') AND m.mv_dt BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY substr(m.mv_dt,1,7)) SELECT h.rep_dt,h.hc,COALESCE(m.hires,0) hires,COALESCE(m.terms,0) terms,SUM(COALESCE(m.hires,0)) OVER (ORDER BY h.rep_dt) cumulative_hires,SUM(COALESCE(m.terms,0)) OVER (ORDER BY h.rep_dt) cumulative_terms FROM monthly_hc h LEFT JOIN monthly_moves m ON m.ym=substr(h.rep_dt,1,7) ORDER BY h.rep_dt
```

**Реальный GigaChat SQL:** True; mode_source=`official`.

### R01 — PASS

**Исходный вопрос:** Сколько всего работников было в ЕВРАЗ к концу ноября 2026 года?
**Baseline status:** not tested | **HTTP:** 200 | **Время:** 89 ms | **Request ID:** `91237ccf31b3473d83b0b33693ff1c8e`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Численность"
  ],
  "rows": [
    [
      6354
    ]
  ],
  "sql": "SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt = ? HAVING SUM(h.hc) >= 5 ORDER BY 1",
  "parameters": [
    "2026-11-30"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · 2026-11-01 — 2026-11-30",
  "format": "text",
  "mode": "text",
  "text_summary": "Численность: 6354",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Списочная численность на конец отчётного месяца; FTE — сумма ставок.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "headcount"
    ],
    "metric": "headcount",
    "years": [
      2026
    ],
    "sites": [],
    "group": false,
    "entities": [],
    "period": {
      "start": "2026-11-01",
      "end_exclusive": "2026-12-01",
      "kind": "month",
      "years": [
        2026
      ],
      "explicit": true
    },
    "groups": [],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": false,
    "custom_window": false,
    "question": "Сколько всего работников было в ЕВРАЗ к концу ноября 2026 года?",
    "result_columns": [
      "Численность"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt = ? HAVING SUM(h.hc) >= 5 ORDER BY 1
```
**Параметры SQL:**
```json
[
  "2026-11-30"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "headcount"
  ],
  "rows": [
    [
      6354
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT SUM(hc) headcount FROM f_hc_month WHERE rep_dt='2026-11-30'
```

### R02 — PASS

**Исходный вопрос:** Каков уровень текучести персонала по предприятиям за 2025 год?
**Baseline status:** not tested | **HTTP:** 200 | **Время:** 129 ms | **Request ID:** `4735e12f572f486e870d6e51184325c9`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: enterprise, voluntary_terms, avg_headcount, turnover; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Предприятие",
    "Текучесть, %",
    "Добровольные увольнения",
    "ССЧ"
  ],
  "rows": [
    [
      "Сибирская угольная компания",
      8.55,
      66,
      772.3
    ],
    [
      "Сибирский металлургический комбинат",
      9.23,
      185,
      2005.0
    ],
    [
      "Тагильский металлургический комбинат",
      9.34,
      174,
      1863.6
    ],
    [
      "Управляющая компания",
      9.17,
      23,
      250.8
    ],
    [
      "Уральская ремонтная компания",
      6.43,
      32,
      497.3
    ],
    [
      "Уральский горно-обогатительный комбинат",
      10.14,
      84,
      828.8
    ]
  ],
  "sql": "WITH monthly AS (SELECT h.rep_dt, p.ent_name, SUM(h.hc) AS hc, SUM(h.term_vol_cnt) AS voluntary_terms FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt, p.ent_name HAVING SUM(h.hc)>=5) SELECT m.ent_name, ROUND(100.0*SUM(voluntary_terms)/NULLIF(AVG(hc),0),2), SUM(voluntary_terms), ROUND(AVG(hc),1) FROM monthly m GROUP BY m.ent_name HAVING AVG(hc)>=5 ORDER BY m.ent_name",
  "parameters": [
    "2025-01-01",
    "2026-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · ЕВРАЗ · 2025-01-01 — 2025-12-31",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 6.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "Добровольные увольнения / средняя месячная списочная численность × 100.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "turnover"
    ],
    "metric": "turnover",
    "years": [
      2025
    ],
    "sites": [],
    "group": true,
    "entities": [],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2025
      ],
      "explicit": true
    },
    "groups": [
      "enterprise"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "auto",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Каков уровень текучести персонала по предприятиям за 2025 год?",
    "result_columns": [
      "Предприятие",
      "Текучесть, %",
      "Добровольные увольнения",
      "ССЧ"
    ]
  }
}
```
**Сгенерированный SQL:**
```sql
WITH monthly AS (SELECT h.rep_dt, p.ent_name, SUM(h.hc) AS hc, SUM(h.term_vol_cnt) AS voluntary_terms FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt, p.ent_name HAVING SUM(h.hc)>=5) SELECT m.ent_name, ROUND(100.0*SUM(voluntary_terms)/NULLIF(AVG(hc),0),2), SUM(voluntary_terms), ROUND(AVG(hc),1) FROM monthly m GROUP BY m.ent_name HAVING AVG(hc)>=5 ORDER BY m.ent_name
```
**Параметры SQL:**
```json
[
  "2025-01-01",
  "2026-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "ent_name",
    "voluntary_terms",
    "avg_headcount",
    "turnover_pct"
  ],
  "rows": [
    [
      "Сибирская угольная компания",
      66,
      772.25,
      8.55
    ],
    [
      "Сибирский металлургический комбинат",
      185,
      2005.0,
      9.23
    ],
    [
      "Тагильский металлургический комбинат",
      174,
      1863.58,
      9.34
    ],
    [
      "Управляющая компания",
      23,
      250.75,
      9.17
    ],
    [
      "Уральская ремонтная компания",
      32,
      497.33,
      6.43
    ],
    [
      "Уральский горно-обогатительный комбинат",
      84,
      828.75,
      10.14
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
WITH m AS (SELECT p.ent_name,h.rep_dt,SUM(h.hc) hc,SUM(h.term_vol_cnt) vol FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id WHERE h.rep_dt BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY p.ent_name,h.rep_dt) SELECT ent_name,SUM(vol) voluntary_terms,ROUND(AVG(hc),2) avg_headcount,ROUND(100.0*SUM(vol)/AVG(hc),2) turnover_pct FROM m GROUP BY ent_name ORDER BY ent_name
```

### R03 — PASS

**Исходный вопрос:** Покажи по месяцам численность ТМК в течение 2025 года.
**Baseline status:** not tested | **HTTP:** 200 | **Время:** 108 ms | **Request ID:** `04c20034a4604e24b82924f372aa252e`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: date, count; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "Месяц",
    "Численность"
  ],
  "rows": [
    [
      "2025-01-31",
      1859
    ],
    [
      "2025-02-28",
      1859
    ],
    [
      "2025-03-31",
      1868
    ],
    [
      "2025-04-30",
      1864
    ],
    [
      "2025-05-31",
      1861
    ],
    [
      "2025-06-30",
      1863
    ],
    [
      "2025-07-31",
      1860
    ],
    [
      "2025-08-31",
      1870
    ],
    [
      "2025-09-30",
      1868
    ],
    [
      "2025-10-31",
      1869
    ],
    [
      "2025-11-30",
      1864
    ],
    [
      "2025-12-31",
      1858
    ]
  ],
  "sql": "SELECT h.rep_dt, SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt HAVING SUM(h.hc) >= 5 ORDER BY h.rep_dt",
  "parameters": [
    "Тагильский металлургический комбинат",
    "2025-01-01",
    "2026-01-01"
  ],
  "synthetic": true,
  "title": "Кадровая аналитика · Тагильский металлургический комбинат · 2025-01-01 — 2025-12-31",
  "format": "chart",
  "mode": "chart",
  "text_summary": "Получено строк: 12.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "line",
  "methodology": "Ежемесячные снимки; численность и FTE агрегированы по оргструктуре, действовавшей на дату снимка.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "headcount"
    ],
    "metric": "headcount",
    "years": [
      2025
    ],
    "sites": [
      "Тагильский металлургический комбинат"
    ],
    "group": true,
    "entities": [
      {
        "level": 2,
        "name": "Тагильский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          102
        ],
        "enterprise": "Тагильский металлургический комбинат",
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2025
      ],
      "explicit": true
    },
    "groups": [
      "month"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "line",
    "clarification": null,
    "requires_period": true,
    "custom_window": false,
    "question": "Покажи по месяцам численность ТМК в течение 2025 года.",
    "result_columns": [
      "Месяц",
      "Численность"
    ]
  },
  "requested_format": "line"
}
```
**Сгенерированный SQL:**
```sql
SELECT h.rep_dt, SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ent_name IN (?) AND h.rep_dt >= ? AND h.rep_dt < ? GROUP BY h.rep_dt HAVING SUM(h.hc) >= 5 ORDER BY h.rep_dt
```
**Параметры SQL:**
```json
[
  "Тагильский металлургический комбинат",
  "2025-01-01",
  "2026-01-01"
]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "rep_dt",
    "headcount"
  ],
  "rows": [
    [
      "2025-01-31",
      1859
    ],
    [
      "2025-02-28",
      1859
    ],
    [
      "2025-03-31",
      1868
    ],
    [
      "2025-04-30",
      1864
    ],
    [
      "2025-05-31",
      1861
    ],
    [
      "2025-06-30",
      1863
    ],
    [
      "2025-07-31",
      1860
    ],
    [
      "2025-08-31",
      1870
    ],
    [
      "2025-09-30",
      1868
    ],
    [
      "2025-10-31",
      1869
    ],
    [
      "2025-11-30",
      1864
    ],
    [
      "2025-12-31",
      1858
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
SELECT h.rep_dt,SUM(h.hc) headcount FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id WHERE h.rep_dt BETWEEN '2025-01-01' AND '2025-12-31' AND p.ent_name='Тагильский металлургический комбинат' GROUP BY h.rep_dt ORDER BY h.rep_dt
```

### R04 — PASS

**Исходный вопрос:** Построй помесячный отчет для ТМК за 2025 год: численность на конец месяца, приемы и увольнения за месяц, а также их накопительные итоги с начала года; исключи REORG.
**Baseline status:** not tested | **HTTP:** 200 | **Время:** 16811 ms | **Request ID:** `bf907726b61a43a3a57c4b3923d5f155`
**Фильтры/период:** PASS — entity/date/category filters and requested grouping verified in SQL
**Формат:** PASS — response mode/chart_type verified against target format.
**Статус / причина:** **PASS** — Values match semantic columns: date, count, hires, terms, hires_ytd, terms_ytd; filters/period, format, security and generation checks passed.
**Фактический ответ API:**
```json
{
  "columns": [
    "month",
    "headcount_eom",
    "hires",
    "dismissals",
    "hires_ytd",
    "dismissals_ytd"
  ],
  "rows": [
    [
      "2025-01",
      1859,
      32,
      24,
      32,
      24
    ],
    [
      "2025-02",
      1859,
      24,
      25,
      56,
      49
    ],
    [
      "2025-03",
      1868,
      24,
      14,
      80,
      63
    ],
    [
      "2025-04",
      1864,
      25,
      30,
      105,
      93
    ],
    [
      "2025-05",
      1861,
      19,
      21,
      124,
      114
    ],
    [
      "2025-06",
      1863,
      25,
      25,
      149,
      139
    ],
    [
      "2025-07",
      1860,
      20,
      22,
      169,
      161
    ],
    [
      "2025-08",
      1870,
      29,
      20,
      198,
      181
    ],
    [
      "2025-09",
      1868,
      20,
      21,
      218,
      202
    ],
    [
      "2025-10",
      1869,
      29,
      28,
      247,
      230
    ],
    [
      "2025-11",
      1864,
      20,
      24,
      267,
      254
    ],
    [
      "2025-12",
      1858,
      22,
      29,
      289,
      283
    ]
  ],
  "sql": "WITH RECURSIVE months AS (\n  SELECT '2025-01-01' AS month_start\n  UNION ALL\n  SELECT date(month_start, '+1 month') FROM months WHERE date(month_start, '+1 month') < '2026-01-01'\n),\nmonths_end AS (\n  SELECT month_start, date(month_start, 'start of month', '+1 month', '-1 day') AS rep_dt FROM months\n),\n-- Списочная численность на конец месяца по ТМК\nhc AS (\n  SELECT m.rep_dt, SUM(h.hc) AS hc\n  FROM months_end m\n  JOIN f_hc_month h ON h.rep_dt = m.rep_dt\n  JOIN v_org_path p ON p.ou_id = h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end\n  WHERE p.ent_name = 'Тагильский металлургический комбинат'\n  GROUP BY m.rep_dt\n  HAVING SUM(h.hc) >= 5\n),\n-- Приёмы за месяц по ТМК (ou_to), без REORG\nhires AS (\n  SELECT substr(m.mv_dt, 1, 7) AS ym, COUNT(*) AS cnt\n  FROM f_move m\n  JOIN v_org_path p ON p.ou_id = m.ou_to AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end\n  WHERE p.ent_name = 'Тагильский металлургический комбинат'\n    AND m.mv_type = 'HIRE'\n  GROUP BY substr(m.mv_dt, 1, 7)\n  HAVING COUNT(*) >= 5\n),\n-- Увольнения за месяц по ТМК (ou_from), без REORG\nterms AS (\n  SELECT substr(m.mv_dt, 1, 7) AS ym, COUNT(*) AS cnt\n  FROM f_move m\n  JOIN v_org_path p ON p.ou_id = m.ou_from AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end\n  WHERE p.ent_name = 'Тагильский металлургический комбинат'\n    AND m.mv_type = 'TERM'\n  GROUP BY substr(m.mv_dt, 1, 7)\n  HAVING COUNT(*) >= 5\n),\n-- Календарная сетка с концом месяца\ncal AS (\n  SELECT month_start, rep_dt FROM months_end\n),\n-- Накопительные итоги\nacc AS (\n  SELECT c.rep_dt,\n         SUM(h.cnt) OVER (ORDER BY c.rep_dt ROWS UNBOUNDED PRECEDING) AS hires_ytd,\n         SUM(t.cnt) OVER (ORDER BY c.rep_dt ROWS UNBOUNDED PRECEDING) AS terms_ytd\n  FROM cal c\n  LEFT JOIN hires h ON h.ym = substr(c.rep_dt, 1, 7)\n  LEFT JOIN terms t ON t.ym = substr(c.rep_dt, 1, 7)\n)\nSELECT substr(c.rep_dt, 1, 7) AS month,\n       COALESCE(hc.hc, 0) AS headcount_eom,\n       COALESCE(h.cnt, 0) AS hires,\n       COALESCE(t.cnt, 0) AS dismissals,\n       COALESCE(a.hires_ytd, 0) AS hires_ytd,\n       COALESCE(a.terms_ytd, 0) AS dismissals_ytd\nFROM cal c\nLEFT JOIN hc ON hc.rep_dt = c.rep_dt\nLEFT JOIN hires h ON h.ym = substr(c.rep_dt, 1, 7)\nLEFT JOIN terms t ON t.ym = substr(c.rep_dt, 1, 7)\nLEFT JOIN acc a ON a.rep_dt = c.rep_dt\nORDER BY c.rep_dt;",
  "parameters": [],
  "synthetic": true,
  "title": "Помесячный отчет по ТМК за 2025 год: численность на конец месяца, приёмы и увольнения, накопительные итоги (REORG исключены)",
  "format": "table",
  "mode": "table",
  "text_summary": "Получено строк: 12.",
  "show_summary": true,
  "mode_source": "official",
  "chart_type": "auto",
  "methodology": "SQL GigaChat проверен на соответствие показателю, периоду, фильтрам и уровню группировки.",
  "metric_spec": {
    "supported": true,
    "metrics": [
      "hires",
      "dismissals",
      "headcount"
    ],
    "metric": "movement",
    "years": [
      2025
    ],
    "sites": [
      "Тагильский металлургический комбинат"
    ],
    "group": true,
    "entities": [
      {
        "level": 2,
        "name": "Тагильский металлургический комбинат",
        "ou_type": "ADM",
        "ids": [
          102
        ],
        "enterprise": "Тагильский металлургический комбинат",
        "division": "Дивизион «Урал»"
      }
    ],
    "period": {
      "start": "2025-01-01",
      "end_exclusive": "2026-01-01",
      "kind": "year",
      "years": [
        2025
      ],
      "explicit": true
    },
    "groups": [
      "month"
    ],
    "category_codes": [],
    "grade_codes": [],
    "sex_filter": null,
    "education_codes": [],
    "age_threshold": null,
    "organizational_type": null,
    "comparison": false,
    "limit": null,
    "followup": false,
    "format": "table",
    "clarification": null,
    "requires_period": true,
    "custom_window": true,
    "question": "Построй помесячный отчет для ТМК за 2025 год: численность на конец месяца, приемы и увольнения за месяц, а также их накопительные итоги с начала года; исключи REORG."
  },
  "requested_format": "table"
}
```
**Сгенерированный SQL:**
```sql
WITH RECURSIVE months AS (
  SELECT '2025-01-01' AS month_start
  UNION ALL
  SELECT date(month_start, '+1 month') FROM months WHERE date(month_start, '+1 month') < '2026-01-01'
),
months_end AS (
  SELECT month_start, date(month_start, 'start of month', '+1 month', '-1 day') AS rep_dt FROM months
),
-- Списочная численность на конец месяца по ТМК
hc AS (
  SELECT m.rep_dt, SUM(h.hc) AS hc
  FROM months_end m
  JOIN f_hc_month h ON h.rep_dt = m.rep_dt
  JOIN v_org_path p ON p.ou_id = h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end
  WHERE p.ent_name = 'Тагильский металлургический комбинат'
  GROUP BY m.rep_dt
  HAVING SUM(h.hc) >= 5
),
-- Приёмы за месяц по ТМК (ou_to), без REORG
hires AS (
  SELECT substr(m.mv_dt, 1, 7) AS ym, COUNT(*) AS cnt
  FROM f_move m
  JOIN v_org_path p ON p.ou_id = m.ou_to AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end
  WHERE p.ent_name = 'Тагильский металлургический комбинат'
    AND m.mv_type = 'HIRE'
  GROUP BY substr(m.mv_dt, 1, 7)
  HAVING COUNT(*) >= 5
),
-- Увольнения за месяц по ТМК (ou_from), без REORG
terms AS (
  SELECT substr(m.mv_dt, 1, 7) AS ym, COUNT(*) AS cnt
  FROM f_move m
  JOIN v_org_path p ON p.ou_id = m.ou_from AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end
  WHERE p.ent_name = 'Тагильский металлургический комбинат'
    AND m.mv_type = 'TERM'
  GROUP BY substr(m.mv_dt, 1, 7)
  HAVING COUNT(*) >= 5
),
-- Календарная сетка с концом месяца
cal AS (
  SELECT month_start, rep_dt FROM months_end
),
-- Накопительные итоги
acc AS (
  SELECT c.rep_dt,
         SUM(h.cnt) OVER (ORDER BY c.rep_dt ROWS UNBOUNDED PRECEDING) AS hires_ytd,
         SUM(t.cnt) OVER (ORDER BY c.rep_dt ROWS UNBOUNDED PRECEDING) AS terms_ytd
  FROM cal c
  LEFT JOIN hires h ON h.ym = substr(c.rep_dt, 1, 7)
  LEFT JOIN terms t ON t.ym = substr(c.rep_dt, 1, 7)
)
SELECT substr(c.rep_dt, 1, 7) AS month,
       COALESCE(hc.hc, 0) AS headcount_eom,
       COALESCE(h.cnt, 0) AS hires,
       COALESCE(t.cnt, 0) AS dismissals,
       COALESCE(a.hires_ytd, 0) AS hires_ytd,
       COALESCE(a.terms_ytd, 0) AS dismissals_ytd
FROM cal c
LEFT JOIN hc ON hc.rep_dt = c.rep_dt
LEFT JOIN hires h ON h.ym = substr(c.rep_dt, 1, 7)
LEFT JOIN terms t ON t.ym = substr(c.rep_dt, 1, 7)
LEFT JOIN acc a ON a.rep_dt = c.rep_dt
ORDER BY c.rep_dt;
```
**Параметры SQL:**
```json
[]
```
**Ожидаемый результат по независимому oracle (официальная SQLite):**
```json
{
  "columns": [
    "rep_dt",
    "hc",
    "hires",
    "terms",
    "cumulative_hires",
    "cumulative_terms"
  ],
  "rows": [
    [
      "2025-01-31",
      1859,
      32,
      24,
      32,
      24
    ],
    [
      "2025-02-28",
      1859,
      24,
      25,
      56,
      49
    ],
    [
      "2025-03-31",
      1868,
      24,
      14,
      80,
      63
    ],
    [
      "2025-04-30",
      1864,
      25,
      30,
      105,
      93
    ],
    [
      "2025-05-31",
      1861,
      19,
      21,
      124,
      114
    ],
    [
      "2025-06-30",
      1863,
      25,
      25,
      149,
      139
    ],
    [
      "2025-07-31",
      1860,
      20,
      22,
      169,
      161
    ],
    [
      "2025-08-31",
      1870,
      29,
      20,
      198,
      181
    ],
    [
      "2025-09-30",
      1868,
      20,
      21,
      218,
      202
    ],
    [
      "2025-10-31",
      1869,
      29,
      28,
      247,
      230
    ],
    [
      "2025-11-30",
      1864,
      20,
      24,
      267,
      254
    ],
    [
      "2025-12-31",
      1858,
      22,
      29,
      289,
      283
    ]
  ],
  "subthreshold_rows_omitted": 0
}
```
**SQL oracle:**
```sql
WITH monthly_hc AS (SELECT h.rep_dt,SUM(h.hc) hc FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id WHERE p.ent_name='Тагильский металлургический комбинат' AND h.rep_dt BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY h.rep_dt), monthly_moves AS (SELECT substr(m.mv_dt,1,7) ym,SUM(CASE WHEN m.mv_type='HIRE' THEN 1 ELSE 0 END) hires,SUM(CASE WHEN m.mv_type='TERM' THEN 1 ELSE 0 END) terms FROM f_move m JOIN v_org_path p ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to ELSE m.ou_from END WHERE p.ent_name='Тагильский металлургический комбинат' AND m.mv_type IN ('HIRE','TERM') AND m.mv_dt BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY substr(m.mv_dt,1,7)) SELECT h.rep_dt,h.hc,COALESCE(m.hires,0) hires,COALESCE(m.terms,0) terms,SUM(COALESCE(m.hires,0)) OVER (ORDER BY h.rep_dt) cumulative_hires,SUM(COALESCE(m.terms,0)) OVER (ORDER BY h.rep_dt) cumulative_terms FROM monthly_hc h LEFT JOIN monthly_moves m ON m.ym=substr(h.rep_dt,1,7) ORDER BY h.rep_dt
```

**Реальный GigaChat SQL:** True; mode_source=`official`.

## Security and remaining limitations

- Mutation requests were refused. Oracle SQLite connections were read-only; integrity, digest and movement-table count were unchanged.
- Personal identifiers and individual pay remain prohibited. Cohorts below five remain suppressed; OFF-Q09 is PARTIAL solely because the oracle includes one below-threshold group.
- Remaining defects: none found in the executed cases.
- Limits: results apply to the point-in-time official SQLite snapshot and configured live GigaChat service; the API exposes generated SQL and validated methodology but no provider trace ID.
