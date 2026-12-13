import unittest
from pathlib import Path

from app.core.compiler import compile_sql
from app.core.executor import execute_readonly
from app.core.insights import analyze, summarize
from app.core.models import Period, QuerySpec


class InsightsTests(unittest.TestCase):
    def spec(self,m='net_hiring',group=('site',),**kw): return QuerySpec((m,),Period.year(2025),group_by=group,**kw)
    def test_real_max(self):
        s=self.spec(); q,p=compile_sql(s); c,r=execute_readonly(Path(__file__).resolve().parents[1]/'data'/'hr.db',q,p); f=analyze(s,c,r)
        self.assertEqual(f[0]['groups'],['НТМК']); self.assertEqual(f[0]['value'],228); self.assertEqual(f[2]['value'],667)
    def test_ties(self): self.assertEqual(analyze(self.spec(),['site','net_hiring'],[('A',2),('B',2)])[0]['groups'],['A','B'])
    def test_rate_no_sum(self): self.assertFalse(any(f['kind']=='sum' for f in analyze(self.spec('turnover'),['site','turnover'],[('A',2),('B',3)])))
    def test_headcount_no_sum(self): self.assertFalse(any(f['kind']=='sum' for f in analyze(self.spec('headcount'),['site','headcount'],[('A',2),('B',3)])))
    def test_zero_base(self): self.assertIsNone(analyze(self.spec('hires',('year',)),['year','hires'],[('2024',0),('2025',3)])[-1]['relative'])
    def test_rate_change(self): self.assertIn('1 п. п.',summarize(analyze(self.spec('turnover',('year',)),['year','turnover'],[('2025',3),('2024',2)])))
    def test_missing(self): self.assertEqual(analyze(self.spec('turnover'),['site','turnover'],[('A',None)]),[])
    def test_limited(self): self.assertFalse(any(f['kind']=='change' for f in analyze(self.spec('hires',('year',),limit=2),['year','hires'],[('2024',1),('2025',3)])))
    def test_scalar(self): self.assertEqual(analyze(self.spec('hires',()),['scope','hires'],[('all',0)])[0]['value'],0)
    def test_bad_shape(self):
        with self.assertRaises(ValueError): analyze(self.spec(),['site','net_hiring'],[('A',)])
