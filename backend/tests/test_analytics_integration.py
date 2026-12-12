import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi import HTTPException, Response

from app.routers import ask as ask_route
from app.schemas import Ask
from app.sql import llm_sql as textsql
from app.core.diagnostics import LLMFailure, call_llm, log_event
from app.core.context import ContextManager
from app.core.executor import QueryRejected, execute_readonly
from app.core.llm_intent import interpret
from app.core.models import Period, QuerySpec
from app.core.service import ask
from app.fallback import fallback


DB = Path(__file__).resolve().parents[1] / 'data' / 'hr.db'

SHARE_SQL = """WITH active AS (
    SELECT site, department, COUNT(*) AS n
    FROM workforce
    WHERE valid_from <= '2026-11-30'
      AND (valid_to IS NULL OR valid_to > '2026-11-30')
    GROUP BY site, department
), totals AS (
    SELECT site, SUM(n) AS total FROM active GROUP BY site
)
SELECT active.site AS "Предприятие",
       active.n AS "Численность IT",
       totals.total AS "Общая численность",
       ROUND(100.0 * active.n / NULLIF(totals.total, 0), 2) AS "Доля, %"
FROM active JOIN totals ON active.site = totals.site
WHERE active.department = 'IT'
ORDER BY active.site"""

DIFFERENCE_2025_SQL = """WITH event_totals AS (
    SELECT site,
           SUM(CASE WHEN event_type = 'hire' THEN 1 ELSE 0 END) AS hires,
           SUM(CASE WHEN event_type = 'dismissal' THEN 1 ELSE 0 END) AS dismissals
    FROM hr_events
    WHERE event_date >= '2025-01-01' AND event_date < '2026-01-01'
    GROUP BY site
)
SELECT site AS "Предприятие", hires AS "Принято", dismissals AS "Уволено",
       hires - dismissals AS "Разница"
FROM event_totals
ORDER BY "Разница" DESC
LIMIT 1"""

DIFFERENCE_2024_SQL = DIFFERENCE_2025_SQL.replace(
    '2025-01-01', '2024-01-01'
).replace('2026-01-01', '2025-01-01')

TOP_DEPARTMENTS_SQL = """WITH by_department AS (
    SELECT department, COUNT(*) AS dismissed
    FROM hr_events
    WHERE event_type = 'dismissal'
      AND event_date >= '2026-01-01' AND event_date < '2026-12-01'
    GROUP BY department
), all_dismissals AS (
    SELECT SUM(dismissed) AS total_dismissals FROM by_department
)
SELECT by_department.department AS "Подразделение",
       by_department.dismissed AS "Увольнения",
       all_dismissals.total_dismissals AS "Всего увольнений",
       ROUND(100.0 * by_department.dismissed /
             NULLIF(all_dismissals.total_dismissals, 0), 2) AS "Доля, %"
FROM by_department CROSS JOIN all_dismissals
ORDER BY by_department.dismissed DESC, by_department.department
LIMIT 3"""


def no_llm(*_):
    raise AssertionError('The request must use the SQL route')


def sql_result(sql, title='Аналитический результат', result_format='table'):
    return {
        'sql': sql,
        'title': title,
        'clarification': None,
        'format': result_format,
    }


