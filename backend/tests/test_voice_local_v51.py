from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.routers import voice

app = FastAPI()
app.include_router(voice.router)
client = TestClient(app)
headers = {'content-type': 'application/octet-stream'}


def test_transcription_returns_text():
    with patch.object(voice, 'transcribe', return_value='сколько сотрудников') as mock:
        response = client.post('/voice/transcribe', content=b'\0' * 6400, headers=headers)
    assert response.status_code == 200
    assert response.json() == {'text': 'сколько сотрудников'}
    mock.assert_called_once_with(b'\0' * 6400)


def test_rejects_bad_audio():
    with patch.object(voice, 'transcribe') as mock:
        assert client.post('/voice/transcribe', content=b'\0' * 6400).status_code == 415
        assert client.post('/voice/transcribe', content=b'\0' * 10, headers=headers).status_code == 422
        assert client.post('/voice/transcribe', content=b'\0' * 6401, headers=headers).status_code == 422
        assert client.post('/voice/transcribe', content=b'\0' * (voice.MAX_BYTES+2), headers=headers).status_code == 413
    mock.assert_not_called()


def test_empty_recognition():
    with patch.object(voice, 'transcribe', return_value=''):
        assert client.post('/voice/transcribe', content=b'\0' * 6400, headers=headers).status_code == 422
