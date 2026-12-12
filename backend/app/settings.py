"""Настройки бэкенда.

Единственное место, где вычисляются пути к базам, собранному фронтенду и
сертификату, заданы границы отчётных периодов и лимиты запросов. Каждый путь
и лимит переопределяется переменной окружения, поэтому приложение можно
запускать из любого каталога.

В проекте две базы:

* `hr.db` — компактная синтетическая БД представлений `workforce`/`hr_events`,
  которую пересоздаёт `backend/data/build.py`; её использует старый
  структурированный путь (`app.core.service`) и его тесты;
* официальный синтетический датасет кейса `hr_synthetic.sqlite` в
  `backend/data/official/` — источник продакшн-аналитики семантического слоя
  `app.semantic` (6 предприятий, данные с 01.2022 по 30.11.2026).
"""

import os
from datetime import date
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent

# Граница отчётного периода: каталог метрик, компилятор, презентация, промпты
# и сборка БД берут даты отсюда.
REPORT_START = date(2023, 1, 1)
REPORT_END = date(2026, 11, 30)

# Границы официального датасета: снимки численности начинаются в январе 2022,
# последний закрытый месяц — ноябрь 2026. Семантический слой принимает годы
# из этого диапазона.
OFFICIAL_START = date(2022, 1, 1)
OFFICIAL_END = REPORT_END


def _path(name, default):
    value = os.getenv(name)
    return Path(value).expanduser().resolve() if value else default


def _integer(name, default):
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


DB_PATH = _path('DB_PATH', BACKEND_DIR / 'data' / 'hr.db')
OFFICIAL_DIR = _path('OFFICIAL_DIR', BACKEND_DIR / 'data' / 'official')
OFFICIAL_DB = _path('OFFICIAL_DB', OFFICIAL_DIR / 'hr_synthetic.sqlite')
WEB_DIST = _path('WEB_DIST', PROJECT_ROOT / 'frontend' / 'dist')
ENV_FILE = BACKEND_DIR / '.env'
CA_BUNDLE = _path(
    'GIGACHAT_CA_BUNDLE',
    BACKEND_DIR / 'certs' / 'russian_trusted_root_ca_pem.crt',
)

# Ограничения публичных эндпоинтов.
MAX_BODY_BYTES = _integer('MAX_BODY_BYTES', 1_000_000)
RATE_LIMIT_PER_MINUTE = _integer('RATE_LIMIT_PER_MINUTE', 60)


def llm_configured():
    """Готова ли LLM к реальным запросам (без сетевой проверки)."""
    provider = (os.getenv('LLM_PROVIDER') or 'gigachat').strip().lower()
    if provider == 'gemini':
        return bool(os.getenv('GEMINI_API_KEY') and os.getenv('GEMINI_MODEL'))
    credentials = os.getenv('GIGACHAT_CREDENTIALS') or os.getenv('GIGACHAT_AUTH_KEY')
    return bool(credentials) and CA_BUNDLE.is_file()
