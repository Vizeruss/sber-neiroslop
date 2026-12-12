import unittest,json
from pathlib import Path
from core.service import ask,run,decode
DB=Path(__file__).resolve().parents[1]/'hr.db'
def mock(mode,ops): return lambda *_:json.dumps({'mode':mode,'operations':ops})
class ServiceTest(unittest.TestCase):
 def test_flow(self):
  r=ask(DB,'найм',[],mock('new',[{'op':'set_metrics','value':['hires']},{'op':'set_period','value':{'start':'2024-01-01','end_exclusive':'2025-01-01'}},{'op':'replace','field':'sites','value':['НТМК']},{'op':'replace','field':'departments','value':['Администрация','Ремонт','Производство']},{'op':'set_group_by','value':['department']}]))
  r=ask(DB,'добавь IT',[json.dumps(r)],mock('patch',[{'op':'add','field':'departments','value':['IT']}]))
  self.assertEqual(sum(x[1] for x in r['rows']),224)
  self.assertEqual(run(DB,decode(r['metric_spec']))['rows'],r['rows'])
 def test_free_sql_disabled(self):
  self.assertIn('answer',ask(DB,'test',[],mock('free_sql',[])))
