"""Единая политика доступа к SQL.

Здесь живут разрешённые объекты и функции, авторизатор SQLite и структурная
проверка сгенерированного моделью SQL. И `app.sql.llm_sql`, и
`app.core.executor` используют этот модуль, чтобы правила не расходились.
"""

import re
import sqlite3

VIEWS = {'workforce', 'hr_events'}

TABLES = {
    'employment_periods',
    'employees',
    'departments',
    'sites',
    'grades',
    'events',
}

FUNCTIONS = {
    'count', 'sum', 'avg', 'min', 'max', 'round', 'coalesce', 'nullif',
    'strftime', 'date', 'substr', 'cast', 'abs', 'total', 'like', 'lower',
    'upper', 'printf', 'ifnull', 'length', 'trim', 'julianday', 'iif',
    'rank', 'dense_rank', 'row_number', 'lag', 'lead', 'first_value',
    'last_value', 'nth_value', 'ntile', 'percent_rank', 'cume_dist',
}

MAX_SQL_BYTES = 12000

_FORBIDDEN_OPERATION = re.compile(
    r'\s*(INSERT|UPDATE|DELETE|REPLACE|DROP|ALTER|CREATE|ATTACH|DETACH|PRAGMA)\b',
    re.I,
)

_RESTRICTED_IDENTIFIER = re.compile(
    r'\b(employees|employment_periods|events|sites|departments|grades'
    r'|sqlite_\w+|employee_id)\b',
    re.I,
)

_DIRECT_TABLE = re.compile(
    r'\b(?:FROM|JOIN)\s+(?:(?:main|temp)\s*\.\s*)?["`\[]?'
    r'(?:employees|employment_periods|events|sites|departments|grades)\b',
    re.I,
)

_AGGREGATE = re.compile(r'\b(count|sum|avg|min|max|total)\s*\(', re.I)

_STATEMENT = re.compile(r'\s*(SELECT|WITH)\b', re.I)


class UnsafeQuery(ValueError):
    def __init__(self, message, code='invalid'):
        super().__init__(message)
        self.code = code


def validate_generated_sql(sql):
    """Структурная проверка SQL, сгенерированного моделью.

    Отклоняет всё, кроме агрегирующего SELECT по представлениям. Для
    детерминированного пути не применяется: компилятор строит доверенный SQL
    и обращается к `employee_id` внутри COUNT(DISTINCT ...).
    """
    if not isinstance(sql, str):
        raise UnsafeQuery('Read-only SELECT required', 'invalid_shape')
    if _FORBIDDEN_OPERATION.match(sql):
        raise UnsafeQuery('Read-only SELECT required', 'forbidden_operation')
    if len(sql.encode()) > MAX_SQL_BYTES or '\x00' in sql:
        raise UnsafeQuery('Invalid SQL length', 'invalid_size')
    if _RESTRICTED_IDENTIFIER.search(sql):
        raise UnsafeQuery('Restricted identifier', 'restricted_identifier')
    if _DIRECT_TABLE.search(sql):
        raise UnsafeQuery('Direct table access forbidden', 'restricted_identifier')
    if not _STATEMENT.match(sql):
        raise UnsafeQuery('Read-only SELECT required', 'invalid_shape')
    if not _AGGREGATE.search(sql):
        raise UnsafeQuery('Aggregate required', 'not_aggregated')


class SqlAuthorizer:
    """Авторизатор SQLite с единым набором правил.

    `allow_employee_id=True` включается только для детерминированного пути:
    компилятор считает `COUNT(DISTINCT employee_id)` по представлению
    `workforce`. `cte_names` перечисляет CTE, для которых SQLite запрашивает
    пустой столбец при `COUNT(*)`.
    """

    def __init__(self, *, allow_employee_id=False, cte_names=()):
        self.allow_employee_id = allow_employee_id
        self.cte_names = set(cte_names)
        self.expanded = set()

    def __call__(self, action, name, column, database, source):
        if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE):
            return sqlite3.SQLITE_OK

        if action == sqlite3.SQLITE_READ:
            return self._read(name, column, database, source)

        if action == sqlite3.SQLITE_FUNCTION:
            if (column or '').lower() in FUNCTIONS:
                return sqlite3.SQLITE_OK

        return sqlite3.SQLITE_DENY

    def _read(self, name, column, database, source):
        if database not in (None, 'main'):
            return sqlite3.SQLITE_DENY

        if name in VIEWS:
            if column == 'employee_id' and not self.allow_employee_id:
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        if source in VIEWS:
            # Раскрытие представления: базовые таблицы доступны только изнутри.
            self.expanded.add(name)
            if name in TABLES or name in VIEWS:
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY

        if column == '':
            # SQLite запрашивает пустой столбец при COUNT(*). Разрешаем только
            # таблицам, раскрывшимся из представления, и известным CTE.
            if name in self.expanded or name in self.cte_names:
                return sqlite3.SQLITE_OK

        return sqlite3.SQLITE_DENY
