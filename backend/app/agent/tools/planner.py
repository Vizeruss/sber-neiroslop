"""Parameterized plans for the supported, policy-safe HR metrics."""

from __future__ import annotations

import calendar
import re
from datetime import date, timedelta

from app.semantic.source import catalog, connect

from .intent import parse_intent

DATA_END = date.fromisoformat(catalog()["date_max"])

GROUPS = {
    "enterprise": ("p.ent_name", "Предприятие"),
    "division": ("p.div_name", "Дивизион"),
    "shop": ("p.shop_name", "Цех / управление"),
    "unit": ("p.ou_name", "Участок / отдел"),
    "grade": ("g.grade_cd", "Грейд"),
    "category": ("c.cat_nm", "Категория"),
    "education": ("e.edu_nm", "Образование"),
    "reason": ("r.reason_nm", "Причина увольнения"),
    "sex": ("h.sex", "Пол"),
    "source": ("s.src_nm", "Источник"),
}


def _effective_date(intent):
    end = date.fromisoformat(intent["period"]["end_exclusive"]) - timedelta(days=1)
    return min(end, DATA_END)


def _period_bounds(intent):
    years = intent["period"].get("years", [])
    if intent.get("comparison") and len(years) > 1:
        return str(min(years)) + "-01-01", str(max(years) + 1) + "-01-01"
    start = date.fromisoformat(intent["period"]["start"])
    end = date.fromisoformat(intent["period"]["end_exclusive"])
    return start.isoformat(), end.isoformat()


def _entity_filters(intent, alias="p"):
    grouped = {}
    for entity in intent.get("entities", []):
        column = {
            1: "div_name",
            2: "ent_name",
            3: "shop_name",
            4: "ou_name",
        }.get(entity["level"])
        if column:
            grouped.setdefault(column, []).append(entity["name"])
    clauses, params = [], []
    for column, values in grouped.items():
        values = list(dict.fromkeys(values))
        clauses.append(
            alias + "." + column + " IN (" + ",".join("?" for _ in values) + ")"
        )
        params.extend(values)
    if intent.get("organizational_type"):
        clauses.append(alias + ".ou_type = ?")
        params.append(intent["organizational_type"])
    return clauses, params


def _common_filter(intent, dimension_alias, date_expression):
    clauses, params = _entity_filters(intent)
    categories = intent.get("category_codes") or []
    if categories:
        clauses.append(
            dimension_alias + ".cat_cd IN (" + ",".join("?" for _ in categories) + ")"
        )
        params.extend(categories)
    grades = intent.get("grade_codes") or []
    if grades:
        clauses.append(
            dimension_alias + ".grade_cd IN (" + ",".join("?" for _ in grades) + ")"
        )
        params.extend(grades)
    if dimension_alias == "h" and intent.get("sex_filter"):
        clauses.append("h.sex = ?")
        params.append(intent["sex_filter"])
    if date_expression:
        start, end = _period_bounds(intent)
        clauses.extend((date_expression + " >= ?", date_expression + " < ?"))
        params.extend((start, end))
    return clauses, params


def _groups(intent, extra=()):
    values = list(intent.get("groups", []))
    for value in extra:
        if value not in values:
            values.append(value)
    return values


def _select_groups(groups, alias_overrides=None):
    alias_overrides = alias_overrides or {}
    expanded = list(groups)
    if "unit" in expanded:
        for parent in ("enterprise", "shop"):
            if parent not in expanded:
                expanded.insert(expanded.index("unit"), parent)
    elif "shop" in expanded and "enterprise" not in expanded:
        expanded.insert(expanded.index("shop"), "enterprise")
    expressions, labels = [], []
    for group in expanded:
        expression, label = GROUPS[group]
        expressions.append(alias_overrides.get(group, expression))
        labels.append(label)
    return expressions, labels


def _group_keys(groups):
    keys = {
        "enterprise": "p.ent_ou_id",
        "division": "p.div_ou_id",
        "shop": "p.shop_ou_id",
        "unit": "p.ou_id",
        "grade": "h.grade_cd",
        "category": "h.cat_cd",
        "education": "e.edu_cd",
        "reason": "r.reason_cd",
        "sex": "h.sex",
    }
    return [keys[group] for group in groups if group in keys]


def _date_group(intent, source_alias, field):
    if "month" in intent.get("groups", []):
        return "substr(" + source_alias + "." + field + ", 1, 7)", "Месяц"
    if intent.get("comparison") and len(intent["period"].get("years", [])) > 1:
        return "CAST(substr(" + source_alias + "." + field + ", 1, 4) AS INTEGER)", "Год"
    return None, None


def _share_plan(intent, snapshot):
    groups = _groups(intent)
    # Do not invent a breakdown when the user asks for an overall share.

    group_exprs, labels = _select_groups(groups)
    numerator_filters, numerator_params = _entity_filters(intent)
    denominator_filters, denominator_params = _entity_filters(intent)
    if intent.get("category_codes"):
        numerator_filters.append(
            "h.cat_cd IN (" + ",".join("?" for _ in intent["category_codes"]) + ")"
        )
        numerator_params.extend(intent["category_codes"])
    if intent.get("grade_codes"):
        numerator_filters.append(
            "h.grade_cd IN (" + ",".join("?" for _ in intent["grade_codes"]) + ")"
        )
        numerator_params.extend(intent["grade_codes"])
    if intent.get("sex_filter"):
        numerator_filters.append("h.sex = ?")
        numerator_params.append(intent["sex_filter"])

    denominator = (
        "denominator AS (SELECT SUM(h.hc) AS n FROM f_hc_month h "
        "JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end "
        "WHERE h.rep_dt = ?"
    )
    if denominator_filters:
        denominator += " AND " + " AND ".join(denominator_filters)
    denominator += " HAVING SUM(h.hc)>=5)"
    denominator_params.insert(0, snapshot.isoformat())

    group_select = list(group_exprs)
    group_by = " GROUP BY " + ", ".join(_group_keys(groups)) if group_exprs else ""
    numerator = (
        "numerator AS (SELECT "
        + (", ".join(group_select) + ", " if group_select else "")
        + "SUM(h.hc) AS n FROM f_hc_month h "
        + "JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end "
        + "WHERE h.rep_dt = ?"
    )
    if numerator_filters:
        numerator += " AND " + " AND ".join(numerator_filters)
    numerator += group_by + " HAVING SUM(h.hc)>=5)"
    outer_groups = [
        "numerator." + expression.split(".", 1)[1]
        for expression in group_exprs
    ]
    precision = 2 if "enterprise" in groups or intent.get("sex_filter") else 1
    share_select = (
        outer_groups + [
            "numerator.n AS group_headcount",
            "ROUND(100.0*numerator.n/NULLIF(denominator.n,0),"
            + str(precision) + ") AS share_pct",
        ]
        if outer_groups
        else [
            "ROUND(100.0*numerator.n/NULLIF(denominator.n,0),"
            + str(precision) + ") AS share_pct",
        ]
    )
    sql = (
        "WITH " + numerator + ", " + denominator
        + " SELECT " + ", ".join(share_select) + " "
        + "FROM numerator CROSS JOIN denominator WHERE require_k(numerator.n) AND require_k(denominator.n) AND require_complement(denominator.n-numerator.n) "
        + "ORDER BY numerator.n DESC"
    )
    output_labels = (
        labels + ["Численность группы", "Доля, %"]
        if group_exprs
        else ["Доля, %"]
    )
    return (
        sql,
        [snapshot.isoformat()] + numerator_params + denominator_params,
        output_labels,
    )


