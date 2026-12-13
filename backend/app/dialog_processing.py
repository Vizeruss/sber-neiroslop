"""Фоновая обработка сообщения диалога агентом.

Запрос на добавление сообщения только сохраняет его и ставит задачу в
`BackgroundTasks`. Эта функция выполняется уже после ответа клиенту: получает
ответ агента, помечает вопрос обработанным и дописывает ответ в диалог.
"""

import json

from app.agent.diagnostics import LLMFailure, log_event
from app.agent.fallback import fallback_official
from app.secure_service import run as ask
from app.db import dialogs_repository

# Ограничение поля `message` в `DialogMessageCreate`.
MAX_REPLY_LENGTH = 20000
PROCESSING_FAILED = (
    'Не удалось обработать сообщение. Повторите вопрос позже.'
)


def answer_text(response):
    """Текст ответа агента для хранения в диалоге.

    Повторяет клиентское представление: короткий ответ — как есть, отчёт —
    заголовком, сводкой и строками таблицы, без интерактивной карточки.
    """
    direct = response.get('answer') or response.get('clarification')
    if direct:
        return str(direct)[:MAX_REPLY_LENGTH]
    columns = response.get('columns') or []
    rows = response.get('rows') or []
    lines = [str(response.get('title') or 'Результат')]
    if response.get('text_summary'):
        lines += ['', str(response['text_summary'])]
    if rows:
        lines += ['', ' · '.join(str(column) for column in columns)]
        lines += [
            ' · '.join('' if value is None else str(value) for value in row)
            for row in rows[:20]
        ]
        if len(rows) > 20:
            lines.append(f'… ещё {len(rows) - 20} строк')
    else:
        lines += ['', 'Нет данных.']
    return '\n'.join(lines)[:MAX_REPLY_LENGTH]


def process_message(dialog_id, sort, question):
    """Ответить на сохранённый вопрос и дописать ответ в диалог."""
    repository = dialogs_repository()
    context = None
    try:
        messages = repository.messages(dialog_id) or []
        history = [m.context for m in messages if m.sort < sort and m.type == "agent" and m.context][-12:]
        try:
            response = ask(question, history)
        except LLMFailure:
            response = {"answer": PROCESSING_FAILED}
        reply = answer_text(response)
        context = json.dumps(response, ensure_ascii=False)
    except Exception as exc:
        log_event(
            'message_processing',
            outcome='error',
            error_type=type(exc).__name__,
        )
        reply = PROCESSING_FAILED

    if not repository.complete(dialog_id, sort, reply, context):
        log_event('message_processing', outcome='missing')
