"""Ограничения публичных эндпоинтов: размер тела и частота запросов.

Чистый ASGI-middleware без внешних зависимостей. Счётчики живут в памяти
процесса, поэтому при нескольких воркерах лимит действует на каждый процесс
отдельно; для одного экземпляра под нагрузкой этого достаточно.
"""

import time
from collections import defaultdict, deque

from starlette.responses import JSONResponse

MAX_CLIENTS = 10_000


class RequestLimits:
    def __init__(
        self,
        app,
        *,
        path,
        max_body_bytes,
        rate_limit,
        window_seconds=60.0,
    ):
        self.app = app
        self.path = path
        self.max_body_bytes = max_body_bytes
        self.rate_limit = rate_limit
        self.window_seconds = window_seconds
        self.hits = defaultdict(deque)

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http' or scope.get('path') != self.path:
            return await self.app(scope, receive, send)

        length = self._content_length(scope)
        if length is not None and length > self.max_body_bytes:
            return await self._reject(
                scope, receive, send, 413,
                'Тело запроса слишком велико',
            )

        if self.rate_limit > 0:
            now = time.monotonic()
            key = self._client_key(scope)
            queue = self._recent(key, now)
            if len(queue) >= self.rate_limit:
                retry_after = max(1, int(self.window_seconds - (now - queue[0])) + 1)
                return await self._reject(
                    scope, receive, send, 429,
                    'Слишком много запросов, попробуйте позже',
                    retry_after=retry_after,
                )
            queue.append(now)
            if len(self.hits) > MAX_CLIENTS:
                self.hits.clear()

        return await self.app(scope, receive, send)

    def _recent(self, key, now):
        queue = self.hits[key]
        while queue and now - queue[0] > self.window_seconds:
            queue.popleft()
        return queue

    @staticmethod
    def _client_key(scope):
        client = scope.get('client')
        return client[0] if client else 'local'

    @staticmethod
    def _content_length(scope):
        for name, value in scope.get('headers') or ():
            if name == b'content-length':
                try:
                    return int(value)
                except (TypeError, ValueError):
                    return None
        return None

    @staticmethod
    async def _reject(scope, receive, send, status, message, retry_after=None):
        headers = {}
        if retry_after is not None:
            headers['Retry-After'] = str(retry_after)
        response = JSONResponse(
            {'detail': message},
            status_code=status,
            headers=headers,
        )
        await response(scope, receive, send)
