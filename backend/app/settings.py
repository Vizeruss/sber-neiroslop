"""Пути бэкенда.

Единственное место, где вычисляются пути к базе, собранному фронтенду и
файлу `.env`. Каждый путь переопределяется переменной окружения, поэтому
приложение можно запускать из любого каталога.
"""

import os
from datetime import date
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent

# Граница отчётного периода. Единственное место в бэкенде, где она задана:
# каталог метрик, компилятор, презентация, промпты и сборка БД берут её отсюда.
REPORT_START = date(2023, 1, 1)
REPORT_END = date(2026, 11, 30)


def _path(name, default):
    value = os.getenv(name)
    return Path(value).expanduser().resolve() if value else default


DB_PATH = _path('DB_PATH', BACKEND_DIR / 'data' / 'hr.db')
WEB_DIST = _path('WEB_DIST', PROJECT_ROOT / 'frontend' / 'dist')
ENV_FILE = BACKEND_DIR / '.env'
