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
    return SqliteDialogsRepository(settings.DIALOGS_DB)
