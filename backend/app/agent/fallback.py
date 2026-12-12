import re

from app.agent.tools.verified import NAMES
from app.semantic.access import (
    access_denied,
    access_denial_answer,
    profile_scope,
)
from app.semantic.executor import result


def fallback_official(question, history, *, profile="hr_director"):
    access_scope = profile_scope(profile)
    if access_denied(question, None, access_scope):
        return {'answer': access_denial_answer(), 'mode_source': 'fallback'}
    q=question.strip()
    # Deliberately narrow grammar; never approximate compound questions or follow-ups.
    m=re.fullmatch(r'(?:сколько сотрудников(?: работает)?|численность(?: сотрудников)?)(?:\s+(?:в\s+)?('+ '|'.join(NAMES)+r'))?(?:\s+за\s+(20\d\d)\s+год)?[?.! ]*',q,re.I)
    if not m or history:
        return {'answer':'GigaChat временно недоступен. Повторите запрос позже.', 'mode_source':'fallback'}
    site, year=m.groups(); year=int(year or 2026)
    if not 2022<=year<=2026:
        return {'answer':'Доступны данные за 2022–2026 годы.', 'mode_source':'fallback'}
    end=f'{year}-'+('11-30' if year==2026 else '12-31')
    sql='SELECT SUM(h.hc) AS "Численность" FROM f_hc_month h JOIN v_org_path p ON p.ou_id=h.ou_id WHERE h.rep_dt=?'
    params=[end]
    if site: sql+=' AND p.ent_name=?'; params.append(NAMES[site.upper()])
    return {
        **result(
            sql,
            'text',
            'Численность · '+end,
            params,
            access_scope=access_scope,
        ),
        'mode_source': 'fallback',
    }
