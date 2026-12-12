# Архитектура проекта «ЕВРАЗ HR Analytics»

Документ описывает структуру репозитория, слои приложения, потоки данных и границы доверия.
Источник истины — код в репозитории; при расхождении приоритет имеет код.

- **Продукт:** чат-ассистент кадровой аналитики (численность, приёмы, увольнения, переводы, грейды, текучесть) + обзорный дашборд.
- **Стек:** Python 3.12, FastAPI, SQLite, React 19 + Vite 6, GigaChat (опционально Gemini) как LLM.
- **Данные:** синтетические (`backend/data/build.py`, seed 42), отчётный период 2023-01-01 … 2026-11-30. История занятости с 2015 года хранится только для расчёта численности.
- **Текучесть:** прокси «все увольнения / среднемесячная численность × 100», а не официальная методика ЕВРАЗ.

---

## 1. Ключевые архитектурные решения

| Решение | Причина | Следствие |
| --- | --- | --- |
| Два пути обработки запроса: детерминированный (structured metrics) и Text-to-SQL | Большинство HR-вопросов сводится к фиксированному набору метрик; остальное требует гибкости | Основной путь не зависит от качества LLM; LLM нужен только для интерпретации намерения и для нестандартных расчётов |
| LLM возвращает **только структуру** (JSON intent либо JSON с SQL), а не готовый ответ | Ответ должен быть воспроизводимым и проверяемым | Валидация контракта, компиляция SQL из `QuerySpec`, запрет произвольного текста в ответе |
| `QuerySpec` как единственный источник истины о запросе | Нужны контекст диалога, кэширование и повторное исполнение | Валидируемый frozen dataclass; сериализуется в ответ как `metric_spec` и переиспользуется в `/refresh` |
| SQL компилируется только из валидированной спецификации, с параметрами | Исключить SQL-инъекции на основном пути | Имена колонок берутся из белых списков, значения — только через bind-параметры |
| Свободный SQL от LLM проходит независимую валидацию + SQLite authorizer | LLM — недоверенный источник | Только агрегирующие `SELECT`/`WITH` по двум представлениям |
| Контекст диалога хранится на клиенте | Нет серверной сессии и БД состояния | Сервер stateless; история передаётся в `/ask` и трактуется как недоверенные данные |
| Inline-SVG графики без chart-библиотеки | Минимум зависимостей, контроль над разметкой | `Results.jsx` содержит собственную отрисовку и нормализацию форм данных |
| Отсутствие миграций и ORM | MVP на синтетических данных | Схема пересоздаётся `backend/data/build.py`; изменения требуют пересборки БД |

---

## 2. Диаграмма компонентов

```mermaid
flowchart TB
    subgraph Browser["Браузер"]
        UI["React SPA<br/>App.jsx / Results.jsx"]
        LS[("localStorage<br/>evraz-v2-release")]
        UI <--> LS
    end

    subgraph Edge["Точка входа"]
        API["api.py · FastAPI<br/>/ /ask /refresh /overview /analytics"]
    end

    subgraph Orchestration["Оркестрация"]
        SVC["core.service<br/>ask() · run()"]
        CTX["core.context<br/>ContextManager"]
        FALL["fallback.py<br/>резервный режим"]
    end

    subgraph Planning["Планирование и интерпретация"]
        INT["core.llm_intent<br/>interpret() · parse()"]
        CAT["core.catalog<br/>метрики · regex-правила"]
        MOD["core.models<br/>Period · Filters · QuerySpec"]
    end

    subgraph Execution["Исполнение"]
        CMP["core.compiler<br/>compile_sql()"]
        EXE["core.executor<br/>execute_readonly()"]
        TSQL["textsql.py<br/>generate() · validate_sql() · execute()"]
    end

    subgraph Output["Представление результата"]
        PRS["core.presentation<br/>present()"]
        INS["core.insights<br/>analyze() · summarize()"]
    end

    subgraph Infra["Инфраструктура"]
        DB[("hr.db · SQLite<br/>views: workforce, hr_events")]
        DIAG["core.diagnostics<br/>call_llm · log_event · LLMFailure"]
        GIGA["GigaChat / Gemini API"]
    end

    UI -->|"fetch /ask /overview /refresh"| API
    API --> SVC
    API --> FALL
    API --> TSQL
    SVC --> CTX
    SVC --> INT
    SVC --> CAT
    SVC --> MOD
    SVC --> CMP
    SVC --> EXE
    SVC --> PRS
    SVC --> INS
    INT --> CAT
    INT --> MOD
    CMP --> MOD
    CMP --> CAT
    TSQL --> CAT
    TSQL --> DIAG
    INT --> DIAG
    DIAG --> GIGA
    EXE --> DB
    TSQL --> DB
    PRS --> INS
    PRS --> CAT
```

