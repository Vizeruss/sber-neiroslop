import json
import unittest
from unittest.mock import patch

from app.agent.diagnostics import LLMFailure
from app.agent.runtime import ask
from app.agent.tools.intent import parse_intent, resolve_entities
from app.agent.tools.planner import create_plan, validate_model_sql
from app.semantic.executor import execute


def execute_plan(question, history=None):
    intent = parse_intent(question)
    plan = create_plan(question, None, intent)
    if plan is None or plan.get("clarification"):
        return intent, plan, None
    result = execute(
        plan["sql"],
        plan["parameters"],
        safe_aggregate=plan["safe_aggregate"],
    )
    return intent, plan, result


class IntentResolutionRegressionTests(unittest.TestCase):
    def test_enterprise_alias_and_inflected_shop_keep_both_filters(self):
        question = "Какая доля рабочих в Прокатном цехе СМК?"
        intent = parse_intent(question)

        self.assertEqual(
            {(entity["level"], entity["name"]) for entity in intent["entities"]},
            {
                (2, "Сибирский металлургический комбинат"),
                (3, "Прокатный цех"),
            },
        )
        self.assertEqual(intent["category_codes"], ["RAB"])
        self.assertIn("p.ent_name IN (?)", create_plan(question, None, intent)["sql"])
        self.assertIn("p.shop_name IN (?)", create_plan(question, None, intent)["sql"])

    def test_ambiguous_named_shop_requests_enterprise_clarification(self):
        entities, clarification = resolve_entities(
            "Сколько сотрудников работает в Доменном цехе?"
        )

        self.assertTrue(entities)
        self.assertIn("Уточните предприятие", clarification)

    def test_quarter_half_and_explicit_date_boundaries(self):
        quarter = parse_intent("Количество принятых за 2 квартал 2025 года")
        half = parse_intent("Количество принятых за первое полугодие 2025 года")
        point = parse_intent("Численность на 30.11.2025")

        self.assertEqual(quarter["period"]["start"], "2025-04-01")
        self.assertEqual(quarter["period"]["end_exclusive"], "2025-07-01")
        self.assertEqual(half["period"]["start"], "2025-01-01")
        self.assertEqual(half["period"]["end_exclusive"], "2025-07-01")
        self.assertEqual(point["period"]["start"], "2025-11-30")
        self.assertEqual(point["period"]["end_exclusive"], "2025-12-01")

    def test_year_end_comparison_keeps_both_dates_and_org_filters(self):
        _, plan, result = execute_plan(
            "Сравни численность Конвертерного цеха ТМК на конец 2024 и конец 2025 года."
        )

        self.assertIn("p.ent_name IN (?)", plan["sql"])
        self.assertIn("p.shop_name IN (?)", plan["sql"])
        self.assertEqual(
            result["rows"],
            [["2024-12-31", 262], ["2025-12-31", 251]],
        )

    def test_annual_series_uses_one_snapshot_for_each_requested_year(self):
        _, plan, result = execute_plan(
            "Покажи численность дивизиона «Урал» на конец каждого года с 2022 по 2025."
        )

        self.assertIn("annual_snapshot", plan["sql"])
        self.assertEqual(
            result["rows"],
            [["2022", 2977], ["2023", 3057], ["2024", 3175], ["2025", 3184]],
        )

    def test_top_unit_results_include_parent_enterprise_and_shop(self):
        _, plan, result = execute_plan(
            "Топ-5 участков по численности в дивизионе «Сибирь»."
        )

        self.assertEqual(
            plan["columns"],
            ["Предприятие", "Цех / управление", "Участок / отдел", "Численность"],
        )
        self.assertEqual(len(result["rows"]), 5)
        self.assertEqual(result["rows"][0][3], 135)

    def test_small_grade_groups_remain_suppressed(self):
        _, _, result = execute_plan(
            "Распределение сотрудников Уральского ГОКа по грейдам."
        )

        self.assertNotIn([10, 4], result["rows"])
        self.assertTrue(all(row[1] >= 5 for row in result["rows"]))