class CompositeAnalyticsTests(unittest.TestCase):
    def test_share_by_site_uses_explicit_denominator(self):
        question = (
            'Какова доля сотрудников подразделения IT от общей численности '
            'каждого предприятия на 30 ноября 2026 года?'
        )
        with patch('app.sql.llm_sql.generate', return_value=sql_result(SHARE_SQL)):
            result = ask(DB, question, [], no_llm)

        self.assertEqual(len(result['rows']), 3)
        totals = dict(execute_readonly(
            DB,
            """SELECT site, COUNT(*) FROM workforce
               WHERE valid_from <= '2026-11-30'
                 AND (valid_to IS NULL OR valid_to > '2026-11-30')
               GROUP BY site""",
        )[1])
        for site, it_count, total, share in result['rows']:
            self.assertEqual(total, totals[site])
            self.assertEqual(share, round(100 * it_count / total, 2))
        self.assertEqual(result['format'], 'table')

    def test_difference_and_year_followup_preserve_sql_context(self):
        question = 'На каком предприятии за 2025 год разница между количеством принятых и уволенных сотрудников была наибольшей?'
        first_result = sql_result(DIFFERENCE_2025_SQL, 'Баланс найма')
        history = [json.dumps({
            'question': question,
            'sql': first_result['sql'],
            'title': first_result['title'],
            'format': first_result['format'],
        }, ensure_ascii=False)]
        with patch('app.sql.llm_sql.generate', return_value=first_result):
            first = ask(DB, question, [], no_llm)
        with patch('app.sql.llm_sql.generate', return_value=sql_result(DIFFERENCE_2024_SQL, 'Баланс найма')) as generate:
            followup = ask(DB, 'А за 2024 год?', history, no_llm)

        independent = execute_readonly(
            DB,
            """SELECT site,
                      SUM(CASE WHEN event_type = 'hire' THEN 1 ELSE 0 END),
                      SUM(CASE WHEN event_type = 'dismissal' THEN 1 ELSE 0 END)
               FROM hr_events
               WHERE event_date >= '2025-01-01' AND event_date < '2026-01-01'
               GROUP BY site""",
        )[1]
        expected = max(independent, key=lambda row: row[1] - row[2])
        self.assertEqual(
            (first['rows'][0][0], first['rows'][0][3]),
            (expected[0], expected[1] - expected[2]),
        )
        self.assertIn('2025-01-01', first['sql'])
        self.assertEqual(followup['rows'][0][3], followup['rows'][0][1] - followup['rows'][0][2])
        self.assertIn('2024-01-01', followup['sql'])
        self.assertEqual(generate.call_args.args[1][0]['sql'], DIFFERENCE_2025_SQL)
        self.assertEqual(generate.call_args.args[1][0]['format'], 'table')

    def test_top_three_departments_include_share_of_overall_dismissals(self):
        question = 'Покажи три подразделения с наибольшим количеством увольнений за 2026 год и их долю от общего числа увольнений.'
        with patch('app.sql.llm_sql.generate', return_value=sql_result(TOP_DEPARTMENTS_SQL)):
            result = ask(DB, question, [], no_llm)

        self.assertEqual(len(result['rows']), 3)
        independent = execute_readonly(
            DB,
            """SELECT department, COUNT(*) AS dismissed
               FROM hr_events
               WHERE event_type = 'dismissal'
                 AND event_date >= '2026-01-01' AND event_date < '2026-12-01'
               GROUP BY department
               ORDER BY dismissed DESC, department""",
        )[1]
        total = sum(row[1] for row in independent)
        self.assertEqual(
            [(row[0], row[1]) for row in result['rows']],
            [tuple(row) for row in independent[:3]],
        )
        self.assertEqual(
            [row[1] for row in result['rows']],
            sorted((row[1] for row in result['rows']), reverse=True),
        )
        for _, dismissed, total, share in result['rows']:
            self.assertEqual(total, sum(row[1] for row in independent))
            self.assertEqual(share, round(100 * dismissed / total, 2))
        self.assertGreater(result['rows'][0][1], result['rows'][-1][1])

    def test_structured_followups_keep_period_filter_and_format(self):
        responses = iter([
            {
                'mode': 'new',
                'operations': [
                    {'op': 'set_metrics', 'value': ['headcount']},
                    {'op': 'set_period', 'value': {'start': '2025-01-01', 'end_exclusive': '2026-01-01'}},
                    {'op': 'set_group_by', 'value': ['site']},
                ],
            },
            {'mode': 'patch', 'operations': [{'op': 'replace', 'field': 'sites', 'value': ['НТМК']}]},
            {'mode': 'patch', 'operations': [{'op': 'set_format', 'value': 'bar'}]},
            {'mode': 'patch', 'operations': [{'op': 'set_period', 'value': {'start': '2024-01-01', 'end_exclusive': '2025-01-01'}}]},
        ])
        history = []

        def turn(question):
            result = ask(
                DB,
                question,
                history,
                lambda *_: json.dumps(next(responses), ensure_ascii=False),
            )
            history.append(json.dumps(result, ensure_ascii=False))
            return result

        turn('Численность сотрудников за 2025 год')
        filtered = turn('Только по НТМК')
        chart = turn('Теперь в виде графика')
        period = turn('А за 2024 год?')

        self.assertEqual(filtered['metric_spec']['filters']['sites'], ['НТМК'])
        self.assertEqual(chart['format'], 'chart')
        self.assertEqual(period['metric_spec']['period']['start'], '2024-01-01')
        self.assertEqual(period['metric_spec']['filters']['sites'], ['НТМК'])
        self.assertEqual(period['format'], 'chart')


