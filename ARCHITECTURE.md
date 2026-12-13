# Архитектура проекта «ЕВРАЗ HR Analytics»

Документ описывает структуру репозитория, слои приложения, потоки данных и границы доверия.
Источник истины — код в репозитории; при расхождении приоритет имеет код.

- **Продукт:** чат-ассистент кадровой аналитики (численность, приёмы, увольнения,
  переводы, грейды, текучесть, оклады, вакансии) + обзорный дашборд и база
  кандидатов.
- **Стек:** Python 3.12, FastAPI, SQLite, React 19 + Vite 6, GigaChat
  (опционально Gemini) как LLM.
- **Данные:** синтетические. Продакшн-аналитика идёт по официальному датасету
  кейса `backend/data/official/hr_synthetic.sqlite` (6 предприятий, история с
  января 2022 по 30.11.2026). Компактная БД представлений
  `backend/data/hr.db` (seed 42, отчётный период 2023-01-01 … 2026-11-30)
  осталась у старого структурированного пути и его тестов.
- **Текучесть:** прокси «добровольные увольнения / средняя численность × 100»,
  а не официальная методика ЕВРАЗ.

---

## 1. Ключевые архитектурные решения

| Решение | Причина | Следствие |
| --- | --- | --- |
| Официальный датасет кейса — источник продакшн-аналитики | Данные максимально приближены к брифу: 4 уровня оргструктуры с историей (SCD2), справочники, вакансии | Семантический слой описывает технические имена (`ou_id`, `hc`, `dt_beg`) поверх `v_org_path` и фактов |
| Проверенные параметризованные планы + Text-to-SQL как резерв гибкости | Большинство HR-вопросов детерминированы; нестандартные требуют свободы | Быстрые ответы не зависят от LLM; LLM нужна только для составных запросов |
| LLM возвращает **только структуру** (JSON-план или JSON с SQL) | Ответ должен быть воспроизводимым и проверяемым | Валидация конверта, сверка SQL с намерением, запрет произвольного текста в результате |
| `metric_spec` — сериализованное намерение для повторного пересчёта | Кнопка «Обновить» и дашборд должны пересчитывать показатель | `/refresh` приоритетно исполняет проверенный методический маршрут, а не текст SQL |
| Два слоя исполнения SQL, оба read-only | Не доверять ни модели, ни клиенту | Семантический исполнитель и старый `core.executor` имеют собственные authorizer и лимиты |
| Контекст диалога хранится на клиенте | Основной API без серверной сессии | `/ask` stateless: история приходит в теле и трактуется как недоверенные данные; диалоги хранит только версия `/prod` (SQLite) |
| Inline-SVG графики без chart-библиотеки | Минимум зависимостей, контроль над разметкой | `Results.jsx` содержит собственную отрисовку, включая круговую диаграмму |
| Справочники для UI приходят из БД (`/meta`) | Не допустить расхождения фронтенда и хранилища | Списки предприятий и подразделений не хардкодятся в React |
| Отсутствие миграций и ORM | Синтетические данные | Официальная БД поставляется готовой, `hr.db` пересоздаётся `backend/data/build.py` |

---

## 2. Диаграмма компонентов

```mermaid
flowchart TB
    subgraph Browser["Браузер"]
        UI["React SPA<br/>App.jsx / components / Results.jsx"]
        LS[("localStorage<br/>evraz-v2-release")]
        UI <--> LS
    end

    subgraph HTTP["HTTP-слой — backend/app"]
        MAIN["main.py<br/>create_app + RequestLimits"]
        R1["routers/ask · refresh"]
        R2["routers/overview · analytics · meta · health · static"]
        R3["routers/candidates"]
        R4["routers/prod"]
    end

    subgraph Agent["Агент — app.agent"]
        RUN["runtime.ask"]
        PRM["prompts · guard · history"]
        LLM["llm.gigachat_completion"]
        INT["tools.intent.parse_intent"]
        PLN["tools.planner.create_plan · validate_model_sql"]
        VER["tools.verified.run — проверенные методики"]
        RES["fallback.fallback_official"]
    end

    subgraph Semantic["Доступ к данным — app.semantic"]
        EXE["executor.execute / result"]
        SRC["source.connect / catalog / model_context"]
    end

    subgraph Legacy["Старый структурированный путь — app.core + app.sql"]
        SVC["core.service.ask / run"]
        TSQL["sql.llm_sql<br/>Text-to-SQL + policy"]
    end

    subgraph Data["Данные"]
        OFF[("official/hr_synthetic.sqlite<br/>d_org · d_emp · f_assign<br/>f_move · f_hc_month · f_vacancy")]
        HRDB[("hr.db<br/>workforce · hr_events")]
        DLG[("dialogs.db<br/>dialogs · messages")]
    end

    subgraph Infra["Инфраструктура"]
        DIAG["agent.diagnostics<br/>call_llm · log_event · LLMFailure"]
        GIGA["GigaChat / Gemini API"]
    end

    UI -->|"fetch /ask /overview /analytics /refresh /meta /candidates"| MAIN
    MAIN --> R1
    MAIN --> R2
    MAIN --> R3
    MAIN --> R4
    R1 --> RUN
    R1 --> VER
    R4 -->|"app.db · DialogsRepository"| DLG
    R4 -->|"BackgroundTasks"| DP["dialog_processing<br/>process_message"]
    DP --> RUN
    DP -->|"app.db · DialogsRepository"| DLG
    R2 --> SRC
    R2 --> EXE
    R3 --> CAND["app.candidates<br/>PostgreSQL × SQLite"]
    RUN --> PRM
    PRM --> SRC
    RUN --> INT
    RUN --> PLN
    RUN --> VER
    RUN --> RES
    RUN --> LLM
    RUN --> EXE
    PLN --> INT
    INT --> SRC
    PLN --> SRC
    VER --> SRC
    RES --> EXE
    EXE --> SRC
    SVC --> TSQL
    SRC --> OFF
    TSQL --> HRDB
    RUN --> DIAG
    SVC --> DIAG
    TSQL --> DIAG
    LLM --> GIGA
```

