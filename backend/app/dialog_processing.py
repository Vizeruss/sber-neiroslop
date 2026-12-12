"""Фоновая обработка сообщения диалога агентом.

Запрос на добавление сообщения только сохраняет его и ставит задачу в
`BackgroundTasks`. Эта функция выполняется уже после ответа клиенту: получает
ответ агента, помечает вопрос обработанным и дописывает ответ в диалог.
"""

from app.agent.diagnostics import LLMFailure, log_event
from app.agent.fallback import fallback_official
from app.agent.runtime import ask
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


def process_message(dialog_id, sort, question, profile='hr_director'):
    """Ответить на сохранённый вопрос и дописать ответ в диалог."""
    try:
        try:
            if profile == 'hr_director':
                response = ask(question, [])
            else:
                response = ask(question, [], profile=profile)
        except LLMFailure:
            if profile == 'hr_director':
                response = fallback_official(question, [])
            else:
                response = fallback_official(question, [], profile=profile)
        reply = answer_text(response)
    except Exception as exc:
        log_event(
            'message_processing',
            outcome='error',
            error_type=type(exc).__name__,
        )
        reply = PROCESSING_FAILED

    if not dialogs_repository().complete(dialog_id, sort, reply):
        log_event('message_processing', outcome='missing')