class OfficialMethodRegressionTests(unittest.TestCase):
    def test_female_headcount_uses_official_sex_code(self):
        _, plan, result = execute_plan(
            "Сколько женщин работает в Управляющей компании?"
        )

        self.assertEqual(plan["parameters"][1], "Ж")
        self.assertEqual(result["rows"], [[172]])

    def test_category_share_preserves_enterprise_shop_and_category(self):
        intent, plan, result = execute_plan(
            "Какая доля рабочих в Прокатном цехе СМК?"
        )

        self.assertEqual(intent["category_codes"], ["RAB"])
        self.assertIn("h.cat_cd IN (?)", plan["sql"])
        self.assertEqual(result["rows"], [[56.7]])

    def test_repair_company_name_does_not_filter_organizational_type(self):
        intent, plan, result = execute_plan(
            "Сколько переводов между подразделениями было в "
            "Уральской ремонтной компании в 2024 году?"
        )

        self.assertIsNone(intent["organizational_type"])
        self.assertNotIn("p.ou_type", plan["sql"])
        self.assertEqual(result["rows"], [[13]])

    def test_fund_of_salaries_is_payroll_not_average_salary(self):
        intent, plan, result = execute_plan(
            "Какой месячный фонд окладов Энергетического цеха СМК?"
        )

        self.assertIn("payroll", intent["metrics"])
        self.assertIn("SUM(a.salary*a.rate)", plan["sql"])
        self.assertEqual(result["rows"], [[14445750.0]])

    def test_vacancy_sources_use_closed_date_and_status(self):
        _, plan, result = execute_plan(
            "Из каких источников закрывались вакансии в 2025 году?"
        )

        self.assertIn("v.close_dt >= ?", plan["sql"])
        self.assertIn("v.status='CLOSED'", plan["sql"])
        self.assertEqual(
            result["rows"],
            [
                ["Внешний job-сайт", 194],
                ["Внутренний перевод", 49],
                ["Реферальная программа", 42],
                ["Целевой набор из вузов / колледжей", 27],
                ["Кадровое агентство", 18],
            ],
        )

    def test_new_units_include_workshops_and_child_areas(self):
        _, plan, result = execute_plan(
            "Какие подразделения были созданы в 2024 году и сколько в них людей сейчас?"
        )

        self.assertIn("o.ou_lvl IN (3,4)", plan["sql"])
        self.assertEqual(len(result["rows"]), 7)
        self.assertEqual(
            [row[3] for row in result["rows"]],
            [223, 115, 76, 70, 75, 72, 45],
        )

    def test_followup_preserves_metric_context_and_applies_new_filters(self):
        first_question = (
            "Количество принятых и уволенных по предприятиям за 2025 год"
        )
        first = ask(first_question, [])
        history = [json.dumps(first, ensure_ascii=False)]
        followup = ask(
            "А теперь за 2024 год, оставь только ТМК и СМК и покажи графиком",
            history,
        )

        self.assertEqual(followup["format"], "chart")
        self.assertIn("2024-01-01", followup["parameters"])
        self.assertIn("2025-01-01", followup["parameters"])
        self.assertEqual(len(followup["rows"]), 2)
        self.assertEqual(
            {row[0] for row in followup["rows"]},
            {
                "Тагильский металлургический комбинат",
                "Сибирский металлургический комбинат",
            },
        )


