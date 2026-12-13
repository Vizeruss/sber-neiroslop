# AGENTS.md

Инструкции для AI-агентов и разработчиков, работающих в этом репозитории.

> **Архитектура проекта: [ARCHITECTURE.md](ARCHITECTURE.md)** — слои, потоки данных, диаграммы, эшелоны защиты, технический долг и точки расширения. Перед любой нетривиальной правкой прочитайте этот документ; здесь — только оперативные правила.

> **План рефакторинга: [REFACTORING.md](REFACTORING.md)** — разделение на `backend/` и `frontend/`, устранение техдолга, порядок фаз и критерии готовности. **Регламент задач: [TASK-FLOW.md](TASK-FLOW.md)**.

## Все изменения — через спецификацию

**Правило репозитория: любое изменение начинается со спецификации (СТ), а не с кода.** Пока СТ нет в `main`, правка не начинается — исключений нет, даже для правки в одну строку.

1. СТ — каталог `specs/<TASK-ID>-<slug>/` (если задачи в трекере нет — `specs/<YYYY-MM-DD>-<slug>/`). Шаблон — `.agents/skills/spec/templates/new-feature/`, правила — `.agents/skills/spec/SKILL.md`.
2. В любом режиме — `lite` и `full` — в СТ обязателен чек-лист задач `tasks.md`. В режиме `full` к обязательным документам добавляется ещё `design.md`.
3. Чек-лист пишется до реализации как план работ: `- [ ] N.M <шаг> — проверка: <тест / команда / наблюдаемый результат>`, шаги сгруппированы по этапам, а не свалены одним списком.
4. Чек-лист — рабочий документ, а не декларация: пункты отмечаются `[x]` по мере выполнения, новые шаги дописываются в конец, выполненные не переписываются.
5. Шаг без способа проверки — не задача. Тесты и обновление `ARCHITECTURE.md` входят в шаги реализации, а не выносятся в «финальную» группу.
6. Реализация, разошедшаяся с СТ и её чек-листом, — повод обновить СТ, а не тихо отклониться. PR без СТ и её чек-листа не принимается.

## Что это за проект

Кейс «Интеллектуальный ассистент HR-аналитики (ЕВРАЗ)» построен по механике «спасение легаси», и легаси здесь — процесс «заявка аналитику»: кадровые данные (численность, движение персонала, подразделения, грейды) лежат в корпоративном хранилище, руководитель или HR-специалист не может достать их сам без знания SQL и устройства базы, поэтому даже вопрос «сколько людей в подразделении X» оформляется заявкой и ждёт в очереди у аналитиков от 4 часов до нескольких дней, а каждое уточнение запускает цикл заново; BI-дашборды закрывают только заранее заданные отчёты, а обычный чат с языковой моделью придумывает несуществующие таблицы и колонки, и поэтому ключевая часть решения — семантический слой (описание схемы, справочников и методик расчёта), связывающий технические имена в базе с их бизнес-смыслом. В коде он разложен по `backend/app/agent/tools/` (`intent.py`, `planner.py`, `verified.py`) и `backend/app/semantic/source.py` поверх официального синтетического датасета кейса `backend/data/official/hr_synthetic.sqlite`; старый структурированный путь на компактной `hr.db` (`backend/app/core/`, `backend/app/sql/llm_sql.SCHEMA`) сохранён как библиотечный контракт и регрессионная база. Ассистент отвечает на вопрос обычным текстом за секунды — таблицей, текстом или графиком — через GigaChat и Text-to-SQL, без заявки аналитику и без знания SQL; технически это FastAPI + SQLite на бэкенде и React 19 + Vite на фронтенде, GigaChat как LLM (опционально Gemini), данные **синтетические**, официальный период 2022-01-01 … 2026-11-30 (отчётный — 2023-01-01 … 2026-11-30), текучесть — прокси «добровольные увольнения / среднемесячная численность × 100», а не официальная методика.

## Команды

| Задача | Команда |
| --- | --- |
| **Запуск проекта на Windows** (venv + pip + uvicorn:8000 + vite:5173) | `start.bat` — двойной клик или `.\start.bat` |
| Запуск без открытия браузера | `.\start.bat --no-browser` |
| Запуск без Windows-обёртки (macOS/Linux, CI) | `npm run dev` |
| Production-сборка фронтенда в `frontend/dist` | `npm run build` |
| Полный прогон тестов | `npm test` |
| Приёмочные интеграционные тесты (реальный HTTP и GigaChat) | `npm run test:integration` |
| Пересоздать компактную БД `hr.db` (деструктивно) | `npm run db:build` |
| Запуск API вручную (только отладка) | `cd backend; ..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload` |
| Проверить эталонные SQL официальной БД | `cd backend; ..\.venv\Scripts\python.exe -m app.semantic.check_reference` |

