# План рефакторинга: монорепозиторий `backend/` + `frontend/`

Документ описывает, как разделить бэкенд и фронтенд по самостоятельным субпроектам и заодно закрыть технический долг. Текущее устройство и границы доверия описаны в [ARCHITECTURE.md](ARCHITECTURE.md); правила для агентов — в [AGENTS.md](AGENTS.md).

**Исходные данные на момент составления плана:** `api.py` — 359 строк, `textsql.py` — 670, `frontend/src/App.jsx` — 815, `Results.jsx` — 437; 10 тестовых модулей; бэкенд лежит в корне рядом с `node_modules`, `vite.config.js` и `package.json`.

**Статус выполнения:** фазы 0–6 закрыты. Бэкенд в `backend/app`, фронтенд — самостоятельный npm-пакет, справочники и граница периода сведены в один источник, SQL-политика общая, легаси удалён, тесты — 112, сборка и `ruff` зелёные, CI добавлен.

---

## 0. Резюме

| Вопрос | Ответ |
| --- | --- |
| Что делаем | Выносим Python-бэкенд в `backend/`, делаем `frontend/` самостоятельным npm-пакетом, корень превращаем в workspace-репозиторий с общими скриптами |
| Как делим | Механический перенос (фазы 0–2) → консолидация правил (фаза 3) → чистка и защита (фаза 4) → фронтенд (фаза 5) → автоматизация (фаза 6) |
| Главный принцип | Каждая фаза заканчивается зелёными тестами и работоспособным приложением; поведение не меняется до фазы 3 |
| Оценка | 7–10 рабочих дней одного разработчика; фазы 1–2 — 1,5–2 дня |
| Что НЕ делаем | Не меняем фреймворки, не переписываем на TypeScript, не трогаем схему БД (кроме выноса периода в настройки), не добавляем аутентификацию |

Порядок фаз обязателен: перенос без изменения поведения → потом исправления. Обратный порядок превращает рефакторинг в «переписали всё сразу», где невозможно отличить регресс от переноса.

---

## 1. Диагноз: что именно сломано

### 1.1. Структурные проблемы

| Проблема | Следствие | Где |
| --- | --- | --- |
| Бэкенд и фронтенд в одном корне | `package.json`, `node_modules/`, `vite.config.js` перемешаны с Python-модулями; нельзя собрать бэкенд отдельно | корень репозитория |
| Python-модули без пакета | Плоские импорты `from textsql import …`, `from metrics import …` работают только при `cwd=корень`; любой перенос ломает всё сразу | `api.py`, `fallback.py`, `tests/*` |
| `core/` — единственный настоящий пакет | Остальные 8 модулей живут на верхнем уровне, границы слоёв видны только по документации | корень |
| `frontend/` — не самостоятельный пакет | Нет своего `package.json`; `vite.config.js` в корне с `root: frontend`; зависимости React и Vite объявлены в корневом манифесте | `package.json`, `vite.config.js` |
| Артефакты и данные в корне | `hr.db` создаётся рядом с `api.py` (`Path(__file__).with_name('hr.db')`) и **хранится в git — 1,7 МБ**, хотя пересоздаётся `build.py`; `dist/` собирается в корень | `api.py:27`, `build.py:5`, `git ls-files hr.db` |
| Разработка зависит от корня | `scripts/dev.js` создаёт `.venv` и ставит зависимости от корневого `requirements.txt`, запускает `uvicorn api:app` из корня | `scripts/dev.js` |

### 1.2. Технический долг, который нужно закрыть попутно

Полный реестр с приоритетами и привязкой к фазам — в разделе 6. Кратко: дублирование SQL-политики безопасности в двух местах, `/overview` ходит в БД мимо `core`, дата `2026-11-30` захардкожена в пяти местах и в SQL-представлении БД, справочники продублированы в четырёх файлах, четыре легаси-модуля не используются (`metrics.py` импортируется в `api.py`, но ни одна его функция не вызывается), `httpx` отсутствует в `requirements.txt`.

---

## 2. Целевая структура

