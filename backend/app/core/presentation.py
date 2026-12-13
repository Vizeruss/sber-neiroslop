"""JSON-ready presentation contract; no database or LLM calls."""
from dataclasses import asdict
from datetime import timedelta

from .catalog import CATALOG, DATA_END
from .insights import analyze, number, summarize

LABELS={'site':'Предприятие','department':'Подразделение','grade':'Грейд','month':'Месяц','year':'Год'}

def present(spec, columns, rows):
    facts=analyze(spec,columns,rows)
    dims=spec.group_by
    last_day=spec.period.end_exclusive-timedelta(days=1)
    annual_comparison='year' in dims and spec.period.start.year!=last_day.year
    records=[{k:v for k,v in zip(columns,r) if k!='scope'} for r in rows]
    fields=[{'field':d,'label':LABELS[d]} for d in dims]+[{'field':m,'label':CATALOG[m][0],'unit':CATALOG[m][1],'method':CATALOG[m][2]} for m in spec.metrics]
    requested=spec.format
    if requested in ('bar','horizontal_bar','line','grouped_bar','pie') and not dims and len(spec.metrics)==1 and len(records)==1:
        dims=('scope',)
        records=[{'scope':'Итого',**records[0]}]
        fields=[{'field':'scope','label':'Показатель'},*fields]
    kind=requested
    warnings=[]
    if kind=='auto':
        kind='text' if not dims else 'grouped_bar' if annual_comparison and any(d!='year' for d in dims) else 'bar' if annual_comparison else 'line' if len(dims)==1 and dims[0] in ('month','year') else 'grouped_bar' if len(dims)==2 else 'horizontal_bar' if spec.sort_metric else 'bar'
    if not records: kind='table'
    if kind=='pie':
        m=spec.metrics[0]
        valid=(len(dims)==1 and dims[0] not in ('month','year') and len(spec.metrics)==1 and m in ('headcount','hires','dismissals','transfers','grade_changes') and spec.limit is None and 1<len(records)<=8 and all(number(r.get(m)) and r[m]>=0 for r in records) and sum(r[m] for r in records)>0)
        if not valid:
            kind='bar'; warnings.append('Круговая диаграмма не подходит для этой выборки.')
    if kind in ('bar','horizontal_bar','line','grouped_bar','pie') and (not dims or len(dims)>2 or len(records)>100):
        kind='table'; warnings.append('Для этой структуры результата используется таблица.')
    if kind=='line' and (len(dims)!=1 or dims[0] not in ('month','year')):
        kind='bar'; warnings.append('Линейный график требует временной группировки.')
    if kind=='grouped_bar' and len(dims)!=2: kind='bar'
    charts=[]
    if kind in ('bar','horizontal_bar','line','grouped_bar','pie'):
        for unit in dict.fromkeys(CATALOG[m][1] for m in spec.metrics):
            metrics=[m for m in spec.metrics if CATALOG[m][1]==unit]
            # Keep series and category values separate; frontend pivots by series_by.
            x=next((d for d in dims if d!='year'),dims[0]) if annual_comparison else dims[0]
            series_by='year' if annual_comparison and x!='year' else dims[1] if len(dims)==2 else None
            chart_rows=sorted(records,key=lambda r:tuple(str(r[d]) for d in dims)) if annual_comparison or kind=='line' else records
            charts.append({'type':kind,'x':x,'series_by':series_by,'unit':unit,'series':[{'field':m,'label':CATALOG[m][0]} for m in metrics],'data':[{k:r.get(k) for k in (*dims,*metrics)} for r in chart_rows]})
    if spec.period.end_exclusive.isoformat()> (DATA_END.fromordinal(DATA_END.toordinal()+1)).isoformat(): warnings.append('Период ограничен последней доступной датой: '+DATA_END.isoformat())
    title=', '.join(CATALOG[m][0] for m in spec.metrics)
    return {'title':title,'period':{'from':spec.period.start.isoformat(),'to_exclusive':spec.period.end_exclusive.isoformat(),'data_end':DATA_END.isoformat()},'filters':asdict(spec.filters),'format':kind,'requested_format':requested,'columns':fields,'data':records,'charts':charts,'facts':facts,'summary':summarize(facts) if spec.include_summary or kind=='text' else '', 'warnings':warnings}
