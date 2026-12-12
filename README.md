# EVRAZ HR Analytics 3.0 RC — MVP
Python 3.12, FastAPI, SQLite, GigaChat. Синтетические данные, отчётный период 2023–30.11.2026. Более ранняя история занятости сохранена для расчётов численности. Текучесть — прокси всех увольнений, не официальная методика ЕВРАЗ.

Для запуска через npm нужны Node.js и Python 3.12. Из папки репозитория выполните:
```
npm install
npm run dev
```
При первом запуске создаётся `.venv` и устанавливаются Python-зависимости из `requirements.txt`. Откройте React-интерфейс по адресу http://127.0.0.1:5173; API работает на http://127.0.0.1:8000. Для production-сборки выполните `npm run build`, затем запускайте FastAPI. Для запросов к GigaChat укажите `GIGACHAT_CREDENTIALS` и при необходимости `GIGACHAT_MODEL` в локальном `.env`, либо задайте их в окружении. Файл `.env` исключён из Git. Рядом с `api.py` также нужен `russian_trusted_root_ca_pem.crt` (сертификат исключён из Git). `.venv`, `node_modules` и `dist` исключены из Git.

Ручная установка Python-зависимостей и production-запуск в Windows PowerShell из папки проекта:
```
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm install
npm run build
curl.exe -fL "https://gu-st.ru/content/lending/russian_trusted_root_ca_pem.crt" -o russian_trusted_root_ca_pem.crt
$secret = Read-Host "Authorization key" -AsSecureString
$env:GIGACHAT_CREDENTIALS = [System.Net.NetworkCredential]::new("", $secret).Password
$env:GIGACHAT_MODEL = "GigaChat-3-Ultra"
.\.venv\Scripts\python.exe -m uvicorn api:app --reload
```
Открыть http://127.0.0.1:8000. Не публиковать ключ. База включена, build.py пересоздаёт её. Стандартные запросы обрабатываются проверенным SQL-планировщиком, остальные — GigaChat. Контекст хранится в браузере; новая версия использует отдельное хранилище. Не все произвольные формулировки поддерживаются детерминированно. Полный аудит безопасности и проверка реального API не проведены.

## 4.0 Beta
Новое структурированное ядро подключено к /ask и /refresh. Нестандартные вопросы передаются Text-to-SQL: запросы выполняются только для агрегированных SELECT по представлениям workforce/hr_events после проверки разрешённых идентификаторов, read-only authorizer, таймаута и лимита строк. Возраст сотрудников не рассчитывается: даты рождения и возраст отсутствуют в схеме, и показатель не заменяется численностью. Сравнение годовой текучести по умолчанию показывает общий показатель; при явном запросе разбивки по предприятиям используется сгруппированная столбчатая диаграмма с годами как сериями. Для GigaChat нужен собственный ключ и russian_trusted_root_ca_pem.crt рядом с api.py. Интерфейс использует прежний графический renderer; новый presentation JSON доступен в API. Тесты: python -m unittest discover -s tests -v. Данные синтетические. Не использовать с реальными персональными данными.