def _plan(intent, sql, params, *, safe_aggregate=False, columns=None, methodology=""):
    entities = intent.get("entities", [])
    scope = ", ".join(entity["name"] for entity in entities) or "ЕВРАЗ"
    if intent.get('organizational_type'):
        scope += ' · ' + {'REPAIR':'Ремонт','SERV':'Обслуживание'}.get(intent['organizational_type'],intent['organizational_type'])
    period = intent["period"]
    title = "Кадровая аналитика · " + scope
    if intent.get("comparison_dates"):
        title += " · " + ", ".join(intent["comparison_dates"])
    elif intent.get("snapshot_date"):
        title += " · срез " + intent["snapshot_date"]
    elif period.get("explicit"):
        title += " · " + period["start"] + " — " + (
            date.fromisoformat(period["end_exclusive"]) - timedelta(days=1)
        ).isoformat()
    else:
        title += " · актуальный срез " + DATA_END.isoformat()
    return {
        "intent": intent,
        "sql": sql,
        "parameters": params,
        "safe_aggregate": safe_aggregate,
        "columns": columns or [],
        "title": title,
        "format": intent.get("format", "auto"),
        "methodology": methodology,
    }


def _headcount_plan(intent, metrics):
    groups = _groups(intent)
    effective = _effective_date(intent)
    # A specific non-month-end date uses active assignments, not a nearby snapshot.
    point = intent["period"]["kind"] == "point"
    requested_point = date.fromisoformat(intent["period"]["start"])
    assignment_point = point and requested_point != DATA_END and requested_point.day != (
        calendar.monthrange(requested_point.year, requested_point.month)[1]
    )
    if assignment_point:
        sql, params = _assignment_metric_plan(intent, metrics, groups, requested_point)
        return sql, params, True, "Численность активных назначений на указанную дату; FTE — сумма ставок."

    time_group = "h.rep_dt" if "month" in groups else None
    time_label = "Месяц"
    if time_group:
        ordinary_groups = [group for group in groups if group != "month"]
        group_exprs, labels = _select_groups(ordinary_groups)
        select = list(group_exprs)
        select.append(time_group)
        labels.append(time_label)
        select.extend((["SUM(h.hc)"] if "headcount" in metrics else []) + (["SUM(h.fte)"] if "fte" in metrics else []))
        labels.extend((["Численность"] if "headcount" in metrics else []) + (["FTE"] if "fte" in metrics else []))
        intent["result_columns"] = labels
        clauses, params = _common_filter(intent, "h", "h.rep_dt")
        if intent["period"]["kind"] == "default_snapshot":
            clauses, params = _entity_filters(intent)
            if intent.get("category_codes"):
                clauses.append("h.cat_cd IN (" + ",".join("?" for _ in intent["category_codes"]) + ")")
                params.extend(intent["category_codes"])
            if intent.get("grade_codes"):
                clauses.append("h.grade_cd IN (" + ",".join("?" for _ in intent["grade_codes"]) + ")")
                params.extend(intent["grade_codes"])
            clauses.append("h.rep_dt = ?")
            params.append(DATA_END.isoformat())
        groups_by = _group_keys(ordinary_groups) + [time_group]
        join = (
            "FROM f_hc_month h JOIN v_org_path p "
            "ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end"
        )
        if any(group == "grade" for group in groups):
            join += " JOIN d_grade g ON g.grade_cd=h.grade_cd"
        if any(group == "category" for group in groups):
            join += " JOIN d_cat c ON c.cat_cd=h.cat_cd"
        sql = "SELECT " + ", ".join(select) + " " + join
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " GROUP BY " + ", ".join(groups_by)
        sql += " HAVING SUM(h.hc) >= 5 ORDER BY " + time_group
        return sql, params, False, "Ежемесячные снимки; численность и FTE агрегированы по оргструктуре, действовавшей на дату снимка."

    years = intent["period"].get("years", [])
    if intent.get("comparison") and len(years) > 1 and intent["period"]["kind"] == "month" and "share" not in metrics:
        month = date.fromisoformat(intent["period"]["start"]).month
        snapshots = [date(y, month, calendar.monthrange(y, month)[1]).isoformat() for y in years]
        expressions, labels = _select_groups(groups)
        clauses, params = _common_filter(intent, "h", None)
        clauses.append("h.rep_dt IN (" + ",".join("?" for _ in snapshots) + ")")
        params.extend(snapshots)
        measures = (["SUM(h.hc)"] if "headcount" in metrics else []) + (["SUM(h.fte)"] if "fte" in metrics else [])
        join = "FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end"
        if "grade" in groups:
            join += " JOIN d_grade g ON g.grade_cd=h.grade_cd"
        if "category" in groups:
            join += " JOIN d_cat c ON c.cat_cd=h.cat_cd"
        sql = "SELECT " + ", ".join(["h.rep_dt"] + expressions + measures) + " " + join
        sql += " WHERE " + " AND ".join(clauses)
        sql += " GROUP BY " + ", ".join(["h.rep_dt"] + _group_keys(groups))
        sql += " HAVING SUM(h.hc) >= 5 ORDER BY h.rep_dt"
        intent["result_columns"] = ["Дата"] + labels + (["Численность"] if "headcount" in metrics else []) + (["FTE"] if "fte" in metrics else [])
        intent["comparison_dates"] = snapshots
        return sql, params, False, "Списочная численность и FTE на конец указанного месяца каждого выбранного года."

    if intent.get("comparison") and len(years) > 1:
        scope_groups = list(groups)
        group_exprs, labels = _select_groups(scope_groups)
        group_exprs = [expr for expr in group_exprs if expr]
        exact_year_ends = len(re.findall(
            r"\bконец\s+20\d{2}\b",
            intent.get("question", "").lower(),
        )) > 1
        date_group = (
            "h.rep_dt"
            if exact_year_ends
            else "substr(h.rep_dt, 1, 4)"
        )
        start = str(min(years)) + "-01-01"
        end = str(max(years) + 1) + "-01-01"
        clauses, params = _common_filter(intent, "h", None)
        clauses.extend(("h.rep_dt >= ?", "h.rep_dt < ?"))
        params.extend((start, min(end, (DATA_END + timedelta(days=1)).isoformat())))
        select = [date_group] + group_exprs
        select.extend((["SUM(h.hc)"] if "headcount" in metrics else []) + (["SUM(h.fte)"] if "fte" in metrics else []))
        cte = (
            "WITH annual_snapshot AS (SELECT substr(rep_dt,1,4) AS year, MAX(rep_dt) AS rep_dt "
            "FROM f_hc_month WHERE rep_dt >= ? AND rep_dt < ? GROUP BY substr(rep_dt,1,4)) "
        )
        # The first two placeholders belong to the CTE; filters follow in the outer query.
        params = [start, min(end, (DATA_END + timedelta(days=1)).isoformat())] + params
        join = (
            "FROM f_hc_month h JOIN annual_snapshot s ON s.rep_dt=h.rep_dt "
            "JOIN v_org_path p ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end"
        )
        if any(group == "grade" for group in scope_groups):
            join += " JOIN d_grade g ON g.grade_cd=h.grade_cd"
        if any(group == "category" for group in scope_groups):
            join += " JOIN d_cat c ON c.cat_cd=h.cat_cd"
        sql = cte + "SELECT " + ", ".join(select) + " " + join + " WHERE " + " AND ".join(clauses)
        sql += " GROUP BY " + ", ".join([date_group] + _group_keys(scope_groups))
        sql += " HAVING SUM(h.hc) >= 5 ORDER BY " + date_group
        labels = [
            "Дата" if exact_year_ends else "Год"
        ] + labels + (["Численность"] if "headcount" in metrics else []) + (["FTE"] if "fte" in metrics else [])
        intent["result_columns"] = labels
        return sql, params, False, "Списочная численность на последнюю доступную дату каждого года."

    # For annual snapshots use the final available month in the requested period.
    snapshot = effective
    start, end = _period_bounds(intent)
    if intent["period"]["kind"] in ("year", "quarter", "half", "range"):
        with_date = "SELECT MAX(rep_dt) FROM f_hc_month WHERE rep_dt >= ? AND rep_dt < ?"
        with connect() as con:
            row = con.execute(with_date, (start, min(end, (DATA_END + timedelta(days=1)).isoformat()))).fetchone()
        if row and row[0]:
            snapshot = date.fromisoformat(row[0])

    if "share" in intent["metrics"] or re.search(r"\bдол", intent["question"], re.I):
        sql, params, labels = _share_plan(intent, snapshot)
        intent["result_columns"] = labels
        return sql, params, False, "Доля выбранной группы от соответствующей численности на отчётную дату."

    group_exprs, labels = _select_groups(groups)
    select = list(group_exprs)
    labels = list(labels)
    select.extend((["SUM(h.hc)"] if "headcount" in metrics else []) + (["SUM(h.fte)"] if "fte" in metrics else []))
    labels.extend((["Численность"] if "headcount" in metrics else []) + (["FTE"] if "fte" in metrics else []))
    intent["result_columns"] = labels
    clauses, params = _common_filter(intent, "h", None)
    intent["snapshot_date"] = snapshot.isoformat()
    clauses.append("h.rep_dt = ?")
    params.append(snapshot.isoformat())
    join = (
        "FROM f_hc_month h JOIN v_org_path p "
        "ON p.ou_id=h.ou_id AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end"
    )
    if any(group == "grade" for group in groups):
        join += " JOIN d_grade g ON g.grade_cd=h.grade_cd"
    if any(group == "category" for group in groups):
        join += " JOIN d_cat c ON c.cat_cd=h.cat_cd"
    sql = "SELECT " + ", ".join(select) + " " + join + " WHERE " + " AND ".join(clauses)
    if group_exprs:
        sql += " GROUP BY " + ", ".join(_group_keys(groups))
    sql += " HAVING SUM(h.hc) >= 5"
    if intent.get("limit") or "category" in groups:
        sql += " ORDER BY SUM(h.hc) DESC"
    else:
        sql += " ORDER BY " + (group_exprs[0] if group_exprs else "1")

    if intent.get("limit"):
        sql += " LIMIT " + str(int(intent["limit"]))
    return sql, params, False, "Списочная численность на конец отчётного месяца; FTE — сумма ставок."


