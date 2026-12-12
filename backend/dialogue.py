import re
from planner import SITES
from app.core.catalog import unavailable_metric_message

def blocked(q):
    return bool(re.search(r'\b(?:delete|drop|truncate|insert|update|alter)\b|удали\s+.*(?:баз|сотрудник|запис)|измени\s+.*(?:баз|запис)|удаление\s+всех',q,re.I))

def followup(q,old):
    if unavailable_metric_message(q):return None
    if not old:return None
    q=q.lower().strip().rstrip('.!?').replace('ё','е')
    s=dict(old)
    if re.search(r'вместо\s+текучести',q) and re.search(r'принят|найм',q) and 'этим же подразделениям' in q and s.get('metric')=='turnover' and s.get('group')=='department':
        return {'action':'same_departments_hire','spec':s}
    m=re.fullmatch(r'(?:а\s+)?(?:теперь\s+)?(?:только\s+)?по\s+(.+)',q)
    if m and m[1] in [v.lower() for v in SITES]:s['site']=next(v for v in SITES if v.lower()==m[1])
    elif (m:=re.fullmatch(r'(?:а\s+)?(?:теперь\s+)?за\s+(20\d\d)(?:\s+год[ау]?)?',q)):s['years']=[int(m[1])]
    elif (m:=re.fullmatch(r'оставь\s+(?:только\s+)?(\d+|три|пять|два|две|одну)\s+(?:строк[уи]?|подразделени[яйе])',q)) and s.get('metric')=='turnover':
        n={'три':3,'пять':5,'два':2,'две':2,'одну':1}.get(m[1],int(m[1]) if m[1].isdigit() else 0);s['rank']={'direction':s.get('rank',{}).get('direction','desc') if s.get('rank') else 'desc','limit':n}
    elif re.fullmatch(r'(?:покажи\s+)?(?:эти\s+данные\s+)?(?:в\s+виде\s+)?(?:столбчатой\s+|линейной\s+)?(?:диаграмм[ыау]|график[аом]*|таблиц[ыау]|текстом)',q):s['format']='chart' if re.search('диаграмм|график',q) else 'table' if 'таблиц' in q else 'text'
    else:return None
    if any(not 2023<=y<=2026 for y in s['years']):raise ValueError('Доступный период: 2023–2026.')
    return {**s,'action':'turnover'} if s['metric']=='turnover' else {'action':'structured','spec':s}
