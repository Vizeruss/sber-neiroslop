import unittest

from app.core.context import ContextManager
from app.core.models import Filters, Period, QuerySpec


class ContextTests(unittest.TestCase):
    def setUp(self):
        self.base=QuerySpec(('hires',),Period.year(2024),Filters(('НТМК',),('Администрация','Производство','Ремонт')),('department',),format='bar')
        self.c=ContextManager(self.base,{'sites':('НТМК','ЗСМК'),'departments':('Администрация','Производство','Ремонт','IT','Логистика'),'grades':('8','9')})
    def apply(self,op,**kw): return self.c.apply([dict(op=op,**kw)])
    def test_add(self):
        s=self.apply('add',field='departments',value=['IT']); self.assertEqual(len(s.filters.departments),4); self.assertEqual(s.period,self.base.period); self.assertEqual(s.format,'bar')
    def test_replace(self): self.assertEqual(self.apply('replace',field='departments',value=['IT','Логистика','Ремонт']).filters.departments,('IT','Логистика','Ремонт'))
    def test_remove(self): self.assertEqual(len(self.apply('remove',field='departments',value=['Ремонт']).filters.departments),2)
    def test_year(self): self.assertEqual(self.apply('set_period',value=Period.year(2025)).filters,self.base.filters)
    def test_metric(self): self.assertEqual(self.apply('set_metrics',value=['turnover']).filters,self.base.filters)
    def test_format(self): self.assertEqual(self.apply('set_format',value='table').period,self.base.period)
    def test_sites(self): self.assertEqual(len(self.apply('add',field='sites',value=['ЗСМК']).filters.sites),2)
    def test_clear(self): self.assertIsNone(self.apply('clear',field='departments').filters.departments)
    def test_empty(self): self.assertEqual(self.apply('remove',field='departments',value=list(self.base.filters.departments)).filters.departments,())
    def test_undo(self): self.apply('set_limit',value=3); self.assertEqual(self.c.undo(),self.base)
    def test_atomic(self):
        with self.assertRaises(ValueError): self.c.apply([{'op':'set_limit','value':3},{'op':'add','field':'departments','value':['unknown']}])
        self.assertEqual(self.c.current,self.base)
    def test_freeze(self):
        self.apply('set_limit',value=3); self.c.remember_result({'departments':['IT','Ремонт','Логистика']}); s=self.c.apply([{'op':'freeze_result','field':'departments'},{'op':'set_metrics','value':['dismissals']}]); self.assertEqual(s.filters.departments,('IT','Ремонт','Логистика')); self.assertIsNone(s.limit)
    def test_independent(self):
        other=ContextManager(self.base,self.c.domains); self.apply('set_limit',value=3); self.assertEqual(other.current,self.base)
    def test_bad_limit(self):
        with self.assertRaises(ValueError): self.apply('set_limit',value=0)
    def test_format_keeps_members(self):
        self.c.remember_result({'departments':['IT']}); self.apply('set_format',value='table'); self.assertEqual(self.c.result_members,{'departments':('IT',)})
if __name__=='__main__': unittest.main()
