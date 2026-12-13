"""Доступ к официальному синтетическому хранилищу кейса.

Единственная точка, где семантический слой открывает БД: соединение всегда
read-only, драйвер и DSN переопределяются окружением (`DB_DRIVER`, `DB_DSN`).
Относительный путь в `DB_DSN` разрешается от каталога официального датасета
`backend/data/official/`.
"""

import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from app import settings

OFFICIAL = settings.OFFICIAL_DIR


def database_path():
    """Путь к БД официального датасета с учётом `DB_DSN`."""
    dsn = os.getenv('DB_DSN')
    if not dsn:
        return settings.OFFICIAL_DB
    if not dsn.startswith('sqlite:///'):
        raise ValueError('Expected sqlite:/// DSN')
    path = Path(dsn[len('sqlite:///'):])
    return path if path.is_absolute() else OFFICIAL / path


@contextmanager
def connect(scoped=False):
    driver = os.getenv('DB_DRIVER', 'sqlite')
    if driver != 'sqlite':
        raise NotImplementedError('PostgreSQL adapter is not implemented yet')
    connection = sqlite3.connect(
        database_path().resolve().as_uri() + '?mode=ro',
        uri=True,
    )
    try:
        if scoped:
            from app.access import scope
            direction = scope()
            if direction != 'ALL':
                # direction is a server-side allowlisted code, not user input.
                for table, columns in {
                    'f_hc_month':'rep_dt,ou_id,cat_cd,grade_cd,sex,hc,fte,hired_cnt,term_cnt,term_vol_cnt',
                    'f_assign':'emp_id,ou_id,pos_id,grade_cd,emp_type,rate,salary,dt_beg,dt_end,is_actual',
                    'f_vacancy':'ou_id,pos_id,grade_cd,open_dt,close_dt,status,src,days_to_close',
                }.items():
                    connection.execute(f"CREATE TEMP VIEW {table} AS SELECT {columns} FROM main.{table} WHERE ou_id IN (SELECT ou_id FROM main.v_org_path WHERE ou_type='{direction}')")
                connection.execute(f"CREATE TEMP VIEW f_move AS SELECT emp_id,mv_dt,mv_type,ou_from,ou_to,pos_from,pos_to,reason_cd FROM main.f_move WHERE (CASE WHEN mv_type='TERM' THEN ou_from ELSE ou_to END) IN (SELECT ou_id FROM main.v_org_path WHERE ou_type='{direction}')")
        connection.execute('PRAGMA query_only=ON')
        yield connection
    finally:
        connection.close()


def catalog():
    with connect() as connection:
        dates = connection.execute(
            'SELECT MIN(rep_dt), MAX(rep_dt), COUNT(DISTINCT rep_dt) FROM f_hc_month'
        ).fetchone()
        organization = connection.execute(
            'SELECT ou_id,ou_code,ou_name,ou_lvl,ou_type,parent_ou_id,dt_beg,dt_end,is_actual '
            'FROM d_org ORDER BY ou_id'
        ).fetchall()
        dictionaries = {}
        for table in (
            'd_ou_type', 'd_cat', 'd_grade', 'd_pos', 'd_term_reason', 'd_edu',
            'd_mv_type', 'd_emp_type', 'd_vac_status', 'd_vac_src',
        ):
            cursor = connection.execute('SELECT * FROM ' + table)
            dictionaries[table] = [
                dict(zip([column[0] for column in cursor.description], row))
                for row in cursor.fetchall()
            ]
        return {
            'dialect': 'sqlite',
            'date_min': dates[0],
            'date_max': dates[1],
            'months': dates[2],
            'organization': [
                dict(zip(
                    ('ou_id', 'ou_code', 'ou_name', 'ou_lvl', 'ou_type',
                     'parent_ou_id', 'dt_beg', 'dt_end', 'is_actual'),
                    row,
                ))
                for row in organization
            ],
            'dictionaries': dictionaries,
        }


def model_context():
    document = next(OFFICIAL.glob('01*.md')).read_text(encoding='utf-8-sig')
    return {
        'business_rules': document,
        'schema': (OFFICIAL / 'ddl_sqlite.sql').read_text(encoding='utf-8-sig'),
        'domains': catalog(),
    }


if __name__ == '__main__':
    data = catalog()
    print(json.dumps(
        {key: value for key, value in data.items() if key not in ('organization', 'dictionaries')},
        ensure_ascii=False,
    ))
    print('Organization records:', len(data['organization']))
