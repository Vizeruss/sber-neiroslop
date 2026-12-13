"""Справочники, доступные без обращения к базе.

Источник истины — БД (`app.core.service.domains`), но промпту Text-to-SQL и
резервному режиму значения нужны до запроса. Здесь они заданы один раз и
совпадают с наполнением `backend/data/build.py`; расхождение ловит
`backend/tests/test_reference.py`.
"""

SITES = ('НТМК', 'ЗСМК', 'Качканарский ГОК')

DEPARTMENTS = ('Производство', 'Ремонт', 'Логистика', 'Администрация', 'IT')

GRADES = tuple(range(1, 13))


def as_bullets(values):
    return '\n'.join(f'- {value}' for value in values)