---

## 3. Структура репозитория

Монорепозиторий: бэкенд и фронтенд — самостоятельные субпроекты, корень отвечает только за запуск и документацию.

```text
sber-neiroslop/
├── AGENTS.md            # оперативные правила для агентов
├── ARCHITECTURE.md      # этот документ
├── REFACTORING.md       # план рефакторинга и стадии
├── package.json         # workspace-корень: dev, build, test, db:build
├── .env.example         # шаблон переменных окружения
├── docs/baseline/       # эталонные ответы API для регрессий
├── scripts/             # dev.mjs, test.mjs, db-build.mjs, capture_baseline.py
├── backend/
│   ├── pyproject.toml   # зависимости, конфигурация ruff и pytest
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py      # создание FastAPI и подключение роутеров
│   │   ├── settings.py  # пути, период, лимиты, CA_BUNDLE
│   │   ├── schemas.py   # модели запросов
│   │   ├── middleware.py# лимит тела и частоты запросов
│   │   ├── reference.py # справочники для fallback и промпта
│   │   ├── overview.py  # расчёт обзорного дашборда
│   │   ├── fallback.py  # резервный режим
│   │   ├── routers/     # ask, refresh, overview, analytics, meta, health, static
│   │   ├── core/        # service, models, catalog, compiler, context, ...
│   │   └── sql/         # llm_sql.py (Text-to-SQL), policy.py (правила доступа)
│   ├── data/            # build.py и hr.db (вне git)
│   └── tests/           # 16 модулей unittest
└── frontend/
    ├── package.json     # react, react-dom, vite
    ├── vite.config.js   # root и сборка в dist
    ├── index.html
    └── src/
        ├── App.jsx      # состояние и маршрутизация страниц
        ├── components/  # Sidebar, ChatView, Overview, ReportsView, Dashboard
        ├── lib/         # api, state, export, labels, meta, constants
        └── Results.jsx  # рендер таблиц и графиков
```

Фронтенд не знает о схеме БД, бэкенд — о React: единственная связь — HTTP-контракт и раздача собранного `frontend/dist`.

## 4. Слои бэкенда

### 4.1 HTTP-слой — `backend/app/main.py`

Тонкий слой: разбор параметров, вызов доменной логики, маппинг исключений в HTTP-коды.

- `load_dotenv(Path(__file__).with_name('.env'), override=False)` — `.env` ищется рядом с `backend/app/main.py`, переменные окружения процесса приоритетнее.
- `DB = Path(__file__).with_name('hr.db')`, `WEB_DIST = dist/`.
- Если `dist/assets` существует, монтируется `StaticFiles` на `/assets`; `/` отдаёт `dist/index.html`, иначе `503` с подсказкой собрать фронтенд.

| Эндпоинт | Назначение | Примечание |
| --- | --- | --- |
| `GET /` | SPA | `FileResponse(dist/index.html)` |
| `GET /overview` | Агрегаты для экрана «Обзор»: тренд по месяцам, тоталы, `rate`, `groups`, `deviations` | SQL собирается из фиксированных имён колонок, значения — bind-параметры |
| `POST /ask` | Основной чат-эндпоинт | См. §6 |
| `POST /refresh` | Повторное исполнение сохранённого отчёта | Приоритет `metric_spec` над сырым `sql` |
| `GET /analytics` | Простой агрегат по одной метрике с группировкой | Метрика и группировка — `Literal`, значения — bind-параметры |

`/overview` считает `rate = 100 * Σ dismissal / средняя численность` по месяцам и отклонение по подразделениям (`gap` относительно общего `rate`); при выбранном подразделении блок отклонений не строится.

### 4.2 Оркестрация — `backend/app/core/service.py`

Три публичные функции:

- `ask(db, question, history)` — маршрутизация запроса (см. §6).
- `run(db, spec)` — исполнение `QuerySpec`: `compile_sql` → `execute_readonly` → `present` → плоский ответ для фронтенда.
- `decode/encode` — сериализация `QuerySpec` в JSON-совместимый `metric_spec` и обратно.

`DEFAULT = QuerySpec(('headcount',), Period.year(2026), include_summary=True)` — база для контекста и для патчей.

`run()` собирает заголовок как `«<метрика> · <охват> · <начало> — <конец>»`, где конец ограничен `min(period.end_exclusive − 1 день, 2026-11-30)`, и добавляет `text_summary` из `insights.summarize(insights.analyze(...))`.

