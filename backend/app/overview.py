"""Обзорный дашборд по официальному синтетическому хранилищу.

Роутер только валидирует параметры и переводит ошибки в HTTP-коды; SQL и
арифметика живут здесь, поэтому дашборд не обходит слой данных. Источник —
`backend/data/official/hr_synthetic.sqlite`: численность из `f_hc_month` и
`v_org_path`, движение — из `f_move`, добровольные увольнения — через
справочник причин `d_term_reason`.
"""

import calendar
from datetime import date

from app import settings
from app.semantic.source import connect


def build_overview(year, site='', department='', access_scope=None):
    if not settings.OFFICIAL_START.year <= year <= settings.OFFICIAL_END.year:
        raise ValueError('unsupported_year')

    end = f'{year}-' + ('11-30' if year == settings.OFFICIAL_END.year else '12-31')
    months = settings.OFFICIAL_END.month if year == settings.OFFICIAL_END.year else 12

    where = ''
    args = []
    for column, value in (('ent_name', site), ('shop_name', department)):
        if value:
            where += f' AND p.{column}=?'
            args.append(value)

    with connect(access_scope=access_scope) as connection:
        trend = []
        voluntary_dismissals = 0

        def movement(kind, side, first, day, voluntary=False):
            sql = (
                f'SELECT COUNT(*) FROM f_move m JOIN v_org_path p ON p.ou_id=m.{side} '
                + ('JOIN d_term_reason r ON r.reason_cd=m.reason_cd ' if voluntary else '')
                + 'WHERE m.mv_type=? AND m.mv_dt BETWEEN ? AND ?'
                + (' AND r.is_vol=1' if voluntary else '')
                + where
            )
            return connection.execute(sql, [kind, first, day, *args]).fetchone()[0]

        for month in range(1, months + 1):
            day = date(year, month, calendar.monthrange(year, month)[1]).isoformat()
            first = f'{year}-{month:02d}-01'
            headcount = connection.execute(
                'SELECT COALESCE(SUM(h.hc), 0) FROM f_hc_month h '
                'JOIN v_org_path p ON p.ou_id=h.ou_id WHERE h.rep_dt=?' + where,
                [day, *args],
            ).fetchone()[0]
            voluntary_dismissals += movement('TERM', 'ou_from', first, day, True)
            trend.append({
                'month': month,
                'headcount': headcount,
                'hire': movement('HIRE', 'ou_to', first, day),
                'dismissal': movement('TERM', 'ou_from', first, day),
                'transfer': movement('TRANSFER', 'ou_to', first, day),
            })

        groups = {
            key: connection.execute(
                f'SELECT {column}, SUM(h.hc) FROM f_hc_month h '
                'JOIN v_org_path p ON p.ou_id=h.ou_id WHERE h.rep_dt=?'
                + where
                + f' GROUP BY {column} ORDER BY 2 DESC',
                [end, *args],
            ).fetchall()
            for key, column in (('department', 'p.shop_name'), ('grade', 'h.grade_cd'))
        }

    average = sum(item['headcount'] for item in trend) / len(trend)

    return {
        'headcount': trend[-1]['headcount'],
        'rate': 100 * voluntary_dismissals / average if average else 0,
        'average': average,
        'trend': trend,
        'groups': groups,
        'deviations': [],
        'period_end': end,
        'synthetic': True,
        **{
            key: sum(item[key] for item in trend)
            for key in ('hire', 'dismissal', 'transfer')
        },
    }
