import json
import uuid
from fastapi import APIRouter, HTTPException, Response
from app.schemas import Ask
from app.db import dialogs_repository
from app.dialog_processing import answer_text
from app.secure_service import run,safe_stored_text
from app.db.sqlite import PendingDialog
router=APIRouter()

@router.post('/ask')
def ask(body: Ask, response: Response):
    response.headers["X-Request-ID"]=str(uuid.uuid4())
    repo=dialogs_repository(); history=[]; message=None
    if body.dialog_id:
        messages=repo.messages(str(body.dialog_id))
        if messages is None:raise HTTPException(404,'Диалог не найден')
        history=[m.context for m in messages if m.type=='agent' and m.context][-12:]
        try:message=repo.append(str(body.dialog_id),'user',safe_stored_text(body.question),status='pending')
        except PendingDialog as exc:raise HTTPException(409,str(exc)) from None
    output=run(body.question,history)
    if message:
        repo.complete(str(body.dialog_id),message.sort,answer_text(output),json.dumps(output,ensure_ascii=False))
    return output
