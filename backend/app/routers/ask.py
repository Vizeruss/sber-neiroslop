"""Вопрос на естественном языке: агент и резервный режим.

Продакшн-маршрут — `app.agent.runtime.ask`: проверенные параметризованные
планы по официальному хранилищу, а для составных запросов — проверенный
Text-to-SQL. Если LLM недоступна, работает узкий резервный режим
`app.agent.fallback.fallback_official`; ошибки безопасности не маскируются.
"""

from fastapi import APIRouter, HTTPException, Response

from app.agent.diagnostics import LLMFailure, begin_request, end_request, log_event
from app.agent.fallback import fallback_official
from app.agent.runtime import ask as official_ask
from app.schemas import Ask

router = APIRouter()


@router.post('/ask')
def ask(body: Ask, response: Response):
    request_id, token = begin_request()
    response.headers['X-Request-ID'] = request_id
    log_event('request_start', route='ask')

    try:
        return official_ask(
            body.question,
            body.history,
            profile=body.profile,
        )

    except LLMFailure as exc:
        log_event('request_error', route='ask', stage=exc.stage, reason=exc.reason)
        return fallback_official(
            body.question,
            body.history,
            profile=body.profile,
        )

    except Exception as exc:
        log_event(
            'request_error',
            route='ask',
            error_type=type(exc).__name__,
        )
        raise HTTPException(503, 'Не удалось выполнить аналитический запрос') from None

    finally:
        end_request(token)
