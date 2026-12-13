EVRAZ — Voice V5.1 (Chrome + Yandex Browser)

Apply this ZIP over the existing V2 directory with V3, V4 and V5 already installed.
Merge folders, replace matching files; do not delete the whole frontend or backend.
No database, .env, credential or existing SQL logic is included.

1. Stop the running app with Ctrl+C. Back up the current project.
2. Extract ZIP in the project root (where scripts/ and backend/ are located).
3. Run PowerShell from the project root:
   powershell -NoProfile -ExecutionPolicy Bypass -File .\setup_voice.ps1
   The script installs Vosk into the project's .venv, downloads the official
   small Russian model (~45 MB) and extracts it into backend/models/.
   If download fails, download https://alphacephei.com/vosk/models/vosk-model-small-ru-0.22.zip
   manually and extract into backend/models/ so am/final.mdl is inside the model folder.
   Run setup again to validate installation.
4. Start normally:
   node scripts/dev.mjs --no-browser
5. In Yandex Browser open http://127.0.0.1:5173 and refresh with Ctrl+F5.
   Click Голосом, allow microphone, speak, click Готово.
   The transcribed text automatically goes through the existing question pipeline.
   The recording stops after 19 seconds if not stopped manually.
   Chrome retains the previous browser speech recognition. If that service fails,
   click Голосом again to use local mode. Browser selection uses the user agent.

Local audio is sent only to the project backend; it is not saved or sent to Vosk cloud.
The normal question pipeline still uses GigaChat. The project requires the usual
network connection for that pipeline. Vosk is optional: Chrome can work without it.
The local endpoint accepts only mono signed PCM 16 kHz, <=20 seconds, and existing
profile middleware still applies. Use localhost or a secure HTTPS origin.

Tests (simulated audio/recognizer, not live microphone):
   node --test frontend/tests/voice.test.mjs frontend/tests/localVoice.test.mjs
   cd backend
   python -m pytest -q tests/test_voice_local_v51.py tests/test_final_acceptance.py tests/test_context_followups_v3.py tests/test_followups_v4.py
   12 JS tests and 15 Python tests + 35 subtests passed in the test environment.
   JSX syntax checked; actual browser/Windows/Vosk recognition still needs live testing.
