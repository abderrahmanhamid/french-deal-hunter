@echo off
cd /d "%~dp0"
if not exist .venv (
  python -m venv .venv || goto :err
  call .venv\Scripts\activate.bat
  python -m pip install -r requirements.txt || goto :err
  python -m playwright install chromium || goto :err
) else (
  call .venv\Scripts\activate.bat
)
start "" http://localhost:8000
python app.py
goto :eof
:err
echo Setup failed. Make sure Python 3.10+ is installed and on PATH.
pause
