from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
import pytest
from app.routers import voice

app = FastAPI()
app.include_router(voice.router)
client = TestClient(app)


class FakeRecognizer:
    def __init__(self):
        self.parts = []

    def feed(self, pcm):
        self.parts.append(pcm)
        return 'сколько' if len(self.parts) == 1 else 'сколько сотрудников'

    def finish(self):
        return 'сколько сотрудников в ремонте'


def test_stream_returns_partial_and_final(monkeypatch):
    monkeypatch.delenv('EVRAZ_REQUIRE_AUTH', raising=False)
    with patch.object(voice, 'StreamingRecognizer', FakeRecognizer):
        with client.websocket_connect('/voice/stream') as ws:
            ws.send_json({'role': 'hr_director', 'token': ''})
            ws.send_bytes(b'\0' * 6400)
            assert ws.receive_json() == {'type': 'partial', 'text': 'сколько'}
            ws.send_bytes(b'\0' * 6400)
            assert ws.receive_json() == {'type': 'partial', 'text': 'сколько сотрудников'}
            ws.send_text('finish')
            assert ws.receive_json() == {'type': 'final', 'text': 'сколько сотрудников в ремонте'}


def test_stream_rejects_bad_audio(monkeypatch):
    monkeypatch.delenv('EVRAZ_REQUIRE_AUTH', raising=False)
    with patch.object(voice, 'StreamingRecognizer', FakeRecognizer):
        with client.websocket_connect('/voice/stream') as ws:
            ws.send_json({'role': 'hr_director', 'token': ''})
            ws.send_bytes(b'\0' * 3)
            assert ws.receive_json()['type'] == 'error'


def test_stream_rejects_cross_origin():
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect('/voice/stream', headers={'origin':'https://other.invalid'}):
            pass


def test_stream_auth_required(monkeypatch):
    monkeypatch.setenv('EVRAZ_REQUIRE_AUTH', '1')
    monkeypatch.setenv('EVRAZ_HR_DIRECTOR_TOKEN', 'test-token')
    with patch.object(voice, 'StreamingRecognizer') as fake:
        with client.websocket_connect('/voice/stream') as ws:
            ws.send_json({'role': 'hr_director', 'token': 'wrong'})
            assert ws.receive_json()['type'] == 'error'
        fake.assert_not_called()
    with patch.object(voice, 'StreamingRecognizer', FakeRecognizer):
        with client.websocket_connect('/voice/stream') as ws:
            ws.send_json({'role': 'hr_director', 'token': 'test-token'})
            ws.send_bytes(b'\0' * 6400)
            assert ws.receive_json()['type'] == 'partial'
            ws.send_text('finish')
            assert ws.receive_json()['type'] == 'final'


def test_vosk_segment_accumulation():
    # Test the recognizer protocol independently of the installed acoustic model.
    obj = voice.StreamingRecognizer.__new__(voice.StreamingRecognizer)
    obj.parts = []
    class Engine:
        def AcceptWaveform(self, pcm): return pcm == b'final'
        def PartialResult(self): return '{"partial": "сколько"}'
        def Result(self): return '{"text": "сколько сотрудников"}'
        def FinalResult(self): return '{"text": "в ремонте"}'
    obj.recognizer = Engine()
    assert obj.feed(b'partial') == 'сколько'
    assert obj.feed(b'final') == 'сколько сотрудников'
    assert obj.finish() == 'сколько сотрудников в ремонте'
