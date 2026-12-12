"""Вопрос на естественном языке: ответ ассистента или резервный режим."""

from fastapi import APIRouter, HTTPException, Response

from app.fallback import fallback
from app.schemas import Ask
from app.settings import DB_PATH
from app.sql.llm_sql import UnsafeQuery

router = APIRouter()


@router.post('/ask')
def ask(body: Ask, response: Response):
    from app.core.diagnostics import (
        LLMFailure,
        begin_request,
        end_request,
        log_event,
    )
    from app.core.executor import QueryRejected
    from app.core.service import ask as run_ask

    request_id, token = begin_request()
    response.headers['X-Request-ID'] = request_id
    log_event('request_start', route='ask')

    try:
        return run_ask(DB_PATH, body.question, body.history)

    except LLMFailure as exc:
        log_event(
            'fallback',
            route='fallback',
            stage=exc.stage,
            reason=exc.reason,
            outcome='started',
        )
        try:
            result = fallback(body.question)
        except (QueryRejected, UnsafeQuery) as fallback_error:
            log_event(
                'fallback',
                route='fallback',
                reason=getattr(
                    fallback_error,
                    'kind',
                    getattr(fallback_error, 'code', 'rejected'),
                ),
                outcome='rejected',
            )
            raise HTTPException(
                422,
                'Запрос не удалось безопасно выполнить.',
            ) from None
        log_event('fallback', route='fallback', outcome='completed')
        if result.get('clarification'):
            return {'answer': result['clarification'], 'mode_source': 'fallback'}
        return result

    except (QueryRejected, UnsafeQuery):
        log_event('request_error', route='ask', reason='sql_rejected')
        raise HTTPException(422, 'SQL rejected')

    except ValueError:
        log_event('request_error', route='ask', reason='invalid_parameters')
        return {
            'answer': (
                'Не удалось интерпретировать параметры запроса. '
                'Уточните показатель, период и фильтры.'
            )
        }

    except Exception as exc:
        log_event(
            'request_error',
            route='ask',
            reason='unexpected_error',
            error_type=type(exc).__name__,
        )
        raise HTTPException(503, 'LLM unavailable')

    finally:
        end_request(token)
