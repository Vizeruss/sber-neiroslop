"""Обзорный дашборд: транспортная обёртка над `app.overview`."""

from fastapi import APIRouter, HTTPException

from app import settings
from app.overview import build_overview

router = APIRouter()


@router.get('/overview')
def overview(
    year: int = settings.OFFICIAL_END.year,
    site: str = '',
    department: str = '',
):
    try:
        return build_overview(year, site, department)
    except ValueError:
        raise HTTPException(400, 'Unsupported year') from None
