"""Сводная аналитика за год по официальному синтетическому хранилищу.

Источник — `backend/data/official/hr_synthetic.sqlite`: численность из
`f_hc_month` и `v_org_path`, движение — из `f_move`. Произвольный SQL здесь не
принимается: метрика, разрез и предприятие проверяются по белым спискам.
"""

from fastapi import APIRouter, HTTPException

from app import settings
from app.schemas import Profile
from app.semantic.access import profile_scope
from app.semantic.executor import execute

router = APIRouter()

DIMENSIONS = {
    'site': 'p.ent_name',
    'department': 'p.shop_name',
    'grade': 'h.grade_cd',
}

MOVEMENT_TYPES = {
    'hire': 'HIRE',
    'dismissal': 'TERM',
    'transfer': 'TRANSFER',
}


@router.get('/analytics')
def analytics(
    metric: str = 'headcount',
    year: int = settings.OFFICIAL_END.year,
    site: str = '',
    group: str | None = None,
    profile: Profile = 'hr_director',
):
    access_scope = profile_scope(profile)
    if not settings.OFFICIAL_START.year <= year <= settings.OFFICIAL_END.year:
        raise HTTPException(400, 'Unsupported year')
    if group is not None and group not in DIMENSIONS:
        raise HTTPException(400, 'Unsupported group')

    end = f'{year}-' + ('11-30' if year == settings.OFFICIAL_END.year else '12-31')
    dimension = DIMENSIONS.get(group)

    if metric == 'headcount':
        source = 'f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id'
        condition = 'h.rep_dt=?'
        params = [end]
        aggregate = 'SUM(h.hc)'
    elif metric in MOVEMENT_TYPES:
        if group == 'grade':
            raise HTTPException(400, 'Movement by grade unavailable')
        side = 'ou_from' if metric == 'dismissal' else 'ou_to'
        source = f'f_move m JOIN v_org_path p ON p.ou_id=m.{side}'
        condition = 'm.mv_type=? AND m.mv_dt BETWEEN ? AND ?'
        params = [MOVEMENT_TYPES[metric], f'{year}-01-01', end]
        aggregate = 'COUNT(*)'
    else:
        raise HTTPException(400, 'Unsupported metric')

    if site:
        condition += ' AND p.ent_name=?'
        params.append(site)

    sql = (
        f'SELECT {dimension + " AS " + group + ", " if dimension else ""}'
        f'{aggregate} AS total FROM {source} WHERE {condition}'
        + (f' GROUP BY {dimension} ORDER BY {dimension}' if dimension else '')
    )

    result = execute(sql, params, access_scope=access_scope)

    return {
        'metric': metric,
        'period_end': end,
        'rows': [
            dict(zip(result['columns'], row))
            for row in result['rows']
        ],
        'sql': sql,
        'parameters': params,
        'synthetic': True,
    }
