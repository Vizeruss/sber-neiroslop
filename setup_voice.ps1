$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Start the project once to create .venv, then stop it and rerun setup.' }
& $python -m pip install 'vosk==0.3.45'
if ($LASTEXITCODE -ne 0) { throw 'Vosk installation failed.' }
$models = Join-Path $PSScriptRoot 'backend\models'
$model = Join-Path $models 'vosk-model-small-ru-0.22'
New-Item -ItemType Directory -Force $models | Out-Null
if (!(Test-Path (Join-Path $model 'am\final.mdl'))) {
    $zip = Join-Path $models 'vosk-model-small-ru-0.22.zip'
    curl.exe -fL --retry 2 -o $zip 'https://alphacephei.com/vosk/models/vosk-model-small-ru-0.22.zip'
    if ($LASTEXITCODE -ne 0) { throw 'Model download failed. Download the same ZIP manually and extract into backend/models.' }
    Expand-Archive -Path $zip -DestinationPath $models -Force
    if (!(Test-Path (Join-Path $model 'am\final.mdl'))) { throw 'Model extraction incomplete.' }
    Remove-Item $zip
}
& $python -c 'import vosk; print("Vosk installed")'
if ($LASTEXITCODE -ne 0) { throw 'Vosk import failed.' }
Write-Host 'Voice setup complete. Start the project again.'