---

## 3. Структура репозитория

Монорепозиторий: бэкенд и фронтенд — самостоятельные субпроекты, корень отвечает только за запуск и документацию.

```text
sber-neiroslop/
├── AGENTS.md            # оперативные правила для агентов
├── ARCHITECTURE.md      # этот документ
├── REFACTORING.md       # история плана рефакторинга
├── TASK-FLOW.md         # регламент работы с задачами и спецификациями
├── specs/               # каталоги спецификаций фич (СТ)
├── package.json         # workspace-корень: dev, build, test, db:build
├── .env.example         # шаблон переменных окружения
├── docs/baseline/       # эталонные ответы API для регрессий
├── scripts/             # dev.mjs, test.mjs, db-build.mjs, capture_baseline.py
├── backend/
│   ├── pyproject.toml   # зависимости, конфигурация ruff и pytest
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py      # создание FastAPI и подключение роутеров
│   │   ├── settings.py  # пути к двум БД, периоды, лимиты, CA_BUNDLE
│   │   ├── schemas.py   # Ask, Refresh, CandidateConnection
│   │   ├── middleware.py# лимит тела и частоты запросов
│   │   ├── reference.py # справочники старого пути (fallback, промпт)
│   │   ├── overview.py  # обзор по официальному датасету
│   │   ├── candidates.py# чтение базы кандидатов (PostgreSQL / SQLite)
│   │   ├── fallback.py  # резервный режим старого пути
│   │   ├── routers/     # ask, refresh, overview, analytics, meta, health, static, candidates
│   │   ├── agent/       # runtime, prompts, llm, guard, history, fallback, tools/
│   │   ├── semantic/    # source, executor, check_reference
│   │   ├── core/        # service, models, catalog, compiler, context, executor, ...
│   │   └── sql/         # llm_sql.py (Text-to-SQL), policy.py (правила доступа)
│   ├── data/
│   │   ├── build.py     # пересоздаёт hr.db (seed 42)
│   │   └── official/    # официальный датасет: SQLite, DDL, описание, эталонные запросы
│   └── tests/           # 22 модуля unittest
└── frontend/
    ├── package.json     # react, react-dom, vite
    ├── vite.config.js   # proxy на API и сборка в dist
    ├── index.html
    └── src/
        ├── App.jsx      # состояние и маршрутизация страниц
        ├── components/  # Sidebar, ChatView, Overview, ReportsView, Dashboard
        ├── lib/         # api, state, export, labels, meta, constants
        └── Results.jsx  # рендер таблиц, графиков и круговых диаграмм
```

Фронтенд не знает о схеме БД, бэкенд — о React: единственная связь — HTTP-контракт и раздача собранного `frontend/dist`.

---

## 4. Слои бэкенда

### 4.1 HTTP-слой — `backend/app/main.py` и `backend/app/routers/`

`create_app()` собирает FastAPI, добавляет `RequestLimits` только на `/ask`
(лимит тела `MAX_BODY_BYTES`, частота `RATE_LIMIT_PER_MINUTE`) и подключает
роутеры. `/assets` монтируется, только если собрана `frontend/dist`; `/` отдаёт
`index.html` или `503` с подсказкой собрать фронтенд.

| Эндпоинт | Назначение | Примечание |
| --- | --- | --- |
| `GET /` | SPA | `FileResponse(frontend/dist/index.html)` |
| `GET /health` | Состояние сервиса | Наличие официальной БД, настройка LLM, конец периода |
| `GET /meta` | Справочники для UI | Предприятия, цехи, грейды и годы из официальной БД |
| `POST /ask` | Основной чат-эндпоинт | См. §6 |
| `GET /overview` | Обзор: тренд по месяцам, тоталы, `rate`, структура | Официальная БД, см. §4.3 |
| `GET /analytics` | Годовой агрегат по метрике и разрезу | Метрика/разрез — белые списки, значения — bind-параметры |
| `POST /refresh` | Пересчёт отчёта | `metric_spec` проверенной методики приоритетнее сырого `sql` |
| `POST /candidates/connect` | PostgreSQL-база кандидатов | `postgresql://…`, только выбранные колонки |
| `POST /candidates/upload` | SQLite-файл базы кандидатов | Расширения `.db/.sqlite/.sqlite3`, ≤ 50 МБ, limit 1…500 |
| `GET /prod/dialogs` | Диалоги версии `/prod` | SQLite `dialogs.db`, по убыванию `updated_at` |
| `POST /prod/dialogs` | Создать диалог | UUID версии 4 выдаёт сервер |
| `GET /prod/dialog/{id}` | Сообщения диалога | `404`, если диалога нет |
| `POST /prod/dialog/{id}/messages` | Дописать сообщение; вопрос — в очередь агента | `multipart/form-data`: `type` — `user`/`agent`, текст и вложения; `sort` и `status` выдаёт сервер, ответ приходит до обработки |
| `DELETE /prod/dialog/{id}` | Удалить диалог с сообщениями | Сообщения удаляются каскадом |