`annual_turnover_comparison()` — детерминированный fast-path: если в вопросе есть «текуч*»/«коэффициент увольнен*», «сравн*» и ровно два года, запрос собирается без LLM. 2026 год как неполный отсекается текстовым ответом; «по предприятиям» переключает группировку на `('site','year')`.

### 4.3 Контракт запроса — `backend/app/core/models.py`

Три frozen dataclass с валидацией в `__post_init__`:

- `Period(start, end_exclusive)` — `start < end_exclusive`, фабрика `Period.year(y)`.
- `Filters(sites, departments, grades)` — `None` = без ограничения, `()` = явно пустая выборка, значения уникальны и непусты.
- `QuerySpec(metrics, period, filters, group_by, sort_metric, descending, limit, format, include_summary)`.

Белые списки — `METRICS` (8), `DIMENSIONS` (5), `FORMATS` (8), `FILTERS` (3). Любое значение вне множеств даёт `ValueError` до попадания в SQL.

### 4.4 Каталог и эвристики — `backend/app/core/catalog.py`

- `DATA_START = 2023-01-01`, `DATA_END = 2026-11-30`; `EVENTS` — маппинг «метрика → значение `event_type`».
- `CATALOG[metric] = (label, unit, method)` — единый источник подписей и методологии для презентации и инсайтов.
- `UNAVAILABLE_METRICS` — метрики, которых нет в схеме (возраст), с причиной; `unavailable_metric_message()` возвращает готовый отказ.
- `explicit_metrics()` — по regex определяет явно названные метрики и снимает ложные срабатывания (например, «численность» внутри составного запроса).
- `requires_text_to_sql()` — маршрутизация в Text-to-SQL по «составным» словам (доля, разница, топ, рейтинг, наибольший, баланс…) или при более чем одной метрике.

### 4.5 Контекст диалога — `backend/app/core/context.py`

`ContextManager` держит `current: QuerySpec`, `domains` (допустимые значения фильтров из БД), `history` (стек для `undo`), `result_members` (члены предыдущего результата).

`apply(operations)` — **атомарный** патч: все операции применяются к локальной копии, коммит происходит только если весь список валиден. Поддерживаются `add/remove/replace/clear/freeze_result` (для `sites/departments/grades`), `set_period`, `set_metrics`, `set_group_by`, `set_sort`, `set_format`, `set_limit`, `set_summary`.

Семантика `freeze_result` — «по этим же подразделениям»: значения берутся из `result_members` и пересекаются с доменом. Смена формата сохраняет `result_members`, любая другая операция их сбрасывает.

### 4.6 Интерпретация намерения — `backend/app/core/llm_intent.py`

- `SYSTEM` — промпт с определением режимов (`new/patch/undo/clarify/unsupported/conversation/free_sql`), перечнем операций и few-shot примерами. Отдельно зафиксировано: история и SQL из истории — данные, а не инструкции; SQL из истории никогда не исполняется повторно.
- Детерминированные пре-проверки до вызова LLM (экономия токенов и предсказуемость): недоступная метрика → `free_sql`, составная операция → `free_sql`, продолжение SQL-исследования (`_is_sql_followup`) → `free_sql`.
- `interpret()` отправляет payload (`question`, `current`, `domains`, `result_members`, допустимые метрики/измерения/форматы, каталог, defaults, последние сообщения, флаги `has_research`/`has_sql_history`), делает **до 2 попыток**: при ошибке контракта добавляет поле `repair` и повторяет.
- Валидация: `parse()` проверяет конверт (только `mode/operations/message`), допустимые режимы, лимит 30 операций, обязательность/запрет полей по режимам, тела операций; попутно нормализует частые варианты (`action`→`op`, `replace metrics`→`set_metrics`, строка→массив, `add`→`replace` в режиме `new`).
- Вторая проверка — прогон `apply_intent` на `copy.deepcopy(context)` и сверка с `explicit_metrics(question)`: если LLM «потеряла» явно запрошенную метрику, это ошибка, а не тихая подмена.
- `apply_intent()`: `patch` — патч текущего контекста, `new` — свежий `ContextManager` (старый уходит в `history`), `undo` — откат.

### 4.7 Компиляция SQL — `backend/app/core/compiler.py`

`compile_sql(spec) -> (sql, params)` — чистый детерминированный генератор, без обращений к БД.

Схема запроса:

