"""Сводная аналитика за год по официальному синтетическому хранилищу.

Источник — `backend/data/official/hr_synthetic.sqlite`: численность из
`f_hc_month` и `v_org_path`, движение — из `f_move`. Произвольный SQL здесь не
принимается: метрика, разрез и предприятие проверяются по белым спискам.
"""

from fastapi import APIRouter, HTTPException

from app import settings
from app.secure_service import run

router = APIRouter()

DIMENSIONS = {
    'site': 'p.ent_name',
    'department': 'p.shop_name',
    'grade': 'h.grade_cd',
}

MOVEMENT_TYPES = {
    'hire': 'HIRE',
    'dismissal': 'TERM',
    'transfer': 'TRANSFER',
}


@router.get('/analytics')
def analytics(
    metric: str = 'headcount',
    year: int = settings.OFFICIAL_END.year,
    site: str = '',
    group: str | None = None,
):
    if not settings.OFFICIAL_START.year <= year <= settings.OFFICIAL_END.year:
        raise HTTPException(400, 'Unsupported year')
    if group is not None and group not in DIMENSIONS:
        raise HTTPException(400, 'Unsupported group')

    if group=='grade' and metric!='headcount':raise HTTPException(400,'Movement by grade unavailable')
    mapping={'headcount':'Численность','hire':'Приемы','dismissal':'Увольнения','transfer':'Переводы'}
    if metric not in mapping:raise HTTPException(400,'Unsupported metric')
    dimensions={'site':' по предприятиям','department':' по цехам','grade':' по грейдам'}
    # Site must be an actual enterprise, not arbitrary text.
    if site:
        from app.semantic.source import catalog
        if site not in {o['ou_name'] for o in catalog()['organization'] if o['ou_lvl']==2}:raise HTTPException(400,'Unsupported site')
    r=run(mapping[metric]+' '+site+' за '+str(year)+' год'+dimensions.get(group,''))
    if 'answer' in r:raise HTTPException(403,r['answer'])
    return {'metric':metric,'period_end':f'{year}-'+('11-30' if year==settings.OFFICIAL_END.year else '12-31'),'rows':[({group:row[0],'total':row[-1]} if group else {'total':row[-1]}) for row in r['rows']],'sql':r['sql'],'parameters':r['parameters'],'synthetic':True}