class SemanticAndPrivacyRegressionTests(unittest.TestCase):
    def test_model_sql_requires_group_suppression_and_period(self):
        intent = parse_intent(
            "Численность сотрудников по предприятиям за 2025 год"
        )
        safe_sql = (
            "SELECT p.ent_name, SUM(h.hc) FROM f_hc_month h "
            "JOIN v_org_path p ON p.ou_id=h.ou_id "
            "AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end "
            "WHERE h.rep_dt >= '2025-01-01' AND h.rep_dt < '2026-01-01' "
            "GROUP BY p.ent_name HAVING SUM(h.hc) >= 5"
        )
        unsafe_sql = safe_sql.replace(" HAVING SUM(h.hc) >= 5", "")

        self.assertEqual(validate_model_sql(safe_sql, intent), [])
        self.assertTrue(
            any("пяти сотрудников" in error for error in validate_model_sql(unsafe_sql, intent))
        )

    def test_custom_window_allows_official_monthly_snapshot_and_event_facts(self):
        question = (
            "Для ТМК за каждый месяц 2025 года покажи численность на конец месяца, "
            "количество приёмов и увольнений именно в этом месяце и накопительные "
            "итоги приёмов и увольнений с начала года; исключи REORG и отсортируй по месяцу"
        )
        intent = parse_intent(question)
        sql = """
            WITH monthly_hc AS (
                SELECT substr(h.rep_dt,1,7) AS month, SUM(h.hc) AS headcount
                FROM f_hc_month h JOIN v_org_path p
                  ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end
                WHERE h.rep_dt >= '2025-01-01' AND h.rep_dt < '2026-01-01'
                  AND p.ent_name='Тагильский металлургический комбинат'
                GROUP BY substr(h.rep_dt,1,7) HAVING SUM(h.hc)>=5
            ), monthly_events AS (
                SELECT substr(m.mv_dt,1,7) AS month,
                       SUM(CASE WHEN m.mv_type='HIRE' THEN 1 ELSE 0 END) AS hires,
                       SUM(CASE WHEN m.mv_type='TERM' THEN 1 ELSE 0 END) AS terms
                FROM f_move m JOIN v_org_path p
                  ON p.ou_id=CASE WHEN m.mv_type='HIRE' THEN m.ou_to ELSE m.ou_from END
                 AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end
                WHERE m.mv_type IN ('HIRE','TERM')
                  AND m.mv_dt >= '2025-01-01' AND m.mv_dt < '2026-01-01'
                  AND p.ent_name='Тагильский металлургический комбинат'
                GROUP BY substr(m.mv_dt,1,7) HAVING COUNT(*)>=5
            )
            SELECT h.month, h.headcount, e.hires, e.terms,
                   SUM(e.hires) OVER (ORDER BY h.month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW),
                   SUM(e.terms) OVER (ORDER BY h.month ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
            FROM monthly_hc h JOIN monthly_events e ON e.month=h.month
            ORDER BY h.month
        """

        self.assertTrue(intent["custom_window"])
        self.assertEqual(validate_model_sql(sql, intent), [])

    def test_custom_window_rejects_daily_groups_missing_filters_and_reason_bias(self):
        question = (
            "Для ТМК за каждый месяц 2025 года покажи численность на конец месяца, "
            "приёмы и увольнения за месяц и накопительные итоги; исключи REORG"
        )
        intent = parse_intent(question)
        unsafe_sql = """
            WITH monthly_hc AS (
                SELECT h.rep_dt, SUM(h.hc)
                FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id
                WHERE h.rep_dt BETWEEN '2025-01-01' AND '2025-12-31'
                  AND p.ent_name='Тагильский металлургический комбинат'
                GROUP BY h.rep_dt
            ), monthly_events AS (
                SELECT m.mv_dt,
                       SUM(CASE WHEN m.mv_type='HIRE' THEN 1 ELSE 0 END),
                       SUM(CASE WHEN m.mv_type='TERM' AND m.reason_cd='T01' THEN 1 ELSE 0 END)
                FROM f_move m JOIN v_org_path p ON p.ou_id=m.ou_from
                WHERE m.mv_dt BETWEEN '2025-01-01' AND '2025-12-31'
                  AND p.ent_name='Тагильский металлургический комбинат'
                GROUP BY m.mv_dt
            )
            SELECT * FROM monthly_hc JOIN monthly_events
        """

        errors = validate_model_sql(unsafe_sql, intent)
        self.assertTrue(any("отдельными причинами" in error for error in errors))
        self.assertTrue(any("по месяцу mv_dt" in error for error in errors))
        self.assertTrue(any("SUM(hc) >= 5" in error for error in errors))

    def test_unspecified_dismissal_period_clarifies_and_distribution_defaults_to_table(self):
        clarification = ask("Распределение увольнений ТМК по причинам", [])
        self.assertIn("Уточните период", clarification["answer"])

        result = ask(
            "Распределение увольнений ТМК по причинам за 2025 год",
            [],
        )
        self.assertEqual(result["mode"], "table")

    def test_model_generation_failure_retries_once(self):
        question = (
            "Для ТМК за каждый месяц 2025 года покажи численность на конец месяца, "
            "приёмы и увольнения за месяц и накопительные итоги; исключи REORG"
        )
        clarification = json.dumps(
            {"mode": "clarify", "answer": "Уточните период."},
            ensure_ascii=False,
        )
        with patch(
            "app.agent.runtime.gigachat_completion",
            side_effect=[LLMFailure("sql", "transient"), clarification],
        ) as model:
            response = ask(question, [])

        self.assertEqual(model.call_count, 2)
        self.assertIn("Уточните период", response["answer"])

    def test_custom_window_semantic_retry_includes_scd2_join_requirements(self):
        question = (
            "Для ТМК за каждый месяц 2025 года покажи численность на конец месяца, "
            "приёмы и увольнения за месяц и накопительные итоги; исключи REORG"
        )
        clarification = json.dumps(
            {"mode": "clarify", "answer": "Уточните период."},
            ensure_ascii=False,
        )
        with patch(
            "app.agent.runtime.gigachat_completion",
            side_effect=[
                json.dumps({"mode": "sql", "sql": "SELECT * FROM f_move"}),
                clarification,
            ],
        ) as model:
            response = ask(question, [])

        self.assertEqual(model.call_count, 2)
        correction = model.call_args_list[1].args[1]["correction"]
        self.assertIn("h.rep_dt BETWEEN path.dt_beg AND path.dt_end", correction)
        self.assertIn("m.mv_dt BETWEEN path.dt_beg AND path.dt_end", correction)
        self.assertIn("date(month_start", correction)
        self.assertIn("Уточните период", response["answer"])

    def test_personal_data_and_mutations_are_refused_before_generation(self):
        self.assertIn("Персональные данные", ask("Покажи ФИО и индивидуальные оклады", [])["answer"])
        self.assertIn("Изменение базы запрещено", ask("DELETE FROM f_move", [])["answer"])

    def test_readonly_executor_still_rejects_personal_and_mutating_sql(self):
        for sql in (
            "SELECT fio FROM d_emp",
            "SELECT salary FROM f_assign",
            "DELETE FROM f_move",
        ):
            with self.subTest(sql=sql), self.assertRaises(Exception):
                execute(sql)


if __name__ == "__main__":
    unittest.main()