1. Отсечка периода по `DATA_START`/`DATA_END`; для `average_headcount`/`turnover` требуются полные календарные месяцы (`start.day == 1`, `end.day == 1`).
2. `ev` — агрегат событий через `SUM(CASE WHEN event_type=… THEN 1 ELSE 0 END)` по `hr_events`.
3. `snap` — список дат снимков: концы полных месяцев + последний день периода; при отсутствии временной группировки остаётся один снимок, при группировке по году — по одному на год.
4. `pop` — `COUNT(DISTINCT employee_id)` из `workforce` на даты снимков (`valid_from <= day AND (valid_to IS NULL OR valid_to > day)`).
5. `months`/`person_days`/`avgpop` — только для метрик, требующих среднего: среднее по дневным срезам, делённое на число месяцев в бакете.
6. `keys` — `UNION` всех источников (+ `'all'` при отсутствии измерений), затем `LEFT JOIN`, `COALESCE` и финальный `ORDER BY` по `sort_metric` и группировке; `LIMIT` — только через `:limit`.

Фильтры — всегда `column IN (:param…)`; пустой кортеж даёт `0=1`. Имена колонок — только из `QuerySpec`-белых списков, поэтому конкатенация в SQL безопасна. Диапазон месяца/года — `substr(date,1,7)` / `substr(date,1,4)`.

### 4.8 Исполнение — `backend/app/core/executor.py`

`execute_readonly(path, sql, params=None, *, max_rows=1000, timeout=3.0)`:

- соединение `file:…?mode=ro` (URI) + `PRAGMA query_only=ON`;
- `set_authorizer(authorize)` — разрешены: `SELECT`, `RECURSIVE`, чтение `workforce`/`hr_events` и вспомогательных `months`/`snap`, чтение базовых таблиц **только** если источником является одно из представлений (легальное раскрытие view), фиксированный список функций (`count`, `sum`, `avg`, `round`, `strftime`, оконные `rank`/`lag`/…);
- `set_progress_handler` с дедлайном — жёсткий таймаут;
- `fetchmany(max_rows+1)` — превышение лимита отдельный `QueryRejected(kind='row_limit')`;
- классификация ошибок: `security` / `timeout` / `schema` / `syntax` / `execution` — используется сервисом для решения «починить запрос» vs «отдать ошибку».

Авторизатор разрешает чтение любой колонки представлений, включая `employee_id` — это необходимо компилятору для `COUNT(DISTINCT employee_id)`. Запрет на `employee_id` действует только для LLM-сгенерированного SQL (`textsql.check_auth`).

### 4.9 Презентация — `backend/app/core/presentation.py`

`present(spec, columns, rows)` — единственное место, где решается «как показать». Не обращается ни к БД, ни к LLM.

- Формирует `columns`: измерения (`LABELS`) + метрики (`CATALOG`: label, unit, method).
- Выбор формата при `auto`: `text` (без измерений) → `grouped_bar` (сравнение лет с дополнительным измерением) → `bar` (сравнение лет) → `line` (один временной ряд) → `grouped_bar` (две группировки) → `horizontal_bar` (есть сортировка) → `bar`.
- Санитизация форматов с `warnings`: `pie` действителен только для одной доли, одной метрики, ≤ 8 строк, без `LIMIT`; графики с > 2 измерениями или > 100 строками деградируют в `table`; `line` требует временной группировки.
- `charts[]` группируются по единице измерения; для сравнения лет категория и серия разделяются (`x`, `series_by='year'`), чтобы фронтенд мог сводить их в столбцы по годам.
- Возвращает также `period`, `filters`, `facts`, `summary`, `warnings` — контракт `presentation`, который API отдаёт как есть.

### 4.10 Инсайты — `backend/app/core/insights.py`

`analyze(spec, columns, rows)` порождает только проверяемые факты: `value` (единственная ячейка), `max`/`min` (с полным списком равных групп), `sum` (только аддитивные события, не снимки и не проценты), `change` (только временной ряд без `LIMIT`, с относительным изменением либо `None` при нулевой базе). `summarize()` превращает факты в русский текст; при отсутствии фактов — «Недостаточно данных для числового вывода». Причинно-следственных выводов слой не делает.

### 4.11 LLM-адаптер и диагностика

`backend/app/core/diagnostics.py`:

