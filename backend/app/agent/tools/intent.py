"""Resolve user language into explicit, auditable HR analytics constraints."""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass
from datetime import date, timedelta
from functools import lru_cache

from app.semantic.source import catalog, connect

SITE_ALIASES = {
    "тмк": "Тагильский металлургический комбинат",
    "нтмк": "Тагильский металлургический комбинат",
    "смк": "Сибирский металлургический комбинат",
    "сук": "Сибирская угольная компания",
    "угок": "Уральский горно-обогатительный комбинат",
    "уральский гок": "Уральский горно-обогатительный комбинат",
    "уральского гока": "Уральский горно-обогатительный комбинат",
    "уральском гоке": "Уральский горно-обогатительный комбинат",
    "урк": "Уральская ремонтная компания",
    "ук": "Управляющая компания",
    "корпцентр": "Управляющая компания",
}

MONTHS = {
    "январ": 1, "феврал": 2, "март": 3, "апрел": 4, "ма": 5,
    "июн": 6, "июл": 7, "август": 8, "сентябр": 9, "октябр": 10,
    "ноябр": 11, "декабр": 12,
}

RUSSIAN_ENDINGS = (
    "иями", "ями", "ами", "ого", "его", "ему", "ому", "ими",
    "ыми", "ией", "иям", "иях", "иях", "иями", "ого", "его", "ую",
    "ениями", "ению", "ения", "ении", "ение",
    "юю", "ая", "яя", "ое", "ее", "ые", "ие", "ый", "ий", "ой",
    "ей", "ых", "их", "ам", "ям", "ах", "ях", "ом", "ем", "ия",
    "ии", "а", "я", "ы", "и", "у", "ю", "е", "о",
)

STOP_WORDS = {
    "дивизион", "предприятие", "предприятия", "комбинат", "компания",
    "компани", "цех", "участок", "отдел", "управление", "управлен",
    "дирекция", "фабрика", "шахта", "служба", "евраз", "работа", "кадр", "кадров",
}
ENTITY_CONNECTORS = {
    "и", "в", "во", "на", "по", "для", "с", "со", "за", "из", "от",
    "до", "к", "как", "ли", "же",
}

MONTH_WORD = (
    r"январ\w*|феврал\w*|март\w*|апрел\w*|ма[йя]\w*|июн\w*|июл\w*|"
    r"август\w*|сентябр\w*|октябр\w*|ноябр\w*|декабр\w*"
)


@dataclass(frozen=True)
class OrgEntity:
    level: int
    name: str
    ou_type: str
    ids: tuple[int, ...]
    enterprise: str | None
    division: str | None


@lru_cache(maxsize=1)
def _org_rows():
    with connect() as con:
        rows = con.execute(
            """SELECT ou_id, ou_name, ou_lvl, ou_type, ent_name, div_name
               FROM v_org_path"""
        ).fetchall()
    return tuple(
        {
            "id": int(row[0]),
            "name": str(row[1]),
            "level": int(row[2]),
            "type": str(row[3]),
            "enterprise": row[4],
            "division": row[5],
        }
        for row in rows
    )


def _normalize(value: str) -> str:
    return re.sub(r"[^0-9a-zа-яё]+", " ", value.lower().replace("ё", "е")).strip()


def _stem(token: str) -> str:
    for ending in RUSSIAN_ENDINGS:
        if token.endswith(ending) and len(token) - len(ending) >= 3:
            return token[:-len(ending)]
    return token


def _meaningful_tokens(value: str) -> set[str]:
    return {
        _stem(token)
        for token in _normalize(value).split()
        if token not in STOP_WORDS and len(token) > 2
    }


def _entity_tokens(value: str) -> set[str]:
    return {
        _stem(token)
        for token in _normalize(value).split()
        if token not in ENTITY_CONNECTORS and len(token) > 2
    }


