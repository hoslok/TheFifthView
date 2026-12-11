$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$StudioDir = Join-Path $Root "studio"
$VenvPython = Join-Path $StudioDir ".venv\Scripts\python.exe"

if (!(Test-Path $VenvPython)) {
    Write-Host "Virtual environment not found. Run: cd studio; python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt"
    exit 1
}

Set-Location $StudioDir
Start-Process "http://127.0.0.1:8420"
& $VenvPython -m uvicorn app.main:app --host 127.0.0.1 --port 8420
