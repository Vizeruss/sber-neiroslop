"""HTTP-контракт `/prod`: диалоги, сообщения и их фоновая обработка."""

import asyncio
import sqlite3
import tempfile
import unittest
import uuid
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from app.agent.diagnostics import LLMFailure
from app.db import dialogs_repository
from app.dialog_processing import PROCESSING_FAILED
from app.main import create_app
from app.routers.prod import append_message
from app.schemas import DialogMessageCreate
from fastapi import BackgroundTasks
from fastapi.testclient import TestClient

UUID4_PATTERN = (
    r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'
)


class DialogTestCase(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = Path(directory.name) / 'dialogs.db'

        storage = patch('app.settings.DIALOGS_DB', self.database)
        storage.start()
        self.addCleanup(storage.stop)

        self.client = TestClient(create_app())

    def create_dialog(self, title='Численность'):
        response = self.client.post('/prod/dialogs', json={'title': title})
        self.assertEqual(response.status_code, 201)
        return response.json()

    def add_message(
        self,
        dialog_id,
        kind='user',
        message='Сколько сотрудников?',
        attachments=(),
    ):
        response = self.client.post(
            f'/prod/dialog/{dialog_id}/messages',
            data={'type': kind, 'message': message},
            files=[
                ('attachments', (name, data, mime))
                for name, data, mime in attachments
            ] or None,
        )
        self.assertEqual(response.status_code, 201)
        return response.json()

    def stored(self, dialog_id):
        return self.client.get(f'/prod/dialog/{dialog_id}').json()


class ProdDialogTests(DialogTestCase):
    """Хранилище: обработку агента подменяет заглушка, статусы остаются как есть."""

    def setUp(self):
        super().setUp()
        processing = patch('app.routers.prod.process_message')
        self.process = processing.start()
        self.addCleanup(processing.stop)

    def test_created_dialog_is_listed_and_written_to_file(self):
        dialog = self.create_dialog()

        self.assertRegex(dialog['id'], UUID4_PATTERN)
        self.assertEqual(dialog['title'], 'Численность')
        self.assertEqual(dialog['created_at'], dialog['updated_at'])
        self.assertEqual(self.client.get('/prod/dialogs').json(), [dialog])
        self.assertTrue(self.database.is_file())

    def test_dialog_survives_new_app_instance(self):
        dialog = self.create_dialog()
        self.add_message(dialog['id'])
        self.add_message(dialog['id'], 'agent', 'Получено строк 6.')

        restarted = TestClient(create_app())

        self.assertEqual(restarted.get('/prod/dialogs').json()[0]['id'], dialog['id'])
        self.assertEqual(
            [
                (message['sort'], message['type'], message['message'], message['status'])
                for message in restarted.get(f"/prod/dialog/{dialog['id']}").json()
            ],
            [
                (1, 'user', 'Сколько сотрудников?', 'pending'),
                (2, 'agent', 'Получено строк 6.', 'processed'),
            ],
        )

    def test_messages_come_back_in_order_with_empty_attachments(self):
        dialog = self.create_dialog()
        self.add_message(dialog['id'])

        messages = self.stored(dialog['id'])

        self.assertEqual(messages, [{
            'sort': 1,
            'type': 'user',
            'message': 'Сколько сотрудников?',
            'attachments': [],
            'status': 'pending',
        }])

    def test_message_keeps_text_and_attachments(self):
        dialog = self.create_dialog()

        message = self.add_message(
            dialog['id'],
            attachments=[('headcount-2025.csv', b'enterprise,hc\n', 'text/csv')],
        )

        attachment = message['attachments'][0]
        self.assertEqual(message['message'], 'Сколько сотрудников?')
        self.assertEqual(message['status'], 'pending')
        self.assertEqual(attachment['name'], 'headcount-2025.csv')
        self.assertEqual(attachment['mime'], 'text/csv')
        self.assertTrue(attachment['id'])
        self.assertEqual(self.stored(dialog['id']), [message])
        with closing(sqlite3.connect(self.database)) as db:
            stored = db.execute('SELECT data FROM attachments').fetchone()[0]
        self.assertEqual(bytes(stored), b'enterprise,hc\n')

    def test_attachment_without_text_is_accepted(self):
        dialog = self.create_dialog()

        message = self.add_message(
            dialog['id'],
            message='',
            attachments=[('report.txt', b'rows: 6', 'text/plain')],
        )

        self.assertEqual(message['message'], '')
        self.assertEqual(message['status'], 'processed')
        self.assertEqual([a['name'] for a in message['attachments']], ['report.txt'])
        self.process.assert_not_called()

    def test_agent_message_is_not_processed(self):
        dialog = self.create_dialog()
        message = self.add_message(dialog['id'], 'agent', 'Готовый ответ')

        self.process.assert_not_called()
        self.assertEqual(message['status'], 'processed')

    def test_oversized_attachment_is_rejected(self):
        dialog = self.create_dialog()

        response = self.client.post(
            f"/prod/dialog/{dialog['id']}/messages",
            data={'type': 'user', 'message': 'Смотри файл'},
            files=[('attachments', ('big.bin', b'x' * 5_000_001, 'application/octet-stream'))],
        )

        self.assertEqual(response.status_code, 413)
        self.assertEqual(self.stored(dialog['id']), [])

    def test_appending_message_bumps_updated_at_and_reorders_list(self):
        first = self.create_dialog('Первый')
        second = self.create_dialog('Второй')
        with closing(sqlite3.connect(self.database)) as db:
            db.execute(
                'UPDATE dialogs SET updated_at = ? WHERE id IN (?, ?)',
                ('2026-12-12T10:00:00+00:00', first['id'], second['id']),
            )
            db.commit()
        self.add_message(first['id'])

        listed = self.client.get('/prod/dialogs').json()

        self.assertEqual([dialog['title'] for dialog in listed], ['Первый', 'Второй'])
        self.assertGreater(
            listed[0]['updated_at'], '2026-12-12T10:00:00+00:00'
        )

    def test_unknown_and_invalid_dialog_ids(self):
        missing = str(uuid.uuid4())
        self.assertEqual(
            self.client.get(f'/prod/dialog/{missing}').status_code, 404
        )
        self.assertEqual(
            self.client.post(
                f'/prod/dialog/{missing}/messages',
                data={'type': 'user', 'message': 'Сколько сотрудников?'},
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.delete(f'/prod/dialog/{missing}').status_code, 404
        )
        self.process.assert_not_called()

        not_uuid4 = str(uuid.uuid1())
        self.assertEqual(
            self.client.get(f'/prod/dialog/{not_uuid4}').status_code, 422
        )
        self.assertEqual(
            self.client.get('/prod/dialog/not-a-uuid').status_code, 422
        )

    def test_invalid_title_and_message_are_rejected(self):
        self.assertEqual(
            self.client.post('/prod/dialogs', json={'title': ''}).status_code, 422
        )
        dialog = self.create_dialog()
        for body in (
            {'type': 'system', 'message': 'текст'},
            {'type': 'user', 'message': ''},
        ):
            self.assertEqual(
                self.client.post(
                    f"/prod/dialog/{dialog['id']}/messages", data=body
                ).status_code,
                422,
            )

    def test_delete_removes_dialog_with_messages(self):
        dialog = self.create_dialog()
        self.add_message(
            dialog['id'],
            attachments=[('report.txt', b'rows: 6', 'text/plain')],
        )

        self.assertEqual(
            self.client.delete(f"/prod/dialog/{dialog['id']}").status_code, 204
        )
        self.assertEqual(
            self.client.get(f"/prod/dialog/{dialog['id']}").status_code, 404
        )
        with closing(sqlite3.connect(self.database)) as db:
            remaining = db.execute('SELECT COUNT(*) FROM messages').fetchone()[0]
            attachments = db.execute('SELECT COUNT(*) FROM attachments').fetchone()[0]
        self.assertEqual(remaining, 0)
        self.assertEqual(attachments, 0)

    def test_old_database_without_status_column_is_migrated(self):
        dialog_id = str(uuid.uuid4())
        with closing(sqlite3.connect(self.database)) as db:
            db.executescript("""
                CREATE TABLE dialogs (
                    id TEXT PRIMARY KEY, title TEXT NOT NULL,
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL
                );
                CREATE TABLE messages (
                    dialog_id TEXT NOT NULL REFERENCES dialogs (id) ON DELETE CASCADE,
                    sort INTEGER NOT NULL,
                    type TEXT NOT NULL CHECK (type IN ('user', 'agent')),
                    message TEXT NOT NULL,
                    PRIMARY KEY (dialog_id, sort)
                );
                CREATE TABLE attachments (
                    id TEXT PRIMARY KEY,
                    dialog_id TEXT NOT NULL REFERENCES dialogs (id) ON DELETE CASCADE,
                    sort INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    mime TEXT NOT NULL,
                    data BLOB NOT NULL
                );
            """)
            db.execute(
                'INSERT INTO dialogs (id, title, created_at, updated_at) '
                'VALUES (?, ?, ?, ?)',
                (dialog_id, 'Старый', '2026-12-01T10:00:00+00:00',
                 '2026-12-01T10:00:00+00:00'),
            )
            db.execute(
                "INSERT INTO messages (dialog_id, sort, type, message) "
                "VALUES (?, 1, 'user', 'Старый вопрос')",
                (dialog_id,),
            )
            db.commit()

        messages = self.stored(dialog_id)

        self.assertEqual(messages[0]['status'], 'processed')
        self.assertTrue(self.add_message(dialog_id)['status'] == 'pending')


class ProdDialogProcessingTests(DialogTestCase):
    """Фоновая обработка: вопрос проходит агента, ответ дописывается сервером."""

    def test_router_only_queues_processing(self):
        dialog = self.create_dialog()
        background = BackgroundTasks()

        message = asyncio.run(append_message(
            uuid.UUID(dialog['id']),
            background,
            DialogMessageCreate(message='Сколько сотрудников?'),
            [],
            dialogs_repository(),
        ))

        self.assertEqual(message['status'], 'pending')
        self.assertEqual(len(background.tasks), 1)
        self.assertEqual(
            [
                (stored['sort'], stored['type'], stored['message'], stored['status'])
                for stored in self.stored(dialog['id'])
            ],
            [(message['sort'], 'user', 'Сколько сотрудников?', 'pending')],
        )

    def test_user_message_is_processed_and_gets_agent_reply(self):
        dialog = self.create_dialog()
        with patch('app.dialog_processing.ask', return_value={'answer': 'Готово'}) as ask:
            sent = self.add_message(dialog['id'], message='Вопрос')

        self.assertEqual(sent['status'], 'pending')
        ask.assert_called_once_with('Вопрос', [])
        self.assertEqual(
            [
                (message['sort'], message['type'], message['message'], message['status'])
                for message in self.stored(dialog['id'])
            ],
            [
                (1, 'user', 'Вопрос', 'processed'),
                (2, 'agent', 'Готово', 'processed'),
            ],
        )

    def test_report_answer_is_stored_as_text(self):
        dialog = self.create_dialog()
        report = {
            'columns': ['Предприятие', 'Численность'],
            'rows': [['ТМК', 6354]],
            'title': 'Численность по предприятиям',
            'text_summary': 'Получено строк: 1.',
        }
        with patch('app.dialog_processing.ask', return_value=report):
            self.add_message(dialog['id'], message='Численность по предприятиям?')

        agent = self.stored(dialog['id'])[-1]
        self.assertEqual(agent['type'], 'agent')
        self.assertIn('Численность по предприятиям', agent['message'])
        self.assertIn('ТМК · 6354', agent['message'])

    def test_llm_failure_uses_reserve_mode(self):
        dialog = self.create_dialog()
        with patch(
            'app.dialog_processing.ask',
            side_effect=LLMFailure('sql', 'transient'),
        ):
            self.add_message(dialog['id'], message='Сколько сотрудников?')

        agent = self.stored(dialog['id'])[-1]
        self.assertEqual(agent['type'], 'agent')
        self.assertIn('6354', agent['message'])
        self.assertEqual(agent['status'], 'processed')

    def test_processing_error_is_reported_without_details(self):
        dialog = self.create_dialog()
        with patch('app.dialog_processing.ask', side_effect=RuntimeError('secret')):
            self.add_message(dialog['id'], message='Вопрос')

        messages = self.stored(dialog['id'])
        self.assertEqual(messages[0]['status'], 'processed')
        self.assertEqual(messages[-1]['type'], 'agent')
        self.assertEqual(messages[-1]['message'], PROCESSING_FAILED)
        self.assertNotIn('secret', messages[-1]['message'])


if __name__ == '__main__':
    unittest.main()
