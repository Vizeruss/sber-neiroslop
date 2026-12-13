import unittest
from pathlib import Path

import app.fallback as fallback_module
from app.core.service import domains
from app.reference import DEPARTMENTS, SITES
from app.sql.llm_sql import SCHEMA

DB = Path(__file__).resolve().parents[1] / 'data' / 'hr.db'


class ReferenceTests(unittest.TestCase):
    def test_reference_matches_database(self):
        values = domains(DB)
        self.assertEqual(tuple(sorted(SITES)), tuple(sorted(values['sites'])))
        self.assertEqual(
            tuple(sorted(DEPARTMENTS)),
            tuple(sorted(values['departments'])),
        )

    def test_schema_lists_every_site_and_department(self):
        for site in SITES:
            self.assertIn(f'- {site}', SCHEMA)
        for department in DEPARTMENTS:
            self.assertIn(f'- {department}', SCHEMA)

    def test_fallback_uses_shared_reference(self):
        self.assertEqual(fallback_module.SITES, SITES)
        self.assertEqual(fallback_module.DEPARTMENTS, DEPARTMENTS)


if __name__ == '__main__':
    unittest.main()
