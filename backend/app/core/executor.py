"""Read-only analytical execution; not a semantic SQL validator."""
import logging
import sqlite3
import time
from pathlib import Path

from app.sql.policy import SqlAuthorizer

logger = logging.getLogger(__name__)

# CTE компилятора, для которых SQLite запрашивает пустой столбец при COUNT(*).
COMPILER_CTES = ('months', 'snap')


class QueryRejected(ValueError):
    def __init__(self, message, kind='rejected'):
        super().__init__(message)
        self.kind = kind


def execute_readonly(path, sql, params=None, *, max_rows=1000, timeout=3.0):
    if not isinstance(sql, str) or not sql.strip() or len(sql) > 50000:
        raise QueryRejected('Недопустимый размер SQL', 'invalid')
    if not 1 <= max_rows <= 10000 or not 0 < timeout <= 30:
        raise ValueError('Некорректные ограничения')
    conn = sqlite3.connect(
        Path(path).resolve().as_uri() + '?mode=ro',
        uri=True,
        timeout=timeout,
    )
    authorization_denied = False
    try:
        conn.execute('PRAGMA query_only=ON')

        authorizer = SqlAuthorizer(
            allow_employee_id=True,
            cte_names=COMPILER_CTES,
        )

        def guarded_authorize(*args):
            nonlocal authorization_denied
            decision = authorizer(*args)
            if decision == sqlite3.SQLITE_DENY:
                logger.warning('SQL authorization denied: %r', (args,))
                authorization_denied = True
            return decision

        conn.set_authorizer(guarded_authorize)
        deadline = time.monotonic() + timeout
        conn.set_progress_handler(lambda: int(time.monotonic() > deadline), 1000)
        cursor = conn.execute(sql, params if params is not None else {})
        if cursor.description is None:
            raise QueryRejected('Ожидался аналитический результат', 'invalid')
        rows = cursor.fetchmany(max_rows + 1)
        if len(rows) > max_rows:
            raise QueryRejected('Превышен лимит строк; уточните запрос', 'row_limit')
        return [d[0] for d in cursor.description], rows
    except sqlite3.Error as exc:
        message = str(exc).lower()
        if authorization_denied:
            kind = 'security'
        elif 'interrupted' in message:
            kind = 'timeout'
        elif any(token in message for token in (
            'syntax error', 'no such column', 'no such table',
            'no such function', 'ambiguous column', 'misuse of aggregate',
            'incomplete input', 'wrong number of arguments',
        )):
            kind = 'schema' if ('no such' in message or 'ambiguous' in message) else 'syntax'
        else:
            kind = 'execution'
        raise QueryRejected('SQL отклонён или не может быть выполнен', kind) from exc
    finally:
        conn.close()
