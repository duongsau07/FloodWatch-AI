# One-click local dev launcher for FloodWatch AI (Windows PowerShell)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Starting FloodWatch AI FastAPI Backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
Start-Process -WorkingDirectory $root -FilePath "$root\.venv\Scripts\python.exe" -ArgumentList "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload"

Write-Host "Starting FloodWatch AI React GIS Frontend on http://localhost:5173 ..." -ForegroundColor Cyan
Set-Location "$root\frontend"
npm.cmd run dev
