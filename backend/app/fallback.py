import re

from app.core.catalog import explicit_metrics, requires_text_to_sql, unavailable_metric_message
from app.settings import REPORT_END, REPORT_START
from app.sql.llm_sql import execute


SITES = ('НТМК', 'ЗСМК', 'Качканарский ГОК')
DEPARTMENTS = ('Производство', 'Ремонт', 'Логистика', 'Администрация', 'IT')
METRIC_EVENTS = {
    'hires': 'hire',
    'dismissals': 'dismissal',
    'transfers': 'transfer',
    'grade_changes': 'grade_change',
}
LABELS = {
    'headcount': 'Численность',
    'hires': 'Приём',
    'dismissals': 'Увольнения',
    'transfers': 'Переводы',
    'grade_changes': 'Изменения грейдов',
}


def _clarify(message):
    return {'clarification': message}


def fallback(question):
    unsupported = unavailable_metric_message(question)
    if unsupported:
        return _clarify(unsupported)

    normalized = question.lower().replace('ё', 'е')
    if requires_text_to_sql(question) or re.search(
        r'\b(?:сравн\w*|динамик\w*|по месяц\w*|причин\w*|удал\w*|изменить|drop|delete|update)\b',
        normalized,
    ):
        return _clarify(
            'Составной запрос нельзя безопасно выполнить без аналитической модели. '
            'Уточните один показатель, период и фильтры.'
        )

    metrics = explicit_metrics(question)
    if len(metrics) != 1 or not metrics.issubset(LABELS):
        return _clarify(
            'Не удалось однозначно определить один поддерживаемый показатель. '
            'Уточните численность, приём, увольнения, переводы или изменения грейдов.'
        )
    metric = next(iter(metrics))

    years = sorted(set(map(int, re.findall(r'\b20\d{2}\b', normalized))))
    if len(years) > 1:
        return _clarify('Резервный режим поддерживает один год. Уточните год.')
    year = years[0] if years else REPORT_END.year
    if not REPORT_START.year <= year <= REPORT_END.year:
        return _clarify(f'В резервном режиме доступны годы с {REPORT_START.year} по {REPORT_END.year}.')

    site_mentions = [site for site in SITES if site.lower() in normalized]
    department_mentions = [dept for dept in DEPARTMENTS if dept.lower() in normalized]
    if len(site_mentions) > 1 and not re.search(r'\bпо\s+(?:всем\s+)?предприяти', normalized):
        return _clarify('Укажите одно предприятие или запросите разбивку по предприятиям.')
    if len(department_mentions) > 1 and not re.search(r'\bпо\s+(?:всем\s+)?подразделени', normalized):
        return _clarify('Укажите одно подразделение или запросите разбивку по подразделениям.')

    group = None
    for pattern, dimension in (
        (r'\bпо\s+(?:всем\s+)?предприяти', 'site'),
        (r'\bпо\s+(?:всем\s+)?подразделени', 'department'),
        (r'\bпо\s+(?:всем\s+)?грейд', 'grade'),
    ):
        if re.search(pattern, normalized):
            if group is not None:
                return _clarify('Резервный режим поддерживает одну группировку за запрос.')
            group = dimension

    if (group == 'site' and site_mentions) or (group == 'department' and department_mentions):
        return _clarify('Укажите фильтр или группировку по этому измерению, но не оба одновременно.')

    end = f'{year}-11-30' if year == 2026 else f'{year}-12-31'
    if metric == 'headcount':
        source = 'workforce'
        where = f"valid_from <= '{end}' AND (valid_to IS NULL OR valid_to > '{end}')"
    else:
        source = 'hr_events'
        where = (
            f"event_type = '{METRIC_EVENTS[metric]}' "
            f"AND event_date BETWEEN '{year}-01-01' AND '{end}'"
        )

    if site_mentions and not group == 'site':
        where += f" AND site = '{site_mentions[0]}'"
    if department_mentions and not group == 'department':
        where += f" AND department = '{department_mentions[0]}'"

    sql = (
        f'SELECT {group + ", " if group else ""}COUNT(*) AS total '
        f'FROM {source} WHERE {where}'
        + (f' GROUP BY {group} ORDER BY {group}' if group else '')
        + ' LIMIT 100'
    )
    result = execute(sql)
    return {
        **result,
        'sql': sql,
        'title': f'{LABELS[metric]} · {year}',
        'format': 'chart' if group else 'text',
        'synthetic': True,
        'mode_source': 'template',
    }
