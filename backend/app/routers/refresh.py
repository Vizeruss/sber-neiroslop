from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.secure_service import run,run_resolved
from app.usage import get_report
router=APIRouter()
class Refresh(BaseModel):
    question: str | None=None
    report_id: str | None=None
@router.post('/refresh')
def refresh(body:Refresh):
    if body.report_id:
        stored=get_report(body.report_id)
        if stored is None:raise HTTPException(404,'Отчёт не найден или недоступен')
        if stored[0].get('resolved_template'):
            return run_resolved(stored[1],stored[0]['metric_spec'])
        return run(stored[1],stored[2])
    if not body.question:raise HTTPException(422,'Повтор возможен только по исходному вопросу, не по SQL.')
    return run(body.question)