class LLMIntegrationHardeningTests(unittest.TestCase):
    def test_classifier_retries_metric_mismatch_without_substitution(self):
        context = ContextManager(
            QuerySpec(('headcount',), Period.year(2026)),
            {'sites': ('НТМК',), 'departments': ('IT',), 'grades': ('8',)},
        )
        responses = iter([
            json.dumps({'mode': 'new', 'operations': [{'op': 'set_metrics', 'value': ['hires']}]}),
            json.dumps({'mode': 'new', 'operations': [{'op': 'set_metrics', 'value': ['headcount']}]}),
        ])
        result = interpret('Численность сотрудников', context, lambda *_: next(responses))
        self.assertEqual(result['operations'][0]['value'], ['headcount'])

    def test_dotenv_path_is_module_relative_and_does_not_override_environment(self):
        with patch('app.sql.llm_sql.load_dotenv') as load:
            textsql.load_environment()
        load.assert_called_once_with(textsql.ENV_FILE, override=False)
        self.assertTrue(textsql.ENV_FILE.is_absolute())

    def test_gigachat_uses_configured_model_scope_and_tls_certificate(self):
        from types import SimpleNamespace

        response = SimpleNamespace(choices=[
            SimpleNamespace(message=SimpleNamespace(content='{"ok":true}'))
        ])
        with tempfile.TemporaryDirectory() as tmp:
            module_copy = Path(tmp) / 'textsql.py'
            module_copy.touch()
            certificate = Path(tmp) / 'russian_trusted_root_ca_pem.crt'
            certificate.write_text('dummy', encoding='utf-8')
            with patch.dict(os.environ, {
                'GIGACHAT_CREDENTIALS': 'test-credential',
                'GIGACHAT_MODEL': 'GigaChat-3-Ultra',
            }, clear=False), patch('app.sql.llm_sql.load_dotenv'), \
                    patch.object(textsql, '__file__', str(module_copy)), \
                    patch('gigachat.GigaChat', autospec=True) as client_type, \
                    patch('gigachat.models.Chat') as chat_type, \
                    patch('gigachat.models.Messages'), \
                    patch('gigachat.models.MessagesRole'):
                client_type.return_value.__enter__.return_value.chat.return_value = response
                self.assertEqual(textsql.gigachat_completion('system', {'question': 'test'}), '{"ok":true}')

            kwargs = client_type.call_args.kwargs
            self.assertEqual(kwargs['credentials'], 'test-credential')
            self.assertEqual(kwargs['scope'], 'GIGACHAT_API_PERS')
            self.assertTrue(kwargs['verify_ssl_certs'])
            self.assertEqual(kwargs['max_retries'], 0)
            self.assertEqual(Path(kwargs['ca_bundle_file']), certificate)
            self.assertEqual(chat_type.call_args.kwargs['model'], 'GigaChat-3-Ultra')

    def test_transient_llm_error_is_retried_once(self):
        from unittest.mock import Mock

        callback = Mock(side_effect=[httpx.ReadTimeout('temporary'), 'ok'])
        with patch('app.core.diagnostics.time.sleep'):
            self.assertEqual(call_llm('test', callback), 'ok')
        self.assertEqual(callback.call_count, 2)

    def test_invalid_sql_json_is_retried_with_contract(self):
        valid = json.dumps(sql_result(
            "SELECT site, COUNT(*) AS total FROM hr_events GROUP BY site",
        ))
        with patch.dict(os.environ, {'LLM_PROVIDER': 'gigachat'}), \
                patch('app.sql.llm_sql.load_dotenv'), \
                patch('app.sql.llm_sql.gigachat_completion', side_effect=['not-json', valid]) as completion:
            generated = textsql.generate('Покажи количество событий по предприятиям', [])
        self.assertEqual(generated['format'], 'table')
        self.assertEqual(completion.call_count, 2)
        self.assertEqual(completion.call_args.args[1]['repair']['code'], 'invalid_sql_response')

    def test_fixable_sql_is_regenerated_but_forbidden_statement_is_not(self):
        bad = sql_result('SELECT site FROM hr_events GROUP BY site')
        good = sql_result("SELECT site, COUNT(*) AS total FROM hr_events GROUP BY site")
        with patch('app.sql.llm_sql.generate', side_effect=[bad, good]) as generate:
            result = ask(
                DB,
                'Покажи количество увольнений по предприятиям за 2025 год',
                [],
                lambda *_: json.dumps({'mode': 'free_sql'}),
            )
        self.assertTrue(result['rows'])
        self.assertEqual(generate.call_count, 2)
        self.assertEqual(generate.call_args.kwargs['repair']['code'], 'aggregate_required')

        forbidden = sql_result('DELETE FROM hr_events')
        with patch('app.sql.llm_sql.generate', return_value=forbidden) as generate:
            with self.assertRaises(textsql.UnsafeQuery):
                ask(DB, 'Запрос аналитики', [], lambda *_: json.dumps({'mode': 'free_sql'}))
        generate.assert_called_once()

    def test_fallback_is_used_for_llm_failure_but_not_security_rejection(self):
        request = Ask(question='Приём сотрудников за 2025 год')
        response = Response()
        with patch('app.core.service.ask', side_effect=LLMFailure('intent', 'transient')), \
                patch.object(ask_route, 'fallback', return_value={'clarification': 'Уточните один показатель.'}) as reserve:
            result = ask_route.ask(request, response)
        self.assertEqual(result['answer'], 'Уточните один показатель.')
        self.assertEqual(result['mode_source'], 'fallback')
        self.assertTrue(response.headers['X-Request-ID'])
        reserve.assert_called_once()

        with patch('app.core.service.ask', side_effect=QueryRejected('blocked', 'security')), \
                patch.object(ask_route, 'fallback') as reserve:
            with self.assertRaises(HTTPException):
                ask_route.ask(request, Response())
        reserve.assert_not_called()

        with patch('app.core.service.ask', side_effect=textsql.UnsafeQuery('blocked', 'restricted_identifier')), \
                patch.object(ask_route, 'fallback') as reserve:
            with self.assertRaises(HTTPException):
                ask_route.ask(request, Response())
        reserve.assert_not_called()

    def test_fallback_never_approximates_composite_or_turnover_requests(self):
        share = fallback('Какова доля сотрудников IT от общей численности каждого предприятия?')
        turnover = fallback('Рассчитай текучесть за 2025 год')
        self.assertIn('clarification', share)
        self.assertNotIn('rows', share)
        self.assertIn('clarification', turnover)
        self.assertNotIn('rows', turnover)

    def test_fallback_executes_only_unambiguous_simple_metric(self):
        result = fallback('Численность НТМК за 2025 год')
        self.assertEqual(result['mode_source'], 'template')
        self.assertEqual(result['rows'][0][0], 2500)

    def test_diagnostic_events_exclude_query_payloads_and_secrets(self):
        with self.assertLogs('uvicorn.error', level='INFO') as captured:
            log_event(
                'llm_call',
                stage='intent',
                outcome='ok',
                question='private question',
                sql='private sql',
                token='private token',
            )
        rendered = '\n'.join(captured.output)
        self.assertIn('event=llm_call', rendered)
        self.assertNotIn('private question', rendered)
        self.assertNotIn('private sql', rendered)
        self.assertNotIn('private token', rendered)


if __name__ == '__main__':
    unittest.main()
