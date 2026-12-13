"""Serve existing Vite build when available; dependency-free emergency UI otherwise."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from app.settings import WEB_DIST, PROJECT_ROOT
router=APIRouter()
FALLBACK=PROJECT_ROOT/'frontend'/'fallback'
@router.get('/')
def home():
    index=WEB_DIST/'index.html'
    return FileResponse(index if index.is_file() else FALLBACK/'index.html')
@router.get('/fallback')
def fallback():return FileResponse(FALLBACK/'index.html')
@router.get('/fallback-assets/{filename}')
def fallback_asset(filename:str):
    files={'fallback.js':FALLBACK/'fallback.js','fallback.css':FALLBACK/'fallback.css','ui.css':PROJECT_ROOT/'frontend'/'src'/'ui'/'ui.css','styles.css':PROJECT_ROOT/'frontend'/'src'/'styles.css'}
    if filename not in files:raise HTTPException(404,'File not found')
    return FileResponse(files[filename])
