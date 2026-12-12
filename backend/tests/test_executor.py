import hashlib
import unittest
from pathlib import Path

from app.core.executor import QueryRejected, execute_readonly

DB=Path(__file__).resolve().parents[1]/'data'/'hr.db'
class SecurityTests(unittest.TestCase):
    def test_aggregate(self):
        self.assertEqual(execute_readonly(DB,"SELECT COUNT(*) FROM hr_events WHERE event_type=:kind AND event_date >= '2025-01-01' AND event_date < '2026-01-01'",{'kind':'hire'})[1],[(837,)])
    def test_cte(self):
        self.assertEqual(execute_readonly(DB,'WITH x AS (SELECT COUNT(*) AS n FROM workforce) SELECT n FROM x')[0],['n'])
    def test_blocked(self):
        before=hashlib.sha256(DB.read_bytes()).digest()
        for sql in ['DELETE FROM employees','UPDATE employees SET id=1','DROP TABLE employees','CREATE TABLE bad(x)','ATTACH DATABASE ":memory:" AS other','PRAGMA query_only=OFF','SELECT * FROM employees','SELECT * FROM sqlite_master','SELECT load_extension(\'x\')','SELECT 1; SELECT 2','WITH x AS (SELECT 1) DELETE FROM employees']:
            with self.subTest(sql=sql),self.assertRaises(QueryRejected): execute_readonly(DB,sql)
        self.assertEqual(before,hashlib.sha256(DB.read_bytes()).digest())
    def test_limit(self):
        with self.assertRaises(QueryRejected): execute_readonly(DB,'SELECT site FROM workforce',max_rows=1)
    def test_timeout(self):
        with self.assertRaises(QueryRejected): execute_readonly(DB,'SELECT COUNT(*) FROM workforce a CROSS JOIN workforce b CROSS JOIN workforce c',timeout=.001)
    def test_parameter(self):
        self.assertEqual(execute_readonly(DB,'SELECT COUNT(*) FROM hr_events WHERE site=:site',{'site':"НТМК' OR 1=1 --"})[1],[(0,)])
