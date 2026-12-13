"""Optional local speech recognition. No audio storage or external requests."""
import json
import os
from functools import lru_cache
from pathlib import Path
from threading import Lock

from fastapi import APIRouter, HTTPException, Request
from starlette.concurrency import run_in_threadpool

from app.settings import BACKEND_DIR

router = APIRouter(prefix='/voice', tags=['voice'])
RATE = 16000
MAX_BYTES = RATE * 2 * 20
_lock = Lock()


@lru_cache(maxsize=1)
def _model():
    try:
        from vosk import Model, SetLogLevel
    except ImportError as exc:
        raise HTTPException(503, 'Vosk не установлен. Запустите setup_voice.ps1.') from exc
    path = Path(os.getenv('VOSK_MODEL_PATH') or BACKEND_DIR / 'models' / 'vosk-model-small-ru-0.22')
    if not (path / 'am' / 'final.mdl').is_file():
        raise HTTPException(503, 'Русская модель Vosk не установлена. Запустите setup_voice.ps1.')
    try:
        SetLogLevel(-1)
        return Model(str(path))
    except Exception as exc:
        raise HTTPException(503, 'Не удалось загрузить модель Vosk. Проверьте её установку.') from exc


def transcribe(pcm):
    with _lock:
        model = _model()
        from vosk import KaldiRecognizer
        recognizer = KaldiRecognizer(model, RATE)
        parts = []
        for offset in range(0, len(pcm), 8000):
            if recognizer.AcceptWaveform(pcm[offset:offset+8000]):
                parts.append(json.loads(recognizer.Result()).get('text', ''))
        parts.append(json.loads(recognizer.FinalResult()).get('text', ''))
    return ' '.join(p for p in parts if p).strip()


@router.post('/transcribe')
async def speech_to_text(request: Request):
    if request.headers.get('content-type', '').split(';')[0].strip().lower() != 'application/octet-stream':
        raise HTTPException(415, 'Ожидается PCM 16 кГц, 16 бит, моно.')
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, 'Запись не должна превышать 20 секунд.')
        data.extend(chunk)
    if len(data) < RATE // 5 or len(data) % 2:
        raise HTTPException(422, 'Запись слишком короткая или повреждена.')
    text = await run_in_threadpool(transcribe, bytes(data))
    if not text:
        raise HTTPException(422, 'Речь не распознана. Попробуйте ещё раз.')
    return {'text': text}
