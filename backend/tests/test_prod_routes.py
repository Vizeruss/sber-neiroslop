"""HTTP-контракт продакшн-эндпоинтов: официальная база и семантический слой."""

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import Response
from fastapi.testclient import TestClient

from app import candidates as candidate_db
from app.core.diagnostics import LLMFailure
from app.main import create_app
from app.routers import ask as ask_route
from app.schemas import Ask


class ProductionRoutesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(create_app())

    def test_health_reports_official_database(self):
        body = self.client.get('/health').json()
        self.assertEqual(body['status'], 'ok')
        self.assertTrue(body['database'])
        self.assertEqual(body['report_end'], '2026-11-30')

    def test_meta_lists_official_reference(self):
        body = self.client.get('/meta').json()
        self.assertEqual(len(body['sites']), 6)
        self.assertIn('Тагильский металлургический комбинат', body['sites'])
        self.assertEqual(len(body['departments']), 30)
        self.assertIn('Прокатный цех', body['departments'])
        self.assertEqual(len(body['grades']), 12)
        self.assertEqual(body['years'], [2022, 2023, 2024, 2025, 2026])
        self.assertEqual(body['report_start'], '2022-01-01')
        self.assertEqual(body['report_end'], '2026-11-30')

    def test_overview_uses_official_headcount(self):
        body = self.client.get('/overview?year=2026').json()
        self.assertEqual(body['headcount'], 6354)
        self.assertEqual(body['period_end'], '2026-11-30')
        self.assertEqual(len(body['trend']), 11)
        self.assertEqual(set(body['groups']), {'department', 'grade'})
        self.assertEqual(
            sum(row[1] for row in body['groups']['department']),
            6354,
        )

        full_year = self.client.get('/overview?year=2025').json()
        self.assertEqual(len(full_year['trend']), 12)
        self.assertEqual(full_year['period_end'], '2025-12-31')

    def test_overview_rejects_unsupported_year(self):
        self.assertEqual(self.client.get('/overview?year=2021').status_code, 400)
        self.assertEqual(self.client.get('/overview?year=2027').status_code, 400)

    def test_analytics_groups_official_headcount_by_site(self):
        body = self.client.get('/analytics?metric=headcount&year=2026&group=site').json()
        self.assertEqual(len(body['rows']), 6)
        self.assertEqual(sum(row['total'] for row in body['rows']), 6354)
        self.assertTrue(body['synthetic'])

    def test_analytics_rejects_unknown_metric_group_and_movement_by_grade(self):
        self.assertEqual(self.client.get('/analytics?metric=age').status_code, 400)
        self.assertEqual(self.client.get('/analytics?group=division').status_code, 400)
        self.assertEqual(
            self.client.get('/analytics?metric=hire&group=grade').status_code,
            400,
        )

    def test_analytics_counts_movement_with_site_filter(self):
        company = self.client.get('/analytics?metric=hire&year=2025&group=site').json()
        self.assertEqual(sum(row['total'] for row in company['rows']), 1002)

        site = self.client.get(
            '/analytics?metric=dismissal&year=2025&group=site'
            '&site=Тагильский металлургический комбинат'
        ).json()
        self.assertEqual(site['rows'][0]['total'], 283)

    def test_ask_answers_supported_question_without_llm(self):
        with patch('app.semantic.runtime.gigachat_completion') as completion:
            response = self.client.post(
                '/ask',
                json={'question': 'Сколько сотрудников?', 'history': []},
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['rows'], [[6354]])
        self.assertTrue(response.headers['X-Request-ID'])
        completion.assert_not_called()

    def test_ask_refuses_mutations_and_personal_data_before_generation(self):
        with patch('app.semantic.runtime.gigachat_completion') as completion:
            mutation = self.client.post(
                '/ask',
                json={'question': 'DELETE FROM f_move', 'history': []},
            )
            personal = self.client.post(
                '/ask',
                json={'question': 'Покажи ФИО и индивидуальные оклады', 'history': []},
            )
        self.assertIn('запрещено', mutation.json()['answer'])
        self.assertIn('Персональные данные', personal.json()['answer'])
        completion.assert_not_called()

    def test_router_falls_back_to_official_reserve_on_llm_failure(self):
        response = Response()
        with patch.object(ask_route, 'official_ask', side_effect=LLMFailure('sql', 'transient')):
            result = ask_route.ask(Ask(question='Сколько сотрудников?'), response)
            ambiguous = ask_route.ask(Ask(question='Доля IT'), Response())
        self.assertEqual(result['rows'], [[6354]])
        self.assertEqual(result['mode_source'], 'fallback')
        self.assertTrue(response.headers['X-Request-ID'])
        self.assertNotIn('rows', ambiguous)

        with patch.object(ask_route, 'fallback_official') as reserve:
            refusal = ask_route.ask(Ask(question='DELETE FROM f_move'), Response())
        self.assertIn('запрещено', refusal['answer'])
        reserve.assert_not_called()

    def test_refresh_recomputes_verified_metric_spec(self):
        response = self.client.post('/refresh', json={
            'metric_spec': {
                'metric': 'turnover',
                'years': [2025],
                'sites': [],
                'group': True,
            },
            'sql': 'SELECT 1',
        })
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['mode_source'], 'official_verified')
        self.assertEqual(len(body['rows']), 6)
        self.assertIn('Текучесть, %', body['columns'])

    def test_refresh_rejects_invalid_metric_spec_and_unsafe_sql(self):
        invalid = self.client.post('/refresh', json={
            'metric_spec': {'metric': 'turnover', 'years': [1999], 'sites': []},
            'sql': 'SELECT 1',
        })
        self.assertEqual(invalid.status_code, 422)

        unsafe = self.client.post('/refresh', json={
            'sql': 'DELETE FROM f_hc_month',
            'parameters': [],
        })
        self.assertEqual(unsafe.status_code, 422)

    def test_refresh_executes_readonly_sql_with_parameters(self):
        response = self.client.post('/refresh', json={
            'sql': 'SELECT SUM(hc) AS "Численность" FROM f_hc_month WHERE rep_dt=?',
            'parameters': ['2026-11-30'],
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['rows'], [[6354]])


class CandidateUploadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(create_app())

    def _database(self, directory):
        path = Path(directory) / 'users.db'
        connection = sqlite3.connect(path)
        try:
            connection.execute(
                'CREATE TABLE users '
                '(id INTEGER, name TEXT, position TEXT, fit_position TEXT)'
            )
            connection.executemany(
                'INSERT INTO users VALUES (?, ?, ?, ?)',
                [
                    (1, 'Анна', 'Менеджер', 'Аналитик'),
                    (2, 'Иван', 'Разработчик', 'Программист'),
                ],
            )
            connection.commit()
        finally:
            connection.close()
        return path

    def _form(self):
        return {
            'table': 'users',
            'id_column': 'id',
            'name_column': 'name',
            'position_column': 'position',
            'fit_column': 'fit_position',
            'limit': '500',
        }

    def test_upload_returns_grouped_candidates(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self._database(directory)
            response = self.client.post(
                '/candidates/upload',
                files={'file': ('users.db', path.read_bytes())},
                data=self._form(),
            )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(len(body['users']), 2)
        self.assertEqual(
            [group['position'] for group in body['groups']],
            ['Аналитик', 'Программист'],
        )

    def test_upload_rejects_wrong_extension_and_bad_table(self):
        wrong = self.client.post(
            '/candidates/upload',
            files={'file': ('users.txt', b'x')},
            data=self._form(),
        )
        self.assertEqual(wrong.status_code, 422)

        with tempfile.TemporaryDirectory() as directory:
            path = self._database(directory)
            bad_table = self.client.post(
                '/candidates/upload',
                files={'file': ('users.db', path.read_bytes())},
                data={**self._form(), 'table': 'missing'},
            )
        self.assertEqual(bad_table.status_code, 422)

    @unittest.skipIf(candidate_db.psycopg is None, 'драйвер PostgreSQL не установлен')
    def test_postgres_connection_rejects_non_postgres_url(self):
        response = self.client.post('/candidates/connect', json={
            'database_url': 'https://example.test/database',
            'schema': 'public',
            'table': 'users',
            'id_column': 'id',
            'name_column': 'name',
            'position_column': 'position',
            'fit_column': 'fit_position',
        })
        self.assertEqual(response.status_code, 422)


if __name__ == '__main__':
    unittest.main()
