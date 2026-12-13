"""Persistent product telemetry and aggregate-only report registry."""
import os, sqlite3, time, math, statistics, uuid, json
from contextvars import ContextVar
from contextlib import contextmanager, closing
from app import settings
from app.access import profile, scope, POLICY_VERSION
from app.semantic.source import database_path

current = ContextVar('usage', default=None)
# Commercial comparison only, not the current provider's billing tariff.
# Cloud.ru GigaChat Ultra (model analogue), RUB per million, incl. VAT.
ESTIMATE_INPUT = 96.2214
ESTIMATE_OUTPUT = 288.6032
ESTIMATE_SOURCE = 'https://cloud.ru/documents/tariffs/evolution/foundation-models'
ESTIMATE_LABEL = 'GigaChat Ultra (Cloud.ru, модель-аналог)'
ESTIMATE_DATE = '2026-12-13'


def version():
    p=database_path().resolve();s=p.stat()
    return f'{POLICY_VERSION}:{p}:{s.st_size}:{s.st_mtime_ns}'

@contextmanager
def db():
    path=settings.DIALOGS_DB.with_name('usage_v3.db'); path.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(path,timeout=10)) as c, c:
        c.execute('''CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY,stamp REAL,role TEXT,scope TEXT,topic TEXT,latency REAL,hit INTEGER,calls INTEGER,tokens INTEGER,cost REAL,success INTEGER,reason TEXT,correct INTEGER,client_latency REAL)''')
        columns={r[1] for r in c.execute('PRAGMA table_info(events)')}
        for name, kind in (('client_latency','REAL'),('prompt_tokens','INTEGER'),('completion_tokens','INTEGER')):
            if name not in columns:
                try:c.execute(f'ALTER TABLE events ADD COLUMN {name} {kind}')
                except sqlite3.OperationalError as exc:
                    if 'duplicate column name' not in str(exc).lower():raise
        c.execute('''CREATE TABLE IF NOT EXISTS reports(id TEXT PRIMARY KEY,role TEXT,scope TEXT,version TEXT,stamp REAL,result TEXT,question TEXT,history TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS favorites(id TEXT PRIMARY KEY,role TEXT,scope TEXT,title TEXT,template TEXT,department TEXT,period INTEGER)''')
        columns={r[1] for r in c.execute('PRAGMA table_info(favorites)')}
        for name in ('spec','question'):
            if name not in columns:
                try:c.execute(f'ALTER TABLE favorites ADD COLUMN {name} TEXT')
                except sqlite3.OperationalError as exc:
                    if 'duplicate column name' not in str(exc).lower():raise
        yield c

def model_call():
    item=current.get()
    if item is not None: item['calls']+=1

def model_usage(usage):
    item=current.get()
    if item is None:return
    def count(name):
        value=usage.get(name) if isinstance(usage,dict) else getattr(usage,name,None)
        return value if isinstance(value,int) and not isinstance(value,bool) and value>=0 else None
    n=count('total_tokens'); prompt=count('prompt_tokens'); completion=count('completion_tokens')
    item['usage_responses']+=1
    if n is None:
        item['unknown']=True;return
    item['tokens']+=n
    if prompt is None or completion is None or prompt+completion!=n:
        item['split_unknown']=True;return
    item['prompt_tokens']+=prompt
    item['completion_tokens']+=completion


def estimate_usage(rows):
    """Rows: total, prompt, completion. Missing totals are excluded, never invented."""
    known=exact=prompt=completion=unsplit=0
    for total, inp, out in rows:
        if total is None:continue
        known+=1
        if total==0 or (inp is not None and out is not None and inp+out==total):
            exact+=1;prompt+=inp or 0;completion+=out or 0
        else:unsplit+=total
    base=(prompt*ESTIMATE_INPUT+completion*ESTIMATE_OUTPUT)/1_000_000
    return {'known_count':known,'split_count':exact,'prompt_tokens':prompt,'completion_tokens':completion,
            'unsplit_tokens':unsplit,'known_tokens':prompt+completion+unsplit,
            'min_rub':(base+unsplit*ESTIMATE_INPUT/1_000_000) if known else None,
            'max_rub':(base+unsplit*ESTIMATE_OUTPUT/1_000_000) if known else None,
            'input_per_million':ESTIMATE_INPUT,'output_per_million':ESTIMATE_OUTPUT,
            'model':ESTIMATE_LABEL,'source':ESTIMATE_SOURCE,'as_of':ESTIMATE_DATE}

