"""Справочные данные для интерфейса: предприятия, подразделения, грейды, годы."""

from fastapi import APIRouter

from app.core.service import domains
from app.settings import DB_PATH, REPORT_END, REPORT_START

router = APIRouter()


@router.get('/meta')
def meta():
    values = domains(DB_PATH)
    return {
        'sites': list(values['sites']),
        'departments': list(values['departments']),
        'grades': list(values['grades']),
        'years': list(range(REPORT_START.year, REPORT_END.year + 1)),
        'report_start': REPORT_START.isoformat(),
        'report_end': REPORT_END.isoformat(),
    }
