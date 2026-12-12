import re
from textsql import execute
from core.catalog import unavailable_metric_message

def fallback(q):
 unsupported=unavailable_metric_message(q)
 if unsupported:return {'clarification':unsupported}
 l=q.lower(); years=re.findall(r'\b20\d{2}\b',l)
 if len(set(years))>1 or re.search(r'сравн|текуч|динамик|по месяц|причин|удал|изменить|drop|delete|update|^(а |теперь|только|за )',l): return {'clarification':'Резервный режим: задайте самостоятельный вопрос о численности, приёме, увольнениях, переводах или изменениях грейдов за один год.'}
 y=int(years[0]) if years else 2026
 if not 2015<=y<=2026: return {'clarification':'Укажите год с 2015 по 2026.'}
 end=f'{y}-'+('11-30' if y==2026 else '12-31'); start=f'{y}-01-01'
 metric=next((v for p,v in [('увол','dismissal'),('перевод','transfer'),('изменени.*грейд','grade_change'),('принят|приём|прием|нанят','hire'),('численност|сотрудник|грейд','headcount')] if re.search(p,l)),None)
 if not metric: return {'clarification':'Резервный режим: уточните кадровый показатель.'}
 group=next((v for p,v in [('по подразделен','department'),('по грейд','grade'),('по предприяти','site')] if re.search(p,l)),None)
 site=next((s for s in ['НТМК','ЗСМК','Качканарский ГОК'] if s.lower() in l),None)
 source='workforce' if metric=='headcount' else 'hr_events'
 where=f"valid_from <= '{end}' AND (valid_to IS NULL OR valid_to > '{end}')" if metric=='headcount' else f"event_type = '{metric}' AND event_date BETWEEN '{start}' AND '{end}'"
 if site: where+=f" AND site = '{site}'"
 for d in ['Производство','Ремонт','Логистика','Администрация','IT']:
  if d.lower() in l: where+=f" AND department = '{d}'"; break
 sql=f'SELECT {group+", " if group else ""}COUNT(*) AS total FROM {source} WHERE {where}'+(f' GROUP BY {group} ORDER BY {group}' if group else '')
 return {**execute(sql),'sql':sql,'title':{'headcount':'Численность','hire':'Приём','dismissal':'Увольнения','transfer':'Переводы','grade_change':'Изменения грейдов'}[metric]+f' · {y}','format':'chart' if group else 'text','synthetic':True,'mode_source':'template'}