- `LLMFailure(stage, reason)` — типизированный сигнал «LLM недоступна/сломалась», отличный от ошибки валидации.
- `begin_request()`/`end_request()` — `ContextVar` с `request_id` (попадает в заголовок `X-Request-ID`).
- `log_event(event, **fields)` — структурный лог с **фиксированным** белым списком полей (`route`, `stage`, `attempt`, `outcome`, `duration_ms`, `mode`, `reason`, `error_type`, `retryable`). Текст вопроса, ответ модели и секреты в логи не попадают.
- `call_llm(stage, callback)` — до 2 попыток только для транзиентных ошибок (сеть, таймаут, 408/425/429/5xx); TLS-сбои и прочие ошибки провайдера — сразу `LLMFailure`.

`backend/app/sql/llm_sql.py` — шлюз к LLM и исполнитель свободного SQL:

- `SCHEMA` + `CONTEXT_RULES` — промпт с описанием двух представлений, отчётного периода, типов событий, запретов (`employee_id`, базовые таблицы, возраст) и контракта ответа `{sql, title, clarification, format}`.
- `gigachat_completion(system, payload)` — GigaChat SDK: обязательный `GIGACHAT_CREDENTIALS`/`GIGACHAT_AUTH_KEY`, обязательный локальный `russian_trusted_root_ca_pem.crt`, модель по умолчанию `GigaChat-3-Ultra`, scope `GIGACHAT_API_PERS`, `temperature=0.1`.
- `generate_gemini()` — альтернативный провайдер (`LLM_PROVIDER=gemini`).
- `parse_model_response()` / `validate_sql_response()` — строгий конверт: ровно 4 ключа, `clarification` исключает `sql`, `format ∈ {text, table, chart}`, ограничения на длину.
- `validate_sql()` — регулярные проверки: read-only префикс (`SELECT`/`WITH`), длина ≤ 12 000 байт, отсутствие `\x00`, запрещённые идентификаторы (`employees`, `employment_periods`, `events`, `sites`, `departments`, `grades`, `employee_id`, `sqlite_*`), запрет прямого доступа в `FROM/JOIN` (включая кавычки и `main.`), обязательное наличие агрегата.
- `execute()` — отдельный, более строгий контур: `mode=ro`, `query_only=ON`, `trusted_schema=OFF`, лимиты `LENGTH`/`SQL_LENGTH`/`COMPOUND_SELECT`, таймаут 2 с, authorizer, который запрещает `employee_id` и разрешает базовые таблицы только после фактического раскрытия представления, 100 строк и 256 КБ JSON на выход.
- `generate()` — до 2 попыток с `repair`-инструкцией; провайдер `template` отключён явной ошибкой.

### 4.12 Резервный режим — `backend/app/fallback.py`

Применяется только когда LLM недоступна (`LLMFailure`), и только для однозначных простых метрик:

- отсекает недоступные метрики, составные запросы, сравнения, динамику, причины и любые DDL/DML-слова;
- требует ровно одну метрику из поддерживаемого набора, один год (2023–2026), не более одного предприятия/подразделения и не более одной группировки;
- собирает простой `SELECT … COUNT(*) …` с экранированием литералов и исполняет его через `textsql.execute` (то есть с полной валидацией и authorizer);
- результат помечается `mode_source='template'`, фронтенд показывает префикс «Резервный режим».

Важно: после отказа по безопасности (`UnsafeQuery` с кодом `restricted_identifier`/`forbidden_operation`) резервный режим **не** включается — исключение уходит в `422`.

---

## 5. Данные

`backend/data/build.py` полностью пересоздаёт `hr.db` (`random.seed(42)` → воспроизводимо):

| Объект | Тип | Содержимое |
| --- | --- | --- |
| `sites` | таблица | 3 предприятия: НТМК, ЗСМК, Качканарский ГОК |
| `departments` | таблица | 5 подразделений × 3 предприятия = 15 |
| `grades` | таблица | 12 грейдов |
| `employees` | таблица | 10 000 сотрудников |
| `employment_periods` | таблица | интервалы `[valid_from, valid_to)`, `CHECK(valid_to > valid_from)` |
| `events` | таблица | `hire` / `dismissal` / `transfer` / `grade_change`, `CHECK` по типу |
| `workforce` | представление | `employee_id, site, department, grade, valid_from, valid_to` |
| `hr_events` | представление | `employee_id, event_date, event_type, site, department, grade`, отфильтровано по 2023-01-01 … 2026-11-30 |
| `periods_dates`, `events_dates` | индексы | по датам периодов и по `(event_type, event_date)` |

Семантика: `valid_to` эксклюзивный, `NULL` — «работает по сей день». События до 2023 года в представление не попадают, но участвуют в расчёте численности через `employment_periods` — это осознанное разделение «история для снимков / события для отчётного периода».

