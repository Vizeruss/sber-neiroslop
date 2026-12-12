import logging
import json
import re
import tempfile
from pathlib import Path

import sqlite3
import calendar
from typing import Literal
from datetime import date

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
try:
    import psycopg
except ImportError:
    psycopg = None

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


class Ask(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000
    )

    history: list[str] = Field(
        default_factory=list,
        max_length=30
    )
    profile: Literal[
        "hr_director",
        "repair_manager",
        "maintenance_manager",
    ] = "hr_director"


class CandidateConnection(BaseModel):
    database_url: str = Field(min_length=1, max_length=4096)
    db_schema: str = Field(default="public", min_length=1, max_length=255, alias="schema")
    table: str = Field(min_length=1, max_length=255)
    id_column: str = Field(min_length=1, max_length=255)
    name_column: str = Field(min_length=1, max_length=255)
    position_column: str = Field(min_length=1, max_length=255)
    fit_column: str = Field(min_length=1, max_length=255)
    limit: int = Field(default=500, ge=1, le=500)


from semantic.runtime import ask as official_ask, result, execute
from semantic.access import profile_scope
from semantic.source import connect

@app.post('/ask')
def ask(body: Ask, response: Response):
    from core.diagnostics import LLMFailure, begin_request, end_request, log_event
    request_id, token = begin_request()
    response.headers['X-Request-ID'] = request_id
    log_event('request_start', route='ask')
    try:
        return official_ask(body.question, body.history, profile=body.profile)
    except LLMFailure as exc:
        log_event('request_error', route='ask', stage=exc.stage, reason=exc.reason)
        from semantic.reserve import fallback_official
        return fallback_official(
            body.question,
            body.history,
            profile=body.profile,
        )
    except Exception as exc:
        log_event('request_error', route='ask', error_type=type(exc).__name__)
        raise HTTPException(503,'Не удалось выполнить аналитический запрос') from None
    finally:
        end_request(token)

