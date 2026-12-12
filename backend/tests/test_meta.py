import unittest

from fastapi.testclient import TestClient

from app.main import create_app
from app.reference import DEPARTMENTS, SITES


class MetaTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app())

    def test_returns_reference_data(self):
        body = self.client.get('/meta').json()

        self.assertEqual(
            sorted(body['sites']),
            sorted(SITES),
        )
        self.assertEqual(
            sorted(body['departments']),
            sorted(DEPARTMENTS),
        )
        self.assertEqual(body['years'], [2023, 2024, 2025, 2026])
        self.assertEqual(body['report_end'], '2026-11-30')
        self.assertTrue(body['grades'])


if __name__ == '__main__':
    unittest.main()