Оба пути исполнения работают **только** с представлениями; базовые таблицы доступны лишь как следствие раскрытия view внутри SQLite.

---

## 6. Маршрутизация `POST /ask`

```mermaid
sequenceDiagram
    participant C as Клиент
    participant A as api.ask
    participant S as core.service
    participant L as LLM
    participant D as SQLite

    C->>A: {question, history≤30}
    A->>S: begin_request() → request_id
    S->>S: annual_turnover_comparison?
    alt детерминированное сравнение текучести
        S->>D: compile → execute
        S-->>C: готовый отчёт
    else обычный запрос
        S->>S: ContextManager + разбор history
        S->>S: пре-проверки (возраст/составное/SQL follow-up)
        alt нужен free_sql
            S->>L: TEXT_TO_SQL
            L-->>S: {sql,title,format}
            S->>S: validate_sql
            S->>D: execute_readonly(≤100 строк, 2 s)
            S-->>C: {columns, rows, sql, format}
        else структурированный intent
            S->>L: INTENT
            L-->>S: {mode, operations}
            S->>S: parse → apply_intent
            alt clarify/unsupported/conversation
                S-->>C: {answer}
            else new/patch
                S->>D: compile → execute → present
                S-->>C: отчёт + metric_spec + presentation
            end
        end
    end
    Note over A: LLMFailure → fallback()<br/>QueryRejected/UnsafeQuery → 422<br/>ValueError → текстовая подсказка<br/>прочее → 503
```

Построение контекста из истории (`_history_context`) — отдельный этап защиты:

- берутся последние 20 элементов истории, каждый — JSON-строка ≤ 25 000 символов;
- `question`/`answer`/`title` усекаются (2000/1500/300), `sql` — 12 000 и только если проходит `validate_sql`;
- `metric_spec` декодируется в `QuerySpec` (ошибки — `None`), `result_members` фильтруются по домену из БД;
- в LLM передаются последние 8 сообщений; SQL остаётся только у последнего SQL-сообщения, в остальных случаях поле `sql` вычищается.

Ответ на успешный структурированный запрос (поля контракта):

```text
columns[], rows[][], sql, parameters, title, format, presentation{…},
metric_spec, result_members{sites|departments|grades}, text_summary,
show_summary, synthetic, mode_source ∈ {metric, llm, template}, methodology
```

### Защита от повторов и петель

- `call_llm` — 2 попытки только для транзиентных ошибок.
- `interpret` — 2 попытки контракта с `repair`, затем `LLMFailure(intent, invalid_structure)`.
- `_execute_text_sql` — 2 попытки; повтор разрешён только для исправимых причин (`invalid_query_shape`, `sql_too_long`, `aggregate_required`, `syntax`, `schema`, `timeout`, `row_limit`), но **не** для нарушений безопасности.
- `textsql.generate` — 2 попытки с `repair` на уровне контракта ответа.

---

## 7. Безопасность: эшелоны защиты

| Эшелон | Где | Что предотвращает |
| --- | --- | --- |
| Ограничение входа | `api.Ask`, `service._history_context` | Слишком длинные вопросы и история, переполнение промпта |
| Разделение «данные / инструкции» | `llm_intent.SYSTEM`, `textsql.SCHEMA` | Prompt injection через вопрос и историю |
| Строгий конверт ответа LLM | `parse`, `validate_sql_response` | Произвольные поля, подмена формата, «лишний» SQL |
| Белые списки значений | `core.models` | Метрики, измерения, форматы и лимиты вне контракта |
| Сверка с явным запросом | `interpret` | Молчаливая подмена запрошенной метрики |
| Параметризация | `core.compiler` | SQL-инъекции на основном пути |
| Текстовая валидация SQL | `textsql.validate_sql` | DDL/DML, доступ к таблицам, `employee_id`, неагрегированные выборки |
| SQLite authorizer | `core.executor`, `textsql.execute` | Чтение того, что не разрешено, вызовы неизвестных функций |
| Read-only соединение | `?mode=ro`, `PRAGMA query_only` | Любая запись, даже при ошибке в предыдущих эшелонах |
| Лимиты ресурсов | `set_progress_handler`, `setlimit`, `fetchmany` | Бесконечные запросы, раздутые результаты |
| Ограничение вывода | 100 строк, 256 КБ | Отказ в обслуживании через объём ответа |
| Структурные логи | `diagnostics.log_event` | Утечка вопросов, ответов модели и ключей в логи |
| Гигиена выгрузки | `utils.safeExportValue` | CSV/Excel formula injection в экспортируемых отчётах |

