"""Снимает эталонные ответы API в JSON-файлы.

Запускается против уже работающего сервера. Используется в фазе 0
рефакторинга: после переноса файлов и переупаковки бэкенда ответы должны
совпасть с сохранёнными в `docs/baseline`.

    python scripts/capture_baseline.py --base http://127.0.0.1:8000
"""

import argparse
import json
import pathlib
import urllib.request

ASK_CASES = {
    "ask-structured.json": {
        "question": "Численность по предприятиям за 2025 год",
        "history": [],
    },
    "ask-unavailable.json": {
        "question": "Сколько сотрудников старше 50 лет",
        "history": [],
    },
    "ask-clarify.json": {
        "question": "Сколько людей в подразделении",
        "history": [],
    },
}


def fetch(base, path, payload=None):
    data = (
        json.dumps(payload, ensure_ascii=False).encode("utf-8")
        if payload is not None
        else None
    )
    request = urllib.request.Request(
        base + path,
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--out", default="docs/baseline")
    args = parser.parse_args()

    target = pathlib.Path(args.out)
    target.mkdir(parents=True, exist_ok=True)

    documents = {
        "analytics.json": fetch(args.base, "/analytics"),
        "overview.json": fetch(args.base, "/overview"),
    }
    for name, payload in ASK_CASES.items():
        documents[name] = fetch(args.base, "/ask", payload)

    for name, document in documents.items():
        text = json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True)
        (target / name).write_text(text + "\n", encoding="utf-8")
        print(f"{name}: ok")


if __name__ == "__main__":
    main()
