import os, sqlite3, json
from pathlib import Path
from contextlib import contextmanager
from .access import AccessScope
ROOT = Path(__file__).resolve().parents[1]
OFFICIAL = ROOT / 'official'
def _sql_literal(value):
    return "'" + value.replace("'", "''") + "'"


def _create_access_tables(con, access_scope):
    direction = _sql_literal(access_scope.direction_type)
    con.executescript(
        f"""
        CREATE TEMP TABLE v_org_path AS
        SELECT * FROM main.v_org_path WHERE ou_type={direction};

        CREATE TEMP TABLE d_org AS
        SELECT * FROM main.d_org WHERE ou_type={direction};

        CREATE TEMP TABLE f_hc_month AS
        SELECT h.rep_dt,h.ou_id,h.cat_cd,h.grade_cd,h.sex,h.hc,h.fte,
               h.hired_cnt,h.term_cnt,h.term_vol_cnt
        FROM main.f_hc_month h
        JOIN main.v_org_path p ON p.ou_id=h.ou_id
          AND h.rep_dt BETWEEN p.dt_beg AND p.dt_end
        WHERE p.ou_type={direction};

        CREATE TEMP TABLE f_move AS
        SELECT m.mv_dt,m.mv_type,m.ou_from,m.ou_to,m.pos_from,m.pos_to,m.reason_cd
        FROM main.f_move m
        WHERE EXISTS (
          SELECT 1 FROM main.v_org_path p
          WHERE p.ou_type={direction}
            AND (
              (m.mv_type='HIRE' AND p.ou_id=m.ou_to)
              OR (m.mv_type='TERM' AND p.ou_id=m.ou_from)
              OR (m.mv_type NOT IN ('HIRE','TERM') AND p.ou_id=m.ou_to)
            )
            AND m.mv_dt BETWEEN p.dt_beg AND p.dt_end
        );

        CREATE TEMP TABLE f_assign AS
        SELECT a.emp_id,a.ou_id,a.pos_id,a.grade_cd,a.emp_type,a.rate,a.salary,
               a.dt_beg,a.dt_end,a.is_actual
        FROM main.f_assign a
        WHERE EXISTS (
          SELECT 1 FROM main.v_org_path p
          WHERE p.ou_type={direction}
            AND p.ou_id=a.ou_id
            AND a.dt_beg <= p.dt_end
            AND a.dt_end >= p.dt_beg
        );

        CREATE TEMP TABLE d_emp AS
        SELECT e.emp_id,e.birth_dt,e.edu_cd,e.sex
        FROM main.d_emp e
        WHERE EXISTS (
          SELECT 1 FROM main.f_assign a
          JOIN main.v_org_path p ON p.ou_id=a.ou_id
            AND a.dt_beg <= p.dt_end
            AND a.dt_end >= p.dt_beg
          WHERE a.emp_id=e.emp_id AND p.ou_type={direction}
        );

        CREATE TEMP TABLE f_vacancy AS
        SELECT v.*
        FROM main.f_vacancy v
        JOIN main.v_org_path p ON p.ou_id=v.ou_id
          AND v.open_dt BETWEEN p.dt_beg AND p.dt_end
        WHERE p.ou_type={direction};

        CREATE TEMP TABLE d_ou_type AS SELECT * FROM main.d_ou_type;
        CREATE TEMP TABLE d_cat AS SELECT * FROM main.d_cat;
        CREATE TEMP TABLE d_grade AS SELECT * FROM main.d_grade;
        CREATE TEMP TABLE d_pos AS SELECT * FROM main.d_pos;
        CREATE TEMP TABLE d_term_reason AS SELECT * FROM main.d_term_reason;
        CREATE TEMP TABLE d_edu AS SELECT * FROM main.d_edu;
        CREATE TEMP TABLE d_mv_type AS SELECT * FROM main.d_mv_type;
        CREATE TEMP TABLE d_emp_type AS SELECT * FROM main.d_emp_type;
        CREATE TEMP TABLE d_vac_status AS SELECT * FROM main.d_vac_status;
        CREATE TEMP TABLE d_vac_src AS SELECT * FROM main.d_vac_src;
        """
    )


def access_authorizer(access_scope):
    def authorize(action, table, column, database, source):
        if (
            access_scope is not None
            and access_scope.direction_type is not None
            and action == sqlite3.SQLITE_READ
            and database == "main"
            and source is None
        ):
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    return authorize


@contextmanager
def connect(access_scope: AccessScope | None = None):
    driver = os.getenv('DB_DRIVER','sqlite')
    if driver != 'sqlite':
        raise NotImplementedError('PostgreSQL adapter is not implemented yet')
    dsn = os.getenv('DB_DSN','sqlite:///official/hr_synthetic.sqlite')
    if not dsn.startswith('sqlite:///'):
        raise ValueError('Expected sqlite:/// DSN')
    path = Path(dsn[len('sqlite:///'):])
    if not path.is_absolute(): path = ROOT / path
    con = sqlite3.connect(path.resolve().as_uri()+'?mode=ro', uri=True)
    try:
        if access_scope is not None and access_scope.direction_type is not None:
            _create_access_tables(con, access_scope)
            con.set_authorizer(access_authorizer(access_scope))
        con.execute('PRAGMA query_only=ON')
        yield con
    finally: con.close()

def catalog():
    with connect() as con:
        dates = con.execute('SELECT MIN(rep_dt), MAX(rep_dt), COUNT(DISTINCT rep_dt) FROM f_hc_month').fetchone()
        org = con.execute('SELECT ou_id,ou_code,ou_name,ou_lvl,ou_type,parent_ou_id,dt_beg,dt_end,is_actual FROM d_org ORDER BY ou_id').fetchall()
        dictionaries = {}
        for table in ('d_ou_type','d_cat','d_grade','d_pos','d_term_reason','d_edu','d_mv_type','d_emp_type','d_vac_status','d_vac_src'):
            cur=con.execute('SELECT * FROM '+table)
            dictionaries[table]=[dict(zip([c[0] for c in cur.description],r)) for r in cur.fetchall()]
        return {'dialect':'sqlite','date_min':dates[0],'date_max':dates[1],'months':dates[2], 'organization':[dict(zip(('ou_id','ou_code','ou_name','ou_lvl','ou_type','parent_ou_id','dt_beg','dt_end','is_actual'),r)) for r in org], 'dictionaries':dictionaries}

def model_context():
    doc = next(OFFICIAL.glob('01*.md')).read_text(encoding='utf-8-sig')
    return {'business_rules':doc,'schema':(OFFICIAL/'ddl_sqlite.sql').read_text(encoding='utf-8-sig'),'domains':catalog()}

if __name__ == '__main__':
    c=catalog()
    print(json.dumps({k:v for k,v in c.items() if k not in ('organization','dictionaries')},ensure_ascii=False))
    print('Organization records:',len(c['organization']))
