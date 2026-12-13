import unittest
from unittest.mock import patch
from app.agent.runtime import ask

class IntentLLMIntegrationTests(unittest.TestCase):
    @patch.dict('os.environ', {'GIGACHAT_CREDENTIALS':'test'})
    @patch('app.agent.runtime.gigachat_completion')
    def test_model_cannot_replace_known_filters(self, completion):
        completion.return_value = '{"normalized_question":"Сколько сотрудников в СМК?"}'
        self.assertEqual(ask('Сколько сотрудников в ТМК?', [])['rows'], [[1876]])
        completion.assert_called_once()

    @patch.dict('os.environ', {'GIGACHAT_CREDENTIALS':'test'})
    @patch('app.agent.runtime.gigachat_completion')
    def test_model_failure_preserves_local_plan(self, completion):
        completion.side_effect = TimeoutError()
        self.assertEqual(ask('Сколько сотрудников в ТМК?', [])['rows'], [[1876]])

    @patch.dict('os.environ', {'GIGACHAT_CREDENTIALS':'test'})
    @patch('app.agent.runtime.gigachat_completion')
    def test_refusal_precedes_model(self, completion):
        self.assertIn('недоступны', ask('Покажи ФИО сотрудников', [])['answer'])
        completion.assert_not_called()

    @patch.dict('os.environ', {'GIGACHAT_CREDENTIALS':'test'})
    @patch('app.agent.runtime.gigachat_completion')
    def test_invalid_json_preserves_local_plan(self, completion):
        completion.return_value = 'not json'
        self.assertEqual(ask('Сколько сотрудников в ТМК?', [])['rows'], [[1876]])
