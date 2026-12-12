import json
import re
from dataclasses import asdict
from datetime import date

from app.agent.diagnostics import LLMFailure, log_event
from app.settings import REPORT_END, REPORT_START

from .compiler import compile_sql
from .context import ContextManager
from .executor import execute_readonly
from .insights import analyze, summarize
from .llm_intent import apply_intent, interpret
from .models import Filters, Period, QuerySpec
from .presentation import present

DEFAULT=QuerySpec(('headcount',),Period.year(REPORT_END.year),include_summary=True)

def annual_turnover_comparison(question):
    normalized=question.lower().replace('ё','е')
    if not re.search(r'текуч|коэффициент\s+увольнен',normalized) or not re.search(r'сравн',normalized):
        return None
    years=sorted(set(map(int,re.findall(r'\b20\d{2}\b',normalized))))
    if len(years)!=2:
        return None
    if any(year<REPORT_START.year or year>REPORT_END.year-1 for year in years):
        return {'answer':f'Для сравнения годовой текучести доступны полные годы с {REPORT_START.year} по {REPORT_END.year-1}. {REPORT_END.year} год неполный.'}
    period=Period(date(years[0],1,1),date(years[1]+1,1,1))
    site_comparison=bool(re.search(r'\bпо\s+(?:(?:всем|каждому|каждым)\s+)?(?:предприяти\w*|площадк\w*|компани\w*)',normalized))
    group_by=('site','year') if site_comparison else ('year',)
    result_format='table' if re.search(r'\bтаблиц\w*',normalized) else 'text' if re.search(r'\bтекст\w*',normalized) else 'auto'
    return {'spec':QuerySpec(('turnover',),period,group_by=group_by,format=result_format)}

def decode(s):
    s=dict(s); p=s.pop('period'); f=s.pop('filters'); s['metrics']=tuple(s['metrics']); s['group_by']=tuple(s['group_by'])
    return QuerySpec(period=Period(date.fromisoformat(p['start']),date.fromisoformat(p['end_exclusive'])),filters=Filters(**{k:None if v is None else tuple(v) for k,v in f.items()}),**s)
def encode(s): return json.loads(json.dumps(asdict(s),default=str))
def domains(db):
    return {k:tuple(str(r[0]) for r in execute_readonly(db,'SELECT DISTINCT '+v+' FROM workforce')[1]) for k,v in [('sites','site'),('departments','department'),('grades','grade')]}
def members(cols,rows):
    return {k:tuple(dict.fromkeys(str(r[cols.index(v)]) for r in rows)) for k,v in [('sites','site'),('departments','department'),('grades','grade')] if v in cols}
def run(db,s):
    sql,params=compile_sql(s); cols,rows=execute_readonly(db,sql,params); p=present(s,cols,rows)
    fields=[f['field'] for f in p['columns']]; data=[[r.get(k) for k in fields] for r in p['data']]
    scope=' / '.join(s.filters.sites) if s.filters.sites else 'По предприятиям' if s.filters.sites is None and 'site' in s.group_by else 'Все предприятия' if s.filters.sites is None else 'Пустая выборка'
    last_available_day=s.period.end_exclusive.fromordinal(s.period.end_exclusive.toordinal()-1)
    last_day=min(last_available_day,REPORT_END)
    title=p['title']+' · '+scope+' · '+s.period.start.isoformat()+' — '+last_day.isoformat()
    log_event('sql_execution', route='metric', outcome='ok')
    return {'columns':[f['label']+(' (%)' if f.get('unit')=='percent' else '') for f in p['columns']], 'rows':data,'sql':sql,'parameters':params,'title':title,'format':p['format'] if p['format'] in ('text','table') else 'chart','presentation':p,'metric_spec':encode(s),'result_members':members(cols,rows),'text_summary':summarize(analyze(s,cols,rows)), 'show_summary':s.include_summary,'synthetic':True,'mode_source':'metric','methodology':'; '.join(f['method'] for f in p['columns'] if 'method' in f)}

def _bounded_text(value,limit):
    return value[:limit] if isinstance(value,str) else None