def _assignment_metric_plan(intent, metrics, groups, point):
    effective = point or _effective_date(intent)
    group_exprs, labels = _select_groups(groups)
    clauses, params = _entity_filters(intent)
    clauses.extend(("a.dt_beg <= ?", "a.dt_end >= ?"))
    params.extend((effective.isoformat(), effective.isoformat()))
    if intent.get("category_codes"):
        clauses.append(
            "pos.cat_cd IN (" + ",".join("?" for _ in intent["category_codes"]) + ")"
        )
        params.extend(intent["category_codes"])
    if intent.get("grade_codes"):
        clauses.append(
            "a.grade_cd IN (" + ",".join("?" for _ in intent["grade_codes"]) + ")"
        )
        params.extend(intent["grade_codes"])
    selected = list(group_exprs)
    labels = list(labels)
    if "headcount" in metrics:
        selected.append("COUNT(DISTINCT a.emp_id)")
        labels.append("Численность")
    if "fte" in metrics:
        selected.append("SUM(a.rate)")
        labels.append("FTE")
    join = (
        "FROM f_assign a JOIN v_org_path p ON p.ou_id=a.ou_id "
        "AND ? BETWEEN p.dt_beg AND p.dt_end "
        "JOIN d_pos pos ON pos.pos_id=a.pos_id"
    )
    params.insert(0, effective.isoformat())
    if intent.get("sex_filter") or "sex" in groups:
        join += " JOIN d_emp e ON e.emp_id=a.emp_id"
        if intent.get("sex_filter"):
            clauses.append("e.sex = ?")
            params.append(intent["sex_filter"])
        group_exprs = ["e.sex" if x == "h.sex" else x for x in group_exprs]
        selected = ["e.sex" if x == "h.sex" else x for x in selected]
    if "category" in groups:
        join += " JOIN d_cat c ON c.cat_cd=pos.cat_cd"
    if any(group == "grade" for group in groups):
        join += " JOIN d_grade g ON g.grade_cd=a.grade_cd"
    sql = "SELECT " + ", ".join(selected) + " " + join + " WHERE " + " AND ".join(clauses)
    if group_exprs:
        sql += " GROUP BY " + ", ".join(group_exprs)
    sql += " HAVING COUNT(DISTINCT a.emp_id) >= 5"
    sql += " ORDER BY " + (group_exprs[0] if group_exprs else "1")
    intent["result_columns"] = labels
    return sql, params