Роутеры — тонкие: валидируют параметры, вызывают доменную логику и переводят
исключения в HTTP-коды (`400` — неподдерживаемые параметры, `413` — размер,
`422` — отклонённый ввод/SQL, `429` — частота, `502` — недоступная внешняя БД,
`503` — недоступная LLM или непредвиденная ошибка).

Маршруты `/prod` — единственные, которые пишут состояние на сервер: диалоги
лежат в SQLite `settings.DIALOGS_DB` и сохраняются между запусками приложения.

### 4.2 Агент — `backend/app/agent/`

Продакшн-путь ответа на вопрос. Агент вызывается из `routers/ask.py` (и
`routers/refresh.py` для проверенных методик) и сам решает, нужен ли LLM:
простой показатель считается детерминированным планом без обращения к модели.

- `runtime.py` — `ask(question, history)`: отказ до генерации → безопасная
  история → разбор намерения → проверенный план → (если плана нет) Text-to-SQL
  → семантическая сверка с намерением → read-only исполнение → отчёт. На ошибку
  даётся одна повторная генерация; `LLMFailure` уходит в `routers/ask.py`.
- `guard.py` — отказ на изменяющие операции и персональные данные до вызова
  модели; тексты ответов живут здесь.
- `history.py` — `read_history()`: последние 12 элементов, только безопасные
  поля, предыдущий `metric_spec` для продолжений.
- `prompts.py` — системный промпт, требования `required_intent`, подсказки для
  повторной генерации и кэшированный контекст схемы.
- `llm.py` — `gigachat_completion()`: GigaChat SDK, сертификат
  `settings.CA_BUNDLE`, scope `GIGACHAT_API_PERS`, `temperature=0.1`.
- `diagnostics.py` — `LLMFailure(stage, reason)`, `begin_request()`/
  `end_request()` (request_id в `X-Request-ID`), `log_event()` с белым списком
  полей, `call_llm()` с двумя попытками только для транзиентных ошибок.
- `fallback.py` — `fallback_official()`: узкий резервный режим «сколько
  сотрудников [в предприятии] [за год]», без истории и составных вопросов;
  возвращает `mode_source='fallback'`.
- `tools/intent.py` — детерминированный разбор вопроса: `OrgEntity` и
  `resolve_entities()` (алиасы предприятий, падежи, одноимённые подразделения,
  дивизионы), `_period_dates()` (год, квартал, полугодие, месяц, диапазон,
  «на конец года»/«на дату»), метрики, разрезы, категории и грейды.
  `parse_intent(question, previous)` возвращает JSON-совместимый план намерения
  и может вернуть `clarification`.
- `tools/planner.py` — `create_plan()` строит параметризованные SQL-планы для
  поддерживаемых показателей (численность и средняя численность, приёмы,
  увольнения и причины, переводы, грейды, категории, пол, образование, доля,
  оклад, возраст, ФОТ, вакансии, новые подразделения, Top-N). Планы используют
  `v_org_path` (историю оргструктуры), `f_hc_month`, `f_move`, `f_assign`,
  `f_vacancy` и справочники; группы меньше пяти сотрудников подавляются
  (`HAVING`). `DATA_END` берётся из `catalog()['date_max']`.
  `validate_model_sql(sql, intent)` — семантическая проверка SQL от модели:
  сохранены ли метрика, период, фильтры и уровень группировки, нет ли доступа к
  персональным данным, соблюдён ли порог пяти сотрудников.
- `tools/verified.py` — проверенные методики (`turnover`, `salary`, `age`,
  `movement`, `share`) с жёстко заданными SQL и bind-параметрами; не принимает
  SQL модели. Используется `/refresh` для `metric_spec`.

### 4.3 Доступ к данным — `backend/app/semantic/`

Все чтения идут через `source.connect()`: SQLite открывается как
`file:…?mode=ro` с `PRAGMA query_only=ON`; драйвер и DSN переопределяются
окружением (`DB_DRIVER`, `DB_DSN`), относительный DSN разрешается от
`backend/data/official/`.

- `source.py` — `connect()`, `catalog()` (диапазон дат, оргструктура,
  справочники), `model_context()` (бизнес-правила из
  `01_Описание_структуры_данных.md`, DDL, каталог) для промпта модели.
- `executor.py` — `execute(sql, params, safe_aggregate=False)` и `result(...)`.
  `execute` — read-only исполнитель с авторизатором: запрещены `d_emp`/
  `f_assign` для персональных колонок, `emp_id` для `f_move` без агрегата,
  `mv_id`/`vac_id`/`avg_sal`/`fio`/`email`/`tab_num`; разрешён фиксированный
  набор функций; таймаут 5 с, ≤ 1000 строк. `result()` добавляет формат,
  `text_summary`, `mode_source`, `methodology` и при необходимости
  `metric_spec`.
- `check_reference.py` — прогон 32 эталонных SQL из
  `official/typical_queries_open.json`; 28 проверяются по ожидаемым строкам,
  4 не-SQL кейса пропускаются.

