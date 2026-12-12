import logging
import json
import re

from pathlib import Path
import sqlite3
import calendar
from typing import Literal
from datetime import date

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from metrics import turnover_sql, describe, METHOD, resolve_turnover, turnover_plan
from textsql import generate, execute, UnsafeQuery, analyze_result
from fallback import fallback

load_dotenv(Path(__file__).with_name(".env"), override=False)


app = FastAPI(title='EVRAZ HR Analytics')
logger = logging.getLogger('uvicorn.error')

DB = Path(__file__).with_name('hr.db')
WEB_DIST = Path(__file__).with_name('dist')

if (WEB_DIST / 'assets').is_dir():
    app.mount(
        '/assets',
        StaticFiles(directory=WEB_DIST / 'assets'),
        name='assets'
    )


@app.get('/')
def home():
    index = WEB_DIST / 'index.html'
    if not index.is_file():
        raise HTTPException(
            503,
            'Frontend is not built. Run npm run dev or npm run build.'
        )
    return FileResponse(index)


@app.get('/analytics')
def analytics(
    metric: Literal[
        'headcount',
        'hire',
        'dismissal',
        'transfer',
        'grade_change'
    ] = 'headcount',
    year: int = 2026,
    site: str | None = None,
    group: Literal[
        'site',
        'department',
        'grade'
    ] | None = None
):
    if not 2023 <= year <= 2026:
        raise HTTPException(400, 'Unsupported year')

    end = min(
        date(year, 12, 31),
        date(2026, 11, 30)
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
        DB.as_uri() + '?mode=ro',
        uri=True
    ) as c:
        c.row_factory = sqlite3.Row
        c.execute('PRAGMA query_only=ON')

        rows = [
            dict(r)
            for r in c.execute(sql, params)
        ]

    return {
        'metric': metric,
        'period_end': end,
        'rows': rows,
        'sql': sql,
        'parameters': params,
        'synthetic': True
    }


class Ask(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000
    )

    history: list[str] = Field(
        default_factory=list,
        max_length=30
    )


@app.post('/ask')
def ask(body: Ask, response: Response):
    from core.service import ask as run_ask
    from core.executor import QueryRejected
    from core.diagnostics import LLMFailure, begin_request, end_request, log_event
    request_id, token = begin_request()
    response.headers['X-Request-ID'] = request_id
    log_event('request_start',route='ask')
    try:
        return run_ask(DB,body.question,body.history)
    except LLMFailure as exc:
        log_event('fallback',route='fallback',stage=exc.stage,reason=exc.reason,outcome='started')
        try:
            result=fallback(body.question)
        except (QueryRejected,UnsafeQuery) as fallback_error:
            log_event('fallback',route='fallback',reason=getattr(fallback_error,'kind',getattr(fallback_error,'code','rejected')),outcome='rejected')
            raise HTTPException(422,'Запрос не удалось безопасно выполнить.') from None
        log_event('fallback',route='fallback',outcome='completed')
        if result.get('clarification'):
            return {'answer':result['clarification'],'mode_source':'fallback'}
        return result
    except (QueryRejected,UnsafeQuery):
        log_event('request_error',route='ask',reason='sql_rejected')
        raise HTTPException(422,'SQL rejected')
    except ValueError:
        log_event('request_error',route='ask',reason='invalid_parameters')
        return {'answer':'Не удалось интерпретировать параметры запроса. Уточните показатель, период и фильтры.'}
    except Exception as exc:
        log_event('request_error',route='ask',reason='unexpected_error',error_type=type(exc).__name__)
        raise HTTPException(503,'LLM unavailable')
    finally:
        end_request(token)