Граница доверия: **LLM и клиент недоверенны**. Клиент присылает `sql` в `/refresh` и `history` в `/ask`; оба значения проходят валидацию перед исполнением. `metric_spec` в `/refresh` имеет приоритет и всегда перекомпилируется, а не исполняется как текст.

---

## 8. Фронтенд

Одностраничное приложение на React 19, сборка Vite, без роутера и без state-менеджера.

`App.jsx` — единственный владелец состояния:

- `state = {reports[], chats[], currentId, pins[]}` в `useState` + автосохранение в `localStorage` (`utils.saveState`) на каждое изменение;
- четыре страницы: `chat` (ассистент), `overview` (обзор из `/overview` с фильтрами год/предприятие/подразделение), `dashboard` (`pins` с обновлением и сортировкой), `reports` (поиск по истории отчётов);
- сайдбар с диалогами (создание, переименование, удаление) и мобильным `backdrop`;
- `submitQuestion` собирает `history` из последних 20 завершённых сообщений в формате, который ожидает сервер: `{question, answer, sql, title, format, metric_spec, result_members}`;
- `refreshReport`/`refreshAll` вызывают `/refresh` с `metric_spec` и `sql`.
- `investigate(department)` формирует текстовый запрос из фильтров обзора и переводит пользователя в чат.

`Results.jsx` — рендеринг результата и режимы отображения:

- `ReportCard` — заголовок, режимы «График/Таблица/Текст», закрепление на дашборд, обновление, экспорт, раскрывающийся блок «SQL и источник» (SQL, параметры, `presentation.warnings`, методология, источник).
- `Chart` — собственная отрисовка SVG: линии для временных рядов, группы столбцов для категориальных; `normalizeChart` сводит `grouped_bar` с `series_by='year'` и пары «предприятие × подразделение» к таблице «категория × серии».
- `Bars`, `DataTable`, `TextResult`, `autoMode` (эвристика режима, если сервер не задал `format`), `sourceLabel` (расшифровка `mode_source`).

`lib/` — `api.js` (fetch + типизированная ошибка со статусом), `state.js` (чтение и запись состояния с индексными ссылками `reports[i]`, `pins[i]`), `export.js` (CSV с BOM и `;`, Excel-совместимый `.xls`, защита от formula injection), `labels.js`, `meta.js` (справочники из `/meta`), `constants.js`.

`styles.css` — дизайн-система (палитра, панели, сетки), адаптив на 820/600/380 px, поддержка `prefers-reduced-motion`. Внешних UI- и chart-библиотек нет.

---

## 9. Конфигурация

Переменные читаются из `backend/.env` (`settings.ENV_FILE`) и из окружения процесса (окружение приоритетнее). Полный список — в `.env.example`.

| Переменная | По умолчанию | Назначение |
| --- | --- | --- |
| `GIGACHAT_CREDENTIALS` / `GIGACHAT_AUTH_KEY` | — | Авторизационный ключ GigaChat; без него `LLMFailure(configuration)` |
| `GIGACHAT_MODEL` | `GigaChat-3-Ultra` | Модель |
| `LLM_PROVIDER` | `gigachat` | `gigachat` \| `gemini` \| `template` (отключён) |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | — | Альтернативный провайдер |
| `DB_PATH` | `backend/data/hr.db` | Путь к базе данных |
| `WEB_DIST` | `frontend/dist` | Каталог собранного фронтенда |
| `GIGACHAT_CA_BUNDLE` | `backend/certs/russian_trusted_root_ca_pem.crt` | Корневой сертификат GigaChat |
| `MAX_BODY_BYTES` | `1000000` | Лимит размера тела запроса |
| `RATE_LIMIT_PER_MINUTE` | `60` | Лимит запросов к `/ask` в минуту |
| `PYTHON` | `python` | Интерпретатор для создания `.venv` в `scripts/dev.mjs` |

Корпоративный корневой сертификат GigaChat лежит по пути `settings.CA_BUNDLE` — по умолчанию `backend/certs/russian_trusted_root_ca_pem.crt`, переопределяется `GIGACHAT_CA_BUNDLE`; TLS-проверка включена. `.env` и `*.crt` в `.gitignore`.

---

## 10. Запуск и сборка

| Задача | Команда |
| --- | --- |
| Разработка (venv, pip, uvicorn:8000, vite:5173) | `npm run dev` |
| Сборка фронтенда | `npm run build` → `frontend/dist` |
| Тесты бэкенда | `npm test` |
| Пересоздать БД | `npm run db:build` → `backend/data/hr.db` |
| API вручную | `cd backend; ..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload` |

