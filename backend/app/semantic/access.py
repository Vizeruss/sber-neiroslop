"""Демонстрационные профили и ограничения доступа к направлениям."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import re
import sqlite3


RUSSIAN_ENDINGS = (
    "иями", "ями", "ами", "ого", "его", "ему", "ому", "ими",
    "ыми", "ией", "иям", "иях", "иями", "ого", "его", "ую",
    "ениями", "ению", "ения", "ении", "ение",
    "юю", "ая", "яя", "ое", "ее", "ые", "ие", "ый", "ий", "ой",
    "ей", "ых", "их", "ам", "ям", "ах", "ях", "ом", "ем", "ия",
    "ии", "а", "я", "ы", "и", "у", "ю", "е", "о",
)


PROFILES = {
    "hr_director": {
        "label": "HR-директор",
        "role": "hr_director",
        "direction_type": None,
    },
    "repair_manager": {
        "label": "Руководитель ремонта",
        "role": "direction_manager",
        "direction_type": "REPAIR",
    },
    "maintenance_manager": {
        "label": "Руководитель обслуживания",
        "role": "direction_manager",
        "direction_type": "SERV",
    },
}


@dataclass(frozen=True)
class AccessScope:
    profile: str
    role: str
    direction_type: str | None


def profile_scope(profile: str) -> AccessScope:
    try:
        value = PROFILES[profile]
    except (KeyError, TypeError):
        raise ValueError("Unknown demonstration profile") from None
    return AccessScope(profile, value["role"], value["direction_type"])


@lru_cache(maxsize=1)
def _official_direction_names() -> tuple[tuple[str, str], ...]:
    from app.semantic.source import database_path

    with sqlite3.connect(database_path()) as connection:
        rows = connection.execute(
            "SELECT ou_name, ou_type FROM d_org WHERE ou_type IN ('REPAIR','SERV')"
        ).fetchall()
    return tuple(
        (_normalize_name(str(name)), str(direction_type))
        for name, direction_type in rows
    )


def _normalize_name(value: str) -> str:
    return re.sub(
        r"[^0-9a-zа-яё]+",
        " ",
        value.lower().replace("ё", "е"),
    ).strip()


def _stem(token: str) -> str:
    for ending in RUSSIAN_ENDINGS:
        if token.endswith(ending) and len(token) - len(ending) >= 3:
            return token[:-len(ending)]
    return token


def _direction_mentions(value: str) -> set[str]:
    normalized = _normalize_name(value)
    mentions = set()
    if re.search(r"\b(?:ремонт\w*|ремонтн\w*)\b", normalized):
        mentions.add("REPAIR")
    if re.search(r"\b(?:обслужив\w*|сервис\w*)\b", normalized):
        mentions.add("SERV")
    if re.search(r"\bREPAIR\b", value, re.I):
        mentions.add("REPAIR")
    if re.search(r"\bSERV\b", value, re.I):
        mentions.add("SERV")

    query_tokens = {
        _stem(token)
        for token in normalized.split()
        if len(token) > 2
    }
    for name, direction_type in _official_direction_names():
        if name and name in normalized:
            mentions.add(direction_type)
            continue
        name_tokens = {
            _stem(token)
            for token in name.split()
            if len(token) > 2
        }
        matches = all(
            any(
                query_token.startswith(name_token)
                or name_token.startswith(query_token)
                or (
                    len(query_token) >= 5
                    and len(name_token) >= 5
                    and query_token[:5] == name_token[:5]
                )
                for query_token in query_tokens
            )
            for name_token in name_tokens
        )
        if name_tokens and matches:
            mentions.add(direction_type)
    return mentions


def access_denied(question: str, intent: dict | None, scope: AccessScope) -> bool:
    if scope.direction_type is None:
        return False

    mentions = _direction_mentions(question)
    if mentions - {scope.direction_type}:
        return True

    for entity in (intent or {}).get("entities", []):
        entity_type = entity.get("ou_type") if isinstance(entity, dict) else None
        if entity_type in {"REPAIR", "SERV"} and entity_type != scope.direction_type:
            return True

    organizational_type = (intent or {}).get("organizational_type")
    if (
        organizational_type in {"REPAIR", "SERV"}
        and organizational_type != scope.direction_type
    ):
        return True
    return False


def assert_sql_access(sql: str, scope: AccessScope) -> None:
    if scope.direction_type is None:
        return
    if _direction_mentions(sql) - {scope.direction_type}:
        raise ValueError("Access to another direction is denied")


def access_denial_answer() -> str:
    return "Доступ запрещён: это данные другого направления."