@app.post('/candidates/connect')
def candidates_connect(body: CandidateConnection):
    from candidate_db import (
        CandidateQuery,
        fetch_postgres,
        group_candidates,
        validate_postgres_url,
    )

    if psycopg is None:
        raise HTTPException(503, "Установите psycopg для подключения PostgreSQL")
    try:
        validate_postgres_url(body.database_url)
        candidates = fetch_postgres(
            body.database_url,
            CandidateQuery(
                schema=body.db_schema,
                table=body.table,
                id_column=body.id_column,
                name_column=body.name_column,
                position_column=body.position_column,
                fit_column=body.fit_column,
                limit=body.limit,
            )
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    except psycopg.Error as exc:
        logger.warning('Candidate database connection failed: %s', type(exc).__name__)
        raise HTTPException(502, 'Не удалось подключиться к базе пользователей')

    return {
        "users": candidates,
        "groups": group_candidates(candidates),
    }


@app.post('/candidates/upload')
async def candidates_upload(
    file: UploadFile = File(...),
    table: str = Form(...),
    id_column: str = Form(...),
    name_column: str = Form(...),
    position_column: str = Form(...),
    fit_column: str = Form(...),
    limit: int = Form(default=500),
):
    from candidate_db import CandidateQuery, fetch_sqlite, group_candidates

    if not file.filename or Path(file.filename).suffix.lower() not in {
        '.db', '.sqlite', '.sqlite3'
    }:
        raise HTTPException(422, 'Выберите SQLite-файл .db, .sqlite или .sqlite3')
    if not 1 <= limit <= 500:
        raise HTTPException(422, 'Limit must be between 1 and 500')

    temp_file = tempfile.NamedTemporaryFile(
        prefix='candidate-', suffix=Path(file.filename).suffix.lower(), delete=False
    )
    temp_path = Path(temp_file.name)
    try:
        total_size = 0
        with temp_file:
            while chunk := await file.read(1024 * 1024):
                total_size += len(chunk)
                if total_size > 50 * 1024 * 1024:
                    raise HTTPException(413, 'SQLite-файл больше 50 МБ')
                temp_file.write(chunk)

        candidates = fetch_sqlite(
            temp_path,
            CandidateQuery(
                schema='main',
                table=table,
                id_column=id_column,
                name_column=name_column,
                position_column=position_column,
                fit_column=fit_column,
                limit=limit,
            ),
        )
    except sqlite3.Error as exc:
        logger.warning('Candidate SQLite upload failed: %s', exc)
        raise HTTPException(422, 'Не удалось прочитать SQLite-файл или указанные поля')
    finally:
        temp_path.unlink(missing_ok=True)

    return {
        "users": candidates,
        "groups": group_candidates(candidates),
    }


@app.get('/overview')
def overview(
    year:int=2026,
    site:str='',
    department:str='',
    profile:Literal["hr_director","repair_manager","maintenance_manager"]="hr_director",
):
    access_scope = profile_scope(profile)
    if not 2022<=year<=2026: raise HTTPException(400,'Unsupported year')
    end=f'{year}-'+('11-30' if year==2026 else '12-31'); start=f'{year}-01-01'
    where=''; args=[]
    for col,val in [('ent_name',site),('shop_name',department)]:
        if val: where+=f' AND p.{col}=?';args.append(val)
    with connect(access_scope=access_scope) as c:
        trend=[];vol=0
        for m in range(1,12 if year==2026 else 13):
            day=date(year,m,calendar.monthrange(year,m)[1]).isoformat(); first=f'{year}-{m:02d}-01'
            hc=c.execute('SELECT COALESCE(SUM(h.hc),0) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id WHERE h.rep_dt=?'+where,[day,*args]).fetchone()[0]
            def movement(kind,side,voluntary=False):
                return c.execute(f'SELECT COUNT(*) FROM f_move m JOIN v_org_path p ON p.ou_id=m.{side} '+('JOIN d_term_reason r ON r.reason_cd=m.reason_cd ' if voluntary else '')+'WHERE m.mv_type=? AND m.mv_dt BETWEEN ? AND ?'+(' AND r.is_vol=1' if voluntary else '')+where,[kind,first,day,*args]).fetchone()[0]
            vol+=movement('TERM','ou_from',True)
            trend.append(dict(month=m,headcount=hc,hire=movement('HIRE','ou_to'),dismissal=movement('TERM','ou_from'),transfer=movement('TRANSFER','ou_to')))
        groups={k:c.execute(f'SELECT {col},SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id WHERE h.rep_dt=?'+where+f' GROUP BY {col} ORDER BY 2 DESC',[end,*args]).fetchall() for k,col in [('department','p.shop_name'),('grade','h.grade_cd')]}
    avg=sum(t['headcount'] for t in trend)/len(trend)
    return dict(headcount=trend[-1]['headcount'],rate=100*vol/avg if avg else 0,average=avg,trend=trend,groups=groups,deviations=[],period_end=end,synthetic=True,**{k:sum(t[k] for t in trend) for k in ('hire','dismissal','transfer')})

@app.get('/analytics')
def analytics(
    metric:str='headcount',
    year:int=2026,
    site:str='',
    group:str|None=None,
    profile:Literal["hr_director","repair_manager","maintenance_manager"]="hr_director",
):
    access_scope = profile_scope(profile)
    if not 2022<=year<=2026: raise HTTPException(400,'Unsupported year')
    dims={'site':'p.ent_name','department':'p.shop_name','grade':'h.grade_cd'}
    if group and group not in dims: raise HTTPException(400,'Unsupported group')
    end=f'{year}-'+('11-30' if year==2026 else '12-31')
    if metric=='headcount':
        dim=dims.get(group); source='f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id'; where='h.rep_dt=?'; params=[end]; agg='SUM(h.hc)'
    elif metric in ('hire','dismissal','transfer'):
        if group=='grade': raise HTTPException(400,'Movement by grade unavailable')
        dim=dims.get(group); side='ou_from' if metric=='dismissal' else 'ou_to'; source=f'f_move m JOIN v_org_path p ON p.ou_id=m.{side}'; where='m.mv_type=? AND m.mv_dt BETWEEN ? AND ?'; params=[{'hire':'HIRE','dismissal':'TERM','transfer':'TRANSFER'}[metric],f'{year}-01-01',end]; agg='COUNT(*)'
    else: raise HTTPException(400,'Unsupported metric')
    if site: where+=' AND p.ent_name=?';params.append(site)
    sql=f'SELECT {dim+" AS "+group+", " if dim else ""}{agg} AS total FROM {source} WHERE {where}'+(f' GROUP BY {dim} ORDER BY {dim}' if dim else '')
    r=execute(sql,params,access_scope=access_scope)
    return {'metric':metric,'period_end':end,'rows':[dict(zip(r['columns'],row)) for row in r['rows']],'sql':sql,'parameters':params,'synthetic':True}

class Refresh(BaseModel):
    metric_spec:dict|None=None
    parameters:list=Field(default_factory=list,max_length=100)
    sql:str=Field(min_length=1,max_length=12000)
    profile: Literal[
        "hr_director",
        "repair_manager",
        "maintenance_manager",
    ] = "hr_director"

@app.post('/refresh')
def refresh(body:Refresh):
    try:
        access_scope = profile_scope(body.profile)
        spec=body.metric_spec or {}
        if spec.get('metric') in ('turnover','salary','age','movement','share'):
            from semantic.verified import run,NAMES
            names={'turnover':'Текучесть','salary':'Средний оклад','age':'Средний возраст','movement':'Принято и уволено','share':'Доля численности'}
            years=spec.get('years',[]); sites=spec.get('sites',[])
            if not years or not all(type(y) is int and 2022<=y<=2026 for y in years) or not all(x in NAMES.values() for x in sites): raise ValueError('Invalid spec')
            q=names[spec['metric']]+' '+ ' '.join(map(str,years))+' '+ ' '.join(sites)+(' по предприятиям' if spec.get('group') else '')
            return run(q, access_scope=access_scope)
        return result(
            body.sql,
            params=body.parameters,
            access_scope=access_scope,
        )
    except (ValueError,sqlite3.Error): raise HTTPException(422,'SQL rejected')
