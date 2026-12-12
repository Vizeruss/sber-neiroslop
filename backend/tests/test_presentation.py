import json
import unittest
from dataclasses import replace
from datetime import date
from pathlib import Path

from app.core.compiler import compile_sql
from app.core.executor import execute_readonly
from app.core.models import Period, QuerySpec
from app.core.presentation import present


class PresentationTests(unittest.TestCase):
    def result(self,s):
        sql,p=compile_sql(s)
        c,r=execute_readonly(Path(__file__).resolve().parents[1]/'data'/'hr.db',sql,p)
        return present(s,c,r)
    def spec(self,**kw):
        return QuerySpec(('hires',),Period.year(2025),**kw)
    def test_scalar(self): self.assertEqual(self.result(self.spec())['format'],'text')
    def test_time(self): self.assertEqual(self.result(self.spec(group_by=('month',)))['format'],'line')
    def test_monthly_dismissals_remain_chronological_line(self):
        s=replace(self.spec(group_by=('month',)),metrics=('dismissals',))
        r=self.result(s)
        self.assertEqual(r['format'],'line')
        self.assertEqual([row['month'] for row in r['charts'][0]['data'][:3]],['2025-01','2025-02','2025-03'])
    def test_year_comparison_uses_chronological_bars(self):
        s=replace(self.spec(group_by=('year',)),metrics=('turnover',),period=Period(date(2024,1,1),date(2026,1,1)))
        r=self.result(s)
        self.assertEqual(r['format'],'bar')
        self.assertEqual([row['year'] for row in r['charts'][0]['data']],['2024','2025'])
    def test_site_year_comparison_uses_year_series(self):
        s=replace(self.spec(group_by=('site','year')),metrics=('turnover',),period=Period(date(2024,1,1),date(2026,1,1)))
        r=self.result(s)
        chart=r['charts'][0]
        self.assertEqual(r['format'],'grouped_bar')
        self.assertEqual((chart['x'],chart['series_by']),('site','year'))
        self.assertEqual([row['year'] for row in chart['data'][:2]],['2024','2025'])
    def test_grouped(self):
        r=self.result(self.spec(group_by=('department','site')))
        self.assertEqual(r['charts'][0]['series_by'],'site'); self.assertEqual(len(r['data']),15)
    def test_pie(self): self.assertEqual(self.result(self.spec(group_by=('site',),format='pie'))['format'],'pie')
    def test_bad_pie(self):
        s=replace(self.spec(group_by=('site',),format='pie'),metrics=('turnover',))
        self.assertEqual(self.result(s)['format'],'bar')
    def test_units(self):
        s=replace(self.spec(group_by=('site',)),metrics=('headcount','hires','turnover'))
        self.assertEqual({c['unit'] for c in self.result(s)['charts']},{'people','events','percent'})
    def test_switch(self):
        s=self.spec(group_by=('site',)); sql,p=compile_sql(s); c,r=execute_readonly(Path(__file__).resolve().parents[1]/'data'/'hr.db',sql,p)
        self.assertEqual(present(s,c,r)['data'],present(replace(s,format='table'),c,r)['data'])
    def test_null(self):
        s=replace(self.spec(group_by=('site',)),metrics=('turnover',))
        self.assertIsNone(present(s,['site','turnover'],[('НТМК',None)])['data'][0]['turnover'])
    def test_json(self): json.dumps(self.result(self.spec(group_by=('site',))),allow_nan=False)
    def test_top_pie(self): self.assertNotEqual(self.result(self.spec(group_by=('site',),format='pie',limit=2))['format'],'pie')
