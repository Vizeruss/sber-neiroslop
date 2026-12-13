import logging
import ssl
import time
import urllib.error
from contextvars import ContextVar
from uuid import uuid4

import httpx


_request_id = ContextVar('analytics_request_id', default='-')
_logger = logging.getLogger('uvicorn.error')


class LLMFailure(ValueError):
    def __init__(self, stage, reason):
        super().__init__('LLM request failed')
        self.stage = stage
        self.reason = reason


def begin_request():
    request_id = uuid4().hex
    return request_id, _request_id.set(request_id)


def end_request(token):
    _request_id.reset(token)


def log_event(event, **fields):
    allowed = {
        'route', 'stage', 'attempt', 'outcome', 'duration_ms',
        'mode', 'reason', 'error_type', 'retryable'
    }
    values = [f'request_id={_request_id.get()}', f'event={event}']
    for key, value in fields.items():
        if key in allowed and isinstance(value, (str, int, float, bool)):
            values.append(f'{key}={value}')
    _logger.info('analytics %s', ' '.join(values))


def _is_tls_failure(exc):
    seen = set()
    current = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if isinstance(current, ssl.SSLError):
            return True
        current = current.__cause__ or current.__context__
    return False


def _retryable(exc):
    if _is_tls_failure(exc):
        return False
    if isinstance(exc, (
        TimeoutError,
        ConnectionError,
        httpx.TimeoutException,
        httpx.NetworkError,
        urllib.error.URLError,
    )):
        return True
    status = getattr(exc, 'status_code', None)
    if status is None:
        response = getattr(exc, 'response', None)
        status = getattr(response, 'status_code', None)
    return status in {408, 425, 429, 500, 502, 503, 504}


def call_llm(stage, callback):
    for attempt in range(1, 3):
        started = time.monotonic()
        try:
            result = callback()
        except Exception as exc:
            retryable = _retryable(exc)
            log_event(
                'llm_call',
                stage=stage,
                attempt=attempt,
                outcome='error',
                duration_ms=round((time.monotonic() - started) * 1000),
                error_type=type(exc).__name__,
                retryable=retryable,
            )
            if retryable and attempt < 2:
                log_event('retry', stage=stage, attempt=attempt + 1, reason='transient_llm_error')
                time.sleep(0.1 * attempt)
                continue
            raise LLMFailure(stage, 'transient' if retryable else 'provider_error') from None
        log_event(
            'llm_call',
            stage=stage,
            attempt=attempt,
            outcome='ok',
            duration_ms=round((time.monotonic() - started) * 1000),
        )
        return result
