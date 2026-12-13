import os, uuid, re, json
from urllib.parse import quote
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel,Field
from app.access import profile,scope,PolicyDenied
from app.usage import stats,assess,get_report,list_reports,db,client_latency
from app.secure_service import run,run_resolved,safe_stored_text
from app.exporting import csv_bytes,xlsx_bytes
from app.semantic.source import catalog
from app.favorite_templates import checked_source,initial_department,anchor_year,parameters,ORIGINAL
router=APIRouter()
@router.get('/profile')
def get_profile():return {'role':profile.get(),'scope':scope(),'demo':os.getenv('EVRAZ_REQUIRE_AUTH')!='1'}
@router.get('/usage')
def usage():
    if profile.get()!='hr_director':raise HTTPException(403,'Только HR-директор')
    return stats()
class Review(BaseModel):
    correct:bool
@router.post('/usage/{id}/review')
def review(id:str,body:Review):
    if profile.get()!='hr_director':raise HTTPException(403,'Только HR-директор')
    if not assess(id,body.correct):raise HTTPException(404,'Ответ не найден')
    return {'ok':True}
@router.get('/reports')
def reports():return list_reports()
@router.get('/reports/{id}/export/{fmt}')
def export(id:str,fmt:str):
    stored=get_report(id)
    if stored is None:raise HTTPException(404,'Отчёт не найден или недоступен')
    r=stored[0]
    if fmt=='xlsx':content=xlsx_bytes(r);mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    elif fmt=='csv':content=csv_bytes(r);mime='text/csv; charset=utf-8'
    else:raise HTTPException(400,'Недопустимый формат')
    return Response(content,media_type=mime,headers={'Content-Disposition':f"attachment; filename*=UTF-8''{quote('Отчёт.'+fmt)}",'Cache-Control':'no-store'})

class Favorite(BaseModel):
    title:str=Field(min_length=1,max_length=100)
    template:str=Field(min_length=1,max_length=500)
    department:str=Field(default='',max_length=150)
    period:int=Field(default=2026,ge=2022,le=2026)
class Params(BaseModel):
    department:str=Field(default='',max_length=150)
    period:int=Field(default=2026,ge=2022,le=2026)

def render(template,department,period):
    if set(re.findall(r'\{[^{}]*\}',template))!={'{department}','{period}'} or template.count('{')!=2 or template.count('}')!=2:
        raise HTTPException(422,'Шаблон должен содержать параметры {department} и {period} по одному разу')
    choices={o['ou_name'] for o in catalog()['organization'] if o['ou_lvl']==2 or (o['ou_lvl']>=3 and (scope()=='ALL' or o['ou_type']==scope()))}
    choices.update({'все предприятия','ремонте','обслуживании'} if scope()=='ALL' else {'все предприятия'})
    if department and department not in choices:raise HTTPException(422,'Выберите подразделение из справочника')
    return template.replace('{department}',department or 'все предприятия').replace('{period}',str(period))

@router.get('/favorites')
def favorites():
    with db() as c:
        rows=c.execute('SELECT id,title,template,department,period,question,spec IS NOT NULL FROM favorites WHERE role=? AND scope=? ORDER BY rowid DESC',(profile.get(),scope())).fetchall()
    return [dict(zip(('id','title','template','department','period','question','structured'),r)) for r in rows]
@router.post('/favorites',status_code=201)
def save_favorite(body:Favorite):
    render(body.template,body.department,body.period)
    ident=str(uuid.uuid4())
    with db() as c:c.execute('INSERT INTO favorites(id,role,scope,title,template,department,period) VALUES(?,?,?,?,?,?,?)',(ident,profile.get(),scope(),body.title,body.template,body.department,body.period))
    return {'id':ident,**body.model_dump()}
class FavoriteReport(BaseModel):
    report_id:str=Field(min_length=1,max_length=100)

@router.post('/favorites/from-report',status_code=201)
def save_from_report(body:FavoriteReport):
    stored=get_report(body.report_id)
    if stored is None:raise HTTPException(404,'Отчёт не найден или недоступен')
    result,question,_=stored;spec=result.get('metric_spec')
    try:checked_source(question,spec)
    except PolicyDenied as exc:raise HTTPException(422,str(exc)) from None
    title=safe_stored_text(question).strip()[:100]
    if spec.get('followup'):
        title=(result.get('title','Сохранённый отчёт')+' · '+title)[:100]
    department=initial_department(spec);period=anchor_year(spec)
    ident=str(uuid.uuid4());packed=json.dumps(spec,ensure_ascii=False,sort_keys=True)
    with db() as c:
        existing=c.execute('SELECT id FROM favorites WHERE role=? AND scope=? AND spec=? AND question=?',(profile.get(),scope(),packed,question)).fetchone()
        if existing:return {'id':existing[0],'title':title}
        c.execute('INSERT INTO favorites(id,role,scope,title,template,department,period,spec,question) VALUES(?,?,?,?,?,?,?,?,?)',(ident,profile.get(),scope(),title,'',department,period,packed,question))
    return {'id':ident,'title':title}

@router.delete('/favorites/{id}',status_code=204)
def delete_favorite(id:str):
    with db() as c:
        if not c.execute('DELETE FROM favorites WHERE id=? AND role=? AND scope=?',(id,profile.get(),scope())).rowcount:raise HTTPException(404,'Шаблон не найден')
    return Response(status_code=204)
@router.post('/favorites/{id}/run')
def execute_favorite(id:str,body:Params):
    with db() as c:row=c.execute('SELECT template,spec,question FROM favorites WHERE id=? AND role=? AND scope=?',(id,profile.get(),scope())).fetchone()
    if not row:raise HTTPException(404,'Шаблон не найден')
    if row[1]:
        spec=json.loads(row[1]);question=row[2]
        try:
            checked_source(question,spec)
            resolved=parameters(spec,body.department,body.period)
        except (PolicyDenied,ValueError) as exc:raise HTTPException(422,str(exc)) from None
        return {**run_resolved(question,resolved),'question':question}
    question=render(row[0],body.department,body.period)
    return {**run(question),'question':question}

class Timing(BaseModel):
    seconds:float=Field(gt=0,le=300)
@router.post('/usage/{id}/latency')
def timing(id:str,body:Timing):
    if not client_latency(id,body.seconds):raise HTTPException(404,'Замер недоступен')
    return {'ok':True}
