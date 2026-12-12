import os, sqlite3, json
from pathlib import Path
from contextlib import contextmanager
ROOT = Path(__file__).resolve().parents[1]
OFFICIAL = ROOT / 'official'
@contextmanager
def connect():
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
