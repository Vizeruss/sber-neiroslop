"""Клиент GigaChat — единственная точка обращения агента к модели.

Ключи читаются из окружения и `backend/.env`; сертификат — из
`settings.CA_BUNDLE`. Без ключа или сертификата поднимается
`LLMFailure('configuration', ...)`, и `/ask` уходит в резервный режим.
"""

import inspect
import json
import os

from dotenv import load_dotenv

from app import settings
from app.agent.diagnostics import LLMFailure
from app.settings import ENV_FILE


def load_environment():
    load_dotenv(ENV_FILE, override=False)


def gigachat_completion(system, payload):
    load_environment()

    credentials = (
        os.getenv("GIGACHAT_CREDENTIALS")
        or os.getenv("GIGACHAT_AUTH_KEY")
    )

    if not credentials:
        raise LLMFailure('configuration', 'credentials_missing') from None

    from gigachat import GigaChat
    from gigachat.models import Chat, Messages, MessagesRole

    certificate = settings.CA_BUNDLE

    if not certificate.is_file():
        raise LLMFailure('configuration', 'certificate_missing') from None

    model = os.getenv(
        "GIGACHAT_MODEL",
        "GigaChat-3-Ultra"
    )

    max_tokens = int(os.getenv('GIGACHAT_MAX_OUTPUT_TOKENS','384'))
    limit = os.getenv('GIGACHAT_MAX_COST_RUB')
    if limit:
        from app.usage import configured_tariff, configured_limit
        tariff = configured_tariff()
        budget = configured_limit()
        # Conservative byte-based preflight estimate; the real charge is reported
        # from provider usage, not from this estimate.
        upper = len(system.encode('utf-8')) + len(json.dumps(payload,ensure_ascii=False).encode('utf-8')) + max_tokens + 128
        if tariff is None or budget is None or upper*tariff/1000 > budget:
            raise LLMFailure('configuration','cost_budget_preflight')
    chat = Chat(
        model=model,
        max_tokens=max_tokens,
        temperature=0.1,
        messages=[
            Messages(
                role=MessagesRole.SYSTEM,
                content=system
            ),
            Messages(role=MessagesRole.USER, content=json.dumps(payload, ensure_ascii=False))
        ]
    )

    client_options = {
        "base_url": "https://api.giga.chat/v1",
        "credentials": credentials,
        "scope": os.getenv("GIGACHAT_SCOPE", "GIGACHAT_API_PERS"),
        "verify_ssl_certs": True,
        "ca_bundle_file": str(certificate),
        "timeout": float(os.getenv("GIGACHAT_TIMEOUT", "5")),
    }
    if 'max_retries' in inspect.signature(GigaChat).parameters:
        client_options['max_retries'] = 0

    with GigaChat(**client_options) as client:
        from app.usage import model_call, model_usage
        model_call()
        response = client.chat(chat)
        model_usage(getattr(response, "usage", None))

    choices = getattr(response, 'choices', None)
    if not isinstance(choices, (list, tuple)) or not choices:
        raise ValueError('GigaChat returned no choices')
    content = getattr(getattr(choices[0], 'message', None), 'content', None)
    if not isinstance(content, str) or not content.strip():
        raise ValueError('GigaChat returned an empty message')

    return content