def _entities_from_ids(rows):
    grouped = {}
    for row in rows:
        key = (row["level"], row["name"], row["type"], row["enterprise"], row["division"])
        grouped.setdefault(key, []).append(row["id"])
    return [
        OrgEntity(level, name, ou_type, tuple(sorted(ids)), enterprise, division)
        for (level, name, ou_type, enterprise, division), ids in grouped.items()
    ]


def resolve_entities(question: str) -> tuple[list[OrgEntity], str | None]:
    """Resolve named organizations, retaining SCD2 versions and ambiguity."""
    normalized = _normalize(question)
    rows = _org_rows()
    matched = []
    alias_names = {
        alias: target
        for alias, target in SITE_ALIASES.items()
        if re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", normalized)
    }
    for target in alias_names.values():
        matched.extend(row for row in rows if row["level"] == 2 and row["name"] == target)

    query_tokens = _meaningful_tokens(question)
    if query_tokens:
        for row in rows:
            candidate_tokens = (
                _meaningful_tokens(row["name"])
                if row["level"] == 1
                else _entity_tokens(row["name"])
            )
            matching_tokens = (
                query_tokens if row["level"] == 1 else _entity_tokens(question)
            )
            if (
                candidate_tokens
                and (
                    len(candidate_tokens) > 1
                    or row["level"] == 1
                    or all(len(token) >= 6 for token in candidate_tokens)
                )
                and candidate_tokens.issubset(matching_tokens)
            ):
                matched.append(row)

    entities = _entities_from_ids(matched)
    if not entities:
        structural = re.search(
            r"\b(?:цех\w*|участ\w*|отдел\w*|управлен\w*|шахт\w*|"
            r"фабрик\w*|дирекц\w*|предприят\w*|комбинат\w*|дивизион\w*)\b",
            normalized,
        )
        is_group_request = bool(re.search(
            r"\b(?:по\s+(?:всем\s+)?(?:предприятиям|цехам|участкам|подразделениям)"
            r"|кажд\w+\s+предприяти\w*|дол\w+\s+предприяти\w*"
            r"|предприяти\w*\s+от\s+общ\w+)\b",
            normalized,
        ))
        if structural and not is_group_request:
            return [], "Не удалось однозначно определить подразделение. Уточните его полное название."
        return [], None

    explicit_sites = {entity.name for entity in entities if entity.level == 2}
    if explicit_sites:
        entities = [
            entity for entity in entities
            if entity.level in (1, 2)
            or entity.enterprise in explicit_sites
        ]

    units = [entity for entity in entities if entity.level in (3, 4)]
    unit_sites = {entity.enterprise for entity in units if entity.enterprise}
    if len(unit_sites) > 1 and not explicit_sites:
        names = sorted(unit_sites)
        return entities, (
            "Название подразделения неоднозначно. Уточните предприятие: "
            + ", ".join(names[:5])
            + "."
        )

    return entities, None


