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
    except __import__('app.access',fromlist=['PolicyDenied']).PolicyDenied as exc:
        raise HTTPException(403,str(exc)) from None
    except ValueError:
        raise HTTPException(400, 'Unsupported year') from None

@router.get('/overview/export/{fmt}')
def export_overview(fmt: str, year: int=settings.OFFICIAL_END.year, site: str='', department: str=''):
    from fastapi import Response
    from app.exporting import csv_bytes,xlsx_bytes
    data=overview(year,site,department)
    report={'columns':['Месяц','Принято','Уволено','Переводы','Численность'],'rows':[[r['month'],r['hire'],r['dismissal'],r['transfer'],r['headcount']] for r in data['trend']]}
    if fmt=='xlsx':return Response(xlsx_bytes(report),media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Cache-Control':'no-store'})
    if fmt=='csv':return Response(csv_bytes(report),media_type='text/csv; charset=utf-8',headers={'Cache-Control':'no-store'})
    raise HTTPException(400,'Недопустимый формат')
