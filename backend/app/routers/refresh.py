"""Повторный запуск показателя: проверенный план или свободный SQL.

`metric_spec` семантического слоя содержит метрику, годы, предприятия и
признак группировки; такой показатель пересчитывается только через
параметризованный маршрут `app.semantic.verified.run`. Свободный SQL
выполняется read-only исполнителем семантического слоя с авторизатором.
"""

import logging
import sqlite3

from fastapi import APIRouter, HTTPException

from app import settings
from app.schemas import Refresh
from app.semantic.runtime import result
from app.semantic.verified import NAMES, run

logger = logging.getLogger('uvicorn.error')

router = APIRouter()

VERIFIED_METRICS = {
    'turnover': 'Текучесть',
    'salary': 'Средний оклад',
    'age': 'Средний возраст',
    'movement': 'Принято и уволено',
    'share': 'Доля численности',
}


@router.post('/refresh')
def refresh(body: Refresh):
    try:
        spec = body.metric_spec or {}
        if spec.get('metric') in VERIFIED_METRICS:
            years = spec.get('years', [])
            sites = spec.get('sites', [])
            if not isinstance(years, list) or not isinstance(sites, list):
                raise ValueError('Invalid spec')
            if not years or not all(
                type(year) is int and settings.OFFICIAL_START.year <= year <= settings.OFFICIAL_END.year
                for year in years
            ):
                raise ValueError('Invalid spec')
            if not all(site in NAMES.values() for site in sites):
                raise ValueError('Invalid spec')
            question = (
                VERIFIED_METRICS[spec['metric']] + ' '
                + ' '.join(map(str, years)) + ' '
                + ' '.join(sites)
                + (' по предприятиям' if spec.get('group') else '')
            )
            return run(question)
        return result(body.sql, params=body.parameters)

    except (ValueError, sqlite3.Error):
        logger.warning('SQL rejected')
        raise HTTPException(422, 'SQL rejected') from None
