"""Модели запросов HTTP-контракта."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, UUID4


class Ask(BaseModel):
    question: str = Field(max_length=20000)
    dialog_id: UUID4 | None = None
    history: list[str] = Field(default_factory=list, max_length=30)


class Refresh(BaseModel):
    metric_spec: dict | None = None
    parameters: list = Field(default_factory=list, max_length=100)
    sql: str = Field(min_length=1, max_length=12000)


class DialogCreate(BaseModel):
    title: str = Field(default='Новый диалог', min_length=1, max_length=200)


class DialogMessageCreate(BaseModel):
    """Тип и текст сообщения; вложения идут отдельными файлами формы."""

    kind: Literal['user', 'agent'] = Field(default='user', alias='type')
    message: str = Field(default='', max_length=20000)

    model_config = ConfigDict(populate_by_name=True)


class CandidateConnection(BaseModel):
    database_url: str = Field(min_length=1, max_length=4096)
    db_schema: str = Field(
        default='public',
        min_length=1,
        max_length=255,
        alias='schema',
    )
    table: str = Field(min_length=1, max_length=255)
    id_column: str = Field(min_length=1, max_length=255)
    name_column: str = Field(min_length=1, max_length=255)
    position_column: str = Field(min_length=1, max_length=255)
    fit_column: str = Field(min_length=1, max_length=255)
    limit: int = Field(default=500, ge=1, le=500)

    model_config = ConfigDict(populate_by_name=True)
