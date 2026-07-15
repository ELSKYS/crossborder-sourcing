@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Creating virtualenv...
  py -3 -m venv .venv
  .venv\Scripts\python.exe -m pip install -r requirements.txt
)
echo Starting on http://127.0.0.1:8000
.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
