"""Версия API `/prod`: диалоги и их сообщения.

HTTP-слой работает только с портом `DialogsRepository`; SQLite-адаптер и путь
к файлу подключает `app.db`, поэтому диалоги сохраняются между запусками
приложения. Формат ответов зафиксирован в `docs/openapi.yaml` (тег `prod`).
"""

from dataclasses import asdict
from pathlib import Path
from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
)
from fastapi.exceptions import RequestValidationError
from pydantic import UUID4

from app import settings
from app.db import (
    Dialog,
    DialogMessage,
    DialogsRepository,
    NewAttachment,
    dialogs_repository,
)
from app.dialog_processing import process_message
from app.secure_service import safe_stored_text
from app.db.sqlite import PendingDialog
from app.schemas import DialogCreate, DialogMessageCreate

router = APIRouter(prefix='/prod')


async def _read_attachments(uploads: list[UploadFile]) -> tuple[NewAttachment, ...]:
    """Прочитать файлы запроса, не превышая лимиты размера."""
    attachments, total = [], 0
    for upload in uploads:
        data = await upload.read(settings.MAX_ATTACHMENT_BYTES + 1)
        if len(data) > settings.MAX_ATTACHMENT_BYTES:
            raise HTTPException(413, 'Вложение больше 5 МБ')
        total += len(data)
        if total > settings.MAX_ATTACHMENTS_BYTES:
            raise HTTPException(413, 'Суммарный размер вложений больше 20 МБ')
        attachments.append(
            NewAttachment(
                name=Path(upload.filename or 'вложение').name,
                mime=upload.content_type or 'application/octet-stream',
                data=data,
            )
        )
    return tuple(attachments)


def _dialog(dialog: Dialog) -> dict:
    return asdict(dialog)


def _message(message: DialogMessage) -> dict:
    value = asdict(message)
    import json
    context = value.pop("context", None)
    if context:
        value["result"] = json.loads(context)
    return value


@router.get('/dialogs')
def list_dialogs(repository: DialogsRepository = Depends(dialogs_repository)):
    return [_dialog(dialog) for dialog in repository.list()]


@router.get('/dialogs/search')
def search_dialogs(
    q: Annotated[str, Query(max_length=200)] = '',
    repository: DialogsRepository = Depends(dialogs_repository),
):
    return repository.search(q)


@router.post('/dialogs', status_code=201)
def create_dialog(
    body: DialogCreate,
    repository: DialogsRepository = Depends(dialogs_repository),
):
    return _dialog(repository.create(safe_stored_text(body.title)))


@router.get('/dialog/{dialog_id}')
def dialog_messages(
    dialog_id: UUID4,
    repository: DialogsRepository = Depends(dialogs_repository),
):
    messages = repository.messages(str(dialog_id))
    if messages is None:
        raise HTTPException(404, 'Диалог не найден')
    return [_message(message) for message in messages]


@router.post('/dialog/{dialog_id}/messages', status_code=201)
async def append_message_http(
    dialog_id: UUID4,
    background: BackgroundTasks,
    kind: Annotated[str, Form(alias='type')] = 'user',
    message: Annotated[str, Form(max_length=20000)] = '',
    attachments: Annotated[list[UploadFile], File()] = [],
    repository: DialogsRepository = Depends(dialogs_repository),
):
    if kind != 'user':
        raise HTTPException(422, 'Invalid message type')
    return await append_message(dialog_id, background, DialogMessageCreate(type=kind, message=message), attachments, repository)


async def append_message(
    dialog_id: UUID4,
    background: BackgroundTasks,
    body: Annotated[DialogMessageCreate, Form()],
    attachments: Annotated[list[UploadFile], File()] = [],
    repository: DialogsRepository = Depends(dialogs_repository),
):
    if body.kind != 'user' or attachments:
        raise HTTPException(422, 'Принимаются только текстовые кадровые вопросы')
    if len(attachments) > settings.MAX_ATTACHMENTS:
        raise HTTPException(413, 'Вложений больше 10')
    if not body.message.strip() and not attachments:
        # Конверт ошибки — как у штатной валидации формы (`ValidationError`).
        raise RequestValidationError([
            {
                'type': 'value_error',
                'loc': ('body', 'message'),
                'msg': 'Нужен текст сообщения или хотя бы одно вложение',
                'input': body.message,
            }
        ])
    files = await _read_attachments(attachments)
    queued = body.kind == 'user' and bool(body.message.strip())
    try:
        message = repository.append(str(dialog_id),body.kind,safe_stored_text(body.message),files,status='pending' if queued else 'processed')
    except PendingDialog as exc:
        raise HTTPException(409,str(exc)) from None
    if message is None:
        raise HTTPException(404, 'Диалог не найден')
    if queued:
        # Ответ уходит клиенту сразу; GigaChat обрабатывает вопрос в фоне и сам
        # дописывает сообщение агента.
        background.add_task(
            process_message,
            str(dialog_id),
            message.sort,
            body.message,
        )
    return _message(message)


@router.delete('/dialog/{dialog_id}', status_code=204)
def delete_dialog(
    dialog_id: UUID4,
    repository: DialogsRepository = Depends(dialogs_repository),
):
    if not repository.delete(str(dialog_id)):
        raise HTTPException(404, 'Диалог не найден')
    return Response(status_code=204)
