"""Повторный запуск запроса: по metric_spec или по свободному SQL."""

import logging

from fastapi import APIRouter, HTTPException

from app.schemas import Refresh
from app.settings import DB_PATH
from app.sql.llm_sql import UnsafeQuery, execute

logger = logging.getLogger('uvicorn.error')

router = APIRouter()


@router.post('/refresh')
def refresh(body: Refresh):
    try:
        if body.metric_spec and isinstance(body.metric_spec.get('period'), dict):
            from app.core.service import decode, run

            return run(DB_PATH, decode(body.metric_spec))
        return {
            **execute(body.sql),
            'synthetic': True,
        }

    except (UnsafeQuery, ValueError) as exc:
        logger.warning('SQL rejected: %s', type(exc).__name__)
        raise HTTPException(422, 'SQL rejected')
