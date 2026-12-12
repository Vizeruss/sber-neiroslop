"""Создание приложения и подключение роутеров."""

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.routers import analytics, ask, overview, refresh, static
from app.settings import ENV_FILE, WEB_DIST

load_dotenv(ENV_FILE, override=False)


def create_app() -> FastAPI:
    application = FastAPI(title='EVRAZ HR Analytics')

    if (WEB_DIST / 'assets').is_dir():
        application.mount(
            '/assets',
            StaticFiles(directory=WEB_DIST / 'assets'),
            name='assets',
        )

    application.include_router(static.router)
    application.include_router(analytics.router)
    application.include_router(ask.router)
    application.include_router(overview.router)
    application.include_router(refresh.router)
    return application


app = create_app()
