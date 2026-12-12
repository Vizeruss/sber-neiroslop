from datetime import date
import re
DATA_START=date(2023,1,1)
DATA_END=date(2026,11,30)
EVENTS={'hires':'hire','dismissals':'dismissal','transfers':'transfer','grade_changes':'grade_change'}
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
