"""Раздача собранного фронтенда."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.settings import WEB_DIST

router = APIRouter()


@router.get('/')
def home():
    index = WEB_DIST / 'index.html'
    if not index.is_file():
        raise HTTPException(
            503,
            'Frontend is not built. Run npm run dev or npm run build.',
        )
    return FileResponse(index)
