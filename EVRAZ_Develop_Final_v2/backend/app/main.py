"""Создание приложения и подключение роутеров."""

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import __version__, settings
from app.middleware import RequestLimits
from app.routers import (
    analytics,
    ask,
    candidates,
    health,
    meta,
    overview,
    prod,
    refresh,
    static,
)
from app.settings import ENV_FILE, WEB_DIST

load_dotenv(ENV_FILE, override=False)


def create_app() -> FastAPI:
    application = FastAPI(title='EVRAZ HR Analytics', version=__version__)

    application.add_middleware(
        RequestLimits,
        path='/ask',
        max_body_bytes=settings.MAX_BODY_BYTES,
        rate_limit=settings.RATE_LIMIT_PER_MINUTE,
    )

    if (WEB_DIST / 'assets').is_dir():
        application.mount(
            '/assets',
            StaticFiles(directory=WEB_DIST / 'assets'),
            name='assets',
        )

    application.include_router(static.router)
    application.include_router(health.router)
    application.include_router(meta.router)
    application.include_router(analytics.router)
    application.include_router(ask.router)
    application.include_router(overview.router)
    application.include_router(refresh.router)
    # Candidate PII endpoints excluded from the aggregate-only case.
    application.include_router(prod.router)
    from app.access import AccessMiddleware
    from app.routers import final, voice
    application.add_middleware(AccessMiddleware)
    application.include_router(final.router)
    application.include_router(voice.router)
    return application


app = create_app()
