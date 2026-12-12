import json
import unittest
from pathlib import Path

from app.core.service import ask

DB=Path(__file__).resolve().parents[1]/'data'/'hr.db'
class Regression5(unittest.TestCase):
 def test_real_response_shapes(self):
  history=[]
  def turn(q,ops,mode='patch'):
   r=ask(DB,q,history,lambda *_:json.dumps({'mode':mode,'operations':ops})); history.append(json.dumps(r)); return r
  r=turn('НТМК 2025',[{'action':'set_period','value':{'start':'2025-01-01','end_exclusive':'2026-01-01'}},{'action':'add','field':'sites','value':['НТМК']},{'action':'set_group_by','value':['department']},{'action':'set_metrics','value':['headcount']}],'new')
  self.assertEqual(sum(x[1] for x in r['rows']),2500)
  r=turn('оставь IT и ремонт',[{'op':'replace','field':'departments','value':['IT','Ремонт']}]); self.assertEqual(sum(x[1] for x in r['rows']),990)
  r=turn('2024',[{'op':'set_period','value':{'start':'2024-01-01','end_exclusive':'2025-01-01'}}]); self.assertEqual(r['metric_spec']['filters']['sites'],['НТМК'])
  r=turn('найм',[{'action':'replace','field':'metrics','value':['hires']}]); self.assertEqual(sum(x[1] for x in r['rows']),109)
  r=turn('добавь администрацию',[{'op':'add','field':'departments','value':['Администрация']}]); self.assertEqual(sum(x[1] for x in r['rows']),170)
 def test_repair(self):
  answers=iter(['not json',json.dumps({'mode':'new','operations':[{'op':'replace','field':'sites','value':['НТМК']}]})]); r=ask(DB,'НТМК',[],lambda *_:next(answers)); self.assertEqual(r['metric_spec']['filters']['sites'],['НТМК'])
 def test_conversation(self):
  r=ask(DB,'Привет',[],lambda *_:'{"mode":"conversation","message":"Здравствуйте!"}'); self.assertEqual(r['answer'],'Здравствуйте!')
