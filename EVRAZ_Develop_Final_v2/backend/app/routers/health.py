"""Состояние сервиса: версия, официальная база, настройка LLM."""

from fastapi import APIRouter

from app import __version__, settings

router = APIRouter()


@router.get('/health')
def health():
    return {
        'status': 'ok',
        'version': __version__,
        'database': settings.OFFICIAL_DB.is_file(),
        'llm_configured': settings.llm_configured(),
        'report_end': settings.OFFICIAL_END.isoformat(),
    }