**Запуск проекта выполняется скриптом `start.bat`** (он вызывает `scripts/dev.mjs`):
скрипт сам создаёт `.venv`, ставит зависимости из `backend/requirements.txt` и npm,
проверяет, что порты 8000 и 5173 свободны, поднимает бэкенд и фронтенд, ждёт их
готовности и открывает браузер. Не поднимайте бэкенд и фронтенд отдельными
командами для обычной работы — используйте `start.bat`; `uvicorn`/`vite` вручную
запускаются только для точечной отладки.

Перед сдачей задачи: `npm test` и `npm run build` должны проходить, а для
изменений семантического слоя — ещё и `check_reference`.

## Карта файлов для типовых правок

| Задача | Файлы |
| --- | --- |
| Новый эндпоинт / код ошибки | `backend/app/routers/`, `backend/app/schemas.py` |
| Продакшн-маршрутизация вопроса, сборка ответа | `backend/app/agent/runtime.py` |
| Промпт, полезная нагрузка модели, отказы и история | `backend/app/agent/prompts.py`, `guard.py`, `history.py` |
| LLM-клиент GigaChat и диагностика вызовов | `backend/app/agent/llm.py`, `diagnostics.py` |
| Разбор намерения (сущности, периоды, метрики) | `backend/app/agent/tools/intent.py` |
| Проверенный план показателя и валидация SQL модели | `backend/app/agent/tools/planner.py` |
| Фиксированные методики для `/refresh` | `backend/app/agent/tools/verified.py` |
| Резервный режим официального пути | `backend/app/agent/fallback.py` |
| Подключение официальной БД, каталог, промпт-контекст | `backend/app/semantic/source.py` |
| Обзорный дашборд | `backend/app/overview.py`, `backend/app/routers/overview.py` |
| Годовой агрегат `/analytics` | `backend/app/routers/analytics.py` |
| База кандидатов | `backend/app/candidates.py`, `backend/app/routers/candidates.py` |
| Диалоги версии `/prod` (SQLite) | `backend/app/db/`, `backend/app/routers/prod.py` |
| Старый структурированный путь (регрессии) | `backend/app/core/service.py`, `models.py`, `catalog.py`, `compiler.py`, `presentation.py`, `insights.py` |
| Text-to-SQL старого пути и политика SQL | `backend/app/sql/llm_sql.py`, `backend/app/sql/policy.py` |
| Промпт и разбор намерения старого пути | `backend/app/core/llm_intent.py` |
| Лимиты, таймауты, read-only | `backend/app/core/executor.py`, `backend/app/semantic/executor.py` |
| Официальная схема, DDL и методики | `backend/data/official/` |
| Компактная схема данных | `backend/data/build.py` |
| Пути к базам, периодам, статике, `.env` | `backend/app/settings.py` |
| Запуск и тесты монорепозитория | `start.bat`, `package.json`, `scripts/dev.mjs`, `scripts/test.mjs`, `scripts/db-build.mjs` |
| Спецификация новой фичи (СТ) | каталог `specs/<TASK-ID>-<slug>/` — обязателен для любого изменения: `README.md`, `intent.md`, `scope.md`, `module.md`, `acceptance.md` и `tasks.md` пишутся всегда, `design.md` — в режиме `full`; шаблон — `.agents/skills/spec/templates/new-feature/`, правила — `.agents/skills/spec/SKILL.md` |
| UI, страницы, состояние | `frontend/src/App.jsx` |
| Компоненты страниц | `frontend/src/components/` |
| Рендер результатов, экспорт | `frontend/src/Results.jsx`, `frontend/src/lib/export.js` |

## Инварианты, которые нельзя ломать

1. **LLM и клиент недоверенны.** SQL от модели (`agent.runtime.ask`) обязан
   пройти `agent.tools.planner.validate_model_sql` и авторизатор
   `semantic.executor.execute`. SQL из `/refresh` идёт только через
   `semantic.executor.result()` с авторизатором.
   Старый путь использует `sql.policy`/`core.executor`. Не добавляйте путь
   исполнить SQL напрямую.
2. **Основной продакшн-путь не генерирует SQL текстом.** Проверенные планы
   агента параметризованы: значения — bind-параметры, имена колонок — из кода
   плана, а не из вопроса.
3. **`metric_spec` — источник истины для пересчёта.** У официального пути это
   словарь `{metric, years, sites, group}` из `agent`; у старого пути —
   сериализованный `QuerySpec` (`core.service.decode/encode`). `/refresh`
   пересчитывает спецификацию, а не исполняет текст SQL из неё.
