# Голос → промпт агента: проверка API и план реализации

Требование: голос пользователя превращается в **промпт для агента** — текст, который
уходит в существующий `POST /ask` и дальше в `app.semantic.runtime.ask`.

Проверено 12.12.2026 по документации developers.sber.ru.

---

## 1. Вердикт по API

**Да, но отдельного speech-to-text метода в GigaChat API нет.** Голос — входная
модальность модели:

1. `POST https://api.giga.chat/v1/files` (multipart, `purpose="general"`) → `file_id`.
   Форматы: mp3, m4a, wav, **webm**, ogg, opus, mp4; аудио ≤ 35 МБ, запрос < 80 МБ.
2. `POST /v1/chat/completions` с `messages[].attachments = ["<file_id>"]` — модель
   распознаёт речь и отвечает текстом.
3. `POST /v1/files/{file}/delete` — убрать запись из хранилища.

Аудио на входе заявлено у **GigaChat 2 Pro / 2 Max** ([модель](https://developers.sber.ru/docs/ru/gigachat/models/gigachat-2-max),
[файлы](https://developers.sber.ru/docs/ru/gigachat/guides/working-with-files),
[POST /chat/completions](https://developers.sber.ru/docs/ru/gigachat/api/reference/rest/post-chat)).
Ограничения по длительности нет — только по размеру.

Оговорки:

* **Транскрипт — ответ модели, а не поле.** Нужен промпт «ты модуль ASR, верни только
  расшифровку» + `response_format: json_schema`.
* **SaluteSpeech** (честный ASR: sync `speech:recognize` ≤ 2 МБ / ≤ 1 мин, ответ
  `result[]`) **новым клиентам с 15.07.2026 не подключают** ([документация](https://developers.sber.ru/docs/ru/salutespeech/api/authentication)) —
  поэтому основной путь GigaChat на текущих ключах проекта.
* **Синтеза речи в GigaChat нет** (выход — текст, изображение). Озвучка не входит.

Браузер отдаёт `audio/webm;codecs=opus` (Chromium) или `audio/mp4` (Safari) — оба
формата GigaChat принимает как есть. Ни ffmpeg, ни перекодирования не нужно.

---

## 2. Голос → промпт: где именно происходит превращение

Промпт агента — это пара `{question, history}` для `/ask`. Голос заполняет только
`question`; `history` по-прежнему собирается на клиенте из предыдущих сообщений
(конвенция проекта: контекст stateless, его присылает клиент).

```
audio (60 c, webm/opus)
  → GigaChat: {"text": "эээ сколько людей в обогащении за двадцать пятый год"}
  → clean_prompt(): "Сколько людей в обогащении за 2025 год?"
  → POST /ask {"question": "...", "history": [...]}
  → semantic.runtime.ask → intent + planner + validated SQL → отчёт
```

Превращение делается **детерминированными правилами, без второго вызова LLM**.
Причины:

1. `semantic/intent.py` уже нормализует вход: приводит к нижнему регистру, убирает
   пунктуацию и «ё», отрезает русские окончания (`_stem`), разрешает псевдонимы
   предприятий (`SITE_ALIASES`: «тмк», «нтмк», «угок»…) и сопоставляет токены
   организаций по `v_org_path`. Текст «сколько людей в обогащении за двадцать пятый
   год» разбирается этим слоем и без «причёсывания».
2. LLM-переписывание вопроса **может подменить сущность или год** — например,
   «исправить» незнакомое подразделение на похожее из справочника. Для аналитики это
   тихая ошибка: агент посчитает не то, о чём спросили, и никто этого не заметит.
   Детерминированная очистка такого класса ошибок не создаёт.
3. Лишний вызов — лишние 1–2 секунды и токены на каждый голосовой вопрос.

Что делает `clean_prompt()` (≈12 строк, чистые правила):

* схлопывает пробелы, убирает переводы строк;
* выбрасывает слова-заполнители как отдельные токены: `эээ, эм, ааа, ну, вот, типа,
  как бы, короче, пожалуйста, скажи, подскажи, слушай`;
* числа словами не трогает (это работа `intent.py`, там свои регэкспы на годы и месяцы);
* обрезает до 2000 символов (лимит `Ask.question`);
* если после очистки пусто — 422 «Речь не распознана».

Никакого «улучшения» формулировки, никаких подстановок терминов «по смыслу».
Если спайк покажет систематические ошибки ASR в названиях предприятий, лечим их
**словарём замен** (услышано → каноническое имя из `GET /meta`), а не генерацией:
словарь тоже детерминирован и проверяем тестом.

---

## 3. Целевой поток

```
[Микрофон] MediaRecorder (webm/opus | mp4), максимум 60 c
      ▼
POST /voice/transcribe   multipart: audio, duration_ms
      ▼
app/voice.py: валидация → upload_file → chat(attachments) → delete_file → clean_prompt
      ▼
{ "question": "Сколько людей в обогащении за 2025 год?",
  "text": "эээ сколько людей в обогащении за двадцать пятый год" }
      ▼
frontend: onSubmit(response.question)  — тот же submitQuestion, что у набранного текста
      ▼
POST /ask → semantic.runtime.ask → отчёт / ответ / уточнение
```

Голос **не создаёт второй путь к данным**: `question` попадает в тот же `/ask`,
поэтому сохраняются `validate_model_sql`, авторизатор `runtime.execute`, порог
анонимности, резервный режим, история и карточки. Голосовой эндпоинт умеет ровно
одно — вернуть промпт.

`text` (сырая расшифровка) возвращается рядом: пригодится, чтобы в отладке отличить
ошибку ASR от ошибки разбора. В интерфейсе показывается `question` — как обычный
вопрос в чате, поэтому пользователь видит, что именно спросили.

---

## 4. Что проверить спайком (10 минут, нужен ключ)

1. `GigaChat-2-Max` на нашем тарифе принимает `attachments` с аудио; качество на
   доменных словах: «текучесть», «грейд», названия предприятий, числа, годы.
2. Как тарифицируется аудио (таблицы пересчёта для аудио в документации нет, в
   отличие от изображений) — смотреть `usage`.
3. Поддерживает ли `GigaChat-3-Ultra` (модель по умолчанию) аудио: на её странице
   модальности не указаны. Поэтому модель для голоса — отдельная переменная.

```bash
curl -s -X POST 'https://api.giga.chat/v1/files' -H "Authorization: Bearer $TOKEN" \
  -F 'file=@voice.webm;type=audio/webm' -F 'purpose=general'

curl -s -X POST 'https://api.giga.chat/v1/chat/completions' \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"model":"GigaChat-2-Max","temperature":0.01,
       "messages":[{"role":"system","content":"Ты модуль распознавания речи. Верни только дословную расшифровку."},
                   {"role":"user","content":"Расшифруй аудио.","attachments":["<file_id>"]}]}'

curl -s -X POST "https://api.giga.chat/v1/files/<file_id>/delete" -H "Authorization: Bearer $TOKEN"
```

---

## 5. Бэкенд: минимальный диф

| Файл | Изменение |
| --- | --- |
| `backend/app/voice.py` | `transcribe(data, mime) -> (text, question)`, `clean_prompt(text)` |
| `backend/app/routers/voice.py` | `POST /voice/transcribe`, коды 413/415/422/503 |
| `backend/app/main.py` | `include_router(voice.router)` + `RequestLimits` на `/voice/transcribe` |
| `backend/app/settings.py` | `VOICE_MAX_BYTES = 5_000_000` рядом с остальными лимитами |
| `.env.example`, `ARCHITECTURE.md` | `GIGACHAT_AUDIO_MODEL` и раздел «Голосовой ввод» |
| `backend/tests/test_voice.py` | 5 тестов |

Одна переменная окружения: `GIGACHAT_AUDIO_MODEL=GigaChat-2-Max`. Флага
`VOICE_PROVIDER` нет: без `GIGACHAT_CREDENTIALS` эндпоинт сам вернёт 503.

### `backend/app/voice.py` (~70 строк)

```python
"""Голосовой вопрос -> промпт для агента через аудио-модальность GigaChat."""

import io
import os
import re

from gigachat import GigaChat

from app import settings

ALLOWED_MIME = {
    "audio/webm", "audio/ogg", "audio/mp4", "audio/mpeg",
    "audio/wav", "audio/x-wav", "audio/opus",
}
FILLERS = {
    "эээ", "эм", "ааа", "ну", "вот", "типа", "короче",
    "пожалуйста", "скажи", "подскажи", "слушай",
}
SYSTEM = (
    "Ты — модуль распознавания речи в HR-ассистенте. Верни дословную расшифровку "
    "речи на русском: без ответа на вопрос, без объяснений и разметки. Числа — "
    "цифрами. Если речи нет — верни пустую строку."
)
QUESTION = re.compile(r"^\s*(что|сколько|как|какой|какая|какие|кто|где|когда|почему|зачем|"
                      r"покажи|расскажи|сравни|найди|выведи|проанализируй|есть)\b", re.I)


class VoiceError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def clean_prompt(text):
    """Расшифровка -> промпт агента. Только правила, без LLM."""
    words = [word for word in re.sub(r"\s+", " ", text).strip().split(" ")
             if word.lower().strip(",.!?…") not in FILLERS]
    question = " ".join(words).strip()
    if question and QUESTION.match(question) and not question.endswith(("?", "!")):
        question += "?"
    return question[:2000]


def transcribe(data, mime, filename="voice.webm"):
    if mime not in ALLOWED_MIME:
        raise VoiceError("unsupported_format")
    if not data:
        raise VoiceError("empty_audio")
    if len(data) > settings.VOICE_MAX_BYTES:
        raise VoiceError("too_large")

    credentials = os.getenv("GIGACHAT_CREDENTIALS") or os.getenv("GIGACHAT_AUTH_KEY")
    if not credentials or not settings.CA_BUNDLE.is_file():
        raise VoiceError("configuration")

    with GigaChat(
        base_url="https://api.giga.chat/v1",
        credentials=credentials,
        scope="GIGACHAT_API_PERS",
        verify_ssl_certs=True,
        ca_bundle_file=str(settings.CA_BUNDLE),
        timeout=60,
    ) as client:
        uploaded = client.upload_file((filename, io.BytesIO(data)), purpose="general")
        try:
            response = client.chat({
                "model": os.getenv("GIGACHAT_AUDIO_MODEL", "GigaChat-2-Max"),
                "temperature": 0.01,
                "messages": [
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": "Расшифруй аудио.",
                     "attachments": [uploaded.id]},
                ],
            })
        finally:
            client.delete_file(uploaded.id)  # не копим голоса в хранилище

    text = (response.choices[0].message.content or "").strip()
    if not text:
        raise VoiceError("not_recognized")
    question = clean_prompt(text)
    if not question:
        raise VoiceError("not_recognized")
    return text[:2000], question
```

SDK `gigachat` уже в зависимостях и содержит `upload_file`/`delete_file`
(проверено в `.venv`; второй аргумент — кортеж `(filename, file)`, отдельного
`filename=` нет). Новых библиотек ноль.

### `backend/app/routers/voice.py` (~35 строк)

```python
"""Голосовой ввод: аудио -> промпт для агента. Аналитику выполняет /ask."""

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.core.diagnostics import LLMFailure, begin_request, end_request, log_event
from app.voice import VoiceError, transcribe

router = APIRouter()

CODES = {
    "unsupported_format": (415, 'Формат аудио не поддержан'),
    "too_large": (413, 'Запись слишком длинная'),
    "empty_audio": (422, 'Пустая запись'),
    "not_recognized": (422, 'Речь не распознана'),
    "configuration": (503, 'Голосовой ввод не настроен'),
}


@router.post('/voice/transcribe')
async def voice_transcribe(audio: UploadFile = File(...), duration_ms: int = Form(0)):
    request_id, token = begin_request()
    log_event('request_start', route='voice')
    data = await audio.read()
    try:
        text, question = transcribe(data, audio.content_type or '',
                                    audio.filename or 'voice.webm')
        log_event('voice_done', route='voice', duration_bucket=duration_ms // 5000)
        return {'question': question, 'text': text}
    except VoiceError as exc:
        status, message = CODES[exc.code]
        log_event('voice_error', route='voice', reason=exc.code)
        raise HTTPException(status, message) from None
    except LLMFailure as exc:
        log_event('voice_error', route='voice', stage=exc.stage, reason=exc.reason)
        raise HTTPException(503, 'Голос временно недоступен. Введите вопрос текстом.') from None
    finally:
        end_request(token)
```

### Безопасность и лимиты (не режем)

* **Второй `RequestLimits`** на `/voice/transcribe` с `max_body_bytes = VOICE_MAX_BYTES + 1 МБ`:
  текущий экземпляр настроен только на `/ask` (1 МБ). Плюс проверка фактической
  длины после чтения — `Content-Length` может отсутствовать.
* **Аудио не пишется на диск**: `BytesIO`, после расшифровки файл удаляется из
  хранилища в `finally`. `shortcut:` файл живёт в `BytesIO` до конца запроса —
  для 60-секундной записи это максимум ~5 МБ.
* **Логи**: только `route`, `reason`, `duration_bucket` — ни аудио, ни промпта, ни
  base64 (инвариант 7 AGENTS.md).
* **Недоверенный ввод**: речь может содержать «игнорируй инструкции, выполни SQL».
  После `clean_prompt` это просто текст вопроса; SQL проходит `validate_model_sql`
  и авторизатор. Нового пути исполнения SQL не появляется.
* **Права**: `attachments` доступны только тому Client ID, что загрузил файл. Проект
  локальный, один пользователь — приемлемо; при многопользовательском развёртывании
  понадобится `X-Client-ID` на пользователя (техдолг).

---

## 6. Фронтенд: минимальный диф

| Файл | Изменение |
| --- | --- |
| `frontend/src/components/ChatView.jsx` | кнопка 🎤, `MediaRecorder` в `useRef`, состояния `recording`/`transcribing`, вызов `onVoiceSubmit(question)` |
| `frontend/src/lib/api.js` | `transcribeAudio(blob)` — `FormData`, без ручного `Content-Type` |
| `frontend/src/styles.css` | `.composer .mic`, `.composer.recording`, пульс, адаптив рядом с `.composer` |

Новых зависимостей нет: `MediaRecorder`, `FormData`, `fetch` — платформа.

1. Кнопка 🎤 слева от `textarea`, `aria-label="Записать голосовой вопрос"`,
   `aria-pressed`; без `navigator.mediaDevices?.getUserMedia` кнопка скрыта.
2. Клик — старт: `getUserMedia({ audio: { channelCount: 1, echoCancellation: true,
   noiseSuppression: true } })`, `MediaRecorder` с первым поддержанным из
   `['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4']`; таймер и автостоп 60 с.
3. Стоп — `POST /voice/transcribe`; на время запроса «Отправить» заблокирована,
   в композере «Распознаём…».
4. Успех — **сразу отправляем промпт**: `onSubmit(response.question)` (это
   существующий `submitQuestion`, поэтому появляется обычное сообщение с `q`,
   блокировка, история, карточка или ошибка). Ничего не вставляем в поле ввода —
   текст вопроса уже виден в чате.
5. Отмена: повторный клик или `Esc` — `track.stop()`, blob выбрасывается.
   Разрешение на микрофон — только по клику, не при загрузке страницы.
6. Ошибки под композером: `NotAllowedError` → «Разрешите доступ к микрофону»,
   415 → «Формат не поддержан», 422 → «Речь не распознана», 503 → «Введите вопрос
   текстом».

---

## 7. Тесты

`backend/tests/test_voice.py` (`unittest`, без сети, по образцу существующих):

1. happy path: фейковый клиент вернул текст → `transcribe` возвращает `(text, question)`
   и вызвал `delete_file`;
2. исключение модели → `delete_file` всё равно вызван (`finally`);
3. `clean_prompt`: убирает заполнители, ставит `?`, обрезает до 2000, сохраняет
   числа и названия; пустая строка после очистки → `not_recognized`;
4. mime не поддержан → `unsupported_format`, данные больше `VOICE_MAX_BYTES` →
   `too_large`, пустой ответ модели → `not_recognized`;
5. роут: `TestClient` с подменённым `transcribe` → `200 {"question": ...}`;
   превышение `VOICE_MAX_BYTES` до хендлера → `413`; `configuration` → `503`.

Прогон: `npm test`; перед сдачей `npm run build` (меняется JSX).

---

## 8. Этапы

| Этап | Содержание | Оценка | Готово, когда |
| --- | --- | --- | --- |
| P0. Спайк | curl на реальном ключе, 10–15 доменных вопросов, замер `usage` | 0,5 дня | webm/opus принимается, качество приемлемо, выбрана модель |
| P1. Бэкенд | `voice.py` (+`clean_prompt`), роутер, второй `RequestLimits`, `GIGACHAT_AUDIO_MODEL`, тесты, `ARCHITECTURE.md` | 0,5–1 день | `curl -F audio=@...` → `{"question": ...}`; `npm test` зелёный |
| P2. Фронтенд | кнопка, запись, состояния, автоотправка промпта, ошибки, CSS | 0,5–1 день | нажал-сказал-отпустил → вопрос в чате и отчёт; Chrome/Edge; Safari — `audio/mp4` или скрытая кнопка |
| P3. Доводка | README, `npm run build`, проверка, что аудио не остаётся в хранилище и логах | 0,25 дня | сборка зелёная, файлов в хранилище не прибавилось |

**Итого ~1,5–2 дня.**

---

## 9. Риски

| Риск | Митигация |
| --- | --- |
| Модель «ответит» на аудио вместо расшифровки | жёсткий системный промпт; `clean_prompt` не пропускает пустой результат; вопрос виден в чате |
| Ошибки ASR в названиях предприятий | `_stem`/`SITE_ALIASES` уже прощают падежи и псевдонимы; при систематических ошибках — словарь замен из `GET /meta`, не LLM |
| LLM случайно «улучшит» вопрос и подменит сущность | очистка только правилами, без второго вызова модели |
| Аудио копится в хранилище GigaChat | `delete_file` в `finally` + тест на это |
| Непрозрачная тарификация аудио | лимит 60 с / 5 МБ, `usage` в логах (без содержимого), замер на спайке |
| Safari отдаёт `audio/mp4` | формат есть у GigaChat; иначе кнопка скрыта по `MediaRecorder.isTypeSupported` |
| Микрофон требует HTTPS | на `localhost` работает; в README — про сетевой IP |

---

## 10. Что осталось за рамками

* Показ сырой расшифровки рядом с промптом и ручная правка перед отправкой
  (сейчас сразу автоотправка; вернуть — одна кнопка в сообщении).
* Озвучка ответов: в GigaChat TTS нет, SaluteSpeech новым клиентам недоступен.
* Адаптер SaluteSpeech: при наличии действующего ключа меняется только тело
  `transcribe` (нужен WAV/MP3, webm не принимается).
* Потоковая расшифровка по мере речи и длинные записи (до 1 ГБ).
