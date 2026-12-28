# Start Aixphonic AI Company OS locally on http://127.0.0.1:8000/
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:SCHEDULER_ENABLED = "true"
Write-Host "Starting Aixphonic AI Company OS (24/7 Scheduler ENABLED)..." -ForegroundColor Cyan
Write-Host "Open http://127.0.0.1:8000/ in your browser." -ForegroundColor Green
uvicorn services.api.app.main:app --host 127.0.0.1 --port 8000 --reload
