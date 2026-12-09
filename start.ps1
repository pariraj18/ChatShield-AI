$ErrorActionPreference = "Stop"

Write-Host "=== ChatShield AI Local Build & Deploy ===" -ForegroundColor Cyan

# 1. Build React frontend into frontend/dist so FastAPI serves the full production app on port 8000
Push-Location "$PSScriptRoot\frontend"
if (-not (Test-Path "node_modules")) {
    npm.cmd install
}
npm.cmd run build
Pop-Location

# 2. Run Pytest verification
& "$PSScriptRoot\.venv\Scripts\python.exe" -m pytest "$PSScriptRoot\backend\tests\test_security_suite.py" -v

# 3. Launch unified FastAPI + React production server on http://127.0.0.1:8000
Write-Host "Starting ChatShield AI at http://127.0.0.1:8000 ..." -ForegroundColor Green
& "$PSScriptRoot\.venv\Scripts\uvicorn.exe" backend.app.main:app --host 127.0.0.1 --port 8000
