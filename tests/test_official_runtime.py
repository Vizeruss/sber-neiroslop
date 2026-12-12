import unittest,json
from unittest.mock import patch
from semantic.runtime import execute,ask
from semantic.source import OFFICIAL
from semantic.check_reference import equal
from api import overview
class Official(unittest.TestCase):
 def test_reference_allowed(self):
  blocked={'Q11','Q12','Q19','Q21','Q22','Q23','Q28'}
  for x in json.loads((OFFICIAL/'typical_queries_open.json').read_text(encoding='utf-8-sig')):
   if not x.get('sql'): continue
   with self.subTest(case=x['id']):
    if x['id'] in blocked:
     with self.assertRaises(Exception): execute(x['sql'])
    else: self.assertTrue(equal(execute(x['sql'])['rows'],x['rows']))
 def test_overview(self): self.assertEqual(overview()['headcount'],6354)
 def test_supported_ask_uses_official_plan_without_llm(self):
  with patch('semantic.runtime.gigachat_completion') as completion:
   result=ask('Сколько сотрудников?',[])
  self.assertEqual(result['rows'],[[6354]])
  completion.assert_not_called()
 def test_security(self):
  for q in ['DELETE FROM d_emp','SELECT fio FROM d_emp','SELECT salary FROM f_assign','SELECT avg_sal FROM f_hc_month','SELECT emp_id FROM f_move','SELECT load_extension(\'x\')']:
   with self.subTest(q=q),self.assertRaises(Exception): execute(q)