```
sber-neiroslop/
├── AGENTS.md
├── ARCHITECTURE.md
├── REFACTORING.md
├── README.md
├── package.json                  # workspace-корень: только скрипты и workspaces
├── package-lock.json
├── .gitignore
├── .env.example                  # описание всех переменных окружения
│
├── backend/                      # самостоятельный Python-субпроект
│   ├── pyproject.toml            # зависимости, ruff, конфиг тестов
│   ├── requirements.txt          # runtime-зависимости (для dev.js и pip)
│   ├── requirements-dev.txt
│   ├── .env                      # не в git
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py               # создание FastAPI + include_router
│   │   ├── settings.py           # DB_PATH, WEB_DIST, REPORT_END, CA_BUNDLE, лимиты
│   │   ├── schemas.py            # pydantic-модели запросов и ответов
│   │   ├── routers/
│   │   │   ├── ask.py            # POST /ask
│   │   │   ├── refresh.py        # POST /refresh
│   │   │   ├── overview.py       # GET /overview
│   │   │   ├── analytics.py      # GET /analytics
│   │   │   └── static.py         # GET / и /assets
│   │   ├── core/                 # без изменений по смыслу
│   │   │   ├── catalog.py  compiler.py  context.py  diagnostics.py
│   │   │   ├── executor.py  insights.py  llm_intent.py  models.py
│   │   │   ├── presentation.py  service.py
│   │   ├── sql/
│   │   │   ├── llm_sql.py        # бывший textsql.py
│   │   │   └── policy.py         # единая валидация SQL + authorizer
│   │   ├── reference.py          # справочники: предприятия, подразделения, метрики
│   │   └── fallback.py
│   ├── data/
│   │   ├── build.py              # бывший build.py
│   │   └── hr.db                 # не в git
│   ├── certs/
│   │   └── russian_trusted_root_ca_pem.crt   # не в git, *.crt уже игнорируется
│   └── tests/                    # 10 текущих модулей + новые
│
├── frontend/                     # самостоятельный npm-пакет
│   ├── package.json              # react, react-dom, vite
│   ├── vite.config.js            # root: __dirname, outDir: dist
│   ├── index.html
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx               # только композиция экранов
│   │   ├── components/           # ChatPanel, FiltersPanel, HistoryList, OverviewPage …
│   │   ├── lib/                  # api.js, csv.js, format.js, normalize.js
│   │   └── styles/
│   └── dist/                     # не в git
│
└── scripts/
    ├── dev.mjs                   # поднимает venv + uvicorn + vite
    └── smoke.mjs                 # прогон эталонных запросов к живущему API
```

### 2.1. Почему `backend/` и `frontend/`, а не `apps/api`, `apps/web`

| Вариант | Оценка |
| --- | --- |
| **`backend/` + `frontend/`** | Минимум перемещений (фронтенд уже в `frontend/`), ровно два субпроекта, нет лишнего уровня вложенности |
| `apps/api` + `apps/web` | Осмысленно при 3+ приложениях (воркеры, админка); сейчас это два каталога ради двух каталогов |
| `packages/*` + Nx/Turborepo | Инструментарий для JS-монорепо с общими библиотеками; у нас одна JS-часть, окупаемости нет |

Монорепозиторий здесь — это **единый репозиторий с двумя независимыми субпроектами и общими скриптами**, а не турборепо с графом зависимостей.

### 2.2. Границы субпроектов

| Субпроект | Владеет | Не знает о |
| --- | --- | --- |
| `backend/` | БД, SQL, LLM, HTTP-контракт | как устроен React и где лежит `node_modules` |
| `frontend/` | рендер, состояние в `localStorage`, экспорт | устройства БД и промптов |
| корень | скрипты запуска, общая документация, CI | внутренностей обоих субпроектов |

Единственная связь бэкенда и фронтенда — HTTP-контракт `/ask`, `/refresh`, `/overview`, `/analytics` и раздача собранного `frontend/dist` как статики.

---

## 3. Карта переносов

