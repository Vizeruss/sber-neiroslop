"""Optional local speech recognition. No audio storage or external requests."""
import asyncio
import hmac
import json
import os
from functools import lru_cache
from pathlib import Path
from threading import BoundedSemaphore, Lock
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Request, WebSocket, WebSocketDisconnect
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


# One recognizer per connection. The original POST remains the fallback.
_stream_slots = BoundedSemaphore(4)


class StreamingRecognizer:
    def __init__(self):
        from vosk import KaldiRecognizer
        with _lock:
            self.recognizer = KaldiRecognizer(_model(), RATE)
        self.parts = []

    def feed(self, pcm):
        if self.recognizer.AcceptWaveform(pcm):
            self.parts.append(json.loads(self.recognizer.Result()).get('text', ''))
            partial = ''
        else:
            partial = json.loads(self.recognizer.PartialResult()).get('partial', '')
        return ' '.join(p for p in [*self.parts, partial] if p).strip()

    def finish(self):
        self.parts.append(json.loads(self.recognizer.FinalResult()).get('text', ''))
        return ' '.join(p for p in self.parts if p).strip()


@router.websocket('/stream')
async def speech_stream(ws: WebSocket):
    # The demo is served on loopback. Reject cross-site browser connections.
    origin = ws.headers.get('origin')
    if origin and urlsplit(origin).netloc.lower() != ws.headers.get('host', '').lower():
        await ws.close(code=1008)
        return
    if not _stream_slots.acquire(blocking=False):
        await ws.close(code=1013)
        return
    try:
        await ws.accept()
        # Browser WebSocket cannot set Authorization headers. Authenticate the
        # first message before loading a model or accepting audio.
        auth = await asyncio.wait_for(ws.receive_json(), timeout=5)
        role = auth.get('role', '') if isinstance(auth, dict) else ''
        token = auth.get('token', '') if isinstance(auth, dict) else ''
        from app.managers import lookup, token_valid
        dynamic = lookup(role) if role not in ('hr_director','manager') else None
        if (role not in ('hr_director', 'manager') and not dynamic) or not isinstance(token, str):
            await ws.send_json({'type': 'error', 'message': 'Неизвестный профиль.'})
            return
        if os.getenv('EVRAZ_REQUIRE_AUTH') == '1':
            secret = os.getenv('EVRAZ_' + role.upper() + '_TOKEN')
            if not (token_valid(role,token) if dynamic else secret and hmac.compare_digest(token.encode(), secret.encode())):
                await ws.send_json({'type': 'error', 'message': 'Доступ запрещён.'})
                return
        recognizer = await run_in_threadpool(StreamingRecognizer)
        size = 0
        deadline = asyncio.get_running_loop().time() + 30
        while True:
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                raise asyncio.TimeoutError
            message = await asyncio.wait_for(ws.receive(), timeout=min(remaining, 10))
            if message['type'] == 'websocket.disconnect':
                break
            if dynamic and not lookup(role):
                await ws.send_json({'type':'error','message':'Доступ отключён.'})
                break
            pcm = message.get('bytes')
            if pcm is not None:
                size += len(pcm)
                if not pcm or len(pcm) % 2 or size > MAX_BYTES:
                    await ws.send_json({'type': 'error', 'message': 'Некорректная запись.'})
                    break
                text = await run_in_threadpool(recognizer.feed, pcm)
                await ws.send_json({'type': 'partial', 'text': text})
            elif message.get('text') == 'finish':
                text = await run_in_threadpool(recognizer.finish) if size >= RATE // 5 else ''
                await ws.send_json({'type': 'final', 'text': text})
                break
            else:
                await ws.send_json({'type': 'error', 'message': 'Некорректная команда.'})
                break
    except (WebSocketDisconnect, asyncio.TimeoutError):
        pass
    except Exception:
        try:
            await ws.send_json({'type': 'error', 'message': 'Потоковое распознавание недоступно.'})
        except Exception:
            pass
    finally:
        _stream_slots.release()
        try:
            await ws.close()
        except (RuntimeError, WebSocketDisconnect):
            pass