def _history_context(history,domains):
    from app.sql import llm_sql as textsql
    recent=[]; states=[]; last_metric=None; last_result_members={}
    latest_was_sql=False
    for raw in history[-20:]:
        if not isinstance(raw,str) or len(raw)>25000: continue
        try:
            item=json.loads(raw)
        except (ValueError,TypeError):
            continue
        if not isinstance(item,dict): continue
        message={}
        for key,limit in [('question',2000),('answer',1500),('title',300)]:
            value=_bounded_text(item.get(key),limit)
            if value: message[key]=value
        sql=_bounded_text(item.get('sql'),12000)
        if sql:
            try:
                textsql.validate_sql(sql)
            except (textsql.UnsafeQuery,ValueError):
                sql=None
            if sql: message['sql']=sql
        result_format=item.get('format') or item.get('mode')
        if result_format in {'auto','text','table','chart','bar','line','pie','horizontal_bar','grouped_bar'}:
            message['format']=result_format
        spec=None
        try:
            if isinstance(item.get('metric_spec'),dict):
                spec=decode(item['metric_spec'])
        except (ValueError,KeyError,TypeError,AttributeError):
            spec=None
        if spec is not None:
            message['metric_spec']=encode(spec)
            last_metric=spec
            supplied=item.get('result_members')
            safe_members={}
            if isinstance(supplied,dict):
                for key,allowed in domains.items():
                    values=supplied.get(key)
                    if isinstance(values,(list,tuple)):
                        filtered=tuple(dict.fromkeys(x for x in values if isinstance(x,str) and x in allowed))
                        if filtered: safe_members[key]=filtered
            last_result_members=safe_members
            latest_was_sql=False
            states.append((spec,safe_members))
        elif message.get('sql'):
            latest_was_sql=True
        elif message:
            latest_was_sql=False
        if message:
            recent.append(message)
    recent=recent[-8:]
    if latest_was_sql:
        previous_sql=max(i for i,item in enumerate(recent) if item.get('sql'))
        for i,item in enumerate(recent):
            if i!=previous_sql: item.pop('sql',None)
    else:
        for item in recent: item.pop('sql',None)
    return recent,last_metric,last_result_members,latest_was_sql,states

def _sql_repair_code(exc):
    from app.sql.llm_sql import UnsafeQuery
    if isinstance(exc,UnsafeQuery):
        return {
            'invalid_shape':'invalid_query_shape',
            'invalid_size':'sql_too_long',
            'not_aggregated':'aggregate_required',
        }.get(exc.code)
    from .executor import QueryRejected
    if isinstance(exc,QueryRejected) and exc.kind in {'syntax','schema','timeout','row_limit'}:
        return {
            'syntax':'sql_syntax_or_schema',
            'schema':'sql_syntax_or_schema',
            'timeout':'query_timeout',
            'row_limit':'result_too_many_rows',
        }[exc.kind]
    return None

def _execute_text_sql(db,question,history):
    from app.sql import llm_sql as textsql
    repair=None
    for attempt in range(2):
        generated=textsql.generate(question,history) if repair is None else textsql.generate(question,history,repair=repair)
        try:
            generated=textsql.validate_sql_response(generated)
        except (ValueError,TypeError) as exc:
            log_event('sql_generation',outcome='invalid',attempt=attempt+1,error_type=type(exc).__name__)
            raise LLMFailure('sql','invalid_structure') from None
        clarification=generated['clarification']
        if clarification is not None:
            return {'answer':clarification}
        sql=generated['sql']
        try:
            textsql.validate_sql(sql)
            log_event('sql_validation',outcome='valid',attempt=attempt+1)
            columns,rows=execute_readonly(db,sql,max_rows=100,timeout=2.0)
        except (textsql.UnsafeQuery,ValueError) as exc:
            reason=getattr(exc,'kind',getattr(exc,'code','invalid'))
            log_event('sql_validation',outcome='rejected',attempt=attempt+1,reason=reason)
            repair_code=_sql_repair_code(exc)
            if repair is None and repair_code:
                repair={'code':repair_code,'instruction':'Исправь только синтаксис или агрегацию. Используй лишь разрешённые представления и поля; не расширяй фильтры и не меняй метрику.'}
                log_event('retry',stage='sql',attempt=2,reason=repair_code)
                continue
            if isinstance(exc,textsql.UnsafeQuery) and exc.code not in {'restricted_identifier','forbidden_operation'}:
                raise LLMFailure('sql','invalid_sql') from None
            if getattr(exc,'kind',None)!='security' and repair_code:
                raise LLMFailure('sql','invalid_sql_after_regeneration') from None
            raise
        log_event('sql_execution',route='free_sql',outcome='ok')
        return {'title':generated['title'],'columns':columns,'rows':[list(row) for row in rows],
                'sql':sql,'format':generated['format'],'mode':generated['format'],'mode_source':'llm',
                'methodology':'Агрегированный запрос к семантическим HR-представлениям.',
                'synthetic':True,'show_summary':False}
    raise LLMFailure('sql','regeneration_exhausted') from None

def ask(db,question,history,completion=None):
    comparison=annual_turnover_comparison(question)
    if comparison:
        if 'answer' in comparison:
            log_event('route',route='turnover_comparison')
            return comparison
        log_event('route',route='metric',reason='annual_turnover_comparison')
        return run(db,comparison['spec'])
    ctx=ContextManager(DEFAULT,domains(db)); ctx.defaults=DEFAULT
    ctx.recent_messages,ctx.current,ctx.result_members,ctx.has_sql_history,states=_history_context(history,ctx.domains)
    ctx.history=states[:-1]
    ctx.has_research=ctx.current is not None
    if ctx.current is None: ctx.current=DEFAULT
    intent=interpret(question,ctx,completion)
    if intent['mode'] in ('clarify','unsupported','conversation'):
        log_event('route',route='clarification',mode=intent['mode'])
        return {'answer':intent['message']}
    if intent['mode']=='free_sql':
        log_event('route',route='free_sql')
        return _execute_text_sql(db,question,ctx.recent_messages)
    s=apply_intent(intent,ctx,DEFAULT)
    log_event('route',route='metric',mode=intent['mode'])
    return run(db,s)
