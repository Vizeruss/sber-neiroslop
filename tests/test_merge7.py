import unittest,json
from unittest.mock import patch
from fastapi import Response
from core.diagnostics import LLMFailure
from api import Ask,ask,overview
class Merge(unittest.TestCase):
 def test_official_fallback(self):
  with patch('api.official_ask',side_effect=LLMFailure('sql','transient')):
   response=Response(); r=ask(Ask(question='Сколько сотрудников?'),response)
   self.assertEqual(r['rows'],[[6354]]);self.assertTrue(response.headers['X-Request-ID'])
   self.assertNotIn('rows',ask(Ask(question='Доля IT'),Response()))
 def test_no_fallback_security(self):
  with patch('semantic.reserve.fallback_official') as reserve:
   self.assertIn('запрещено',ask(Ask(question='DELETE FROM f_move'),Response())['answer']);reserve.assert_not_called()