def _average_headcount_plan(intent):
    groups = _groups(intent)
    dimensions = [group for group in groups if group != "month"]
    group_exprs, labels = _select_groups(dimensions)
    date_group, date_label = _date_group(intent, "h", "rep_dt")
    if date_group:
        group_exprs = [date_group] + group_exprs
        labels = [date_label] + labels
    clauses, params = _common_filter(intent, "h", "h.rep_dt")
    start, end = _period_bounds(intent)
    clauses = [clause for clause in clauses if clause not in ("h.rep_dt >= ?", "h.rep_dt < ?")]
    params = params[:-2]
    clauses.extend(("h.rep_dt >= ?", "h.rep_dt < ?"))
    params.extend((start, min(end, (DATA_END + timedelta(days=1)).isoformat())))
    inner_groups = ["h.rep_dt"] + group_exprs
    sql = (
        "WITH monthly AS (SELECT " + ", ".join(group_exprs + ["SUM(h.hc) AS hc"])
        + " FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id "
        + "AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end "
    )
    if not group_exprs:
        sql = (
            "WITH monthly AS (SELECT h.rep_dt, SUM(h.hc) AS hc "
            "FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id "
            "AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end "
        )
    if clauses:
        sql += "WHERE " + " AND ".join(clauses) + " "
    sql += "GROUP BY " + ", ".join(inner_groups) + " HAVING SUM(h.hc)>=5) "
    outer_groups = group_exprs
    select = outer_groups + ["ROUND(AVG(hc),1)"]
    if not outer_groups:
        labels = []
    sql += "SELECT " + ", ".join(select) + " FROM monthly"
    if outer_groups:
        sql += " GROUP BY " + ", ".join(outer_groups)
    sql += " HAVING AVG(hc) >= 5"
    sql += " ORDER BY " + (outer_groups[0] if outer_groups else "1")
    return sql, params, labels + ["Среднесписочная численность"]


def _sensitive_plan(intent, metric):
    groups = _groups(intent)
    if metric == "grade_distribution" and "grade" not in groups:
        groups.append("grade")
    group_exprs, labels = _select_groups(
        groups,
        {"grade": "g.grade_cd", "education": "ed.edu_nm", "sex": "e.sex"},
    )
    effective = _effective_date(intent)
    clauses, params = _entity_filters(intent)
    if intent.get("category_codes"):
        clauses.append("pos.cat_cd IN (" + ",".join("?" for _ in intent["category_codes"]) + ")")
        params.extend(intent["category_codes"])
    if intent.get("grade_codes"):
        clauses.append("a.grade_cd IN (" + ",".join("?" for _ in intent["grade_codes"]) + ")")
        params.extend(intent["grade_codes"])
    if intent.get("education_codes"):
        clauses.append(
            "e.edu_cd IN (" + ",".join("?" for _ in intent["education_codes"]) + ")"
        )
        params.extend(intent["education_codes"])
    clauses.extend(("a.dt_beg <= ?", "a.dt_end >= ?"))
    params.extend((effective.isoformat(), effective.isoformat()))
    joins = (
        "FROM f_assign a "
        "JOIN v_org_path p ON p.ou_id=a.ou_id AND ? BETWEEN p.dt_beg AND p.dt_end "
        "JOIN d_pos pos ON pos.pos_id=a.pos_id "
        "JOIN d_grade g ON g.grade_cd=a.grade_cd "
    )
    params.insert(0, effective.isoformat())
    if metric in ("age", "age_count", "education") or "sex" in groups or intent.get("sex_filter") or intent.get("education_codes"):
        joins += "JOIN d_emp e ON e.emp_id=a.emp_id "
    if intent.get("sex_filter"):
        clauses.append("e.sex = ?")
        params.append(intent["sex_filter"])
    if "education" in groups:
        joins += "JOIN d_edu ed ON ed.edu_cd=e.edu_cd "
    if "category" in groups:
        joins += "JOIN d_cat c ON c.cat_cd=pos.cat_cd "
    if metric == "age":
        select_metric = "ROUND(AVG((julianday(?) - julianday(e.birth_dt))/365.25),1)"
        params.insert(0, effective.isoformat())
        label = "Средний возраст, лет"
    elif metric == "age_count":
        threshold = intent.get("age_threshold") or {}
        operator = "<" if threshold.get("direction") == "gt" else ">"
        clauses.append("e.birth_dt " + operator + " date(?, '-' || ? || ' years')")
        params.extend((effective.isoformat(), threshold["years"]))
        select_metric = "COUNT(DISTINCT e.emp_id)"
        label = "Сотрудники старше " + str(threshold["years"]) + " лет" if operator == "<" else "Сотрудники младше " + str(threshold["years"]) + " лет"
    elif metric == "salary":
        select_metric = "ROUND(AVG(a.salary),0)"
        label = "Средний оклад, руб."
    elif metric == "payroll":
        select_metric = "ROUND(SUM(a.salary*a.rate),2)"
        label = "Фонд окладов, руб."
    elif metric == "education":
        select_metric = "COUNT(DISTINCT e.emp_id)"
        label = "Сотрудники"
    elif metric == "grade_distribution":
        select_metric = "COUNT(DISTINCT a.emp_id)"
        label = "Сотрудники"
    else:
        return None
    selected = list(group_exprs)
    if metric == "salary" and group_exprs:
        selected.extend(("COUNT(DISTINCT a.emp_id)", select_metric))
        labels = list(labels) + ["Сотрудники", label]
    elif metric == "salary":
        selected.extend((select_metric, "COUNT(DISTINCT a.emp_id)"))
        labels = [label, "Сотрудники"]
    else:
        selected.append(select_metric)
        labels = list(labels) + [label]
    sql = "SELECT " + ", ".join(selected) + " " + joins + " WHERE " + " AND ".join(clauses)
    if group_exprs:
        sql += " GROUP BY " + ", ".join(group_exprs)
    sql += " HAVING COUNT(DISTINCT a.emp_id) >= 5"
    sql += " ORDER BY " + (group_exprs[0] if group_exprs else "1")
    return sql, params, labels


