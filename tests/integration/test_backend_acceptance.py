"""Приёмочные сценарии бэкенда через настоящий HTTP и живой GigaChat."""

import time
import unittest
import uuid

import httpx
from app.dialog_processing import PROCESSING_FAILED
from support import (
    LLM_READY,
    POLL_TIMEOUT,
    BackendServer,
    wait_for_answer,
)

SERVER = None


def setUpModule():
    global SERVER
    SERVER = BackendServer()
    SERVER.start()


def tearDownModule():
    SERVER.stop()


def client(timeout=30):
    return httpx.Client(
        base_url=SERVER.base_url, timeout=timeout, trust_env=False
    )


class BackendHealthTests(unittest.TestCase):
    def test_health_reports_backend(self):
        with client() as http:
            response = http.get('/health')

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['status'], 'ok')
        self.assertTrue(body['database'])
        self.assertEqual(body['report_end'], '2026-11-30')
        if LLM_READY:
            self.assertTrue(body['llm_configured'])


class DialogAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.http = client()
        self.addCleanup(self.http.close)
        response = self.http.post('/prod/dialogs', json={'title': 'Приёмка'})
        self.assertEqual(response.status_code, 201)
        self.dialog = response.json()

    def post_message(self, message='', kind='user', files=None):
        return self.http.post(
            f"/prod/dialog/{self.dialog['id']}/messages",
            data={'type': kind, 'message': message},
            files=files,
        )

    def messages(self):
        return self.http.get(f"/prod/dialog/{self.dialog['id']}").json()

    def test_question_is_queued_and_processed(self):
        response = self.post_message('Сколько сотрудников?')

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['status'], 'pending')

        messages = wait_for_answer(self.http, self.dialog['id'])
        self.assertEqual(
            [(message['type'], message['status']) for message in messages],
            [('user', 'processed'), ('agent', 'processed')],
        )
        self.assertIn('6354', messages[1]['message'])

    def test_headcount_by_enterprise_is_processed(self):
        response = self.post_message('Численность по предприятиям за 2025 год')

        self.assertEqual(response.status_code, 201)
        reply = wait_for_answer(self.http, self.dialog['id'])[-1]
        self.assertEqual(reply['type'], 'agent')
        self.assertIn('Получено строк: 6', reply['message'])
        self.assertNotEqual(reply['message'], PROCESSING_FAILED)

    @unittest.skipUnless(LLM_READY, 'нет GIGACHAT_CREDENTIALS или сертификата')
    def test_gigachat_answers_conversation(self):
        response = self.post_message('Привет')

        self.assertEqual(response.status_code, 201)
        reply = wait_for_answer(
            self.http, self.dialog['id'], timeout=POLL_TIMEOUT
        )[-1]['message']
        self.assertTrue(reply.strip())
        self.assertNotEqual(reply, PROCESSING_FAILED)
        self.assertNotIn('GigaChat временно недоступен', reply)
        self.assertRegex(reply, '[А-Яа-яЁё]')

    def test_agent_message_is_not_processed(self):
        response = self.post_message('Готовый ответ', kind='agent')

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['status'], 'processed')
        time.sleep(0.8)
        self.assertEqual(len(self.messages()), 1)

    def test_attachment_only_message_is_not_processed(self):
        response = self.post_message(
            files={'attachments': ('report.txt', b'rows: 6', 'text/plain')}
        )

        self.assertEqual(response.status_code, 201)
        body = response.json()
        self.assertEqual(body['status'], 'processed')
        self.assertEqual(
            [attachment['name'] for attachment in body['attachments']],
            ['report.txt'],
        )
        time.sleep(0.8)
        self.assertEqual(len(self.messages()), 1)

    def test_unknown_dialog_is_rejected(self):
        response = self.http.post(
            f'/prod/dialog/{uuid.uuid4()}/messages',
            data={'type': 'user', 'message': 'Сколько сотрудников?'},
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {'detail': 'Диалог не найден'})

    def test_empty_message_is_rejected(self):
        response = self.post_message('')

        self.assertEqual(response.status_code, 422)
        time.sleep(0.2)
        self.assertEqual(self.messages(), [])


class AskApiTests(unittest.TestCase):
    def test_supported_question_returns_report(self):
        with client() as http:
            response = http.post(
                '/ask',
                json={'question': 'Сколько сотрудников?', 'history': []},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['rows'], [[6354]])

    @unittest.skipUnless(LLM_READY, 'нет GIGACHAT_CREDENTIALS или сертификата')
    def test_gigachat_answers_question(self):
        with client(timeout=90) as http:
            response = http.post(
                '/ask',
                json={'question': 'Привет', 'history': []},
            )

        self.assertEqual(response.status_code, 200)
        answer = response.json().get('answer', '')
        self.assertTrue(answer.strip())
        self.assertNotIn('GigaChat временно недоступен', answer)


@unittest.skipUnless(LLM_READY, 'нет GIGACHAT_CREDENTIALS или сертификата')
class GigaChatApiTests(unittest.TestCase):
    def test_client_returns_text(self):
        from app.agent.llm import gigachat_completion

        text = gigachat_completion(
            'Ты — тестовый ассистент. Ответь одним словом.',
            {'question': 'Скажи: работает'},
        )

        self.assertTrue(text.strip())


if __name__ == '__main__':
    unittest.main()