| Сейчас | Станет | Комментарий |
| --- | --- | --- |
| `api.py` | `backend/app/main.py` + `backend/app/routers/*` | Разбивается по эндпоинтам в фазе 2 |
| `core/*.py` | `backend/app/core/*.py` | Логика не меняется; меняются только импорты |
| `textsql.py` | `backend/app/sql/llm_sql.py` | Плюс вынос сертификата в `settings.CA_BUNDLE` |
| `fallback.py` | `backend/app/fallback.py` | |
| `metrics.py`, `planner.py`, `intent.py`, `dialogue.py` | удалить | Легаси; `api.py` импортирует `metrics`, но не вызывает ни одной функции |
| `build.py` | `backend/data/build.py` | Дополнительно: CLI-аргумент `--out` |
| `hr.db` | `backend/data/hr.db` | `git rm --cached` + `.gitignore`: БД воспроизводима `build.py` (seed 42) |
| `tests/` | `backend/tests/` | Правка одного пути до БД |
| `requirements.txt` | `backend/requirements.txt` | Плюс `pyproject.toml` |
| корневой `package.json` | `frontend/package.json` + workspace-корень | Зависимости React/Vite уезжают во фронтенд |
| `vite.config.js` | `frontend/vite.config.js` | `root: __dirname`, `outDir: path.join(__dirname, 'dist')` |
| `frontend/index.html` | `frontend/index.html` | Не меняется |
| `dist/` | `frontend/dist/` | Бэкенд читает через `settings.WEB_DIST` |
| `scripts/dev.js` | `scripts/dev.mjs` | Пути к `.venv`, `backend/requirements.txt`, `backend/`, `frontend/` |
| `.env` | `backend/.env` | Плюс `.env.example` в корне |
| `russian_trusted_root_ca_pem.crt` | `backend/certs/` | Путь через `settings.CA_BUNDLE`, а не «рядом с модулем» |

---

## 4. Ловушки переноса, которые ломают сборку молча

Каждый пункт — реальный путь в коде, а не гипотеза:

1. **`api.py:27–28`** — `DB = Path(__file__).with_name('hr.db')`, `WEB_DIST = Path(__file__).with_name('dist')`. После переноса в `backend/app/` пути указывают внутрь пакета. Заменить на `settings.DB_PATH` и `settings.WEB_DIST` в фазе 1, **до** переноса в `app/`.
2. **`tests/test_service.py:6`** — `DB = Path(__file__).resolve().parents[1] / 'hr.db'`. При переезде `tests/` → `backend/tests/` значение станет `backend/hr.db`, а БД будет в `backend/data/`. Правка одной строки в фазе 1.
3. **`textsql.py:546`** — сертификат ищется как `Path(textsql.__file__).with_name('russian_trusted_root_ca_pem.crt')`, и `tests/test_analytics_integration.py:254` это поведение проверяет. После переноса в `app/sql/` тест упадёт: ожидается `backend/app/sql/russian_trusted_root_ca_pem.crt`. Ввести `settings.CA_BUNDLE` и обновить тест в фазе 2.
4. **`api.py:21`** — `load_dotenv(Path(__file__).with_name('.env'))`. Переезжает вместе с модулем в `backend/.env`.
5. **`fallback.py`** — `from textsql import execute`; при переименовании `textsql` → `app.sql.llm_sql` импорт нужно править синхронно с `api.py` и `tests/`.
6. **`vite.config.js`** — `root: path.resolve(__dirname, 'frontend')`; после переезда в `frontend/` станет `root: __dirname`. Если забыть, Vite будет искать `frontend/frontend/index.html` и упадёт с невнятной ошибкой.
7. **`scripts/dev.js`** — жёстко знает `root/.venv`, `requirements.txt` в корне и `uvicorn api:app` с `cwd: root`. Переписывается целиком на `backend/` и `frontend/`.
8. **`.gitignore`** — `dist/` и `*.crt` матчатся на любой глубине, поэтому переезд артефактов не требует правок; а `hr.db` и `.acl-recovery/` в нём отсутствуют и должны быть добавлены в фазе 0.

---

## 5. Фазы

### Фаза 0. Базовая линия (0,5 дня)

Цель — получить зелёный эталон, с которым сравниваются все последующие фазы.

1. Починить окружение: без рабочей песочницы тесты и сборка не запускаются (сейчас папка проекта принадлежит группе «Администраторы», и DSH не может выдать доступ на запись).
2. `python -m unittest discover -s tests -v` и `npm run build` — зафиксировать результат.
3. Снять эталон контракта: `POST /ask` на трёх запросах (структурный, свободный SQL, уточнение), `GET /overview`, `GET /analytics` — ответы сохранить в `docs/baseline/`.
4. Вывести БД из git: `git rm --cached hr.db`, добавить `hr.db`, `backend/data/*.db`, `.acl-recovery/`, `.pytest_cache/` в `.gitignore`, убрать дубли строк `.venv/` и `.env`. БД воспроизводима `build.py`, поэтому перед тестами её теперь нужно собрать — добавить скрипт `npm run db:build`.

