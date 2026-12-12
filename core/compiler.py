from datetime import timedelta,date
import calendar
from .catalog import DATA_START,DATA_END,EVENTS
from .models import QuerySpec

def compile_sql(spec:QuerySpec):
    start=spec.period.start; end=min(spec.period.end_exclusive,DATA_END+timedelta(days=1))
    if start<DATA_START or start>=end: raise ValueError('Период вне доступных данных')
    dims=spec.group_by; spatial=[d for d in dims if d not in ('month','year')]; temporal=[d for d in dims if d in ('month','year')]
    if len(temporal)>1: raise ValueError('Выберите месяц или год')
    params={'start':start.isoformat(),'end':end.isoformat()}
    clauses=[]
    for field,col in [('sites','site'),('departments','department'),('grades','grade')]:
        vals=getattr(spec.filters,field)
        if vals is None: continue
        if not vals: clauses.append('0=1'); continue
        names=[]
        for i,v in enumerate(vals):
            key=f'{field}{i}'; params[key]=v; names.append(':'+key)
        clauses.append(f'{col} IN ({",".join(names)})')
    filt=' AND '+ ' AND '.join(clauses) if clauses else ''
    # Month-end snapshots; partial months are excluded for average/turnover.
    days=[]; cursor=date(start.year,start.month,1)
    while cursor<end:
        last=date(cursor.year,cursor.month,calendar.monthrange(cursor.year,cursor.month)[1]); nxt=last+timedelta(days=1)
        if cursor>=start and nxt<=end: days.append(last)
        cursor=nxt
    avg=bool(set(spec.metrics)&{'average_headcount','turnover'})
    if avg and (not days or start.day!=1 or end.day!=1): raise ValueError('Для средней численности и текучести нужны полные месяцы')
    time=temporal[0] if temporal else None
    def bucket(expr): return f'substr({expr},1,{7 if time=="month" else 4})'
    def keys(expr): return ', '.join([bucket(expr)+' AS '+d if d==time else d for d in dims]) or "'all' AS scope"
    cols=list(dims) or ['scope']; group=', '.join(cols)
    ctes=[]
    eventcols=', '.join(f"SUM(CASE WHEN event_type='{v}' THEN 1 ELSE 0 END) AS {k}" for k,v in EVENTS.items())
    ctes.append(f'ev AS (SELECT {keys("event_date")}, {eventcols} FROM hr_events WHERE event_date>=:start AND event_date<:end{filt} GROUP BY {group})')
    # Snapshot dates for headcount, including partial final month.
    snaps=sorted(set(days+[end-timedelta(days=1)]))
    if not time: snaps=[snaps[-1]]
    elif time=='year': snaps=list({d.year:d for d in snaps}.values())
    def dates_cte(name,dates):
        names=[]
        for i,d in enumerate(dates):
            k=f'{name}{i}'; params[k]=d.isoformat(); names.append('(:'+k+')')
        return f'{name}(day) AS (VALUES '+','.join(names)+')'
    ctes.append(dates_cte('snap',snaps))
    ctes.append(f'pop AS (SELECT {keys("day")}, COUNT(DISTINCT employee_id) AS headcount FROM workforce CROSS JOIN snap WHERE valid_from<=day AND (valid_to IS NULL OR valid_to>day){filt} GROUP BY {group})')
    if avg:
        ctes.append(dates_cte('months',days))
        denom=f'(SELECT COUNT(*) FROM months m WHERE {bucket("m.day")}=p.{time})' if time else '(SELECT COUNT(*) FROM months)'
        ctes.append(f'person_days AS (SELECT {keys("day")}, day, COUNT(DISTINCT employee_id) AS n FROM workforce CROSS JOIN months WHERE valid_from<=day AND (valid_to IS NULL OR valid_to>day){filt} GROUP BY {group}, day)')
        ctes.append(f'avgpop AS (SELECT {group}, SUM(n)*1.0/{denom} AS average_headcount FROM person_days p GROUP BY {group})')
    sources=['ev','pop']+(['avgpop'] if avg else [])
    ctes.append('keys AS ('+' UNION '.join(f'SELECT {group} FROM {s}' for s in sources)+(" UNION SELECT 'all'" if not dims else '')+')')
    expressions={k:f'COALESCE(ev.{k},0)' for k in EVENTS}
    expressions.update(headcount='COALESCE(pop.headcount,0)',average_headcount='COALESCE(avgpop.average_headcount,0)',turnover='100.0*COALESCE(ev.dismissals,0)/NULLIF(avgpop.average_headcount,0)',net_hiring='COALESCE(ev.hires,0)-COALESCE(ev.dismissals,0)')
    select=', '.join([f'keys.{c}' for c in cols]+[f'{expressions[m]} AS {m}' for m in spec.metrics])
    sql='WITH '+',\n'.join(ctes)+'\nSELECT '+select+' FROM keys '+ ' '.join(f'LEFT JOIN {s} USING ({group})' for s in sources)
    sql+=' ORDER BY '+(spec.sort_metric+(' DESC' if spec.descending else ' ASC')+', ' if spec.sort_metric else '')+group
    if spec.limit is not None: sql+=' LIMIT :limit'; params['limit']=spec.limit
    return sql,params
