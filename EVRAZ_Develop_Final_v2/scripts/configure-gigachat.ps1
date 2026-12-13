param(
    [string]$BackendDir = (Join-Path $PSScriptRoot "..\backend")
)

$ErrorActionPreference = "Stop"
$BackendDir = (Resolve-Path $BackendDir).Path
$envFile = Join-Path $BackendDir ".env"
$templateFile = Join-Path $BackendDir ".env.example"
$certFile = Join-Path $BackendDir "certs\russian_trusted_root_ca_pem.crt"

if (-not (Test-Path $envFile)) {
    if (-not (Test-Path $templateFile)) {
        throw "backend/.env.example not found."
    }
    Copy-Item $templateFile $envFile
}

$lines = [System.IO.File]::ReadAllLines($envFile)
$credentialConfigured = $false
foreach ($line in $lines) {
    if ($line -match "^GIGACHAT_(CREDENTIALS|AUTH_KEY)\s*=\s*(\S.*)$") {
        $credentialConfigured = $true
        break
    }
}

if (-not $credentialConfigured) {
    $secure = Read-Host "Enter GIGACHAT_CREDENTIALS (input is hidden)" -AsSecureString
    if ($secure.Length -eq 0) {
        throw "GigaChat credentials are empty."
    }

    $pointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
    try {
        $credential = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($pointer)
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($pointer)
    }

    $updated = $false
    $output = foreach ($line in $lines) {
        if ($line -match "^GIGACHAT_CREDENTIALS\s*=.*") {
            $updated = $true
            "GIGACHAT_CREDENTIALS=$credential"
        }
        else {
            $line
        }
    }
    if (-not $updated) {
        $output += "GIGACHAT_CREDENTIALS=$credential"
    }
    [System.IO.File]::WriteAllLines(
        $envFile,
        [string[]]$output,
        [System.Text.UTF8Encoding]::new($false)
    )
}

if (-not (Test-Path $certFile)) {
    $certDir = Split-Path $certFile
    New-Item -ItemType Directory -Force -Path $certDir | Out-Null
    Write-Host "Downloading Russian trusted root certificate..."
    & curl.exe -k -L --fail --silent --show-error `
        "https://gu-st.ru/content/lending/russian_trusted_root_ca_pem.crt" `
        --output $certFile
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $certFile)) {
        throw "Failed to download GigaChat certificate."
    }
}

Write-Host "GigaChat: local setup complete."
