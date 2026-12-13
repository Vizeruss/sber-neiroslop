"""Диалоги: сущности и порт хранилища.

Слой чистой архитектуры: HTTP-слой и сценарии зависят только от этих
определений, а конкретную базу подключает `app.db` (композиционный корень).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class Dialog:
    """Паспорт диалога без сообщений."""

    id: str
    title: str
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class Attachment:
    """Вложение сообщения в том виде, в каком его видит клиент."""

    id: str
    name: str
    mime: str


@dataclass(frozen=True)
class NewAttachment:
    """Файл, который нужно сохранить вместе с сообщением."""

    name: str
    mime: str
    data: bytes


@dataclass(frozen=True)
class DialogMessage:
    """Сообщение диалога: вопрос пользователя или ответ агента.

    `status` — `pending`, пока вопрос ждёт обработки агентом, и `processed`,
    когда ответ уже дописан (или обработка не требовалась).
    """

    sort: int
    type: str
    message: str
    attachments: tuple[Attachment, ...] = ()
    status: str = 'processed'
    context: str | None = None


class DialogsRepository(ABC):
    """Порт хранилища диалогов.

    Реализацию даёт инфраструктурный слой (`app.db.sqlite`); возвращаемые
    `None` означают, что диалога нет.
    """

    @abstractmethod
    def list(self) -> list[Dialog]:
        """Все диалоги по убыванию `updated_at`."""

    @abstractmethod
    def search(self, query: str) -> list[dict]:
        """Найти диалоги по названию или тексту вопроса текущего профиля."""

    @abstractmethod
    def create(self, title: str) -> Dialog:
        """Создать пустой диалог с серверным идентификатором."""

    @abstractmethod
    def messages(self, dialog_id: str) -> list[DialogMessage] | None:
        """Сообщения диалога по возрастанию `sort`."""

    @abstractmethod
    def append(
        self,
        dialog_id: str,
        kind: str,
        message: str,
        attachments: tuple[NewAttachment, ...] = (),
        status: str = 'processed',
    ) -> DialogMessage | None:
        """Дописать сообщение и его вложения в конец диалога."""

    @abstractmethod
    def complete(self, dialog_id: str, sort: int, message: str, context: str | None = None) -> bool:
        """Отметить вопрос обработанным и дописать ответ агента.

        Возвращает `False`, если диалог или необработанное сообщение не найдены.
        """

    @abstractmethod
    def delete(self, dialog_id: str) -> bool:
        """Удалить диалог вместе с сообщениями."""
