import json
import unittest

from app.agent.runtime import ask
from app.semantic.executor import execute


class Verified(unittest.TestCase):
 def test_turnover(self):
  r=ask('Текучесть по предприятиям за 2025 год',[]); self.assertEqual(len(r['rows']),6);self.assertEqual(r['columns'][1],'Текучесть, %');self.assertEqual(next(x for x in r['rows'] if x[0].startswith('Тагильский'))[1],9.34)
 def test_salary_age(self):
  for q in ['Средний оклад по предприятиям','Средний возраст по предприятиям']:
   self.assertEqual(len(ask(q,[])['rows']),6)
 def test_context(self):
  r=ask('Принятые и уволенные по предприятиям за 2025 год',[]); r=ask('А теперь за 2024 год, оставь только ТМК и СМК и покажи графиком.',[json.dumps({'metric_spec':r['metric_spec']})]);self.assertEqual(len(r['rows']),2);self.assertEqual(r['mode'],'chart');self.assertEqual(r['metric_spec']['years'],[2024])
 def test_share(self):
  r=ask('Доля численности каждого предприятия, круговая диаграмма',[]);self.assertAlmostEqual(sum(x[2] for x in r['rows']),100,places=1);self.assertEqual(r['chart_type'],'pie')
 def test_compare(self):
  r=ask('Сравни принятых и уволенных сотрудников ТМК за 2024 и 2025 годы',[]);self.assertEqual(r['rows'],[[2024,346,269],[2025,289,283]])
 def test_clarify(self): self.assertIn('Уточните',ask('Сколько сотрудников в Доменном цехе?',[])['answer'])
 def test_security(self):
  for q in ['SELECT salary FROM f_assign','SELECT birth_dt FROM d_emp','DELETE FROM f_move']:
   with self.assertRaises(Exception):execute(q)
