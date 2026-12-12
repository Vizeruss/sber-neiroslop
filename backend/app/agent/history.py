"""Безопасная история диалога.

Клиент присылает историю сам, поэтому агент разбирает только известные поля,
усекает глубину и никогда не исполняет SQL из истории повторно. Предыдущий
`metric_spec` нужен, чтобы продолжить разговор («а за 2024?»).
"""

import json

HISTORY_DEPTH = 12
SAFE_HISTORY_FIELDS = (
    "question", "sql", "parameters", "title", "answer",
    "metric_spec", "format", "mode", "rows", "columns",
)


def read_history(history):
    """Вернуть (безопасная история, предыдущий metric_spec)."""
    safe_history = []
    for entry in (history or [])[-HISTORY_DEPTH:]:
        try:
            value = json.loads(entry)
        except (ValueError, TypeError):
            continue
        if not isinstance(value, dict):
            continue
        safe_history.append({
            key: value[key]
            for key in SAFE_HISTORY_FIELDS
            if key in value
        })
    previous = next(
        (
            entry["metric_spec"]
            for entry in reversed(safe_history)
            if isinstance(entry.get("metric_spec"), dict)
        ),
        None,
    )
    return safe_history, previous
