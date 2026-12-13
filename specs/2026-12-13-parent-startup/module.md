# Модуль

Корневой `package.json` является только прокси-командой. Скрипт `dev`
запускает `npm --prefix EVRAZ_Develop_Final_v2 run dev`, а lifecycle
`postinstall` запускает `npm --prefix EVRAZ_Develop_Final_v2 install`.

Настоящий запуск и установка зависимостей остаются в
`EVRAZ_Develop_Final_v2/package.json` и `scripts/dev.mjs`.

`ensurePython()` проверяет существующее `.venv`. Если интерпретатор отсутствует,
сломался или использует неподдерживаемую версию, скрипт удаляет только
`.venv` и создаёт окружение заново на доступном Python 3.11+.

