"""Read-only исполнитель официального кадрового хранилища.

Единственное место, где SQL попадает в официальную БД. Соединение открывается
`source.connect()` (read-only), а авторизатор запрещает персональные таблицы и
колонки, изменяющие операции и неизвестные функции. Здесь же собирается
контракт отчёта: формат, подпись, `mode_source` и `metric_spec`.
"""

import re
import sqlite3
import time

from .source import connect

BLOCKED = {"d_emp", "f_assign"}
SAFE_AGGREGATE_COLUMNS = {
    "d_emp": {"emp_id", "birth_dt", "edu_cd", "sex"},
    "f_assign": {
        "emp_id", "ou_id", "pos_id", "grade_cd", "emp_type", "rate",
        "salary", "dt_beg", "dt_end", "is_actual",
    },
    "f_move": {"emp_id"},
}
SAFE_FUNCTIONS = {
    "sum", "count", "avg", "min", "max", "round", "coalesce", "nullif",
    "substr", "strftime", "date", "julianday", "cast", "abs", "lower",
    "upper", "like", "row_number", "rank", "dense_rank", "lag", "lead",
    "total", "ifnull", "case",
}


def execute(sql, params=(), safe_aggregate=False, *, enforce_policy=False):
    if (
        not isinstance(sql, str)
        or len(sql.encode("utf-8")) > 12000
        or not re.match(r"^\s*(SELECT|WITH)\b", sql, re.I)
        or "\x00" in sql
    ):
        raise ValueError("Разрешены только запросы SELECT/WITH")

    if enforce_policy:
        from app.semantic.privacy import SnapshotK
        sql = re.sub(r"\s+LIMIT\s+\d+\s*$", "", sql, flags=re.I)
        sql = re.sub(r'SUM\(h\.hc\)\s*>=\s*5', 'require_k(snapshot_k(h.rep_dt,h.ou_id,h.cat_cd,h.grade_cd,h.sex,h.hc))', sql, flags=re.I)
        sql = re.sub(r'(AVG\(hc\)|COUNT\(DISTINCT [^)]*\))\s*>=\s*5', r'require_k(\1)', sql, flags=re.I)
    with connect(scoped=enforce_policy) as connection:
        rejected = [False]
        def require_k(n):
            if not enforce_policy: return int(n is not None and n >= 5)
            if n is None or n < 5:
                rejected[0] = True
            return 1
        def require_complement(n):
            if not enforce_policy: return int(n is not None and (n == 0 or n >= 5))
            if n is None or 0 < n < 5:
                rejected[0] = True
            return 1
        if enforce_policy:
            connection.create_aggregate('snapshot_k', 6, SnapshotK)
        connection.create_function('require_k', 1, require_k)
        connection.create_function('require_complement', 1, require_complement)
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type IN ('table','view')"
            )
        }

        def authorize(action, table, column, *_):
            if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE):
                return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_READ:
                if table in BLOCKED:
                    allowed = SAFE_AGGREGATE_COLUMNS.get(table, set())
                    if not safe_aggregate or column not in allowed:
                        return sqlite3.SQLITE_DENY
                if table == "f_move" and column == "emp_id" and not safe_aggregate:
                    return sqlite3.SQLITE_DENY
                if table in tables and column not in {
                    "mv_id", "vac_id", "avg_sal", "fio", "email", "tab_num",
                    *({"emp_id"} if not safe_aggregate else set()),
                }:
                    return sqlite3.SQLITE_OK
            if action == sqlite3.SQLITE_FUNCTION and ((column or "").lower() in SAFE_FUNCTIONS or (column in ("require_k", "require_complement") or (enforce_policy and column == "snapshot_k"))):
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY

        connection.set_authorizer(authorize)
        deadline = time.monotonic() + 5
        connection.set_progress_handler(lambda: int(time.monotonic() > deadline), 1000)
        cursor = connection.execute(sql, params)
        rows = cursor.fetchmany(1001)
        if enforce_policy and (rejected[0] or not rows):
            from app.access import PolicyDenied
            raise PolicyDenied('Недостаточно данных для безопасного ответа: каждая группа должна включать не менее пяти сотрудников. Укрупните выборку.')
        if len(rows) > 1000:
            raise ValueError("Слишком много строк; уточните запрос")
        return {
            "columns": [column[0] for column in cursor.description],
            "rows": [list(row) for row in rows],
            "sql": sql,
            "parameters": list(params),
            "synthetic": True,
        }


def summarize_rows(columns, rows):
    """Describe actual returned cells, not guessed statistics."""
    if not rows:return 'Нет данных.'
    def show(value):
        if value is None:return '—'
        if isinstance(value, float):return f'{value:g}'
        return str(value)
    lines=['; '.join(f'{key}: {show(value)}' for key,value in zip(columns,row) if value is not None)
           for row in rows[:8]]
    if len(rows)>8:lines.append(f'Ещё {len(rows)-8} строк — в таблице.')
    return '\n'.join(lines)


def result(
    sql,
    fmt="auto",
    title="Кадровая аналитика",
    params=(),
    *,
    safe_aggregate=False,
    intent=None,
    methodology=None,
    column_labels=None,
    enforce_policy=False,
):
    response = execute(sql, params, safe_aggregate=safe_aggregate, enforce_policy=enforce_policy)
    rows = response["rows"]
    if column_labels and len(column_labels) == len(response["columns"]):
        response["columns"] = list(column_labels)

    requested_format = fmt
    if fmt == "auto":
        if len(rows) == 1:
            fmt = "text"
        else:
            metric = intent.get("metric") if isinstance(intent, dict) else None
            groups = intent.get("groups", []) if isinstance(intent, dict) else []
            years = intent.get("period", {}).get("years", []) if isinstance(intent, dict) else []
            exact_year_ends = bool(
                isinstance(intent, dict)
                and len(re.findall(r"\bконец\s+20\d{2}\b", intent.get("question", "").lower())) > 1
            )
            use_chart = bool(
                "month" in groups
                or metric in ("grade_distribution", "vacancy_sources")
                or (
                    metric == "headcount"
                    and intent.get("comparison")
                    and len(years) > 1
                    and not exact_year_ends
                )
            )
            fmt = "chart" if use_chart else "table"
    chart_type = fmt if fmt in ("bar", "line", "pie", "horizontal_bar") else "auto"
    if fmt in ("bar", "line", "pie", "horizontal_bar", "graph"):
        fmt = "chart"
    if fmt not in ("text", "table", "chart"):
        fmt = "table"

    summary = summarize_rows(response["columns"],rows)
    output = {
        **response,
        "title": title,
        "format": fmt,
        "mode": fmt,
        "text_summary": summary,
        "show_summary": True,
        "mode_source": "official_aggregate" if safe_aggregate else "official",
        "chart_type": chart_type,
        "methodology": methodology or "Официальная методика расчёта по кадровому хранилищу.",
    }
    if intent is not None:
        output["metric_spec"] = intent
    if requested_format != "auto":
        output["requested_format"] = requested_format
    return output
