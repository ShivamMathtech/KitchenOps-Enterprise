$ErrorActionPreference = "Stop"
Write-Host "Starting KitchenOps Enterprise..." -ForegroundColor Cyan
if (-not (Test-Path ".venv")) { python -m venv .venv }
& .\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PWD\backend'; ..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"
Set-Location frontend
if (-not (Test-Path "node_modules")) { npm install }
npm run dev