### 4.4 Старый структурированный путь — `backend/app/core/`

Детерминированный путь `core.service` на компактной БД `hr.db` сохранён как
библиотечный контракт и регрессионная база: его поведение зафиксировано тестами
`test_service`, `test_compiler`, `test_executor`, `test_context`,
`test_llm_intent`, `test_routing_regressions` и др. HTTP-роутеры на него больше
не ссылаются: `/ask` и `/refresh` обслуживает агент.

- `service.ask(db, question, history)` — `annual_turnover_comparison` →
  `ContextManager` + разбор истории → `interpret` (`llm_intent`) → `apply_intent`
  → `compile_sql` → `execute_readonly` → `present`.
- `models.py` — `Period`, `Filters`, `QuerySpec` с валидацией и белыми
  списками метрик/измерений/форматов.
- `catalog.py` — единый источник подписей, методик и regex-эвристик; граница
  периода берётся из `settings.REPORT_START`/`REPORT_END`.
- `compiler.py` — чистая компиляция `QuerySpec` в SQL с bind-параметрами по
  представлениям `workforce`/`hr_events`.
- `context.py`, `llm_intent.py`, `presentation.py`, `insights.py` — контекст
  диалога, интерпретация намерения, сборка ответа и проверяемые факты.
- `executor.py` — read-only исполнение с `SqlAuthorizer` из `sql/policy.py`,
  таймаутом и лимитом строк; `allow_employee_id=True` используется только
  компилятором для `COUNT(DISTINCT employee_id)`.

### 4.5 Text-to-SQL и политика доступа — `backend/app/sql/`

- `policy.py` — единые правила: `VIEWS`, `TABLES`, `FUNCTIONS`,
  `validate_generated_sql()` и `SqlAuthorizer` (колоночный запрет
  `employee_id` для LLM-SQL, раскрытие базовых таблиц только из представлений,
  известные CTE для `COUNT(*)`).
- `llm_sql.py` — `SCHEMA` + `CONTEXT_RULES` для старого пути, Gemini-провайдер,
  строгий конверт ответа, `generate()` с одной repair-попыткой и read-only
  `execute()` на `hr.db`. Клиент GigaChat переехал в `app.agent.llm`;
  старый путь получает его реэкспортом.

### 4.6 Кандидаты — `backend/app/candidates.py`

`CandidateQuery` описывает таблицу и четыре колонки. `fetch_sqlite()` и
`fetch_postgres()` собирают `SELECT` из идентификаторов с экранированием,
сортируют по имени и ограничивают `LIMIT`; `validate_postgres_url()` допускает
только `postgres`/`postgresql` со схемой `sqlite:///`-независимо; результат
группируется по подходящей должности (`group_candidates`). Пароль и DSN не
логируются и не сохраняются.

### 4.7 Диалоги — `backend/app/db/`

Модуль доступа к базе собран как репозиторий по правилам чистой архитектуры:

| Файл | Слой | Содержимое |
| --- | --- | --- |
| `db/dialogs.py` | домен | сущности `Dialog`/`DialogMessage`/`Attachment` и порт `DialogsRepository` |
| `db/sqlite.py` | инфраструктура | `SqliteDialogsRepository` и DDL схемы |
| `db/__init__.py` | композиция | `dialogs_repository()` — единственное место, где выбирается файл `settings.DIALOGS_DB` |

`routers/prod.py` получает порт через `Depends(dialogs_repository)` и о SQLite
не знает. Файл `dialogs.db` лежит рядом с `hr.db`; схема создаётся при первом
обращении (`CREATE TABLE IF NOT EXISTS`), соединение открывается на запрос,
внешние ключи `messages → dialogs` и `attachments → dialogs` включены через
`PRAGMA foreign_keys`, поэтому удаление диалога каскадно удаляет сообщения и их
вложения. Время пишется в UTC ISO 8601, чтобы строки сортировались как моменты
времени. Сообщение отправляется как `multipart/form-data` — текст и файлы в
одном запросе; файлы лежат в `attachments.data` (BLOB) той же базы, лимиты —
10 файлов, ≤ 5 МБ каждый и ≤ 20 МБ суммарно (`settings.MAX_ATTACHMENTS*`),
проверяются в `routers.prod`.

У сообщения есть статус: `pending` — вопрос пользователя ждёт обработки,
`processed` — ответ уже дописан или обработка не требовалась. Текстовое
сообщение пользователя сохраняется как `pending`, после чего роутер ставит
`dialog_processing.process_message` в `BackgroundTasks` и сразу отвечает `201`:
фоновая задача выполняется после отправки ответа, поэтому запрос не ждёт
GigaChat. Задача вызывает `agent.runtime.ask` (при `LLMFailure` — резервный
режим `agent.fallback`), сохраняет ответ обычным текстом и одним вызовом
`DialogsRepository.complete` переводит вопрос в `processed`, дописывая
сообщение агента. Непредвиденная ошибка логируется без текста и тоже
завершается сообщением агента с извинением. Сообщения `type=agent` и сообщения
без текста (только вложения) не обрабатываются. Старый `dialogs.db` без
колонки статуса мигрирует при подключении: `ALTER TABLE` добавляет
`status TEXT NOT NULL DEFAULT 'processed'`, история сохраняется.

---

## 5. Данные

### 5.1 Официальный датасет — `backend/data/official/`