def _period_dates(question: str):
    """Return an explicit date interval, if one is stated in the question."""
    q = _normalize(question)
    iso_dates = re.findall(r"\b(20\d{2})-(\d{2})-(\d{2})\b", question)
    dmy_dates = re.findall(r"\b(\d{1,2})[./](\d{1,2})[./](20\d{2})\b", question)
    dates = []
    for year, month, day in iso_dates:
        try:
            dates.append(date(int(year), int(month), int(day)))
        except ValueError:
            return None
    for day, month, year in dmy_dates:
        try:
            dates.append(date(int(year), int(month), int(day)))
        except ValueError:
            return None
    written_date = re.search(
        r"\b(?:на\s+)?(\d{1,2})\s+(" + MONTH_WORD + r")\s+(20\d{2})\b",
        q,
    )
    if written_date:
        day = int(written_date.group(1))
        month_token = written_date.group(2)
        month = next((value for prefix, value in MONTHS.items() if month_token.startswith(prefix)), None)
        year = int(written_date.group(3))
        try:
            point = date(year, month, day)
            return point, point + timedelta(days=1), "point"
        except (TypeError, ValueError):
            return None
    if len(dates) >= 2 and re.search(r"\b(?:с|по|между|от)\b", q):
        start, end = sorted(dates[:2])
        return start, end + timedelta(days=1), "range"
    if dates:
        point = dates[0]
        return point, point + timedelta(days=1), "point"

    years = [int(value) for value in re.findall(r"\b(20\d{2})\b", q)]
    month_match = re.search(r"\b(" + MONTH_WORD + r")\b(?:\s+месяц\w*)?(?:\s+20\d{2})?", q)
    if month_match and years:
        month_token = month_match.group(1)
        month = next((value for prefix, value in MONTHS.items() if month_token.startswith(prefix)), None)
        if month:
            year = years[-1]
            start = date(year, month, 1)
            end_day = calendar.monthrange(year, month)[1]
            return start, date(year, month, end_day) + timedelta(days=1), "month"

    if years:
        year = years[-1]
        quarter = re.search(r"\b(?:([1-4])(?:-й|-ый)?|перв\w*|втор\w*|трет\w*|четверт\w*)\s+квартал", q)
        if quarter:
            value = quarter.group(1)
            if value is None:
                value = next((str(i) for i, prefix in enumerate(("перв", "втор", "трет", "четверт"), 1) if prefix in q), "1")
            month = (int(value) - 1) * 3 + 1
            return date(year, month, 1), date(year + (month > 9), (month + 2) % 12 + 1, 1), "quarter"
        half = re.search(r"\b(?:перв\w*|втор\w*|1[- ]?е|2[- ]?е)\s+полугод", q)
        if half:
            first = half.group(0).startswith(("перв", "1"))
            return (
                (date(year, 1, 1), date(year, 7, 1), "half")
                if first
                else (date(year, 7, 1), date(year + 1, 1, 1), "half")
            )
        if re.search(r"\b(?:конец|конце)\s+года\b", q):
            return date(year, 12, 31), date(year + 1, 1, 1), "point"
        return date(year, 1, 1), date(year + 1, 1, 1), "year"

    return None


def _category_filter(question: str):
    q = _normalize(question)
    codes = []
    if re.search(r"\b(?:рабоч\w*|рабоч\w+ персонал|синие воротнички)\b", q):
        codes.append("RAB")
    if re.search(r"\b(?:руководител\w*|менеджмент|управленц\w*)\b", q):
        codes.append("RUK")
    if re.search(r"\b(?:специалист\w*|итр)\b", q):
        if re.search(r"\bитр\b", q):
            return [], "Уточните состав ИТР: только специалисты (SPEC) или вместе со служащими (SLUZH)."
        codes.append("SPEC")
    if re.search(r"\bслужащ\w*\b", q):
        codes.append("SLUZH")
    return list(dict.fromkeys(codes)), None


def _grade_filter(question: str):
    valid = set(row["grade_cd"] for row in catalog()["dictionaries"]["d_grade"])
    q = question.lower().replace('ё','е')
    found = re.search(r"\b(?:грейд\w*|уров\w*|разряд\w*)\s*(?:№\s*)?(\d{1,2})(?:\s*[-–—]\s*(\d{1,2}))?", q)
    if not found:
        found = re.search(r"\b(\d{1,2})(?:\s*[-–—]\s*(\d{1,2}))?\s*(?:-й|-го|-му|-м)?\s*(?:грейд\w*|разряд\w*)\b", q)
    if not found: return []
    low=int(found.group(1)); high=int(found.group(2) or low)
    return list(range(low,high+1)) if low<=high and all(v in valid for v in range(low,high+1)) else []