def _vacancy_plan(intent):
    groups = _groups(intent)
    group_exprs, labels = _select_groups(groups)
    clauses, params = _entity_filters(intent)
    effective = _effective_date(intent).isoformat()
    # Vacancy stock on a historical day, including vacancies closed later.
    clauses.extend(("v.open_dt <= ?", "(v.close_dt IS NULL OR v.close_dt > ?)"))
    params.insert(0, effective)
    params.extend((effective, effective))
    selected = list(group_exprs) + ["COUNT(*) AS open_vacancies"]
    sql = (
        "SELECT " + ", ".join(selected) + " "
        "FROM f_vacancy v JOIN v_org_path p ON p.ou_id=v.ou_id "
        "AND ? BETWEEN p.dt_beg AND p.dt_end "
        "WHERE " + " AND ".join(clauses)
    )
    if group_exprs:
        sql += " GROUP BY " + ", ".join(group_exprs)
        sql += " ORDER BY open_vacancies DESC"
    return sql, params, labels + ["Открытые вакансии"]


def _vacancy_history_plan(intent, metric):
    groups = _groups(intent)
    if metric == "vacancy_duration" and not groups:
        groups = ["enterprise"]
    if metric == "vacancy_sources" and "source" not in groups:
        groups.append("source")
    group_exprs, labels = _select_groups(groups)
    clauses, params = _entity_filters(intent)
    start, end = _period_bounds(intent)
    date_field = "v.close_dt" if metric in ("vacancy_duration", "vacancy_sources") else "v.open_dt"
    clauses.extend((date_field + " >= ?", date_field + " < ?"))
    params.extend((start, min(end, (DATA_END + timedelta(days=1)).isoformat())))
    if metric in ("vacancy_duration", "vacancy_sources"):
        clauses.append("v.status='CLOSED'")
    if metric == "vacancy_duration":
        measures = "COUNT(*) AS closed_vacancies, ROUND(AVG(v.days_to_close),1) AS average_days"
        labels.extend(("Закрытые вакансии", "Средний срок закрытия, дней"))
    else:
        measures = "COUNT(*) AS vacancies"
        labels.append("Вакансии")
    join = (
        "FROM f_vacancy v JOIN v_org_path p ON p.ou_id=v.ou_id "
        "AND v.close_dt BETWEEN p.dt_beg AND p.dt_end "
    )
    if metric == "vacancy_sources":
        join += "JOIN d_vac_src s ON s.src=v.src "
    sql = "SELECT " + ", ".join(group_exprs) + ", " + measures + " " + join
    sql += "WHERE " + " AND ".join(clauses)
    sql += " GROUP BY " + ", ".join(_group_keys(groups) if metric == "vacancy_duration" else group_exprs)
    sql += " ORDER BY " + ("average_days ASC" if metric == "vacancy_duration" else "vacancies DESC")
    return sql, params, labels


def _new_units_plan(intent):
    if "unit" in intent.get("groups", []):
        level_clause = "o.ou_lvl=4"
    elif "shop" in intent.get("groups", []):
        level_clause = "o.ou_lvl=3"
    else:
        level_clause = "o.ou_lvl IN (3,4)"
    clauses, filter_params = _entity_filters(intent)
    start, end = _period_bounds(intent)
    clauses = [level_clause, "o.dt_beg>=?", "o.dt_beg<?"] + clauses
    params = [
        DATA_END.isoformat(),
        DATA_END.isoformat(),
        start,
        min(end, (DATA_END + timedelta(days=1)).isoformat()),
    ] + filter_params
    sql = (
        "SELECT o.ou_name AS subdivision, o.ou_lvl AS level, o.dt_beg AS created, "
        "COALESCE(SUM(h.hc),0) AS headcount "
        "FROM d_org o LEFT JOIN v_org_path p ON "
        "((o.ou_lvl=3 AND p.shop_ou_id=o.ou_id) OR (o.ou_lvl=4 AND p.ou_id=o.ou_id)) "
        "AND ? BETWEEN p.dt_beg AND p.dt_end "
        + "LEFT JOIN f_hc_month h ON h.ou_id=p.ou_id AND h.rep_dt=? "
        + "WHERE " + " AND ".join(clauses)
        + " GROUP BY o.ou_id, o.ou_name, o.ou_lvl, o.dt_beg "
        + "HAVING SUM(h.hc)>=5 ORDER BY o.ou_lvl, o.ou_name"
    )

    labels = ["Подразделение", "Уровень", "Создано", "Численность на " + DATA_END.isoformat()]
    return sql, params, labels