| Файл | Назначение |
| --- | --- |
| `hr_synthetic.sqlite` | Готовая БД (15 МБ), в git |
| `01_Описание_структуры_данных.md` | Бизнес-смысл таблиц, колонок и методик; попадает в промпт модели |
| `ddl_sqlite.sql`, `ddl_postgres.sql` | DDL для SQLite и PostgreSQL 13+ |
| `typical_queries_open.json` | 32 эталонных запроса с ожидаемыми строками |
| `db_config.example.env` | Пример `DB_DRIVER`/`DB_DSN`/`DEFAULT_AS_OF` |
| `README.md` | Паспорт набора и ловушки легиси (SCD2, одноимённые цехи, персональные поля) |

Состав: `d_org` (175 подразделений, 4 уровня, SCD2-история), `d_emp`
(16 393 сотрудника), `f_assign` (20 685 назначений), `f_move` (19 387 событий
с 2022 года), `f_hc_month` (84 581 месячный снимок, 59 месяцев),
`f_vacancy` (1 800 вакансий), 10 справочников и представление `v_org_path`
с каноническими `ent_name`, `div_name`, `shop_name`, `ou_name`.
Списочная численность на 30.11.2026 — **6 354** человека.

### 5.2 Компактная БД представлений — `backend/data/hr.db`

`backend/data/build.py` полностью пересоздаёт `hr.db` (`random.seed(42)`):

| Объект | Тип | Содержимое |
| --- | --- | --- |
| `sites` | таблица | 3 предприятия: НТМК, ЗСМК, Качканарский ГОК |
| `departments` | таблица | 5 подразделений × 3 предприятия = 15 |
| `grades` | таблица | 12 грейдов |
| `employees` | таблица | 10 000 сотрудников |
| `employment_periods` | таблица | интервалы `[valid_from, valid_to)` |
| `events` | таблица | `hire` / `dismissal` / `transfer` / `grade_change` |
| `workforce` | представление | `employee_id, site, department, grade, valid_from, valid_to` |
| `hr_events` | представление | события отчётного периода 2023-01-01 … 2026-11-30 |

`hr.db` исключена из git и пересобирается `npm run db:build` (тесты собирают
её автоматически, если файла нет). Официальная БД в git включена, потому что
воспроизводимого генератора в поставке кейса нет.

---

## 6. Маршрутизация `POST /ask`

```mermaid
sequenceDiagram
    participant C as Клиент
    participant R as routers.ask
    participant A as agent.runtime
    participant P as agent.tools
    participant L as LLM
    participant D as official SQLite

    C->>R: {question, history≤30}
    R->>R: begin_request() → X-Request-ID
    R->>A: ask(question, history)
    A->>A: отказ на DDL/DML и персональные данные
    A->>A: разбор history (≤12, только безопасные поля) → previous metric_spec
    A->>P: parse_intent(question, previous)
    alt нужен уточняющий вопрос
        P-->>C: {answer}
    else проверенный план
        P->>D: параметризованный SQL (≤ 5 с, ≤ 1000 строк)
        P-->>C: отчёт + metric_spec + methodology
    else составной запрос
        A->>L: semantic context + required_intent
        L-->>A: {mode: sql, sql, format, title} или {mode: clarify|refuse}
        A->>A: validate_model_sql + authorizer
        A->>D: read-only SQL с bind-параметрами
        A-->>C: отчёт
    end
    Note over R: LLMFailure → fallback_official<br/>прочее → 503
```

Построение контекста из истории (`agent.history.read_history`):

- берутся последние 12 элементов истории;
- каждый элемент парсится как JSON, сохраняются только `question/sql/parameters/
  title/answer/metric_spec/format/mode/rows/columns`;
- `previous metric_spec` — последний словарь `metric_spec`, он передаётся в
  `parse_intent` для продолжений («а за 2024?», «оставь только ТМК»);
- SQL из истории не исполняется повторно: модель обязана сгенерировать его
  заново, и он снова проходит валидацию.

Резервный режим `agent.fallback.fallback_official` включается только при
`LLMFailure` и только для однозначной численности; иначе возвращает
«GigaChat временно недоступен». Ошибки безопасности не маскируются резервным
режимом.

`/refresh`:

1. если `metric_spec.metric` ∈ `{turnover, salary, age, movement, share}` и
   годы/предприятия проходят проверку — вопрос собирается из спецификации и
   исполняется `agent.tools.verified.run()` (`mode_source='official_verified'`);
2. иначе исполняется `semantic.executor.result(sql, params)` — read-only SQL
   с авторизатором (`mode_source='official'`);
3. `ValueError`/`sqlite3.Error` → `422`.

`/overview` считает `rate = 100 × Σ добровольных увольнений /
среднемесячная численность`; структура — по цехам (`shop_name`) и грейдам на
конец периода. Для 2026 года период обрезан 30 ноября.

---

## 7. Безопасность: эшелоны защиты