**DoD:** тесты зелёные, сборка проходит, эталонные JSON лежат в репозитории, `.gitignore` без дублей.

### Фаза 1. Каркас монорепозитория (1 день)

Цель — разложить файлы, не меняя ни строки логики.

1. `git mv` всех Python-модулей в `backend/` (кроме `scripts/`), `core/` и `tests/` — целиком. `git mv` сохраняет историю файлов.
2. `git mv requirements.txt backend/requirements.txt`, `git mv build.py backend/data/build.py`; `hr.db` переносится обычным `mv` — после фазы 0 он вне git (иначе `git mv` откажет).
3. `git mv package.json frontend/package.json`, `vite.config.js` → `frontend/`, поправить `root` и `outDir`.
4. Новый корневой `package.json`: `"private": true`, `"workspaces": ["frontend"]`, скрипты `dev`, `build`, `test`, `db:build`.
5. `backend/settings.py` (пока рядом с `api.py`, без пакета `app`) с `DB_PATH`, `WEB_DIST`, `CA_BUNDLE`; заменить `Path(__file__).with_name(...)` в `api.py`, `build.py`, `tests/`.
6. Переписать `scripts/dev.js` → `scripts/dev.mjs`: venv в корне, `pip install -r backend/requirements.txt`, `uvicorn main:app` с `cwd: backend`, Vite с `cwd: frontend`.
7. Бэкенд отдаёт `frontend/dist` (через `settings.WEB_DIST`, переопределяемо переменной `WEB_DIST`).

**DoD:** `npm run dev` поднимает оба сервиса; `cd backend && python -m unittest discover -s tests -v` зелёный; `npm run build` кладёт бандл в `frontend/dist`; `http://127.0.0.1:8000/` отдаёт SPA; контракт совпадает с эталоном фазы 0.

**Откат:** ветка фазы не слита — репозиторий возвращается к предыдущему коммиту одной командой.

### Фаза 2. Пакет `app` и роутеры (1–2 дня)

Цель — развязать транспорт и логику: `api.py` перестаёт быть свалкой из эндпоинтов, SQL, статики и настроек.

1. `backend/app/` с `__init__.py`; `core/` → `app/core/`, `textsql.py` → `app/sql/llm_sql.py`, `fallback.py` → `app/fallback.py`.
2. Переписать импорты: `from core.service import …` → `from app.core.service import …`; `from textsql import …` → `from app.sql.llm_sql import …`.
3. `app/settings.py`: `DB_PATH`, `WEB_DIST`, `REPORT_END`, `CA_BUNDLE`, `MAX_QUESTION_CHARS`, `ALLOWED_ORIGINS`, `RATE_LIMIT`.
4. `app/schemas.py`: `AskRequest`, `AskResponse`, `OverviewResponse`, `AnalyticsResponse` — вынести pydantic-модели из `api.py`.
5. `app/routers/`: `ask.py`, `refresh.py`, `overview.py`, `analytics.py`, `static.py`; `main.py` — `FastAPI()` + `include_router` + подключение статики.
6. `pyproject.toml`: зависимости, `[tool.pytest.ini_options] pythonpath = ["."]`, ruff.
7. Сертификат GigaChat: `settings.CA_BUNDLE` (по умолчанию `backend/certs/russian_trusted_root_ca_pem.crt`, переопределяется переменной), тест интеграции обновляется.

**DoD:** `uvicorn app.main:app` из `backend/`; тесты зелёные; эталонные ответы побайтово совпадают (допустимы отличия только в порядке ключей); в `api.py` не осталось SQL и моделей.

**Риск:** циклические импорты `app.core.service ↔ app.routers`. Лечится тем, что роутеры импортируют только `service`, а `service` не знает о FastAPI. Если цикл всё же возник — `import` внутри функции как временная мера с комментарием.

### Фаза 3. Консолидация правил (2 дня, P0-долг)

Цель — одно правило живёт в одном месте.

