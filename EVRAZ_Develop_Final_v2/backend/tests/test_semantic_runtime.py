import json
import unittest
from unittest.mock import patch

from app.agent.runtime import ask
from app.overview import build_overview
from app.semantic.check_reference import equal
from app.semantic.executor import execute
from app.semantic.source import OFFICIAL


class OfficialDatasetTests(unittest.TestCase):
    def test_reference_queries_match_expected_rows(self):
        blocked = {'Q11', 'Q12', 'Q19', 'Q21', 'Q22', 'Q23', 'Q28'}
        cases = json.loads(
            (OFFICIAL / 'typical_queries_open.json').read_text(encoding='utf-8-sig')
        )
        for case in cases:
            if not case.get('sql'):
                continue
            with self.subTest(case=case['id']):
                if case['id'] in blocked:
                    with self.assertRaises(Exception):
                        execute(case['sql'])
                else:
                    self.assertTrue(equal(execute(case['sql'])['rows'], case['rows']))

    def test_overview_counts_official_headcount(self):
        self.assertEqual(build_overview(2026)['headcount'], 6354)

    def test_supported_ask_uses_official_plan_without_llm(self):
        with patch('app.agent.runtime.gigachat_completion') as completion:
            response = ask('Сколько сотрудников?', [])
        self.assertEqual(response['rows'], [[6354]])
        completion.assert_not_called()

    def test_headcount_by_enterprise_for_year_uses_plan(self):
        with patch('app.agent.runtime.gigachat_completion') as completion:
            response = ask('Численность по предприятиям за 2025 год', [])
        self.assertEqual(len(response['rows']), 6)
        self.assertEqual(sum(row[1] for row in response['rows']), 6265)
        completion.assert_not_called()

    def test_executor_rejects_personal_and_mutating_sql(self):
        for query in (
            'DELETE FROM d_emp',
            'SELECT fio FROM d_emp',
            'SELECT salary FROM f_assign',
            "SELECT avg_sal FROM f_hc_month",
            "SELECT emp_id FROM f_move",
            "SELECT load_extension('x')",
        ):
            with self.subTest(query=query), self.assertRaises(Exception):
                execute(query)


if __name__ == '__main__':
    unittest.main()