def parse_intent(question: str, previous: dict | None = None) -> dict:
    """Extract metric, period, organization, filters, grain and presentation."""
    q = _normalize(question)
    previous = previous if isinstance(previous, dict) else {}
    # Elliptical changes to an existing report are different from a fresh,
    # self-contained question. Resolve them before choosing a metric planner.
    grouping_only = bool(re.fullmatch(
        r"(?:(?:покажи|выведи|сделай|разбей|разложи|давай)\s+)?"
        r"(?:(?:распределен\w*|разбивк\w*|разрез)\s+)?(?:по|в разрезе)\s+"
        r"(?:грейд\w*|разряд\w*|категори\w*|полу|предприятиям|дивизионам|цехам|участкам|отделам|месяцам|образован\w*)", q))
    refers_back = bool(re.search(r"\b(?:у\s+них|у\s+нее|у\s+него|из\s+них|для\s+них|среди\s+них|их\s+(?:средн\w*|численност\w*|оклад\w*|зарплат\w*)|этих\s+сотрудник\w*|этой\s+групп\w*)\b", q))
    relative_past = bool(re.search(r"\b(?:год\s+назад|в\s+прошлом\s+году|за\s+прошлый\s+год|на\s+год\s+раньше)\b", q))
    relative_this = bool(re.search(r"\b(?:за|в)\s+(?:этот|этом|тот|том|текущий|текущем)\s+год(?:у)?\b", q))
    explicit_reset = bool(re.search(r"\b(?:в(?:о)?\s+(?:всей\s+)?компании|по\s+всей\s+компании|среди\s+всех\s+сотрудник\w*|без\s+фильтр\w*)\b", q))
    # Full sentences can still be temporal refinements of the current cohort.
    temporal_followup = bool(previous and not explicit_reset and (relative_past or relative_this))
    followup = bool(re.match(r"\s*(?:а\s+|теперь|оставь|только|за\s+20\d\d|покажи\s+(?:график|только)|сравни\s+с\s+прошлым)", q)
                    or (previous and (refers_back or grouping_only)) or temporal_followup)
    site_alias_present = any(
        re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", q)
        for alias in SITE_ALIASES
    )
    entities, entity_clarification = resolve_entities(question)
    category_codes, category_clarification = _category_filter(question)
    period = _period_dates(question)

    if relative_this and not period:
        prior = previous.get("period", {}) if followup else {}
        year = min(date.fromisoformat(prior["end_exclusive"]) - timedelta(days=1), date.fromisoformat(catalog()["date_max"])).year if prior else date.fromisoformat(catalog()["date_max"]).year
        period = (date(year, 1, 1), date(year + 1, 1, 1), "year")
    relative_compare = bool(followup and re.search(r"сравн\w* с прошл\w* год", q) and previous.get("period"))
    relative_snapshot = False
    relative_clarification = None
    if relative_past and not period and not relative_compare:
        latest = date.fromisoformat(catalog()["date_max"])
        prior_period = previous.get("period", {}) if followup else {}
        current = min(date.fromisoformat(prior_period["end_exclusive"]) - timedelta(days=1), latest) if prior_period else latest
        # A previous actual snapshot is preferable to the nominal period end.
        if followup and previous.get("snapshot_date"):
            current = date.fromisoformat(previous["snapshot_date"])
        elif followup and previous.get("comparison_dates"):
            current = date.fromisoformat(max(previous["comparison_dates"]))
        def year_before(d):
            y = d.year - 1
            # Preserve the last day of the reporting month even in leap years.
            day = calendar.monthrange(y, d.month)[1] if d.day == calendar.monthrange(d.year, d.month)[1] else min(d.day, calendar.monthrange(y, d.month)[1])
            return date(y, d.month, day)
        prior_metrics = set(previous.get("metrics") or []) if followup else set()
        interval_metrics = {"hires", "dismissals", "transfers", "promotions", "turnover", "dismissal_reasons", "average_headcount", "vacancy_sources", "vacancy_duration", "new_units"}
        explicit_interval_metric = bool(re.search(r"\b(?:при[её]м\w*|принят\w*|увольн\w*|уволен\w*|текуч\w*|перевод\w*|повышен\w*|среднесписоч\w*)\b", q))
        if explicit_interval_metric or (prior_metrics & interval_metrics and not re.search(r"\b(?:оклад\w*|зарплат\w*|возраст\w*|численност\w*)\b", q)):
            if prior_period and not previous.get("comparison") and prior_period.get("kind") in ("year", "quarter", "half", "month", "range"):
                start = year_before(date.fromisoformat(prior_period["start"]))
                end = year_before(date.fromisoformat(prior_period["end_exclusive"]) - timedelta(days=1)) + timedelta(days=1)
                period = (start, end, prior_period["kind"])
            else:
                period = (date(current.year-1, 1, 1), date(current.year, 1, 1), "year")
        else:
            target = year_before(current)
            period = (target, target + timedelta(days=1), "point")
        if period[0] < date.fromisoformat(catalog()["date_min"]):
            relative_clarification = "Запрошенная дата выходит за доступный период кадровых данных. Уточните дату."
    if relative_compare:
        current = min(date.fromisoformat(previous["period"]["end_exclusive"]) - timedelta(days=1),
                      date.fromisoformat(catalog()["date_max"]))
        previous_metrics = set(previous.get("metrics") or [previous.get("metric")])
        relative_snapshot = bool(previous_metrics and previous_metrics <= {"headcount", "fte"}
                                 and "month" not in previous.get("groups", []))
        if relative_snapshot:
            if previous["period"].get("kind")=="point" and current.day!=calendar.monthrange(current.year,current.month)[1]:
                relative_clarification="Для сравнения численности с прошлым годом укажите конец отчётного месяца; сравнение произвольных дат пока недоступно."
            # Compare the same reporting month in the preceding year, not a
            # completed December against an incomplete current year.
            start = date(current.year, current.month, 1)
            end = date(current.year + (current.month == 12), current.month % 12 + 1, 1)
            period = (start, end, "month")
        else:
            period = (date(current.year - 1, 1, 1), date(current.year + 1, 1, 1), "year")
    if followup and not period and previous.get("period"):
        period = (
            date.fromisoformat(previous["period"]["start"]),
            date.fromisoformat(previous["period"]["end_exclusive"]),
            previous["period"].get("kind", "year"),
        )
    if followup and not entities and previous.get("entities") and not site_alias_present:
        entities = [
            OrgEntity(
                int(item["level"]), item["name"], item["ou_type"],
                tuple(item["ids"]), item.get("enterprise"), item.get("division"),
            )
            for item in previous["entities"]
        ]

    has_hires = bool(re.search(
        r"\b(?:при[её]м\w*|принял\w*|принят\w*|найм\w*|наем\w*|нанял\w*|"
        r"на\s+работ\w*)\b",
        q,
    ))
    has_terms = bool(re.search(r"\b(?:увольн\w*|уволил\w*|уволенн\w*|термин\w*)\b", q))
    has_headcount = bool(
        re.search(
            r"\b(?:численност\w*|сотрудник\w*|персонал\w*|штат\w*|"
            r"работа\w*|работник\w*|человек\w*|люд\w*)\b",
            q,
        )
    )
    has_turnover = bool(re.search(r"\bтекуч\w*\b", q))
    has_salary = bool(re.search(
        r"\b(?:оклад\w*|зарплат\w*|заработн\w*|фот\b|фонд оплаты|фонд\w* оклад\w*)\b",
        q,
    ))
    has_age = bool(re.search(r"\bвозраст\w*\b", q))
    has_vacancies = bool(re.search(r"\b(?:ваканси\w*|открыт\w* ваканс\w*|подбор)\b", q))
    has_education = bool(re.search(r"\b(?:образован\w*|высш\w* образован)\b", q))
    fte_equivalent = bool(re.search(r"\b(?:в\s+пересчет\w*\s+на\s+полн\w*\s+занятост\w*|эквивалент\w*\s+полн\w*\s+занятост\w*)\b", q))
    has_fte = fte_equivalent or bool(re.search(r"\b(?:fte|фте|ставк\w*|штатн\w* единиц\w*)\b", q))
    has_reasons = bool(re.search(r"\b(?:причин\w*)\b", q) and has_terms)
    has_grades = bool(re.search(r"\b(?:грейд\w*|разряд\w*)\b", q))
    has_share = bool(re.search(r"\bдол\w*\b", q))
    has_average_headcount = bool(re.search(r"\b(?:среднесписоч\w*|среднемесячн\w*|средняя численност\w*)\b", q))
    age_threshold = re.search(
        r"\b(старше|младше|более|менее)\s+(\d{1,3})\s*(?:лет|года|год)?\b",
        q,
    )
    has_vacancy_duration = bool(
        has_vacancies and re.search(r"\b(?:время|срок)\w*\s+закрыт\w*", q)
    )
    has_vacancy_sources = bool(
        has_vacancies and re.search(r"\bисточник\w*\b", q)
    )
    has_new_units = bool(
        has_headcount
        and re.search(r"\b(?:создан\w*|образован\w*|появил\w*)\b", q)
        and re.search(r"\b(?:цех\w*|подразделени\w*|участ\w*)\b", q)
    )
    has_transfers = bool(re.search(r"\b(?:перевод\w*|переводил\w*|перевели)\b", q))
    has_promotions = bool(re.search(r"\b(?:повышен\w*|повысил\w*|карьерн\w* рост)\b", q))
    explicit_headcount_measure = bool(
        re.search(r"\b(?:численност\w*|списочн\w*)\b", q)
        and re.search(r"\b(?:на\s+конец|по\s+месяц|сравнен\w*)\b", q)
    )
    has_turnover = has_turnover or (
        has_terms and bool(re.search(r"\b(?:текуч|текучк)\w*", q))
    )

    metrics = []
    if has_turnover:
        metrics.append("turnover")
    if has_salary:
        metrics.append(
            "payroll"
            if re.search(r"\b(?:фот\b|фонд\w*\s+(?:оплаты|оклад\w*))", q)
            else "salary"
        )
    if age_threshold:
        metrics.append("age_count")
    elif has_age:
        metrics.append("age")
    if has_vacancy_duration:
        metrics.append("vacancy_duration")
    elif has_vacancy_sources:
        metrics.append("vacancy_sources")
    elif has_vacancies:
        metrics.append("vacancies")
    if has_education:
        metrics.append("education")
    if (
        has_grades
        and not (has_salary or has_age or has_turnover)
        and re.search(r"\b(?:распределен\w*|по грейд\w*|по разряд\w*)\b", q)
    ):
        metrics.append("grade_distribution")
    if has_average_headcount:
        metrics.append("average_headcount")
    if has_hires:
        metrics.append("hires")
    if has_terms and not has_turnover and not has_reasons:
        metrics.append("dismissals")
    if has_fte:
        metrics.append("fte")
    if has_reasons:
        metrics.append("dismissal_reasons")
    if has_transfers:
        metrics.append("transfers")
    if has_promotions:
        metrics.append("promotions")
    if has_new_units:
        metrics.append("new_units")
    if has_share:
        metrics.append("share")
    if has_headcount and (
        not metrics
        or (has_fte and not fte_equivalent and re.search(r"\b(?:численност\w*|штат\w*)\b", q))
        or explicit_headcount_measure
        or (
            has_share
            and not (has_turnover or has_hires or has_terms or has_reasons)
        )
    ):
        metrics.append("headcount")
    if (not metrics or grouping_only and metrics == ["grade_distribution"]) and followup:
        metrics = list(previous.get("metrics") or ([previous["metric"]] if previous.get("metric") else [])) or metrics
    metrics = list(dict.fromkeys(metrics))

    if not metrics:
        return {
            "supported": False, "metrics": [], "entities": [],
            "clarification": entity_clarification or category_clarification,
        }

    by_month = bool(re.search(r"\b(?:помесяч\w*|по месяц\w*|динамик\w*|каждый месяц)\b", q))
    by_enterprise = bool(re.search(r"\b(?:по предприятиям|по предприятию|каждому предприятию|каждого предприятия)\b", q))
    by_division = bool(re.search(r"\bпо дивизионам\b", q))
    by_shops = bool(re.search(r"\b(?:по цехам|по цеху|по управлениям|по шахтам|по фабрикам)\b", q))
    by_units = bool(
        re.search(r"\b(?:по участкам|по отделам|топ\W*\d+\W+участк\w*)\b", q)
    )
    by_grades = has_grades and bool(re.search(r"\bпо грейд\w*|\bраспределен\w*.*грейд", q))
    by_categories = bool(re.search(r"\bпо категори\w*|\bкатегори\w* персонал", q))
    by_reasons = has_reasons
    by_education = bool(
        has_education
        and re.search(r"\b(?:по образован\w*|распределен\w*.*образован\w*|уровн\w* образован\w*)\b", q)
    )
    by_sex = bool(re.search(r"\bпо пол\w*|разбивк\w* по пол\w*|женщин\w* и мужчин\w*", q))

    groups = []
    if by_enterprise:
        groups.append("enterprise")
    if by_division:
        groups.append("division")
    if by_shops:
        groups.append("shop")
    if by_units:
        groups.append("unit")
    if by_grades:
        groups.append("grade")
    if by_categories:
        groups.append("category")
    if by_education:
        groups.append("education")
    if by_reasons:
        groups.append("reason")
    if by_sex:
        groups.append("sex")
    if by_month:
        groups.append("month")
    # An explicit scalar vacancy count changes the grain but not the scope.
    scalar_vacancies = bool(has_vacancies and not (has_vacancy_duration or has_vacancy_sources) and re.search(r"\bсколько\b", q))
    if not groups and followup and not scalar_vacancies:
        groups = list(previous.get("groups", []))

    unresolved_category = bool(
        re.search(r"\bкатегори\w*\b", q)
        and not category_codes
        and not by_categories
    )
    unresolved_grade = bool(
        has_grades and re.search(r"\b(?:(?:грейд\w*|разряд\w*)\s*(?:№\s*)?\d+|\d+(?:-й|-го|-му|-м)?\s*(?:грейд\w*|разряд\w*))\b", q)
        and not _grade_filter(question)
    )
    if unresolved_category:
        clarification = "Уточните категорию персонала: руководители, специалисты, служащие или рабочие."
    elif unresolved_grade:
        clarification = "Не удалось определить указанный грейд. Уточните номер грейда из диапазона 1–12."
    elif re.search(r"\bпо подразделени\w*\b", q) and not by_shops and not by_units:
        clarification = "Уточните уровень оргструктуры: предприятия, цехи/управления или участки/отделы."
    else:
        clarification = entity_clarification or category_clarification

    if any(entity.level in (3, 4) for entity in entities):
        # Named organizations filter the matching hierarchy level; the requested output grain remains separate.
        pass

    multiple_years = len(set(re.findall(r"\b20\d{2}\b", q))) > 1
    is_comparison = multiple_years and bool(
        re.search(
            r"\b(?:сравн\w*|изменени\w*|динамик\w*|кажд\w*\s+год\w*|по\s+годам)\b",
            q,
        )
    )
    if len(re.findall(r"\b20\d{2}\b", q)) > 1 and not is_comparison:
        is_comparison = has_hires or has_terms or has_turnover

    explicit_period = period is not None
    requires_period = (
        has_turnover or has_hires or has_terms or has_reasons or has_transfers
        or has_promotions or has_vacancy_duration or has_vacancy_sources
        or has_average_headcount or has_new_units or by_month
    )
    if not period and requires_period:
        clarification = clarification or "Уточните период анализа (например, год, квартал или диапазон дат)."
    elif not period:
        latest = catalog()["date_max"]
        snapshot = date.fromisoformat(latest)
        period = (snapshot, snapshot + timedelta(days=1), "default_snapshot")
    if period:
        start, end_exclusive, period_kind = period
    else:
        start, end_exclusive, period_kind = date(2022, 1, 1), date(2022, 1, 2), "unspecified"

    requested_format = "auto"
    if re.search(r"\bкругов\w*|круговой диаграмм", q):
        requested_format = "pie"
    elif re.search(r"\bстолбчат\w*|столбцов\w*", q):
        requested_format = "bar"
    elif re.search(r"\bлинейн\w*|график\w*", q) or (by_month and "таблиц" not in q):
        requested_format = "line" if by_month else "bar"
    elif re.search(r"\bтаблиц\w*", q):
        requested_format = "table"
    if followup and requested_format == "auto":
        requested_format = previous.get("format", "auto")

    if by_month and not re.search(r"\b(?:таблиц\w*|график\w*|диаграмм\w*)\b", q):
        requested_format = "table" if len(metrics) > 1 else "line"

    sites = [entity for entity in entities if entity.level == 2]
    if not sites and followup:
        sites = [entity for entity in entities if entity.level == 2]
    primary_metric = (
        "movement" if {"hires", "dismissals"}.issubset(metrics)
        else metrics[0] if len(metrics) == 1
        else metrics[0] if metrics
        else None
    )
    resolved_years = sorted(set(int(value) for value in re.findall(r"\b(20\d{2})\b", q)))
    limit_match = re.search(r"\bтоп\W*(\d{1,2})\b", q)
    if limit_match is None:
        limit_match = re.search(r"\bпервые\W+(\d{1,2})\b", q)

    org_type = ("SERV" if re.search(r"\bобслуживан\w*", q) else
                "REPAIR" if re.search(r"\bремонт\w*|ремонтн\w*|ремонтник\w*\b", q) and not any(entity.level == 2 and entity.name == SITE_ALIASES["урк"] for entity in entities) else None)
    if followup and not org_type:
        org_type = previous.get("organizational_type")
    if followup and org_type and org_type != previous.get("organizational_type") and not site_alias_present and not any(e.level in (1, 2) for e in entities):
        entities = [e for e in entities if e.level in (1, 2)]
    if relative_compare:
        resolved_years = [current.year - 1, current.year]
        is_comparison = True
    elif relative_past and not _period_dates(question):
        resolved_years = [start.year]
        is_comparison = False
    elif followup and not resolved_years and previous.get("comparison") and not _period_dates(question):
        resolved_years = previous.get("period", {}).get("years", [])
        is_comparison = True
        relative_snapshot = bool(previous.get("relative_snapshot"))
    return {
        "supported": True,
        "metrics": metrics,
        "metric": primary_metric,
        "years": resolved_years,
        "sites": [entity.name for entity in sites],
        "group": bool(groups),
        "entities": [
            {
                "level": entity.level,
                "name": entity.name,
                "ou_type": entity.ou_type,
                "ids": list(entity.ids),
                "enterprise": entity.enterprise,
                "division": entity.division,
            }
            for entity in entities
        ],
        "period": {
            "start": start.isoformat(),
            "end_exclusive": end_exclusive.isoformat(),
            "kind": period_kind,
            "years": resolved_years,
            "explicit": explicit_period,
        },
        "groups": groups,
        "category_codes": category_codes or (previous.get("category_codes", []) if followup else []),
        "grade_codes": _grade_filter(question) or (previous.get("grade_codes", []) if followup else []),
        "sex_filter": (
            "Ж" if re.search(r"\bженщин\w*\b", q)
            else "М" if re.search(r"\bмужчин\w*\b", q)
            else previous.get("sex_filter") if followup else None
        ),
        "education_codes": (
            ["E3", "E4", "E5"]
            if re.search(r"\bвысш\w* образован\w*\b", q)
            else previous.get("education_codes",[]) if followup else []
        ),
        "age_threshold": (
            {"direction": "gt" if age_threshold and age_threshold.group(1) in ("старше", "более") else "lt",
             "years": int(age_threshold.group(2))}
            if age_threshold else previous.get("age_threshold") if followup else None
        ),
        "organizational_type": org_type,
        "comparison": is_comparison,
        "relative_snapshot": relative_snapshot,
        "limit": int(limit_match.group(1)) if limit_match else None,
        "followup": followup,
        "format": requested_format,
        "clarification": clarification or relative_clarification,
        "requires_period": requires_period,
        "custom_window": bool(re.search(r"\b(?:накопительн\w*|с\s+начала\s+года|ytd)\b", q, re.I)),
        "question": question,
    }
