import sqlite3
import unittest
from unittest.mock import patch

from app.agent.fallback import fallback_official
from app.agent.runtime import ask
from app.dialog_processing import process_message
from app.semantic.access import profile_scope
from app.semantic.executor import execute
from app.semantic.source import connect


class AccessControlTests(unittest.TestCase):
    def test_three_profiles_have_expected_headcount_scope(self):
        sql = "SELECT SUM(h.hc) FROM f_hc_month h WHERE h.rep_dt='2026-11-30'"
        repair = execute(
            sql,
            access_scope=profile_scope("repair_manager"),
        )["rows"][0][0]
        maintenance = execute(
            sql,
            access_scope=profile_scope("maintenance_manager"),
        )["rows"][0][0]
        company = execute(
            sql,
            access_scope=profile_scope("hr_director"),
        )["rows"][0][0]

        self.assertEqual(repair, 1272)
        self.assertEqual(maintenance, 738)
        self.assertEqual(company, 6354)

    def test_headcount_question_uses_selected_profile(self):
        repair = ask("Сколько сотрудников?", [], profile="repair_manager")
        maintenance = ask(
            "Сколько сотрудников?",
            [],
            profile="maintenance_manager",
        )
        company = ask("Сколько сотрудников?", [], profile="hr_director")

        self.assertEqual(repair["rows"], [[1272]])
        self.assertEqual(maintenance["rows"], [[738]])
        self.assertEqual(company["rows"], [[6354]])

    def test_other_direction_is_denied(self):
        repair = ask(
            "Сколько сотрудников в обслуживании?",
            [],
            profile="repair_manager",
        )
        maintenance = ask(
            "Сколько сотрудников в ремонте?",
            [],
            profile="maintenance_manager",
        )

        self.assertIn("Доступ запрещён", repair["answer"])
        self.assertIn("Доступ запрещён", maintenance["answer"])

    def test_arbitrary_sql_cannot_bypass_direction_scope(self):
        sql = (
            "SELECT SUM(h.hc) FROM f_hc_month h "
            "WHERE h.rep_dt='2026-11-30' OR 1=1"
        )
        result = execute(
            sql,
            access_scope=profile_scope("repair_manager"),
        )
        expected = execute(
            "SELECT SUM(h.hc) FROM f_hc_month h",
            access_scope=profile_scope("repair_manager"),
        )
        self.assertEqual(result["rows"], expected["rows"])

        with self.assertRaises(ValueError):
            execute(
                "SELECT * FROM v_org_path WHERE ou_type='SERV'",
                access_scope=profile_scope("repair_manager"),
            )

    def test_direct_main_schema_is_denied_for_scoped_connection(self):
        scope = profile_scope("repair_manager")
        with connect(access_scope=scope) as connection:
            with self.assertRaises(sqlite3.DatabaseError):
                connection.execute(
                    "SELECT SUM(h.hc) FROM main.f_hc_month h "
                    "WHERE h.rep_dt='2026-11-30'"
                )

    def test_fallback_preserves_selected_profile(self):
        repair = fallback_official(
            "Сколько сотрудников?",
            [],
            profile="repair_manager",
        )
        self.assertEqual(repair["rows"], [[1272]])

    def test_personal_salary_is_still_blocked(self):
        with self.assertRaises(sqlite3.DatabaseError):
            execute(
                "SELECT salary FROM f_assign",
                access_scope=profile_scope("repair_manager"),
            )

    def test_background_processing_forwards_selected_profile(self):
        with patch("app.dialog_processing.ask", return_value={"answer": "Готово"}) as ask_mock:
            with patch("app.dialog_processing.dialogs_repository") as repository:
                repository.return_value.complete.return_value = True
                process_message(
                    "dialog-id",
                    1,
                    "Сколько сотрудников?",
                    profile="repair_manager",
                )

        ask_mock.assert_called_once_with(
            "Сколько сотрудников?",
            [],
            profile="repair_manager",
        )


if __name__ == "__main__":
    unittest.main()
