"""Состояние сервиса: версия, база, настройка LLM."""

from fastapi import APIRouter

from app import __version__
from app.settings import DB_PATH, REPORT_END, llm_configured

router = APIRouter()


@router.get('/health')
def health():
    return {
        'status': 'ok',
        'version': __version__,
        'database': DB_PATH.is_file(),
        'llm_configured': llm_configured(),
        'report_end': REPORT_END.isoformat(),
    }