@app.get('/overview')
def overview(
    year: int = 2026,
    site: str = '',
    department: str = ''
):
    if not 2023 <= year <= 2026:
        raise HTTPException(400, 'Unsupported year')

    months = 11 if year == 2026 else 12

    filters = ''
    args = []

    for key, value in [
        ('site', site),
        ('department', department)
    ]:
        if value:
            filters += f' AND {key}=?'
            args.append(value)

    with sqlite3.connect(
        DB.as_uri() + '?mode=ro',
        uri=True
    ) as c:

        def head(day):
            return c.execute(
                'SELECT COUNT(*) FROM workforce '
                'WHERE valid_from<=? AND '
                '(valid_to IS NULL OR valid_to>?)'
                + filters,
                [day, day, *args]
            ).fetchone()[0]

        def events(start, end):
            return dict(
                c.execute(
                    'SELECT event_type, COUNT(*) '
                    'FROM hr_events '
                    'WHERE event_date BETWEEN ? AND ?'
                    + filters
                    + ' GROUP BY event_type',
                    [start, end, *args]
                )
            )

        trend = []

        for m in range(1, months + 1):
            start = date(year, m, 1).isoformat()

            end = date(
                year,
                m,
                calendar.monthrange(year, m)[1]
            ).isoformat()

            e = events(start, end)

            trend.append({
                'month': m,
                'headcount': head(end),
                'hire': e.get('hire', 0),
                'dismissal': e.get('dismissal', 0),
                'transfer': e.get('transfer', 0)
            })

        avg = sum(
            t['headcount'] for t in trend
        ) / months

        totals = {
            k: sum(t[k] for t in trend)
            for k in [
                'hire',
                'dismissal',
                'transfer'
            ]
        }

        rate = (
            100 * totals['dismissal'] / avg
            if avg else 0
        )

        groups = {
            k: c.execute(
                f'SELECT {k}, COUNT(*) FROM workforce '
                'WHERE valid_from<=? AND '
                '(valid_to IS NULL OR valid_to>?)'
                + filters
                + f' GROUP BY {k} ORDER BY {k}',
                [end, end, *args]
            ).fetchall()
            for k in ['department', 'grade']
        }

        deviations = []

        if not department:
            for d, _ in groups['department']:
                counts = []

                for m in range(1, months + 1):
                    day = date(
                        year,
                        m,
                        calendar.monthrange(year, m)[1]
                    ).isoformat()

                    count = c.execute(
                        'SELECT COUNT(*) FROM workforce '
                        'WHERE valid_from<=? AND '
                        '(valid_to IS NULL OR valid_to>?)'
                        + filters
                        + ' AND department=?',
                        [day, day, *args, d]
                    ).fetchone()[0]

                    counts.append(count)

                dismissed = c.execute(
                    "SELECT COUNT(*) FROM hr_events "
                    "WHERE event_type='dismissal' "
                    "AND event_date BETWEEN ? AND ?"
                    + filters
                    + ' AND department=?',
                    [
                        date(year, 1, 1).isoformat(),
                        end,
                        *args,
                        d
                    ]
                ).fetchone()[0]

                mean = sum(counts) / months

                if mean:
                    department_rate = 100 * dismissed / mean

                    deviations.append({
                        'department': d,
                        'rate': department_rate,
                        'gap': department_rate - rate
                    })

    return {
        'headcount': trend[-1]['headcount'],
        **totals,
        'rate': rate,
        'average': avg,
        'trend': trend,
        'groups': groups,
        'deviations': sorted(
            deviations,
            key=lambda x: -x['gap']
        ),
        'period_end': end,
        'synthetic': True
    }


class Refresh(BaseModel):
    metric_spec: dict | None = None
    sql: str = Field(
        min_length=1,
        max_length=12000
    )


@app.post('/refresh')
def refresh(body: Refresh):
    try:
        if body.metric_spec and isinstance(body.metric_spec.get("period"),dict):
            from core.service import decode,run
            return run(DB,decode(body.metric_spec))
        return {
            **execute(body.sql),
            'synthetic': True
        }

    except (UnsafeQuery, ValueError) as exc:
        logger.warning('SQL rejected: %s', type(exc).__name__)
        raise HTTPException(422, 'SQL rejected')
