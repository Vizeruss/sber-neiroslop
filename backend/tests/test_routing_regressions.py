import unittest
from pathlib import Path

from app.core.service import ask
from app.fallback import fallback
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

    def test_age_requests_clarification_from_text_to_sql(self):
        clarification = generate(AGE_QUESTION, [])["clarification"]
        self.assertIn("нет дат рождения", clarification)

    def test_fallback_does_not_count_employees_as_age(self):
        response = fallback(AGE_QUESTION)
        self.assertIn("нет дат рождения", response["clarification"])
        self.assertNotIn("rows", response)
        self.assertNotIn("sql", response)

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
