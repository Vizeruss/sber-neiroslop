"""Справочные данные для интерфейса из официального хранилища.

Источник истины — база: предприятия (`ent_name`), цехи и управления
(`shop_name`) и грейды (`d_grade`) читаются из
`backend/data/official/hr_synthetic.sqlite`, поэтому фронтенд не хранит
собственные списки.
"""

from fastapi import APIRouter

from app import settings
from app.semantic.source import connect

router = APIRouter()


def _distinct(connection, column):
    return [
        row[0]
        for row in connection.execute(
            f'SELECT DISTINCT {column} FROM v_org_path '
            f'WHERE {column} IS NOT NULL ORDER BY 1'
        )
    ]


@router.get('/meta')
def meta():
    with connect() as connection:
        sites = _distinct(connection, 'ent_name')
        departments = _distinct(connection, 'shop_name')
        grades = [
            str(row[0])
            for row in connection.execute('SELECT grade_cd FROM d_grade ORDER BY grade_cd')
        ]

    return {
        'sites': sites,
        'departments': departments,
        'grades': grades,
        'years': list(range(settings.OFFICIAL_START.year, settings.OFFICIAL_END.year + 1)),
        'report_start': settings.OFFICIAL_START.isoformat(),
        'report_end': settings.OFFICIAL_END.isoformat(),
    }
