"""Обзорный дашборд: динамика численности, события и отклонения по подразделениям."""

import calendar
import sqlite3
from datetime import date

from fastapi import APIRouter, HTTPException

from app.settings import DB_PATH, REPORT_END, REPORT_START

router = APIRouter()


@router.get('/overview')
def overview(
    year: int = 2026,
    site: str = '',
    department: str = '',
):
    if not REPORT_START.year <= year <= REPORT_END.year:
        raise HTTPException(400, 'Unsupported year')

    months = REPORT_END.month if year == REPORT_END.year else 12

    filters = ''
    args = []

    for key, value in [
        ('site', site),
        ('department', department),
    ]:
        if value:
            filters += f' AND {key}=?'
            args.append(value)

    with sqlite3.connect(
        DB_PATH.as_uri() + '?mode=ro',
        uri=True,
    ) as connection:

        def head(day):
            return connection.execute(
                'SELECT COUNT(*) FROM workforce '
                'WHERE valid_from<=? AND '
                '(valid_to IS NULL OR valid_to>?)'
                + filters,
                [day, day, *args],
            ).fetchone()[0]

        def events(start, end):
            return dict(
                connection.execute(
                    'SELECT event_type, COUNT(*) '
                    'FROM hr_events '
                    'WHERE event_date BETWEEN ? AND ?'
                    + filters
                    + ' GROUP BY event_type',
                    [start, end, *args],
                )
            )

        trend = []

        for month in range(1, months + 1):
            start = date(year, month, 1).isoformat()

            end = date(
                year,
                month,
                calendar.monthrange(year, month)[1],
            ).isoformat()

            period_events = events(start, end)

            trend.append({
                'month': month,
                'headcount': head(end),
                'hire': period_events.get('hire', 0),
                'dismissal': period_events.get('dismissal', 0),
                'transfer': period_events.get('transfer', 0),
            })

        average = sum(t['headcount'] for t in trend) / months

        totals = {
            key: sum(t[key] for t in trend)
            for key in ['hire', 'dismissal', 'transfer']
        }

        rate = 100 * totals['dismissal'] / average if average else 0

        groups = {
            key: connection.execute(
                f'SELECT {key}, COUNT(*) FROM workforce '
                'WHERE valid_from<=? AND '
                '(valid_to IS NULL OR valid_to>?)'
                + filters
                + f' GROUP BY {key} ORDER BY {key}',
                [end, end, *args],
            ).fetchall()
            for key in ['department', 'grade']
        }

        deviations = []

        if not department:
            for name, _ in groups['department']:
                counts = []

                for month in range(1, months + 1):
                    day = date(
                        year,
                        month,
                        calendar.monthrange(year, month)[1],
                    ).isoformat()

                    counts.append(
                        connection.execute(
                            'SELECT COUNT(*) FROM workforce '
                            'WHERE valid_from<=? AND '
                            '(valid_to IS NULL OR valid_to>?)'
                            + filters
                            + ' AND department=?',
                            [day, day, *args, name],
                        ).fetchone()[0]
                    )

                dismissed = connection.execute(
                    "SELECT COUNT(*) FROM hr_events "
                    "WHERE event_type='dismissal' "
                    "AND event_date BETWEEN ? AND ?"
                    + filters
                    + ' AND department=?',
                    [
                        date(year, 1, 1).isoformat(),
                        end,
                        *args,
                        name,
                    ],
                ).fetchone()[0]

                mean = sum(counts) / months

                if mean:
                    department_rate = 100 * dismissed / mean

                    deviations.append({
                        'department': name,
                        'rate': department_rate,
                        'gap': department_rate - rate,
                    })

    return {
        'headcount': trend[-1]['headcount'],
        **totals,
        'rate': rate,
        'average': average,
        'trend': trend,
        'groups': groups,
        'deviations': sorted(deviations, key=lambda item: -item['gap']),
        'period_end': end,
        'synthetic': True,
    }
