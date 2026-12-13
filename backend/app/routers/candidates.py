"""Раздел «Кандидаты»: подключение PostgreSQL или загрузка SQLite-файла.

Пользователь указывает таблицу и четыре колонки (ID, имя, текущая должность,
подходящая должность). Сервер читает только эти поля, ограничивает выборку и
возвращает пользователей, сгруппированных по подходящей должности. Пароль и
ссылка базы не логируются и не сохраняются.
"""

import logging
import sqlite3
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app import candidates as candidate_db
from app.schemas import CandidateConnection

logger = logging.getLogger('uvicorn.error')

router = APIRouter()

MAX_UPLOAD_BYTES = 50 * 1024 * 1024


@router.post('/candidates/connect')
def candidates_connect(body: CandidateConnection):
    if candidate_db.psycopg is None:
        raise HTTPException(503, 'Установите psycopg для подключения PostgreSQL')

    try:
        candidate_db.validate_postgres_url(body.database_url)
        users = candidate_db.fetch_postgres(
            body.database_url,
            candidate_db.CandidateQuery(
                schema=body.db_schema,
                table=body.table,
                id_column=body.id_column,
                name_column=body.name_column,
                position_column=body.position_column,
                fit_column=body.fit_column,
                limit=body.limit,
            ),
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    except candidate_db.psycopg.Error as exc:
        logger.warning('Candidate database connection failed: %s', type(exc).__name__)
        raise HTTPException(502, 'Не удалось подключиться к базе пользователей') from None

    return {
        'users': users,
        'groups': candidate_db.group_candidates(users),
    }


@router.post('/candidates/upload')
async def candidates_upload(
    file: UploadFile = File(...),
    table: str = Form(...),
    id_column: str = Form(...),
    name_column: str = Form(...),
    position_column: str = Form(...),
    fit_column: str = Form(...),
    limit: int = Form(default=500),
):
    if not file.filename or Path(file.filename).suffix.lower() not in {
        '.db', '.sqlite', '.sqlite3'
    }:
        raise HTTPException(422, 'Выберите SQLite-файл .db, .sqlite или .sqlite3')
    if not 1 <= limit <= 500:
        raise HTTPException(422, 'Limit must be between 1 and 500')

    temp_file = tempfile.NamedTemporaryFile(
        prefix='candidate-', suffix=Path(file.filename).suffix.lower(), delete=False
    )
    temp_path = Path(temp_file.name)
    try:
        total_size = 0
        with temp_file:
            while chunk := await file.read(1024 * 1024):
                total_size += len(chunk)
                if total_size > MAX_UPLOAD_BYTES:
                    raise HTTPException(413, 'SQLite-файл больше 50 МБ')
                temp_file.write(chunk)

        users = candidate_db.fetch_sqlite(
            temp_path,
            candidate_db.CandidateQuery(
                schema='main',
                table=table,
                id_column=id_column,
                name_column=name_column,
                position_column=position_column,
                fit_column=fit_column,
                limit=limit,
            ),
        )
    except sqlite3.Error as exc:
        logger.warning('Candidate SQLite upload failed: %s', exc)
        raise HTTPException(422, 'Не удалось прочитать SQLite-файл или указанные поля') from None
    finally:
        temp_path.unlink(missing_ok=True)

    return {
        'users': users,
        'groups': candidate_db.group_candidates(users),
    }
