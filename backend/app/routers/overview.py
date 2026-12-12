"""Обзорный дашборд: транспортная обёртка над `app.overview`."""

from fastapi import APIRouter, HTTPException

from app.overview import build_overview
from app.settings import DB_PATH, REPORT_END

router = APIRouter()


@router.get('/overview')
def overview(
    year: int = REPORT_END.year,
    site: str = '',
    department: str = '',
):
    try:
        return build_overview(DB_PATH, year, site, department)
    except ValueError:
        raise HTTPException(400, 'Unsupported year') from None
