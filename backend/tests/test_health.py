import unittest

from fastapi.testclient import TestClient

from app.main import create_app


class HealthTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app())

    def test_reports_service_state(self):
        response = self.client.get('/health')

        self.assertEqual(response.status_code, 200)

        body = response.json()
        self.assertEqual(body['status'], 'ok')
        self.assertTrue(body['database'])
        self.assertIn('version', body)
        self.assertIn('llm_configured', body)
        self.assertEqual(body['report_end'], '2026-11-30')


if __name__ == '__main__':
    unittest.main()