4. **Соединение всегда read-only**: `?mode=ro` + `PRAGMA query_only=ON` в
   `semantic.source.connect` и в обоих исполнителях.
5. **Официальные данные — только через `v_org_path` и факты.** Персональные
   таблицы и колонки (`d_emp.fio`, `d_emp.email`, `d_emp.tab_num`,
   индивидуальный `f_assign.salary`, `f_hc_month.avg_sal`) недоступны
   LLM-сгенерированному SQL; авторизатор `semantic.executor.execute` это
   обеспечивает.
6. **Порог анонимности.** Группы меньше пяти сотрудников в официальной БД не
   показываются (`HAVING ... >= 5` в планах и `validate_model_sql`); возраст и
   оклад — только средние по группе.
7. **В логи не попадают** вопросы пользователя, ответы модели, ключи, DSN и SQL.
   Поля лога ограничены белым списком `app.agent.diagnostics.log_event`.
8. **Не подменяйте недоступные метрики.** В старом пути нет возраста — отказ с
   объяснением (`app.core.catalog.unavailable_metric_message`), а не расчёт
   численности. В официальном пути недоступные разрезы возвращают уточнение.
9. **Лимиты сохраняются:** официальный исполнитель — 5 с и ≤ 1000 строк;
   свободный SQL старого пути — 2 с и ≤ 100 строк; загрузка базы кандидатов —
   ≤ 50 МБ и `limit` 1…500; таймауты — через `progress_handler`.
10. **Ответы и подписи — на русском.** Метки и методология старого пути живут
   в `app.core.catalog.CATALOG`, официального — в `agent.tools.planner` и
   `agent.tools.verified`.

## Конвенции

- Зависимости держим минимальными: Python — `backend/requirements.txt`, JS — `package.json`. Новые библиотеки (особенно chart/UI) не добавляем без необходимости — графики рисуются inline-SVG.
- Контекст диалога stateless на сервере (кроме версии `/prod`: она хранит диалоги в SQLite `backend/data/dialogs.db`): клиент присылает `history`, сервер её валидирует и усекает. Фронтенд ведёт диалоги через `/prod/*`, а отчёты и закреплённые показатели хранит в `localStorage` под ключом `evraz-v2-release`.
- Продакшн-аналитика идёт по официальному датасету; `hr.db` и `app.core` — это старый контракт, его поведение фиксируют тесты, новые HTTP-фичи на него не опираются.
- Тесты — `unittest`, без обращений к реальной LLM: подменяйте `completion`/`call_llm`/`gigachat_completion` заглушками (см. `backend/tests/test_analytics_integration.py` и `test_semantic_core_regressions.py`).
- Меняя поведение, обновляйте `ARCHITECTURE.md` в том же изменении.

## Подводные камни

- Легаси-модули (`metrics.py`, `planner.py`, `intent.py`, `dialogue.py`) **удалены**; `backend/tests/test_no_legacy_imports.py` не даёт вернуть их импорт в `backend/app`. Модуль `backend/app/agent/tools/planner.py` — инструмент агента, а не легаси.
- Официальный датасет `backend/data/official/hr_synthetic.sqlite` **в git** и нужен и приложению, и тестам: не удаляйте и не пересобирайте его без замены. Генератора в поставке кейса нет.
- `backend/data/hr.db` в git отсутствует и пересоздаётся `npm run db:build`; `scripts/test.mjs` собирает её автоматически, если файла нет.
- У двух путей разные границы периода: `REPORT_START`/`REPORT_END` (2023…2026) — компактная БД, `OFFICIAL_START`/`OFFICIAL_END` (2022…2026) — официальный датасет и `/meta`.
- Справочник старого пути — `backend/app/reference.py`; фронтенд получает списки для официального пути из `GET /meta` (источник — `v_org_path`). Согласованность проверяют `test_reference.py` и `test_meta.py`.
- `backend/app/agent/diagnostics.py` работает через `httpx`; `psycopg[binary]` и `python-multipart` обязательны для `/candidates/*` и объявлены в `backend/requirements.txt`.
- Аутентификации и CORS-политики нет: проект рассчитан на локальный запуск. Не публикуйте наружу без внешнего периметра; раздел кандидатов особенно.
- Реальный GigaChat требует `GIGACHAT_CREDENTIALS` и файл `russian_trusted_root_ca_pem.crt` по пути `settings.CA_BUNDLE` (по умолчанию `backend/certs/`, переопределяется `GIGACHAT_CA_BUNDLE`); без них — `LLMFailure(configuration)`, `/ask` уходит в резервный режим, обзор и `/analytics` работают.
- PostgreSQL-адаптер основной аналитики не реализован (`DB_DRIVER=sqlite`); PostgreSQL поддержан только в `/candidates/connect`.
