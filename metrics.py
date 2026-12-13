from datetime import date
import calendar
import re

METHOD = 'Все увольнения за период / среднее численности на конец каждого месяца × 100. Предварительная методика MVP.'

def turnover_sql(spec):
    year = spec.get('year')
    if type(year) is not int or not 2023 <= year <= 2026:
        raise ValueError('Укажите один год с 2023 по 2026.')
    group = spec.get('group') or 'total'
    if group not in ('total','site','department','grade'):
        raise ValueError('Неподдерживаемая группировка.')
    def literal(v):
        if not isinstance(v,str) or not v or len(v)>100: raise ValueError('Некорректный фильтр.')
        return "'"+v.replace("'","''")+"'"
    filters = ''.join(' AND '+k+'='+literal(spec[k]) for k in ('site','department','grade') if spec.get(k))
    n = 11 if year==2026 else 12
    days = [date(year,m,calendar.monthrange(year,m)[1]).isoformat() for m in range(1,n+1)]
    start, end = f'{year}-01-01', days[-1]
    key = "'Все'" if group=='total' else group
    label = {'total':'Охват','site':'Предприятие','department':'Подразделение','grade':'Грейд'}[group]
    dates = ','.join("('"+d+"')" for d in days)
    return f'''WITH month_ends(day) AS (VALUES {dates}),
    population AS (SELECT {key} AS grp, COUNT(*) AS person_months FROM workforce CROSS JOIN month_ends WHERE valid_from <= day AND (valid_to IS NULL OR valid_to > day){filters} GROUP BY grp),
    departures AS (SELECT {key} AS grp, COUNT(*) AS dismissed FROM hr_events WHERE event_type='dismissal' AND event_date BETWEEN '{start}' AND '{end}'{filters} GROUP BY grp),
    keys AS (SELECT grp FROM population UNION SELECT grp FROM departures)
    SELECT keys.grp AS "{label}", ROUND(COALESCE(person_months,0)*1.0/{n},2) AS "Среднемесячная численность", COALESCE(dismissed,0) AS "Увольнения", ROUND(100.0*COALESCE(dismissed,0)*{n}/NULLIF(person_months,0),2) AS "Текучесть (%)" FROM keys LEFT JOIN population ON keys.grp=population.grp LEFT JOIN departures ON keys.grp=departures.grp ORDER BY keys.grp'''

def describe(result):
    cols, rows = result['columns'], result['rows']
    if not rows: return 'По заданным условиям данных нет.'
    if cols[-1]=='Текучесть (%)':
        return '\n'.join(f'{r[0]}: {r[3]}% (увольнений: {r[2]}, среднемесячная численность: {r[1]}).' if r[3] is not None else f'{r[0]}: коэффициент не определён — нулевая численность.' for r in rows)
    months='январь февраль март апрель май июнь июль август сентябрь октябрь ноябрь декабрь'.split()
    def value(c,v):
        if c.lower()=='месяц' and re.fullmatch(r'0?[1-9]|1[0-2]',str(v)): return months[int(v)-1]
        return str(v) if v is not None else 'нет данных'
    return '\n'.join('; '.join(f'{c}: {value(c,v)}' for c,v in zip(cols,r))+'.' for r in rows[:30]) + ('\nОстальные строки доступны в таблице.' if len(rows)>30 else '')


def resolve_turnover(question, previous=None):
    """Deterministic handling of supported annual turnover follow-ups."""
    q=question.lower().replace('ё','е')
    explicit=bool(re.search(r'текуч|коэффициент\s+увольнен',q))
    follow=bool(re.match(r'\s*(а\s|теперь|сравни|покажи\s+(?:за|по)|за\s+20)',q))
    other=bool(re.search(r'численност|найм|прием|перевод|динамик[ау]\s+увольнен|количество\s+увольнен|сколько\s+увол',q))
    if not explicit and not (previous and follow and not other): return None
    s=dict(previous or {'metric':'turnover','years':[],'group':'total','site':None,'department':None,'grade':None,'format':'table'})
    years=sorted(set(map(int,re.findall(r'\b20\d{2}\b',q))))
    if years: s['years']=sorted(set(s.get('years',[])+years)) if 'сравн' in q else years
    if not s.get('years'): raise ValueError('Укажите год расчёта текучести.')
    if len(s['years'])>2 or any(not 2023<=y<=2026 for y in s['years']): raise ValueError('Укажите один или два года с 2023 по 2026.')
    if len(s['years'])==2 and 2026 in s['years']: raise ValueError('2026 год неполный. Для сопоставления пока выберите два завершённых года.')
    if re.search(r'по\s+месяц|помесяч|квартал|полугод',q): raise ValueError('Пока поддерживается годовая текучесть. Укажите год и группировку.')
    for pattern,group in [(r'по\s+(?:каждому\s+)?предприяти|по\s+всем\s+предприяти','site'),(r'по\s+подразделени','department'),(r'по\s+грейд','grade'),(r'суммарно|в\s+целом','total')]:
        if re.search(pattern,q): s['group']=group
    if 'по всем предприятиям' in q: s['site']=None
    for name in ['НТМК','ЗСМК','Качканарский ГОК']:
        if name.lower() in q: s['site']=name
    for name in ['Производство','Ремонт','Логистика','Администрация','IT']:
        if re.search(r'\b'+re.escape(name.lower())+r'\b',q): s['department']=name
    if 'по всем подразделениям' in q: s['department']=None
    for pattern,fmt in [('график|диаграмм','chart'),('таблиц','table'),('текстом','text')]:
        if re.search(pattern,q): s['format']=fmt
    return s


def turnover_plan(spec):
    years=spec['years']
    if len(years)==1: sql=turnover_sql(dict(spec,year=years[0]))
    else:
        a,b=years
        qa,qb=[turnover_sql(dict(spec,year=y)) for y in years]
        label={'total':'Охват','site':'Предприятие','department':'Подразделение','grade':'Грейд'}[spec['group']]
        sql=f'''WITH a AS ({qa}), b AS ({qb}), keys AS (SELECT "{label}" AS grp FROM a UNION SELECT "{label}" FROM b)
SELECT keys.grp AS "{label}", a."Текучесть (%)" AS "{a}", b."Текучесть (%)" AS "{b}" FROM keys LEFT JOIN a ON keys.grp=a."{label}" LEFT JOIN b ON keys.grp=b."{label}" ORDER BY keys.grp'''
    return {'sql':sql,'title':'Коэффициент текучести кадров — '+ ' и '.join(map(str,years)), 'format':spec['format'],'metric_spec':spec}
