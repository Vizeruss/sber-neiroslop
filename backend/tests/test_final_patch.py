"""Regression scenarios discovered by the team during actual browser testing."""
import os,sqlite3,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from app import settings
from app.main import create_app
from app.secure_service import CACHE
from app.semantic.source import database_path

class FinalPatchTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.addCleanup(CACHE.clear);CACHE.clear()
        for p in (patch.object(settings,'DIALOGS_DB',Path(tmp.name)/'dialogs.db'),patch.dict(os.environ,{'GIGACHAT_CREDENTIALS':'','GIGACHAT_AUTH_KEY':'','EVRAZ_REQUIRE_AUTH':'0','MANAGER_DIRECTION':'REPAIR','RATE_LIMIT_PER_MINUTE':'1000','GIGACHAT_RUB_PER_1000_TOKENS':'','GIGACHAT_MAX_COST_RUB':''})):
            p.start();self.addCleanup(p.stop)
        self.c=TestClient(create_app());self.addCleanup(self.c.close)
        self.manager={'X-Evraz-Profile':'manager'}
        self.admin={'X-Evraz-Profile':'admin'}
    def ask(self,q,dialog=None,headers=None):
        r=self.c.post('/ask',json={'question':q,'dialog_id':dialog},headers=headers);self.assertEqual(r.status_code,200,r.text);return r.json()
    def save(self,r,headers=None):
        f=self.c.post('/favorites/from-report',json={'report_id':r['usage_id']},headers=headers);self.assertEqual(f.status_code,201,f.text);return f.json()['id']
    def favorite(self,fid,department,period,headers=None):
        return self.c.post('/favorites/'+fid+'/run',json={'department':department,'period':period},headers=headers)
    def test_reject_unsupported_before_cache(self):
        self.assertEqual(self.ask('Сколько сотрудников сейчас работает в компании?')['rows'],[[6354]])
        self.assertTrue(self.ask('сколько сотрудников сейчас работает в компании')['cache_hit'])
        d=self.c.post('/prod/dialogs',json={'title':'Тест'}).json()['id']
        self.ask('Сколько людей в ремонте?',d)
        for q in ['Сколько сотрудников работает на Марсе?', 'Покажи коэффициент счастья сотрудников.', 'Сколько сотрудников работает в Москве?', 'Покажи индекс вовлечённости сотрудников.', 'Сколько сотрудников работает в ремонте на Марсе?', 'Сколько сотрудников в вымышленном отделе ТМК?', 'Покажи численность по должностям.', 'Сколько сотрудников с детьми в компании?']:
            with self.subTest(q=q):
                r=self.ask(q,d);self.assertNotIn('rows',r,r);self.assertIn('answer',r);self.assertFalse(r.get('cache_hit',False));self.assertEqual(r['model_calls'],0)
        self.assertEqual(self.ask('А в обслуживании?',d)['rows'],[[738]])
        u=self.c.get('/usage').json();self.assertEqual(u['refusals']['unknown_entity'],4);self.assertEqual(u['refusals']['unsupported_metric'],4)
    def test_comparable_months_independent_sql(self):
        d=self.c.post('/prod/dialogs',json={'title':'Контекст'},headers=self.admin).json()['id']
        self.ask('Сколько сотрудников в обслуживании?',d,headers=self.admin)
        for question,grades in [('А теперь сравни с прошлым годом',False),('Покажи только грейды 1–2',True)]:
            r=self.ask(question,d,headers=self.admin);self.assertIn('rows',r,r)
            with sqlite3.connect(database_path().resolve().as_uri()+'?mode=ro',uri=True) as db:
                expected=db.execute("SELECT h.rep_dt,SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE p.ou_type='SERV' AND h.rep_dt IN ('2025-11-30','2026-11-30')"+(' AND h.grade_cd IN (1,2)' if grades else '')+" GROUP BY h.rep_dt ORDER BY h.rep_dt").fetchall()
            self.assertEqual([tuple(row[:2]) for row in r['rows']],expected)
            self.assertEqual(r['rows'][1][2],expected[1][1]-expected[0][1]);self.assertEqual(r['sql'].count('p.ou_type = ?'),1)
            self.assertIn('Δ Численность',r['text_summary'])
        self.assertEqual(self.ask('Сколько всего сотрудников в компании?',headers=self.admin)['rows'],[[6354]])
    def test_favorite_from_report_params_and_refresh(self):
        r=self.ask('Сколько сотрудников работает в ремонте?',headers=self.admin)
        fid=self.save(r,self.admin)
        self.assertEqual(self.save(r,self.admin),fid)
        f=self.c.get('/favorites',headers=self.admin).json()[0];self.assertTrue(f['structured']);self.assertEqual(f['department'],'ремонте');self.assertEqual(f['period'],2026)
        for year,count in [(2026,738),(2025,687)]:
            response=self.favorite(fid,'обслуживании',year,self.admin);self.assertEqual(response.status_code,200,response.text);out=response.json();self.assertEqual(out['rows'],[[count]]);self.assertIn('SERV',out['parameters']);self.assertTrue(out['resolved_template']);self.assertIn('Обслуживание',out['title']);self.assertEqual(out['model_calls'],0)
            self.assertEqual(self.c.post('/refresh',json={'report_id':out['usage_id']},headers=self.admin).json()['rows'],[[count]])
        self.assertEqual(self.favorite(fid,'Марс',2026,self.admin).status_code,422)
        self.assertEqual(self.favorite(fid,'ремонте',2026,self.manager).status_code,404)
        self.assertEqual(self.c.post('/favorites/from-report',json={'report_id':r['usage_id']},headers=self.manager).status_code,404)
        scoped=self.ask('Сколько сотрудников в компании?',headers=self.manager);self.assertIn('Ремонт',scoped['scope_note']);mid=self.save(scoped,self.manager)
        self.assertEqual(self.favorite(mid,'обслуживании',2026,self.manager).status_code,422)
    def test_complex_favorite_retains_filters_and_comparison(self):
        q='Сравни численность женщин в ремонте ТМК и СМК на конец июня 2024 и 2025 годов. Покажи абсолютное и процентное изменение по каждому предприятию.'
        original=self.ask(q);self.assertEqual(len(original['rows']),4)
        fid=self.save(original)
        f=self.c.get('/favorites').json()[0];self.assertEqual(f['department'],'__original__');self.assertEqual(f['period'],2025)
        same=self.favorite(fid,'__original__',2025).json();self.assertEqual(same['rows'],original['rows'])
        shifted=self.favorite(fid,'__original__',2026).json();self.assertIn('rows',shifted,shifted)
        self.assertEqual(shifted['metric_spec']['sex_filter'],'Ж');self.assertEqual(shifted['metric_spec']['organizational_type'],'REPAIR');self.assertEqual(set(shifted['metric_spec']['comparison_dates']),{'2025-06-30','2026-06-30'})
        with sqlite3.connect(database_path().resolve().as_uri()+'?mode=ro',uri=True) as db:
            expected=db.execute("SELECT h.rep_dt,p.ent_name,SUM(h.hc) FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end WHERE h.sex='Ж' AND p.ou_type='REPAIR' AND p.ent_name IN ('Тагильский металлургический комбинат','Сибирский металлургический комбинат') AND h.rep_dt IN ('2025-06-30','2026-06-30') GROUP BY h.rep_dt,p.ent_name").fetchall()
        self.assertEqual(sorted(tuple(x[:3]) for x in shifted['rows']),sorted(expected))
        self.assertEqual(self.c.post('/refresh',json={'report_id':shifted['usage_id']}).json()['rows'],shifted['rows'])
    def test_review_and_cost_unknown(self):
        a=self.ask('Сколько людей в ремонте?');b=self.ask('Сколько людей в обслуживании?');c=self.ask('Сколько сотрудников в компании?',headers=self.manager)
        for r,correct in [(a,True),(b,False)]:
            self.assertEqual(self.c.post('/usage/'+r['usage_id']+'/review',json={'correct':correct}).status_code,200)
        self.assertEqual(self.c.post('/usage/'+c['usage_id']+'/review',json={'correct':True}).status_code,404)
        u=self.c.get('/usage').json();self.assertEqual((u['checked'],u['correct'],u['correct_rate']),(2,1,.5));self.assertIsNone(u['tariff_rub_per_1000']);self.assertEqual(u['cost_rub'],0)
        self.assertTrue(any(x.get('question')=='Сколько людей в ремонте?' for x in u['recent']));self.assertFalse(next(x for x in u['recent'] if x['id']==c['usage_id']).get('question'))
    def test_migrate_old_favorites(self):
        with sqlite3.connect(settings.DIALOGS_DB.with_name('usage_v3.db')) as db:
            db.execute('CREATE TABLE favorites(id TEXT PRIMARY KEY,role TEXT,scope TEXT,title TEXT,template TEXT,department TEXT,period INTEGER)')
            db.execute('INSERT INTO favorites VALUES(?,?,?,?,?,?,?)',('old','hr_director','ALL','Численность','Сколько сотрудников в {department} за {period} год?','ремонте',2026))
        f=self.c.get('/favorites').json()[0];self.assertEqual(f['id'],'old');self.assertFalse(f['structured'])
        self.assertEqual(self.favorite('old','обслуживании',2025).json()['rows'],[[687]])
