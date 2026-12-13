import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from app import settings
from app.access import profile
from app.db import dialogs_repository
from app.main import create_app


class HistorySearchTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        config = patch.object(settings, 'DIALOGS_DB', Path(folder.name) / 'dialogs.db')
        config.start()
        self.addCleanup(config.stop)
        env = patch.dict(os.environ, {'EVRAZ_REQUIRE_AUTH': '0', 'MANAGER_DIRECTION': 'REPAIR'})
        env.start()
        self.addCleanup(env.stop)
        self.client = TestClient(create_app())
        self.addCleanup(self.client.close)

    def seed(self, title, question='', role='hr_director'):
        token = profile.set(role)
        try:
            repo = dialogs_repository()
            dialog = repo.create(title)
            if question:
                repo.append(dialog.id, 'user', question)
            repo.append(dialog.id, 'agent', 'Скрытый текст ответа', status='processed')
            return dialog.id
        finally:
            profile.reset(token)

    def search(self, q, role='hr_director'):
        response = self.client.get('/prod/dialogs/search', params={'q': q}, headers={'X-Evraz-Profile': role})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_title_and_unopened_dialog_question(self):
        a = self.seed('Ремонт')
        b = self.seed('Общие показатели', 'Какая численность в ремонте за 2025 год?')
        self.seed('Вакансии')
        results = self.search('РЕМОНТ')
        self.assertEqual({r['id'] for r in results}, {a, b})
        self.assertEqual(next(r['snippet'] for r in results if r['id'] == a), '')
        self.assertIn('2025', next(r['snippet'] for r in results if r['id'] == b))
        self.assertEqual(self.search('2025   ремонт')[0]['id'], b)

    def test_russian_yo_and_whitespace(self):
        a = self.seed('Отчёт по персоналу')
        self.assertEqual(self.search('  ОТЧЕТ  ')[0]['id'], a)

    def test_literal_and_empty_query(self):
        self.seed('Показатели')
        for query in ('', '  ', '%', '_', "' OR 1=1 --", 'несуществующее', 'Скрытый текст ответа'):
            with self.subTest(query=query):
                self.assertEqual(self.search(query), [])

    def test_profile_isolation_and_scope(self):
        a = self.seed('Вакансии HR')
        b = self.seed('Вакансии ремонта', role='manager')
        self.assertEqual([r['id'] for r in self.search('вакансии')], [a])
        self.assertEqual([r['id'] for r in self.search('вакансии', 'manager')], [b])
        with patch.dict(os.environ, {'MANAGER_DIRECTION': 'SERV'}):
            self.assertEqual(self.search('вакансии', 'manager'), [])
        with patch.dict(os.environ, {'EVRAZ_REQUIRE_AUTH': '1', 'EVRAZ_HR_DIRECTOR_TOKEN': 'test-token'}):
            self.assertEqual(self.client.get('/prod/dialogs/search?q=вакансии').status_code, 401)

    def test_deleted_and_recent_questions(self):
        a = self.seed('Численность')
        repo = dialogs_repository()
        repo.append(a, 'user', 'Вакансии ремонт')
        self.assertEqual(self.search('вакансии')[0]['id'], a)
        self.assertTrue(repo.delete(a))
        self.assertEqual(self.search('вакансии'), [])

    def test_long_query_and_snippet(self):
        self.assertEqual(self.client.get('/prod/dialogs/search', params={'q': 'a' * 201}).status_code, 422)
        a = self.seed('Отчёт', 'слово ' * 70 + 'текучесть ' + 'слово ' * 70)
        result = self.search('текучесть')[0]
        self.assertEqual(result['id'], a)
        self.assertIn('текучесть', result['snippet'])
        self.assertLessEqual(len(result['snippet']), 142)

    def test_list_contract_unchanged(self):
        a = self.seed('Численность')
        response = self.client.get('/prod/dialogs').json()
        self.assertEqual(set(response[0]), {'id', 'title', 'created_at', 'updated_at'})
        self.assertEqual(response[0]['id'], a)
        before = self.client.get(f'/prod/dialog/{a}').json()
        self.search('численность')
        self.assertEqual(self.client.get(f'/prod/dialog/{a}').json(), before)
