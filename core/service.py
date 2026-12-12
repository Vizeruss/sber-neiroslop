from dataclasses import asdict
from datetime import date
import json
from .models import QuerySpec,Period,Filters
from .context import ContextManager
from .llm_intent import interpret,apply_intent
from .compiler import compile_sql
from .executor import execute_readonly
from .presentation import present
from .insights import analyze,summarize

DEFAULT=QuerySpec(('headcount',),Period.year(2026),include_summary=True)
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
    return {'columns':[f['label']+(' (%)' if f.get('unit')=='percent' else '') for f in p['columns']], 'rows':data,'sql':sql,'parameters':params,'title':p['title']+' · '+(' / '.join(s.filters.sites) if s.filters.sites else 'Все предприятия' if s.filters.sites is None else 'Пустая выборка')+' · '+s.period.start.isoformat()+' — '+min(s.period.end_exclusive.fromordinal(s.period.end_exclusive.toordinal()-1),date(2026,11,30)).isoformat(),'format':p['format'] if p['format'] in ('text','table') else 'chart','presentation':p,'metric_spec':encode(s),'result_members':members(cols,rows),'text_summary':summarize(analyze(s,cols,rows)), 'show_summary':s.include_summary,'synthetic':True,'mode_source':'metric','methodology':'; '.join(f['method'] for f in p['columns'] if 'method' in f)}
def ask(db,question,history,completion=None):
    ctx=ContextManager(DEFAULT,domains(db)); states=[]; ctx.defaults=DEFAULT; ctx.recent_messages=[]
    for raw in history:
        try:
            h=json.loads(raw); ctx.recent_messages.append({k:str(h[k])[:1500] for k in ('question','answer','title') if h.get(k)}); s=decode(h['metric_spec']); states.append((s,h.get('result_members') or {}))
        except (ValueError,KeyError,TypeError,AttributeError): continue
    if states:
        ctx.current,ctx.result_members=states[-1]; ctx.history=states[:-1]
    ctx.has_research=bool(states); ctx.recent_messages=ctx.recent_messages[-8:]
    intent=interpret(question,ctx,completion)
    if intent['mode'] in ('clarify','unsupported','conversation'): return {'answer':intent['message']}
    if intent['mode']=='free_sql':
        from textsql import generate,validate_sql
        generated=generate(question,ctx.recent_messages)
        if not isinstance(generated,dict): raise ValueError('Некорректный ответ Text-to-SQL')
        clarification=generated.get('clarification')
        if clarification is not None:
            if not isinstance(clarification,str) or not clarification.strip() or generated.get('sql') is not None:
                raise ValueError('Некорректный ответ Text-to-SQL')
            return {'answer':clarification.strip()}
        sql=generated.get('sql')
        validate_sql(sql)
        title=generated.get('title')
        result_format=generated.get('format')
        if not isinstance(title,str) or not title.strip() or result_format not in {'text','table','chart'}:
            raise ValueError('Некорректный ответ Text-to-SQL')
        columns,rows=execute_readonly(db,sql,max_rows=100,timeout=2.0)
        return {'title':title.strip(),'columns':columns,'rows':[list(row) for row in rows],
                'sql':sql,'format':result_format,'mode':result_format,'mode_source':'llm',
                'methodology':'Агрегированный запрос к семантическим HR-представлениям.',
                'synthetic':True,'show_summary':False}
    s=apply_intent(intent,ctx,DEFAULT)
    return run(db,s)