def validate_model_sql(sql, intent):
    """Return semantic mismatches between an LLM query and resolved intent."""
    if not isinstance(sql, str):
        return ["SQL должен быть строкой."]
    clean = re.sub(r"/\*.*?\*/|--[^\r\n]*", " ", sql, flags=re.S).lower()
    compact = re.sub(r"\s+", " ", clean)
    failures = []

    if not re.search(r"\b(?:sum|count|avg|min|max)\s*\(", clean):
        failures.append("SQL модели должен возвращать агрегированный результат.")
    if re.search(r"\bselect\s+\*", clean):
        failures.append("Выбор всех столбцов запрещён.")
    group_parts = re.split(r"\bgroup\s+by\b", clean)[1:]
    for group_part in group_parts:
        group_clause = re.split(r"\bgroup\s+by\b", group_part, maxsplit=1)[0]
        if not re.search(
            r"\bhaving\b(?:(?!\bhaving\b).)*?\b(?:sum|count|avg)\s*\([^)]*\)\s*>=\s*5\b",
            group_clause,
        ):
            failures.append("Для каждой группировки требуется подавление групп менее пяти сотрудников.")

    for entity in intent.get("entities", []):
        name = entity["name"].lower()
        column = {1: "div_name", 2: "ent_name", 3: "shop_name", 4: "ou_name"}.get(entity["level"])
        hierarchy_lookup = (
            entity["level"] == 2
            and "ent_ou_id" in clean
            and "ou_name" in clean
            and "d_org" in clean
        )
        if name not in clean or not (
            (column and column in clean) or hierarchy_lookup
        ):
            failures.append("Не сохранён фильтр оргструктуры: " + entity["name"])
        if "v_org_path" not in clean:
            failures.append("Фильтр оргструктуры должен учитывать иерархию v_org_path.")
    if intent.get("organizational_type") and (
        "ou_type" not in clean or intent["organizational_type"].lower() not in clean
    ):
        failures.append("Не сохранён тип подразделения " + intent["organizational_type"])
    for code in intent.get("category_codes", []):
        if "cat_cd" not in clean or code.lower() not in clean:
            failures.append("Не сохранён фильтр категории " + code)
    for code in intent.get("grade_codes", []):
        if "grade_cd" not in clean or re.search(r"\b" + str(code) + r"\b", clean) is None:
            failures.append("Не сохранён фильтр грейда " + str(code))

    period = intent.get("period", {})
    if period.get("explicit"):
        start = date.fromisoformat(period["start"])
        end = date.fromisoformat(period["end_exclusive"]) - timedelta(days=1)
        if (
            "f_move" in clean
            and "v_org_path" in clean
            and not re.search(
                r"\b(?:\w+\.)?mv_dt\s+between\s+\w+\.dt_beg\s+and\s+\w+\.dt_end\b",
                clean,
            )
        ):
            failures.append("Исторические кадровые события требуют mv_dt BETWEEN path.dt_beg AND path.dt_end.")
        if (
            "f_hc_month" in clean
            and "v_org_path" in clean
            and not re.search(
                r"\b(?:\w+\.)?rep_dt\s+between\s+\w+\.dt_beg\s+and\s+\w+\.dt_end\b",
                clean,
            )
        ):
            failures.append("Исторические снимки требуют rep_dt BETWEEN path.dt_beg AND path.dt_end.")
        if period.get("kind") == "point":
            if start.isoformat() not in clean and start.strftime("%Y%m%d") not in clean:
                failures.append("Не сохранена указанная отчётная дата " + start.isoformat())
        else:
            date_columns = ("rep_dt", "mv_dt", "open_dt", "close_dt", "dt_beg", "dt_end")
            if not any(column in clean for column in date_columns):
                failures.append("Не задан временной фильтр по фактовой дате.")
            years = period.get("years") or [start.year]
            for year in years:
                if str(year) not in clean:
                    failures.append("Не сохранён период за " + str(year) + " год.")
            if not re.search(r"\b(?:between|strftime|substr)\b|>=|<=", clean):
                failures.append("Не задан диапазон дат для выбранного периода.")
            literals = re.findall(r"'(20\d{2}-\d{2}-\d{2})'", clean)
            if len(literals) < 2 and not re.search(r"substr\s*\([^)]*,\s*1\s*,\s*4", clean):
                failures.append("Для периода не заданы обе границы дат.")
            if end < start:
                failures.append("Некорректный диапазон периода.")

    metrics = set(intent.get("metrics", []))
    if "headcount" in metrics and not re.search(r"\bf_hc_month\b", clean):
        failures.append("Для списочной численности используйте месячные снимки f_hc_month.")
    if "headcount" in metrics and not re.search(r"\bhc\b", clean):
        failures.append("В SQL отсутствует показатель списочной численности.")
    if "turnover" in metrics and not (
        ("term_vol_cnt" in clean or "is_vol" in clean)
        and "hc" in clean
        and re.search(r"\bavg\s*\(", clean)
    ):
        failures.append("Текучесть должна использовать добровольные увольнения и среднюю месячную численность.")
    if "hires" in metrics and not (
        ("'hire'" in clean and "ou_to" in clean and "f_move" in clean)
        or ("hired_cnt" in clean and "f_hc_month" in clean)
    ):
        failures.append("Приём должен считаться по HIRE/ou_to либо hired_cnt.")
    if "dismissals" in metrics and not (
        ("'term'" in clean and "ou_from" in clean and "f_move" in clean)
        or ("term_cnt" in clean and "f_hc_month" in clean)
    ):
        failures.append("Увольнения должны считаться по TERM/ou_from либо term_cnt.")
    if (
        "dismissals" in metrics
        and "dismissal_reasons" not in metrics
        and "reason_cd" in clean
    ):
        failures.append("Подсчёт увольнений не должен ограничиваться отдельными причинами.")
    if (
        {"hires", "dismissals"}.issubset(metrics)
        and "month" in intent.get("groups", [])
    ):
        combined_events = (
            "mv_type in" in compact
            and "'hire'" in clean
            and "'term'" in clean
        )
        separate_events = (
            "'hire'" in clean
            and "'term'" in clean
            and "ou_to" in clean
            and "ou_from" in clean
        )
        if not (combined_events or separate_events):
            failures.append("Месячное кадровое движение должно включать только HIRE и TERM.")
        if not re.search(
            r"\b(?:substr|strftime)\s*\(\s*(?:\w+\.)?mv_dt\b",
            clean,
        ):
            failures.append("События необходимо агрегировать по месяцу mv_dt.")
        if re.search(r"\bgroup\s+by\s+(?:\w+\.)?mv_dt\b", clean):
            failures.append("Нельзя группировать месячные события по отдельной дате.")
    if "headcount" in metrics and "month" in intent.get("groups", []):
        if not re.search(
            r"\bhaving\b(?:(?!\bhaving\b).)*?\bsum\s*\(\s*(?:\w+\.)?hc\s*\)\s*>=\s*5\b",
            clean,
        ):
            failures.append("Для месячных групп численности требуется HAVING SUM(hc) >= 5.")
    if "grade_distribution" in metrics and (
        "grade_cd" not in clean or "group by" not in clean
    ):
        failures.append("Распределение по грейдам требует группировки по grade_cd.")
    if "fte" in metrics and "fte" not in clean:
        failures.append("В SQL отсутствует показатель FTE.")
    if "vacancies" in metrics and (
        "f_vacancy" not in clean or "open_dt" not in clean or ("close_dt" not in clean and "'open'" not in clean)
    ):
        failures.append("Открытые вакансии требуют даты открытия и закрытия либо текущего статуса OPEN.")
    if "month" in intent.get("groups", []) and (
        not re.search(r"\b(?:substr|strftime)\s*\(", clean)
        or "group by" not in clean
    ):
        failures.append("Помесячная группировка должна использовать дату факта и GROUP BY.")
    for group, column in (
        ("enterprise", "ent_name"), ("division", "div_name"),
        ("shop", "shop_name"), ("unit", "ou_name"),
        ("grade", "grade_cd"), ("category", "cat_cd"),
    ):
        if group in intent.get("groups", []) and (
            column not in clean or "group by" not in clean
        ):
            failures.append("Не сохранена группировка по разрезу " + group + ".")
    if re.search(r"\bдол", intent.get("question", "").lower()) and (
        "100.0" not in clean and "100 *" not in compact
    ):
        failures.append("Для долей требуется явный числитель и знаменатель.")
    if intent.get("custom_window"):
        if (
            "f_hc_month" not in clean
            or "rep_dt" not in clean
            or "group by" not in clean
            or not re.search(r"\bsum\s*\(\s*(?:\w+\.)?hc\s*\)", clean)
        ):
            failures.append("Численность должна агрегироваться по месячным снимкам.")
        if "over" not in clean or not re.search(r"\bsum\s*\(", clean):
            failures.append("Накопительные итоги должны считаться оконной суммой.")
        if re.search(r"\brep_dt\s*=\s*[^;\n]*\|\|\s*'-31'", clean):
            failures.append("Конец месяца нужно вычислять календарно, а не задавать фиксированным днём 31.")
        if "f_move" in clean:
            if (
                "'hire'" not in clean or "'term'" not in clean
                or "ou_to" not in clean or "ou_from" not in clean
                or "mv_dt" not in clean
            ):
                failures.append("Приём и увольнения должны считаться по HIRE/ou_to и TERM/ou_from.")
        elif not all(value in clean for value in ("hired_cnt", "term_cnt", "f_hc_month")):
            failures.append("Кадровые события должны использовать f_move либо официальные месячные счётчики.")

    return list(dict.fromkeys(failures))


