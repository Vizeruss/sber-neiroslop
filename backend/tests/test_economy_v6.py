import os
import sqlite3
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from app import settings, usage


def test_old_history_migration_and_estimate():
    with tempfile.TemporaryDirectory() as tmp, patch.object(settings, 'DIALOGS_DB', Path(tmp)/'dialogs.db'), patch.dict(os.environ, {'GIGACHAT_RUB_PER_1000_TOKENS':'0'}):
        path=Path(tmp)/'usage_v3.db'
        with sqlite3.connect(path) as c:
            c.execute('CREATE TABLE events(id TEXT PRIMARY KEY,stamp REAL,role TEXT,scope TEXT,topic TEXT,latency REAL,hit INTEGER,calls INTEGER,tokens INTEGER,cost REAL,success INTEGER,reason TEXT,correct INTEGER,client_latency REAL)')
            c.execute("INSERT INTO events VALUES('old',1,'hr_director','all','other',1,0,1,1000,NULL,0,'legacy',NULL,NULL)")
        def handler():
            usage.model_call()
            usage.model_usage(SimpleNamespace(total_tokens=1000,prompt_tokens=800,completion_tokens=200))
            usage.model_call()
            usage.model_usage({'total_tokens':500,'prompt_tokens':400,'completion_tokens':100})
            return {'answer':'test'}
        result=usage.record('test',handler)
        assert (result['tokens'],result['prompt_tokens'],result['completion_tokens'],result['cost_rub'])==(1500,1200,300,0)
        usage.record('cache',lambda:{'answer':'cache'})
        def incomplete():
            usage.model_call()
            usage.model_usage(SimpleNamespace(total_tokens=20,prompt_tokens=10,completion_tokens=10))
            usage.model_call()
            return {'answer':'partial'}
        assert usage.record('incomplete',incomplete)['tokens'] is None
        data=usage.stats(); estimate=data['commercial_estimate']
        assert data['questions']==4 and data['tokens'] is None and data['cost_rub'] is None
        assert data['known_cost_rub']==0 and data['cost_known_count']==2
        assert estimate['known_count']==3 and estimate['split_count']==2
        assert estimate['known_tokens']==2500 and estimate['unsplit_tokens']==1000
        assert (estimate['prompt_tokens'],estimate['completion_tokens'])==(1200,300)
        expected=(1200*usage.ESTIMATE_INPUT+300*usage.ESTIMATE_OUTPUT)/1e6
        assert abs(estimate['min_rub']-expected-1000*usage.ESTIMATE_INPUT/1e6)<1e-10
        assert abs(estimate['max_rub']-expected-1000*usage.ESTIMATE_OUTPUT/1e6)<1e-10
        with usage.db() as c:
            assert c.execute("SELECT tokens,prompt_tokens,completion_tokens FROM events WHERE id='old'").fetchone()==(1000,None,None)


def test_estimate_empty_and_exact():
    assert usage.estimate_usage([])['min_rub'] is None
    assert usage.estimate_usage([(None,None,None)])['max_rub'] is None
    e=usage.estimate_usage([(100,80,20),(0,None,None)])
    assert e['min_rub']==e['max_rub']
    assert e['split_count']==2
    e=usage.estimate_usage([(100,80,30)])
    assert e['unsplit_tokens']==100 and e['split_count']==0


def test_missing_split_keeps_total():
    with tempfile.TemporaryDirectory() as tmp, patch.object(settings, 'DIALOGS_DB', Path(tmp)/'dialogs.db'), patch.dict(os.environ, {'GIGACHAT_RUB_PER_1000_TOKENS':'1'}):
        def handler():
            usage.model_call(); usage.model_usage(SimpleNamespace(total_tokens=42))
            return {'answer':'test'}
        result=usage.record('test',handler)
        assert result['tokens']==42 and result['prompt_tokens'] is None
        assert result['cost_rub']==.042
