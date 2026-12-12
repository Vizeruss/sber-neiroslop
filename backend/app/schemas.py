"""Модели запросов HTTP-контракта."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Profile = Literal[
    'hr_director',
    'repair_manager',
    'maintenance_manager',
]


class Ask(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    history: list[str] = Field(default_factory=list, max_length=30)
    profile: Profile = 'hr_director'


class Refresh(BaseModel):
    metric_spec: dict | None = None
    parameters: list = Field(default_factory=list, max_length=100)
    sql: str = Field(min_length=1, max_length=12000)
    profile: Profile = 'hr_director'


class DialogCreate(BaseModel):
    title: str = Field(default='Новый диалог', min_length=1, max_length=200)
    profile: Profile = 'hr_director'


class DialogMessageCreate(BaseModel):
    """Тип и текст сообщения; вложения идут отдельными файлами формы."""

    kind: Literal['user', 'agent'] = Field(default='user', alias='type')
    message: str = Field(default='', max_length=20000)
    profile: Profile = 'hr_director'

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