def _turnover_plan(intent):
    groups = _groups(intent)
    if "month" in groups:
        time_expr = "h.rep_dt"
        group_exprs, labels = _select_groups([g for g in groups if g != "month"])
        group_exprs.append(time_expr)
        labels.append("Месяц")
        base_groups = list(group_exprs)
        numerator = "SUM(h.term_vol_cnt)"
        denominator = "SUM(h.hc)"
        precision = 2 if "enterprise" in groups else 1
        sql = (
            "SELECT " + ", ".join(group_exprs) + ", ROUND(100.0*" + numerator
            + "/NULLIF(" + denominator + ",0)," + str(precision) + ") AS turnover_pct, "
            + numerator + ", " + denominator + " "
        )
        clauses, params = _common_filter(intent, "h", "h.rep_dt")
        sql += (
            "FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id "
            "AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end "
        )
        if clauses:
            sql += "WHERE " + " AND ".join(clauses) + " "
        sql += "GROUP BY " + ", ".join(base_groups) + " HAVING SUM(h.hc)>=5 ORDER BY " + time_expr
        labels.extend(("Текучесть, %", "Добровольные увольнения", "Численность"))
        intent["result_columns"] = labels
        return sql, params, False, "Добровольные увольнения / списочная численность за месяц × 100."

    select_groups, labels = _select_groups(groups)
    entity_select = ["m." + expression.split(".", 1)[1] for expression in select_groups]
    monthly_groups = ["h.rep_dt"] + select_groups
    precision = 2 if "enterprise" in groups else 1
    clauses, params = _common_filter(intent, "h", "h.rep_dt")
    sql = (
        "WITH monthly AS (SELECT " + ", ".join(monthly_groups)
        + ", SUM(h.hc) AS hc, SUM(h.term_vol_cnt) AS voluntary_terms "
        + "FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id "
        + "AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end "
    )
    if clauses:
        sql += "WHERE " + " AND ".join(clauses) + " "
    sql += "GROUP BY " + ", ".join(monthly_groups) + " HAVING SUM(h.hc)>=5) "
    out_groups = list(entity_select) if select_groups else []
    out_select = entity_select + [
        "ROUND(100.0*SUM(voluntary_terms)/NULLIF(AVG(hc),0),"
        + str(precision) + ")",
        "SUM(voluntary_terms)",
        "ROUND(AVG(hc),1)",
    ]
    sql += "SELECT " + ", ".join(out_select) + " FROM monthly m"
    if out_groups:
        sql += " GROUP BY " + ", ".join(out_groups)
    sql += " HAVING AVG(hc)>=5"
    sql += " ORDER BY " + (out_groups[0] if out_groups else "2")
    intent["result_columns"] = (
        labels
        + ["Текучесть, %", "Добровольные увольнения", "ССЧ"]
    )
    return sql, params, False, "Добровольные увольнения / средняя месячная списочная численность × 100."


def _event_plan(intent):
    groups = _groups(intent)
    date_group, date_label = _date_group(intent, "m", "mv_dt")
    group_exprs, labels = _select_groups(
        [group for group in groups if group not in ("month", "year")]
    )
    if date_group:
        group_exprs = [date_group] + group_exprs
        labels = [date_label] + labels
    metrics = intent["metrics"]
    event_types = []
    for metric, event_type in (
        ("hires", "HIRE"), ("dismissals", "TERM"),
        ("transfers", "TRANSFER"), ("promotions", "PROMO"),
    ):
        if metric in metrics:
            event_types.append(event_type)
    if not event_types:
        return None
    site = (
        "CASE WHEN m.mv_type='HIRE' THEN m.ou_to "
        "WHEN m.mv_type='TERM' THEN m.ou_from ELSE m.ou_to END"
    )
    clauses, params = _entity_filters(intent)
    clauses.append("m.mv_type IN (" + ",".join("?" for _ in event_types) + ")")
    params.extend(event_types)
    start, end = _period_bounds(intent)
    clauses.extend(("m.mv_dt >= ?", "m.mv_dt < ?"))
    params.extend((start, min(end, (DATA_END + timedelta(days=1)).isoformat())))
    event_select = []
    for metric, event_type, label in (
        ("hires", "HIRE", "Принято"),
        ("dismissals", "TERM", "Уволено"),
        ("transfers", "TRANSFER", "Переводы"),
        ("promotions", "PROMO", "Сотрудники с повышением"),
    ):
        if metric not in metrics:
            continue
        if metric == "promotions":
            event_select.append("COUNT(DISTINCT CASE WHEN m.mv_type='PROMO' THEN m.emp_id END)")
        else:
            event_select.append(
                "SUM(CASE WHEN m.mv_type='" + event_type + "' THEN 1 ELSE 0 END)"
            )
        labels.append(label)
    select = list(group_exprs)
    sql = (
        "SELECT " + ", ".join(select + event_select)
        + " FROM f_move m JOIN v_org_path p ON p.ou_id=" + site
        + " AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end "
        + "WHERE " + " AND ".join(clauses)
    )
    group_by = ([date_group] if date_group else []) + _group_keys(
        [group for group in groups if group not in ("month", "year")]
    )
    if group_by:
        sql += " GROUP BY " + ", ".join(group_by)
    sql += " HAVING " + " AND ".join("COUNT(DISTINCT CASE WHEN m.mv_type='" + typ + "' THEN m.emp_id END) >= 5" for typ in event_types)
    sql += " ORDER BY " + (group_by[0] if group_by else "1")
    return sql, params, labels


