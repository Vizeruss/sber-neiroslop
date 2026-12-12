"""Read-only analytical execution; not a semantic SQL validator."""
import logging
import sqlite3
import time
from pathlib import Path

class QueryRejected(ValueError):
    def __init__(self,message,kind='rejected'):
        super().__init__(message)
        self.kind=kind

VIEWS={'workforce','hr_events'}
TABLES={'employment_periods','employees','departments','sites','grades','events'}
FUNCTIONS={
    'count','sum','avg','min','max','coalesce','nullif','substr','round','abs',
    'date','strftime','ifnull','total','row_number','rank','dense_rank','lag',
    'lead','lower','upper','length','cast','like','printf','trim','julianday',
    'iif','first_value','last_value','nth_value','ntile','percent_rank','cume_dist'
}

def authorize(action,a,b,db,source):
    # SQLite emits a synthetic empty-column read for COUNT(*) after view expansion.
    if action==sqlite3.SQLITE_READ and db in (None, "main") and b=="" and a in (TABLES | VIEWS | {"months","snap"}):
        return sqlite3.SQLITE_OK
    if action in (sqlite3.SQLITE_SELECT,sqlite3.SQLITE_RECURSIVE):
        return sqlite3.SQLITE_OK
    if action==sqlite3.SQLITE_READ and db=='main':
        if a in VIEWS or (a in TABLES and source in VIEWS):
            return sqlite3.SQLITE_OK
    if action==sqlite3.SQLITE_FUNCTION and (b or '').lower() in FUNCTIONS:
        return sqlite3.SQLITE_OK
    logging.getLogger(__name__).warning("SQL authorization denied: action=%r table=%r column=%r db=%r source=%r", action,a,b,db,source)
    return sqlite3.SQLITE_DENY

def execute_readonly(path,sql,params=None,*,max_rows=1000,timeout=3.0):
    if not isinstance(sql,str) or not sql.strip() or len(sql)>50000:
        raise QueryRejected('Недопустимый размер SQL','invalid')
    if not 1<=max_rows<=10000 or not 0<timeout<=30:
        raise ValueError('Некорректные ограничения')
    conn=sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,timeout=timeout)
    authorization_denied=False
    try:
        conn.execute('PRAGMA query_only=ON')
        def guarded_authorize(*args):
            nonlocal authorization_denied
            decision=authorize(*args)
            authorization_denied=authorization_denied or decision==sqlite3.SQLITE_DENY
            return decision
        conn.set_authorizer(guarded_authorize)
        deadline=time.monotonic()+timeout
        conn.set_progress_handler(lambda: int(time.monotonic()>deadline),1000)
        cursor=conn.execute(sql,params if params is not None else {})
        if cursor.description is None:
            raise QueryRejected('Ожидался аналитический результат','invalid')
        rows=cursor.fetchmany(max_rows+1)
        if len(rows)>max_rows:
            raise QueryRejected('Превышен лимит строк; уточните запрос','row_limit')
        return [d[0] for d in cursor.description],rows
    except sqlite3.Error as exc:
        message=str(exc).lower()
        if authorization_denied:
            kind='security'
        elif 'interrupted' in message:
            kind='timeout'
        elif any(token in message for token in (
            'syntax error', 'no such column', 'no such table',
            'no such function', 'ambiguous column', 'misuse of aggregate',
            'incomplete input', 'wrong number of arguments',
        )):
            kind='schema' if ('no such' in message or 'ambiguous' in message) else 'syntax'
        else:
            kind='execution'
        raise QueryRejected('SQL отклонён или не может быть выполнен',kind) from exc
    finally:
        conn.close()
