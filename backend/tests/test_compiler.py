import sqlite3, unittest
from pathlib import Path
from app.core.models import QuerySpec,Period,Filters
from app.core.compiler import compile_sql
from app.core.executor import execute_readonly
class CompilerTests(unittest.TestCase):
 def run_query(self,metrics,filters=Filters(),group=(),year=2025,**kw):
  sql,p=compile_sql(QuerySpec(metrics,Period.year(year),filters,group,**kw))
  return execute_readonly(Path(__file__).resolve().parents[1]/'data'/'hr.db',sql,p)[1]
 def test_headcount(self): self.assertEqual(self.run_query(('headcount',),Filters(sites=('НТМК',))),[('all',2500)])
 def test_movement(self): self.assertEqual(self.run_query(('hires','dismissals','transfers','net_hiring')),[('all',837,170,182,667)])
 def test_sites(self): self.assertEqual(len(self.run_query(('headcount',),Filters(sites=('НТМК','ЗСМК')),('site','department'))),10)
 def test_turnover(self):
  r=self.run_query(('turnover',),Filters(sites=('НТМК',)),('department',),sort_metric='turnover',limit=3); self.assertEqual(r[0][0],'Администрация'); self.assertAlmostEqual(r[0][1],4.5,places=2)
 def test_month(self): self.assertEqual(sum(r[1] for r in self.run_query(('hires',),group=('month',))),837)
 def test_empty(self): self.assertEqual(self.run_query(('hires',),Filters(sites=())),[('all',0)])
 def test_parameter(self): self.assertEqual(self.run_query(('hires',),Filters(sites=("' OR 1=1 --",))),[('all',0)])
 def test_year2026(self): self.assertEqual(self.run_query(('headcount',),year=2026),[('all',8033)])
 def test_four_departments(self): self.assertEqual(dict(self.run_query(('hires',),Filters(sites=('НТМК',),departments=('IT','Администрация','Ремонт','Производство')),('department',),year=2024)),{'IT':54,'Администрация':61,'Ремонт':55,'Производство':54})
 def test_future(self):
  with self.assertRaises(ValueError): self.run_query(('hires',),year=2030)
