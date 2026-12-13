"""Server-owned report templates, not client-supplied SQL or intent objects."""
import calendar
import copy
from datetime import date
from app.access import check_intent, scope, PolicyDenied
from app.agent.tools.intent import resolve_entities
from app.agent.tools.coverage import issue
from app.semantic.source import catalog

ORIGINAL = '__original__'
ALL = 'все предприятия'
DIRECTION = {'ремонте':'REPAIR','обслуживании':'SERV'}


def department_choices():
    return {o['ou_name'] for o in catalog()['organization'] if o['ou_lvl']==2 or
            (o['ou_lvl']>=3 and (scope()=='ALL' or o['ou_type']==scope()))} | {ALL} | (set(DIRECTION) if scope()=='ALL' else {k for k,v in DIRECTION.items() if v==scope()})


def initial_department(spec):
    entities=spec.get('entities',[])
    direction=spec.get('organizational_type')
    if len(entities)==1 and not direction and entities[0]['name'] in department_choices():return entities[0]['name']
    if not entities and direction:
        return next((k for k,v in DIRECTION.items() if v==direction),ORIGINAL)
    if not entities and not direction:return ALL
    return ORIGINAL


def anchor_year(spec):
    years=spec.get('period',{}).get('years',[])
    if years:return max(years)
    from datetime import timedelta
    return (date.fromisoformat(spec['period']['end_exclusive'])-timedelta(days=1)).year


def checked_source(question,spec):
    if not isinstance(spec,dict) or not spec.get('supported') or not spec.get('period'):
        raise PolicyDenied('Невозможно сохранить этот отчёт как шаблон.')
    error=issue(question,spec)
    if error:raise PolicyDenied(error[0])
    check_intent(spec)


def _shift(value,delta):
    d=date.fromisoformat(value);y=d.year+delta
    return date(y,d.month,min(d.day,calendar.monthrange(y,d.month)[1])).isoformat()


def parameters(spec, department, year):
    result=copy.deepcopy(spec)
    for key in ('comparison_dates','snapshot_date','result_columns'):
        result.pop(key,None)
    result['followup']=False
    result['clarification']=None
    if department != ORIGINAL and department not in department_choices():
        raise PolicyDenied('Выберите подразделение из доступного справочника.')
    # The unchanged selection keeps every original org constraint. Changing it
    # replaces only the organization selection, not metric, grain or other filters.
    if department not in (ORIGINAL,initial_department(spec)):
        result['entities']=[];result['sites']=[];result['organizational_type']=None
        if department in DIRECTION:result['organizational_type']=DIRECTION[department]
        elif department != ALL:
            entities,clarification=resolve_entities(department)
            if clarification or not entities:
                raise PolicyDenied(clarification or 'Не удалось определить подразделение.')
            # Select the actual named organization, retaining historical versions.
            exact=[e for e in entities if e.name==department]
            if not exact:raise PolicyDenied('Выберите точное название подразделения.')
            result['entities']=[{'level':e.level,'name':e.name,'ou_type':e.ou_type,'ids':list(e.ids),'enterprise':e.enterprise,'division':e.division} for e in exact]
            result['sites']=[e.name for e in exact if e.level==2]
    period=result['period'];delta=year-anchor_year(spec)
    if delta:
        if period['kind']=='default_snapshot':
            period.update(start=f'{year}-01-01',end_exclusive=f'{year+1}-01-01',kind='year',years=[year],explicit=True)
        else:
            period['start']=_shift(period['start'],delta)
            period['end_exclusive']=_shift(period['end_exclusive'],delta)
            period['years']=[y+delta for y in period.get('years',[])]
            period['explicit']=True
        result['years']=list(period.get('years',[]))
    if period['start']<'2022-01-01' or period['start']>'2026-11-30' or any(y<2022 or y>2026 for y in period.get('years',[])):
        raise PolicyDenied('Выбранный период выходит за доступные данные (2022–2026).')
    check_intent(result)
    return result
