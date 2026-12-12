"""Обзорный дашборд: транспортная обёртка над `app.overview`."""

from fastapi import APIRouter, HTTPException

from app import settings
from app.overview import build_overview
from app.schemas import Profile
from app.semantic.access import profile_scope

router = APIRouter()


@router.get('/overview')
def overview(
    year: int = settings.OFFICIAL_END.year,
    site: str = '',
    department: str = '',
    profile: Profile = 'hr_director',
):
    try:
        access_scope = profile_scope(profile)
        return build_overview(
            year,
            site,
            department,
            access_scope=access_scope,
        )
    except ValueError:
        raise HTTPException(400, 'Unsupported year') from None