def record(question, handler, history=()):
    started=time.perf_counter(); item={'calls':0,'tokens':0,'unknown':False,'usage_responses':0,'split_unknown':False,'prompt_tokens':0,'completion_tokens':0,'hit':0,'topic':'other','reason':None}; token=current.set(item)
    ident=str(uuid.uuid4()); success=False; response={}
    try:
        response=handler(); success='rows' in response
    finally:
        current.reset(token)
        elapsed=time.perf_counter()-started
        tokens=None if item['unknown'] or item['calls']!=item['usage_responses'] else item['tokens']
        split_known=tokens is not None and not item['split_unknown']
        prompt=item['prompt_tokens'] if split_known else None
        completion=item['completion_tokens'] if split_known else None
        tariff=configured_tariff()
        cost=0.0 if not item['calls'] else tokens*tariff/1000 if tariff is not None and tokens is not None else None
        response.update(usage_id=ident,latency_seconds=round(elapsed,4),model_calls=item['calls'],tokens=tokens,cost_rub=cost,prompt_tokens=prompt,completion_tokens=completion)
        with db() as c:
            c.execute('INSERT INTO events(id,stamp,role,scope,topic,latency,hit,calls,tokens,cost,success,reason,correct,prompt_tokens,completion_tokens) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(ident,time.time(),profile.get(),scope(),item['topic'],elapsed,item['hit'],item['calls'],tokens,cost,int(success),item['reason'] or (None if success else 'clarification_or_refusal'),None,prompt,completion))
            if success:
                c.execute('INSERT INTO reports VALUES(?,?,?,?,?,?,?,?)',(ident,profile.get(),scope(),version(),time.time(),json.dumps(response,ensure_ascii=False),question,json.dumps(list(history)[-12:],ensure_ascii=False)))
    return response

def get_report(ident):
    with db() as c:
        row=c.execute('SELECT result,question,history FROM reports WHERE id=? AND role=? AND scope=? AND version=?',(ident,profile.get(),scope(),version())).fetchone()
    return (json.loads(row[0]),row[1],json.loads(row[2])) if row else None

def list_reports():
    with db() as c:
        rows=c.execute('SELECT result,question,stamp FROM reports WHERE role=? AND scope=? AND version=? ORDER BY stamp DESC LIMIT 200',(profile.get(),scope(),version())).fetchall()
    from datetime import datetime,timezone
    return [{**json.loads(r[0]),'question':r[1],'created':datetime.fromtimestamp(r[2],timezone.utc).isoformat()} for r in rows]

def configured_tariff():
    try:
        value=float(os.getenv('GIGACHAT_RUB_PER_1000_TOKENS',''))
        return value if math.isfinite(value) and value>=0 else None
    except (ValueError,TypeError):return None

def configured_limit():
    try:
        value=float(os.getenv('GIGACHAT_MAX_COST_RUB',''))
        return value if math.isfinite(value) and value>=0 else None
    except (ValueError,TypeError):return None

def stats():
    with db() as c:
        rows=c.execute('SELECT topic,COALESCE(client_latency,latency),hit,calls,tokens,cost,success,reason,correct,client_latency,prompt_tokens,completion_tokens FROM events').fetchall()
        recent=c.execute('''SELECT e.id,e.topic,COALESCE(e.client_latency,e.latency),e.hit,e.calls,e.tokens,e.cost,e.success,e.reason,e.correct,r.result,r.question FROM events e LEFT JOIN reports r ON r.id=e.id AND r.role=? AND r.scope=? AND r.version=? ORDER BY e.stamp DESC LIMIT 20''',(profile.get(),scope(),version())).fetchall()
    from app.secure_service import safe_stored_text
    details=[]
    for r in recent:
        item=dict(zip(('id','topic','latency','hit','calls','tokens','cost','success','reason','correct'),r[:10]))
        if r[10]:
            report=json.loads(r[10]);item.update(question=safe_stored_text(r[11]),result_title=report.get('title'),result_summary=report.get('text_summary'))
        details.append(item)
    n=len(rows); lat=sorted(r[1] for r in rows); checked=[r[8] for r in rows if r[8] is not None]
    from collections import Counter
    return {'commercial_estimate':estimate_usage([(r[4],r[10],r[11]) for r in rows]),'questions':n,'client_measured':sum(r[9] is not None for r in rows),'p50':statistics.median(lat) if lat else None,'p95':lat[math.ceil(.95*n)-1] if n else None,'cache_hits':sum(r[2] for r in rows),'model_calls':sum(r[3] for r in rows),'tokens':sum(r[4] for r in rows) if all(r[4] is not None for r in rows) else None,'cost_rub':sum(r[5] for r in rows) if all(r[5] is not None for r in rows) else None,'successes':sum(r[6] for r in rows),'checked':len(checked),'correct':sum(checked),'correct_rate':sum(checked)/len(checked) if checked else None,'topics':dict(Counter(r[0] for r in rows)),'refusals':dict(Counter(r[7] for r in rows if r[7])),'within_10s':sum(x<=10 for x in lat),'recent':details,'tariff_rub_per_1000':configured_tariff(),'cost_limit_rub':configured_limit(),'cost_known_count':sum(r[5] is not None for r in rows),'known_cost_rub':sum(r[5] for r in rows if r[5] is not None)}

def assess(id,correct):
    with db() as c:
        return c.execute('UPDATE events SET correct=? WHERE id=? AND success=1 AND id IN (SELECT id FROM reports WHERE role=? AND scope=? AND version=?)',(int(correct),id,profile.get(),scope(),version())).rowcount


def client_latency(id,seconds):
    with db() as c:
        return c.execute('UPDATE events SET client_latency=? WHERE id=? AND role=? AND scope=? AND client_latency IS NULL',(seconds,id,profile.get(),scope())).rowcount
