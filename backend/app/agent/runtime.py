"""Оркестрация ответа ассистента: вопрос → проверенный план или Text-to-SQL.

Порядок узлов: отказ до генерации → безопасная история → разбор намерения →
проверенный параметризованный план → (если плана нет) одна-две генерации SQL
моделью → семантическая сверка с намерением → read-only исполнение → отчёт.
Модель вызывается только на составных вопросах; SQL из истории не исполняется.
"""

import json
import re
import sqlite3

from app.agent.diagnostics import LLMFailure, log_event
from app.agent.guard import refusal
from app.agent.history import read_history
from app.agent.llm import gigachat_completion
from app.agent.prompts import (
    LLM_RETRY_CORRECTION,
    SYSTEM_PROMPT,
    build_payload,
    rejection_correction,
)
from app.agent.tools.intent import parse_intent
from app.agent.tools.planner import create_plan, validate_model_sql
from app.semantic.access import (
    access_denied,
    access_denial_answer,
    profile_scope,
)
from app.semantic.executor import result

UNAVAILABLE_AGGREGATE_ANSWER = (
    "Для этих показателей доступны только безопасные агрегаты по группам "
    "не менее пяти сотрудников; сформулируйте один показатель и разрез."
)
FALLBACK_ANSWER = (
    "Не удалось безопасно сформировать запрос. Уточните показатель, "
    "период, фильтр или уровень группировки."
)
UNSAFE_AGGREGATE_METRICS = ("salary", "payroll", "age", "education")


def _add_comparison_changes(response):
    columns = response["columns"]
    if "Год" not in columns or "Принято" not in columns or "Уволено" not in columns:
        return response
    year_index = columns.index("Год")
    hire_index = columns.index("Принято")
    term_index = columns.index("Уволено")
    value_indices = {year_index, hire_index, term_index}
    group_indices = [i for i in range(len(columns)) if i not in value_indices]
    previous = {}
    changes = []
    for row in response["rows"]:
        group_key = tuple(row[index] for index in group_indices)
        prior = previous.get(group_key)
        if prior is None:
            hire_delta = hire_pct = term_delta = term_pct = None
        else:
            hire_delta = row[hire_index] - prior[0]
            term_delta = row[term_index] - prior[1]
            hire_pct = round(100.0 * hire_delta / prior[0], 2) if prior[0] else None
            term_pct = round(100.0 * term_delta / prior[1], 2) if prior[1] else None
        previous[group_key] = (row[hire_index], row[term_index])
        changes.append(list(row) + [hire_delta, hire_pct, term_delta, term_pct])
    response["rows"] = changes
    response["columns"] = columns + [
        "Δ Принято, чел.", "Δ Принято, %",
        "Δ Уволено, чел.", "Δ Уволено, %",
    ]
    response["text_summary"] = f"Получено строк: {len(changes)}; добавлены абсолютные и процентные изменения."
    return response


def _format_override(intent, model_format):
    requested = intent.get("format", "auto")
    return requested if requested != "auto" else model_format


def _parse_envelope(raw):
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.I)
    response_plan = json.loads(raw)
    if not isinstance(response_plan, dict):
        raise ValueError("Invalid plan envelope")
    return response_plan


def ask(question, history, *, profile="hr_director"):
    access_scope = profile_scope(profile)
    answer = refusal(question)
    if answer:
        return {"answer": answer}
    if access_denied(question, None, access_scope):
        return {"answer": access_denial_answer()}

    safe_history, previous = read_history(history)
    intent = parse_intent(question, previous)
    if access_denied(question, intent, access_scope):
        return {"answer": access_denial_answer()}
    if intent.get("clarification"):
        return {"answer": intent["clarification"]}

    plan = create_plan(question, previous, intent)
    if plan and plan.get("clarification"):
        return {"answer": plan["clarification"]}
    if plan:
        response = result(
            plan["sql"],
            plan["format"],
            plan["title"],
            plan["parameters"],
            safe_aggregate=plan["safe_aggregate"],
            intent=plan["intent"],
            methodology=plan["methodology"],
            column_labels=plan["columns"],
            access_scope=access_scope,
        )
        if plan.get("add_changes"):
            response = _add_comparison_changes(response)
        return response

    if any(metric in intent.get("metrics", []) for metric in UNSAFE_AGGREGATE_METRICS):
        return {"answer": UNAVAILABLE_AGGREGATE_ANSWER}

    payload = build_payload(question, safe_history, intent, plan_missing=not plan)
    if access_scope.direction_type is not None:
        payload["required_intent"]["access_scope"] = {
            "direction_type": access_scope.direction_type,
        }
    system_prompt = SYSTEM_PROMPT
    if access_scope.direction_type is not None:
        system_prompt += (
            "\nРоль — руководитель направления. Для всех фактов применяй только "
            f"официальный тип подразделения {access_scope.direction_type}. "
            "Не возвращай данные другого направления."
        )
    for attempt in range(1, 3):
        try:
            response_plan = _parse_envelope(gigachat_completion(system_prompt, payload))
            mode = response_plan.get("mode")
            if mode in ("clarify", "refuse", "conversation"):
                answer = response_plan.get("answer")
                if not isinstance(answer, str) or not answer.strip():
                    raise ValueError("Missing explanation")
                return {"answer": answer.strip()}
            if mode != "sql" or not isinstance(response_plan.get("sql"), str):
                raise ValueError("Invalid SQL plan")

            mismatches = validate_model_sql(response_plan["sql"], intent)
            if mismatches:
                raise ValueError("Semantic validation failed: " + "; ".join(mismatches))

            fmt = _format_override(intent, response_plan.get("format", "auto"))
            response = result(
                response_plan["sql"],
                fmt,
                str(response_plan.get("title", "Кадровая аналитика")),
                intent=intent,
                methodology=(
                    "SQL GigaChat проверен на соответствие показателю, периоду, "
                    "фильтрам и уровню группировки."
                ),
                access_scope=access_scope,
            )
            log_event("sql_generation", outcome="valid", attempt=attempt)
            return response
        except LLMFailure as exc:
            if attempt == 2 or exc.stage == "configuration":
                raise
            log_event(
                "retry",
                stage="official_sql",
                attempt=attempt + 1,
                reason="generation_failure",
            )
            payload["correction"] = LLM_RETRY_CORRECTION
        except (ValueError, TypeError, KeyError, sqlite3.Error) as exc:
            log_event(
                "plan_rejected",
                stage="official_sql",
                attempt=attempt,
                error_type=type(exc).__name__,
            )
            if attempt == 2:
                break
            payload["correction"] = rejection_correction(exc, intent)
    return {"answer": FALLBACK_ANSWER}