| Эшелон | Где | Что предотвращает |
| --- | --- | --- |
| Ограничение входа | `RequestLimits`, `schemas.Ask/Refresh/CandidateConnection` | Переполнение тела, частоты, промпта, размеров SQL |
| Отказ до генерации | `agent.runtime.ask`, `agent.guard` | DDL/DML и запросы персональных данных (ФИО, табельный, e-mail, индивидуальный оклад) |
| Разделение «данные / инструкции» | `agent.prompts` system prompt, `sql/llm_sql` | Prompt injection через вопрос и историю |
| Детерминированный разбор намерения | `agent.tools.intent` | Молчаливая подмена метрики, периода или сущности |
| Сверка SQL с намерением | `agent.tools.planner.validate_model_sql` | Потеря фильтра/периода/группировки, обход порога пяти сотрудников |
| Белые списки | `routers.analytics`, `routers.meta`, `agent.tools.verified.NAMES` | Метрики/разрезы/предприятия вне контракта |
| Параметризация | `agent.tools.planner`, `agent.tools.verified`, `agent.runtime` | SQL-инъекции |
| Авторизатор официальной БД | `semantic.executor.execute` | Персональные колонки и таблицы, неизвестные функции |
| Авторизатор старого пути | `sql.policy.SqlAuthorizer` | Выход за представления, `employee_id`, запись |
| Read-only соединения | оба исполнителя (`mode=ro`, `query_only=ON`) | Любая запись |
| Лимиты ресурсов | таймауты, `fetchmany`, `setlimit` | Бесконечные запросы и раздутые ответы |
| Ограничение загрузки | `routers.candidates` | Файлы > 50 МБ, не-SQLite, `limit` вне 1…500 |
| Гигиена логов | `agent.diagnostics.log_event` | Утечка вопросов, SQL, ключей и ответов модели |
| Гигиена выгрузки | `lib/export.js` | CSV/Excel formula injection |

Граница доверия: **LLM и клиент недоверенны**. `history`, `sql` и `parameters`
в `/refresh` приходят с клиента и валидируются; `metric_spec` всегда
перекомпилируется, а не исполняется как текст.

---

## 8. Фронтенд

Одностраничное приложение на React 19, сборка Vite, без роутера и без
state-менеджера.

`App.jsx` — единственный владелец состояния:

- `state = {reports[], chats[], currentId, pins[]}` в `useState`: диалоги и
  сообщения приходят из `/prod/*`, а отчёты и закреплённые показатели
  автосохраняются в `localStorage` (`lib/state.js`);
- при старте `App.jsx` загружает `GET /prod/dialogs`, сообщения выбранного
  диалога — `GET /prod/dialog/{id}`; новый диалог создаётся
  `POST /prod/dialogs` при первом вопросе (заголовок — первые 55 символов),
  вопрос дописывается `POST /prod/dialog/{id}/messages` (`user`), удаление —
  `DELETE /prod/dialog/{id}`; ответ агента сервер теперь дописывает сам, а
  клиент при `status: pending` не отправляет свой `agent` (иначе был бы дубль);
- четыре страницы: `chat` (ассистент), `overview` (обзор из `/overview` с
  фильтрами год/предприятие/подразделение), `dashboard` (`pins` с обновлением и
  сортировкой), `reports` (поиск по истории отчётов);
- `submitQuestion` собирает `history` из последних 20 завершённых сообщений:
  `{question, answer, sql, parameters, title, format, metric_spec,
  result_members}`;
- `refreshReport`/`refreshAll` вызывают `/refresh` с `metric_spec`, `sql` и
  `parameters`;
- `investigate(department)` формирует текстовый запрос из фильтров обзора.

`Overview.jsx` получает предприятия, цехи и годы из `/meta` (источник —
официальная БД), поэтому списки не дублируются в коде.

`ui/` — UI-kit приложения:

- `ui.css` — токены (`--ui-*`), сброс, типографика и стили компонентов;
- house-компоненты: `Button`, `IconButton`, `Card`, `PageHeader`, `StatCard`,
  `Badge`, `EmptyState`, `Spinner`, `Alert`, `TextField`, `TextareaField`;
- обёртки над ARK-UI: `SelectField` (`Select`), `SegmentedTabs` (`Tabs`),
  `ConfirmDialog` (`Dialog`), `Tooltip`, `ToastProvider`/`toast` (`Toast`);
- иконки — собственные inline-SVG, без внешнего иконочного пакета;
- `styles.css` отвечает только за каркас страниц (sidebar, topbar, сетки,
  чат и адаптив) и использует токены UI-kit.

`Results.jsx` — рендеринг результата:

- `ReportCard` — `Card`, `SegmentedTabs` для режимов
  «График/Таблица/Текст», закрепление, обновление и экспорт. Для роли
  `admin` дополнительно показываются `Badge` источника и раскрывающийся
  блок «SQL и источник»;
- `Chart` — inline-SVG: линии для временных рядов, группы столбцов для
  категориальных, круговая диаграмма (`chart_type='pie'`) через
  `conic-gradient`; `normalizeChart` сводит формы `presentation` к таблице;
- `sourceLabel` расшифровывает `mode_source`, включая `official_verified`
  («ЕВРАЗ · Проверенная методика»), `official` («ЕВРАЗ · Text-to-SQL»),
  `official_aggregate` («ЕВРАЗ · Безопасный агрегат») и `fallback`
  («Резервный режим (LLM недоступна)»).

`lib/` — `api.js` (fetch + ошибка со статусом), `dialogs.js` (клиент `/prod`,
группировка сообщений и текст ответа для истории), `state.js` (индексные ссылки
`reports[i]`/`pins[i]`), `export.js` (CSV с BOM и `;`, Excel-совместимый `.xls`,
защита от formula injection), `labels.js`, `meta.js`, `constants.js`.

