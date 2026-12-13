"""SQLite-адаптер репозитория диалогов.

Адаптер не знает о настройках: путь к файлу передаётся снаружи, поэтому его
можно направить на любой файл (тесты — во временный каталог). Соединение
открывается на запрос, схема создаётся при первом обращении.
"""

import sqlite3
import uuid
import unicodedata
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone

from app.db.dialogs import (
    Attachment,
    Dialog,
    DialogMessage,
    DialogsRepository,
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS dialogs (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    dialog_id TEXT NOT NULL REFERENCES dialogs (id) ON DELETE CASCADE,
    sort INTEGER NOT NULL,
    type TEXT NOT NULL CHECK (type IN ('user', 'agent')),
    message TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'processed'
        CHECK (status IN ('pending', 'processed')),
    context TEXT,
    PRIMARY KEY (dialog_id, sort)
);

CREATE TABLE IF NOT EXISTS attachments (
    id TEXT PRIMARY KEY,
    dialog_id TEXT NOT NULL REFERENCES dialogs (id) ON DELETE CASCADE,
    sort INTEGER NOT NULL,
    name TEXT NOT NULL,
    mime TEXT NOT NULL,
    data BLOB NOT NULL
);

CREATE INDEX IF NOT EXISTS attachments_message
    ON attachments (dialog_id, sort);
"""


def _now():
    """Время в UTC — строки сортируются так же, как моменты времени."""
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def _normalize_search(text):
    return ' '.join(unicodedata.normalize('NFC', text or '').casefold().replace('ё', 'е').split())


def _search_snippet(text, terms, width=140):
    # Collapse whitespace only for presentation; do not modify stored messages.
    text = ' '.join(text.split())
    if len(text) <= width:
        return text
    normalized = _normalize_search(text)
    positions = [normalized.find(term) for term in terms if term in normalized]
    start = max(0, min(positions, default=0) - 25)
    return ('…' if start else '') + text[start:start + width] + ('…' if start + width < len(text) else '')


class PendingDialog(ValueError): pass

class SqliteDialogsRepository(DialogsRepository):
    """Хранит диалоги в SQLite-файле."""

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def _connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute('PRAGMA foreign_keys = ON')
            connection.executescript(SCHEMA)
            # Старые файлы dialogs.db не знают о статусе: колонка добавляется
            # на месте, история диалогов при этом сохраняется.
            columns = {
                row['name']
                for row in connection.execute('PRAGMA table_info(messages)')
            }
            if 'status' not in columns:
                connection.execute(
                    "ALTER TABLE messages ADD COLUMN status TEXT NOT NULL "
                    "DEFAULT 'processed' "
                    "CHECK (status IN ('pending', 'processed'))"
                )
            if 'context' not in columns:
                connection.execute("ALTER TABLE messages ADD COLUMN context TEXT")
            yield connection
            connection.commit()
        finally:
            connection.close()

    @staticmethod
    def _exists(db, dialog_id):
        return db.execute(
            'SELECT 1 FROM dialogs WHERE id = ?', (dialog_id,)
        ).fetchone() is not None

    def list(self):
        with self._connect() as db:
            rows = db.execute(
                'SELECT id, title, created_at, updated_at FROM dialogs '
                'ORDER BY updated_at DESC, rowid DESC'
            ).fetchall()
        return [Dialog(**dict(row)) for row in rows]

    def search(self, query):
        terms = _normalize_search(query).split()
        if not terms:
            return []

        def matches(value):
            normalized = _normalize_search(value)
            return int(all(term in normalized for term in terms))

        with self._connect() as db:
            db.create_function('history_matches', 1, matches, deterministic=True)
            # Search only titles and questions, never SQL, context JSON or attachments.
            # Use the same profile-scoped file as the ordinary dialog list.
            rows = db.execute("""
                SELECT d.id, history_matches(d.title) AS title_match,
                       (SELECT m.message FROM messages m
                        WHERE m.dialog_id = d.id AND m.type = 'user'
                        AND history_matches(m.message)
                        ORDER BY m.sort DESC LIMIT 1) AS matched_question
                FROM dialogs d
                WHERE history_matches(d.title) OR EXISTS (
                    SELECT 1 FROM messages m WHERE m.dialog_id = d.id
                    AND m.type = 'user' AND history_matches(m.message)
                )
                ORDER BY d.updated_at DESC, d.rowid DESC
            """).fetchall()
        return [
            {'id': row['id'], 'snippet': _search_snippet(row['matched_question'], terms)
             if row['matched_question'] and not row['title_match'] else ''}
            for row in rows
        ]

    def create(self, title):
        stamp = _now()
        dialog = Dialog(
            id=str(uuid.uuid4()),
            title=title,
            created_at=stamp,
            updated_at=stamp,
        )
        with self._connect() as db:
            db.execute(
                'INSERT INTO dialogs (id, title, created_at, updated_at) '
                'VALUES (?, ?, ?, ?)',
                (dialog.id, dialog.title, dialog.created_at, dialog.updated_at),
            )
        return dialog

    def messages(self, dialog_id):
        with self._connect() as db:
            if not self._exists(db, dialog_id):
                return None
            rows = db.execute(
                'SELECT sort, type, message, status, context FROM messages '
                'WHERE dialog_id = ? ORDER BY sort',
                (dialog_id,),
            ).fetchall()
            stored = db.execute(
                'SELECT id, sort, name, mime FROM attachments '
                'WHERE dialog_id = ? ORDER BY sort, rowid',
                (dialog_id,),
            ).fetchall()
        by_sort = {}
        for row in stored:
            by_sort.setdefault(row['sort'], []).append(
                Attachment(id=row['id'], name=row['name'], mime=row['mime'])
            )
        return [
            DialogMessage(
                sort=row['sort'],
                type=row['type'],
                message=row['message'],
                attachments=tuple(by_sort.get(row['sort'], ())),
                status=row['status'],
                context=row['context'],
            )
            for row in rows
        ]

    def append(self, dialog_id, kind, message, attachments=(), status='processed'):
        with self._connect() as db:
            db.execute('BEGIN IMMEDIATE')
            if status=='pending' and db.execute("SELECT 1 FROM messages WHERE dialog_id=? AND status='pending' LIMIT 1",(dialog_id,)).fetchone():
                raise PendingDialog('Дождитесь завершения предыдущего вопроса')
            if not self._exists(db, dialog_id):
                return None
            sort = db.execute(
                'SELECT COALESCE(MAX(sort), 0) + 1 FROM messages '
                'WHERE dialog_id = ?',
                (dialog_id,),
            ).fetchone()[0]
            db.execute(
                'INSERT INTO messages (dialog_id, sort, type, message, status) '
                'VALUES (?, ?, ?, ?, ?)',
                (dialog_id, sort, kind, message, status),
            )
            saved = []
            for attachment in attachments:
                attachment_id = str(uuid.uuid4())
                db.execute(
                    'INSERT INTO attachments '
                    '(id, dialog_id, sort, name, mime, data) '
                    'VALUES (?, ?, ?, ?, ?, ?)',
                    (
                        attachment_id,
                        dialog_id,
                        sort,
                        attachment.name,
                        attachment.mime,
                        attachment.data,
                    ),
                )
                saved.append(
                    Attachment(
                        id=attachment_id,
                        name=attachment.name,
                        mime=attachment.mime,
                    )
                )
            db.execute(
                'UPDATE dialogs SET updated_at = ? WHERE id = ?',
                (_now(), dialog_id),
            )
        return DialogMessage(
            sort=sort,
            type=kind,
            message=message,
            attachments=tuple(saved),
            status=status,
        )

    def complete(self, dialog_id, sort, message, context=None):
        with self._connect() as db:
            updated = db.execute(
                "UPDATE messages SET status = 'processed' "
                "WHERE dialog_id = ? AND sort = ? AND type = 'user' "
                "AND status = 'pending'",
                (dialog_id, sort),
            ).rowcount
            if not updated:
                return False
            next_sort = db.execute(
                'SELECT COALESCE(MAX(sort), 0) + 1 FROM messages '
                'WHERE dialog_id = ?',
                (dialog_id,),
            ).fetchone()[0]
            db.execute(
                "INSERT INTO messages (dialog_id, sort, type, message, status, context) "
                "VALUES (?, ?, 'agent', ?, 'processed', ?)",
                (dialog_id, next_sort, message, context),
            )
            db.execute(
                'UPDATE dialogs SET updated_at = ? WHERE id = ?',
                (_now(), dialog_id),
            )
        return True

    def delete(self, dialog_id):
        with self._connect() as db:
            deleted = db.execute(
                'DELETE FROM dialogs WHERE id = ?', (dialog_id,)
            ).rowcount
        return bool(deleted)
