import json
import unittest

from app.core.context import ContextManager
from app.core.llm_intent import apply_intent, interpret
from app.core.models import Filters, Period, QuerySpec


class IntentTests(unittest.TestCase):
 def setUp(self):
  self.default=QuerySpec(('hires',),Period.year(2025))
  self.ctx=ContextManager(QuerySpec(('hires',),Period.year(2024),Filters(sites=('НТМК',),departments=('Ремонт',)),format='bar'),{'sites':('НТМК','ЗСМК'),'departments':('Ремонт','IT'),'grades':('8',)})
 def run_intent(self,obj):
  i=interpret('test',self.ctx,lambda s,p:json.dumps(obj)); return apply_intent(i,self.ctx,self.default)
 def test_add(self):
  r=self.run_intent({'mode':'patch','operations':[{'op':'add','field':'departments','value':['IT']}]}); self.assertEqual(r.filters.departments,('Ремонт','IT')); self.assertEqual(r.period,Period.year(2024)); self.assertEqual(r.format,'bar')
 def test_period(self):
  r=self.run_intent({'mode':'patch','operations':[{'op':'set_period','value':{'start':'2025-01-01','end_exclusive':'2026-01-01'}}]}); self.assertEqual(r.period,Period.year(2025)); self.assertEqual(r.filters.sites,('НТМК',))
 def test_new(self):
  r=self.run_intent({'mode':'new','operations':[{'op':'set_metrics','value':['dismissals']}]}); self.assertIsNone(r.filters.sites); self.assertEqual(r.metrics,('dismissals',))
 def test_invalid(self):
  with self.assertRaises(ValueError): self.run_intent({'mode':'patch','operations':[{'op':'delete_database'}]})
 def test_clarify(self):
  old=self.ctx.current; self.assertIsNone(self.run_intent({'mode':'clarify','message':'Уточните показатель'})); self.assertEqual(old,self.ctx.current)
 def test_atomic(self):
  old=self.ctx.current
  with self.assertRaises(ValueError): self.run_intent({'mode':'patch','operations':[{'op':'set_format','value':'table'},{'op':'add','field':'departments','value':['unknown']}]})
  self.assertEqual(old,self.ctx.current)
