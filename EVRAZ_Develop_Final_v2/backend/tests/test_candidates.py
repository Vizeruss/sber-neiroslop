import sqlite3
import tempfile
import unittest
from pathlib import Path

from app.candidates import (
    CandidateQuery,
    fetch_sqlite,
    group_candidates,
    validate_postgres_url,
)


class CandidateDatabaseTests(unittest.TestCase):
    def test_fetch_sqlite_and_group(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / 'users.db'
            connection = sqlite3.connect(database)
            try:
                connection.execute(
                    'CREATE TABLE users '
                    '(id INTEGER, name TEXT, position TEXT, fit_position TEXT)'
                )
                connection.executemany(
                    'INSERT INTO users VALUES (?, ?, ?, ?)',
                    [
                        (1, 'Анна', 'Менеджер', 'Аналитик'),
                        (2, 'Иван', 'Разработчик', 'Программист'),
                        (3, 'Олег', 'Тестировщик', 'Программист'),
                    ],
                )
                connection.commit()
            finally:
                connection.close()

            users = fetch_sqlite(
                database,
                CandidateQuery(
                    schema='main',
                    table='users',
                    id_column='id',
                    name_column='name',
                    position_column='position',
                    fit_column='fit_position',
                ),
            )

        self.assertEqual([user['name'] for user in users], ['Анна', 'Иван', 'Олег'])
        groups = group_candidates(users)
        self.assertEqual(
            [group['position'] for group in groups],
            ['Аналитик', 'Программист'],
        )
        self.assertEqual(len(groups[1]['users']), 2)

    def test_postgres_url_validation(self):
        self.assertEqual(
            validate_postgres_url('postgresql://user:password@localhost/hr'),
            'postgresql://user:password@localhost/hr',
        )
        with self.assertRaises(ValueError):
            validate_postgres_url('https://example.test/database')


if __name__ == '__main__':
    unittest.main()
