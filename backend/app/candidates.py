"""База кандидатов: чтение из PostgreSQL или загруженного SQLite-файла.

Пользователь подключает внешнюю базу `postgresql://...` либо загружает
SQLite-файл и указывает таблицу и четыре колонки (ID, имя, текущая должность,
подходящая должность). Возвращаются только эти поля; пароль и ссылка базы нигде
не сохраняются.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

try:
    import psycopg
    from psycopg import sql
except ImportError:  # PostgreSQL необязателен: SQLite-загрузка работает без драйвера
    psycopg = None
    sql = None


@dataclass(frozen=True)
class CandidateQuery:
    schema: str
    table: str
    id_column: str
    name_column: str
    position_column: str
    fit_column: str
    limit: int = 500


def _postgres_query(candidate_query: CandidateQuery) -> tuple[sql.Composed, tuple[Any, ...]]:
    columns = [
        (candidate_query.id_column, 'id'),
        (candidate_query.name_column, 'name'),
        (candidate_query.position_column, 'position'),
        (candidate_query.fit_column, 'fit_position'),
    ]
    select = sql.SQL(', ').join(
        sql.SQL('{} AS {}').format(sql.Identifier(source), sql.Identifier(alias))
        for source, alias in columns
    )
    statement = sql.SQL(
        'SELECT {} FROM {} ORDER BY {} LIMIT %s'
    ).format(
        select,
        sql.Identifier(candidate_query.schema, candidate_query.table),
        sql.Identifier(candidate_query.name_column),
    )
    return statement, (candidate_query.limit,)


def _sqlite_query(query: CandidateQuery) -> tuple[str, tuple[Any, ...]]:
    def identifier(value: str) -> str:
        return '"' + value.replace('"', '""') + '"'

    columns = [
        (query.id_column, 'id'),
        (query.name_column, 'name'),
        (query.position_column, 'position'),
        (query.fit_column, 'fit_position'),
    ]
    select = ', '.join(
        f'{identifier(source)} AS {identifier(alias)}'
        for source, alias in columns
    )
    statement = (
        f'SELECT {select} FROM {identifier(query.table)} '
        f'ORDER BY {identifier(query.name_column)} LIMIT ?'
    )
    return statement, (query.limit,)


def _rows_to_candidates(rows: list[tuple[Any, ...]]) -> list[dict[str, Any]]:
    return [
        {
            'id': row[0],
            'name': row[1],
            'position': row[2],
            'fit_position': row[3],
        }
        for row in rows
    ]


def validate_postgres_url(database_url: str) -> str:
    parsed = urlparse(database_url)
    if parsed.scheme not in {'postgres', 'postgresql'} or not parsed.hostname:
        raise ValueError('Use a PostgreSQL URL such as postgresql://user:password@host/database')
    return database_url


def fetch_postgres(database_url: str, query: CandidateQuery) -> list[dict[str, Any]]:
    if psycopg is None:
        raise ValueError('PostgreSQL driver is not installed')
    validate_postgres_url(database_url)
    statement, params = _postgres_query(query)
    with psycopg.connect(database_url, connect_timeout=5) as db:
        with db.cursor() as cursor:
            cursor.execute(statement, params)
            rows = cursor.fetchall()

    return _rows_to_candidates(rows)


def fetch_sqlite(database_file: Path, query: CandidateQuery) -> list[dict[str, Any]]:
    statement, params = _sqlite_query(query)
    db = sqlite3.connect(database_file)
    try:
        rows = db.execute(statement, params).fetchall()
    finally:
        db.close()

    return _rows_to_candidates(rows)


def group_candidates(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for candidate in candidates:
        position = str(candidate.get('fit_position') or candidate.get('position') or 'Не указано')
        grouped.setdefault(position, []).append(candidate)

    return [
        {'position': position, 'users': users}
        for position, users in sorted(grouped.items(), key=lambda item: item[0].casefold())
    ]