def _dismissal_reason_plan(intent, include_share):
    start, end = _period_bounds(intent)
    filters, filter_params = _entity_filters(intent)
    clauses = ["m.mv_type='TERM'", "m.mv_dt>=?", "m.mv_dt<?"] + filters
    params = [start, min(end, (DATA_END + timedelta(days=1)).isoformat())] + filter_params
    grouped = (
        "grouped AS (SELECT r.reason_cd, r.reason_nm, COUNT(*) AS n "
        "FROM f_move m JOIN d_term_reason r ON r.reason_cd=m.reason_cd "
        "JOIN v_org_path p ON p.ou_id=m.ou_from AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end "
        "WHERE " + " AND ".join(clauses)
        + " GROUP BY r.reason_cd, r.reason_nm HAVING COUNT(DISTINCT m.emp_id)>=5)"
    )
    labels = ["Причина увольнения", "Количество увольнений"]
    if not include_share:
        return (
            "WITH " + grouped + " SELECT reason_nm, n FROM grouped ORDER BY n DESC",
            params,
            labels,
        )
    total_clauses = ["m.mv_type='TERM'", "m.mv_dt>=?", "m.mv_dt<?"] + filters
    total = (
        "total AS (SELECT COUNT(*) AS n FROM f_move m "
        "JOIN v_org_path p ON p.ou_id=m.ou_from AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end "
        "WHERE " + " AND ".join(total_clauses) + ")"
    )
    sql = (
        "WITH " + grouped + ", " + total
        + " SELECT grouped.reason_nm, grouped.n, "
        + "ROUND(100.0*grouped.n/NULLIF(total.n,0),1) AS share_pct "
        + "FROM grouped CROSS JOIN total ORDER BY grouped.n DESC"
    )
    labels.append("Доля увольнений, %")
    total_params = [start, min(end, (DATA_END + timedelta(days=1)).isoformat())] + filter_params
    return sql, params + total_params, labels


def create_plan(question: str, previous: dict | None = None, intent: dict | None = None):
    intent = intent or parse_intent(question, previous)
    if not intent.get("supported"):
        if intent.get("clarification"):
            return {"intent": intent, "clarification": intent["clarification"]}
        return None
    if intent.get("clarification"):
        return {"intent": intent, "clarification": intent["clarification"]}
    if intent.get("custom_window"):
        return None

    metrics = intent["metrics"]
    if any(metric not in {
        "headcount", "fte", "turnover", "salary", "payroll", "age",
        "age_count", "education", "grade_distribution", "vacancies",
        "vacancy_duration", "vacancy_sources", "hires", "dismissals",
        "transfers", "promotions", "dismissal_reasons",
        "average_headcount", "share", "new_units",
    } for metric in metrics):
        return None
    if intent.get("requires_period") and not intent["period"].get("explicit"):
        return {"intent": intent, "clarification": intent["clarification"]}

    if "new_units" in metrics and len(metrics) == 1:
        sql, params, labels = _new_units_plan(intent)
        plan = _plan(
            intent, sql, params, columns=labels,
            methodology="Дата создания подразделения берётся из d_org.dt_beg; текущая численность суммируется по дочерним подразделениям.",
        )
    elif "vacancy_duration" in metrics and len(metrics) == 1:
        sql, params, labels = _vacancy_history_plan(intent, "vacancy_duration")
        plan = _plan(intent, sql, params, columns=labels, methodology="Закрытые вакансии по close_dt; среднее days_to_close и количество закрытий.")
    elif "vacancy_sources" in metrics and len(metrics) == 1:
        sql, params, labels = _vacancy_history_plan(intent, "vacancy_sources")
        plan = _plan(intent, sql, params, columns=labels, methodology="Распределение вакансий по источнику и дате открытия.")
    elif "vacancies" in metrics and len(metrics) == 1:
        sql, params, labels = _vacancy_plan(intent)
        plan = _plan(intent, sql, params, columns=labels, methodology="Вакансии, открытые не позднее отчётной даты и не закрытые/отменённые к концу этой даты.")
    elif "average_headcount" in metrics and len(metrics) == 1:
        sql, params, labels = _average_headcount_plan(intent)
        plan = _plan(
            intent, sql, params, columns=labels,
            methodology="Среднее месячных сумм списочной численности за выбранный период.",
        )
    elif "turnover" in metrics and len(metrics) == 1:
        sql, params, safe, methodology = _turnover_plan(intent)
        plan = _plan(intent, sql, params, columns=intent.get("result_columns"), methodology=methodology)
    elif "dismissal_reasons" in metrics and set(metrics).issubset({"dismissal_reasons", "share"}):
        sql, params, labels = _dismissal_reason_plan(intent, "share" in metrics)
        plan = _plan(
            intent, sql, params, columns=labels,
            safe_aggregate=True, methodology="Увольнения по ou_from; проверка distinct сотрудников каждой группы.",
        )
    elif set(metrics).issubset({"hires", "dismissals", "transfers", "promotions"}) and metrics:
        event_plan = _event_plan(intent)
        if event_plan is None:
            return None
        sql, params, labels = event_plan
        plan = _plan(
            intent, sql, params, columns=labels,
            safe_aggregate=True,
            methodology="Приём по ou_to; увольнение по ou_from; переводы и повышения по ou_to; REORG не включается.",
        )
        plan["add_changes"] = (
            intent.get("comparison")
            and len(intent["period"].get("years", [])) > 1
            and bool(re.search(r"\b(?:абсолют\w*|процент\w*|изменени\w*)\b", question, re.I))
        )
    elif set(metrics).issubset({"headcount", "fte", "share"}) and metrics:
        sql, params, safe, methodology = _headcount_plan(intent, metrics)
        plan = _plan(
            intent, sql, params, safe_aggregate=safe,
            columns=intent.get("result_columns"),
            methodology=methodology,
        )
    elif len(metrics) == 1 and metrics[0] == "average_headcount":
        sql, params, labels = _average_headcount_plan(intent)
        plan = _plan(
            intent, sql, params, columns=labels,
            methodology="Среднее месячных сумм списочной численности за выбранный период.",
        )
    elif len(metrics) == 1 and metrics[0] in {
        "salary", "payroll", "age", "age_count", "education", "grade_distribution"
    }:
        built = _sensitive_plan(intent, metrics[0])
        if built is None:
            return None
        sql, params, labels = built
        plan = _plan(
            intent, sql, params, safe_aggregate=True, columns=labels,
            methodology="Агрегаты по активным назначениям; результирующие группы менее 5 сотрудников скрыты.",
        )
    else:
        return None

    if intent.get("comparison") and len(intent["period"].get("years", [])) > 1:
        plan["comparison_years"] = intent["period"]["years"]
    return plan
