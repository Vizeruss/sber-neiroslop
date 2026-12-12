import json
import unittest
from pathlib import Path

from app.core.service import ask
from dialogue import followup
from app.fallback import fallback
from intent import classify, validate_turnover
from planner import plan, resolve
from app.sql.llm_sql import generate

DB = Path(__file__).resolve().parents[1] / "data" / "hr.db"
AGE_QUESTION = (
    "Покажи средний возраст сотрудников по предприятиям ЕВРАЗ "
    "на 30 ноября 2026 года"
)


def no_llm(*_args):
    raise AssertionError("This question must be handled without an LLM call")


class RoutingRegressionTests(unittest.TestCase):
    def test_age_is_not_rewritten_as_headcount(self):
        response = ask(DB, AGE_QUESTION, [], no_llm)
        self.assertIn("нет дат рождения", response["answer"])
        self.assertIn("Не буду подменять", response["answer"])
        self.assertNotIn("rows", response)

    def test_age_routes_to_text_to_sql_clarification(self):
        self.assertEqual(classify(AGE_QUESTION, []), {
            "action": "query",
            "question": AGE_QUESTION,
        })
        self.assertEqual(resolve(AGE_QUESTION, None), None)
        self.assertIsNone(followup(AGE_QUESTION, {"metric": "headcount"}))
        self.assertIn("нет дат рождения", generate(AGE_QUESTION, [])["clarification"])

    def test_fallback_does_not_count_employees_as_age(self):
        response = fallback(AGE_QUESTION)
        self.assertIn("нет дат рождения", response["clarification"])
        self.assertNotIn("rows", response)
        self.assertNotIn("sql", response)

    def test_turnover_comparison_defaults_to_total(self):
        spec = validate_turnover({"years": [2024, 2025]})
        self.assertEqual(spec["group"], "total")
        self.assertEqual(spec["format"], "chart")
        planned = plan(spec)
        self.assertEqual(planned["format"], "chart")
        legacy_spec = resolve(
            "Сравни текучесть кадров за 2024 и 2025 годы",
            None,
        )
        self.assertEqual(legacy_spec["group"], "total")
        self.assertEqual(legacy_spec["format"], "chart")
        self.assertEqual(plan(legacy_spec)["format"], "chart")

    def test_turnover_comparison_returns_chronological_annual_bars(self):
        response = ask(
            DB,
            "Сравни текучесть кадров за 2024 и 2025 годы",
            [],
            no_llm,
        )
        self.assertEqual(response["columns"], ["Год", "Текучесть (%)"])
        self.assertEqual([row[0] for row in response["rows"]], ["2024", "2025"])
        self.assertEqual(response["presentation"]["format"], "bar")
        self.assertEqual(response["presentation"]["charts"][0]["type"], "bar")
        self.assertEqual(len(response["rows"]), 2)

    def test_turnover_comparison_by_site_uses_year_series(self):
        response = ask(
            DB,
            "Сравни текучесть по предприятиям за 2024 и 2025 годы",
            [],
            no_llm,
        )
        chart = response["presentation"]["charts"][0]
        self.assertEqual(response["columns"], [
            "Предприятие",
            "Год",
            "Текучесть (%)",
        ])
        self.assertEqual(response["presentation"]["format"], "grouped_bar")
        self.assertIn("По предприятиям", response["title"])
        self.assertEqual(chart["x"], "site")
        self.assertEqual(chart["series_by"], "year")
        self.assertEqual(
            [row["year"] for row in chart["data"][:2]],
            ["2024", "2025"],
        )
        self.assertEqual(len({row["site"] for row in chart["data"]}), 3)


if __name__ == "__main__":
    unittest.main()
