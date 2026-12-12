"""Модели запросов HTTP-контракта."""

from pydantic import BaseModel, Field


class Ask(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    history: list[str] = Field(default_factory=list, max_length=30)


class Refresh(BaseModel):
    metric_spec: dict | None = None
    sql: str = Field(min_length=1, max_length=12000)