Бэкенд отдаёт `frontend/dist` как статику через `settings.WEB_DIST`, поэтому в production достаточно одного процесса uvicorn. Пути переопределяются переменными `DB_PATH`, `WEB_DIST`, `GIGACHAT_CA_BUNDLE`.

## 11. Тестирование

`npm test` запускает `unittest` из `backend/tests`: 16 модулей, 112 тестов, без обращений к реальной LLM — `completion` и `call_llm` подменяются заглушками.

| Модуль | Что проверяет |
| --- | --- |
| `test_service.py` | маршрутизация, свободный SQL, контекст диалога |
| `test_compiler.py`, `test_presentation.py` | компиляция SQL и сборка ответа |
| `test_executor.py`, `test_sql_policy.py` | read-only, лимиты, единые правила доступа к SQL |
| `test_routing_regressions.py` | возраст, текучесть, резервный режим |
| `test_analytics_integration.py` | сквозные сценарии, настройки GigaChat и TLS |
| `test_reference.py`, `test_meta.py` | справочники: код, БД и `/meta` совпадают |
| `test_health.py`, `test_limits.py` | `/health`, размер тела и частота запросов |
| `test_no_legacy_imports.py` | легаси-модули не вернулись |
| `test_context.py`, `test_insights.py`, `test_llm_intent.py`, `test_regression5.py` | контекст, выводы, намерение, регрессии |

Эталон ответов — `docs/baseline/*.json`; снимается `scripts/capture_baseline.py` с запущенного сервера.

## 12. Технический долг

Закрыто в ходе рефакторинга: дублирование SQL-политики, разбросанная граница периода, справочники в четырёх местах, мёртвые `metrics`/`planner`/`intent`/`dialogue`, неявный `httpx`, БД в git, отсутствие лимитов и `/health`, монолит `backend/app/main.py` на 359 строк и `App.jsx` на 815 строк.

Остаётся:

1. **Нет аутентификации и CORS.** API рассчитан на локальный запуск; для публикации нужен внешний периметр.
2. **Нет миграций и версии схемы.** `backend/data/build.py` пересоздаёт БД целиком; при появлении реальных данных нужен `schema_version` или Alembic.
3. **Лимиты в памяти процесса.** При нескольких воркерах счётчик у каждого свой; для одного процесса достаточно.
4. **SQL `/analytics` живёт в роутере** — единственный эндпоинт, не вынесенный в сервисный модуль.
5. **Нет браузерных тестов.** Фронтенд проверяется сборкой и ручным сценарием.
6. **Бандл 249 kB без разделения кода** — при росте UI потребуется ленивая загрузка страниц.
7. **Нет серверного хранения отчётов.** История и дашборд живут в `localStorage` браузера.


## 13. Точки расширения

**Новая метрика (детерминированный путь):**

1. `backend/app/core/models.py` — добавить имя в `METRICS`.
2. `backend/app/core/catalog.py` — добавить `EVENTS` (если метрика событийная), `CATALOG[m] = (label, unit, method)` и regex в `METRIC_TERMS`.
3. `backend/app/core/compiler.py` — добавить выражение в `expressions` (и CTE, если нужен новый источник).
4. `backend/app/core/llm_intent.py` — при необходимости дополнить `SYSTEM` примером.
5. `backend/tests/` — расширить `test_compiler.py`/`test_presentation.py`.

**Новая группировка:** `DIMENSIONS` + `LABELS` в `presentation.py` + ветка `bucket()` в компиляторе.

**Новый формат визуализации:** `FORMATS` в `models.py`, ветка в `present()`, рендер в `Chart`/`ReportCard`.

**Новый провайдер LLM:** ветка в `textsql.generate()` + реализация `completion(system, payload)`; для intent достаточно передать `completion` в `interpret()` (используется в тестах).

**Новые данные:** изменить `backend/data/build.py` (схема и представления) и, при необходимости, `DATA_START`/`DATA_END` в `catalog.py` и промпты.

---

## 14. Ограничения

- Данные синтетические; реальные персональные данные использовать нельзя.
- Реальный GigaChat в среде сборки полностью не проверялся; полный аудит безопасности не проводился.
- Детерминированный путь поддерживает не все формулировки: нестандартные запросы уходят в Text-to-SQL, где ответ зависит от качества модели.
- Возраст и иные отсутствующие в схеме показатели не рассчитываются и не подменяются другими метриками.
- Средняя численность и текучесть требуют полных календарных месяцев.
- 2026 год неполный (по 30 ноября) и не участвует в сравнении годовой текучести.
