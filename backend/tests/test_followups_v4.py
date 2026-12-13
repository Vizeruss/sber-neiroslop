"""V4 regressions through the HTTP API, independently calculated references."""
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import settings
from app.main import create_app
from app.secure_service import CACHE
from app.semantic.source import database_path

class FollowupsV4(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        CACHE.clear(); self.addCleanup(CACHE.clear)
        for p in (patch.object(settings,'DIALOGS_DB',Path(tmp.name)/'dialogs.db'),patch.dict(os.environ,{'GIGACHAT_CREDENTIALS':'','GIGACHAT_AUTH_KEY':'','EVRAZ_REQUIRE_AUTH':'0','MANAGER_DIRECTION':'REPAIR','RATE_LIMIT_PER_MINUTE':'1000'})):
            p.start(); self.addCleanup(p.stop)
        self.c=TestClient(create_app()); self.addCleanup(self.c.close)
    def dialog(self,headers=None):
        return self.c.post('/prod/dialogs',json={'title':'V4'},headers=headers).json()['id']
    def ask(self,q,d,headers=None):
        r=self.c.post('/ask',json={'question':q,'dialog_id':d},headers=headers); self.assertEqual(r.status_code,200,r.text); return r.json()
    def sql(self,q,p=()):
        with sqlite3.connect(database_path().resolve().as_uri()+'?mode=ro',uri=True) as db:
            return [list(row) for row in db.execute(q,p)]
    def test_turnover_context_year(self):
        d=self.dialog()
        self.ask('Какая была текучесть кадров в 2025 году?',d)
        self.ask('А в ремонтных подразделениях?',d)
        r=self.ask('Покажи динамику текучести по месяцам за этот год.',d)
        expected=self.sql("SELECT h.rep_dt,ROUND(100.0*SUM(h.term_vol_cnt)/SUM(h.hc),1),SUM(h.term_vol_cnt),SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON h.ou_id=p.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ou_type='REPAIR' AND h.rep_dt BETWEEN '2025-01-01' AND '2025-12-31' GROUP BY h.rep_dt ORDER BY h.rep_dt")
        self.assertEqual(len(expected),12); self.assertEqual(r.get('rows'),expected,r)
    def test_vacancy_snapshot_and_full_followup(self):
        d=self.dialog()
        self.assertEqual(self.ask('Сколько открытых вакансий сейчас в компании?',d)['rows'],[[45]])
        self.ask('Покажи распределение вакансий по предприятиям.',d)
        self.assertEqual(sum(row[-1] for row in self.ask('А только в ремонте?',d)['rows']),11)
        r=self.ask('Сколько вакансий было год назад?',d)
        expected=self.sql("SELECT COUNT(*) FROM f_vacancy v JOIN v_org_path p ON p.ou_id=v.ou_id AND '2025-11-30' BETWEEN p.dt_beg AND p.dt_end WHERE p.ou_type='REPAIR' AND v.open_dt<='2025-11-30' AND (v.close_dt IS NULL OR v.close_dt>'2025-11-30')")
        self.assertEqual(r.get('rows'),expected,r); self.assertEqual(expected,[[8]])
        r=self.ask('Сколько вакансий было в компании на 30.11.2025?',d)
        self.assertEqual(r.get('rows'),[[38]],r)
    def test_fte_and_share(self):
        d=self.dialog()
        r=self.ask('Какая сейчас численность персонала в пересчёте на полную занятость (FTE)?',d)
        self.assertEqual(r.get('columns'),['FTE']); self.assertEqual(r.get('rows'),self.sql("SELECT SUM(fte) FROM f_hc_month WHERE rep_dt='2026-11-30'"),r)
        r=self.ask('Покажи численность и FTE по предприятиям.',d)
        self.assertEqual(sum(x[-1] for x in r['rows']),6153)
        self.assertEqual(sum(x[-2] for x in r['rows']),6354)
        self.ask('Покажи распределение сотрудников по категориям персонала.',d)
        r=self.ask('Какова доля женщин среди всех сотрудников компании?',d)
        self.assertEqual(r.get('columns'),['Доля, %']); self.assertEqual(r.get('rows'),self.sql("SELECT ROUND(100.0*SUM(CASE WHEN sex='Ж' THEN hc ELSE 0 END)/SUM(hc),2) FROM f_hc_month WHERE rep_dt='2026-11-30'"),r)
        r=self.ask('Сколько сотрудников работает на Марсе в пересчёте на полную занятость (FTE)?',d)
        self.assertNotIn('rows',r,r); self.assertIn('справочнике',r['answer'])
    def test_manager_vacancies_and_share(self):
        h={'X-Evraz-Profile':'manager'};d=self.dialog(h)
        r=self.ask('Сколько открытых вакансий сейчас в компании?',d,h);self.assertEqual(r.get('rows'),[[11]],r)
        r=self.ask('Сколько вакансий было год назад?',d,h);self.assertEqual(r.get('rows'),[[8]],r)
        r=self.ask('Какова доля женщин среди всех сотрудников компании?',d,h)
        self.assertEqual(r.get('rows'),[[14.07]],r)
