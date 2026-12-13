"""Доступ к базе: порты, реализации и выбор файла.

HTTP-слой и сценарии видят только порты (`app.db.dialogs`), а конкретную базу
и файл подбирает этот модуль — композиционный корень приложения.
"""

from app import settings
from app.db.dialogs import (
    Attachment,
    Dialog,
    DialogMessage,
    DialogsRepository,
    NewAttachment,
)
from app.db.sqlite import SqliteDialogsRepository

__all__ = [
    'Attachment',
    'Dialog',
    'DialogMessage',
    'DialogsRepository',
    'NewAttachment',
    'SqliteDialogsRepository',
    'dialogs_repository',
]


def dialogs_repository() -> DialogsRepository:
    """Репозиторий диалогов поверх SQLite-файла `settings.DIALOGS_DB`."""
    from app.access import profile, scope, POLICY_VERSION
    base = settings.DIALOGS_DB
    return SqliteDialogsRepository(base.with_name(f"{base.stem}_{POLICY_VERSION}_{profile.get()}_{scope()}{base.suffix}"))