| Задача | Было | Станет |
| --- | --- | --- |
| SQL-политика | `textsql.validate_sql` + вложенный authorizer в `textsql.execute` **и** `core.executor.authorize` | `app/sql/policy.py`: `validate_sql()`, `authorize()`, список разрешённых представлений; оба пути импортируют его |
| Справочники | `fallback.py`, `textsql.SCHEMA`, `frontend/src/App.jsx`, `planner.py` | `app/reference.py` — единственный источник; фронтенд получает данные из `/analytics` |
| Граница периода | `2026-11-30` в `api.py`, `core/catalog.py`, `core/service.py`, `core/presentation.py`, промптах, SQL-вью `hr_events` | `settings.REPORT_END` + `catalog.DATA_END` из неё; `build.py` подставляет дату в вью; промпты форматируются из настройки |
| `/overview` | Собственный SQL прямо в `api.py` | `app/overview.py` с тем же доступом к БД, что у `core` |

**DoD:** `grep -r "2026-11-30"` находит одно вхождение (в настройках); добавлены тесты «валидатор и authorizer отклоняют одно и то же» и «справочники в `fallback`, `textsql` и `/analytics` совпадают»; эталон фазы 0 совпадает после смены `REPORT_END` на тестовое значение.

### Фаза 4. Чистка и защита (1–2 дня, P1-долг)

1. Удалить `metrics.py`, `planner.py`, `intent.py`, `dialogue.py` и импорт `from metrics import …` в `api.py` (проверено: ни одна из импортированных функций не вызывается).
2. `httpx` — в `requirements.txt` явно.
3. Middleware: ограничение размера тела, лимит запросов к `/ask` (LLM платная), заголовки безопасности.
4. CORS — по флагу `ALLOWED_ORIGINS`, по умолчанию пусто (локальный запуск).
5. `GET /health` — версия, наличие БД, готовность LLM.
6. `.env.example` в корне со всеми переменными и пустыми значениями.
7. Тест `test_no_legacy_imports.py`: импорт легаси-модуля или прямое `import sqlite3` в роутерах — падение теста.

**DoD:** тесты зелёные; `/ask` при превышении лимита отдаёт 429; эталон совпадает.

### Фаза 5. Фронтенд (2–3 дня, можно параллельно с фазами 3–4)

1. `frontend/src/lib/`: `api.js` (единый клиент, обработка ошибок и таймаутов), `csv.js`, `format.js`, `normalize.js` — вынести из `utils.js`.
2. `frontend/src/components/`: `ChatPanel`, `FiltersPanel`, `HistoryList`, `ResultView`, `OverviewPage`, `AnalyticsPage`, `Chart` — разобрать `App.jsx` (815 строк) и `Results.jsx` (437).
3. Убрать дубли справочников: список предприятий и подразделений приходит из `/analytics`.
4. Сохранить текущий протокол состояния: `localStorage`, ключ `evraz-v2-release`, без серверных сессий.

**DoD:** `npm run build` проходит, бандл не вырос относительно эталона, ручной smoke: вопрос → ответ, уточнение → патч контекста, экспорт CSV/XLS, переключение страниц; поведение совпадает с фазой 0.

### Фаза 6. Автоматизация (0,5–1 день)

1. CI: `ruff check backend`, `python -m unittest discover -s backend/tests`, `npm ci && npm --workspace frontend run build`.
2. `ruff` и `eslint` в режиме предупреждений (не блокировать первый прогон).
3. Обновить `ARCHITECTURE.md` (дерево, пути) и `AGENTS.md` (карта файлов, команды).

**DoD:** CI зелёный на чистом клоне; документация соответствует новой структуре.

---

## 6. Реестр технического долга

