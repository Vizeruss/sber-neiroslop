import unittest

from fastapi.testclient import TestClient

from app.main import create_app
from app.semantic.source import connect


class MetaTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app())

    def test_returns_reference_data_from_official_database(self):
        body = self.client.get('/meta').json()

        with connect() as connection:
            sites = {
                row[0]
                for row in connection.execute(
                    'SELECT DISTINCT ent_name FROM v_org_path WHERE ent_name IS NOT NULL'
                )
            }
            departments = {
                row[0]
                for row in connection.execute(
                    'SELECT DISTINCT shop_name FROM v_org_path WHERE shop_name IS NOT NULL'
                )
            }
            grades = {
                str(row[0])
                for row in connection.execute('SELECT grade_cd FROM d_grade')
            }

        self.assertEqual(set(body['sites']), sites)
        self.assertEqual(set(body['departments']), departments)
        self.assertEqual(set(body['grades']), grades)
        self.assertEqual(body['years'], [2022, 2023, 2024, 2025, 2026])
        self.assertEqual(body['report_end'], '2026-11-30')


if __name__ == '__main__':
    unittest.main()
