"""Conservative semantic coverage checks for the public analytical pipeline.

The local parser is intentionally broad. A generic employee-related word is
not enough to authorize a headcount query, and an unresolved location must
never silently expand to the whole company. This is not a universal NLU model:
unknown or ambiguous constraints should produce a clarification.
"""
import re
from app.agent.tools.intent import _normalize, _stem, _entity_tokens, SITE_ALIASES, MONTH_WORD

UNAVAILABLE = re.compile(
    r'\b(?:счасть\w*|счастлив\w*|довольн\w*|удовлетвор[её]н\w*|вовлеч[её]н\w*|лояльност\w*|'
    r'выгорани\w*|мотиваци\w*|продуктивност\w*|производительност\w*|'
    r'эффективност\w*|прибыл\w*|выручк\w*|прогноз\w*|прогнозиру\w*|'
    r'больничн\w*|отпуск\w*|прогул\w*|сверхуроч\w*|удален\w*|дистанционн\w*|'
    r'инвалидност\w*|гражданств\w*|национальност\w*|(?:детей|дети|детьми|ребен\w*)|семейн\w*|'
    r'диабет\w*|пенси\w*|стаж\w*|квалификаци\w*|преми\w*|бонус\w*)\b'
)
COUNT = re.compile(r'\b(?:сколько|численност\w*|количеств\w*|число|распределен\w*|дол\w*|штат\w*)\b')
METRIC_LABEL = re.compile(r'\b(?:коэффициент\w*|индекс\w*|рейтинг\w*|kpi|уровень|уровня|показател\w*)\b')
METRIC_CONTEXT = re.compile(r'\b(?:текуч\w*|образован\w*|численност\w*|оклад\w*|зарплат\w*|fte|фте|увольн\w*|прием\w*|ваканси\w*|грейд\w*)\b')
# Location phrases are checked on the actual parse, never on a model-rewritten
# question alone. A leading unknown word is not a valid organization name.
ORG_GENERIC = re.compile(r'^(?:компани\w*|евраз\w*|предприяти\w*|подразделени\w*|цех\w*|участ\w*|отдел\w*|управлен\w*|дирекц\w*|дивизион\w*|шахт\w*|фабрик\w*|комбинат\w*|организаци\w*)$')
UNIT_GENERIC = re.compile(r'^(?:подразделени\w*|цех\w*|участ\w*|отдел\w*|управлен\w*|дирекц\w*|шахт\w*|фабрик\w*)$')
GENERAL = re.compile(r'^(?:компани\w*|евраз\w*|организаци\w*|ремонт\w*|обслуживан\w*|(?:все|всех|всей|всем|всю|всего)|наш\w*|текущ\w*|прошл\w*|следующ\w*|данн\w*|этом|том|этих|них|начал\w*|конец|конц\w*|середин\w*|момент\w*|дат\w*|период\w*|год\w*|месяц\w*|квартал\w*|полугоди\w*|перв\w*|втор\w*|треть\w*|четверт\w*|разрез\w*|вид\w*|таблиц\w*|график\w*|процент\w*|рубл\w*|ставк\w*|человек\w*|работ\w*|штат\w*|'+MONTH_WORD+r')$')


def issue(question, intent):
    q = _normalize(question)
    if (UNAVAILABLE.search(q) or (METRIC_LABEL.search(q) and not METRIC_CONTEXT.search(q))
        or re.search(r'\bпо\s+(?:должност\w*|професси\w*|город\w*|регион\w*|недел\w*|дням|типам\s+занятости|трудовым\s+договорам)\b',q)):
        return ('В доступном хранилище нет такого кадрового показателя. Уточните показатель из каталога: численность, движение, текучесть, оклады, грейды или вакансии.', 'unsupported_metric')
    metrics = set(intent.get('metrics') or [])
    if metrics == {'headcount'} and not intent.get('followup') and not COUNT.search(q):
        return ('Уточните, какой кадровый показатель нужно рассчитать.', 'unsupported_metric')
    # Check every locative scope, including a second unknown location next to a
    # recognized enterprise. Ignore periods, formats and ordinary HR idioms.
    entity_tokens = set()
    for e in intent.get('entities', []):
        entity_tokens.update(_entity_tokens(e['name']))
    alias_tokens = {w for a in SITE_ALIASES for w in a.split()}
    locative = r'\b(?:в|во|на|из|у)\s+([а-яa-z0-9]+)' if metrics == {'headcount'} else r'\b(?:в|во|на|из)\s+([а-яa-z0-9]+)'
    # Strip only known HR measurement idioms, not arbitrary prepositional text.
    location_text = re.sub(r"\bв\s+пересчет\w*\s+на\s+полн\w*\s+занятост\w*\b", " ", q) if "fte" in metrics else q
    for m in re.finditer(locative, location_text):
        word = m.group(1)
        if word in ('нас','вас') or word.isdigit() or GENERAL.fullmatch(word) or _stem(word) in entity_tokens or word in alias_tokens:
            continue
        if ORG_GENERIC.fullmatch(word):
            if UNIT_GENERIC.fullmatch(word) and (intent.get('organizational_type') or any(e['level']>=3 for e in intent.get('entities', []))):
                continue
            if not UNIT_GENERIC.fullmatch(word) and intent.get('entities'):
                continue
            # Generic, unqualified company-wide requests are legal.
            if word in ('предприятиях','подразделениях') and re.search(r'\b(?:все\w*|всех|по всем)\b', q):
                continue
        # Source questions such as "из каких источников" are not locations.
        if m.group(0).startswith('из ') and word in ('каких','какого','какой','них','числа','общей'):
            continue
        # Non-organization uses of "на" common in the official metrics.
        if m.group(0).startswith('на ') and word in ('повышение','увольнение','пенсию','душу','одного','одну','сколько'):
            continue
        # Only treat this as scope if the parser has found an analytical metric.
        if metrics:
            return ('Не удалось определить указанное место или подразделение в справочнике. Уточните название предприятия или подразделения.', 'unknown_entity')
    return None


def equivalent_headcount(question, intent):
    """Only a narrow, auditable set of equivalent phrases share a plan cache."""
    if intent.get('followup') or set(intent.get('metrics', [])) != {'headcount'} or intent.get('groups') or intent.get('comparison'):
        return False
    q = _normalize(question)
    return bool(re.fullmatch(
        r'(?:сколько\s+(?:людей|человек|сотрудников|работников|персонала)\s+(?:(?:сейчас|всего)\s+)?(?:(?:работает|занято)\s+)?(?:(?:сейчас|всего)\s+)?|численность\s+(?:сотрудников|работников|персонала)\s+)'
        r'в\s+(?:ремонте|обслуживании|компании|евразе|все предприятия)(?:\s+за\s+20\d{2}\s+год(?:у)?)?', q))
