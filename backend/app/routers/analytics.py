"""Сводная аналитика за год: агрегаты по метрике и группировке."""

import sqlite3
from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException

from app.settings import DB_PATH, REPORT_END, REPORT_START

router = APIRouter()

METRICS = Literal[
    'headcount',
    'hire',
    'dismissal',
    'transfer',
    'grade_change',
]

GROUPS = Literal['site', 'department', 'grade']


@router.get('/analytics')
def analytics(
    metric: METRICS = 'headcount',
    year: int = REPORT_END.year,
    site: str | None = None,
    group: GROUPS | None = None,
):
    if not REPORT_START.year <= year <= REPORT_END.year:
        raise HTTPException(400, 'Unsupported year')

    end = min(
        date(year, 12, 31),
        REPORT_END,
    ).isoformat()

    start = date(year, 1, 1).isoformat()

    if metric == 'headcount':
        source = 'workforce'
        where = (
            'valid_from<=? AND '
            '(valid_to IS NULL OR valid_to>?)'
        )
        params = [end, end]

    else:
        source = 'hr_events'
        where = (
            'event_type=? AND '
            'event_date BETWEEN ? AND ?'
        )
        params = [metric, start, end]

    if site:
        where += ' AND site=?'
        params.append(site)

    sql = (
        f'SELECT {group + ", " if group else ""}'
        f'COUNT(*) AS total FROM {source} WHERE {where}'
        + (
            f' GROUP BY {group} ORDER BY {group}'
            if group else ''
        )
        + ' LIMIT 100'
    )

    with sqlite3.connect(
        DB_PATH.as_uri() + '?mode=ro',
        uri=True,
    ) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute('PRAGMA query_only=ON')

        rows = [
            dict(row)
            for row in connection.execute(sql, params)
        ]

    return {
        'metric': metric,
        'period_end': end,
        'rows': rows,
        'sql': sql,
        'parameters': params,
        'synthetic': True,
    }
