"""HTTP regression cases from the team's second manual acceptance run."""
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

class ContextFollowupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        CACHE.clear(); self.addCleanup(CACHE.clear)
        for p in (patch.object(settings, 'DIALOGS_DB', Path(tmp.name)/'dialogs.db'),
                  patch.dict(os.environ, {'GIGACHAT_CREDENTIALS':'','GIGACHAT_AUTH_KEY':'','EVRAZ_REQUIRE_AUTH':'0','MANAGER_DIRECTION':'REPAIR','RATE_LIMIT_PER_MINUTE':'1000'})):
            p.start(); self.addCleanup(p.stop)
        self.client = TestClient(create_app()); self.addCleanup(self.client.close)
        self.admin={'X-Evraz-Profile':'admin'}

    def dialog(self, headers=None):
        if headers is None:headers=self.admin
        return self.client.post('/prod/dialogs', json={'title':'Context'}, headers=headers).json()['id']

    def ask(self, question, dialog, headers=None):
        if headers is None:headers=self.admin
        r = self.client.post('/ask', json={'question':question,'dialog_id':dialog}, headers=headers)
        self.assertEqual(r.status_code,200,r.text)
        return r.json()

    def reference(self, sql, params=()):
        with sqlite3.connect(database_path().resolve().as_uri()+'?mode=ro', uri=True) as db:
            return [list(row) for row in db.execute(sql,params)]

    def assert_cohort(self, r, sex, day, metric, parameters=True):
        self.assertIn('rows',r,r)
        spec=r['metric_spec']
        self.assertEqual(spec['metric'],metric)
        self.assertEqual(spec['organizational_type'],'REPAIR')
        self.assertEqual(spec['sex_filter'],sex)
        if parameters:
            self.assertIn(day,r['parameters'])
            self.assertIn('REPAIR',r['parameters'])
            self.assertIn(sex,r['parameters'])
        else:
            self.assertNotIn('parameters',r)

    def test_headcount_relative_date_and_grouping(self):
        d=self.dialog()
        self.assertEqual(self.ask('Сколько человек трудится в ремонтных подразделениях?',d)['rows'],[[1272]])
        r=self.ask('А сколько из них женщин?',d)
        self.assert_cohort(r,'Ж','2026-11-30','headcount')
        r=self.ask('А сколько было год назад?',d)
        self.assert_cohort(r,'Ж','2025-11-30','headcount')
        expected=self.reference('SELECT SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ou_type=? AND h.sex=? AND h.rep_dt=?',('REPAIR','Ж','2025-11-30'))
        self.assertEqual(r['rows'],expected)
        # There are groups below k=5; the policy refuses the entire breakdown.
        r=self.ask('Покажи распределение по грейдам.',d)
        self.assertNotIn('rows',r,r);self.assertIn('не менее пяти',r['answer'])
        # A broader grouping still uses the same cohort and historical date.
        r=self.ask('Покажи распределение по предприятиям.',d)
        self.assert_cohort(r,'Ж','2025-11-30','headcount')
        self.assertEqual(sum(row[-1] for row in r['rows']),expected[0][0])

    def test_switch_metric_and_sex_preserves_scope_and_date(self):
        d=self.dialog()
        self.ask('Сколько женщин работает в ремонте?',d)
        for q,sex,day in [('Какой у них средний оклад?','Ж','2026-11-30'),('А в прошлом году?','Ж','2025-11-30'),('А у мужчин?','М','2025-11-30')]:
            with self.subTest(question=q):
                r=self.ask(q,d);self.assert_cohort(r,sex,day,'salary')
                expected=self.reference('SELECT ROUND(AVG(a.salary),0),COUNT(DISTINCT a.emp_id) FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end JOIN d_emp e ON e.emp_id=a.emp_id WHERE p.ou_type=? AND a.dt_beg<=? AND a.dt_end>=? AND e.sex=?',(day,'REPAIR',day,day,sex))
                self.assertEqual(r['rows'],expected)
        # An independent, complete question resets the prior cohort.
        r=self.ask('Сколько всего сотрудников в компании?',d)
        self.assertEqual(r['rows'],[[6354]])
        self.assertIsNone(r['metric_spec']['sex_filter']);self.assertIsNone(r['metric_spec']['organizational_type'])

    def test_independent_dialog_and_scoped_followups(self):
        d=self.dialog()
        self.ask('Сколько женщин работает в ремонте?',d)
        fresh=self.ask('Покажи распределение по грейдам.',self.dialog())
        self.assertIn('rows',fresh,fresh);self.assertIsNone(fresh['metric_spec']['sex_filter'])
        h={'X-Evraz-Profile':'manager'};manager=self.dialog(h)
        self.ask('Сколько женщин работает в ремонте?',manager,h)
        r=self.ask('Какой у них средний оклад?',manager,h);self.assert_cohort(r,'Ж','2026-11-30','salary',parameters=False)
        denial=self.ask('А в обслуживании?',manager,h);self.assertNotIn('rows',denial);self.assertIn('Нет доступа',denial['answer'])