| # | Проблема | Риск | Фаза |
| --- | --- | --- | --- |
| 1 | Две независимые SQL-политики безопасности | Правила расходятся → инъекция через «дырявый» путь | 3 |
| 2 | `/overview` мимо `core` | Методика расчёта расходится с `/ask` | 3 |
| 3 | Дата `2026-11-30` в 5 местах + SQL-вью | Период меняется частично, отчёты расходятся | 3 |
| 4 | Справочники в 4 файлах | Новый объект добавляется не везде | 3 |
| 5 | `hr.db` (1,7 МБ) хранится в git | Конфликты и раздувание истории при каждой пересборке БД | 0 |
| 6 | Мёртвый легаси (4 модуля) | Агент правит мёртвый код, думает что чинит продукт | 4 |
| 7 | `httpx` не в `requirements.txt` | Падение при чистой установке | 4 |
| 8 | `api.py` 359 строк, 5 ответственностей | Любая правка трогает транспорт и бизнес-логику | 2 |
| 9 | Нет лимитов на `/ask` | Стоимость LLM, DoS | 4 |
| 10 | Нет CORS и аутентификации | Нельзя вынести наружу | 4 (задел) |
| 11 | Нет миграций и версии схемы | Пересборка БД сносит данные | 6 (проектирование) |
| 12 | `App.jsx` 815 строк | Нельзя править UI без риска регресса | 5 |
| 13 | Дубли в `.gitignore` | Косметика, но путает | 0 |
| 14 | Тесты не покрывают `/overview` и `/analytics` | Обновление дашборда без страховки | 3 |

---

## 7. Риски и их снижение

| Риск | Вероятность | Снижение |
| --- | --- | --- |
| Массовая правка импортов что-то ломает молча | Высокая | Тесты как единственный критерий; импорты правит один коммит на фазу, `grep` по старому имени должен давать ноль |
| Сертификат GigaChat перестаёт находиться | Высокая | `settings.CA_BUNDLE` + обновлённый тест интеграции в той же фазе |
| Тесты зависят от `parents[1]` и `cwd` | Средняя | Фаза 1: один путь к БД; фаза 2: `from app.settings import DB_PATH` |
| Фронтенд и бэкенд разъезжаются по контракту | Средняя | Эталонные JSON фазы 0 + `scripts/smoke.mjs` |
| Работа «по кусочкам» оставляет репозиторий в нерабочем состоянии | Средняя | Правило: каждая фаза — отдельная ветка, сливается только зелёной |
| После `git rm --cached hr.db` тесты падают на отсутствующей БД | Средняя | `npm run db:build` в фазе 0; DoD каждой фазы включает прогон на чистом клоне |
| Окружение разработчика (Windows, права на папку) | Высокая | Починить в фазе 0, иначе все DoD недостижимы |

---

## 8. Что в рефакторинг не входит

- Смена фреймворков и библиотек (FastAPI, React, Vite остаются).
- Переход на TypeScript — отдельное решение после фазы 5.
- Изменение схемы БД, кроме выноса даты периода из SQL-вью.
- Аутентификация и разграничение доступа — только задел (`ALLOWED_ORIGINS`, `/health`).
- Переписывание промптов и логики LLM.
- Менеджер монорепозитория (Nx, Turborepo), Docker, деплой.

---

## 9. Критерии готовности рефакторинга

1. `backend/` и `frontend/` — самостоятельные субпроекты, каждый со своим манифестом зависимостей; из корня ничего не запускается «напрямую».
2. `npm run dev` из корня поднимает оба сервиса; `npm run build` собирает фронтенд; `npm test` прогоняет тесты бэкенда.
3. Все 5 эндпоинтов отвечают как в эталоне фазы 0.
4. `grep` по `2026-11-30` даёт одно вхождение; по `from metrics` — ноль.
5. `git log --follow` показывает историю перенесённых файлов (следствие `git mv`).
6. `ARCHITECTURE.md` и `AGENTS.md` описывают новую структуру.

---

## 10. Порядок выполнения

| Шаг | Ветка | Коммит (сообщение на русском) |
| --- | --- | --- |
| 0 | `trunk/refactor-baseline` | `Зафиксировать эталон поведения перед рефакторингом` |
| 1 | `trunk/monorepo-layout` | `Разнести бэкенд и фронтенд по субпроектам` |
| 2 | `trunk/backend-package` | `Собрать бэкенд в пакет app с роутерами` |
| 3 | `trunk/consolidate-rules` | `Свести SQL-политику, справочники и период в один источник` |
| 4 | `trunk/cleanup-hardening` | `Удалить легаси и ограничить публичные эндпоинты` |
| 5 | `trunk/frontend-structure` | `Разложить фронтенд по компонентам и lib` |
| 6 | `trunk/ci` | `Добавить CI, линтеры и обновить документацию` |

Каждая ветка ответвляется от `main` после слияния предыдущей — чтобы откат фазы не тянул за собой следующие.
