"""Общая обвязка приёмочных интеграционных тестов.

Тесты поднимают настоящий uvicorn с временной базой диалогов и общаются с ним
по HTTP. GigaChat-сценарии используют реальный ключ из `backend/.env`; без
ключа и сертификата они пропускаются.
"""

import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / 'backend'
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.agent.llm import load_environment  # noqa: E402
from app.settings import llm_configured  # noqa: E402

load_environment()
LLM_READY = llm_configured()

POLL_TIMEOUT = float(os.getenv('INTEGRATION_TIMEOUT', '120'))
POLL_INTERVAL = 0.25


def _free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def wait_for_answer(client, dialog_id, timeout=POLL_TIMEOUT):
    """Опрашивать диалог, пока вопрос не станет processed и не появится ответ."""
    deadline = time.monotonic() + timeout
    messages = []
    while time.monotonic() < deadline:
        response = client.get(f'/prod/dialog/{dialog_id}')
        if response.status_code == 200:
            messages = response.json()
            users = [message for message in messages if message['type'] == 'user']
            agents = [message for message in messages if message['type'] == 'agent']
            if users and users[-1]['status'] == 'processed' and agents:
                return messages
        time.sleep(POLL_INTERVAL)
    raise AssertionError(
        f'вопрос не обработан за {timeout:.0f} с; сообщения: {messages}'
    )


class BackendServer:
    """Настоящий сервер приложения на свободном порту и временной базе."""

    def __init__(self):
        self.directory = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.port = _free_port()
        self.base_url = f'http://127.0.0.1:{self.port}'
        self.log_path = Path(self.directory.name) / 'uvicorn.log'
        self._log = open(self.log_path, 'wb')

        environment = os.environ.copy()
        environment['DIALOGS_DB'] = str(Path(self.directory.name) / 'dialogs.db')
        environment['PYTHONPATH'] = str(BACKEND)
        self.process = subprocess.Popen(
            [
                sys.executable, '-m', 'uvicorn', 'app.main:app',
                '--host', '127.0.0.1', '--port', str(self.port),
                '--log-level', 'warning',
            ],
            cwd=str(BACKEND),
            env=environment,
            stdout=self._log,
            stderr=subprocess.STDOUT,
        )

    def start(self):
        try:
            return self._wait_ready()
        except Exception:
            self.stop()
            raise

    def _wait_ready(self):
        deadline = time.monotonic() + 60
        last_error = None
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError(
                    'uvicorn завершился с кодом '
                    f'{self.process.returncode}:\n{self.tail()}'
                )
            try:
                response = httpx.get(
                    f'{self.base_url}/health', timeout=2, trust_env=False
                )
                if response.status_code == 200:
                    return response.json()
            except (httpx.HTTPError, ValueError) as exc:
                last_error = exc
            time.sleep(POLL_INTERVAL)
        raise RuntimeError(
            f'uvicorn не поднялся за 60 с ({last_error!r}):\n{self.tail()}'
        )

    def tail(self, lines=40):
        try:
            text = self.log_path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            return ''
        return '\n'.join(text.splitlines()[-lines:])

    def stop(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=10)
        self._log.close()
        self.directory.cleanup()
