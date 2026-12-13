"""Persistent manager identities; direction is immutable for each identity."""
import hashlib, hmac, os, re, secrets, sqlite3, uuid
from contextlib import contextmanager, closing
from app import settings

ID = re.compile(r'manager_[0-9a-f]{32}\Z')

@contextmanager
def registry():
    path = settings.DIALOGS_DB.with_name('managers_v65.db')
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=10)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute('''CREATE TABLE IF NOT EXISTS managers (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, direction TEXT NOT NULL,
            active INTEGER NOT NULL CHECK(active IN (0,1)), token_hash TEXT NOT NULL)''')
        yield db

def directions():
    from app.access import TYPES, scope_label
    from app.semantic.source import connect
    with connect() as db:
        codes = [r[0] for r in db.execute('SELECT DISTINCT ou_type FROM v_org_path WHERE ou_type IS NOT NULL ORDER BY 1')]
    return [{'id': code, 'label': scope_label(code)} for code in codes if code in TYPES]

def _public(row):
    from app.access import scope_label
    return {'id':row['id'], 'name':row['name'], 'direction':row['direction'],
            'direction_label':scope_label(row['direction']), 'active':bool(row['active']), 'builtin':False}

def lookup(ident, active_only=True):
    if not isinstance(ident,str) or not ID.fullmatch(ident): return None
    with registry() as db:
        row=db.execute('SELECT * FROM managers WHERE id=?',(ident,)).fetchone()
    if not row or (active_only and not row['active']): return None
    return _public(row)

def default_manager():
    from app.access import TYPES, scope_label
    code=os.getenv('MANAGER_DIRECTION','REPAIR').upper()
    if code not in TYPES: raise ValueError('Invalid MANAGER_DIRECTION')
    genitive={'REPAIR':'ремонта','SERV':'обслуживания','PROD':'производства','LOG':'логистики','ADM':'администрации','CORP':'корпоративных функций'}
    return {'id':'manager','name':'Руководитель направления '+genitive[code], 'direction':code,'direction_label':scope_label(code),'active':True,'builtin':True}

def all_managers():
    with registry() as db:
        rows=db.execute('SELECT * FROM managers ORDER BY rowid').fetchall()
    return [default_manager(), *map(_public,rows)]

def create(name,direction):
    name=' '.join(name.split())
    if not name or len(name)>80 or any(ord(c)<32 for c in name): raise ValueError('Укажите имя руководителя (до 80 символов).')
    if direction not in {d['id'] for d in directions()}: raise ValueError('Выберите существующее направление.')
    ident='manager_'+uuid.uuid4().hex
    token=secrets.token_urlsafe(32)
    with registry() as db:
        db.execute('INSERT INTO managers VALUES(?,?,?,?,?)',(ident,name,direction,1,hashlib.sha256(token.encode()).hexdigest()))
    result=lookup(ident)
    if os.getenv('EVRAZ_REQUIRE_AUTH')=='1': result['token']=token
    return result

def set_active(ident,active):
    if not ID.fullmatch(ident): return None
    with registry() as db:
        if not db.execute('UPDATE managers SET active=? WHERE id=?',(int(active),ident)).rowcount:return None
    return lookup(ident,False)

def token_valid(ident,token):
    if not isinstance(token,str) or not ID.fullmatch(ident):return False
    with registry() as db:
        row=db.execute('SELECT token_hash FROM managers WHERE id=? AND active=1',(ident,)).fetchone()
    return bool(row and hmac.compare_digest(row[0],hashlib.sha256(token.encode()).hexdigest()))

def profile_options(current, audit=False):
    managers=all_managers()
    if os.getenv('EVRAZ_REQUIRE_AUTH')=='1' and current not in ('hr_director','admin'):
        managers=[m for m in managers if m['id'] in ('manager',current)]
    return [{'id':'hr_director','label':'HR-директор'},
            *[{'id':m['id'],'label':m['name']+((' · '+m['direction_label']) if not m['builtin'] else ''),'active':m['active']} for m in managers if audit or m['active']],
            {'id':'admin','label':'Администратор'}]
