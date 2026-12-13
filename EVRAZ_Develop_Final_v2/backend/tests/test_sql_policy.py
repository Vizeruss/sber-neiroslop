import sqlite3
import unittest
from pathlib import Path

from app.core.executor import QueryRejected, execute_readonly
from app.sql.llm_sql import UnsafeQuery, execute, validate_sql
from app.sql.policy import SqlAuthorizer

DB = Path(__file__).resolve().parents[1] / 'data' / 'hr.db'


class ValidatorTests(unittest.TestCase):
    def test_rejects_non_select(self):
        for sql in (
            'DELETE FROM workforce',
            'PRAGMA query_only=OFF',
            'DROP VIEW hr_events',
            'ATTACH DATABASE "x.db" AS x',
        ):
            with self.assertRaises(UnsafeQuery):
                validate_sql(sql)

    def test_rejects_direct_table_access(self):
        with self.assertRaises(UnsafeQuery):
            validate_sql('SELECT COUNT(*) FROM employees')
        with self.assertRaises(UnsafeQuery):
            validate_sql('SELECT COUNT(*) FROM main.events')

    def test_rejects_employee_id(self):
        with self.assertRaises(UnsafeQuery):
            validate_sql('SELECT COUNT(DISTINCT employee_id) FROM workforce')

    def test_requires_aggregate(self):
        with self.assertRaises(UnsafeQuery):
            validate_sql('SELECT site FROM workforce')

    def test_accepts_aggregated_view_query(self):
        self.assertIsNone(
            validate_sql('SELECT site, COUNT(*) FROM workforce GROUP BY site')
        )


class AuthorizerTests(unittest.TestCase):
    def test_denies_employee_id_without_flag(self):
        authorizer = SqlAuthorizer()
        self.assertEqual(
            authorizer(sqlite3.SQLITE_READ, 'workforce', 'employee_id', 'main', None),
            sqlite3.SQLITE_DENY,
        )

    def test_allows_employee_id_for_compiled_path(self):
        authorizer = SqlAuthorizer(allow_employee_id=True)
        self.assertEqual(
            authorizer(sqlite3.SQLITE_READ, 'workforce', 'employee_id', 'main', None),
            sqlite3.SQLITE_OK,
        )

    def test_denies_direct_base_table_read(self):
        authorizer = SqlAuthorizer(allow_employee_id=True)
        self.assertEqual(
            authorizer(sqlite3.SQLITE_READ, 'employees', 'id', 'main', None),
            sqlite3.SQLITE_DENY,
        )

    def test_allows_view_expansion_and_count(self):
        authorizer = SqlAuthorizer()
        self.assertEqual(
            authorizer(
                sqlite3.SQLITE_READ,
                'employment_periods',
                'valid_from',
                'main',
                'workforce',
            ),
            sqlite3.SQLITE_OK,
        )
        self.assertEqual(
            authorizer(sqlite3.SQLITE_READ, 'employment_periods', '', 'main', None),
            sqlite3.SQLITE_OK,
        )

    def test_denies_detached_database(self):
        authorizer = SqlAuthorizer(allow_employee_id=True)
        self.assertEqual(
            authorizer(sqlite3.SQLITE_READ, 'workforce', 'site', 'other', None),
            sqlite3.SQLITE_DENY,
        )

    def test_allows_known_functions_only(self):
        authorizer = SqlAuthorizer()
        self.assertEqual(
            authorizer(sqlite3.SQLITE_FUNCTION, None, 'COUNT', None, None),
            sqlite3.SQLITE_OK,
        )
        self.assertEqual(
            authorizer(sqlite3.SQLITE_FUNCTION, None, 'load_extension', None, None),
            sqlite3.SQLITE_DENY,
        )


class BothPathsTests(unittest.TestCase):
    def test_both_paths_reject_direct_table_query(self):
        with self.assertRaises(UnsafeQuery):
            validate_sql('SELECT COUNT(*) FROM employees')
        with self.assertRaises(QueryRejected):
            execute_readonly(DB, 'SELECT COUNT(*) FROM employees')

    def test_free_sql_executes_aggregated_view_query(self):
        result = execute('SELECT site, COUNT(*) AS total FROM workforce GROUP BY site')
        self.assertEqual(len(result['rows']), 3)

    def test_compiled_path_counts_employees_inside_view(self):
        columns, rows = execute_readonly(
            DB,
            'SELECT COUNT(DISTINCT employee_id) AS headcount FROM workforce',
        )
        self.assertEqual(columns, ['headcount'])
        self.assertGreater(rows[0][0], 0)


if __name__ == '__main__':
    unittest.main()