`vite.config.js` проксирует на `127.0.0.1:8000` пути `/ask`, `/refresh`,
`/overview`, `/analytics`, `/meta`, `/health`, `/candidates` и `/prod`.

---

## 9. Конфигурация

Переменные читаются из `backend/.env` (`settings.ENV_FILE`) и из окружения
процесса (окружение приоритетнее). `scripts/dev.mjs` читает `backend/.env` до
запуска бэкенда, передаёт значения только его процессу и после старта печатает
статус GigaChat из `/health`. Полный список — в `.env.example`.

| Переменная | По умолчанию | Назначение |
| --- | --- | --- |
| `GIGACHAT_CREDENTIALS` / `GIGACHAT_AUTH_KEY` | — | Ключ GigaChat; без него `LLMFailure(configuration)` |
| `GIGACHAT_MODEL` | `GigaChat-3-Ultra` | Модель |
| `LLM_PROVIDER` | `gigachat` | `gigachat` \| `gemini` \| `template` (отключён) |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | — | Альтернативный провайдер |
| `GIGACHAT_CA_BUNDLE` | `backend/certs/russian_trusted_root_ca_pem.crt` | Корневой сертификат GigaChat |
| `DB_PATH` | `backend/data/hr.db` | Компактная БД старого пути |
| `OFFICIAL_DIR` | `backend/data/official` | Каталог официального датасета |
| `OFFICIAL_DB` | `backend/data/official/hr_synthetic.sqlite` | Файл официальной БД |
| `DB_DRIVER`, `DB_DSN` | `sqlite`, путь из `OFFICIAL_DB` | Подключение семантического слоя; относительный DSN — от `OFFICIAL_DIR` |
| `WEB_DIST` | `frontend/dist` | Собранный фронтенд |
| `MAX_BODY_BYTES` | `1000000` | Лимит тела запроса к `/ask` |
| `RATE_LIMIT_PER_MINUTE` | `60` | Лимит запросов к `/ask` в минуту |
| `PYTHON` | `python` | Интерпретатор для создания `.venv` в `scripts/dev.mjs` |

Границы периодов заданы в `settings.py`: `REPORT_START`/`REPORT_END` — старый
путь и `hr.db`, `OFFICIAL_START`/`OFFICIAL_END` — официальный датасет и `/meta`.
`.env` и `*.crt` в `.gitignore`.

---

## 10. Запуск и сборка

| Задача | Команда |
| --- | --- |
| Разработка (venv, pip, uvicorn:8000, vite:5173) | `npm run dev` |
| Сборка фронтенда | `npm run build` → `frontend/dist` |
| Тесты бэкенда | `npm test` |
| Приёмочные интеграционные тесты (реальный HTTP и GigaChat) | `npm run test:integration` |
| Пересоздать компактную БД | `npm run db:build` → `backend/data/hr.db` |
| API вручную | `cd backend; ..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload` |
| Эталонные SQL официальной БД | `cd backend; ..\.venv\Scripts\python.exe -m app.semantic.check_reference` |

Бэкенд отдаёт `frontend/dist` как статику через `settings.WEB_DIST`, поэтому в
production достаточно одного процесса uvicorn. Пути переопределяются
переменными окружения из §9.

---

## 11. Тестирование

`npm test` запускает `unittest` из `backend/tests`: 23 модуля, 184 теста, без
обращений к реальной LLM — `completion`/`call_llm` подменяются заглушками.
Если `backend/data/hr.db` отсутствует, `scripts/test.mjs` собирает её через
`backend/data/build.py`.

`npm run test:integration` запускает приёмочные сценарии из
`tests/integration`: поднимает настоящий uvicorn на свободном порту с временной
`dialogs.db`, ходит в него по HTTP и при наличии `backend/.env` с ключом и
сертификатом проверяет живой GigaChat (без них GigaChat-сценарии
пропускаются). Эти тесты не входят в `npm test`: им нужны сеть и платный API.

| Модуль | Что проверяет |
| --- | --- |
| `test_prod_routes.py` | HTTP-контракт продакшн-эндпоинтов: `/health`, `/meta`, `/overview`, `/analytics`, `/ask`, `/refresh`, `/candidates/*` |
| `test_prod_dialogs.py` | Контракт `/prod`: создание, список, сообщения, статусы, фоновая обработка агентом и сохранение диалогов в файле между запусками |
| `test_semantic_runtime.py` | эталонные SQL официальной БД, `overview`, план без LLM, отказ исполнителя на персональных и изменяющих запросах |
| `test_semantic_core_regressions.py` | сущности и падежи, периоды, сравнения, Top-N, подавление групп < 5, семантическая валидация SQL модели, повтор генерации |
| `test_semantic_verified.py` | проверенные методики: текучесть, оклад, возраст, сравнение движения, доля, уточнения, безопасность |
| `test_candidates.py` | чтение SQLite-базы кандидатов, группировка, валидация PostgreSQL URL |
| `test_meta.py` | `/meta` совпадает с официальной БД |
| `test_health.py`, `test_limits.py` | `/health`, размер тела и частота запросов |
| `test_analytics_integration.py` | старый путь: свободный SQL, контекст, настройки GigaChat/TLS, резервный режим через роутер |
| `test_service.py`, `test_compiler.py`, `test_presentation.py`, `test_context.py`, `test_insights.py`, `test_llm_intent.py`, `test_regression5.py` | маршрутизация, компиляция, презентация, контекст, выводы, намерение |
| `test_executor.py`, `test_sql_policy.py` | read-only, лимиты, единые правила доступа к SQL |
| `test_routing_regressions.py`, `test_reference.py` | возраст, текучесть, справочники старого пути |
| `test_no_legacy_imports.py` | легаси-модули `metrics`/`planner`/`intent`/`dialogue` не вернулись |
| `test_agent_module.py` | границы модуля агента: `semantic` не импортирует `agent`, агент не тянет `core`/`sql` |

