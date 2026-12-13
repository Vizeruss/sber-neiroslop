"""Server-selected demo scopes. Header selects a DEMO profile, not authentication."""
import os
from contextvars import ContextVar
from fastapi import HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware

profile = ContextVar('profile', default='hr_director')
POLICY_VERSION = 'evraz-k5-v4'
ROLES = ('hr_director', 'manager', 'admin')
TYPES = {'REPAIR','SERV','PROD','LOG','ADM','CORP'}

def scope():
    if profile.get() in ('hr_director', 'admin'): return 'ALL'
    value = os.getenv('MANAGER_DIRECTION', 'REPAIR').upper()
    if value not in TYPES: raise ValueError('Invalid MANAGER_DIRECTION')
    return value

class AccessMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        from starlette.responses import JSONResponse
        role = request.headers.get('X-Evraz-Profile', 'hr_director')
        if role not in ROLES:
            return JSONResponse({'detail':'Неизвестный профиль'}, status_code=403)
        # Optional deployment credentials; when unset this is explicitly demo mode.
        import hmac
        secret = os.getenv('EVRAZ_'+role.upper()+'_TOKEN')
        if os.getenv('EVRAZ_REQUIRE_AUTH') == '1' and request.url.path not in ('/','/fallback','/health') and not request.url.path.startswith(('/assets/','/fallback-assets/')) and (not secret or not hmac.compare_digest(request.headers.get('Authorization',''), 'Bearer '+secret)):
            return JSONResponse({'detail':'Доступ запрещён'}, status_code=401)
        token = profile.set(role)
        try:
            response=await call_next(request)
            if request.url.path not in ('/','/fallback') and not request.url.path.startswith(('/assets/','/fallback-assets/')):response.headers['Cache-Control']='no-store'
            return response
        finally: profile.reset(token)

class PolicyDenied(ValueError): pass

def check_intent(intent):
    allowed = scope()
    if allowed == 'ALL': return
    requested = intent.get('organizational_type')
    if requested and requested != allowed:
        raise PolicyDenied('Нет доступа к этому направлению. Доступны только данные вашего направления.')
    from app.semantic.source import connect
    for entity in intent.get('entities', []):
        if entity['level'] >= 3:
            with connect() as db:
                match = db.execute('SELECT 1 FROM v_org_path WHERE ou_name=? AND ou_type=? LIMIT 1', (entity['name'], allowed)).fetchone()
            if not match: raise PolicyDenied('Нет доступа к этому подразделению.')
    if 'new_units' in intent.get('metrics', []):
        raise PolicyDenied('Этот отчёт недоступен для руководителя направления.')
