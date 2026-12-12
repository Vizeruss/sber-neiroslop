from datetime import date
import re
from app.settings import REPORT_END, REPORT_START
DATA_START=REPORT_START
DATA_END=REPORT_END
EVENTS={'hires':'hire','dismissals':'dismissal','transfers':'transfer','grade_changes':'grade_change'}
METRIC_TERMS={
 'average_headcount':r'\b(?:среднемесячн\w+\s+численност\w*|средн\w+\s+численност\w*|average\s+headcount)\b',
 'headcount':r'\b(?:численност\w*|штат\w*|количеств\w+\s+(?:сотрудник\w*|работник\w*)|сотрудник\w*|работник\w*|headcount)\b',
 'hires':r'\b(?:при[её]м\w*|принят\w*|нанят\w*|найм\w*|hire\w*)\b',
 'dismissals':r'\b(?:увольн\w*|уволенн\w*|dismissal\w*)\b',
 'transfers':r'\b(?:перевод\w*|transfer\w*)\b',
 'grade_changes':r'\b(?:изменен\w+\s+грейд\w*|смен\w+\s+грейд\w*|grade\s+change\w*)\b',
 'net_hiring':r'\b(?:баланс\w+\s+найм\w*|net\s+hiring)\b',
 'turnover':r'\b(?:текуч\w*|коэффициент\s+увольнен\w*|turnover)\b',
}
COMPOSITE_TERMS=(
 r'\bдол\w*\b',
 r'\bпроцент\w*\s+(?:от|в\s+общ\w*)',
 r'\bразниц\w*',
 r'\bбаланс\w*',
 r'\b(?:топ|top)\s*[- ]?\s*\d*',
 r'\b(?:рейтинг\w*|ранжир\w*|ранг\w*)',
 r'\b(?:наибольш\w*|максимальн\w*)',
)
CATALOG={
 'headcount':('Численность','people','Уникальные активные сотрудники на конец периода'),
 'average_headcount':('Среднемесячная численность','people','Среднее численности на конец каждого месяца'),
 'turnover':('Текучесть','percent','Все увольнения / среднемесячная численность × 100; методика MVP'),
 'net_hiring':('Баланс найма','events','Приёмы минус увольнения'),
 **{k:(v,'events','Количество кадровых событий') for k,v in [('hires','Приёмы'),('dismissals','Увольнения'),('transfers','Переводы'),('grade_changes','Изменения грейда')]}}

UNAVAILABLE_METRICS={
 'average_age':{
  'label':'Средний возраст сотрудников',
  'required_fields':('дата рождения',),
  'reason':'В текущей базе нет дат рождения или возраста сотрудников.',
 }
}

def unavailable_metric_message(question):
    if re.search(r'\bвозраст\w*',question.lower().replace('ё','е')):
        return (
            'Не могу рассчитать средний возраст: в текущей базе нет дат рождения '
            'или возраста сотрудников. Не буду подменять этот показатель численностью.'
        )
    return None

def explicit_metrics(question):
    normalized=question.lower().replace('ё','е')
    found={metric for metric,pattern in METRIC_TERMS.items() if re.search(pattern,normalized)}
    explicit_headcount=bool(re.search(r'\b(?:численност\w*|штат\w*|headcount)\b',normalized))
    event_metrics={'hires','dismissals','transfers','grade_changes'}
    if 'average_headcount' in found and not re.search(
        r'\b(?:текущ\w*|на\s+конец|snapshot|current\s+headcount|headcount\s+as\s+of)\b',
        normalized,
    ):
        found.discard('headcount')
    if 'headcount' in found and (found & event_metrics or 'turnover' in found) and not explicit_headcount:
        found.remove('headcount')
    return found

def requires_text_to_sql(question):
    normalized=question.lower().replace('ё','е')
    if any(re.search(pattern,normalized) for pattern in COMPOSITE_TERMS):
        return True
    return len(explicit_metrics(normalized)) > 1
