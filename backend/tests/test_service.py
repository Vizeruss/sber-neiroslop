import json
import unittest
from pathlib import Path
from unittest.mock import patch

from app.core.service import ask, decode, run
from app.sql.llm_sql import UnsafeQuery

DB=Path(__file__).resolve().parents[1]/'data'/'hr.db'
def mock(mode,ops): return lambda *_:json.dumps({'mode':mode,'operations':ops})
class ServiceTest(unittest.TestCase):
 def test_flow(self):
  r=ask(DB,'найм',[],mock('new',[{'op':'set_metrics','value':['hires']},{'op':'set_period','value':{'start':'2024-01-01','end_exclusive':'2025-01-01'}},{'op':'replace','field':'sites','value':['НТМК']},{'op':'replace','field':'departments','value':['Администрация','Ремонт','Производство']},{'op':'set_group_by','value':['department']}]))
  r=ask(DB,'добавь IT',[json.dumps(r)],mock('patch',[{'op':'add','field':'departments','value':['IT']}]))
  self.assertEqual(sum(x[1] for x in r['rows']),224)
  self.assertEqual(run(DB,decode(r['metric_spec']))['rows'],r['rows'])
 def test_free_sql_executes_aggregated_query(self):
  sql='SELECT site AS "Предприятие", COUNT(*) AS "Количество" FROM hr_events WHERE event_type = \'hire\' GROUP BY site ORDER BY site'
  generated={'sql':sql,'title':'Приёмы по предприятиям','clarification':None,'format':'table'}
  with patch('app.sql.llm_sql.generate',return_value=generated) as generate_sql:
   result=ask(DB,'Покажи приёмы по предприятиям',[],mock('free_sql',[]))
  generate_sql.assert_called_once_with('Покажи приёмы по предприятиям',[])
  self.assertEqual(result['mode'],'table')
  self.assertEqual(result['title'],'Приёмы по предприятиям')
  self.assertTrue(result['rows'])
  self.assertEqual(len(result['rows']),3)
 def test_free_sql_supports_monthly_cte(self):
  sql='''WITH RECURSIVE months(m) AS (SELECT 1 UNION ALL SELECT m+1 FROM months WHERE m<12)
SELECT printf('%02d',m) AS "Месяц", COUNT(e.event_date) AS "Приёмы"
FROM months LEFT JOIN hr_events e ON CAST(strftime('%m',e.event_date) AS INTEGER)=m
AND e.event_type='hire' AND e.event_date BETWEEN '2024-01-01' AND '2024-12-31'
GROUP BY m ORDER BY m'''
  generated={'sql':sql,'title':'Приёмы по месяцам','clarification':None,'format':'chart'}
  with patch('app.sql.llm_sql.generate',return_value=generated):
   result=ask(DB,'Покажи приёмы по месяцам за 2024',[],mock('free_sql',[]))
  self.assertEqual(result['mode'],'chart')
  self.assertEqual(len(result['rows']),12)
  self.assertEqual(result['rows'][0][0],'01')
 def test_free_sql_rejects_base_table_access(self):
  generated={'sql':'SELECT COUNT(*) FROM employees','title':'Записи','clarification':None,'format':'table'}
  with patch('app.sql.llm_sql.generate',return_value=generated):
   with self.assertRaises(UnsafeQuery):
    ask(DB,'Покажи записи',[],mock('free_sql',[]))
 def test_free_sql_returns_clarification(self):
  generated={'sql':None,'title':'','clarification':'Уточните период.','format':'text'}
  with patch('app.sql.llm_sql.generate',return_value=generated):
   result=ask(DB,'Сравни показатели',[],mock('free_sql',[]))
  self.assertEqual(result,{'answer':'Уточните период.'})
 def test_free_sql_uses_sanitized_history(self):
  history=[json.dumps({'question':'Численность НТМК','answer':'8000','title':'Численность','sql':'SELECT employee_id FROM employees'})]
  generated={'sql':None,'title':'','clarification':'Уточните период.','format':'text'}
  with patch('app.sql.llm_sql.generate',return_value=generated) as generate_sql:
   ask(DB,'А теперь по месяцам',history,mock('free_sql',[]))
  generate_sql.assert_called_once_with('А теперь по месяцам',[{'question':'Численность НТМК','answer':'8000','title':'Численность'}])
