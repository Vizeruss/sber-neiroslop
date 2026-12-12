import re,json,calendar
from datetime import date
from metrics import turnover_plan, METHOD, describe
from app.core.catalog import unavailable_metric_message
START=2023; END=2026
SITES=['НТМК','ЗСМК','Качканарский ГОК']; DEPS=['Производство','Ремонт','Логистика','Администрация','IT']
LABEL={'headcount':'Численность','hire':'Найм','dismissal':'Увольнения','transfer':'Переводы','grade_change':'Изменения грейда','turnover':'Текучесть (%)'}
GROUP={'site':'Предприятие','department':'Подразделение','grade':'Грейд','month':'Месяц','total':'Охват'}
def previous(history):
 for item in reversed(history):
  try:
   r=json.loads(item)
   if isinstance(r.get('metric_spec'),dict): return r['metric_spec'],r
   if r.get('sql'): return None,r
  except (ValueError,TypeError,AttributeError): pass
 return None,{}
def resolve(q,old):
 q=q.lower().replace('ё','е'); s=dict(old or {'metric':'headcount','years':[2026],'group':'total','format':'text','site':None,'department':None,'grade':None})
 if unavailable_metric_message(q): return None
 if re.search(r'откуда|источник|почему.*2015|какие.*данные|что.*умеешь|привет|как.*рассчитыва',q): return {'answer':'Источник — синтетическая SQLite БД. Отчётный период: январь 2023 — ноябрь 2026. Более ранняя история трудоустройства нужна для расчёта численности. Текучесть: все увольнения / среднее численности на конец месяца × 100. Реальных кадровых данных ЕВРАЗ нет.'}
 # Route composite or ranking requests to the LLM before choosing a metric.
 if re.search(r'\bтоп\b|наибольш|наименьш|максим|миним|больше всего|меньше всего|разниц|сальдо|баланс|отсортир|по убыванию|по возрастанию|рейтинг|\b(?:три|пять|десять|первые|последние)\s+подразделен',q): return None
 event_patterns=[r'увольн|увол',r'найм|наня|прием|принят',r'перевод',r'изменени.*грейд']
 if sum(bool(re.search(p,q)) for p in event_patterns)>1 and not re.search(r'текуч|коэффициент увольнен',q): return None
 if re.search(r'максим|миним|больше всего|меньше всего|топ|причин|вывод|почему|средн|процент|дол[яи]',q) and not re.search('текуч',q): return None
 metric=next((m for p,m in [(r'текуч|коэффициент увольнен','turnover'),(r'увольн|увол','dismissal'),(r'найм|наня|прием|принят','hire'),(r'перевод','transfer'),(r'изменени.*грейд','grade_change'),(r'численност|сотрудник|персонал|структур|распределени','headcount')] if re.search(p,q)),None)
 if not metric and not old:return None
 if not metric and not re.search(r'год|20\d\d|график|таблиц|текст|все|всем|весь|теперь|сравн|нтмк|зсмк|гок|подразделен|грейд|месяц',q):return None
 if metric:s['metric']=metric
 years=sorted(set(map(int,re.findall(r'\b20\d\d\b',q))))
 if any(y<START or y>END for y in years):return {'answer':'Доступный отчётный период: 2023–2026 (по 30 ноября 2026).'}
 if years:s['years']=sorted(set(s['years']+years)) if 'сравн' in q and old else years
 if re.search(r'все время|весь период|за все годы',q):s['years']=list(range(START,END+1))
 if re.search(r'динамик|по месяц|помесяч',q):s['group']='month';s['format']='chart'
 for p,g in [(r'по (каждому |всем )?предприяти|на каждом предприятии','site'),(r'подразделени','department'),(r'по грейд','grade'),(r'суммарно|в целом','total')]:
  if re.search(p,q):s['group']=g
 if 'по всем предприятиям' in q:s['site']=None
 for v in SITES:
  if v.lower() in q:s['site']=v
 for v in DEPS:
  if v.lower() in q:s['department']=v
 if 'по всем подразделениям' in q:s['department']=None
 for p,f in [('график|диаграмм','chart'),('таблиц','table'),('текст','text')]:
  if re.search(p,q):s['format']=f
 if not old and s['group'] not in ('total','month') and not re.search('текст|график|диаграмм',q):s['format']='table'
 if 'сравн' in q and len(s['years'])==2 and not re.search(r'таблиц|текст',q):s['format']='chart'
 return s

def plan(s):
 m=s['metric'];g=s['group'];ys=s['years'];fmt=s['format']
 if m=='turnover':
  if g=='month' or len(ys)>2 or (len(ys)>1 and 2026 in ys):raise ValueError('Для текучести выберите один год или два завершённых года и группировку по предприятию, подразделению или грейду.')
  return turnover_plan(s)
 def lit(x):return "'"+str(x).replace("'","''")+"'"
 filters=''.join(' AND '+k+'='+lit(s[k]) for k in ('site','department','grade') if s.get(k))
 if 'departments' in s:
  names=[v for v in s['departments'] if v in DEPS]
  filters += ' AND department IN ('+','.join(map(lit,names))+')' if names else ' AND 1=0'
 def query(y,month=None):
  n=11 if y==2026 else 12; mm=month or n; end=date(y,mm,calendar.monthrange(y,mm)[1]).isoformat(); start=f'{y}-{month:02d}-01' if month else f'{y}-01-01'
  key=lit(f'{y}-{month:02d}') if month else (lit('Все') if g=='total' else g)
  where=f"valid_from<='{end}' AND (valid_to IS NULL OR valid_to>'{end}')" if m=='headcount' else f"event_type='{m}' AND event_date BETWEEN '{start}' AND '{end}'"
  return f'SELECT {key} AS grp, COUNT(*) AS n FROM '+('workforce' if m=='headcount' else 'hr_events')+' WHERE '+where+filters+(' GROUP BY grp' if g not in ('total','month') else '')
 if g=='month':
  # one query per month, grouped in batches to respect SQLite compound limit
  parts=[query(y,i) for y in ys for i in range(1,12 if y==2026 else 13)]
  ctes=[f'p{i} AS ('+' UNION ALL '.join(parts[j:j+12])+')' for i,j in enumerate(range(0,len(parts),12))]
  sql='WITH '+','.join(ctes)+' SELECT grp AS "Месяц", n AS "'+LABEL[m]+'" FROM ('+' UNION ALL '.join('SELECT * FROM p'+str(i) for i in range(len(ctes)))+') ORDER BY grp'
 elif len(ys)==1:sql=f'SELECT grp AS "{GROUP[g]}", n AS "{LABEL[m]}" FROM ({query(ys[0])}) ORDER BY grp'
 else:
  ctes=[f'y{y} AS ({query(y)})' for y in ys]; keys=' UNION '.join(f'SELECT grp FROM y{y}' for y in ys)
  sql='WITH '+','.join(ctes)+', k AS ('+keys+') SELECT k.grp AS "'+GROUP[g]+'", '+','.join(f'COALESCE(y{y}.n,0) AS "{y}"' for y in ys)+' FROM k '+ ' '.join(f'LEFT JOIN y{y} ON k.grp=y{y}.grp' for y in ys)+' ORDER BY k.grp'
 return {'sql':sql,'title':LABEL[m]+' · '+', '.join(map(str,ys))+(' · '+s['site'] if s.get('site') else ''),'format':fmt,'metric_spec':s}