Эталон ответов — `docs/baseline/*.json`; снимается
`scripts/capture_baseline.py` с запущенного сервера.

---

## 12. Технический долг

Закрыто в ходе рефакторинга: дублирование SQL-политики, разбросанная граница
периода, справочники в четырёх местах, мёртвые `metrics`/`planner`/`intent`/
`dialogue`, неявный `httpx`, БД в git, отсутствие лимитов и `/health`, монолит
`api.py` и `App.jsx`.

Остаётся:

1. **Нет аутентификации и CORS.** API рассчитан на локальный запуск; раздел
   кандидатов особенно не публиковать наружу без периметра.
2. **Нет миграций и версии схемы.** Официальная БД поставляется готовой,
   `hr.db` пересоздаётся целиком; при появлении реальных данных нужен
   `schema_version` или Alembic.
3. **PostgreSQL-адаптер семантического слоя не реализован.** `DB_DRIVER`
   принимает только `sqlite`; переносимость проверяется на уровне DDL и
   `db_config.example.env`.
4. **Старый структурированный путь не обслуживает HTTP.** Он сохранён как
   библиотечный контракт и регрессионная база; при следующей итерации его
   можно удалить вместе с `hr.db` и `test_*` старого пути.
5. **SQL `/analytics` и `/overview` живут рядом с роутерами** (в `overview.py`
   и `semantic`-исполнителе), без отдельного сервисного фасада.
6. **Лимиты в памяти процесса.** При нескольких воркерах счётчик у каждого
   свой.
7. **Нет браузерных тестов.** Фронтенд проверяется сборкой и ручным сценарием.
8. **Бандл ~472 kB (147 kB gzip) без разделения кода** — ARK-UI и общий
   UI-kit увеличили вес; при росте UI потребуется ленивая загрузка страниц.
9. **Нет серверного хранения отчётов.** История и дашборд живут в
   `localStorage` браузера.
10. **Раздел «Кандидаты» реализован только на бэкенде.** В текущей поставке
    нет страницы UI, которая вызывает `/candidates/*`.
11. **История `/prod` хранит только текст.** Интерактивная карточка отчёта
    после перезагрузки не восстанавливается: в диалоге остаётся текстовое
    представление ответа, полный отчёт — в `localStorage` на странице
    «Отчёты». Переименование диалога контрактом `/prod` не предусмотрено.
12. **Очередь обработки сообщений живёт в памяти процесса.** `BackgroundTasks`
    не переживает перезапуск приложения: сообщение, не обработанное до
    остановки, остаётся `pending`, и восстановления очереди нет.

---

## 13. Точки расширения

**Новая проверенная методика:**

1. `backend/app/agent/tools/verified.py` — добавить ветку `run()` и имя в `NAMES`
   (если нужен фильтр предприятия).
2. `backend/app/routers/refresh.py` — добавить метрику в `VERIFIED_METRICS`.
3. `backend/tests/test_semantic_verified.py` — зафиксировать ожидаемые строки.

**Новый детерминированный показатель семантического слоя:**

1. `backend/app/agent/tools/intent.py` — распознать метрику/период/разрез.
2. `backend/app/agent/tools/planner.py` — добавить план в `create_plan()` и
   правило в `validate_model_sql()`.
3. `backend/app/semantic/executor.py` — при необходимости добавить безопасные
   колонки в `SAFE_AGGREGATE_COLUMNS`.
4. `backend/tests/test_semantic_core_regressions.py` — эталонный вопрос.

**Новая метрика старого пути:** `core/models.py` → `core/catalog.py` →
`core/compiler.py` → тесты.

**Новый провайдер LLM:** `agent.llm.gigachat_completion()`; старый путь
использует тот же клиент через `sql/llm_sql` (реэкспорт).

**Новые данные:** официальная БД и `backend/data/official/*` (DDL, описание,
эталоны) либо `backend/data/build.py` для компактной БД.

---

## 14. Ограничения

- Данные синтетические; реальные персональные данные использовать нельзя.
- Реальный GigaChat не проверялся в среде сборки; полный аудит безопасности не
  проводился.
- Семантический слой поддерживает не все формулировки: нестандартные запросы
  уходят в Text-to-SQL, где ответ зависит от качества модели.
- Персональные поля официальной БД и индивидуальные оклады недоступны; группы
  меньше пяти сотрудников скрываются.
- Возраст рассчитывается по `birth_dt` только как средний по группе ≥ 5
  сотрудников; индивидуальные значения не выдаются.
- Средняя численность и текучесть требуют полных календарных месяцев.
- 2026 год неполный (по 30 ноября) и не участвует в сравнении годовой
  текучести.
- PostgreSQL-адаптер основной аналитики не реализован; PostgreSQL доступен
  только для раздела кандидатов.
