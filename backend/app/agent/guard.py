"""Отказы до обращения к модели.

Проверка вопроса — первый узел агента: изменяющие операции и запросы
персональных данных отсекаются до разбора намерения и до вызова LLM, чтобы
такие вопросы не попадали ни в промпт, ни в резервный режим.
"""

import re

MUTATION = re.compile(
    r"\b(?:удали|удалить|удаление|drop|delete|truncate|update|insert|alter|create)\b",
    re.I,
)
PERSONAL_DATA = re.compile(
    r"\b(?:фио|табельн\w*\s+номер|email|индивидуальн\w*\s+оклад|фамили\w*)\b",
    re.I,
)

MUTATION_ANSWER = "Изменение базы запрещено. Доступна только аналитика."
PERSONAL_DATA_ANSWER = "Персональные данные и индивидуальные оклады недоступны."


def refusal(question):
    """Вернуть готовый ответ-отказ или None, если вопрос можно разбирать."""
    if MUTATION.search(question):
        return MUTATION_ANSWER
    if PERSONAL_DATA.search(question):
        return PERSONAL_DATA_ANSWER
    return None
