# EVRAZ HR Analytics 3.0 RC — MVP
Python 3.12, FastAPI, SQLite, GigaChat. Синтетические данные, отчётный период 2023–30.11.2026. Более ранняя история занятости сохранена для расчётов численности. Текучесть — прокси всех увольнений, не официальная методика ЕВРАЗ.

Windows PowerShell в папке проекта:
```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
curl.exe -fL "https://gu-st.ru/content/lending/russian_trusted_root_ca_pem.crt" -o russian_trusted_root_ca_pem.crt
$secret = Read-Host "Authorization key" -AsSecureString
$env:GIGACHAT_CREDENTIALS = [System.Net.NetworkCredential]::new("", $secret).Password
$env:GIGACHAT_MODEL = "GigaChat-3-Ultra"
.\.venv\Scripts\python.exe -m uvicorn api:app --reload
```
Открыть http://127.0.0.1:8000. Не публиковать ключ. База включена, build.py пересоздаёт её. Стандартные запросы обрабатываются проверенным SQL-планировщиком, остальные — GigaChat. Контекст хранится в браузере; новая версия использует отдельное хранилище. Не все произвольные формулировки поддерживаются детерминированно. Полный аудит безопасности и проверка реального API не проведены.

## 4.0 Beta
Новое структурированное ядро подключено к /ask и /refresh. Для GigaChat требуется собственный ключ и russian_trusted_root_ca_pem.crt рядом с api.py. Свободный SQL в новом чате временно отключён. Интерфейс использует прежний графический renderer; новый presentation JSON доступен в API. Тесты: python -m unittest discover -s tests -v. Данные синтетические. Не использовать с реальными персональными данными.

## База кандидатов
В разделе «Кандидаты» можно подключить PostgreSQL-ссылку вида `postgresql://user:password@host:5432/database` или загрузить SQLite-файл `.db`, `.sqlite`, `.sqlite3`. Для таблицы указываются поля ID, имени, текущей должности и подходящей должности. Пользователи группируются по подходящей должности. Просмотренные и избранные карточки сохраняются только в localStorage браузера; пароль и ссылка базы не сохраняются.
